"""Account emails: verification, password reset and password-changed notice."""

from django.conf import settings
from django.utils import timezone

from notifications.mailer import EmailContent, queue_email

from .security import make_email_verification_token, make_password_reset_link_parts


def _hours(seconds):
    hours = round(seconds / 3600)
    return "1 hour" if hours <= 1 else (f"{hours // 24} days" if hours % 24 == 0 else f"{hours} hours")


def send_verification_email(user):
    link = f"{settings.FRONTEND_URL}/verify-email/{make_email_verification_token(user)}"
    queue_email("email_verification", user, EmailContent(
        subject="Verify your email address",
        heading="Confirm your email to activate your account",
        intro="Thanks for registering with MeasureSure. Please confirm that this email address "
              "belongs to you. You can sign in once it is verified.",
        action_label="Verify my email", action_url=link,
        outro=f"This link expires in {_hours(settings.EMAIL_VERIFICATION_MAX_AGE)}. "
              f"If you did not create an account, you can ignore this email.",
    ), sensitive=True, force=True)


def send_password_reset_email(user):
    uid, token = make_password_reset_link_parts(user)
    link = f"{settings.FRONTEND_URL}/reset-password/{uid}/{token}"
    queue_email("password_reset", user, EmailContent(
        subject="Reset your password",
        heading="Reset your MeasureSure password",
        intro="We received a request to reset the password for your account. Click the button "
              "below to choose a new password.",
        action_label="Choose a new password", action_url=link,
        outro=f"This link works once and expires in {_hours(settings.PASSWORD_RESET_TIMEOUT)}. "
              f"If you did not ask for this, ignore this email - your password will not change.",
        tone="warning",
    ), sensitive=True, force=True)


def send_password_changed_email(user):
    queue_email("password_changed", user, EmailContent(
        subject="Your password was changed",
        heading="Your password has been changed",
        intro="The password for your MeasureSure account was just changed, and you have been "
              "signed out on all other devices.",
        details=[("Changed on", timezone.localtime().strftime("%d %b %Y, %I:%M %p"))],
        action_label="Forgot your password?",
        action_url=f"{settings.FRONTEND_URL}/forgot-password",
        outro="If you did not make this change, reset your password immediately using the "
              "button above and contact the administrator.",
        tone="warning",
    ), force=True)
