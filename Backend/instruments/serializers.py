from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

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
