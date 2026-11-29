from django.conf import settings
from django.db import models


class EmailLog(models.Model):
    """One row per notification email attempt — what was sent, to whom, and whether it worked."""

    class Status(models.TextChoices):
        SENT   = "sent",   "Sent"
        FAILED = "failed", "Failed"

    kind = models.CharField(max_length=50, db_index=True)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="email_logs",
    )
    to_email = models.EmailField()
    subject = models.CharField(max_length=255)
    body = models.TextField()
    request = models.ForeignKey(
        "applications.VerificationRequest", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="email_logs",
    )
    status = models.CharField(max_length=10, choices=Status.choices)
    # Which Django email backend handled it: "smtp" = really delivered to the
    # mail server; "console" = only printed in the runserver terminal
    backend = models.CharField(max_length=30, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"[{self.status}] {self.kind} → {self.to_email}"


class SmsLog(models.Model):
    """One row per SMS attempt."""

    class Status(models.TextChoices):
        SENT   = "sent",   "Sent"
        FAILED = "failed", "Failed"

    kind = models.CharField(max_length=50, db_index=True)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="sms_logs",
    )
    to_number = models.CharField(max_length=20)
    body = models.TextField()
    request = models.ForeignKey(
        "applications.VerificationRequest", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="sms_logs",
    )
    status = models.CharField(max_length=10, choices=Status.choices)
    backend = models.CharField(max_length=20, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "SMS log"

    def __str__(self):
        return f"[{self.status}] {self.kind} → {self.to_number}"
