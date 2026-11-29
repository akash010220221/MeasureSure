from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

User = get_user_model()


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
            "is_active", "date_joined",
        ]
        read_only_fields = ["id", "email", "role", "role_display", "is_active", "date_joined"]


class AdminUserSerializer(serializers.ModelSerializer):
    """
    Used by Admin endpoints to list / manage users.
    Exposes the role field as writable so an admin can promote users.
    """

    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model  = User
        fields = [
            "id", "email", "username",
            "first_name", "last_name",
            "phone", "organization",
            "role", "role_display",
            "is_active", "is_staff", "date_joined",
        ]
        read_only_fields = ["id", "date_joined"]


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
