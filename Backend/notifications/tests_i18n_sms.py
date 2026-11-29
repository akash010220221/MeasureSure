"""Hindi emails/SMS and SMS delivery."""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from applications.models import FeeRate, VerificationRequest
from certificates.reminders import send_due_reminders
from instruments.models import Instrument

from . import i18n, sms
from .models import SmsLog

User = get_user_model()


class PhoneTests(SimpleTestCase):
    def test_normalize(self):
        for raw in ("9876543210", "98765 43210", "+91 98765-43210", "09876543210", "919876543210"):
            self.assertEqual(sms.normalize_phone(raw), "+919876543210", raw)
        self.assertEqual(sms.normalize_phone("+1 415 555 2671"), "+14155552671")
        for bad in ("", "12345", "5876543210", "abc", "+12"):
            self.assertIsNone(sms.normalize_phone(bad), bad)


def make_user(email, role="applicant", **extra):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name=email.split("@")[0].title(), last_name="Test", role=role,
        email_verified=True, **extra,
    )


@override_settings(SMS_BACKEND="locmem", SMS_ENABLED=True)
class HindiAndSmsWorkflowTests(APITestCase):
    def setUp(self):
        cache.clear()
        sms.outbox.clear()
        i18n.MISSING.clear()
        self.alice = make_user("alice@example.com", preferred_language="hi",
                               phone="98765 43210", sms_notifications=True)
        self.officer = make_user("officer@example.com", role="officer", preferred_language="hi",
                                 phone="+91 91234 56789", sms_notifications=True)
        self.admin = make_user("admin@example.com", role="admin")
        FeeRate.objects.create(category="weighing", amount=Decimal("500"))
        self.instrument = Instrument.objects.create(
            owner=self.alice, name="Platform Scale", serial_number="SN-1", category="weighing",
            accuracy_class="III", max_capacity=Decimal("150"), scale_interval=Decimal("0.02"),
            unit="kg", location="Shop 4",
        )

    def post(self, user, url, data=None):
        self.client.force_authenticate(user)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, data or {}, format="json")

    def test_full_workflow_in_hindi_with_sms(self):
        res = self.post(self.alice, f"/api/instruments/{self.instrument.id}/request-verification/")
        self.assertEqual(res.status_code, 201, res.json())
        vr = res.json()["id"]
        base = f"/api/verification-requests/{vr}/"

        # Hindi email with Hindi layout, and a Hindi SMS to the normalised number
        email = mail.outbox[-1]
        self.assertIn("प्राप्त हुआ", email.subject)
        self.assertIn("प्रिय Alice,", email.body)
        self.assertIn('lang="hi"', email.alternatives[0][0])
        self.assertEqual(sms.outbox[-1]["to"], "+919876543210")
        self.assertIn(f"VR-{vr}", sms.outbox[-1]["text"])
        self.assertIn("प्राप्त", sms.outbox[-1]["text"])

        self.post(self.admin, base + "assign/", {"officer": self.officer.id})
        self.assertEqual(sms.outbox[-1]["to"], "+919123456789")              # officer SMS
        self.post(self.officer, base + "transition/", {"to_status": "under_review"})
        self.post(self.alice, base + "payment/",
                  {"reference": "UTR1", "payment_date": timezone.localdate().isoformat()})
        self.post(self.officer, base + "payment/review/", {"action": "reject", "note": "नहीं मिला"})
        self.post(self.alice, base + "payment/",
                  {"reference": "UTR2", "payment_date": timezone.localdate().isoformat()})
        self.post(self.officer, base + "payment/review/", {"action": "confirm"})
        when = (timezone.now() + timedelta(days=1)).isoformat()
        self.post(self.officer, base + "transition/", {"to_status": "inspection_scheduled", "scheduled_at": when})
        insp = VerificationRequest.objects.get(pk=vr).inspection
        later = (timezone.now() + timedelta(days=3)).isoformat()
        self.post(self.officer, f"/api/inspections/{insp.id}/reschedule/", {"scheduled_at": later, "reason": "छुट्टी"})
        self.post(self.officer, f"/api/inspections/{insp.id}/readings/", {"reference_value": "10", "indicated_value": "10.01"})
        self.post(self.officer, f"/api/inspections/{insp.id}/complete/", {"seal_number": "S-1"})
        res = self.post(self.officer, base + "transition/", {"to_status": "approved"})
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("स्वीकृत", mail.outbox[-1].subject)
        self.assertIn("स्वीकृत", sms.outbox[-1]["text"])

        cert = VerificationRequest.objects.get(pk=vr).certificate
        # expiry reminders (email + SMS) and revocation, all in Hindi
        send_due_reminders(cert.valid_until - timedelta(days=7))
        self.assertIn("समाप्त", sms.outbox[-1]["text"])
        self.post(self.admin, f"/api/certificates/{cert.id}/revoke/", {"reason": "सील टूटी"})
        self.assertIn("रद्द", mail.outbox[-1].subject)

        # another request withdrawn by the applicant (email + officer SMS)
        second = Instrument.objects.create(owner=self.alice, name="Weight", serial_number="SN-2",
                                           category="weight")
        vr2 = self.post(self.alice, f"/api/instruments/{second.id}/request-verification/").json()["id"]
        self.post(self.admin, f"/api/verification-requests/{vr2}/assign/", {"officer": self.officer.id})
        self.post(self.alice, f"/api/verification-requests/{vr2}/withdraw/", {"reason": "बेच दिया"})
        third = Instrument.objects.create(owner=self.alice, name="Measure", serial_number="SN-3",
                                          category="length")
        vr3 = self.post(self.alice, f"/api/instruments/{third.id}/request-verification/").json()["id"]
        self.post(self.officer, f"/api/verification-requests/{vr3}/transition/",
                  {"to_status": "rejected", "remarks": "दस्तावेज़ अधूरे"})

        # Every text used along the way had a Hindi translation
        self.assertEqual(i18n.MISSING, set(), f"Missing Hindi translations: {i18n.MISSING}")
        self.assertTrue(SmsLog.objects.filter(status="sent").count() >= 10)

    def test_account_emails_in_hindi(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/api/auth/register/", {
                "email": "ravi@example.com", "username": "ravi", "first_name": "Ravi",
                "last_name": "K", "password": "Metrology#2026", "password2": "Metrology#2026",
                "preferred_language": "hi", "phone": "9123456780", "sms_notifications": True,
            })
            self.client.post("/api/auth/password-reset/", {"email": "alice@example.com"})
        subjects = [m.subject for m in mail.outbox]
        self.assertTrue(any("ईमेल पता सत्यापित" in s for s in subjects), subjects)
        self.assertTrue(any("पासवर्ड रीसेट" in s for s in subjects), subjects)
        self.assertEqual(i18n.MISSING, set())
        ravi = User.objects.get(username="ravi")
        self.assertEqual((ravi.preferred_language, ravi.sms_notifications), ("hi", True))

    def test_no_sms_without_opt_in_or_number(self):
        self.alice.sms_notifications = False
        self.alice.save()
        self.post(self.alice, f"/api/instruments/{self.instrument.id}/request-verification/")
        self.assertEqual(sms.outbox, [])
        self.assertEqual(len(mail.outbox), 1)                 # email still sent

    @override_settings(SMS_ENABLED=False)
    def test_master_switch(self):
        self.post(self.alice, f"/api/instruments/{self.instrument.id}/request-verification/")
        self.assertEqual(sms.outbox, [])

    def test_sms_failure_never_breaks_the_workflow(self):
        with mock.patch.dict(sms.BACKENDS, {"locmem": mock.Mock(side_effect=OSError("gateway down"))}):
            res = self.post(self.alice, f"/api/instruments/{self.instrument.id}/request-verification/")
        self.assertEqual(res.status_code, 201)
        log = SmsLog.objects.get()
        self.assertEqual((log.status, log.to_number), ("failed", "+919876543210"))
        self.assertIn("gateway down", log.error)


class ProfileSmsSettingsTests(APITestCase):
    def setUp(self):
        self.user = make_user("bob@example.com")
        self.client.force_authenticate(self.user)

    def test_sms_needs_a_valid_mobile_number(self):
        res = self.client.patch("/api/auth/profile/", {"sms_notifications": True}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("phone", res.json())
        res = self.client.patch("/api/auth/profile/", {"sms_notifications": True, "phone": "9876543210",
                                                        "preferred_language": "hi"}, format="json")
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual((res.json()["sms_notifications"], res.json()["preferred_language"]), (True, "hi"))
        self.assertEqual(self.client.patch("/api/auth/profile/", {"preferred_language": "fr"},
                                           format="json").status_code, 400)


class FastSmsBackendTests(SimpleTestCase):
    @override_settings(SMS_BACKEND="fast2sms", FAST2SMS_API_KEY="k", FAST2SMS_ROUTE="q", FAST2SMS_SENDER_ID="")
    def test_fast2sms_request_and_error(self):
        class Resp:
            def __init__(self, body): self.body = body
            def read(self): return self.body
            def __enter__(self): return self
            def __exit__(self, *a): return False

        with mock.patch("urllib.request.urlopen", return_value=Resp(b'{"return": true}')) as m:
            sms.deliver("+919876543210", "नमस्ते")
        req = m.call_args[0][0]
        self.assertEqual(req.full_url, "https://www.fast2sms.com/dev/bulkV2")
        self.assertEqual(req.get_header("Authorization"), "k")
        self.assertIn(b'"numbers": "9876543210"', req.data)
        self.assertIn(b'"language": "unicode"', req.data)
        with mock.patch("urllib.request.urlopen", return_value=Resp(b'{"return": false, "message": "bad key"}')):
            with self.assertRaisesMessage(RuntimeError, "bad key"):
                sms.deliver("+919876543210", "hi")
        with self.assertRaises(ValueError):
            sms.deliver("+14155552671", "hi")                    # Fast2SMS is India-only

    @override_settings(SMS_BACKEND="twilio", TWILIO_ACCOUNT_SID="AC1", TWILIO_AUTH_TOKEN="t",
                       TWILIO_FROM_NUMBER="+15550000000")
    def test_twilio_request(self):
        class Resp:
            def read(self): return b"{}"
            def __enter__(self): return self
            def __exit__(self, *a): return False

        with mock.patch("urllib.request.urlopen", return_value=Resp()) as m:
            sms.deliver("+919876543210", "hello")
        req = m.call_args[0][0]
        self.assertIn("/Accounts/AC1/Messages.json", req.full_url)
        self.assertTrue(req.get_header("Authorization").startswith("Basic "))
        self.assertIn(b"To=%2B919876543210", req.data)
