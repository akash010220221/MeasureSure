from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

User = get_user_model()

REGISTER = {
    "email": "Asha@Example.com", "username": "asha",
    "first_name": "Asha", "last_name": "Rao",
    "password": "Metrology#2026", "password2": "Metrology#2026",
}


class AuthFlowTests(APITestCase):
    def test_register_always_creates_applicant_with_lowercase_email(self):
        res = self.client.post("/api/auth/register/", {**REGISTER, "role": "admin"})
        self.assertEqual(res.status_code, 201, res.json())
        user = User.objects.get(username="asha")
        self.assertEqual(user.role, "applicant")
        self.assertEqual(user.email, "asha@example.com")

    def test_duplicate_email_is_case_insensitive(self):
        self.client.post("/api/auth/register/", REGISTER)
        res = self.client.post(
            "/api/auth/register/", {**REGISTER, "email": "ASHA@example.com", "username": "asha2"}
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.json())

    def test_weak_password_rejected(self):
        res = self.client.post(
            "/api/auth/register/", {**REGISTER, "password": "12345678", "password2": "12345678"}
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("password", res.json())

    def test_login_any_case_then_logout_blacklists_refresh(self):
        self.client.post("/api/auth/register/", REGISTER)
        res = self.client.post(
            "/api/auth/login/", {"email": "ASHA@example.com", "password": REGISTER["password"]}
        )
        self.assertEqual(res.status_code, 200, res.json())
        body = res.json()
        self.assertEqual(body["user"]["email"], "asha@example.com")

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access']}")
        self.assertEqual(
            self.client.post("/api/auth/logout/", {"refresh": body["refresh"]}).status_code, 200
        )
        self.client.credentials()
        res = self.client.post("/api/auth/token/refresh/", {"refresh": body["refresh"]})
        self.assertEqual(res.status_code, 401)

    def test_wrong_password(self):
        self.client.post("/api/auth/register/", REGISTER)
        res = self.client.post(
            "/api/auth/login/", {"email": "asha@example.com", "password": "nope"}
        )
        self.assertEqual(res.status_code, 401)


def _user(email, role="applicant"):
    return User.objects.create_user(
        email=email, username=email.split("@")[0], password="Str0ng-pass-123",
        first_name="Test", last_name=role.title(), role=role,
    )


class AdminUserManagementTests(APITestCase):
    def setUp(self):
        self.admin = _user("admin@example.com", "admin")
        self.alice = _user("alice@example.com")
        self.officer = _user("officer@example.com", "officer")
        self.client.force_authenticate(self.admin)

    def patch(self, user, **data):
        return self.client.patch(f"/api/auth/users/{user.id}/", data, format="json")

    def test_admin_changes_role(self):
        res = self.patch(self.alice, role="officer")
        self.assertEqual(res.status_code, 200, res.json())
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.role, "officer")

    def test_identity_and_staff_fields_are_read_only(self):
        self.patch(self.alice, email="hacked@example.com", is_staff=True, first_name="X")
        self.alice.refresh_from_db()
        self.assertEqual(
            (self.alice.email, self.alice.is_staff, self.alice.first_name),
            ("alice@example.com", False, "Test"),
        )

    def test_cannot_change_own_role_or_deactivate_self(self):
        self.assertEqual(self.patch(self.admin, role="applicant").status_code, 400)
        self.assertEqual(self.patch(self.admin, is_active=False).status_code, 400)

    def test_officer_with_open_requests_cannot_be_demoted_or_deactivated(self):
        from applications.models import VerificationRequest
        from instruments.models import Instrument

        inst = Instrument.objects.create(owner=self.alice, name="Scale", serial_number="SN-1")
        VerificationRequest.objects.create(
            applicant=self.alice, instrument=inst, assigned_officer=self.officer
        )
        res = self.patch(self.officer, role="applicant")
        self.assertEqual(res.status_code, 400)
        self.assertIn("Reassign", res.json()["detail"][0])
        self.assertEqual(self.patch(self.officer, is_active=False).status_code, 400)

        listed = {u["email"]: u["open_assigned"] for u in self.client.get("/api/auth/users/").json()}
        self.assertEqual(listed["officer@example.com"], 1)

    def test_filters(self):
        res = self.client.get("/api/auth/users/?role=officer")
        self.assertEqual([u["email"] for u in res.json()], ["officer@example.com"])
        res = self.client.get("/api/auth/users/?search=alic")
        self.assertEqual([u["email"] for u in res.json()], ["alice@example.com"])

    def test_non_admins_are_forbidden(self):
        for u in (self.alice, self.officer):
            self.client.force_authenticate(u)
            self.assertEqual(self.client.get("/api/auth/users/").status_code, 403)
            self.assertEqual(self.patch(self.alice, role="admin").status_code, 403)

    def test_put_not_allowed(self):
        res = self.client.put(f"/api/auth/users/{self.alice.id}/", {"role": "officer"}, format="json")
        self.assertEqual(res.status_code, 405)
