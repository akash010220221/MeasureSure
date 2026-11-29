"""Tests for Phase 2: documents, seal number, verification type, reschedule/withdraw, fees."""

import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from inspections.models import Inspection
from instruments.models import Instrument

from .models import FeeRate, StatusChange, VerificationRequest

User = get_user_model()

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32

_MEDIA = tempfile.mkdtemp(prefix="ms-test-media-")


def make_user(email, role="applicant"):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name=email.split("@")[0].title(), last_name="Test", role=role, email_verified=True,
    )


@override_settings(MEDIA_ROOT=_MEDIA)
class Phase2Base(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.bob = make_user("bob@example.com")
        self.officer = make_user("officer@example.com", role="officer")
        self.officer2 = make_user("officer2@example.com", role="officer")
        self.admin = make_user("admin@example.com", role="admin")
        self.instrument = Instrument.objects.create(
            owner=self.alice, name="Platform Scale", serial_number="SN-1", category="weighing",
            accuracy_class="III", max_capacity=Decimal("150"), scale_interval=Decimal("0.02"),
            unit="kg", location="Shop 4",
        )

    # helpers
    def as_(self, user):
        self.client.force_authenticate(user)
        return self.client

    def post(self, user, url, data=None, **kw):
        with self.captureOnCommitCallbacks(execute=True):
            return self.as_(user).post(url, data or {}, **kw)

    def open_request(self):
        res = self.post(self.alice, f"/api/instruments/{self.instrument.id}/request-verification/")
        self.assertEqual(res.status_code, 201, res.json())
        return res.json()["id"]

    def move(self, vr_id, to_status, user=None, **extra):
        return self.post(user or self.officer, f"/api/verification-requests/{vr_id}/transition/",
                         {"to_status": to_status, **extra}, format="json")

    def schedule(self, vr_id, user=None):
        when = (timezone.now() + timedelta(days=2)).isoformat()
        return self.move(vr_id, "inspection_scheduled", user, scheduled_at=when)

    def inspection(self, vr_id):
        return Inspection.objects.get(request_id=vr_id)

    def reading(self, vr_id, ref, ind, user=None, **extra):
        return self.post(user or self.officer, f"/api/inspections/{self.inspection(vr_id).id}/readings/",
                         {"reference_value": ref, "indicated_value": ind, **extra})

    def complete(self, vr_id, **data):
        return self.post(self.officer, f"/api/inspections/{self.inspection(vr_id).id}/complete/", data)

    def detail(self, vr_id, user=None):
        return self.as_(user or self.alice).get(f"/api/verification-requests/{vr_id}/").json()

    def approve_flow(self, vr_id, seal="SEAL-9"):
        self.move(vr_id, "under_review")
        self.schedule(vr_id)
        self.reading(vr_id, "10", "10.01")
        self.assertEqual(self.complete(vr_id, seal_number=seal).status_code, 200)
        return self.move(vr_id, "approved")


class DocumentTests(Phase2Base):
    def upload(self, user, vr_id, name, content, doc_type="invoice"):
        f = SimpleUploadedFile(name, content)
        return self.post(user, f"/api/verification-requests/{vr_id}/documents/",
                         {"doc_type": doc_type, "file": f}, format="multipart")

    def test_upload_list_download_permissions(self):
        vr = self.open_request()
        res = self.upload(self.alice, vr, "Invoice March.PDF", PDF)
        self.assertEqual(res.status_code, 201, res.json())
        doc = res.json()
        self.assertEqual((doc["original_name"], doc["content_type"], doc["can_delete"]),
                         ("Invoice March.PDF", "application/pdf", True))
        self.assertEqual(self.upload(self.alice, vr, "scale.png", PNG, "photo").status_code, 201)

        listing = self.detail(vr)["documents"]
        self.assertEqual([d["doc_type"] for d in listing], ["invoice", "photo"])

        url = f"/api/documents/{doc['id']}/download/"
        for user in (self.alice, self.officer, self.admin):
            res = self.as_(user).get(url)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(b"".join(res.streaming_content), PDF)
            self.assertIn("attachment", res["Content-Disposition"])
        self.assertEqual(self.as_(self.bob).get(url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(url).status_code, 401)

    def test_rejects_bad_files(self):
        vr = self.open_request()
        self.assertEqual(self.upload(self.alice, vr, "fake.pdf", PNG).status_code, 400)  # wrong content
        self.assertEqual(self.upload(self.alice, vr, "virus.exe", b"MZ....").status_code, 400)
        self.assertEqual(self.upload(self.alice, vr, "empty.pdf", b"").status_code, 400)
        with override_settings(DOCUMENT_MAX_MB=0):
            self.assertEqual(self.upload(self.alice, vr, "big.pdf", PDF).status_code, 400)
        with override_settings(DOCUMENT_MAX_PER_REQUEST=1):
            self.assertEqual(self.upload(self.alice, vr, "a.pdf", PDF).status_code, 201)
            self.assertEqual(self.upload(self.alice, vr, "b.pdf", PDF).status_code, 400)

    def test_who_can_upload_and_delete(self):
        vr = self.open_request()
        self.assertEqual(self.upload(self.bob, vr, "x.pdf", PDF).status_code, 404)  # not visible
        doc = self.upload(self.alice, vr, "x.pdf", PDF).json()
        # officer may add inspection photos, but can't delete the applicant's file
        self.assertEqual(self.upload(self.officer, vr, "insp.png", PNG, "inspection").status_code, 201)
        self.assertEqual(self.as_(self.officer).delete(f"/api/documents/{doc['id']}/").status_code, 403)
        self.assertEqual(self.as_(self.alice).delete(f"/api/documents/{doc['id']}/").status_code, 204)
        # closed request: no more uploads
        self.move(vr, "rejected", remarks="Incomplete")
        self.assertEqual(self.upload(self.alice, vr, "late.pdf", PDF).status_code, 403)


class SealAndTypeTests(Phase2Base):
    def test_passing_inspection_needs_seal_and_it_reaches_the_certificate(self):
        vr = self.open_request()
        self.move(vr, "under_review")
        self.schedule(vr)
        self.reading(vr, "10", "10.01")
        res = self.complete(vr)
        self.assertEqual(res.status_code, 400)
        self.assertIn("seal_number", res.json())
        self.assertEqual(self.complete(vr, seal_number="LM/OD/2026/0042").status_code, 200)
        self.move(vr, "approved")

        cert = VerificationRequest.objects.get(pk=vr).certificate
        self.assertEqual(cert.snapshot["inspection"]["seal_number"], "LM/OD/2026/0042")
        self.client.force_authenticate(None)
        public = self.client.get(f"/api/certificates/verify/{cert.verification_code}/").json()
        self.assertEqual(public["inspection"]["seal_number"], "LM/OD/2026/0042")
        self.assertEqual(public["inspection"]["verification_type"], "Initial verification")

    def test_failing_inspection_needs_no_seal(self):
        vr = self.open_request()
        self.move(vr, "under_review")
        self.schedule(vr)
        self.reading(vr, "10", "10.05")
        res = self.complete(vr)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["result"], "fail")

    def test_type_is_initial_then_reverification(self):
        first = self.open_request()
        self.assertEqual(self.detail(first)["verification_type"], "initial")
        self.approve_flow(first)
        second = self.open_request()
        self.assertEqual(self.detail(second)["verification_type"], "subsequent")

    def test_in_service_doubles_auto_mpe_and_locks_after_readings(self):
        vr = self.open_request()
        self.move(vr, "under_review")
        url = f"/api/verification-requests/{vr}/verification-type/"
        self.assertEqual(self.post(self.alice, url, {"verification_type": "in_service"}).status_code, 403)
        res = self.post(self.officer, url, {"verification_type": "in_service"})
        self.assertEqual(res.status_code, 200, res.json())
        self.schedule(vr)
        r = self.reading(vr, "10", "10.015").json()        # MPE 0.5e x2 = 0.02
        self.assertEqual(Decimal(r["mpe"]), Decimal("0.02"))
        self.assertTrue(r["within_mpe"])
        self.assertEqual(self.detail(vr, self.officer)["inspection"]["mpe_factor"], 2)
        self.assertEqual(self.post(self.officer, url, {"verification_type": "initial"}).status_code, 400)


class RescheduleWithdrawTests(Phase2Base):
    def test_reschedule(self):
        vr = self.open_request()
        self.move(vr, "under_review")
        self.schedule(vr)
        insp = self.inspection(vr)
        url = f"/api/inspections/{insp.id}/reschedule/"
        new_time = timezone.now() + timedelta(days=5)
        mail.outbox.clear()

        past = (timezone.now() - timedelta(hours=1)).isoformat()
        self.assertEqual(self.post(self.officer, url, {"scheduled_at": past}).status_code, 400)
        self.assertEqual(self.post(self.officer2, url, {"scheduled_at": new_time.isoformat()}).status_code, 403)

        res = self.post(self.officer, url, {"scheduled_at": new_time.isoformat(),
                                            "location": "Mandi Yard", "reason": "Officer on leave"})
        self.assertEqual(res.status_code, 200, res.json())
        insp.refresh_from_db()
        self.assertEqual(insp.location, "Mandi Yard")
        self.assertEqual(mail.outbox[-1].to, ["alice@example.com"])
        self.assertIn("rescheduled", mail.outbox[-1].subject)
        self.assertIn("Officer on leave", mail.outbox[-1].body)
        self.assertIn("rescheduled", StatusChange.objects.filter(request_id=vr).last().remarks)

    def test_withdraw(self):
        vr = self.open_request()
        self.move(vr, "under_review")
        self.schedule(vr)
        url = f"/api/verification-requests/{vr}/withdraw/"
        self.assertEqual(self.post(self.bob, url).status_code, 404)
        self.assertEqual(self.post(self.officer, url).status_code, 403)
        mail.outbox.clear()
        res = self.post(self.alice, url, {"reason": "Sold the scale"})
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["status"], "withdrawn")
        self.assertEqual(self.inspection(vr).status, "cancelled")
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ["alice@example.com", "officer@example.com"])
        self.assertEqual(self.post(self.alice, url).status_code, 400)       # already closed
        self.open_request()                                                  # can apply again

    def test_cannot_withdraw_after_inspection(self):
        vr = self.open_request()
        self.move(vr, "under_review")
        self.schedule(vr)
        self.reading(vr, "10", "10.01")
        self.complete(vr, seal_number="S-1")
        res = self.post(self.alice, f"/api/verification-requests/{vr}/withdraw/")
        self.assertEqual(res.status_code, 400)
        self.assertFalse(self.detail(vr)["permissions"]["withdraw"])


class FeeTests(Phase2Base):
    def setUp(self):
        super().setUp()
        FeeRate.objects.create(category="weighing", amount=Decimal("500.00"))

    def pay(self, vr, user=None, **data):
        body = {"reference": "UTR123456", "payment_date": timezone.localdate().isoformat(), **data}
        return self.post(user or self.alice, f"/api/verification-requests/{vr}/payment/", body)

    def review(self, vr, action, user=None, note=""):
        return self.post(user or self.officer, f"/api/verification-requests/{vr}/payment/review/",
                         {"action": action, "note": note})

    def test_fee_blocks_scheduling_until_confirmed(self):
        vr = self.open_request()
        d = self.detail(vr)
        self.assertEqual((d["fee_amount"], d["fee_status"]), ("500.00", "unpaid"))
        self.assertTrue(d["payment_instructions"])
        self.assertTrue(d["permissions"]["submit_payment"])

        self.move(vr, "under_review")
        res = self.schedule(vr)
        self.assertEqual(res.status_code, 400)
        self.assertIn("fee", res.json()["to_status"][0])

        self.assertEqual(self.pay(vr, self.bob).status_code, 404)
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        self.assertEqual(self.pay(vr, payment_date=tomorrow).status_code, 400)
        self.assertEqual(self.pay(vr).json()["fee_status"], "submitted")
        self.assertTrue(self.detail(vr, self.officer)["permissions"]["review_payment"])

        mail.outbox.clear()
        self.assertEqual(self.review(vr, "confirm").json()["fee_status"], "paid")
        self.assertIn("confirmed", mail.outbox[-1].subject)
        self.assertEqual(self.schedule(vr).status_code, 200)

    def test_reject_needs_note_then_applicant_resubmits(self):
        vr = self.open_request()
        self.pay(vr)
        self.assertEqual(self.review(vr, "reject").status_code, 400)
        res = self.review(vr, "reject", note="No such UTR in bank statement")
        self.assertEqual(res.json()["fee_status"], "unpaid")
        self.assertIn("No such UTR", mail.outbox[-1].body)
        self.assertEqual(self.pay(vr, reference="UTR999").json()["fee_status"], "submitted")

    def test_waive_is_admin_only(self):
        vr = self.open_request()
        self.assertEqual(self.review(vr, "waive", note="BPL").status_code, 403)
        self.assertEqual(self.review(vr, "waive", self.admin).status_code, 400)      # note required
        self.assertEqual(self.review(vr, "waive", self.admin, "BPL shopkeeper").json()["fee_status"], "waived")

    def test_no_rate_means_no_fee(self):
        FeeRate.objects.all().delete()
        vr = self.open_request()
        self.assertEqual(self.detail(vr)["fee_status"], "not_required")
