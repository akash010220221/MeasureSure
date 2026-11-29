from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APITestCase

from applications.models import VerificationRequest

from .models import Instrument

User = get_user_model()


def make_user(email, role="applicant"):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name="Test", last_name=role.title(), role=role,
    )


class InstrumentListTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.scale = Instrument.objects.create(owner=self.alice, name="Scale", serial_number="SN-1")
        self.pump = Instrument.objects.create(owner=self.alice, name="Pump", serial_number="SN-2")

    def test_latest_request_and_open_flag(self):
        VerificationRequest.objects.create(applicant=self.alice, instrument=self.scale, status="approved")
        latest = VerificationRequest.objects.create(applicant=self.alice, instrument=self.scale)

        self.client.force_authenticate(self.alice)
        rows = {r["serial_number"]: r for r in self.client.get("/api/instruments/").json()}

        self.assertEqual(rows["SN-1"]["latest_request"]["id"], latest.id)
        self.assertTrue(rows["SN-1"]["has_open_request"])
        self.assertEqual(rows["SN-1"]["request_count"], 2)

        self.assertIsNone(rows["SN-2"]["latest_request"])
        self.assertFalse(rows["SN-2"]["has_open_request"])

    def test_list_query_count_does_not_grow_per_instrument(self):
        for i in range(5):
            inst = Instrument.objects.create(owner=self.alice, name="X", serial_number=f"N-{i}")
            VerificationRequest.objects.create(applicant=self.alice, instrument=inst)
        self.client.force_authenticate(self.alice)
        with CaptureQueriesContext(connection) as ctx:
            self.client.get("/api/instruments/")
        self.assertLessEqual(len(ctx.captured_queries), 3)


class RequestVerificationTests(APITestCase):
    def setUp(self):
        self.alice = make_user("alice@example.com")
        self.bob = make_user("bob@example.com")
        self.officer = make_user("officer@example.com", role="officer")
        self.scale = Instrument.objects.create(owner=self.alice, name="Scale", serial_number="SN-1")
        self.url = f"/api/instruments/{self.scale.id}/request-verification/"

    def test_owner_can_request_then_not_twice(self):
        self.client.force_authenticate(self.alice)
        res = self.client.post(self.url)
        self.assertEqual(res.status_code, 201, res.json())
        self.assertEqual(res.json()["status"], "submitted")

        res = self.client.post(self.url)
        self.assertEqual(res.status_code, 400)
        self.assertIn("open request", res.json()["serial_number"][0])

    def test_reverify_after_approval(self):
        VerificationRequest.objects.create(applicant=self.alice, instrument=self.scale, status="approved")
        self.client.force_authenticate(self.alice)
        self.assertEqual(self.client.post(self.url).status_code, 201)

    def test_other_applicant_gets_404_and_officer_403(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.assertEqual(VerificationRequest.objects.count(), 0)
