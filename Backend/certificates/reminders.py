"""
Certificate expiry reminders.

`due_reminders(today)` decides which certificates need an email today;
`send_due_reminders(today)` sends them and records each stage so it is
never emailed twice. Run daily via `python manage.py send_expiry_reminders`.
"""

from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError

from applications.models import VerificationRequest
from notifications.events import expiry_reminder_content, expiry_reminder_sms
from notifications.mailer import send_email_now
from notifications.sms import send_sms_now

from .models import Certificate, CertificateReminder

EXPIRED = "expired"


@dataclass
class DueReminder:
    certificate: Certificate
    stage: str          # "30", "7", ... or "expired"
    days_left: int      # negative once expired


def _stage_for(days_left, already_sent):
    """The single most urgent stage that applies today and hasn't been sent, or None."""
    if days_left < 0:
        if -days_left > settings.CERTIFICATE_EXPIRED_NOTICE_WINDOW:
            return None
        return None if EXPIRED in already_sent else EXPIRED
    applicable = [d for d in settings.CERTIFICATE_REMINDER_DAYS if days_left <= d]
    if not applicable:
        return None
    stage = str(min(applicable))
    return None if stage in already_sent else stage


def due_reminders(today):
    horizon = max(settings.CERTIFICATE_REMINDER_DAYS, default=0)
    candidates = (
        Certificate.objects.filter(
            revoked_at__isnull=True,
            valid_until__lte=today + timedelta(days=horizon),
            valid_until__gte=today - timedelta(days=settings.CERTIFICATE_EXPIRED_NOTICE_WINDOW),
        )
        .select_related("request", "request__applicant", "request__instrument")
        .prefetch_related("reminders")
        .order_by("valid_until", "id")
    )

    due = []
    for cert in candidates:
        if cert.is_superseded:
            continue  # a newer certificate covers this instrument
        reapplied = VerificationRequest.objects.filter(
            instrument_id=cert.request.instrument_id,
            status__in=VerificationRequest.OPEN_STATUSES,
        ).exists()
        if reapplied:
            continue  # owner already applied for re-verification
        days_left = (cert.valid_until - today).days
        stage = _stage_for(days_left, {r.stage for r in cert.reminders.all()})
        if stage:
            due.append(DueReminder(cert, stage, days_left))
    return due


def _record(cert, stage):
    """Mark `stage` and every less urgent stage as done, so none fires later."""
    stages = {stage}
    if stage == EXPIRED:
        stages |= {str(d) for d in settings.CERTIFICATE_REMINDER_DAYS}
    else:
        stages |= {str(d) for d in settings.CERTIFICATE_REMINDER_DAYS if d > int(stage)}
    for s in stages:
        try:
            CertificateReminder.objects.get_or_create(certificate=cert, stage=s)
        except IntegrityError:
            pass  # another run recorded it at the same moment


def send_due_reminders(today, dry_run=False):
    """Returns (sent, failed, due) lists of DueReminder."""
    due = due_reminders(today)
    sent, failed = [], []
    if dry_run:
        return sent, failed, due
    for item in due:
        cert = item.certificate
        content = expiry_reminder_content(cert, item.stage, item.days_left)
        ok = send_email_now(f"certificate_expiry_{item.stage}", cert.request.applicant,
                            content, request=cert.request)
        if ok:
            _record(cert, item.stage)
            sent.append(item)
            # SMS is a bonus channel: its success doesn't decide whether the stage is done
            send_sms_now(f"certificate_expiry_{item.stage}", cert.request.applicant,
                         expiry_reminder_sms(cert, item.stage, item.days_left), request=cert.request)
        else:
            failed.append(item)  # not recorded: retried on the next run
    return sent, failed, due
