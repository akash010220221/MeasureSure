from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

User = get_user_model()


def _check_sms_phone(sms_on, phone):
    """SMS updates need a mobile number we can actually text."""
    from notifications.sms import normalize_phone

    if sms_on and not normalize_phone(phone):
        raise serializers.ValidationError({
            "phone": "Enter a valid mobile number (e.g. +91 98765 43210) to receive SMS updates.",
        })


class RegisterSerializer(serializers.ModelSerializer):
    """
    Public registration — always creates an Applicant.
    'role' is excluded from writable fields so clients cannot self-assign
    Officer or Admin, even if they include it in the request body.
    """

    password  = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, label="Confirm password")

    class Meta:
        model  = User
        fields = [
            "id", "email", "username",
            "first_name", "last_name",
            "phone", "organization",
            "preferred_language", "sms_notifications",
            "password", "password2",
        ]
        read_only_fields = ["id"]

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate(self, attrs):
        _check_sms_phone(attrs.get("sms_notifications"), attrs.get("phone", ""))
        if attrs["password"] != attrs.pop("password2"):
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        # Run Django's AUTH_PASSWORD_VALIDATORS (common / numeric / similar to user)
        candidate = User(
            email=attrs.get("email", ""),
            username=attrs.get("username", ""),
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        # Always Applicant — role is not in validated_data
        user = User.objects.create_user(
            email        = validated_data["email"],
            username     = validated_data["username"],
            first_name   = validated_data.get("first_name", ""),
            last_name    = validated_data.get("last_name", ""),
            phone        = validated_data.get("phone", ""),
            organization = validated_data.get("organization", ""),
            preferred_language = validated_data.get("preferred_language", User.Language.ENGLISH),
            sms_notifications  = validated_data.get("sms_notifications", False),
            password     = validated_data["password"],
            role         = User.Role.APPLICANT,
        )
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Read / update profile. Role is always read-only here."""

    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model  = User
        fields = [
            "id", "email", "username",
            "first_name", "last_name",
            "phone", "organization",
            "role", "role_display",
            "is_active", "email_verified", "date_joined",
            "preferred_language", "sms_notifications",
        ]
        read_only_fields = ["id", "email", "role", "role_display", "is_active",
                            "email_verified", "date_joined"]

    def validate(self, attrs):
        inst = self.instance
        _check_sms_phone(attrs.get("sms_notifications", inst.sms_notifications if inst else False),
                         attrs.get("phone", inst.phone if inst else ""))
        return attrs

    def validate_username(self, value):
        taken = User.objects.filter(username__iexact=value).exclude(pk=self.instance.pk).exists()
        if taken:
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_phone(self, value):
        value = value.strip()
        digits = [c for c in value if c.isdigit()]
        if value and (len(digits) < 10 or any(c not in "0123456789+- ()" for c in value)):
            raise serializers.ValidationError("Enter a valid phone number, e.g. +91 98765 43210.")
        return value


class AdminUserSerializer(serializers.ModelSerializer):
    """
    Admin user management. Only `role`, `is_active` and `email_verified` can be
    changed here; identity fields and Django-admin access (is_staff) stay read-only.
    """

    role_display  = serializers.CharField(source="get_role_display", read_only=True)
    open_assigned = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = [
            "id", "email", "username",
            "first_name", "last_name",
            "phone", "organization",
            "role", "role_display",
            "is_active", "email_verified", "is_staff", "date_joined", "last_login",
            "open_assigned",
        ]
        read_only_fields = [
            "id", "email", "username", "first_name", "last_name", "phone", "organization",
            "is_staff", "date_joined", "last_login",
        ]

    def get_open_assigned(self, obj):
        """Open verification requests this user is currently handling."""
        annotated = getattr(obj, "open_assigned_count", None)  # set by the list view
        if annotated is not None:
            return annotated
        from applications.models import VerificationRequest

        return obj.assigned_requests.filter(status__in=VerificationRequest.OPEN_STATUSES).count()

    def validate(self, attrs):
        user = self.instance
        acting = self.context["request"].user
        if user is None:
            return attrs

        new_role   = attrs.get("role", user.role)
        new_active = attrs.get("is_active", user.is_active)

        if user.pk == acting.pk and (new_role != user.role or not new_active):
            raise serializers.ValidationError(
                {"detail": "You cannot change your own role or deactivate your own account."}
            )

        leaving_officer_duty = user.role == User.Role.OFFICER and (
            new_role != User.Role.OFFICER or not new_active
        )
        if leaving_officer_duty:
            open_count = User.objects.get(pk=user.pk).assigned_requests.filter(
                status__in=["submitted", "under_review", "inspection_scheduled"]
            ).count()
            if open_count:
                raise serializers.ValidationError({
                    "detail": f"{user.get_full_name() or user.email} still has {open_count} open "
                              f"request(s). Reassign them to another officer first.",
                })
        return attrs


class OfficerSerializer(serializers.ModelSerializer):
    """Officer choice for assignment, with current workload."""

    name          = serializers.SerializerMethodField()
    open_requests = serializers.IntegerField(read_only=True)

    class Meta:
        model  = User
        fields = ["id", "name", "email", "open_requests"]
        read_only_fields = fields

    def get_name(self, obj):
        return obj.get_full_name() or obj.username



def _check_new_password(password, password2, user, field="password"):
    if password != password2:
        raise serializers.ValidationError({f"{field}2": "Passwords do not match."})
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({field: list(exc.messages)})


class EmailOnlySerializer(serializers.Serializer):
    """Body for password-reset request and resend-verification."""

    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid       = serializers.CharField()
    token     = serializers.CharField()
    password  = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password     = serializers.CharField(write_only=True)
    new_password2    = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Your current password is incorrect."})
        if attrs["new_password"] == attrs["current_password"]:
            raise serializers.ValidationError(
                {"new_password": "The new password must be different from the current one."})
        _check_new_password(attrs["new_password"], attrs["new_password2"], user, field="new_password")
        return attrs
