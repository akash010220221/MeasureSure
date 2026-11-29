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
