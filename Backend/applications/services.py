from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from certificates.services import issue_certificate
from notifications import events as notify
from inspections.models import Inspection

from .models import AssignmentChange, StatusChange, VerificationRequest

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
            vr = VerificationRequest.objects.create(applicant=applicant, instrument=instrument)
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
def complete_inspection(inspection_id, user, notes=""):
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
