from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from notifications.i18n import tr
from notifications.sms import deliver, normalize_phone


class Command(BaseCommand):
    help = "Send a test SMS to check SMS_BACKEND settings. Usage: send_test_sms +919876543210 [--hindi]"

    def add_arguments(self, parser):
        parser.add_argument("number")
        parser.add_argument("--hindi", action="store_true", help="Send the Hindi (Unicode) text")

    def handle(self, *args, **options):
        number = normalize_phone(options["number"])
        if not number:
            raise CommandError("Not a valid mobile number. Use e.g. 9876543210 or +919876543210.")
        text = tr("hi" if options["hindi"] else "en",
                  "MeasureSure test SMS. If you received this, SMS notifications work.")
        self.stdout.write(f"Backend: {settings.SMS_BACKEND}   To: {number}")
        try:
            deliver(number, text)
        except Exception as exc:
            raise CommandError(f"Sending failed: {exc}") from exc
        if settings.SMS_BACKEND == "console":
            self.stdout.write(self.style.WARNING(
                "Console backend: the SMS was printed above, not sent. Set SMS_BACKEND in .env."))
        else:
            self.stdout.write(self.style.SUCCESS("Sent."))
