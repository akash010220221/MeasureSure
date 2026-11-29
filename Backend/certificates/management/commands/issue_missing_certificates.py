from django.core.management.base import BaseCommand
from django.db import transaction

from applications.models import VerificationRequest
from certificates.services import issue_certificate


class Command(BaseCommand):
    help = (
        "Issue certificates for requests approved before certificates existed. "
        "Uses the officer who approved and the time of approval."
    )

    def handle(self, *args, **options):
        pending = VerificationRequest.objects.filter(
            status=VerificationRequest.Status.APPROVED, certificate__isnull=True
        )
        issued = skipped = 0
        for vr in pending:
            approval = vr.history.filter(to_status="approved").order_by("-created_at").first()
            if approval is None:
                self.stdout.write(self.style.WARNING(
                    f"{vr.reference}: no approval record in history, skipped"))
                skipped += 1
                continue
            with transaction.atomic():
                cert = issue_certificate(vr, issued_by=approval.changed_by,
                                         issued_at=approval.created_at)
            self.stdout.write(f"{vr.reference}: issued {cert.certificate_number}")
            issued += 1
        self.stdout.write(self.style.SUCCESS(f"Issued {issued}, skipped {skipped}."))
