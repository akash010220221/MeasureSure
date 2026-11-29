from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Inspection(models.Model):
    """Physical inspection of the instrument for one verification request."""

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Result(models.TextChoices):
        PENDING = "pending", "Pending"
        PASS    = "pass",    "Pass"
        FAIL    = "fail",    "Fail"

    request = models.OneToOneField(
        "applications.VerificationRequest",
        on_delete=models.PROTECT,
        related_name="inspection",
    )
    officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="inspections"
    )
    scheduled_at = models.DateTimeField()
    location     = models.CharField(max_length=255, blank=True)
    status       = models.CharField(max_length=10, choices=Status.choices, default=Status.SCHEDULED)
    result       = models.CharField(max_length=10, choices=Result.choices, default=Result.PENDING)
    notes        = models.TextField(blank=True)
    # Number of the seal / stamp the officer fitted after a passing inspection
    seal_number  = models.CharField(max_length=50, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Inspection for {self.request.reference} ({self.status})"


class InspectionReading(models.Model):
    """
    One test point: a reference (standard) value applied to the instrument
    and the value it indicated. Error = indicated − reference; the reading
    passes when |error| ≤ MPE.
    """

    inspection = models.ForeignKey(Inspection, on_delete=models.CASCADE, related_name="readings")
    reference_value = models.DecimalField(
        max_digits=14, decimal_places=6, validators=[MinValueValidator(0)],
        help_text="Applied load / reference standard value",
    )
    indicated_value = models.DecimalField(max_digits=14, decimal_places=6)
    mpe = models.DecimalField(
        max_digits=14, decimal_places=6, validators=[MinValueValidator(0)],
        help_text="Maximum permissible error (absolute, same unit as the instrument)",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["reference_value", "id"]

    @property
    def error(self):
        # None for an unsaved/blank reading (e.g. an empty admin form row)
        if self.indicated_value is None or self.reference_value is None:
            return None
        return self.indicated_value - self.reference_value

    @property
    def within_mpe(self):
        if self.error is None or self.mpe is None:
            return None
        return abs(self.error) <= self.mpe
