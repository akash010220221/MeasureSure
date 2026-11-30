from django.contrib.auth.models import AbstractUser, UserManager as BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # A Django superuser is also an administrator inside the app,
        # created by someone with server access, so no email check needed
        extra_fields.setdefault("role", "admin")
        extra_fields.setdefault("email_verified", True)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """
    Custom User model for MeasureSure.
    - Login is via email (not username)
    - Role is assigned at creation; public registration always creates 'applicant'
    - Officers and Admins are created via Django Admin or the Admin management API
    """

    class Role(models.TextChoices):
        APPLICANT = "applicant", "Applicant"
        OFFICER   = "officer",   "Verification Officer"
        ADMIN     = "admin",     "Administrator"

    # Make email the login field
    email = models.EmailField(unique=True)

    # Optional profile fields
    phone        = models.CharField(max_length=20, blank=True)
    organization = models.CharField(max_length=200, blank=True)

    # Set when the user clicks the link in the verification email
    email_verified = models.BooleanField(default=False)

    class Language(models.TextChoices):
        ENGLISH = "en", "English"
        HINDI   = "hi", "हिन्दी (Hindi)"

    # Language for emails (the website remembers its own choice too)
    preferred_language = models.CharField(max_length=5, choices=Language.choices,
                                          default=Language.ENGLISH)
    # Role field — default is always applicant
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.APPLICANT,
    )

    objects = UserManager()

    USERNAME_FIELD  = "email"
    # username, first_name, last_name are still required when creating via CLI
    REQUIRED_FIELDS = ["username", "first_name", "last_name"]

    class Meta:
        verbose_name        = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return f"{self.get_full_name()} <{self.email}> [{self.role}]"

    # ── Convenience properties ──────────────────────────────────────────────
    @property
    def is_applicant(self):
        return self.role == self.Role.APPLICANT

    @property
    def is_officer(self):
        return self.role == self.Role.OFFICER

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN


class OneTimeCode(models.Model):
    """
    A short numeric code emailed to the user to finish registration or sign-in.

    The client receives an opaque `challenge` and sends it back with the code;
    only an HMAC of the code is stored, so neither the database nor EmailLog
    holds a usable code. See accounts/otp.py.
    """

    class Purpose(models.TextChoices):
        REGISTER = "register",       "Verify email"
        LOGIN    = "login",          "Sign in"
        RESET    = "reset_password", "Reset password"

    user         = models.ForeignKey(User, on_delete=models.CASCADE, related_name="one_time_codes")
    purpose      = models.CharField(max_length=20, choices=Purpose.choices)
    challenge    = models.CharField(max_length=64, unique=True)
    code_hash    = models.CharField(max_length=64)
    attempts     = models.PositiveSmallIntegerField(default=0)   # wrong guesses for the current code
    sends        = models.PositiveSmallIntegerField(default=1)   # codes emailed for this challenge
    last_sent_at = models.DateTimeField()
    expires_at   = models.DateTimeField()
    used_at      = models.DateTimeField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user", "purpose"])]

    def __str__(self):
        return f"{self.get_purpose_display()} code for {self.user.email}"
