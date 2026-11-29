from rest_framework import serializers

from .metrology import MPE_FACTOR, default_mpe_for
from .models import Inspection, InspectionReading


class InspectionReadingSerializer(serializers.ModelSerializer):
    error      = serializers.DecimalField(max_digits=15, decimal_places=6, read_only=True)
    within_mpe = serializers.BooleanField(read_only=True)
    # Optional on input: computed from the instrument when it can be
    mpe = serializers.DecimalField(max_digits=14, decimal_places=6, min_value=0, required=False)

    class Meta:
        model = InspectionReading
        fields = ["id", "reference_value", "indicated_value", "mpe", "error", "within_mpe", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        if attrs.get("mpe") is None:
            vr = self.context["inspection"].request
            mpe = default_mpe_for(vr.instrument, attrs["reference_value"], vr.verification_type)
            if mpe is None:
                raise serializers.ValidationError({
                    "mpe": ["Enter the MPE. It can only be calculated automatically for "
                            "weighing instruments with an accuracy class and scale interval (e)."],
                })
            attrs["mpe"] = mpe
        return attrs


class InspectionSerializer(serializers.ModelSerializer):
    officer_name   = serializers.SerializerMethodField()
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    result_display = serializers.CharField(source="get_result_display", read_only=True)
    readings       = InspectionReadingSerializer(many=True, read_only=True)
    auto_mpe       = serializers.SerializerMethodField()
    mpe_factor     = serializers.SerializerMethodField()

    class Meta:
        model = Inspection
        fields = [
            "id", "officer", "officer_name", "scheduled_at", "location",
            "status", "status_display", "result", "result_display",
            "notes", "seal_number", "completed_at", "readings", "auto_mpe", "mpe_factor",
        ]
        read_only_fields = fields

    def get_officer_name(self, obj):
        return obj.officer.get_full_name() or obj.officer.username

    def get_auto_mpe(self, obj):
        """True when the MPE field can be left blank when adding a reading."""
        inst = obj.request.instrument
        return default_mpe_for(inst, inst.scale_interval or 0) is not None

    def get_mpe_factor(self, obj):
        return MPE_FACTOR.get(obj.request.verification_type, 1)
