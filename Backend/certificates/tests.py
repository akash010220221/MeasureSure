from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from applications.models import VerificationRequest
from applications.services import complete_inspection, open_verification_request, transition_request
from instruments.models import Instrument

from .models import Certificate
from .services import add_months

User = get_user_model()


class AddMonthsTests(SimpleTestCase):
    def test_month_end_and_year_rollover(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2028, 1, 31), 1), date(2028, 2, 29))
        self.assertEqual(add_months(date(2026, 11, 29), 12), date(2027, 11, 29))
        self.assertEqual(add_months(date(2026, 12, 15), 1), date(2027, 1, 15))


def make_user(email, role="applicant", **extra):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name="Test", last_name=role.title(), role=role, **extra,
    )


class CertificateTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com", organization="Alice Traders")
        self.bob = make_user("bob@example.com")
        self.officer = make_user("officer@example.com", role="officer")
        self.admin = make_user("admin@example.com", role="admin")
        self.instrument = Instrument.objects.create(
            owner=self.alice, name="Platform Scale", serial_number="SN-77", category="weighing",
            accuracy_class="III", max_capacity=Decimal("150"), min_capacity=Decimal("0.4"),
            scale_interval=Decimal("0.02"), unit="kg", location="Shop 4",
        )

    def approve_new_request(self):
        """Run one request through the whole workflow and return it approved."""
        vr = open_verification_request(self.alice, self.instrument)
        transition_request(vr.id, self.officer, "under_review")
        transition_request(vr.id, self.officer, "inspection_scheduled",
                           scheduled_at=timezone.now() + timedelta(days=1))
        vr.refresh_from_db()
        vr.inspection.readings.create(reference_value=10, indicated_value=Decimal("10.01"),
                                      mpe=Decimal("0.01"))
        complete_inspection(vr.inspection.id, self.officer)
        transition_request(vr.id, self.officer, "approved", remarks="OK")
        return VerificationRequest.objects.get(pk=vr.id)

    # ── issuing ──
    def test_approval_issues_certificate_with_snapshot(self):
        vr = self.approve_new_request()
        cert = vr.certificate
        today = timezone.localdate()
        self.assertEqual(cert.certificate_number, f"MS-{today.year}-{cert.pk:06d}")
        self.assertEqual(cert.valid_from, today)
        self.assertEqual(cert.valid_until, add_months(today, 12) - timedelta(days=1))
        self.assertEqual(cert.issued_by, self.officer)
        self.assertEqual(cert.snapshot["instrument"]["serial_number"], "SN-77")
        self.assertEqual(cert.snapshot["owner"]["organization"], "Alice Traders")
        self.assertEqual(cert.snapshot["inspection"]["result"], "pass")
        self.assertEqual(len(cert.snapshot["inspection"]["readings"]), 1)
        self.assertEqual(cert.status, "valid")

        # snapshot is frozen: later instrument edits don't change it
        Instrument.objects.filter(pk=self.instrument.pk).update(name="Renamed")
        cert.refresh_from_db()
        self.assertEqual(cert.snapshot["instrument"]["name"], "Platform Scale")

    def test_request_detail_and_instrument_list_show_certificate(self):
        vr = self.approve_new_request()
        self.client.force_authenticate(self.alice)
        detail = self.client.get(f"/api/verification-requests/{vr.id}/").json()
        self.assertEqual(detail["certificate"]["certificate_number"], vr.certificate.certificate_number)
        inst = self.client.get("/api/instruments/").json()[0]
        self.assertEqual(inst["current_certificate"]["status"], "valid")

    # ── PDF ──
    def test_pdf_download_permissions(self):
        cert = self.approve_new_request().certificate
        url = f"/api/certificates/{cert.id}/pdf/"
        for user in (self.alice, self.officer, self.admin):
            self.client.force_authenticate(user)
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res["Content-Type"], "application/pdf")
            self.assertTrue(res.content.startswith(b"%PDF"))
            self.assertIn(cert.certificate_number, res["Content-Disposition"])
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(url).status_code, 401)

    # ── public verification ──
    def test_verify_by_code_is_public_and_hides_private_data(self):
        cert = self.approve_new_request().certificate
        # A stale/garbage token must not break the public endpoint
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        res = self.client.get(f"/api/certificates/verify/{cert.verification_code}/")
        self.assertEqual(res.status_code, 200, res.content)
        body = res.json()
        self.assertEqual(body["status"], "valid")
        self.assertEqual(body["instrument"]["serial_number"], "SN-77")
        self.assertNotIn("alice@example.com", res.content.decode())
        self.assertNotIn("readings", res.content.decode())

    def test_verify_by_number_needs_matching_serial(self):
        cert = self.approve_new_request().certificate
        base = "/api/certificates/verify/"
        ok = self.client.get(base, {"number": cert.certificate_number.lower(), "serial": "sn-77"})
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(self.client.get(base, {"number": cert.certificate_number}).status_code, 400)
        wrong = self.client.get(base, {"number": cert.certificate_number, "serial": "SN-1"})
        self.assertEqual(wrong.status_code, 404)
        unknown = self.client.get("/api/certificates/verify/00000000-0000-0000-0000-000000000000/")
        self.assertEqual(unknown.status_code, 404)

    # ── lifecycle ──
    def test_revoke_by_admin_only(self):
        cert = self.approve_new_request().certificate
        url = f"/api/certificates/{cert.id}/revoke/"
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.client.post(url, {"reason": "x"}).status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(url, {"reason": ""}).status_code, 400)
        res = self.client.post(url, {"reason": "Seal found tampered"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "revoked")
        self.assertEqual(self.client.post(url, {"reason": "again"}).status_code, 400)

        self.client.force_authenticate(None)
        public = self.client.get(f"/api/certificates/verify/{cert.verification_code}/").json()
        self.assertEqual(public["status"], "revoked")

    def test_reverification_supersedes_previous_certificate(self):
        first = self.approve_new_request().certificate
        second = self.approve_new_request().certificate
        self.assertEqual(Certificate.objects.get(pk=first.pk).status, "superseded")
        self.assertEqual(Certificate.objects.get(pk=second.pk).status, "valid")
        self.assertNotEqual(first.certificate_number, second.certificate_number)

    def test_expired_status(self):
        cert = self.approve_new_request().certificate
        Certificate.objects.filter(pk=cert.pk).update(valid_until=timezone.localdate() - timedelta(days=1))
        self.assertEqual(Certificate.objects.get(pk=cert.pk).status, "expired")

    def test_certificate_list_scoping(self):
        self.approve_new_request()
        self.client.force_authenticate(self.alice)
        self.assertEqual(len(self.client.get("/api/certificates/").json()), 1)
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get("/api/certificates/").json(), [])
        self.client.force_authenticate(self.officer)
        self.assertEqual(len(self.client.get("/api/certificates/").json()), 1)
