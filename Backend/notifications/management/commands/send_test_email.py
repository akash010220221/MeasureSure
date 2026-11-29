from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Send a test email to check the SMTP settings in .env. Usage: send_test_email you@example.com"

    def add_arguments(self, parser):
        parser.add_argument("to", help="Address to send the test email to")

    def handle(self, *args, **options):
        to = options["to"]
        self.stdout.write(f"Backend : {settings.EMAIL_BACKEND}")
        self.stdout.write(f"Host    : {settings.EMAIL_HOST or '-'}:{settings.EMAIL_PORT} "
                          f"(TLS={settings.EMAIL_USE_TLS}, SSL={settings.EMAIL_USE_SSL})")
        self.stdout.write(f"From    : {settings.DEFAULT_FROM_EMAIL}")
        self.stdout.write(f"To      : {to}")
        try:
            send_mail(
                "[MeasureSure] Test email",
                "If you can read this, MeasureSure email notifications are configured correctly.",
                settings.DEFAULT_FROM_EMAIL,
                [to],
                fail_silently=False,
            )
        except Exception as exc:
            raise CommandError(f"Sending failed: {exc}") from exc
        if "console" in settings.EMAIL_BACKEND:
            self.stdout.write(self.style.WARNING(
                "Console backend: the email was printed above, not delivered. "
                "Set EMAIL_HOST etc. in .env to send real email."))
        else:
            self.stdout.write(self.style.SUCCESS("Sent. Check the inbox (and spam folder)."))
