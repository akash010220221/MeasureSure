import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.db.models import Q

from instruments.models import Instrument


class VerificationRequest(models.Model):
    """An applicant's request to verify one instrument."""

    class Status(models.TextChoices):
        SUBMITTED            = "submitted",            "Submitted"
        UNDER_REVIEW         = "under_review",         "Under Review"
        INSPECTION_SCHEDULED = "inspection_scheduled", "Inspection Scheduled"
        APPROVED             = "approved",             "Approved"
        REJECTED             = "rejected",             "Rejected"
        WITHDRAWN            = "withdrawn",            "Withdrawn"

    class VerificationType(models.TextChoices):
        # OIML R 76: initial and subsequent verification use the same MPE;
        # in-service inspection allows twice that MPE.
        INITIAL    = "initial",    "Initial verification"
        SUBSEQUENT = "subsequent", "Re-verification"
        IN_SERVICE = "in_service", "In-service inspection"

    class FeeStatus(models.TextChoices):
        NOT_REQUIRED = "not_required", "No fee"
        UNPAID       = "unpaid",       "Unpaid"
        SUBMITTED    = "submitted",    "Payment submitted"
        PAID         = "paid",         "Paid"
        WAIVED       = "waived",       "Waived"

    # Fee states that let the inspection go ahead
    FEE_CLEARED = (FeeStatus.NOT_REQUIRED, FeeStatus.PAID, FeeStatus.WAIVED)

    # A request is "open" until it reaches a final decision
    OPEN_STATUSES = (Status.SUBMITTED, Status.UNDER_REVIEW, Status.INSPECTION_SCHEDULED)

    # The only moves an officer can make from each status
    ALLOWED_TRANSITIONS = {
        Status.SUBMITTED:            (Status.UNDER_REVIEW, Status.REJECTED),
        Status.UNDER_REVIEW:         (Status.INSPECTION_SCHEDULED, Status.REJECTED),
        Status.INSPECTION_SCHEDULED: (Status.APPROVED, Status.REJECTED),
        Status.APPROVED:             (),
        Status.REJECTED:             (),
        Status.WITHDRAWN:            (),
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

    verification_type = models.CharField(
        max_length=20, choices=VerificationType.choices, default=VerificationType.INITIAL
    )

    # Fee, fixed when the request is opened (from FeeRate for the category)
    fee_amount        = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fee_status        = models.CharField(max_length=20, choices=FeeStatus.choices,
                                         default=FeeStatus.NOT_REQUIRED)
    payment_reference = models.CharField(max_length=100, blank=True,
                                         help_text="Challan / UTR / transaction number")
    payment_date      = models.DateField(null=True, blank=True)
    fee_note          = models.TextField(blank=True, help_text="Officer's note on the payment")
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
    def fee_cleared(self):
        return self.fee_status in self.FEE_CLEARED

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


class FeeRate(models.Model):
    """Verification fee per instrument category, set by the administrator."""

    category = models.CharField(max_length=20, unique=True, choices=Instrument.Category.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category"]

    def __str__(self):
        return f"{self.get_category_display()}: Rs. {self.amount}"


def document_upload_path(instance, filename):
    # Random name on disk; the original name is kept in the DB
    return f"documents/{instance.request_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class RequestDocument(models.Model):
    """A file attached to a verification request (private; served only via the API)."""

    class DocType(models.TextChoices):
        MODEL_APPROVAL = "model_approval", "Model approval certificate"
        INVOICE        = "invoice",        "Purchase invoice"
        PHOTO          = "photo",          "Instrument photo"
        PREVIOUS_CERT  = "previous_cert",  "Previous verification certificate"
        INSPECTION     = "inspection",     "Inspection photo / report"
        OTHER          = "other",          "Other"

    request = models.ForeignKey(VerificationRequest, on_delete=models.CASCADE,
                                related_name="documents")
    doc_type = models.CharField(max_length=20, choices=DocType.choices)
    file = models.FileField(upload_to=document_upload_path)
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    size = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="uploaded_documents")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded_at", "id"]

    def __str__(self):
        return f"{self.request.reference}: {self.original_name}"
