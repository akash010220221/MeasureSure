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
        complete_inspection(vr.inspection.id, self.officer, seal_number="SEAL-001")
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


# -- Expiry reminders ----------------------------------------------------------

from io import StringIO  # noqa: E402
from unittest import mock  # noqa: E402

from django.core import mail  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.test import override_settings  # noqa: E402

from notifications.models import EmailLog  # noqa: E402

from .models import CertificateReminder  # noqa: E402
from .reminders import send_due_reminders  # noqa: E402


class ExpiryReminderTests(APITestCase):
    """Borrows CertificateTests' fixtures without re-running its tests."""

    approve_new_request = CertificateTests.approve_new_request

    def setUp(self):
        CertificateTests.setUp(self)
        self.cert = self.approve_new_request().certificate
        self.until = self.cert.valid_until
        mail.outbox.clear()

    def run_on(self, days_before_expiry):
        today = self.until - timedelta(days=days_before_expiry)
        return send_due_reminders(today)

    def stages(self):
        return set(CertificateReminder.objects.filter(certificate=self.cert)
                   .values_list("stage", flat=True))

    def test_nothing_due_far_from_expiry(self):
        sent, failed, due = self.run_on(60)
        self.assertEqual((sent, failed, due), ([], [], []))

    def test_30_then_7_then_expired_each_once(self):
        sent, _, _ = self.run_on(30)
        self.assertEqual(len(sent), 1)
        self.assertIn("expires in 30 days", mail.outbox[-1].subject)
        self.assertEqual(mail.outbox[-1].to, ["alice@example.com"])
        self.assertEqual(self.run_on(29)[0], [])          # not again the next day

        self.assertEqual(len(self.run_on(7)[0]), 1)
        self.assertIn("expires in 7 days", mail.outbox[-1].subject)
        self.assertEqual(self.run_on(3)[0], [])

        self.assertEqual(len(self.run_on(-1)[0]), 1)       # day after expiry
        self.assertIn("has expired", mail.outbox[-1].subject)
        self.assertEqual(self.run_on(-2)[0], [])
        self.assertEqual(self.stages(), {"30", "7", "expired"})
        self.assertEqual(len(mail.outbox), 3)

    def test_missed_days_send_only_the_most_urgent(self):
        sent, _, _ = self.run_on(5)                        # job didn't run at 30 or 7
        self.assertEqual([s.stage for s in sent], ["7"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.stages(), {"30", "7"})        # 30-day one never fires later

    def test_skipped_when_reapplied_revoked_or_old(self):
        from applications.services import open_verification_request
        open_verification_request(self.alice, self.instrument)       # re-verification open
        self.assertEqual(self.run_on(7)[2], [])

    def test_skipped_when_revoked(self):
        Certificate.objects.filter(pk=self.cert.pk).update(revoked_at=timezone.now())
        self.assertEqual(self.run_on(7)[2], [])

    def test_long_expired_certificates_are_ignored(self):
        self.assertEqual(self.run_on(-40)[2], [])

    def test_failed_send_is_retried_next_run(self):
        with mock.patch("django.core.mail.EmailMultiAlternatives.send",
                        side_effect=ConnectionRefusedError("SMTP down")):
            sent, failed, _ = self.run_on(7)
        self.assertEqual((len(sent), len(failed)), (0, 1))
        self.assertEqual(self.stages(), set())
        self.assertEqual(EmailLog.objects.filter(kind="certificate_expiry_7").last().status, "failed")
        self.assertEqual(len(self.run_on(6)[0]), 1)         # retried and sent

    def test_command_dry_run_sends_nothing(self):
        out = StringIO()
        today = (self.until - timedelta(days=7)).isoformat()
        call_command("send_expiry_reminders", "--dry-run", "--today", today, stdout=out)
        self.assertIn("WOULD SEND", out.getvalue())
        self.assertEqual(mail.outbox, [])
        self.assertEqual(self.stages(), set())

        call_command("send_expiry_reminders", "--today", today, stdout=out)
        self.assertIn("[SENT]", out.getvalue())
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(CERTIFICATE_REMINDER_DAYS=[60, 14, 1])
    def test_custom_reminder_days(self):
        self.assertEqual([s.stage for s in self.run_on(14)[0]], ["14"])

    def test_days_left_in_api_summary(self):
        self.client.force_authenticate(self.alice)
        inst = self.client.get("/api/instruments/").json()[0]
        self.assertEqual(inst["current_certificate"]["days_left"],
                         (self.until - timezone.localdate()).days)
