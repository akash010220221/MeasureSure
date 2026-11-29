import calendar
from datetime import date, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from notifications import events as notify

from .models import Certificate


def add_months(d: date, months: int) -> date:
    """Calendar-aware month addition (31 Jan + 1 month → 28/29 Feb)."""
    month_index = d.month - 1 + months
    year, month = d.year + month_index // 12, month_index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _str(value):
    return None if value is None else str(value)


def _name(user):
    return (user.get_full_name() or user.username) if user else ""


def build_snapshot(vr):
    """Freeze everything printed on the certificate at issue time."""
    inst = vr.instrument
    owner = vr.applicant
    inspection = getattr(vr, "inspection", None)

    snapshot = {
        "request_reference": vr.reference,
        "verification_type": vr.verification_type,
        "verification_type_display": vr.get_verification_type_display(),
        "owner": {"name": _name(owner), "organization": owner.organization},
        "instrument": {
            "name": inst.name,
            "category": inst.category,
            "category_display": inst.get_category_display(),
            "manufacturer": inst.manufacturer,
            "model_number": inst.model_number,
            "serial_number": inst.serial_number,
            "accuracy_class": inst.accuracy_class,
            "accuracy_class_display": inst.get_accuracy_class_display() if inst.accuracy_class else "",
            "max_capacity": _str(inst.max_capacity),
            "min_capacity": _str(inst.min_capacity),
            "scale_interval": _str(inst.scale_interval),
            "unit": inst.unit,
            "location": inst.location,
        },
        "inspection": None,
    }
    if inspection:
        snapshot["inspection"] = {
            "scheduled_at": inspection.scheduled_at.isoformat(),
            "completed_at": _str(inspection.completed_at and inspection.completed_at.isoformat()),
            "officer": _name(inspection.officer),
            "location": inspection.location,
            "result": inspection.result,
            "seal_number": inspection.seal_number,
            "notes": inspection.notes,
            "readings": [
                {
                    "reference_value": _str(r.reference_value),
                    "indicated_value": _str(r.indicated_value),
                    "error": _str(r.error),
                    "mpe": _str(r.mpe),
                    "within_mpe": r.within_mpe,
                }
                for r in inspection.readings.all()
            ],
        }
    return snapshot


def issue_certificate(vr, issued_by, issued_at=None):
    """
    Create the certificate for an approved request. Call inside the same
    transaction that approves it. Returns the existing one if already issued.
    """
    existing = Certificate.objects.filter(request=vr).first()
    if existing:
        return existing

    issued_at = issued_at or timezone.now()
    valid_from = timezone.localdate(issued_at)
    valid_until = add_months(valid_from, settings.CERTIFICATE_VALIDITY_MONTHS) - timedelta(days=1)

    cert = Certificate.objects.create(
        request=vr,
        issued_at=issued_at,
        valid_from=valid_from,
        valid_until=valid_until,
        issued_by=issued_by,
        snapshot=build_snapshot(vr),
    )
    # Number uses the DB id, so it is unique and gap-tolerant without extra locking
    cert.certificate_number = (
        f"{settings.CERTIFICATE_NUMBER_PREFIX}-{valid_from.year}-{cert.pk:06d}"
    )
    cert.save(update_fields=["certificate_number"])
    return cert


@transaction.atomic
def revoke_certificate(cert_id, by, reason):
    reason = (reason or "").strip()
    if not reason:
        raise serializers.ValidationError({"reason": ["Give a reason for revoking."]})
    cert = Certificate.objects.select_for_update().get(pk=cert_id)
    if cert.revoked_at:
        raise serializers.ValidationError({"detail": ["This certificate is already revoked."]})
    cert.revoked_at = timezone.now()
    cert.revoked_by = by
    cert.revoke_reason = reason
    cert.save(update_fields=["revoked_at", "revoked_by", "revoke_reason"])

    notify.certificate_revoked(cert)
    return cert
