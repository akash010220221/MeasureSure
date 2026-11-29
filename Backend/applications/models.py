from django.conf import settings
from django.db import models
from django.db.models import Q


class VerificationRequest(models.Model):
    """An applicant's request to verify one instrument."""

    class Status(models.TextChoices):
        SUBMITTED            = "submitted",            "Submitted"
        UNDER_REVIEW         = "under_review",         "Under Review"
        INSPECTION_SCHEDULED = "inspection_scheduled", "Inspection Scheduled"
        APPROVED             = "approved",             "Approved"
        REJECTED             = "rejected",             "Rejected"

    # A request is "open" until it reaches a final decision
    OPEN_STATUSES = (Status.SUBMITTED, Status.UNDER_REVIEW, Status.INSPECTION_SCHEDULED)

    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="verification_requests",
    )
    instrument = models.ForeignKey(
        "instruments.Instrument",
        on_delete=models.PROTECT,
        related_name="verification_requests",
    )
    status = models.CharField(
        max_length=25, choices=Status.choices, default=Status.SUBMITTED, db_index=True
    )
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # Only one open request per instrument at a time
            models.UniqueConstraint(
                fields=["instrument"],
                condition=Q(status__in=["submitted", "under_review", "inspection_scheduled"]),
                name="one_open_request_per_instrument",
            ),
        ]

    def __str__(self):
        return f"{self.reference} | {self.instrument.name} | {self.status}"

    @property
    def reference(self):
        return f"VR-{self.pk}"

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES
