"""
Account-security helpers: verification / reset tokens, login lockout, and
signing a user out of every device.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.cache import cache
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

User = get_user_model()

_VERIFY_SALT = "accounts.email-verification"


# ── Email verification (signed, time-limited, tied to the address) ──────────

def make_email_verification_token(user):
    return signing.dumps({"u": user.pk, "e": user.email}, salt=_VERIFY_SALT)


def user_from_email_verification_token(token):
    """Return the user, or None if the token is invalid / expired / for an old address."""
    try:
        data = signing.loads(token, salt=_VERIFY_SALT, max_age=settings.EMAIL_VERIFICATION_MAX_AGE)
    except signing.BadSignature:  # includes SignatureExpired
        return None
    user = User.objects.filter(pk=data.get("u"), is_active=True).first()
    if user is None or user.email != data.get("e"):
        return None
    return user


# ── Password reset (Django's token: single-use, expires after PASSWORD_RESET_TIMEOUT) ──

def make_password_reset_link_parts(user):
    return urlsafe_base64_encode(force_bytes(user.pk)), default_token_generator.make_token(user)


def user_from_password_reset(uidb64, token):
    try:
        pk = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=pk, is_active=True)
    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        return None
    # The token embeds the password hash and last_login, so it stops working once used
    return user if default_token_generator.check_token(user, token) else None


# ── Sign out everywhere ─────────────────────────────────────────────────────

def revoke_all_refresh_tokens(user):
    """Blacklist every refresh token issued to the user (all devices)."""
    for token in OutstandingToken.objects.filter(user=user, blacklistedtoken__isnull=True):
        BlacklistedToken.objects.get_or_create(token=token)


# ── Login lockout after repeated wrong passwords ────────────────────────────

def _fail_key(email):
    return f"login-fail:{email.strip().lower()}"


def is_login_locked(email):
    return cache.get(_fail_key(email), 0) >= settings.LOGIN_FAILURE_LIMIT


def record_login_failure(email):
    key = _fail_key(email)
    # The window starts at the first failure and lasts LOGIN_LOCKOUT_MINUTES
    cache.add(key, 0, timeout=settings.LOGIN_LOCKOUT_MINUTES * 60)
    try:
        cache.incr(key)
    except ValueError:  # expired between add and incr
        cache.set(key, 1, timeout=settings.LOGIN_LOCKOUT_MINUTES * 60)


def clear_login_failures(email):
    cache.delete(_fail_key(email))
