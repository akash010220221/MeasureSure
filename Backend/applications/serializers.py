from django.db import IntegrityError, transaction
from rest_framework import serializers

from instruments.models import Instrument
from instruments.serializers import INSTRUMENT_INPUT_FIELDS, InstrumentSerializer

from .models import VerificationRequest
from .services import open_verification_request


class VerificationRequestSerializer(serializers.ModelSerializer):
    """Read serializer for a verification request."""

    reference         = serializers.CharField(read_only=True)
    instrument_detail = InstrumentSerializer(source="instrument", read_only=True)
    applicant_name    = serializers.SerializerMethodField()
    applicant_email   = serializers.EmailField(source="applicant.email", read_only=True)
    status_display    = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = VerificationRequest
        fields = [
            "id", "reference",
            "instrument", "instrument_detail",
            "applicant", "applicant_name", "applicant_email",
            "status", "status_display", "remarks",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_applicant_name(self, obj):
        return obj.applicant.get_full_name() or obj.applicant.username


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
