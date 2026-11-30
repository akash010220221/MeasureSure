"""
One-time codes (OTP) for registration, forgot-password and (optionally) sign-in.

Flow
  1. `start(user, purpose)` creates a challenge, emails a 6-digit code and
     returns the public part the client needs (`challenge`, masked email, timers).
  2. The client posts `challenge` + `code` to /api/auth/otp/verify/ →
     `verify()` returns the user once the code matches.

Safeguards
  * only an HMAC of the code is stored (keyed with SECRET_KEY and the challenge),
  * a code expires after OTP_TTL_SECONDS and allows OTP_MAX_ATTEMPTS wrong guesses,
  * a new code can be sent after OTP_RESEND_COOLDOWN_SECONDS, at most OTP_MAX_SENDS
    times per challenge, and starting again needs the password,
  * starting a new challenge cancels the user's previous open ones of that purpose,
  * a challenge works once.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .emails import send_otp_email
from .models import OneTimeCode


class OtpError(Exception):
    """Carries an API error code ("otp_invalid", "otp_expired", …) and a message."""

    def __init__(self, code, message, **extra):
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra


@dataclass
class Verified:
    user: object
    purpose: str


def _new_code():
    return "".join(secrets.choice("0123456789") for _ in range(settings.OTP_LENGTH))


def _hash(challenge, code):
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"{challenge}:{code}".encode(), hashlib.sha256).hexdigest()


def mask_email(email):
    """'asha.rao@example.com' → 'as••••••@example.com' (enough to recognise it)."""
    local, _, domain = email.partition("@")
    keep = 1 if len(local) <= 3 else 2
    return f"{local[:keep]}{'•' * max(3, len(local) - keep)}@{domain}"


def public_info(otp, user):
    """What the client is told about a challenge (never the code)."""
    now = timezone.now()
    resend_in = max(0, settings.OTP_RESEND_COOLDOWN_SECONDS - int((now - otp.last_sent_at).total_seconds()))
    return {
        "otp_required": True,
        "purpose": "verify_email" if otp.purpose == OneTimeCode.Purpose.REGISTER else otp.purpose,
        "challenge": otp.challenge,
        "email_hint": mask_email(user.email),
        "expires_in": max(0, int((otp.expires_at - now).total_seconds())),
        "resend_in": resend_in,
        "resends_left": max(0, settings.OTP_MAX_SENDS - otp.sends),
        "code_length": settings.OTP_LENGTH,
    }


def start(user, purpose):
    """Create a challenge for `user`, email the code (after commit) and return public info."""
    now = timezone.now()
    with transaction.atomic():
        # Only one open challenge per user and purpose; also tidy up old rows
        OneTimeCode.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(used_at=now)
        OneTimeCode.objects.filter(user=user, created_at__lt=now - timedelta(days=1)).delete()

        challenge = secrets.token_urlsafe(32)
        code = _new_code()
        otp = OneTimeCode.objects.create(
            user=user, purpose=purpose, challenge=challenge, code_hash=_hash(challenge, code),
            last_sent_at=now, expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
        )
        send_otp_email(user, code, purpose)
    return public_info(otp, user)


def _open_challenge(challenge, lock=False):
    qs = OneTimeCode.objects.select_related("user")
    if lock:
        qs = qs.select_for_update()
    # Reset codes are checked by email only (verify_reset) and can never open a session here
    otp = (qs.filter(challenge=str(challenge or "")[:64], used_at__isnull=True)
           .exclude(purpose=OneTimeCode.Purpose.RESET).first())
    if otp is None or not otp.user.is_active:
        raise OtpError("otp_session_invalid",
                       "This verification step has expired. Please sign in again to get a new code.")
    return otp


def resend(challenge):
    """Email a fresh code for an open challenge (same challenge, new code)."""
    with transaction.atomic():
        otp = _open_challenge(challenge, lock=True)
        now = timezone.now()
        wait = settings.OTP_RESEND_COOLDOWN_SECONDS - int((now - otp.last_sent_at).total_seconds())
        if wait > 0:
            raise OtpError("otp_resend_wait", f"Please wait {wait} seconds before asking for a new code.",
                           resend_in=wait)
        if otp.sends >= settings.OTP_MAX_SENDS:
            raise OtpError("otp_resend_limit",
                           "Too many codes requested. Please sign in again to get a new code.")
        code = _new_code()
        otp.code_hash = _hash(otp.challenge, code)
        otp.attempts = 0
        otp.sends += 1
        otp.last_sent_at = now
        otp.expires_at = now + timedelta(seconds=settings.OTP_TTL_SECONDS)
        otp.save(update_fields=["code_hash", "attempts", "sends", "last_sent_at", "expires_at"])
        send_otp_email(otp.user, code, otp.purpose)
    return public_info(otp, otp.user)


def _digits(code):
    return "".join(ch for ch in str(code or "") if ch.isdigit())


def _check(otp, code):
    """
    Compare `code` with a locked, open OneTimeCode. Returns None on success (and closes
    it) or the OtpError to raise. Must run inside transaction.atomic(); the caller
    raises after the block so a wrong guess is still counted.
    """
    now = timezone.now()
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        return OtpError("otp_locked", "Too many incorrect codes. Request a new code.", attempts_left=0)
    if now >= otp.expires_at:
        return OtpError("otp_expired", "This code has expired. Request a new code.")
    if len(code) != settings.OTP_LENGTH or not hmac.compare_digest(otp.code_hash, _hash(otp.challenge, code)):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        left = max(0, settings.OTP_MAX_ATTEMPTS - otp.attempts)
        if left == 0:
            return OtpError("otp_locked", "Too many incorrect codes. Request a new code.", attempts_left=0)
        return OtpError("otp_invalid", "That code is not correct. Please check it and try again.",
                        attempts_left=left)
    otp.used_at = now
    otp.save(update_fields=["used_at"])
    return None


def verify(challenge, code):
    """
    Check `code` for an open challenge (registration / sign-in). Returns
    Verified(user, purpose) and closes the challenge on success; raises OtpError otherwise.
    """
    with transaction.atomic():
        otp = _open_challenge(challenge, lock=True)
        error = _check(otp, _digits(code))
    if error:
        raise error
    return Verified(user=otp.user, purpose=otp.purpose)


# ── Forgot password ─────────────────────────────────────────────────────────
# No challenge goes to the client here: the code is checked against the email,
# and every answer looks the same whether or not an account exists.

RESET_INVALID = "That code is not correct or has expired. Check it, or request a new code."


def reset_public_info(email):
    return {
        "email_hint": mask_email(email),
        "expires_in": settings.OTP_TTL_SECONDS,
        "resend_in": settings.OTP_RESEND_COOLDOWN_SECONDS,
        "code_length": settings.OTP_LENGTH,
    }


def start_reset(email):
    """Email a reset code if an active account exists (respecting cooldown / hourly cap)."""
    from django.contrib.auth import get_user_model

    user = get_user_model().objects.filter(email=email, is_active=True).first()
    if user is None:
        return
    now = timezone.now()
    recent = OneTimeCode.objects.filter(user=user, purpose=OneTimeCode.Purpose.RESET,
                                        created_at__gte=now - timedelta(hours=1))
    if recent.count() >= settings.OTP_RESET_MAX_PER_HOUR:
        return
    if recent.filter(last_sent_at__gt=now - timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS)).exists():
        return  # the code sent moments ago is still on its way
    start(user, OneTimeCode.Purpose.RESET)


def verify_reset(email, code):
    """Return the user for a correct reset code, else raise one uniform OtpError."""
    with transaction.atomic():
        otp = (OneTimeCode.objects.select_for_update().select_related("user")
               .filter(user__email=email, user__is_active=True, purpose=OneTimeCode.Purpose.RESET,
                       used_at__isnull=True)
               .order_by("-created_at").first())
        error = _check(otp, _digits(code)) if otp else True
    if error:
        raise OtpError("otp_invalid", RESET_INVALID)
    return otp.user
