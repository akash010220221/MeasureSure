from rest_framework import serializers

from .models import Certificate


class CertificateSerializer(serializers.ModelSerializer):
    """Full certificate for its owner and staff."""

    status         = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    request_reference = serializers.CharField(source="request.reference", read_only=True)
    issued_by_name = serializers.SerializerMethodField()
    revoked_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            "id", "certificate_number", "verification_code",
            "request", "request_reference",
            "status", "status_display",
            "issued_at", "valid_from", "valid_until", "issued_by_name",
            "revoked_at", "revoked_by_name", "revoke_reason",
            "snapshot",
        ]
        read_only_fields = fields

    def get_issued_by_name(self, obj):
        return obj.issued_by.get_full_name() or obj.issued_by.username

    def get_revoked_by_name(self, obj):
        u = obj.revoked_by
        return (u.get_full_name() or u.username) if u else None


class PublicCertificateSerializer(serializers.ModelSerializer):
    """
    What anyone verifying a certificate may see: enough to match it to the
    physical instrument and owner, nothing private (no email, no readings).
    """

    status         = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    owner          = serializers.SerializerMethodField()
    instrument     = serializers.SerializerMethodField()
    inspection     = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            "certificate_number", "status", "status_display",
            "valid_from", "valid_until", "revoked_at",
            "owner", "instrument", "inspection",
        ]
        read_only_fields = fields

    def get_owner(self, obj):
        o = obj.snapshot.get("owner", {})
        return {"name": o.get("name", ""), "organization": o.get("organization", "")}

    def get_instrument(self, obj):
        i = obj.snapshot.get("instrument", {})
        keys = ["name", "category_display", "manufacturer", "model_number", "serial_number",
                "accuracy_class_display", "max_capacity", "min_capacity", "scale_interval", "unit"]
        return {k: i.get(k) for k in keys}

    def get_inspection(self, obj):
        insp = obj.snapshot.get("inspection") or {}
        return {
            "date": insp.get("completed_at") or insp.get("scheduled_at"),
            "result": insp.get("result"),
            # Lets anyone match the certificate to the seal on the physical instrument
            "seal_number": insp.get("seal_number", ""),
            "verification_type": obj.snapshot.get("verification_type_display", ""),
        } if insp else None


class RevokeSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=2000)
