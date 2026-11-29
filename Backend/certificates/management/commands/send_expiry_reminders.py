from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from certificates.reminders import send_due_reminders


class Command(BaseCommand):
    help = (
        "Email owners whose verification certificates are about to expire "
        "(stages from CERTIFICATE_REMINDER_DAYS) or have just expired. Run once a day."
    )

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true",
                            help="Only list who would be emailed; send and record nothing.")
        parser.add_argument("--today", help="Pretend today is this date (YYYY-MM-DD), for testing.")

    def handle(self, *args, **options):
        if options["today"]:
            try:
                today = date.fromisoformat(options["today"])
            except ValueError as exc:
                raise CommandError("--today must look like 2027-11-01") from exc
        else:
            today = timezone.localdate()

        if not settings.EMAIL_NOTIFICATIONS_ENABLED and not options["dry_run"]:
            self.stdout.write(self.style.WARNING(
                "EMAIL_NOTIFICATIONS_ENABLED is off - nothing sent. Use --dry-run to preview."))
            return

        self.stdout.write(f"Checking certificates for {today:%d %b %Y} "
                          f"(reminders at {settings.CERTIFICATE_REMINDER_DAYS} days + expired)")
        sent, failed, due = send_due_reminders(today, dry_run=options["dry_run"])

        for item in due:
            c = item.certificate
            label = "expired" if item.stage == "expired" else f"{item.days_left} days left"
            mark = ("WOULD SEND" if options["dry_run"]
                    else "SENT" if item in sent else "FAILED")
            self.stdout.write(f"  [{mark}] {c.certificate_number} ({label}) -> "
                              f"{c.request.applicant.email}")

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS(f"Dry run: {len(due)} reminder(s) due."))
        else:
            style = self.style.SUCCESS if not failed else self.style.WARNING
            self.stdout.write(style(f"Sent {len(sent)}, failed {len(failed)} "
                                    f"(failed ones are retried on the next run)."))
