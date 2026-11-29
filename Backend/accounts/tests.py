import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from notifications.models import EmailLog

User = get_user_model()

REGISTER = {
    "email": "Asha@Example.com", "username": "asha",
    "first_name": "Asha", "last_name": "Rao",
    "password": "Metrology#2026", "password2": "Metrology#2026",
}


class AuthFlowTests(APITestCase):
    def setUp(self):
        cache.clear()  # login lockout counters / throttles live in the cache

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
        User.objects.filter(username="asha").update(email_verified=True)
        res = self.client.post(
            "/api/auth/login/", {"email": "ASHA@example.com", "password": REGISTER["password"]}
        )
        self.assertEqual(res.status_code, 200, res.json())
        body = res.json()
        self.assertEqual(body["user"]["email"], "asha@example.com")

        self.assertNotIn("refresh", body)                       # never exposed to JS
        cookie = self.client.cookies["ms_refresh"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Strict")
        self.assertEqual(cookie["path"], "/api/auth/")
        old_refresh = cookie.value

        # refresh via cookie rotates the token
        res = self.client.post("/api/auth/token/refresh/")
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("access", res.json())
        self.assertNotEqual(self.client.cookies["ms_refresh"].value, old_refresh)
        # the rotated-out token is dead
        self.assertEqual(self.client.post("/api/auth/token/refresh/",
                                          {"refresh": old_refresh}).status_code, 401)

        current = self.client.cookies["ms_refresh"].value
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 200)
        self.assertEqual(self.client.cookies["ms_refresh"].value, "")      # cookie cleared
        res = self.client.post("/api/auth/token/refresh/", {"refresh": current})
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


# -- Phase 1: verification, password reset, change password, lockout -----------

LINK_RE = re.compile(r"http://localhost:5173/(\S+)")


def _link_from_last_email():
    """Path after FRONTEND_URL in the most recent email's text body."""
    return LINK_RE.findall(mail.outbox[-1].body)[0]


class EmailVerificationTests(APITestCase):
    def setUp(self):
        cache.clear()

    def register(self):
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post("/api/auth/register/", REGISTER)
        self.assertEqual(res.status_code, 201, res.json())
        return User.objects.get(username="asha")

    def login(self, password=REGISTER["password"]):
        return self.client.post("/api/auth/login/", {"email": "asha@example.com", "password": password})

    def test_register_sends_verification_and_blocks_login_until_verified(self):
        user = self.register()
        self.assertFalse(user.email_verified)
        self.assertEqual(mail.outbox[-1].to, ["asha@example.com"])
        self.assertIn("Verify", mail.outbox[-1].subject)

        res = self.login()
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()["code"], "email_not_verified")

        path = _link_from_last_email()             # verify-email/<token>
        self.assertTrue(path.startswith("verify-email/"))
        token = path.split("/", 1)[1]
        res = self.client.post("/api/auth/verify-email/", {"token": token})
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(self.login().status_code, 200)
        # idempotent: clicking the link again is harmless
        self.assertEqual(self.client.post("/api/auth/verify-email/", {"token": token}).status_code, 200)

    def test_verification_link_is_not_stored_in_email_log(self):
        self.register()
        log = EmailLog.objects.get(kind="email_verification")
        self.assertNotIn("verify-email/", log.body)
        self.assertIn("Not stored", log.body)

    def test_bad_or_expired_token(self):
        self.register()
        token = _link_from_last_email().split("/", 1)[1]
        self.assertEqual(self.client.post("/api/auth/verify-email/", {"token": "junk"}).status_code, 400)
        with override_settings(EMAIL_VERIFICATION_MAX_AGE=-1):
            self.assertEqual(self.client.post("/api/auth/verify-email/", {"token": token}).status_code, 400)

    def test_resend_does_not_reveal_accounts(self):
        self.register()
        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            a = self.client.post("/api/auth/verify-email/resend/", {"email": "ASHA@example.com"})
            b = self.client.post("/api/auth/verify-email/resend/", {"email": "nobody@example.com"})
        self.assertEqual((a.status_code, b.status_code), (200, 200))
        self.assertEqual(a.json(), b.json())
        self.assertEqual(len(mail.outbox), 1)

    def test_superusers_are_verified(self):
        su = User.objects.create_superuser(username="root", email="root@example.com",
                                           password="Str0ng-pass-123", first_name="R", last_name="A")
        self.assertTrue(su.email_verified)
        self.assertEqual(su.role, "admin")


class PasswordResetTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="asha@example.com", username="asha", password=REGISTER["password"],
            first_name="Asha", last_name="Rao", email_verified=True,
        )

    def request_reset(self, email="asha@example.com"):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/auth/password-reset/", {"email": email})

    def confirm(self, uid, token, password="New-Metrology#2027", password2=None):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/auth/password-reset/confirm/", {
                "uid": uid, "token": token, "password": password, "password2": password2 or password,
            })

    def test_full_reset_flow_signs_out_other_devices(self):
        self.client.post("/api/auth/login/", {"email": "asha@example.com",
                                              "password": REGISTER["password"]})
        old = {"refresh": self.client.cookies["ms_refresh"].value}
        res = self.request_reset("ASHA@example.com")
        self.assertEqual(res.status_code, 200)
        _, uid, token = _link_from_last_email().split("/")      # reset-password/<uid>/<token>

        res = self.confirm(uid, token)
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("password was changed", mail.outbox[-1].subject.lower())

        # new password works, old refresh token is dead, link can't be reused
        login = self.client.post("/api/auth/login/", {"email": "asha@example.com",
                                                      "password": "New-Metrology#2027"})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(self.client.post("/api/auth/token/refresh/",
                                          {"refresh": old["refresh"]}).status_code, 401)
        self.assertEqual(self.confirm(uid, token, "Another-Pass#2028").status_code, 400)

    def test_unknown_email_gets_same_answer_and_no_mail(self):
        known = self.request_reset()
        mail.outbox.clear()
        unknown = self.request_reset("ghost@example.com")
        self.assertEqual(known.json(), unknown.json())
        self.assertEqual(mail.outbox, [])

    def test_weak_or_mismatched_new_password(self):
        self.request_reset()
        _, uid, token = _link_from_last_email().split("/")
        self.assertEqual(self.confirm(uid, token, "12345678").status_code, 400)
        self.assertEqual(self.confirm(uid, token, "New-Metrology#2027", "Different#2027").status_code, 400)
        self.assertTrue(User.objects.get(pk=self.user.pk).check_password(REGISTER["password"]))

    def test_reset_link_not_stored_in_email_log(self):
        self.request_reset()
        self.assertNotIn("reset-password/", EmailLog.objects.get(kind="password_reset").body)

    def test_reset_requests_are_rate_limited(self):
        codes = [self.client.post("/api/auth/password-reset/", {"email": "x@example.com"}).status_code
                 for _ in range(6)]
        self.assertEqual(codes[-1], 429)


class ChangePasswordAndProfileTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="asha@example.com", username="asha", password=REGISTER["password"],
            first_name="Asha", last_name="Rao", email_verified=True,
        )
        _user("other@example.com")

    def test_change_password(self):
        old = self.client.post("/api/auth/login/", {"email": "asha@example.com",
                                                    "password": REGISTER["password"]}).json()
        old["refresh"] = self.client.cookies["ms_refresh"].value
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {old['access']}")
        url = "/api/auth/change-password/"
        wrong = self.client.post(url, {"current_password": "nope", "new_password": "New-Pass#2027",
                                       "new_password2": "New-Pass#2027"})
        self.assertEqual(wrong.status_code, 400)
        self.assertIn("current_password", wrong.json())

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(url, {"current_password": REGISTER["password"],
                                         "new_password": "New-Pass#2027", "new_password2": "New-Pass#2027"})
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("access", res.json())
        self.assertIn("password was changed", mail.outbox[-1].subject.lower())
        # old session's refresh token is revoked; the new one works
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/token/refresh/",
                                          {"refresh": old["refresh"]}).status_code, 401)
        self.assertNotIn("refresh", res.json())
        self.assertEqual(self.client.post("/api/auth/token/refresh/").status_code, 200)  # new cookie

    def test_profile_update_rules(self):
        self.client.force_authenticate(self.user)
        res = self.client.patch("/api/auth/profile/", {"organization": "Rao Traders",
                                                        "phone": "+91 98765 43210",
                                                        "email": "hacker@example.com",
                                                        "role": "admin"}, format="json")
        self.assertEqual(res.status_code, 200, res.json())
        self.user.refresh_from_db()
        self.assertEqual((self.user.organization, self.user.email, self.user.role),
                         ("Rao Traders", "asha@example.com", "applicant"))
        self.assertEqual(self.client.patch("/api/auth/profile/", {"username": "OTHER"},
                                           format="json").status_code, 400)
        self.assertEqual(self.client.patch("/api/auth/profile/", {"phone": "abc"},
                                           format="json").status_code, 400)


class LoginLockoutTests(APITestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user(email="asha@example.com", username="asha",
                                 password=REGISTER["password"], first_name="A", last_name="R",
                                 email_verified=True)

    def login(self, password):
        return self.client.post("/api/auth/login/", {"email": "asha@example.com", "password": password})

    def test_lockout_after_five_failures(self):
        for _ in range(5):
            self.assertEqual(self.login("wrong").status_code, 401)
        locked = self.login(REGISTER["password"])          # even the right password
        self.assertEqual(locked.status_code, 429)
        self.assertEqual(locked.json()["code"], "locked")
        cache.clear()                                       # lockout window passes
        self.assertEqual(self.login(REGISTER["password"]).status_code, 200)

    def test_success_resets_the_counter(self):
        for _ in range(4):
            self.login("wrong")
        self.assertEqual(self.login(REGISTER["password"]).status_code, 200)
        for _ in range(4):
            self.assertEqual(self.login("wrong").status_code, 401)
