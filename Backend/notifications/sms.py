"""
SMS notifications.

Mirrors the email path: `queue_sms` sends after the DB transaction commits,
never raises, and records every attempt in SmsLog. A user receives SMS only
when they opted in (`sms_notifications`) and have a valid mobile number.

Backends (SMS_BACKEND in .env):
  console  - print to the runserver terminal (default; nothing is sent)
  locmem   - keep messages in `sms.outbox` (tests)
  fast2sms - Fast2SMS, India (https://www.fast2sms.com)
  twilio   - Twilio (international)
No extra packages are needed: providers are called with urllib.

India: commercial SMS must follow TRAI DLT rules (registered sender ID and
message templates). Register the texts in notifications/i18n.py with your
provider / DLT portal before going live.
"""

import base64
import json
import logging
import re
import sys
import urllib.parse
import urllib.request

from django.conf import settings
from django.db import transaction

logger = logging.getLogger("notifications")

outbox = []  # used by the locmem backend


# ── phone numbers ───────────────────────────────────────────────────────────

def normalize_phone(raw):
    """
    '+91 98765 43210', '098765 43210', '9876543210' → '+919876543210'.
    Other countries must be written with '+' and the country code.
    Returns None when the number can't be used.
    """
    if not raw:
        return None
    raw = str(raw).strip()
    digits = re.sub(r"\D", "", raw)
    if raw.startswith("+"):
        return f"+{digits}" if 10 <= len(digits) <= 15 else None
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 10 and digits[0] in "6789":   # Indian mobile numbers
        return f"+91{digits}"
    return None


def sms_number_for(user):
    """Where to text this user, or None (not opted in / no valid number / inactive)."""
    if user is None or not user.is_active or not getattr(user, "sms_notifications", False):
        return None
    return normalize_phone(getattr(user, "phone", ""))


# ── backends ────────────────────────────────────────────────────────────────

def _post(url, data, headers, form=False):
    body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    headers = {**headers, "Content-Type": "application/x-www-form-urlencoded" if form else "application/json"}
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=settings.SMS_TIMEOUT) as resp:  # noqa: S310 (fixed https URLs)
        payload = resp.read().decode("utf-8", "replace")
    return payload


def _send_fast2sms(number, text):
    if not number.startswith("+91"):
        raise ValueError("Fast2SMS only delivers to Indian (+91) numbers.")
    unicode_text = any(ord(c) > 127 for c in text)
    data = {
        "route": settings.FAST2SMS_ROUTE,
        "message": text,
        "language": "unicode" if unicode_text else "english",
        "numbers": number[3:],
    }
    if settings.FAST2SMS_SENDER_ID:
        data["sender_id"] = settings.FAST2SMS_SENDER_ID
    payload = _post("https://www.fast2sms.com/dev/bulkV2", data,
                    {"authorization": settings.FAST2SMS_API_KEY, "cache-control": "no-cache"})
    result = json.loads(payload or "{}")
    if not result.get("return"):
        raise RuntimeError(f"Fast2SMS refused the message: {result.get('message') or payload[:200]}")


def _send_twilio(number, text):
    sid, token = settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN
    auth = base64.b64encode(f"{sid}:{token}".encode()).decode()
    _post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
          {"To": number, "From": settings.TWILIO_FROM_NUMBER, "Body": text},
          {"Authorization": f"Basic {auth}"}, form=True)


def _send_console(number, text):
    message = f"\n----- SMS to {number} -----\n{text}\n-------------------------------\n"
    # Write UTF-8 bytes: Windows consoles on a legacy code page can't encode
    # Hindi, and print() would raise UnicodeEncodeError.
    try:
        sys.stdout.buffer.write(message.encode("utf-8"))
        sys.stdout.flush()
    except (AttributeError, ValueError):  # stdout without a byte buffer (e.g. captured)
        sys.stdout.write(message.encode("ascii", "backslashreplace").decode("ascii"))


def _send_locmem(number, text):
    outbox.append({"to": number, "text": text})


BACKENDS = {
    "console": _send_console,
    "locmem": _send_locmem,
    "fast2sms": _send_fast2sms,
    "twilio": _send_twilio,
}


def deliver(number, text):
    """Send one SMS with the configured backend (raises on failure)."""
    backend = BACKENDS.get(settings.SMS_BACKEND)
    if backend is None:
        raise ValueError(f"Unknown SMS_BACKEND '{settings.SMS_BACKEND}'. Use one of: {', '.join(BACKENDS)}")
    backend(number, text)


# ── queueing + logging ──────────────────────────────────────────────────────

def _send_now(kind, user, number, text, request_id):
    from .models import SmsLog  # local import keeps this module importable from models

    try:
        deliver(number, text)
    except Exception as exc:  # noqa: BLE001 — never break the workflow over an SMS
        logger.exception("SMS %s to %s failed", kind, number)
        SmsLog.objects.create(kind=kind, recipient=user, to_number=number, body=text,
                              request_id=request_id, status=SmsLog.Status.FAILED,
                              backend=settings.SMS_BACKEND, error=str(exc)[:1000])
        return False
    SmsLog.objects.create(kind=kind, recipient=user, to_number=number, body=text,
                          request_id=request_id, status=SmsLog.Status.SENT,
                          backend=settings.SMS_BACKEND)
    if settings.SMS_BACKEND == "console":
        logger.warning("SMS %s to %s was only PRINTED (SMS_BACKEND=console), not sent.", kind, number)
    return True


def queue_sms(kind, user, text, request=None):
    """Send after the current transaction commits, if SMS is on and the user opted in."""
    if not settings.SMS_ENABLED or not text:
        return
    number = sms_number_for(user)
    if not number:
        return
    request_id = request.pk if request is not None else None
    transaction.on_commit(lambda: _send_now(kind, user, number, text, request_id))


def send_sms_now(kind, user, text, request=None):
    """Synchronous variant for batch jobs; returns True if sent."""
    if not settings.SMS_ENABLED or not text:
        return False
    number = sms_number_for(user)
    if not number:
        return False
    return _send_now(kind, user, number, text, request.pk if request is not None else None)
