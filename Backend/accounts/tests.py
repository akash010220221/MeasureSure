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
