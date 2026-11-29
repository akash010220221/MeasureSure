from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from certificates.services import issue_certificate
from notifications import events as notify
from inspections.models import Inspection

from .models import (
    AssignmentChange,
    FeeRate,
    RequestDocument,
    StatusChange,
    VerificationRequest,
)

Status = VerificationRequest.Status


# ── Who may act on a request ────────────────────────────────────────────────

def can_act_on(user, vr):
    """Admins can act on any request; an officer on unassigned ones or their own."""
    if user.role == "admin":
        return True
    if user.role == "officer":
        return vr.assigned_officer_id in (None, user.id)
    return False


def allowed_transitions_for(user, vr):
    return list(vr.allowed_next_statuses) if can_act_on(user, vr) else []


# ── Applicant: open a request ───────────────────────────────────────────────

def _initial_type_and_fee(instrument):
    """First approved verification → initial; after that → re-verification. Fee from FeeRate."""
    verified_before = instrument.verification_requests.filter(status=Status.APPROVED).exists()
    rate = FeeRate.objects.filter(category=instrument.category).first()
    amount = rate.amount if rate else 0
    return {
        "verification_type": (VerificationRequest.VerificationType.SUBSEQUENT if verified_before
                              else VerificationRequest.VerificationType.INITIAL),
        "fee_amount": amount,
        "fee_status": (VerificationRequest.FeeStatus.UNPAID if amount
                       else VerificationRequest.FeeStatus.NOT_REQUIRED),
    }


def _note(vr, user, remarks):
    """Audit-trail entry for an action that doesn't change the status."""
    StatusChange.objects.create(
        request=vr, from_status=vr.status, to_status=vr.status, changed_by=user, remarks=remarks
    )


def open_verification_request(applicant, instrument):
    """
    Open a new VerificationRequest for `instrument` on behalf of `applicant`.
    Raises a DRF ValidationError (keyed on serial_number) if the instrument
    belongs to someone else or already has an open request.
    Call inside a transaction that has locked the instrument row.
    """
    if instrument.owner_id != applicant.id:
        raise serializers.ValidationError({
            "serial_number": ["This serial number is already registered to another "
                              "account. Please contact the Legal Metrology office."],
        })

    open_request = instrument.verification_requests.filter(
        status__in=VerificationRequest.OPEN_STATUSES
    ).first()
    if open_request:
        raise serializers.ValidationError({
            "serial_number": [f"This instrument already has an open request "
                              f"({open_request.reference}). Track it instead of "
                              f"submitting again."],
        })

    try:
        # Savepoint so a lost race doesn't break the caller's transaction
        with transaction.atomic():
            vr = VerificationRequest.objects.create(
                applicant=applicant, instrument=instrument, **_initial_type_and_fee(instrument)
            )
            StatusChange.objects.create(
                request=vr, from_status="", to_status=Status.SUBMITTED, changed_by=applicant
            )
            notify.request_submitted(vr)
            return vr
    except IntegrityError:
        # A concurrent submission got past the check above
        raise serializers.ValidationError({
            "serial_number": ["This instrument was just submitted. Please refresh and "
                              "check your requests."],
        })


# ── Officer: move a request through the workflow ────────────────────────────

@transaction.atomic
def transition_request(vr_id, user, to_status, remarks="", scheduled_at=None, location=""):
    """
    Apply one status change. Validates the move, the actor and the
    preconditions of the target status, then writes the audit row.
    """
    vr = (
        VerificationRequest.objects.select_for_update()
        .select_related("instrument")
        .get(pk=vr_id)
    )
    remarks = (remarks or "").strip()

    if not can_act_on(user, vr):
        raise PermissionDenied("This request is assigned to another officer.")

    if to_status not in vr.allowed_next_statuses:
        raise serializers.ValidationError({
            "to_status": [f"Cannot move a request from '{vr.get_status_display()}' "
                          f"to '{to_status}'."],
        })

    inspection = Inspection.objects.select_for_update().filter(request=vr).first()

    if to_status == Status.REJECTED:
        if not remarks:
            raise serializers.ValidationError(
                {"remarks": ["Give the applicant a reason for rejection."]}
            )
        if inspection and inspection.status == Inspection.Status.SCHEDULED:
            inspection.status = Inspection.Status.CANCELLED
            inspection.save(update_fields=["status", "updated_at"])

    elif to_status == Status.INSPECTION_SCHEDULED:
        if not vr.fee_cleared:
            raise serializers.ValidationError({"to_status": [
                f"The verification fee (Rs. {vr.fee_amount}) is {vr.get_fee_status_display().lower()}. "
                f"Confirm or waive the payment before scheduling the inspection."
            ]})
        if scheduled_at is None:
            raise serializers.ValidationError(
                {"scheduled_at": ["Choose the inspection date and time."]}
            )
        if scheduled_at < timezone.now():
            raise serializers.ValidationError(
                {"scheduled_at": ["The inspection must be scheduled in the future."]}
            )
        # inspection is OneToOne; the workflow can only reach this status once
        inspection = Inspection.objects.create(
            request=vr,
            officer=vr.assigned_officer or user,
            scheduled_at=scheduled_at,
            location=(location or "").strip() or vr.instrument.location,
        )

    elif to_status == Status.APPROVED:
        if not inspection or inspection.status != Inspection.Status.COMPLETED:
            raise serializers.ValidationError(
                {"to_status": ["Complete the inspection before approving."]}
            )
        if inspection.result != Inspection.Result.PASS:
            raise serializers.ValidationError(
                {"to_status": ["The instrument failed inspection and cannot be approved."]}
            )

    # The first officer to act takes ownership of the request
    if vr.assigned_officer_id is None and user.role == "officer":
        vr.assigned_officer = user
        AssignmentChange.objects.create(
            request=vr, from_officer=None, to_officer=user, changed_by=user
        )

    from_status = vr.status
    vr.status = to_status
    if remarks:
        vr.remarks = remarks
    vr.save()

    StatusChange.objects.create(
        request=vr, from_status=from_status, to_status=to_status,
        changed_by=user, remarks=remarks,
    )

    # Approval and certificate are one atomic step: no approved request without one
    if to_status == Status.APPROVED:
        issue_certificate(vr, issued_by=user)

    notify.status_changed(vr, to_status, remarks)
    return vr


# ── Officer: finish an inspection ───────────────────────────────────────────

@transaction.atomic
def complete_inspection(inspection_id, user, notes="", seal_number=""):
    inspection = (
        Inspection.objects.select_for_update()
        .select_related("request")
        .get(pk=inspection_id)
    )
    if not can_act_on(user, inspection.request):
        raise PermissionDenied("This request is assigned to another officer.")
    if inspection.status != Inspection.Status.SCHEDULED:
        raise serializers.ValidationError(
            {"detail": f"This inspection is already {inspection.get_status_display().lower()}."}
        )

    readings = list(inspection.readings.all())
    if not readings:
        raise serializers.ValidationError(
            {"detail": "Record at least one test reading before completing the inspection."}
        )

    inspection.result = (
        Inspection.Result.PASS if all(r.within_mpe for r in readings) else Inspection.Result.FAIL
    )
    seal_number = (seal_number or "").strip()
    if inspection.result == Inspection.Result.PASS and not seal_number:
        raise serializers.ValidationError(
            {"seal_number": ["All readings passed - enter the number of the seal / stamp you fitted."]}
        )
    inspection.seal_number = seal_number
    inspection.status = Inspection.Status.COMPLETED
    inspection.completed_at = timezone.now()
    inspection.notes = (notes or "").strip()
    inspection.save()
    return inspection


# ── Admin: assign / reassign an officer ─────────────────────────────────────

def assignment_error(vr, officer):
    """Reason `officer` (or None = unassign) cannot be set on `vr`, else None."""
    if not vr.is_open:
        return "Closed requests cannot be reassigned."
    if officer is None:
        if vr.status == Status.INSPECTION_SCHEDULED:
            return "An inspection is scheduled. Assign another officer instead of unassigning."
        return None
    if officer.role != "officer" or not officer.is_active:
        return "Choose an active Verification Officer."
    return None


@transaction.atomic
def assign_officer(vr_id, officer, by):
    """Set the handling officer (None to unassign) and log the change."""
    vr = VerificationRequest.objects.select_for_update().get(pk=vr_id)

    error = assignment_error(vr, officer)
    if error:
        raise serializers.ValidationError({"officer": [error]})

    new_id = officer.id if officer else None
    if vr.assigned_officer_id == new_id:
        return vr  # nothing to change

    previous = vr.assigned_officer
    vr.assigned_officer = officer
    vr.save(update_fields=["assigned_officer", "updated_at"])

    # A scheduled inspection moves to the new officer as well
    if officer is not None:
        Inspection.objects.filter(
            request=vr, status=Inspection.Status.SCHEDULED
        ).update(officer=officer, updated_at=timezone.now())

    AssignmentChange.objects.create(
        request=vr, from_officer=previous, to_officer=officer, changed_by=by
    )
    notify.officer_assigned(vr, officer, previous, by)
    return vr


# ── Applicant: withdraw ─────────────────────────────────────────────────────

def withdraw_error(vr):
    if not vr.is_open:
        return "Only open requests can be withdrawn."
    inspection = getattr(vr, "inspection", None)
    if inspection and inspection.status == Inspection.Status.COMPLETED:
        return "The inspection has already been carried out, so the request can no longer be withdrawn."
    return None


@transaction.atomic
def withdraw_request(vr_id, user, reason=""):
    vr = VerificationRequest.objects.select_for_update().get(pk=vr_id)
    if vr.applicant_id != user.id:
        raise PermissionDenied("Only the applicant can withdraw this request.")
    error = withdraw_error(vr)
    if error:
        raise serializers.ValidationError({"detail": [error]})

    Inspection.objects.filter(request=vr, status=Inspection.Status.SCHEDULED).update(
        status=Inspection.Status.CANCELLED, updated_at=timezone.now()
    )
    from_status = vr.status
    vr.status = Status.WITHDRAWN
    vr.save()
    reason = (reason or "").strip()
    StatusChange.objects.create(request=vr, from_status=from_status, to_status=Status.WITHDRAWN,
                                changed_by=user, remarks=reason)
    notify.request_withdrawn(vr, reason)
    return vr


# ── Officer: reschedule the inspection ──────────────────────────────────────

@transaction.atomic
def reschedule_inspection(inspection_id, user, scheduled_at, location="", reason=""):
    inspection = (Inspection.objects.select_for_update()
                  .select_related("request", "request__instrument").get(pk=inspection_id))
    vr = inspection.request
    if not can_act_on(user, vr):
        raise PermissionDenied("This request is assigned to another officer.")
    if inspection.status != Inspection.Status.SCHEDULED:
        raise serializers.ValidationError({"detail": ["Only a scheduled inspection can be rescheduled."]})
    if scheduled_at < timezone.now():
        raise serializers.ValidationError({"scheduled_at": ["The new time must be in the future."]})

    old_time = inspection.scheduled_at
    inspection.scheduled_at = scheduled_at
    if (location or "").strip():
        inspection.location = location.strip()
    inspection.save(update_fields=["scheduled_at", "location", "updated_at"])

    reason = (reason or "").strip()
    when = timezone.localtime(scheduled_at).strftime("%d %b %Y, %I:%M %p")
    _note(vr, user, f"Inspection rescheduled to {when}." + (f" Reason: {reason}" if reason else ""))
    notify.inspection_rescheduled(vr, old_time, reason)
    return inspection


# ── Officer: verification type ──────────────────────────────────────────────

@transaction.atomic
def set_verification_type(vr_id, user, verification_type):
    vr = VerificationRequest.objects.select_for_update().get(pk=vr_id)
    if not can_act_on(user, vr):
        raise PermissionDenied("This request is assigned to another officer.")
    if not vr.is_open:
        raise serializers.ValidationError({"detail": ["The request is closed."]})
    inspection = getattr(vr, "inspection", None)
    if inspection and inspection.readings.exists():
        raise serializers.ValidationError({"verification_type": [
            "Readings have already been recorded with the current MPE; the type can't change now."
        ]})
    if vr.verification_type == verification_type:
        return vr
    vr.verification_type = verification_type
    vr.save(update_fields=["verification_type", "updated_at"])
    _note(vr, user, f"Verification type set to {vr.get_verification_type_display()}.")
    return vr


# ── Fees ────────────────────────────────────────────────────────────────────

@transaction.atomic
def submit_payment(vr_id, user, reference, payment_date):
    vr = VerificationRequest.objects.select_for_update().get(pk=vr_id)
    if vr.applicant_id != user.id:
        raise PermissionDenied("Only the applicant can submit the payment details.")
    if not vr.is_open:
        raise serializers.ValidationError({"detail": ["The request is closed."]})
    if vr.fee_status != VerificationRequest.FeeStatus.UNPAID:
        raise serializers.ValidationError(
            {"detail": [f"The fee is already {vr.get_fee_status_display().lower()}."]})
    if payment_date > timezone.localdate():
        raise serializers.ValidationError({"payment_date": ["The payment date can't be in the future."]})

    vr.payment_reference = reference.strip()
    vr.payment_date = payment_date
    vr.fee_status = VerificationRequest.FeeStatus.SUBMITTED
    vr.fee_note = ""
    vr.save()
    _note(vr, user, f"Fee payment submitted: reference {vr.payment_reference}, "
                    f"paid on {payment_date:%d %b %Y}.")
    return vr


@transaction.atomic
def review_payment(vr_id, user, action, note=""):
    """action: confirm | reject (officer/admin acting on the request) | waive (admin only)."""
    FS = VerificationRequest.FeeStatus
    vr = VerificationRequest.objects.select_for_update().get(pk=vr_id)
    if not can_act_on(user, vr):
        raise PermissionDenied("This request is assigned to another officer.")
    if not vr.is_open:
        raise serializers.ValidationError({"detail": ["The request is closed."]})
    note = (note or "").strip()

    if action == "confirm":
        if vr.fee_status != FS.SUBMITTED:
            raise serializers.ValidationError({"detail": ["There is no submitted payment to confirm."]})
        vr.fee_status = FS.PAID
        text = f"Fee payment confirmed (reference {vr.payment_reference})."
    elif action == "reject":
        if vr.fee_status != FS.SUBMITTED:
            raise serializers.ValidationError({"detail": ["There is no submitted payment to reject."]})
        if not note:
            raise serializers.ValidationError({"note": ["Tell the applicant why the payment was not accepted."]})
        vr.fee_status = FS.UNPAID
        text = f"Fee payment not accepted (reference {vr.payment_reference})."
    elif action == "waive":
        if user.role != "admin":
            raise PermissionDenied("Only an administrator can waive the fee.")
        if vr.fee_status not in (FS.UNPAID, FS.SUBMITTED):
            raise serializers.ValidationError({"detail": ["There is no outstanding fee to waive."]})
        if not note:
            raise serializers.ValidationError({"note": ["Give a reason for waiving the fee."]})
        vr.fee_status = FS.WAIVED
        text = "Fee waived."
    else:
        raise serializers.ValidationError({"action": ["Unknown action."]})

    vr.fee_note = note
    vr.save()
    _note(vr, user, text + (f" Note: {note}" if note else ""))
    notify.payment_reviewed(vr, action, note)
    return vr


# ── Documents ───────────────────────────────────────────────────────────────

# extension → (content type, accepted file signatures)
ALLOWED_DOCUMENT_TYPES = {
    ".pdf":  ("application/pdf", (b"%PDF",)),
    ".jpg":  ("image/jpeg", (b"\xff\xd8\xff",)),
    ".jpeg": ("image/jpeg", (b"\xff\xd8\xff",)),
    ".png":  ("image/png", (b"\x89PNG\r\n\x1a\n",)),
}


def can_view_documents(user, vr):
    return user.role in ("officer", "admin") or vr.applicant_id == user.id


def can_upload_document(user, vr):
    if not vr.is_open:
        return False
    return vr.applicant_id == user.id or can_act_on(user, vr)


def can_delete_document(user, doc):
    vr = doc.request
    # Uploader can remove their own file while the request is open and not yet inspected
    if not vr.is_open or doc.uploaded_by_id != user.id:
        return False
    inspection = getattr(vr, "inspection", None)
    return not (inspection and inspection.status == Inspection.Status.COMPLETED)


@transaction.atomic
def add_document(vr_id, user, doc_type, upload):
    vr = VerificationRequest.objects.select_for_update().get(pk=vr_id)
    if not can_upload_document(user, vr):
        raise PermissionDenied("You can't add documents to this request.")
    if vr.documents.count() >= settings.DOCUMENT_MAX_PER_REQUEST:
        raise serializers.ValidationError(
            {"file": [f"A request can have at most {settings.DOCUMENT_MAX_PER_REQUEST} documents."]})

    name = Path(upload.name).name[:255]
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_DOCUMENT_TYPES:
        raise serializers.ValidationError({"file": ["Only PDF, JPG and PNG files are allowed."]})
    if upload.size > settings.DOCUMENT_MAX_MB * 1024 * 1024:
        raise serializers.ValidationError(
            {"file": [f"The file is larger than {settings.DOCUMENT_MAX_MB} MB."]})
    if upload.size == 0:
        raise serializers.ValidationError({"file": ["The file is empty."]})

    content_type, signatures = ALLOWED_DOCUMENT_TYPES[ext]
    head = upload.read(8)
    upload.seek(0)
    if not any(head.startswith(sig) for sig in signatures):
        raise serializers.ValidationError(
            {"file": ["The file content doesn't match its extension. Upload a real PDF, JPG or PNG."]})

    return RequestDocument.objects.create(
        request=vr, doc_type=doc_type, file=upload, original_name=name,
        content_type=content_type, size=upload.size, uploaded_by=user,
    )
