import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from notifications.models import EmailLog

from . import security
from .models import OneTimeCode

User = get_user_model()

REGISTER = {
    "email": "Asha@Example.com", "username": "asha",
    "first_name": "Asha", "last_name": "Rao",
    "password": "Metrology#2026", "password2": "Metrology#2026",
}

CODE_RE = re.compile(r"^\s*(\d{6})\s*$", re.M)


def _code_from_last_email():
    """The one-time code in the most recent email's text body."""
    return CODE_RE.findall(mail.outbox[-1].body)[0]


def _start_login(test, email="asha@example.com", password=REGISTER["password"]):
    """POST /login/ with emails delivered; returns the response."""
    with test.captureOnCommitCallbacks(execute=True):
        return test.client.post("/api/auth/login/", {"email": email, "password": password})


def _full_login(test, email="asha@example.com", password=REGISTER["password"]):
    """Sign in all the way → the final { access, user } response (entering a code if asked)."""
    res = _start_login(test, email, password)
    test.assertEqual(res.status_code, 200, res.json())
    if not res.json().get("otp_required"):
        return res
    return test.client.post("/api/auth/otp/verify/",
                            {"challenge": res.json()["challenge"], "code": _code_from_last_email()})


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
        res = _full_login(self, "ASHA@example.com")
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

    def test_verified_user_signs_in_with_password_only(self):
        """Codes are only for registration and forgot password, not every sign-in."""
        self.client.post("/api/auth/register/", REGISTER)
        User.objects.filter(username="asha").update(email_verified=True)
        mail.outbox.clear()
        res = _start_login(self)
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("access", res.json())
        self.assertNotIn("otp_required", res.json())
        self.assertTrue(self.client.cookies["ms_refresh"].value)
        self.assertEqual(mail.outbox, [])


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

    def test_register_emails_a_code_that_verifies_and_signs_in(self):
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post("/api/auth/register/", REGISTER)
        self.assertEqual(res.status_code, 201, res.json())
        body = res.json()
        self.assertEqual((body["otp_required"], body["purpose"]), (True, "verify_email"))
        self.assertNotIn("access", body)
        self.assertEqual(body["email_hint"], "as•••@example.com")
        user = User.objects.get(username="asha")
        self.assertFalse(user.email_verified)
        self.assertEqual(mail.outbox[-1].to, ["asha@example.com"])
        self.assertIn("verification code", mail.outbox[-1].subject)

        res = self.client.post("/api/auth/otp/verify/",
                               {"challenge": body["challenge"], "code": _code_from_last_email()})
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("access", res.json())
        self.assertTrue(self.client.cookies["ms_refresh"].value)
        user.refresh_from_db()
        self.assertTrue(user.email_verified)

    def test_unverified_login_sends_a_verification_code(self):
        self.register()
        res = _start_login(self)
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["purpose"], "verify_email")
        verified = self.client.post("/api/auth/otp/verify/",
                                    {"challenge": res.json()["challenge"], "code": _code_from_last_email()})
        self.assertEqual(verified.status_code, 200, verified.json())
        self.assertTrue(User.objects.get(username="asha").email_verified)

    def test_wrong_password_never_sends_a_code(self):
        self.register()
        mail.outbox.clear()
        self.assertEqual(_start_login(self, password="nope").status_code, 401)
        self.assertEqual(mail.outbox, [])

    def test_verification_code_is_not_stored_in_email_log(self):
        self.register()
        log = EmailLog.objects.get(kind="email_verification_code")
        self.assertIn("Not stored", log.body)
        self.assertFalse(CODE_RE.search(log.body))

    def test_legacy_link_still_verifies(self):
        user = self.register()
        token = security.make_email_verification_token(user)
        res = self.client.post("/api/auth/verify-email/", {"token": token})
        self.assertEqual(res.status_code, 200, res.json())
        # idempotent: clicking the link again is harmless
        self.assertEqual(self.client.post("/api/auth/verify-email/", {"token": token}).status_code, 200)

    def test_bad_or_expired_token(self):
        user = self.register()
        token = security.make_email_verification_token(user)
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
    """Forgot password with an emailed one-time code."""

    NEW = "New-Metrology#2027"

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="asha@example.com", username="asha", password=REGISTER["password"],
            first_name="Asha", last_name="Rao", email_verified=True,
        )

    def request_reset(self, email="asha@example.com"):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/auth/password-reset/", {"email": email})

    def confirm(self, code, password=None, password2=None, email="asha@example.com"):
        password = password or self.NEW
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/auth/password-reset/confirm/", {
                "email": email, "code": code, "password": password, "password2": password2 or password,
            })

    def test_full_reset_flow_signs_out_other_devices(self):
        self.assertEqual(_full_login(self).status_code, 200)
        old = {"refresh": self.client.cookies["ms_refresh"].value}

        res = self.request_reset("ASHA@example.com")
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual((res.json()["email_hint"], res.json()["code_length"]), ("as•••@example.com", 6))
        self.assertIn("password reset code", mail.outbox[-1].subject)
        code = _code_from_last_email()

        res = self.confirm(code)
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("password was changed", mail.outbox[-1].subject.lower())

        # old password is dead, new one signs straight in (no code), old session revoked
        self.assertEqual(self.client.post("/api/auth/login/", {
            "email": "asha@example.com", "password": REGISTER["password"]}).status_code, 401)
        login = _full_login(self, password=self.NEW)
        self.assertEqual(login.status_code, 200, login.json())
        self.assertIn("access", login.json())
        self.assertEqual(self.client.post("/api/auth/token/refresh/",
                                          {"refresh": old["refresh"]}).status_code, 401)
        # the code works once
        self.assertEqual(self.confirm(code, "Another-Pass#2028").json()["code"], "otp_invalid")

    def test_unknown_email_gets_same_answer_and_no_mail(self):
        strip = lambda r: {k: v for k, v in r.json().items() if k != "email_hint"}  # noqa: E731
        known = self.request_reset()
        real_code = _code_from_last_email()
        mail.outbox.clear()
        unknown = self.request_reset("ghost@example.com")
        self.assertEqual(strip(known), strip(unknown))
        self.assertEqual(mail.outbox, [])
        # and a guessed code for it fails exactly like a wrong code for a real account
        ghost = self.confirm("123456", email="ghost@example.com")
        wrong = self.confirm("000000" if real_code != "000000" else "111111")
        self.assertEqual((ghost.status_code, ghost.json()), (wrong.status_code, wrong.json()))

    def test_weak_or_mismatched_password_keeps_the_code(self):
        self.request_reset()
        code = _code_from_last_email()
        self.assertIn("password", self.confirm(code, "12345678").json())
        self.assertIn("password2", self.confirm(code, self.NEW, "Different#2027").json())
        self.assertTrue(User.objects.get(pk=self.user.pk).check_password(REGISTER["password"]))
        self.assertEqual(self.confirm(code).status_code, 200)        # code still valid

    def test_wrong_codes_lock_the_code(self):
        self.request_reset()
        right = _code_from_last_email()
        wrong = "000000" if right != "000000" else "111111"
        for _ in range(5):
            res = self.confirm(wrong)
            self.assertEqual((res.status_code, res.json()["code"]), (400, "otp_invalid"))
        self.assertEqual(self.confirm(right).json()["code"], "otp_invalid")
        self.assertTrue(User.objects.get(pk=self.user.pk).check_password(REGISTER["password"]))

    @override_settings(OTP_TTL_SECONDS=0)
    def test_expired_code(self):
        self.request_reset()
        self.assertEqual(self.confirm(_code_from_last_email()).json()["code"], "otp_invalid")

    def test_resend_waits_for_cooldown_then_replaces_the_code(self):
        self.request_reset()
        first = _code_from_last_email()
        self.request_reset()                                   # within 60 s: nothing new sent
        self.assertEqual(len(mail.outbox), 1)
        OneTimeCode.objects.update(last_sent_at=timezone.now() - timedelta(minutes=2))
        self.request_reset()
        self.assertEqual(len(mail.outbox), 2)
        second = _code_from_last_email()
        if first != second:
            self.assertEqual(self.confirm(first).json()["code"], "otp_invalid")
        self.assertEqual(self.confirm(second).status_code, 200)

    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=0, OTP_RESET_MAX_PER_HOUR=2)
    def test_codes_per_hour_are_capped(self):
        for _ in range(4):
            self.request_reset()
        self.assertEqual(len(mail.outbox), 2)

    def test_reset_code_cannot_open_a_session(self):
        self.request_reset()
        row = OneTimeCode.objects.get(user=self.user, purpose="reset_password")
        res = self.client.post("/api/auth/otp/verify/", {"challenge": row.challenge, "code": _code_from_last_email()})
        self.assertEqual((res.status_code, res.json()["code"]), (400, "otp_session_invalid"))
        self.assertNotIn("ms_refresh", self.client.cookies)

    def test_reset_verifies_an_unverified_email(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=False)
        self.request_reset()
        self.assertEqual(self.confirm(_code_from_last_email()).status_code, 200)
        self.assertTrue(User.objects.get(pk=self.user.pk).email_verified)

    def test_reset_code_not_stored_in_email_log(self):
        self.request_reset()
        log = EmailLog.objects.get(kind="password_reset_code")
        self.assertIn("Not stored", log.body)
        self.assertFalse(CODE_RE.search(log.body))

    def test_legacy_reset_link_still_works(self):
        uid, token = security.make_password_reset_link_parts(self.user)
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post("/api/auth/password-reset/confirm/", {
                "uid": uid, "token": token, "password": self.NEW, "password2": self.NEW})
        self.assertEqual(res.status_code, 200, res.json())
        self.assertTrue(User.objects.get(pk=self.user.pk).check_password(self.NEW))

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
        old = _full_login(self).json()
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


@override_settings(LOGIN_OTP_ENABLED=True)
class LoginOtpTests(APITestCase):
    """Optional second step: password + emailed code at every sign-in (LOGIN_OTP_ENABLED)."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="asha@example.com", username="asha", password=REGISTER["password"],
            first_name="Asha", last_name="Rao", email_verified=True,
        )

    def start(self):
        res = _start_login(self)
        self.assertEqual(res.status_code, 200, res.json())
        return res.json()

    def verify(self, challenge, code):
        return self.client.post("/api/auth/otp/verify/", {"challenge": challenge, "code": code})

    def resend(self, challenge):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/auth/otp/resend/", {"challenge": challenge})

    def test_password_alone_does_not_sign_in(self):
        body = self.start()
        self.assertEqual((body["otp_required"], body["purpose"], body["code_length"]), (True, "login", 6))
        self.assertNotIn("access", body)
        self.assertNotIn("ms_refresh", self.client.cookies)
        self.assertIn("sign-in code", mail.outbox[-1].subject)
        self.assertEqual(mail.outbox[-1].to, ["asha@example.com"])

    def test_code_signs_in_once(self):
        body = self.start()
        code = _code_from_last_email()
        res = self.verify(body["challenge"], code)
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["user"]["email"], "asha@example.com")
        self.assertTrue(self.client.cookies["ms_refresh"]["httponly"])
        again = self.verify(body["challenge"], code)
        self.assertEqual((again.status_code, again.json()["code"]), (400, "otp_session_invalid"))

    def test_code_with_spaces_is_accepted(self):
        body = self.start()
        code = _code_from_last_email()
        self.assertEqual(self.verify(body["challenge"], f"{code[:3]} {code[3:]}").status_code, 200)

    def test_wrong_codes_count_down_then_lock(self):
        body = self.start()
        right = _code_from_last_email()
        wrong = "000000" if right != "000000" else "111111"
        for left in (4, 3, 2, 1):
            res = self.verify(body["challenge"], wrong)
            self.assertEqual((res.status_code, res.json()["code"], res.json()["attempts_left"]),
                             (400, "otp_invalid", left))
        self.assertEqual(self.verify(body["challenge"], wrong).json()["code"], "otp_locked")
        # even the right code no longer works for this code
        self.assertEqual(self.verify(body["challenge"], right).json()["code"], "otp_locked")

    @override_settings(OTP_TTL_SECONDS=0)
    def test_expired_code(self):
        body = self.start()
        res = self.verify(body["challenge"], _code_from_last_email())
        self.assertEqual((res.status_code, res.json()["code"]), (400, "otp_expired"))

    def test_resend_waits_for_cooldown(self):
        body = self.start()
        res = self.resend(body["challenge"])
        self.assertEqual((res.status_code, res.json()["code"]), (429, "otp_resend_wait"))
        self.assertGreater(res.json()["resend_in"], 0)

    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=0, OTP_MAX_SENDS=3)
    def test_resend_replaces_the_code_and_is_limited(self):
        body = self.start()
        first = _code_from_last_email()
        res = self.resend(body["challenge"])
        self.assertEqual(res.status_code, 200, res.json())
        self.assertEqual(res.json()["challenge"], body["challenge"])
        second = _code_from_last_email()
        if first != second:     # (1 in a million they match)
            self.assertEqual(self.verify(body["challenge"], first).json()["code"], "otp_invalid")
        self.assertEqual(self.resend(body["challenge"]).status_code, 200)            # 3rd code
        limited = self.resend(body["challenge"])
        self.assertEqual((limited.status_code, limited.json()["code"]), (429, "otp_resend_limit"))
        self.assertEqual(self.verify(body["challenge"], _code_from_last_email()).status_code, 200)

    def test_new_sign_in_cancels_the_previous_code(self):
        old = self.start()
        old_code = _code_from_last_email()
        self.start()
        res = self.verify(old["challenge"], old_code)
        self.assertEqual(res.json()["code"], "otp_session_invalid")

    def test_code_is_stored_only_as_a_hash(self):
        self.start()
        code = _code_from_last_email()
        row = OneTimeCode.objects.get(user=self.user, used_at__isnull=True)
        self.assertNotIn(code, row.code_hash)
        self.assertEqual(len(row.code_hash), 64)
        log = EmailLog.objects.get(kind="login_code")
        self.assertNotIn(code, log.body)

    def test_unknown_challenge(self):
        res = self.verify("not-a-real-challenge", "123456")
        self.assertEqual((res.status_code, res.json()["code"]), (400, "otp_session_invalid"))

    def test_deactivated_user_cannot_finish(self):
        body = self.start()
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        res = self.verify(body["challenge"], _code_from_last_email())
        self.assertEqual(res.json()["code"], "otp_session_invalid")

    @override_settings(LOGIN_OTP_ENABLED=False)
    def test_setting_can_turn_off_the_login_code(self):
        res = _start_login(self)
        self.assertEqual(res.status_code, 200, res.json())
        self.assertIn("access", res.json())
        self.assertNotIn("otp_required", res.json())

    def test_codes_in_hindi(self):
        from notifications import i18n

        i18n.MISSING.clear()
        User.objects.filter(pk=self.user.pk).update(preferred_language="hi")
        self.start()
        self.assertIn("साइन-इन कोड", mail.outbox[-1].subject)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/api/auth/register/", {**REGISTER, "email": "ravi@example.com",
                                                     "username": "ravi", "preferred_language": "hi"})
        self.assertIn("सत्यापन कोड", mail.outbox[-1].subject)
        self.assertEqual(i18n.MISSING, set())
