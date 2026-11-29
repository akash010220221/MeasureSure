"""
CSV exports for staff. Files open directly in Excel (UTF-8 with BOM).

User-typed text is guarded against CSV/formula injection: a cell that
starts with = + - @ (or a tab / carriage return) is prefixed with a quote
so spreadsheet apps show it as text instead of running it as a formula.
"""

import csv
import io
from datetime import timedelta

from django.utils import timezone

from applications.models import VerificationRequest
from certificates.models import Certificate

_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _cell(value):
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        if hasattr(value, "hour"):
            return timezone.localtime(value).strftime("%Y-%m-%d %H:%M")
        return value.strftime("%Y-%m-%d")
    text = str(value)
    return "'" + text if text.startswith(_FORMULA_START) else text


def _to_csv(header, rows):
    buf = io.StringIO()
    buf.write("﻿")  # BOM so Excel detects UTF-8
    writer = csv.writer(buf)
    writer.writerow(header)
    for row in rows:
        writer.writerow([_cell(v) for v in row])
    return buf.getvalue()


def _name(user):
    return (user.get_full_name() or user.username) if user else ""


def requests_csv(date_from=None, date_to=None, status=None):
    qs = (VerificationRequest.objects
          .select_related("applicant", "instrument", "assigned_officer", "inspection", "certificate")
          .order_by("created_at", "id"))
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)
    if status:
        qs = qs.filter(status__in=status.split(","))

    header = [
        "Reference", "Submitted on", "Status", "Verification type",
        "Applicant", "Applicant email", "Organization",
        "Instrument", "Category", "Serial no.", "Manufacturer", "Model", "Accuracy class",
        "Place of use", "Handling officer",
        "Fee (Rs.)", "Fee status", "Payment reference", "Payment date",
        "Inspection date", "Inspection result", "Seal no.",
        "Certificate no.", "Certificate valid until", "Last updated",
    ]

    def rows():
        for vr in qs:
            inst = vr.instrument
            insp = getattr(vr, "inspection", None)
            cert = getattr(vr, "certificate", None)
            yield [
                vr.reference, vr.created_at, vr.get_status_display(), vr.get_verification_type_display(),
                _name(vr.applicant), vr.applicant.email, vr.applicant.organization,
                inst.name, inst.get_category_display(), inst.serial_number, inst.manufacturer,
                inst.model_number, inst.get_accuracy_class_display() if inst.accuracy_class else "",
                inst.location, _name(vr.assigned_officer),
                vr.fee_amount, vr.get_fee_status_display(), vr.payment_reference, vr.payment_date,
                (insp.completed_at or insp.scheduled_at) if insp else None,
                insp.get_result_display() if insp and insp.status == "completed" else "",
                insp.seal_number if insp else "",
                cert.certificate_number if cert else "", cert.valid_until if cert else None,
                vr.updated_at,
            ]

    return _to_csv(header, rows())


def certificates_csv(date_from=None, date_to=None):
    qs = Certificate.objects.select_related("request", "issued_by").order_by("issued_at", "id")
    if date_from:
        qs = qs.filter(valid_from__gte=date_from)
    if date_to:
        qs = qs.filter(valid_from__lte=date_to)
    today = timezone.localdate()

    header = [
        "Certificate no.", "Status", "Issued on", "Valid until", "Days left", "Request",
        "Verification type", "Owner", "Organization", "Instrument", "Category", "Serial no.",
        "Seal no.", "Inspection result", "Approved by", "Revoked on", "Revoke reason",
    ]

    def rows():
        for c in qs:
            snap = c.snapshot or {}
            inst = snap.get("instrument", {})
            owner = snap.get("owner", {})
            insp = snap.get("inspection") or {}
            yield [
                c.certificate_number, c.get_status_display(), c.valid_from, c.valid_until,
                (c.valid_until - today).days, snap.get("request_reference", ""),
                snap.get("verification_type_display", ""), owner.get("name", ""),
                owner.get("organization", ""), inst.get("name", ""), inst.get("category_display", ""),
                inst.get("serial_number", ""), insp.get("seal_number", ""),
                (insp.get("result") or "").upper(), _name(c.issued_by), c.revoked_at, c.revoke_reason,
            ]

    return _to_csv(header, rows())


def default_range():
    """Last 365 days, used when no dates are given."""
    today = timezone.localdate()
    return today - timedelta(days=365), today
