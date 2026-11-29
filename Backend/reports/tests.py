import csv
import io
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from applications.models import VerificationRequest
from applications.services import (
    complete_inspection,
    open_verification_request,
    transition_request,
)
from certificates.models import Certificate
from instruments.models import Instrument

User = get_user_model()


def make_user(email, role="applicant", **extra):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name=email.split("@")[0].title(), last_name="Test", role=role,
        email_verified=True, **extra,
    )


class ReportsBase(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com", organization="=HYPERLINK(\"http://x\")")
        self.officer = make_user("officer@example.com", role="officer")
        self.admin = make_user("admin@example.com", role="admin")
        self.n = 0

    def new_instrument(self, category="weighing"):
        self.n += 1
        return Instrument.objects.create(
            owner=self.alice, name=f"Scale {self.n}", serial_number=f"SN-{self.n}",
            category=category, accuracy_class="III", scale_interval=Decimal("0.02"),
            max_capacity=Decimal("150"), unit="kg",
        )

    def approved_request(self, category="weighing"):
        vr = open_verification_request(self.alice, self.new_instrument(category))
        transition_request(vr.id, self.officer, "under_review")
        transition_request(vr.id, self.officer, "inspection_scheduled",
                           scheduled_at=timezone.now() + timedelta(days=1))
        vr.refresh_from_db()
        vr.inspection.readings.create(reference_value=10, indicated_value=Decimal("10.01"),
                                      mpe=Decimal("0.01"))
        complete_inspection(vr.inspection.id, self.officer, seal_number="S-1")
        transition_request(vr.id, self.officer, "approved")
        return VerificationRequest.objects.get(pk=vr.id)


class AnalyticsTests(ReportsBase):
    def test_summary_numbers(self):
        self.approved_request()
        self.approved_request("volume")
        rejected = open_verification_request(self.alice, self.new_instrument())
        transition_request(rejected.id, self.officer, "rejected", remarks="Docs missing")
        open_verification_request(self.alice, self.new_instrument())          # stays open

        expiring = self.approved_request().certificate
        Certificate.objects.filter(pk=expiring.pk).update(
            valid_until=timezone.localdate() + timedelta(days=10))

        self.client.force_authenticate(self.admin)
        body = self.client.get("/api/reports/summary/?months=6").json()
        k = body["kpis"]
        self.assertEqual((k["submitted"], k["approved"], k["rejected"], k["open_now"]), (5, 3, 1, 1))
        self.assertEqual(k["approval_rate"], 75.0)
        self.assertEqual((k["certificates_valid"], k["certificates_expiring_30d"]), (3, 1))
        self.assertEqual(len(body["monthly"]), 6)
        self.assertEqual(body["monthly"][-1]["submitted"], 5)
        self.assertEqual({r["status"]: r["count"] for r in body["by_status"]}["approved"], 3)
        cats = {r["category"]: r["count"] for r in body["by_category"]}
        self.assertEqual((cats["weighing"], cats["volume"]), (4, 1))
        officer = body["officers"][0]
        self.assertEqual((officer["approved"], officer["rejected"], officer["inspections_completed"]), (3, 1, 3))
        self.assertEqual(body["expiring_soon"][0]["days_left"], 10)

    def test_superseded_certificate_not_counted_twice(self):
        vr = self.approved_request()
        again = open_verification_request(self.alice, vr.instrument)
        transition_request(again.id, self.officer, "under_review")
        transition_request(again.id, self.officer, "inspection_scheduled",
                           scheduled_at=timezone.now() + timedelta(days=1))
        again.refresh_from_db()
        again.inspection.readings.create(reference_value=1, indicated_value=1, mpe=Decimal("0.01"))
        complete_inspection(again.inspection.id, self.officer, seal_number="S-2")
        transition_request(again.id, self.officer, "approved")
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/reports/summary/").json()["kpis"]["certificates_valid"], 1)

    def test_staff_only(self):
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.get("/api/reports/summary/").status_code, 403)
        self.assertEqual(self.client.get("/api/reports/requests.csv").status_code, 403)
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.client.get("/api/reports/summary/").status_code, 200)


class ExportTests(ReportsBase):
    def rows(self, url):
        self.client.force_authenticate(self.admin)
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertIn("attachment", res["Content-Disposition"])
        text = res.content.decode("utf-8")
        self.assertTrue(text.startswith("﻿"))                      # BOM for Excel
        return list(csv.reader(io.StringIO(text.lstrip("﻿"))))

    def test_requests_csv_with_filters_and_formula_guard(self):
        vr = self.approved_request()
        open_verification_request(self.alice, self.new_instrument())
        rows = self.rows("/api/reports/requests.csv")
        header, data = rows[0], rows[1:]
        self.assertEqual(len(data), 2)
        row = dict(zip(header, data[0]))
        self.assertEqual(row["Reference"], vr.reference)
        self.assertEqual(row["Seal no."], "S-1")
        self.assertEqual(row["Certificate no."], vr.certificate.certificate_number)
        self.assertTrue(row["Organization"].startswith("'="))           # not a live formula
        self.assertEqual(len(self.rows("/api/reports/requests.csv?status=approved")) - 1, 1)
        future = (timezone.localdate() + timedelta(days=1)).isoformat()
        self.assertEqual(len(self.rows(f"/api/reports/requests.csv?from={future}")) - 1, 0)

    def test_certificates_csv(self):
        vr = self.approved_request()
        rows = self.rows("/api/reports/certificates.csv")
        row = dict(zip(rows[0], rows[1]))
        self.assertEqual((row["Certificate no."], row["Status"], row["Seal no."]),
                         (vr.certificate.certificate_number, "Valid", "S-1"))


class PaginationAndCountsTests(ReportsBase):
    def setUp(self):
        super().setUp()
        for _ in range(25):
            open_verification_request(self.alice, self.new_instrument())

    def test_plain_list_without_page_param(self):
        self.client.force_authenticate(self.alice)
        body = self.client.get("/api/verification-requests/").json()
        self.assertIsInstance(body, list)
        self.assertEqual(len(body), 25)

    def test_pages(self):
        self.client.force_authenticate(self.officer)
        p1 = self.client.get("/api/verification-requests/?page=1&page_size=10").json()
        self.assertEqual((p1["count"], p1["total_pages"], len(p1["results"])), (25, 3, 10))
        p3 = self.client.get("/api/verification-requests/?page=3&page_size=10").json()
        self.assertEqual(len(p3["results"]), 5)
        self.assertEqual(self.client.get("/api/verification-requests/?page=9").status_code, 404)
        big = self.client.get("/api/verification-requests/?page=1&page_size=1000").json()
        self.assertEqual(big["page_size"], 100)                          # capped

    def test_search_and_counts(self):
        self.client.force_authenticate(self.officer)
        target = VerificationRequest.objects.order_by("id").first()
        by_ref = self.client.get(f"/api/verification-requests/?search=VR-{target.id}").json()
        self.assertIn(target.id, [r["id"] for r in by_ref])
        by_serial = self.client.get("/api/verification-requests/?search=SN-25").json()
        self.assertEqual([r["instrument_detail"]["serial_number"] for r in by_serial], ["SN-25"])

        counts = self.client.get("/api/verification-requests/counts/").json()
        self.assertEqual((counts["total"], counts["by_status"]["submitted"]), (25, 25))
        self.assertEqual(self.client.get("/api/verification-requests/counts/?assigned=me").json()["total"], 0)

    def test_user_counts_and_pages(self):
        self.client.force_authenticate(self.admin)
        counts = self.client.get("/api/auth/users/counts/").json()
        self.assertEqual(counts, {"all": 3, "applicant": 1, "officer": 1, "admin": 1})
        page = self.client.get("/api/auth/users/?page=1&page_size=2&role=officer").json()
        self.assertEqual((page["count"], page["results"][0]["email"]), (1, "officer@example.com"))
        self.assertEqual(self.client.get("/api/auth/users/counts/?search=alice").json()["all"], 1)
