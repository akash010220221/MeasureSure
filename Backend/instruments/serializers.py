from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from applications.models import VerificationRequest

from .models import Instrument

INSTRUMENT_INPUT_FIELDS = [
    "name", "category", "manufacturer", "model_number", "serial_number",
    "accuracy_class", "max_capacity", "min_capacity", "scale_interval", "unit",
    "location",
]


class InstrumentSerializer(serializers.ModelSerializer):
    category_display       = serializers.CharField(source="get_category_display", read_only=True)
    accuracy_class_display = serializers.CharField(source="get_accuracy_class_display", read_only=True)
    owner_email            = serializers.EmailField(source="owner.email", read_only=True)

    class Meta:
        model = Instrument
        fields = [
            "id", *INSTRUMENT_INPUT_FIELDS,
            "category_display", "accuracy_class_display",
            "owner", "owner_email", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at"]
        # Serial uniqueness is checked case-insensitively in the submit flow
        validators = []
        extra_kwargs = {"serial_number": {"validators": []}}

    def validate_serial_number(self, value):
        return value.strip()

    def validate(self, attrs):
        """Run the model's clean() so Min/Max/e/unit rules apply to the API too."""
        instance = Instrument(**{k: v for k, v in attrs.items() if k in INSTRUMENT_INPUT_FIELDS})
        try:
            instance.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)
        return attrs


class InstrumentWithStatusSerializer(InstrumentSerializer):
    """
    Instrument + a summary of its most recent verification request.
    The view must prefetch `verification_requests` ordered newest-first,
    otherwise this costs one query per instrument.
    """

    latest_request   = serializers.SerializerMethodField()
    has_open_request = serializers.SerializerMethodField()
    request_count    = serializers.SerializerMethodField()
    current_certificate = serializers.SerializerMethodField()

    class Meta(InstrumentSerializer.Meta):
        fields = [*InstrumentSerializer.Meta.fields, "latest_request", "has_open_request",
                  "request_count", "current_certificate"]

    def _requests(self, obj):
        return list(obj.verification_requests.all())

    def get_latest_request(self, obj):
        reqs = self._requests(obj)
        if not reqs:
            return None
        r = reqs[0]
        return {
            "id": r.id, "reference": r.reference, "status": r.status,
            "status_display": r.get_status_display(), "created_at": r.created_at,
            "updated_at": r.updated_at,
        }

    def get_current_certificate(self, obj):
        """Newest certificate issued for this instrument (may be expired/revoked)."""
        for r in self._requests(obj):  # newest request first
            cert = getattr(r, "certificate", None)
            if cert:
                # Newest certificate → it can't be superseded; skip that query
                return cert.summary(check_superseded=False)
        return None

    def get_has_open_request(self, obj):
        return any(r.status in VerificationRequest.OPEN_STATUSES for r in self._requests(obj))

    def get_request_count(self, obj):
        return len(self._requests(obj))
