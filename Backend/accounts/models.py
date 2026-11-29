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

    # Language for emails and SMS (the website remembers its own choice too)
    preferred_language = models.CharField(max_length=5, choices=Language.choices,
                                          default=Language.ENGLISH)
    # Opt-in: SMS updates go to `phone` only when this is on
    sms_notifications = models.BooleanField(default=False)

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
