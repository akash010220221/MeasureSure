from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import serializers

from inspections.serializers import InspectionSerializer
from instruments.models import Instrument
from instruments.serializers import INSTRUMENT_INPUT_FIELDS, InstrumentSerializer

from .models import AssignmentChange, StatusChange, VerificationRequest
from .services import allowed_transitions_for, open_verification_request


def _display_name(user):
    return (user.get_full_name() or user.username) if user else None


class VerificationRequestSerializer(serializers.ModelSerializer):
    """Read serializer for a verification request (list rows)."""

    reference              = serializers.CharField(read_only=True)
    instrument_detail      = InstrumentSerializer(source="instrument", read_only=True)
    applicant_name         = serializers.SerializerMethodField()
    applicant_email        = serializers.EmailField(source="applicant.email", read_only=True)
    status_display         = serializers.CharField(source="get_status_display", read_only=True)
    assigned_officer_name  = serializers.SerializerMethodField()

    class Meta:
        model = VerificationRequest
        fields = [
            "id", "reference",
            "instrument", "instrument_detail",
            "applicant", "applicant_name", "applicant_email",
            "status", "status_display", "remarks",
            "assigned_officer", "assigned_officer_name",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_applicant_name(self, obj):
        return _display_name(obj.applicant)

    def get_assigned_officer_name(self, obj):
        return _display_name(obj.assigned_officer)


class StatusChangeSerializer(serializers.ModelSerializer):
    from_status_display = serializers.CharField(source="get_from_status_display", read_only=True)
    to_status_display   = serializers.CharField(source="get_to_status_display", read_only=True)
    changed_by_name     = serializers.SerializerMethodField()
    changed_by_role     = serializers.CharField(source="changed_by.role", read_only=True)

    class Meta:
        model = StatusChange
        fields = [
            "id", "from_status", "from_status_display", "to_status", "to_status_display",
            "changed_by_name", "changed_by_role", "remarks", "created_at",
        ]
        read_only_fields = fields

    def get_changed_by_name(self, obj):
        return _display_name(obj.changed_by)


class AssignmentChangeSerializer(serializers.ModelSerializer):
    from_officer_name = serializers.SerializerMethodField()
    to_officer_name   = serializers.SerializerMethodField()
    changed_by_name   = serializers.SerializerMethodField()
    changed_by_role   = serializers.CharField(source="changed_by.role", read_only=True)

    class Meta:
        model = AssignmentChange
        fields = [
            "id", "from_officer", "from_officer_name", "to_officer", "to_officer_name",
            "changed_by_name", "changed_by_role", "created_at",
        ]
        read_only_fields = fields

    def get_from_officer_name(self, obj):
        return _display_name(obj.from_officer)

    def get_to_officer_name(self, obj):
        return _display_name(obj.to_officer)

    def get_changed_by_name(self, obj):
        return _display_name(obj.changed_by)


class VerificationRequestDetailSerializer(VerificationRequestSerializer):
    """Single request: adds the audit trail, inspection and the caller's next moves."""

    history             = StatusChangeSerializer(many=True, read_only=True)
    assignments         = AssignmentChangeSerializer(many=True, read_only=True)
    inspection          = serializers.SerializerMethodField()
    allowed_transitions = serializers.SerializerMethodField()
    can_assign          = serializers.SerializerMethodField()
    certificate         = serializers.SerializerMethodField()

    class Meta(VerificationRequestSerializer.Meta):
        fields = [*VerificationRequestSerializer.Meta.fields,
                  "history", "assignments", "inspection", "allowed_transitions", "can_assign",
                  "certificate"]
        read_only_fields = fields

    def get_certificate(self, obj):
        cert = getattr(obj, "certificate", None)  # reverse OneToOne raises if missing
        return cert.summary() if cert else None

    def get_can_assign(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.role == "admin" and obj.is_open)

    def get_inspection(self, obj):
        inspection = getattr(obj, "inspection", None)  # reverse OneToOne raises if missing
        return InspectionSerializer(inspection).data if inspection else None

    def get_allowed_transitions(self, obj):
        request = self.context.get("request")
        return allowed_transitions_for(request.user, obj) if request else []


class AssignSerializer(serializers.Serializer):
    """POST body for /api/verification-requests/<pk>/assign/  ({"officer": null} unassigns)"""

    officer = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.all(), allow_null=True
    )


class TransitionSerializer(serializers.Serializer):
    """POST body for /api/verification-requests/<pk>/transition/"""

    to_status    = serializers.ChoiceField(choices=VerificationRequest.Status.choices)
    remarks      = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    scheduled_at = serializers.DateTimeField(required=False)
    location     = serializers.CharField(required=False, allow_blank=True, max_length=255)


class VerificationSubmissionSerializer(InstrumentSerializer):
    """
    POST body for /api/submit-verification/: the instrument's details.
    - New serial number            → registers the instrument to the applicant
    - Serial already owned by them → reuses it (stored details are kept)
    - Serial owned by someone else → rejected
    Then opens a VerificationRequest, unless one is already open.
    The view passes `applicant=request.user` into save().
    """

    # Drop the read-only display fields declared on InstrumentSerializer
    category_display = None
    accuracy_class_display = None
    owner_email = None

    class Meta(InstrumentSerializer.Meta):
        fields = INSTRUMENT_INPUT_FIELDS

    def create(self, validated_data):
        applicant = validated_data.pop("applicant")
        serial = validated_data["serial_number"]

        try:
            with transaction.atomic():
                instrument = (
                    Instrument.objects.select_for_update()
                    .filter(serial_number__iexact=serial)
                    .first()
                )
                if instrument is None:
                    instrument = Instrument.objects.create(owner=applicant, **validated_data)
                return open_verification_request(applicant, instrument)
        except IntegrityError:
            # Two applicants registered the same new serial at the same moment
            raise serializers.ValidationError({
                "serial_number": ["This serial number was just registered. Please try again."],
            })
