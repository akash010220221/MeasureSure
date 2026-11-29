from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from instruments.models import Instrument

from .models import VerificationRequest

User = get_user_model()


def make_user(email, role="applicant"):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name="Test", last_name=role.title(), role=role,
    )


SUBMIT = {"name": "Platform Scale", "serial_number": "SN-100"}


class VerificationAccessTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.bob = make_user("bob@example.com")
        self.officer = make_user("officer@example.com", role="officer")
        inst = Instrument.objects.create(owner=self.alice, name="Scale", serial_number="SN-1")
        self.alice_vr = VerificationRequest.objects.create(applicant=self.alice, instrument=inst)

    def test_anonymous_cannot_list_or_read(self):
        self.assertEqual(self.client.get("/api/verification-requests/").status_code, 401)
        self.assertEqual(
            self.client.get(f"/api/verification-requests/{self.alice_vr.id}/").status_code, 401
        )
        self.assertEqual(self.client.get("/api/instruments/").status_code, 401)

    def test_applicant_sees_only_own_requests_and_instruments(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get("/api/verification-requests/").json(), [])
        self.assertEqual(self.client.get("/api/instruments/").json(), [])
        self.assertEqual(
            self.client.get(f"/api/verification-requests/{self.alice_vr.id}/").status_code, 404
        )

        self.client.force_authenticate(self.alice)
        body = self.client.get("/api/verification-requests/").json()
        self.assertEqual([r["id"] for r in body], [self.alice_vr.id])
        self.assertEqual(body[0]["applicant_email"], "alice@example.com")
        self.assertEqual(body[0]["reference"], f"VR-{self.alice_vr.id}")

    def test_officer_sees_all(self):
        make_user("carol@example.com")
        self.client.force_authenticate(self.officer)
        self.assertEqual(len(self.client.get("/api/verification-requests/").json()), 1)
        self.assertEqual(len(self.client.get("/api/instruments/").json()), 1)

    def test_officer_cannot_submit(self):
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.client.post("/api/submit-verification/", SUBMIT).status_code, 403)


class SubmitVerificationTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.bob = make_user("bob@example.com")

    def submit(self, user, **extra):
        self.client.force_authenticate(user)
        return self.client.post("/api/submit-verification/", {**SUBMIT, **extra})

    def test_submit_registers_instrument_to_applicant(self):
        res = self.submit(self.alice, applicant="999", owner="999")  # must be ignored
        self.assertEqual(res.status_code, 201, res.json())
        vr = VerificationRequest.objects.get(pk=res.json()["id"])
        self.assertEqual(vr.applicant, self.alice)
        self.assertEqual(vr.instrument.owner, self.alice)

    def test_cannot_open_second_request_while_one_is_open(self):
        self.assertEqual(self.submit(self.alice).status_code, 201)
        res = self.submit(self.alice, serial_number="sn-100")  # same serial, other case
        self.assertEqual(res.status_code, 400)
        self.assertIn("open request", res.json()["serial_number"][0])

    def test_can_reverify_after_previous_request_closed(self):
        first = self.submit(self.alice).json()
        VerificationRequest.objects.filter(pk=first["id"]).update(status="approved")
        res = self.submit(self.alice)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["instrument"], first["instrument"])
        self.assertEqual(Instrument.objects.count(), 1)

    def test_serial_owned_by_someone_else_is_rejected(self):
        self.submit(self.alice)
        res = self.submit(self.bob)
        self.assertEqual(res.status_code, 400)
        self.assertIn("another account", res.json()["serial_number"][0])

    def test_metrology_fields_are_validated(self):
        res = self.submit(self.alice, max_capacity="100", min_capacity="200", unit="kg")
        self.assertEqual(res.status_code, 400)
        self.assertIn("min_capacity", res.json())

        res = self.submit(self.alice, max_capacity="100")
        self.assertEqual(res.status_code, 400)
        self.assertIn("unit", res.json())

        res = self.submit(
            self.alice, category="weighing", accuracy_class="III",
            max_capacity="150", min_capacity="0.4", scale_interval="0.02", unit="kg",
        )
        self.assertEqual(res.status_code, 201, res.json())
        self.assertEqual(res.json()["instrument_detail"]["accuracy_class_display"],
                         "Class III (Medium)")


class AssignmentTests(APITestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone

        self.alice = make_user("alice@example.com")
        self.off1 = make_user("off1@example.com", role="officer")
        self.off2 = make_user("off2@example.com", role="officer")
        self.admin = make_user("admin@example.com", role="admin")
        inst = Instrument.objects.create(owner=self.alice, name="Scale", serial_number="SN-1")
        self.vr = VerificationRequest.objects.create(applicant=self.alice, instrument=inst)
        self.url = f"/api/verification-requests/{self.vr.id}/assign/"
        self.future = (timezone.now() + timedelta(days=1)).isoformat()

    def assign(self, user, officer_id):
        self.client.force_authenticate(user)
        return self.client.post(self.url, {"officer": officer_id}, format="json")

    def test_admin_assigns_and_reassigns_with_audit_log(self):
        res = self.assign(self.admin, self.off1.id)
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["assigned_officer"], self.off1.id)
        res = self.assign(self.admin, self.off2.id)
        log = res.json()["assignments"]
        self.assertEqual([(a["from_officer"], a["to_officer"]) for a in log],
                         [(None, self.off1.id), (self.off1.id, self.off2.id)])
        self.assertTrue(res.json()["can_assign"])

    def test_assigned_officer_gets_access_others_locked_out(self):
        self.assign(self.admin, self.off2.id)
        self.client.force_authenticate(self.off1)
        res = self.client.post(f"/api/verification-requests/{self.vr.id}/transition/",
                               {"to_status": "under_review"})
        self.assertEqual(res.status_code, 403)
        self.client.force_authenticate(self.off2)
        res = self.client.post(f"/api/verification-requests/{self.vr.id}/transition/",
                               {"to_status": "under_review"})
        self.assertEqual(res.status_code, 200)

    def test_only_admin_can_assign(self):
        self.assertEqual(self.assign(self.off1, self.off1.id).status_code, 403)
        self.assertEqual(self.assign(self.alice, self.off1.id).status_code, 403)

    def test_cannot_assign_non_officer_or_inactive(self):
        self.assertEqual(self.assign(self.admin, self.alice.id).status_code, 400)
        self.off1.is_active = False
        self.off1.save()
        self.assertEqual(self.assign(self.admin, self.off1.id).status_code, 400)

    def test_cannot_reassign_closed_request(self):
        self.vr.status = "approved"
        self.vr.save()
        res = self.assign(self.admin, self.off1.id)
        self.assertEqual(res.status_code, 400)
        self.assertIn("Closed", res.json()["officer"][0])

    def test_reassign_moves_scheduled_inspection_and_blocks_unassign(self):
        from inspections.models import Inspection

        self.assign(self.admin, self.off1.id)
        self.client.force_authenticate(self.off1)
        base = f"/api/verification-requests/{self.vr.id}/transition/"
        self.client.post(base, {"to_status": "under_review"})
        self.client.post(base, {"to_status": "inspection_scheduled", "scheduled_at": self.future})

        self.assertEqual(self.assign(self.admin, None).status_code, 400)
        self.assertEqual(self.assign(self.admin, self.off2.id).status_code, 200)
        self.assertEqual(Inspection.objects.get(request=self.vr).officer, self.off2)

    def test_self_claim_is_logged(self):
        self.client.force_authenticate(self.off1)
        res = self.client.post(f"/api/verification-requests/{self.vr.id}/transition/",
                               {"to_status": "under_review"})
        log = res.json()["assignments"]
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["to_officer"], self.off1.id)
        self.assertFalse(res.json()["can_assign"])  # officers don't get the assign control

    def test_officer_list_with_workload_and_filter(self):
        self.assign(self.admin, self.off1.id)
        self.client.force_authenticate(self.admin)
        rows = {r["email"]: r["open_requests"] for r in self.client.get("/api/auth/officers/").json()}
        self.assertEqual(rows, {"off1@example.com": 1, "off2@example.com": 0})
        res = self.client.get(f"/api/verification-requests/?assigned={self.off1.id}")
        self.assertEqual([r["id"] for r in res.json()], [self.vr.id])
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.get("/api/auth/officers/").status_code, 403)


class AdminAssignmentTests(APITestCase):
    def setUp(self):
        self.su = User.objects.create_superuser(
            username="root", email="root@example.com", password="Str0ng-pass-123",
            first_name="Root", last_name="Admin",
        )
        self.alice = make_user("alice@example.com")
        self.off1 = make_user("off1@example.com", role="officer")
        inst = Instrument.objects.create(owner=self.alice, name="Scale", serial_number="SN-1")
        self.vr = VerificationRequest.objects.create(applicant=self.alice, instrument=inst)
        self.client.force_login(self.su)

    def test_change_form_assigns_through_service(self):
        url = f"/admin/applications/verificationrequest/{self.vr.id}/change/"
        self.assertEqual(self.client.get(url).status_code, 200)
        res = self.client.post(url, {
            "assigned_officer": self.off1.id,
            # empty inline management forms
            "assignments-TOTAL_FORMS": 0, "assignments-INITIAL_FORMS": 0,
            "documents-TOTAL_FORMS": 0, "documents-INITIAL_FORMS": 0,
            "history-TOTAL_FORMS": 0, "history-INITIAL_FORMS": 0,
        })
        self.assertEqual(res.status_code, 302)
        self.vr.refresh_from_db()
        self.assertEqual(self.vr.assigned_officer, self.off1)
        self.assertEqual(self.vr.assignments.get().changed_by, self.su)

    def test_change_form_rejects_non_officer(self):
        url = f"/admin/applications/verificationrequest/{self.vr.id}/change/"
        res = self.client.post(url, {
            "assigned_officer": self.alice.id,
            "assignments-TOTAL_FORMS": 0, "assignments-INITIAL_FORMS": 0,
            "documents-TOTAL_FORMS": 0, "documents-INITIAL_FORMS": 0,
            "history-TOTAL_FORMS": 0, "history-INITIAL_FORMS": 0,
        })
        self.assertEqual(res.status_code, 200)  # form redisplayed with an error
        self.vr.refresh_from_db()
        self.assertIsNone(self.vr.assigned_officer)

    def test_bulk_assign_action(self):
        res = self.client.post("/admin/applications/verificationrequest/", {
            "action": f"assign_to_officer_{self.off1.id}",
            "_selected_action": [self.vr.id],
        })
        self.assertEqual(res.status_code, 302)
        self.vr.refresh_from_db()
        self.assertEqual(self.vr.assigned_officer, self.off1)
