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

    # The only moves an officer can make from each status
    ALLOWED_TRANSITIONS = {
        Status.SUBMITTED:            (Status.UNDER_REVIEW, Status.REJECTED),
        Status.UNDER_REVIEW:         (Status.INSPECTION_SCHEDULED, Status.REJECTED),
        Status.INSPECTION_SCHEDULED: (Status.APPROVED, Status.REJECTED),
        Status.APPROVED:             (),
        Status.REJECTED:             (),
    }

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
    # Officer handling the request; set when an officer first acts on it
    assigned_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="assigned_requests",
    )
    # Latest remark shown to the applicant (full trail is in StatusChange)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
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

    @property
    def allowed_next_statuses(self):
        return self.ALLOWED_TRANSITIONS.get(self.status, ())


class StatusChange(models.Model):
    """Audit trail: one row per status change, including the initial submission."""

    request = models.ForeignKey(
        # PROTECT: a request with an audit trail cannot be silently deleted
        VerificationRequest, on_delete=models.PROTECT, related_name="history"
    )
    from_status = models.CharField(
        max_length=25, choices=VerificationRequest.Status.choices, blank=True
    )
    to_status = models.CharField(max_length=25, choices=VerificationRequest.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="status_changes"
    )
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.request.reference}: {self.from_status or '—'} → {self.to_status}"


class AssignmentChange(models.Model):
    """Audit trail of who was assigned to a request, and by whom."""

    request = models.ForeignKey(
        VerificationRequest, on_delete=models.PROTECT, related_name="assignments"
    )
    from_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+",
    )
    to_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+",
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assignment_changes"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.request.reference}: {self.from_officer or '—'} → {self.to_officer or '—'}"
