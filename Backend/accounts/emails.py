"""Account emails: verification, password reset and password-changed notice."""

from django.conf import settings
from django.utils import timezone

from notifications.i18n import lang_of, tr
from notifications.mailer import EmailContent, queue_email

from .security import make_email_verification_token, make_password_reset_link_parts


def _duration(lang, seconds):
    hours = round(seconds / 3600)
    if hours <= 1:
        return tr(lang, "1 hour")
    if hours % 24 == 0:
        return tr(lang, "{n} days", n=hours // 24)
    return tr(lang, "{n} hours", n=hours)


def send_verification_email(user):
    L = lang_of(user)
    link = f"{settings.FRONTEND_URL}/verify-email/{make_email_verification_token(user)}"
    queue_email("email_verification", user, EmailContent(
        subject=tr(L, "Verify your email address"),
        heading=tr(L, "Confirm your email to activate your account"),
        intro=tr(L, "Thanks for registering with MeasureSure. Please confirm that this email address "
                    "belongs to you. You can sign in once it is verified."),
        action_label=tr(L, "Verify my email"), action_url=link,
        outro=tr(L, "This link expires in {duration}. If you did not create an account, you can ignore "
                    "this email.", duration=_duration(L, settings.EMAIL_VERIFICATION_MAX_AGE)),
    ), sensitive=True, force=True)


def send_otp_email(user, code, purpose):
    """The one-time code for registration ("register"), forgot password ("reset_password")
    or sign-in ("login")."""
    L = lang_of(user)
    minutes = max(1, round(settings.OTP_TTL_SECONDS / 60))
    if purpose == "register":
        content = EmailContent(
            subject=tr(L, "Your MeasureSure verification code"),
            heading=tr(L, "Verify your email address"),
            intro=tr(L, "Thanks for registering with MeasureSure. Enter this code to verify your email "
                        "address and activate your account."),
            code=code,
            outro=tr(L, "The code expires in {minutes} minutes. If you did not create an account, you "
                        "can ignore this email.", minutes=minutes),
        )
    elif purpose == "reset_password":
        content = EmailContent(
            subject=tr(L, "Your MeasureSure password reset code"),
            heading=tr(L, "Reset your MeasureSure password"),
            intro=tr(L, "We received a request to reset the password for your account. Enter this code "
                        "on the Forgot Password page to choose a new password."),
            code=code,
            outro=tr(L, "The code expires in {minutes} minutes. Never share it. If you did not ask for "
                        "this, ignore this email - your password will not change.", minutes=minutes),
            tone="warning",
        )
    else:
        content = EmailContent(
            subject=tr(L, "Your MeasureSure sign-in code"),
            heading=tr(L, "Your sign-in code"),
            intro=tr(L, "Someone (hopefully you) entered your password to sign in to MeasureSure. Enter "
                        "this code to finish signing in."),
            code=code,
            outro=tr(L, "The code expires in {minutes} minutes. Never share it - MeasureSure staff will "
                        "never ask for it. If this wasn't you, change your password straight away.",
                     minutes=minutes),
            tone="warning",
        )
    kind = {"register": "email_verification_code", "reset_password": "password_reset_code"}.get(
        purpose, "login_code")
    queue_email(kind, user, content, sensitive=True, force=True)


def send_password_reset_email(user):
    L = lang_of(user)
    uid, token = make_password_reset_link_parts(user)
    link = f"{settings.FRONTEND_URL}/reset-password/{uid}/{token}"
    queue_email("password_reset", user, EmailContent(
        subject=tr(L, "Reset your password"),
        heading=tr(L, "Reset your MeasureSure password"),
        intro=tr(L, "We received a request to reset the password for your account. Click the button "
                    "below to choose a new password."),
        action_label=tr(L, "Choose a new password"), action_url=link,
        outro=tr(L, "This link works once and expires in {duration}. If you did not ask for this, "
                    "ignore this email - your password will not change.",
                 duration=_duration(L, settings.PASSWORD_RESET_TIMEOUT)),
        tone="warning",
    ), sensitive=True, force=True)


def send_password_changed_email(user):
    L = lang_of(user)
    queue_email("password_changed", user, EmailContent(
        subject=tr(L, "Your password was changed"),
        heading=tr(L, "Your password has been changed"),
        intro=tr(L, "The password for your MeasureSure account was just changed, and you have been "
                    "signed out on all other devices."),
        details=[(tr(L, "Changed on"), timezone.localtime().strftime("%d %b %Y, %I:%M %p"))],
        action_label=tr(L, "Forgot your password?"),
        action_url=f"{settings.FRONTEND_URL}/forgot-password",
        outro=tr(L, "If you did not make this change, reset your password immediately using the "
                    "button above and contact the administrator."),
        tone="warning",
    ), force=True)
