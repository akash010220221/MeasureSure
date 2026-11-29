from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import serializers

from inspections.serializers import InspectionSerializer
from instruments.models import Instrument
from instruments.serializers import INSTRUMENT_INPUT_FIELDS, InstrumentSerializer

from .models import AssignmentChange, RequestDocument, StatusChange, VerificationRequest
from .services import (
    allowed_transitions_for,
    can_act_on,
    can_delete_document,
    can_upload_document,
    open_verification_request,
    withdraw_error,
)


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
    verification_type_display = serializers.CharField(source="get_verification_type_display",
                                                      read_only=True)
    fee_status_display     = serializers.CharField(source="get_fee_status_display", read_only=True)

    class Meta:
        model = VerificationRequest
        fields = [
            "id", "reference",
            "instrument", "instrument_detail",
            "applicant", "applicant_name", "applicant_email",
            "status", "status_display", "remarks",
            "assigned_officer", "assigned_officer_name",
            "verification_type", "verification_type_display",
            "fee_amount", "fee_status", "fee_status_display",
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


class RequestDocumentSerializer(serializers.ModelSerializer):
    doc_type_display = serializers.CharField(source="get_doc_type_display", read_only=True)
    uploaded_by_name = serializers.SerializerMethodField()
    uploaded_by_role = serializers.CharField(source="uploaded_by.role", read_only=True)
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = RequestDocument
        fields = ["id", "doc_type", "doc_type_display", "original_name", "content_type", "size",
                  "uploaded_by_name", "uploaded_by_role", "uploaded_at", "can_delete"]
        read_only_fields = fields

    def get_uploaded_by_name(self, obj):
        return _display_name(obj.uploaded_by)

    def get_can_delete(self, obj):
        request = self.context.get("request")
        return bool(request and can_delete_document(request.user, obj))


class VerificationRequestDetailSerializer(VerificationRequestSerializer):
    """Single request: adds the audit trail, inspection and the caller's next moves."""

    history             = StatusChangeSerializer(many=True, read_only=True)
    assignments         = AssignmentChangeSerializer(many=True, read_only=True)
    inspection          = serializers.SerializerMethodField()
    allowed_transitions = serializers.SerializerMethodField()
    can_assign          = serializers.SerializerMethodField()
    certificate         = serializers.SerializerMethodField()
    documents           = serializers.SerializerMethodField()
    permissions         = serializers.SerializerMethodField()
    payment_instructions = serializers.SerializerMethodField()

    class Meta(VerificationRequestSerializer.Meta):
        fields = [*VerificationRequestSerializer.Meta.fields,
                  "history", "assignments", "inspection", "allowed_transitions", "can_assign",
                  "certificate", "documents",
                  "payment_reference", "payment_date", "fee_note", "payment_instructions",
                  "permissions"]
        read_only_fields = fields

    def _user(self):
        request = self.context.get("request")
        return request.user if request else None

    def get_documents(self, obj):
        return RequestDocumentSerializer(obj.documents.all(), many=True, context=self.context).data

    def get_payment_instructions(self, obj):
        return settings.PAYMENT_INSTRUCTIONS if obj.fee_status == "unpaid" else ""

    def get_permissions(self, obj):
        """What the current user may do on this request (the API re-checks every action)."""
        user = self._user()
        if user is None:
            return {}
        is_owner = obj.applicant_id == user.id
        acting = can_act_on(user, obj) and obj.is_open
        inspection = getattr(obj, "inspection", None)
        FS = VerificationRequest.FeeStatus
        return {
            "withdraw": is_owner and withdraw_error(obj) is None,
            "upload_documents": can_upload_document(user, obj),
            "submit_payment": is_owner and obj.is_open and obj.fee_status == FS.UNPAID,
            "review_payment": acting and obj.fee_status == FS.SUBMITTED,
            "waive_fee": acting and user.role == "admin" and obj.fee_status in (FS.UNPAID, FS.SUBMITTED),
            "set_verification_type": acting and not (inspection and inspection.readings.exists()),
            "reschedule": acting and bool(inspection) and inspection.status == "scheduled",
        }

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


# -- Phase 2 inputs -------------------------------------------------------------

class DocumentUploadSerializer(serializers.Serializer):
    doc_type = serializers.ChoiceField(choices=RequestDocument.DocType.choices)
    file = serializers.FileField()


class WithdrawSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class RescheduleSerializer(serializers.Serializer):
    scheduled_at = serializers.DateTimeField()
    location = serializers.CharField(required=False, allow_blank=True, max_length=255)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class VerificationTypeSerializer(serializers.Serializer):
    verification_type = serializers.ChoiceField(choices=VerificationRequest.VerificationType.choices)


class PaymentSubmitSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=100)
    payment_date = serializers.DateField()


class PaymentReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["confirm", "reject", "waive"])
    note = serializers.CharField(required=False, allow_blank=True, max_length=2000)
