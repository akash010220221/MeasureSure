from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Instrument, VerificationRequest

User = get_user_model()


def make_user(email, role="applicant"):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name="Test", last_name=role.title(), role=role,
    )


class VerificationAccessTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.bob = make_user("bob@example.com")
        self.officer = make_user("officer@example.com", role="officer")
        inst = Instrument.objects.create(name="Scale", serial_number="SN-1")
        self.alice_vr = VerificationRequest.objects.create(
            instrument=inst, applicant_name="Alice", applicant_email="alice@example.com"
        )

    def test_anonymous_cannot_list_or_read(self):
        self.assertEqual(self.client.get("/api/verification-requests/").status_code, 401)
        self.assertEqual(
            self.client.get(f"/api/verification-requests/{self.alice_vr.id}/").status_code, 401
        )

    def test_applicant_sees_only_own_requests(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get("/api/verification-requests/").json(), [])
        self.assertEqual(
            self.client.get(f"/api/verification-requests/{self.alice_vr.id}/").status_code, 404
        )

        self.client.force_authenticate(self.alice)
        ids = [r["id"] for r in self.client.get("/api/verification-requests/").json()]
        self.assertEqual(ids, [self.alice_vr.id])

    def test_officer_sees_all(self):
        self.client.force_authenticate(self.officer)
        self.assertEqual(len(self.client.get("/api/verification-requests/").json()), 1)

    def test_submit_uses_logged_in_identity(self):
        self.client.force_authenticate(self.bob)
        res = self.client.post("/api/submit-verification/", {
            "instrument_name": "Fuel Dispenser", "serial_number": "SN-2",
            "applicant_email": "someone-else@example.com",  # must be ignored
        })
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["applicant_email"], "bob@example.com")

    def test_officer_cannot_submit_and_applicant_cannot_list_instruments(self):
        self.client.force_authenticate(self.officer)
        res = self.client.post("/api/submit-verification/", {
            "instrument_name": "X", "serial_number": "SN-3",
        })
        self.assertEqual(res.status_code, 403)

        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.get("/api/instruments/").status_code, 403)
