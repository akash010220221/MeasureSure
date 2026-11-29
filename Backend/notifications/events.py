"""
Notification events — one function per thing that happens in the workflow.
Each builds the email content and queues it; sending happens after commit.
"""

from django.conf import settings
from django.utils import timezone

from .mailer import EmailContent, queue_email


def _name(user):
    return (user.get_full_name() or user.username) if user else "—"


def _instrument(vr):
    i = vr.instrument
    return f"{i.name} (Serial No. {i.serial_number})"


def _when(dt):
    return timezone.localtime(dt).strftime("%d %b %Y, %I:%M %p")


def _date(d):
    return d.strftime("%d %b %Y")


def _track_url(vr):
    return f"{settings.FRONTEND_URL}/track?id={vr.pk}"


def _officer_url(vr):
    return f"{settings.FRONTEND_URL}/officer/requests/{vr.pk}"


# ── Applicant ───────────────────────────────────────────────────────────────

def request_submitted(vr):
    queue_email("request_submitted", vr.applicant, EmailContent(
        subject=f"Application {vr.reference} received",
        heading="We have received your verification application",
        intro="Thank you. Your application has been submitted and is waiting for an officer to review it.",
        details=[
            ("Reference", vr.reference),
            ("Instrument", _instrument(vr)),
            ("Submitted on", _when(vr.created_at)),
            ("Status", "Submitted"),
        ],
        action_label="Track your application", action_url=_track_url(vr),
        outro="We will email you whenever the status of your application changes.",
    ), request=vr)


def status_changed(vr, to_status, remarks=""):
    """Email the applicant about a status change made by an officer."""
    base = [("Reference", vr.reference), ("Instrument", _instrument(vr))]
    track = dict(action_label="View application", action_url=_track_url(vr))
    note = f"Officer's remarks: {remarks}" if remarks else ""

    if to_status == "under_review":
        content = EmailContent(
            subject=f"{vr.reference} is under review",
            heading="Your application is now under review",
            intro="A verification officer has started reviewing your application.",
            details=base + [("Handling officer", _name(vr.assigned_officer))],
            note=note, **track,
        )

    elif to_status == "inspection_scheduled":
        insp = vr.inspection
        content = EmailContent(
            subject=f"Inspection scheduled for {vr.reference}",
            heading="An inspection has been scheduled",
            intro="Please make sure the instrument is available and accessible at the time below.",
            details=base + [
                ("Date & time", _when(insp.scheduled_at)),
                ("Location", insp.location or "—"),
                ("Inspecting officer", _name(insp.officer)),
            ],
            note=note,
            outro="Keep the instrument clean and in its normal place of use. Do not break or "
                  "remove any existing seals before the inspection.",
            **track,
        )

    elif to_status == "approved":
        cert = vr.certificate
        content = EmailContent(
            subject=f"{vr.reference} approved — certificate {cert.certificate_number} issued",
            heading="Your instrument has been verified",
            intro="Good news! Your instrument passed inspection and your application has been "
                  "approved. Your verification certificate has been issued.",
            details=base + [
                ("Certificate No.", cert.certificate_number),
                ("Valid from", _date(cert.valid_from)),
                ("Valid until", _date(cert.valid_until)),
            ],
            note=note,
            action_label="Download your certificate", action_url=_track_url(vr),
            outro=f"Anyone can check this certificate at {settings.FRONTEND_URL}/verify-certificate "
                  f"or by scanning the QR code on it. Please apply for re-verification before "
                  f"{_date(cert.valid_until)}.",
            tone="success",
        )

    elif to_status == "rejected":
        content = EmailContent(
            subject=f"{vr.reference} was not approved",
            heading="Your application was not approved",
            intro="After review, your verification application could not be approved.",
            details=base,
            note=f"Reason: {remarks}" if remarks else "",
            outro="You can correct the issue and submit a new application for this instrument "
                  "from your dashboard.",
            tone="danger", **track,
        )
    else:
        return

    queue_email(f"status_{to_status}", vr.applicant, content, request=vr)


def certificate_revoked(cert):
    vr = cert.request
    queue_email("certificate_revoked", vr.applicant, EmailContent(
        subject=f"Certificate {cert.certificate_number} has been revoked",
        heading="Your verification certificate has been revoked",
        intro="The certificate below is no longer valid. The public verification page now shows it as revoked.",
        details=[
            ("Certificate No.", cert.certificate_number),
            ("Instrument", _instrument(vr)),
            ("Revoked on", _when(cert.revoked_at)),
        ],
        note=f"Reason: {cert.revoke_reason}",
        action_label="Apply for re-verification", action_url=f"{settings.FRONTEND_URL}/dashboard",
        outro="If you believe this is a mistake, please contact the Legal Metrology office.",
        tone="danger",
    ), request=vr)


# ── Officers ────────────────────────────────────────────────────────────────

def officer_assigned(vr, officer, previous, by):
    """An admin assigned (or reassigned) a request. Self-claims send nothing."""
    if officer is not None and officer != by:
        details = [
            ("Reference", vr.reference),
            ("Instrument", _instrument(vr)),
            ("Applicant", _name(vr.applicant)),
            ("Current status", vr.get_status_display()),
            ("Assigned by", _name(by)),
        ]
        inspection = getattr(vr, "inspection", None)
        if inspection and inspection.status == "scheduled":
            details.append(("Inspection", f"{_when(inspection.scheduled_at)} at {inspection.location or '—'}"))
        queue_email("officer_assigned", officer, EmailContent(
            subject=f"{vr.reference} has been assigned to you",
            heading="A verification request has been assigned to you",
            intro="You are now the handling officer for this request.",
            details=details,
            action_label="Open in Officer Desk", action_url=_officer_url(vr),
        ), request=vr)

    if previous is not None and previous != by and previous != officer:
        queue_email("officer_unassigned", previous, EmailContent(
            subject=f"{vr.reference} is no longer assigned to you",
            heading="A request has been reassigned",
            intro=(f"{vr.reference} has been reassigned to {_name(officer)}."
                   if officer else f"{vr.reference} has been unassigned from you."),
            details=[("Reference", vr.reference), ("Instrument", _instrument(vr)),
                     ("Changed by", _name(by))],
            outro="No further action is needed from you on this request.",
            tone="warning",
        ), request=vr)


# -- Certificate expiry (sent by the daily send_expiry_reminders job) ---------

def expiry_reminder_content(cert, stage, days_left):
    """Email content for an expiry reminder; the caller sends it synchronously."""
    vr = cert.request
    details = [
        ("Certificate No.", cert.certificate_number),
        ("Instrument", _instrument(vr)),
        ("Valid until", _date(cert.valid_until)),
    ]
    apply = dict(action_label="Apply for re-verification",
                 action_url=f"{settings.FRONTEND_URL}/dashboard")

    if stage == "expired":
        return EmailContent(
            subject=f"Certificate {cert.certificate_number} has expired",
            heading="Your verification certificate has expired",
            intro="The instrument below is no longer covered by a valid verification "
                  "certificate. Using an unverified weighing or measuring instrument in trade "
                  "is not permitted - please apply for re-verification as soon as possible.",
            details=details, tone="danger", **apply,
        )

    when = "today" if days_left == 0 else ("tomorrow" if days_left == 1 else f"in {days_left} days")
    return EmailContent(
        subject=f"Certificate {cert.certificate_number} expires {when}",
        heading=f"Your verification certificate expires {when}",
        intro="Please apply for re-verification before the expiry date so the instrument "
              "can be inspected in time and stays legally usable.",
        details=details + [("Days remaining", str(days_left))],
        outro="From your dashboard, click \"Request Re-verification\" next to this instrument - "
              "your instrument details are already filled in.",
        tone="warning" if days_left <= 7 else "info", **apply,
    )


# -- Phase 2: withdraw, reschedule, payment -----------------------------------

def request_withdrawn(vr, reason=""):
    note = f"Reason given: {reason}" if reason else ""
    queue_email("request_withdrawn", vr.applicant, EmailContent(
        subject=f"{vr.reference} has been withdrawn",
        heading="Your application has been withdrawn",
        intro="As you requested, this verification application has been withdrawn. "
              "Any scheduled inspection has been cancelled.",
        details=[("Reference", vr.reference), ("Instrument", _instrument(vr))],
        note=note,
        outro="You can submit a new application for this instrument at any time from your dashboard.",
    ), request=vr)
    if vr.assigned_officer:
        queue_email("request_withdrawn_officer", vr.assigned_officer, EmailContent(
            subject=f"{vr.reference} was withdrawn by the applicant",
            heading="A request assigned to you was withdrawn",
            intro="The applicant withdrew this request. No further action is needed, and any "
                  "scheduled inspection has been cancelled.",
            details=[("Reference", vr.reference), ("Instrument", _instrument(vr)),
                     ("Applicant", _name(vr.applicant))],
            note=note, tone="warning",
        ), request=vr)


def inspection_rescheduled(vr, old_time, reason=""):
    insp = vr.inspection
    queue_email("inspection_rescheduled", vr.applicant, EmailContent(
        subject=f"Inspection for {vr.reference} rescheduled",
        heading="Your inspection has been rescheduled",
        intro="The officer has changed the date or place of the inspection. Please make sure "
              "the instrument is available at the new time.",
        details=[
            ("Reference", vr.reference),
            ("Instrument", _instrument(vr)),
            ("New date & time", _when(insp.scheduled_at)),
            ("Previously", _when(old_time)),
            ("Location", insp.location or "-"),
            ("Inspecting officer", _name(insp.officer)),
        ],
        note=f"Reason: {reason}" if reason else "",
        action_label="View application", action_url=_track_url(vr), tone="warning",
    ), request=vr)


def payment_reviewed(vr, action, note=""):
    if action == "confirm":
        content = EmailContent(
            subject=f"Fee payment confirmed for {vr.reference}",
            heading="We have received your fee payment",
            intro="Your payment has been confirmed. The officer can now schedule the inspection.",
            details=[("Reference", vr.reference), ("Amount", f"Rs. {vr.fee_amount}"),
                     ("Payment reference", vr.payment_reference)],
            tone="success",
        )
    elif action == "reject":
        content = EmailContent(
            subject=f"Fee payment for {vr.reference} could not be confirmed",
            heading="Your payment could not be confirmed",
            intro="The officer could not match your payment. Please check the details and "
                  "submit the correct challan / UTR number again.",
            details=[("Reference", vr.reference), ("Amount due", f"Rs. {vr.fee_amount}"),
                     ("Reference you entered", vr.payment_reference)],
            note=f"Officer's note: {note}" if note else "", tone="danger",
        )
    else:  # waive
        content = EmailContent(
            subject=f"Fee waived for {vr.reference}",
            heading="The verification fee has been waived",
            intro="No payment is needed for this application.",
            details=[("Reference", vr.reference)],
            note=f"Note: {note}" if note else "", tone="success",
        )
    queue_email(f"payment_{action}", vr.applicant,
                EmailContent(**{**content.__dict__, "action_label": "View application",
                                "action_url": _track_url(vr)}), request=vr)
