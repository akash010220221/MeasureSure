import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Certificate(models.Model):
    """
    Verification certificate issued when a request is approved.

    The instrument / owner / inspection details are frozen in `snapshot` at
    issue time, so later edits to the instrument never change a certificate.
    `verification_code` is the unguessable public ID used by the QR code.
    """

    class Status(models.TextChoices):
        VALID      = "valid",      "Valid"
        EXPIRED    = "expired",    "Expired"
        SUPERSEDED = "superseded", "Superseded"
        REVOKED    = "revoked",    "Revoked"

    request = models.OneToOneField(
        "applications.VerificationRequest",
        on_delete=models.PROTECT,
        related_name="certificate",
    )
    certificate_number = models.CharField(max_length=40, unique=True, blank=True)
    verification_code  = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    issued_at   = models.DateTimeField(default=timezone.now)
    valid_from  = models.DateField()
    valid_until = models.DateField()
    issued_by   = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="certificates_issued"
    )

    snapshot = models.JSONField(default=dict)

    revoked_at    = models.DateTimeField(null=True, blank=True)
    revoked_by    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="certificates_revoked",
    )
    revoke_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-issued_at", "-id"]

    def __str__(self):
        return self.certificate_number or f"Certificate #{self.pk}"

    @property
    def instrument_id(self):
        return self.request.instrument_id

    @property
    def is_superseded(self):
        """A newer, unrevoked certificate exists for the same instrument."""
        return (
            Certificate.objects.filter(
                request__instrument_id=self.request.instrument_id,
                revoked_at__isnull=True,
            )
            .filter(models.Q(issued_at__gt=self.issued_at)
                    | models.Q(issued_at=self.issued_at, id__gt=self.id))
            .exists()
        )

    def compute_status(self, check_superseded=True):
        """
        check_superseded=False skips one query; safe when the caller knows this
        is the newest certificate for its instrument.
        """
        if self.revoked_at:
            return self.Status.REVOKED
        if check_superseded and self.is_superseded:
            return self.Status.SUPERSEDED
        if timezone.localdate() > self.valid_until:
            return self.Status.EXPIRED
        return self.Status.VALID

    @property
    def status(self):
        return self.compute_status()

    def get_status_display(self):
        return self.Status(self.status).label

    def summary(self, check_superseded=True):
        """Small dict embedded in request / instrument API responses."""
        status = self.compute_status(check_superseded)
        return {
            "id": self.id,
            "certificate_number": self.certificate_number,
            "verification_code": str(self.verification_code),
            "status": status,
            "status_display": self.Status(status).label,
            "valid_from": self.valid_from,
            "valid_until": self.valid_until,
            # Negative once expired; the UI warns when this gets small
            "days_left": self.days_left,
        }

    @property
    def days_left(self):
        """Days until valid_until (0 = last valid day, negative = expired)."""
        return (self.valid_until - timezone.localdate()).days


class CertificateReminder(models.Model):
    """One row per expiry reminder stage already emailed for a certificate."""

    certificate = models.ForeignKey(Certificate, on_delete=models.CASCADE, related_name="reminders")
    # "30" / "7" (days before expiry, from CERTIFICATE_REMINDER_DAYS) or "expired"
    stage = models.CharField(max_length=20)
    sent_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-sent_at"]
        constraints = [
            models.UniqueConstraint(fields=["certificate", "stage"], name="one_reminder_per_stage"),
        ]

    def __str__(self):
        return f"{self.certificate} - {self.stage}"
