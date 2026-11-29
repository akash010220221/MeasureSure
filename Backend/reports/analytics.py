"""
Numbers for the staff analytics dashboard.

Everything is computed from existing tables (requests, status history,
inspections, certificates); there is nothing extra to keep in sync.
"""

from datetime import date, datetime, time, timedelta
from statistics import median

from django.contrib.auth import get_user_model
from django.db.models import Count, Exists, OuterRef, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from applications.models import StatusChange, VerificationRequest
from certificates.models import Certificate
from certificates.services import add_months
from inspections.models import Inspection
from instruments.models import Instrument

User = get_user_model()
Status = VerificationRequest.Status
DECISIONS = (Status.APPROVED, Status.REJECTED)


def _month_starts(months, today):
    first = add_months(today.replace(day=1), -(months - 1))
    return [add_months(first, i) for i in range(months)]


def _aware(d):
    return timezone.make_aware(datetime.combine(d, time.min))


def _days(delta):
    return round(delta.total_seconds() / 86400, 1)


def _current_certificates():
    """Certificates that are the newest unrevoked one for their instrument."""
    newer = Certificate.objects.filter(
        request__instrument_id=OuterRef("request__instrument_id"),
        revoked_at__isnull=True,
    ).filter(Q(issued_at__gt=OuterRef("issued_at"))
             | Q(issued_at=OuterRef("issued_at"), id__gt=OuterRef("id")))
    return Certificate.objects.filter(revoked_at__isnull=True).exclude(Exists(newer))


def build_summary(months=12):
    today = timezone.localdate()
    month_starts = _month_starts(months, today)
    since = _aware(month_starts[0])

    # ── decisions in the period, with time from submission to decision ──
    decisions = list(
        StatusChange.objects.filter(to_status__in=DECISIONS, created_at__gte=since)
        .select_related("request", "changed_by")
    )
    approved = sum(1 for d in decisions if d.to_status == Status.APPROVED)
    rejected = len(decisions) - approved
    turnaround = [_days(d.created_at - d.request.created_at) for d in decisions]

    submitted_in_period = VerificationRequest.objects.filter(created_at__gte=since)

    # ── monthly series ──
    def by_month(qs, field="created_at"):
        rows = qs.annotate(m=TruncMonth(field)).values("m").annotate(n=Count("id"))
        return {timezone.localtime(r["m"]).date().replace(day=1) if isinstance(r["m"], datetime)
                else r["m"]: r["n"] for r in rows}

    sub_m = by_month(submitted_in_period)
    appr_m = by_month(StatusChange.objects.filter(to_status=Status.APPROVED, created_at__gte=since))
    rej_m = by_month(StatusChange.objects.filter(to_status=Status.REJECTED, created_at__gte=since))
    monthly = [
        {"month": m.isoformat(), "label": m.strftime("%b %Y"),
         "submitted": sub_m.get(m, 0), "approved": appr_m.get(m, 0), "rejected": rej_m.get(m, 0)}
        for m in month_starts
    ]

    # ── current status of every request (all time) ──
    status_counts = dict(VerificationRequest.objects.values_list("status")
                         .annotate(n=Count("id")).values_list("status", "n"))
    by_status = [{"status": s.value, "label": s.label, "count": status_counts.get(s.value, 0)}
                 for s in Status]
    open_now = sum(status_counts.get(s, 0) for s in VerificationRequest.OPEN_STATUSES)

    # ── requests in the period by instrument category ──
    cat_counts = dict(submitted_in_period.values_list("instrument__category")
                      .annotate(n=Count("id")).values_list("instrument__category", "n"))
    by_category = sorted(
        [{"category": c.value, "label": c.label, "count": cat_counts.get(c.value, 0)}
         for c in Instrument.Category],
        key=lambda r: -r["count"],
    )

    # ── officer workload ──
    officers = User.objects.filter(role="officer", is_active=True).annotate(
        open_assigned=Count("assigned_requests",
                            filter=Q(assigned_requests__status__in=VerificationRequest.OPEN_STATUSES)),
    ).order_by("first_name", "email")
    inspections_done = dict(
        Inspection.objects.filter(status=Inspection.Status.COMPLETED, completed_at__gte=since)
        .values_list("officer").annotate(n=Count("id")).values_list("officer", "n")
    )
    officer_rows = []
    for o in officers:
        mine = [d for d in decisions if d.changed_by_id == o.id]
        days = [_days(d.created_at - d.request.created_at) for d in mine]
        officer_rows.append({
            "id": o.id, "name": o.get_full_name() or o.username, "email": o.email,
            "open_assigned": o.open_assigned,
            "approved": sum(1 for d in mine if d.to_status == Status.APPROVED),
            "rejected": sum(1 for d in mine if d.to_status == Status.REJECTED),
            "inspections_completed": inspections_done.get(o.id, 0),
            "median_days_to_decision": round(median(days), 1) if days else None,
        })

    # ── certificates ──
    current = _current_certificates()
    in_30 = today + timedelta(days=30)
    valid_qs = current.filter(valid_until__gte=today)
    expiring_qs = valid_qs.filter(valid_until__lte=in_30)
    reapplied = VerificationRequest.objects.filter(
        instrument_id=OuterRef("request__instrument_id"),
        status__in=VerificationRequest.OPEN_STATUSES,
    )
    expiring = [
        {
            "id": c.id, "certificate_number": c.certificate_number,
            "valid_until": c.valid_until, "days_left": (c.valid_until - today).days,
            "instrument": c.snapshot.get("instrument", {}).get("name", ""),
            "serial_number": c.snapshot.get("instrument", {}).get("serial_number", ""),
            "owner": c.snapshot.get("owner", {}).get("name", ""),
            "request_id": c.request_id,
            "reapplied": c.reapplied,
        }
        for c in expiring_qs.annotate(reapplied=Exists(reapplied))
        .select_related("request").order_by("valid_until")[:15]
    ]

    # ── fees ──
    collected = (VerificationRequest.objects
                 .filter(fee_status=VerificationRequest.FeeStatus.PAID, payment_date__gte=month_starts[0])
                 .aggregate(s=Sum("fee_amount"))["s"] or 0)
    outstanding = (VerificationRequest.objects
                   .filter(status__in=VerificationRequest.OPEN_STATUSES,
                           fee_status__in=[VerificationRequest.FeeStatus.UNPAID,
                                           VerificationRequest.FeeStatus.SUBMITTED])
                   .aggregate(s=Sum("fee_amount"))["s"] or 0)
    payments_to_confirm = VerificationRequest.objects.filter(
        status__in=VerificationRequest.OPEN_STATUSES,
        fee_status=VerificationRequest.FeeStatus.SUBMITTED).count()

    return {
        "period": {"months": months, "from": month_starts[0], "to": today},
        "kpis": {
            "submitted": submitted_in_period.count(),
            "approved": approved,
            "rejected": rejected,
            "approval_rate": round(100 * approved / (approved + rejected), 1) if decisions else None,
            "median_days_to_decision": round(median(turnaround), 1) if turnaround else None,
            "open_now": open_now,
            "unassigned_open": VerificationRequest.objects.filter(
                status__in=VerificationRequest.OPEN_STATUSES, assigned_officer__isnull=True).count(),
            "certificates_valid": valid_qs.count(),
            "certificates_expiring_30d": expiring_qs.count(),
            "certificates_expired": current.filter(valid_until__lt=today).count(),
            "fees_collected": str(collected),
            "fees_outstanding": str(outstanding),
            "payments_to_confirm": payments_to_confirm,
        },
        "monthly": monthly,
        "by_status": by_status,
        "by_category": by_category,
        "officers": officer_rows,
        "expiring_soon": expiring,
    }


def parse_months(value, default=12):
    try:
        months = int(value)
    except (TypeError, ValueError):
        return default
    return months if months in (3, 6, 12, 24) else default


def parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None
