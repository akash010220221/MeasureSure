"""
Low-level email sending.

Every notification goes through `queue_email`, which:
  * waits until the surrounding DB transaction commits (no email for a
    change that was rolled back),
  * renders one shared HTML + plain-text layout from structured content,
  * never raises — a mail-server problem must not break approving a request —
    and records the outcome in EmailLog.
"""

import logging
from dataclasses import dataclass, field

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.template.loader import render_to_string

from .i18n import lang_of, tr
from .models import EmailLog

logger = logging.getLogger("notifications")


@dataclass
class EmailContent:
    subject: str
    heading: str
    intro: str
    details: list = field(default_factory=list)      # [(label, value), ...]
    note: str = ""                                    # highlighted box, e.g. remarks
    code: str = ""                                    # one-time code, shown large
    action_label: str = ""
    action_url: str = ""
    outro: str = ""
    tone: str = "info"                                # info | success | warning | danger


TONE_COLORS = {"info": "#1a3a6b", "success": "#15803d", "warning": "#b45309", "danger": "#b91c1c"}


def _render(user, content: EmailContent):
    lang = lang_of(user)
    name = user.first_name or user.get_full_name() or user.username
    ctx = {
        "c": content,
        "lang": lang,
        "accent": TONE_COLORS.get(content.tone, TONE_COLORS["info"]),
        "site_name": "MeasureSure",
        "frontend_url": settings.FRONTEND_URL,
        # layout text in the recipient's language
        "greeting": tr(lang, "Dear {name},", name=name),
        "regards": tr(lang, "Regards,"),
        "tagline": tr(lang, "Online Verification System for Weighing & Measuring Instruments"),
        "fallback_text": tr(lang, "If the button doesn't work, open:"),
        "footer_text": tr(lang, "This is an automated message from {site}. Please do not reply to this email.",
                          site="MeasureSure"),
    }
    text = render_to_string("notifications/email.txt", ctx)
    html = render_to_string("notifications/email.html", ctx)
    return text, html


def _backend_name():
    """'django.core.mail.backends.smtp.EmailBackend' → 'smtp'."""
    parts = settings.EMAIL_BACKEND.split(".")
    return parts[-2] if len(parts) >= 2 else settings.EMAIL_BACKEND


REDACTED_BODY = "[Not stored: this email contained a one-time security link or code.]"


def _send_now(kind, user, content, request_id, sensitive=False):
    to_email = user.email
    backend = _backend_name()
    text = ""
    try:
        text, html = _render(user, content)
        message = EmailMultiAlternatives(
            subject=f"[MeasureSure] {content.subject}",
            body=text,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
        )
        message.attach_alternative(html, "text/html")
        message.send(fail_silently=False)
    except Exception as exc:  # noqa: BLE001 — any mail failure is logged, never raised
        logger.exception("Email %s to %s failed", kind, to_email)
        if sensitive:
            text = REDACTED_BODY
        EmailLog.objects.create(
            kind=kind, recipient=user, to_email=to_email, subject=content.subject,
            body=text, request_id=request_id, status=EmailLog.Status.FAILED, error=str(exc),
            backend=backend,
        )
        return False
    EmailLog.objects.create(
        kind=kind, recipient=user, to_email=to_email, subject=content.subject,
        body=REDACTED_BODY if sensitive else text, request_id=request_id,
        status=EmailLog.Status.SENT, backend=backend,
    )
    if backend == "console":
        logger.warning(
            "Email %s to %s was only PRINTED (console backend), not delivered. "
            "Set EMAIL_HOST in .env and restart the server to send real email.", kind, to_email,
        )
    else:
        logger.info("Email %s sent to %s via %s", kind, to_email, backend)
    return True


def queue_email(kind, user, content: EmailContent, request=None, sensitive=False, force=False):
    """
    Send after the current transaction commits (immediately if none).
    sensitive=True: the body (with a reset/verification link) is not stored in EmailLog.
    force=True: send even when EMAIL_NOTIFICATIONS_ENABLED is off — for account
    emails (verification, password reset) that users can't do without.
    """
    if not (settings.EMAIL_NOTIFICATIONS_ENABLED or force):
        return
    if user is None or not user.email or not user.is_active:
        return
    request_id = request.pk if request is not None else None
    transaction.on_commit(lambda: _send_now(kind, user, content, request_id, sensitive))


def send_email_now(kind, user, content: EmailContent, request=None):
    """
    Send immediately (not on commit) and return True if the mail server accepted it.
    For batch jobs that must only record success, e.g. expiry reminders.
    """
    if not settings.EMAIL_NOTIFICATIONS_ENABLED:
        return False
    if user is None or not user.email or not user.is_active:
        return False
    return _send_now(kind, user, content, request.pk if request is not None else None)
