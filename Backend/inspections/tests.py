from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from applications.models import StatusChange, VerificationRequest
from instruments.models import Instrument

from .metrology import weighing_mpe
from .models import Inspection

User = get_user_model()
D = Decimal


class WeighingMpeTests(SimpleTestCase):
    """OIML R 76 initial-verification bands, class III, e = 0.02 kg."""

    def test_class_iii_bands(self):
        e = D("0.02")
        self.assertEqual(weighing_mpe("III", e, D("10")), D("0.010"))    # 500e  → 0.5e
        self.assertEqual(weighing_mpe("III", e, D("10.02")), D("0.02"))  # 501e  → 1e
        self.assertEqual(weighing_mpe("III", e, D("40")), D("0.02"))     # 2000e → 1e
        self.assertEqual(weighing_mpe("III", e, D("40.02")), D("0.030")) # >2000e → 1.5e

    def test_other_classes(self):
        self.assertEqual(weighing_mpe("II", D("0.001"), D("5")), D("0.0005"))   # 5000e
        self.assertEqual(weighing_mpe("IIII", D("1"), D("51")), D("1"))         # 51e
        self.assertEqual(weighing_mpe("I", D("0.0001"), D("5")), D("0.00005"))  # 50000e

    def test_missing_data_returns_none(self):
        self.assertIsNone(weighing_mpe("", D("0.02"), D("1")))
        self.assertIsNone(weighing_mpe("III", None, D("1")))


def make_user(email, role="applicant"):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name="Test", last_name=role.title(), role=role,
    )


class OfficerWorkflowTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.officer = make_user("officer@example.com", role="officer")
        self.officer2 = make_user("officer2@example.com", role="officer")
        self.admin = make_user("admin@example.com", role="admin")

        self.client.force_authenticate(self.alice)
        res = self.client.post("/api/submit-verification/", {
            "name": "Platform Scale", "serial_number": "SN-1", "category": "weighing",
            "accuracy_class": "III", "max_capacity": "150", "min_capacity": "0.4",
            "scale_interval": "0.02", "unit": "kg", "location": "Shop 4, Market Road",
        })
        self.assertEqual(res.status_code, 201, res.json())
        self.vr_id = res.json()["id"]
        self.base = f"/api/verification-requests/{self.vr_id}/"

    # helpers
    def move(self, user, to_status, **extra):
        self.client.force_authenticate(user)
        return self.client.post(self.base + "transition/", {"to_status": to_status, **extra})

    def schedule(self, user=None):
        when = (timezone.now() + timedelta(days=2)).isoformat()
        return self.move(user or self.officer, "inspection_scheduled", scheduled_at=when)

    def inspection_id(self):
        return Inspection.objects.get(request_id=self.vr_id).id

    def add_reading(self, ref, ind, **extra):
        self.client.force_authenticate(self.officer)
        return self.client.post(
            f"/api/inspections/{self.inspection_id()}/readings/",
            {"reference_value": ref, "indicated_value": ind, **extra},
        )

    def complete(self):
        self.client.force_authenticate(self.officer)
        return self.client.post(f"/api/inspections/{self.inspection_id()}/complete/",
                                {"seal_number": "SEAL-42"})

    # tests
    def test_submission_creates_history_row(self):
        h = StatusChange.objects.get(request_id=self.vr_id)
        self.assertEqual((h.from_status, h.to_status, h.changed_by), ("", "submitted", self.alice))

    def test_full_happy_path_with_auto_mpe(self):
        res = self.move(self.officer, "under_review")
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["assigned_officer_name"], "Test Officer")

        res = self.schedule()
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["inspection"]["location"], "Shop 4, Market Road")
        self.assertTrue(res.json()["inspection"]["auto_mpe"])

        res = self.add_reading("10", "10.01")           # MPE 0.5e = 0.01 → within
        self.assertEqual(res.status_code, 201, res.json())
        self.assertEqual(D(res.json()["mpe"]), D("0.01"))
        self.assertTrue(res.json()["within_mpe"])
        self.add_reading("100", "99.98")                 # MPE 1.5e = 0.03 → within

        res = self.complete()
        self.assertEqual(res.json()["result"], "pass")

        res = self.move(self.officer, "approved", remarks="Verified and stamped.")
        self.assertEqual(res.status_code, 200, res.json())
        body = res.json()
        self.assertEqual(body["status"], "approved")
        self.assertEqual(
            [h["to_status"] for h in body["history"]],
            ["submitted", "under_review", "inspection_scheduled", "approved"],
        )
        self.assertEqual(body["allowed_transitions"], [])

        # Applicant sees the trail and the inspection on their own request
        self.client.force_authenticate(self.alice)
        mine = self.client.get(self.base).json()
        self.assertEqual(len(mine["history"]), 4)
        self.assertEqual(mine["inspection"]["result"], "pass")
        self.assertEqual(mine["allowed_transitions"], [])

    def test_failed_inspection_blocks_approval(self):
        self.move(self.officer, "under_review")
        self.schedule()
        self.add_reading("10", "10.05")                  # error 0.05 > MPE 0.01
        self.assertEqual(self.complete().json()["result"], "fail")
        res = self.move(self.officer, "approved")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.move(self.officer, "rejected", remarks="Out of tolerance").status_code, 200)

    def test_cannot_approve_before_inspection_completed(self):
        self.move(self.officer, "under_review")
        self.schedule()
        self.assertEqual(self.move(self.officer, "approved").status_code, 400)
        self.assertEqual(self.complete().status_code, 400)  # no readings yet

    def test_illegal_transition_and_rejection_needs_remarks(self):
        self.assertEqual(self.move(self.officer, "approved").status_code, 400)
        self.assertEqual(self.move(self.officer, "rejected").status_code, 400)
        self.assertEqual(self.move(self.officer, "rejected", remarks="Docs missing").status_code, 200)
        self.assertEqual(self.move(self.officer, "under_review").status_code, 400)  # final state

    def test_schedule_must_be_in_future(self):
        self.move(self.officer, "under_review")
        past = (timezone.now() - timedelta(hours=1)).isoformat()
        res = self.move(self.officer, "inspection_scheduled", scheduled_at=past)
        self.assertEqual(res.status_code, 400)
        self.assertIn("scheduled_at", res.json())

    def test_other_officer_locked_out_but_admin_can_act(self):
        self.move(self.officer, "under_review")
        self.assertEqual(self.move(self.officer2, "rejected", remarks="x").status_code, 403)
        self.client.force_authenticate(self.officer2)
        self.assertEqual(self.client.get(self.base).json()["allowed_transitions"], [])
        self.assertEqual(self.schedule(self.admin).status_code, 200)

    def test_applicant_cannot_transition_or_record_readings(self):
        self.assertEqual(self.move(self.alice, "under_review").status_code, 403)
        self.move(self.officer, "under_review")
        self.schedule()
        self.client.force_authenticate(self.alice)
        res = self.client.post(
            f"/api/inspections/{self.inspection_id()}/readings/",
            {"reference_value": "1", "indicated_value": "1"},
        )
        self.assertEqual(res.status_code, 403)

    def test_manual_mpe_required_for_non_weighing(self):
        Instrument.objects.filter(serial_number="SN-1").update(category="volume")
        self.move(self.officer, "under_review")
        self.schedule()
        res = self.add_reading("5", "5.01")
        self.assertEqual(res.status_code, 400)
        self.assertIn("mpe", res.json())
        self.assertEqual(self.add_reading("5", "5.01", mpe="0.025").status_code, 201)

    def test_rejecting_cancels_scheduled_inspection(self):
        self.move(self.officer, "under_review")
        self.schedule()
        self.move(self.officer, "rejected", remarks="Applicant withdrew")
        self.assertEqual(Inspection.objects.get(pk=self.inspection_id()).status, "cancelled")

    def test_officer_filters(self):
        self.client.force_authenticate(self.officer)
        self.assertEqual(len(self.client.get("/api/verification-requests/?assigned=unassigned").json()), 1)
        self.move(self.officer, "under_review")
        self.client.force_authenticate(self.officer)
        self.assertEqual(len(self.client.get("/api/verification-requests/?assigned=me").json()), 1)
        self.assertEqual(
            len(self.client.get("/api/verification-requests/?status=submitted,under_review").json()), 1
        )
        self.assertEqual(VerificationRequest.objects.get(pk=self.vr_id).assigned_officer, self.officer)


class InspectionAdminTests(APITestCase):
    """Regression: /admin/inspections/inspection/add/ crashed on blank reading rows."""

    def setUp(self):
        su = User.objects.create_superuser(
            username="root", email="root@example.com", password="Str0ng-pass-123",
            first_name="Root", last_name="Admin",
        )
        alice = make_user("alice@example.com")
        officer = make_user("officer@example.com", role="officer")
        inst = Instrument.objects.create(owner=alice, name="Scale", serial_number="SN-1")
        vr = VerificationRequest.objects.create(applicant=alice, instrument=inst)
        self.inspection = Inspection.objects.create(
            request=vr, officer=officer, scheduled_at=timezone.now() + timedelta(days=1)
        )
        self.inspection.readings.create(reference_value=10, indicated_value=D("10.01"), mpe=D("0.01"))
        self.client.force_login(su)

    def test_list_and_view_pages_render(self):
        self.assertEqual(self.client.get("/admin/inspections/inspection/").status_code, 200)
        res = self.client.get(f"/admin/inspections/inspection/{self.inspection.id}/change/")
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "10.01")

    def test_add_and_edit_are_blocked(self):
        self.assertEqual(self.client.get("/admin/inspections/inspection/add/").status_code, 403)
        res = self.client.post(f"/admin/inspections/inspection/{self.inspection.id}/change/",
                               {"status": "completed", "result": "pass"})
        self.assertEqual(res.status_code, 403)
        self.inspection.refresh_from_db()
        self.assertEqual(self.inspection.status, "scheduled")

    def test_blank_reading_properties_are_none(self):
        from .models import InspectionReading
        blank = InspectionReading()
        self.assertIsNone(blank.error)
        self.assertIsNone(blank.within_mpe)
