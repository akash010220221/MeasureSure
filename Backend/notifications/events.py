"""
Notification events — one function per thing that happens in the workflow.
Each builds the email in the recipient's preferred language and queues it;
sending happens after commit.
"""

from django.conf import settings
from django.utils import timezone

from .i18n import lang_of, tr
from .mailer import EmailContent, queue_email


def _name(user):
    return (user.get_full_name() or user.username) if user else "—"


def _instrument(vr, L):
    i = vr.instrument
    return tr(L, "{name} (Serial No. {serial})", name=i.name, serial=i.serial_number)


def _when(dt):
    return timezone.localtime(dt).strftime("%d %b %Y, %I:%M %p")


def _date(d):
    return d.strftime("%d %b %Y")


def _track_url(vr):
    return f"{settings.FRONTEND_URL}/track?id={vr.pk}"


def _officer_url(vr):
    return f"{settings.FRONTEND_URL}/officer/requests/{vr.pk}"


def _dashboard_url():
    return f"{settings.FRONTEND_URL}/dashboard"


# ── Applicant ───────────────────────────────────────────────────────────────

def request_submitted(vr):
    user = vr.applicant
    L = lang_of(user)
    t = lambda s, **k: tr(L, s, **k)  # noqa: E731
    queue_email("request_submitted", user, EmailContent(
        subject=t("Application {ref} received", ref=vr.reference),
        heading=t("We have received your verification application"),
        intro=t("Thank you. Your application has been submitted and is waiting for an officer to review it."),
        details=[
            (t("Reference"), vr.reference),
            (t("Instrument"), _instrument(vr, L)),
            (t("Submitted on"), _when(vr.created_at)),
            (t("Status"), t("Submitted")),
        ],
        action_label=t("Track your application"), action_url=_track_url(vr),
        outro=t("We will email you whenever the status of your application changes."),
    ), request=vr)


def status_changed(vr, to_status, remarks=""):
    """Email the applicant about a status change made by an officer."""
    user = vr.applicant
    L = lang_of(user)
    t = lambda s, **k: tr(L, s, **k)  # noqa: E731
    base = [(t("Reference"), vr.reference), (t("Instrument"), _instrument(vr, L))]
    track = dict(action_label=t("View application"), action_url=_track_url(vr))
    note = t("Officer's remarks: {remarks}", remarks=remarks) if remarks else ""

    if to_status == "under_review":
        content = EmailContent(
            subject=t("{ref} is under review", ref=vr.reference),
            heading=t("Your application is now under review"),
            intro=t("A verification officer has started reviewing your application."),
            details=base + [(t("Handling officer"), _name(vr.assigned_officer))],
            note=note, **track,
        )

    elif to_status == "inspection_scheduled":
        insp = vr.inspection
        content = EmailContent(
            subject=t("Inspection scheduled for {ref}", ref=vr.reference),
            heading=t("An inspection has been scheduled"),
            intro=t("Please make sure the instrument is available and accessible at the time below."),
            details=base + [
                (t("Date & time"), _when(insp.scheduled_at)),
                (t("Location"), insp.location or "—"),
                (t("Inspecting officer"), _name(insp.officer)),
            ],
            note=note,
            outro=t("Keep the instrument clean and in its normal place of use. Do not break or "
                    "remove any existing seals before the inspection."),
            **track,
        )

    elif to_status == "approved":
        cert = vr.certificate
        content = EmailContent(
            subject=t("{ref} approved - certificate {cert} issued", ref=vr.reference,
                      cert=cert.certificate_number),
            heading=t("Your instrument has been verified"),
            intro=t("Good news! Your instrument passed inspection and your application has been "
                    "approved. Your verification certificate has been issued."),
            details=base + [
                (t("Certificate No."), cert.certificate_number),
                (t("Valid from"), _date(cert.valid_from)),
                (t("Valid until"), _date(cert.valid_until)),
            ],
            note=note,
            action_label=t("Download your certificate"), action_url=_track_url(vr),
            outro=t("Anyone can check this certificate at {url} or by scanning the QR code on it. "
                    "Please apply for re-verification before {date}.",
                    url=f"{settings.FRONTEND_URL}/verify-certificate", date=_date(cert.valid_until)),
            tone="success",
        )

    elif to_status == "rejected":
        content = EmailContent(
            subject=t("{ref} was not approved", ref=vr.reference),
            heading=t("Your application was not approved"),
            intro=t("After review, your verification application could not be approved."),
            details=base,
            note=t("Reason: {reason}", reason=remarks) if remarks else "",
            outro=t("You can correct the issue and submit a new application for this instrument "
                    "from your dashboard."),
            tone="danger", **track,
        )
    else:
        return

    queue_email(f"status_{to_status}", user, content, request=vr)


def certificate_revoked(cert):
    vr = cert.request
    user = vr.applicant
    L = lang_of(user)
    t = lambda s, **k: tr(L, s, **k)  # noqa: E731
    queue_email("certificate_revoked", user, EmailContent(
        subject=t("Certificate {cert} has been revoked", cert=cert.certificate_number),
        heading=t("Your verification certificate has been revoked"),
        intro=t("The certificate below is no longer valid. The public verification page now shows it as revoked."),
        details=[
            (t("Certificate No."), cert.certificate_number),
            (t("Instrument"), _instrument(vr, L)),
            (t("Revoked on"), _when(cert.revoked_at)),
        ],
        note=t("Reason: {reason}", reason=cert.revoke_reason),
        action_label=t("Apply for re-verification"), action_url=_dashboard_url(),
        outro=t("If you believe this is a mistake, please contact the Legal Metrology office."),
        tone="danger",
    ), request=vr)


# ── Officers ────────────────────────────────────────────────────────────────

def officer_assigned(vr, officer, previous, by):
    """An admin assigned (or reassigned) a request. Self-claims send nothing."""
    if officer is not None and officer != by:
        L = lang_of(officer)
        t = lambda s, **k: tr(L, s, **k)  # noqa: E731
        details = [
            (t("Reference"), vr.reference),
            (t("Instrument"), _instrument(vr, L)),
            (t("Applicant"), _name(vr.applicant)),
            (t("Current status"), t(vr.get_status_display())),
            (t("Assigned by"), _name(by)),
        ]
        inspection = getattr(vr, "inspection", None)
        if inspection and inspection.status == "scheduled":
            details.append((t("Inspection"), t("{when} at {place}", when=_when(inspection.scheduled_at),
                                               place=inspection.location or "—")))
        queue_email("officer_assigned", officer, EmailContent(
            subject=t("{ref} has been assigned to you", ref=vr.reference),
            heading=t("A verification request has been assigned to you"),
            intro=t("You are now the handling officer for this request."),
            details=details,
            action_label=t("Open in Officer Desk"), action_url=_officer_url(vr),
        ), request=vr)

    if previous is not None and previous != by and previous != officer:
        L = lang_of(previous)
        t = lambda s, **k: tr(L, s, **k)  # noqa: E731
        queue_email("officer_unassigned", previous, EmailContent(
            subject=t("{ref} is no longer assigned to you", ref=vr.reference),
            heading=t("A request has been reassigned"),
            intro=(t("{ref} has been reassigned to {name}.", ref=vr.reference, name=_name(officer))
                   if officer else t("{ref} has been unassigned from you.", ref=vr.reference)),
            details=[(t("Reference"), vr.reference), (t("Instrument"), _instrument(vr, L)),
                     (t("Changed by"), _name(by))],
            outro=t("No further action is needed from you on this request."),
            tone="warning",
        ), request=vr)


# -- Certificate expiry (sent by the daily send_expiry_reminders job) ---------

def expiry_reminder_content(cert, stage, days_left):
    """Email content for an expiry reminder; the caller sends it synchronously."""
    vr = cert.request
    L = lang_of(vr.applicant)
    t = lambda s, **k: tr(L, s, **k)  # noqa: E731
    details = [
        (t("Certificate No."), cert.certificate_number),
        (t("Instrument"), _instrument(vr, L)),
        (t("Valid until"), _date(cert.valid_until)),
    ]
    apply = dict(action_label=t("Apply for re-verification"), action_url=_dashboard_url())

    if stage == "expired":
        return EmailContent(
            subject=t("Certificate {cert} has expired", cert=cert.certificate_number),
            heading=t("Your verification certificate has expired"),
            intro=t("The instrument below is no longer covered by a valid verification "
                    "certificate. Using an unverified weighing or measuring instrument in trade "
                    "is not permitted - please apply for re-verification as soon as possible."),
            details=details, tone="danger", **apply,
        )

    when = _expires_when(t, days_left)
    return EmailContent(
        subject=t("Certificate {cert} expires {when}", cert=cert.certificate_number, when=when),
        heading=t("Your verification certificate expires {when}", when=when),
        intro=t("Please apply for re-verification before the expiry date so the instrument "
                "can be inspected in time and stays legally usable."),
        details=details + [(t("Days remaining"), str(days_left))],
        outro=t("From your dashboard, click \"Request Re-verification\" next to this instrument - "
                "your instrument details are already filled in."),
        tone="warning" if days_left <= 7 else "info", **apply,
    )


def _expires_when(t, days_left):
    if days_left == 0:
        return t("today")
    if days_left == 1:
        return t("tomorrow")
    return t("in {n} days", n=days_left)



# -- Phase 2: withdraw, reschedule, payment -----------------------------------

def request_withdrawn(vr, reason=""):
    user = vr.applicant
    L = lang_of(user)
    t = lambda s, **k: tr(L, s, **k)  # noqa: E731
    queue_email("request_withdrawn", user, EmailContent(
        subject=t("{ref} has been withdrawn", ref=vr.reference),
        heading=t("Your application has been withdrawn"),
        intro=t("As you requested, this verification application has been withdrawn. "
                "Any scheduled inspection has been cancelled."),
        details=[(t("Reference"), vr.reference), (t("Instrument"), _instrument(vr, L))],
        note=t("Reason given: {reason}", reason=reason) if reason else "",
        outro=t("You can submit a new application for this instrument at any time from your dashboard."),
    ), request=vr)

    officer = vr.assigned_officer
    if officer:
        L = lang_of(officer)
        t = lambda s, **k: tr(L, s, **k)  # noqa: E731
        queue_email("request_withdrawn_officer", officer, EmailContent(
            subject=t("{ref} was withdrawn by the applicant", ref=vr.reference),
            heading=t("A request assigned to you was withdrawn"),
            intro=t("The applicant withdrew this request. No further action is needed, and any "
                    "scheduled inspection has been cancelled."),
            details=[(t("Reference"), vr.reference), (t("Instrument"), _instrument(vr, L)),
                     (t("Applicant"), _name(vr.applicant))],
            note=t("Reason given: {reason}", reason=reason) if reason else "", tone="warning",
        ), request=vr)


def inspection_rescheduled(vr, old_time, reason=""):
    insp = vr.inspection
    user = vr.applicant
    L = lang_of(user)
    t = lambda s, **k: tr(L, s, **k)  # noqa: E731
    queue_email("inspection_rescheduled", user, EmailContent(
        subject=t("Inspection for {ref} rescheduled", ref=vr.reference),
        heading=t("Your inspection has been rescheduled"),
        intro=t("The officer has changed the date or place of the inspection. Please make sure "
                "the instrument is available at the new time."),
        details=[
            (t("Reference"), vr.reference),
            (t("Instrument"), _instrument(vr, L)),
            (t("New date & time"), _when(insp.scheduled_at)),
            (t("Previously"), _when(old_time)),
            (t("Location"), insp.location or "-"),
            (t("Inspecting officer"), _name(insp.officer)),
        ],
        note=t("Reason: {reason}", reason=reason) if reason else "",
        action_label=t("View application"), action_url=_track_url(vr), tone="warning",
    ), request=vr)


def payment_reviewed(vr, action, note=""):
    user = vr.applicant
    L = lang_of(user)
    t = lambda s, **k: tr(L, s, **k)  # noqa: E731
    amount = f"Rs. {vr.fee_amount}"
    if action == "confirm":
        content = EmailContent(
            subject=t("Fee payment confirmed for {ref}", ref=vr.reference),
            heading=t("We have received your fee payment"),
            intro=t("Your payment has been confirmed. The officer can now schedule the inspection."),
            details=[(t("Reference"), vr.reference), (t("Amount"), amount),
                     (t("Payment reference"), vr.payment_reference)],
            tone="success",
        )
    elif action == "reject":
        content = EmailContent(
            subject=t("Fee payment for {ref} could not be confirmed", ref=vr.reference),
            heading=t("Your payment could not be confirmed"),
            intro=t("The officer could not match your payment. Please check the details and "
                    "submit the correct challan / UTR number again."),
            details=[(t("Reference"), vr.reference), (t("Amount due"), amount),
                     (t("Reference you entered"), vr.payment_reference)],
            note=t("Officer's note: {note}", note=note) if note else "", tone="danger",
        )
    else:  # waive
        content = EmailContent(
            subject=t("Fee waived for {ref}", ref=vr.reference),
            heading=t("The verification fee has been waived"),
            intro=t("No payment is needed for this application."),
            details=[(t("Reference"), vr.reference)],
            note=t("Note: {note}", note=note) if note else "", tone="success",
        )
    content.action_label = t("View application")
    content.action_url = _track_url(vr)
    queue_email(f"payment_{action}", user, content, request=vr)
