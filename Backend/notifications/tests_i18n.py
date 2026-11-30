"""Emails in the recipient's language (Hindi)."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase

from applications.models import FeeRate, VerificationRequest
from certificates.reminders import send_due_reminders
from instruments.models import Instrument

from . import i18n

User = get_user_model()


def make_user(email, role="applicant", **extra):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name=email.split("@")[0].title(), last_name="Test", role=role,
        email_verified=True, **extra,
    )


class HindiEmailTests(APITestCase):
    def setUp(self):
        cache.clear()
        i18n.MISSING.clear()
        self.alice = make_user("alice@example.com", preferred_language="hi")
        self.officer = make_user("officer@example.com", role="officer", preferred_language="hi")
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

    def test_full_workflow_in_hindi(self):
        vr = self.post(self.alice, f"/api/instruments/{self.instrument.id}/request-verification/").json()["id"]
        base = f"/api/verification-requests/{vr}/"
        email = mail.outbox[-1]
        self.assertIn("प्राप्त हुआ", email.subject)
        self.assertIn("प्रिय Alice,", email.body)
        self.assertIn('lang="hi"', email.alternatives[0][0])

        self.post(self.admin, base + "assign/", {"officer": self.officer.id})
        self.assertIn("आवंटित", mail.outbox[-1].subject)                     # officer, in Hindi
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

        cert = VerificationRequest.objects.get(pk=vr).certificate
        sent, _, _ = send_due_reminders(cert.valid_until - timedelta(days=7))
        self.assertEqual(len(sent), 1)
        self.assertIn("समाप्त", mail.outbox[-1].subject)
        self.post(self.admin, f"/api/certificates/{cert.id}/revoke/", {"reason": "सील टूटी"})
        self.assertIn("रद्द", mail.outbox[-1].subject)

        second = Instrument.objects.create(owner=self.alice, name="Weight", serial_number="SN-2", category="weight")
        vr2 = self.post(self.alice, f"/api/instruments/{second.id}/request-verification/").json()["id"]
        self.post(self.admin, f"/api/verification-requests/{vr2}/assign/", {"officer": self.officer.id})
        self.post(self.alice, f"/api/verification-requests/{vr2}/withdraw/", {"reason": "बेच दिया"})
        third = Instrument.objects.create(owner=self.alice, name="Measure", serial_number="SN-3", category="length")
        vr3 = self.post(self.alice, f"/api/instruments/{third.id}/request-verification/").json()["id"]
        self.post(self.officer, f"/api/verification-requests/{vr3}/transition/",
                  {"to_status": "rejected", "remarks": "दस्तावेज़ अधूरे"})

        # Every email text used along the way had a Hindi translation
        self.assertEqual(i18n.MISSING, set(), f"Missing Hindi translations: {i18n.MISSING}")

    def test_account_emails_in_hindi(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/api/auth/register/", {
                "email": "ravi@example.com", "username": "ravi", "first_name": "Ravi",
                "last_name": "K", "password": "Metrology#2026", "password2": "Metrology#2026",
                "preferred_language": "hi",
            })
            self.client.post("/api/auth/password-reset/", {"email": "alice@example.com"})
        subjects = [m.subject for m in mail.outbox]
        self.assertTrue(any("सत्यापन कोड" in s for s in subjects), subjects)       # registration code
        self.assertTrue(any("पासवर्ड रीसेट" in s for s in subjects), subjects)
        self.assertEqual(i18n.MISSING, set())
        self.assertEqual(User.objects.get(username="ravi").preferred_language, "hi")

    def test_english_user_gets_english(self):
        bob = make_user("bob@example.com")
        inst = Instrument.objects.create(owner=bob, name="Scale", serial_number="B-1", category="weighing")
        self.post(bob, f"/api/instruments/{inst.id}/request-verification/")
        self.assertIn("received", mail.outbox[-1].subject)
        self.assertIn("Dear Bob,", mail.outbox[-1].body)


class ProfileLanguageTests(APITestCase):
    def test_language_preference(self):
        user = make_user("bob@example.com")
        self.client.force_authenticate(user)
        res = self.client.patch("/api/auth/profile/", {"preferred_language": "hi"}, format="json")
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["preferred_language"], "hi")
        self.assertNotIn("sms_notifications", res.json())
        self.assertEqual(self.client.patch("/api/auth/profile/", {"preferred_language": "fr"},
                                           format="json").status_code, 400)
