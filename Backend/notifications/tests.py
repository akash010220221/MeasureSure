from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from applications.models import VerificationRequest
from instruments.models import Instrument

from .models import EmailLog

User = get_user_model()


def make_user(email, role="applicant", **extra):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name=email.split("@")[0].title(), last_name="Test", role=role, **extra,
    )


class NotificationTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.officer = make_user("officer@example.com", role="officer")
        self.officer2 = make_user("officer2@example.com", role="officer")
        self.admin = make_user("admin@example.com", role="admin")

    # helpers — run on_commit callbacks so emails are actually "sent"
    def post(self, user, url, data=None):
        self.client.force_authenticate(user)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, data or {}, format="json")

    def submit(self):
        res = self.post(self.alice, "/api/submit-verification/", {
            "name": "Platform Scale", "serial_number": "SN-9", "category": "weighing",
            "accuracy_class": "III", "max_capacity": "150", "scale_interval": "0.02",
            "unit": "kg", "location": "Shop 4, Market Road",
        })
        self.assertEqual(res.status_code, 201, res.json())
        return res.json()["id"]

    def move(self, user, vr_id, to_status, **extra):
        return self.post(user, f"/api/verification-requests/{vr_id}/transition/",
                         {"to_status": to_status, **extra})

    def last(self):
        return mail.outbox[-1]

    # ── applicant emails ──
    def test_submission_confirmation(self):
        vr_id = self.submit()
        self.assertEqual(len(mail.outbox), 1)
        msg = self.last()
        self.assertEqual(msg.to, ["alice@example.com"])
        self.assertIn(f"VR-{vr_id}", msg.subject)
        self.assertIn(f"/track?id={vr_id}", msg.body)
        html = msg.alternatives[0][0]
        self.assertIn("<html", html)
        log = EmailLog.objects.get()
        self.assertEqual((log.kind, log.status, log.request_id), ("request_submitted", "sent", vr_id))

    def test_full_workflow_emails(self):
        vr_id = self.submit()
        self.move(self.officer, vr_id, "under_review")
        self.assertIn("under review", self.last().subject)
        self.assertIn("Officer Test", self.last().body)  # handling officer named

        when = timezone.now() + timedelta(days=2)
        self.move(self.officer, vr_id, "inspection_scheduled", scheduled_at=when.isoformat())
        self.assertIn("Inspection scheduled", self.last().subject)
        self.assertIn("Shop 4, Market Road", self.last().body)

        vr = VerificationRequest.objects.get(pk=vr_id)
        vr.inspection.readings.create(reference_value=10, indicated_value=Decimal("10.01"),
                                      mpe=Decimal("0.01"))
        self.post(self.officer, f"/api/inspections/{vr.inspection.id}/complete/", {"seal_number": "S-1"})
        self.move(self.officer, vr_id, "approved", remarks="All good")
        msg = self.last()
        cert_no = VerificationRequest.objects.get(pk=vr_id).certificate.certificate_number
        self.assertIn(cert_no, msg.subject)
        self.assertIn("Valid until", msg.body)
        self.assertIn("All good", msg.body)

        kinds = list(EmailLog.objects.order_by("id").values_list("kind", flat=True))
        self.assertEqual(kinds, ["request_submitted", "status_under_review",
                                 "status_inspection_scheduled", "status_approved"])
        self.assertTrue(all(m.to == ["alice@example.com"] for m in mail.outbox))

    def test_rejection_includes_reason(self):
        vr_id = self.submit()
        self.move(self.officer, vr_id, "rejected", remarks="Model approval certificate missing")
        self.assertIn("not approved", self.last().subject)
        self.assertIn("Model approval certificate missing", self.last().body)

    def test_failed_action_sends_nothing(self):
        vr_id = self.submit()
        mail.outbox.clear()
        res = self.move(self.officer, vr_id, "approved")  # illegal jump
        self.assertEqual(res.status_code, 400)
        self.assertEqual(mail.outbox, [])

    def test_certificate_revoked_email(self):
        from applications.services import complete_inspection, transition_request
        vr_id = self.submit()
        with self.captureOnCommitCallbacks(execute=True):
            transition_request(vr_id, self.officer, "under_review")
            transition_request(vr_id, self.officer, "inspection_scheduled",
                               scheduled_at=timezone.now() + timedelta(days=1))
            vr = VerificationRequest.objects.get(pk=vr_id)
            vr.inspection.readings.create(reference_value=1, indicated_value=1, mpe=Decimal("0.01"))
            complete_inspection(vr.inspection.id, self.officer, seal_number="S-1")
            transition_request(vr_id, self.officer, "approved")
        cert = VerificationRequest.objects.get(pk=vr_id).certificate
        self.post(self.admin, f"/api/certificates/{cert.id}/revoke/", {"reason": "Seal tampered"})
        self.assertIn("revoked", self.last().subject)
        self.assertIn("Seal tampered", self.last().body)

    # ── officer emails ──
    def test_admin_assignment_emails_officers(self):
        vr_id = self.submit()
        mail.outbox.clear()
        url = f"/api/verification-requests/{vr_id}/assign/"
        self.post(self.admin, url, {"officer": self.officer.id})
        self.assertEqual([m.to for m in mail.outbox], [["officer@example.com"]])
        self.assertIn("assigned to you", self.last().subject)
        self.assertIn(f"/officer/requests/{vr_id}", self.last().body)

        mail.outbox.clear()
        self.post(self.admin, url, {"officer": self.officer2.id})
        self.assertEqual(sorted(m.to[0] for m in mail.outbox),
                         ["officer2@example.com", "officer@example.com"])

    def test_self_claim_sends_no_officer_email(self):
        vr_id = self.submit()
        mail.outbox.clear()
        self.move(self.officer, vr_id, "under_review")
        self.assertEqual([m.to for m in mail.outbox], [["alice@example.com"]])

    # ── robustness ──
    def test_smtp_failure_does_not_break_workflow(self):
        with mock.patch("django.core.mail.EmailMultiAlternatives.send",
                        side_effect=ConnectionRefusedError("SMTP down")):
            vr_id = self.submit()
        self.assertTrue(VerificationRequest.objects.filter(pk=vr_id).exists())
        log = EmailLog.objects.get()
        self.assertEqual(log.status, "failed")
        self.assertIn("SMTP down", log.error)

    @override_settings(EMAIL_NOTIFICATIONS_ENABLED=False)
    def test_master_switch(self):
        self.submit()
        self.assertEqual(mail.outbox, [])
        self.assertFalse(EmailLog.objects.exists())

    def test_user_text_is_escaped_in_html(self):
        vr_id = self.submit()
        self.move(self.officer, vr_id, "rejected", remarks="<script>alert(1)</script>")
        html = self.last().alternatives[0][0]
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)


class BackendRecordingTests(APITestCase):
    def test_backend_is_recorded_and_console_is_flagged(self):
        from .mailer import EmailContent, queue_email

        user = make_user("bob@example.com")
        with override_settings(EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend"),                 self.assertLogs("notifications", level="WARNING") as logs,                 mock.patch("sys.stdout"),                 self.captureOnCommitCallbacks(execute=True):
            queue_email("test", user, EmailContent(subject="s", heading="h", intro="i"))
        self.assertEqual(EmailLog.objects.get().backend, "console")
        self.assertIn("only PRINTED", logs.output[0])


class ContactFormTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # throttle counters

    MSG = {"name": "Ravi", "email": "ravi@example.com", "subject": "Certificate",
           "reference": "VR-12", "message": "When will my certificate be ready?"}

    @override_settings(SUPPORT_EMAIL="help@example.com")
    def test_message_is_forwarded_with_reply_to(self):
        res = self.client.post("/api/contact/", self.MSG)
        self.assertEqual(res.status_code, 200, res.json())
        msg = mail.outbox[-1]
        self.assertEqual(msg.to, ["help@example.com"])
        self.assertEqual(msg.reply_to, ["ravi@example.com"])
        self.assertIn("VR-12", msg.body)

    @override_settings(SUPPORT_EMAIL="help@example.com")
    def test_honeypot_and_validation(self):
        self.assertEqual(self.client.post("/api/contact/", {**self.MSG, "website": "spam"}).status_code, 200)
        self.assertEqual(mail.outbox, [])
        self.assertEqual(self.client.post("/api/contact/", {**self.MSG, "email": "bad"}).status_code, 400)

    @override_settings(SUPPORT_EMAIL="")
    def test_not_configured(self):
        self.assertEqual(self.client.post("/api/contact/", self.MSG).status_code, 503)
