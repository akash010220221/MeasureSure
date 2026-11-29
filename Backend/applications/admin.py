from django.contrib import admin

from .models import VerificationRequest


@admin.register(VerificationRequest)
class VerificationRequestAdmin(admin.ModelAdmin):
    list_display  = ("reference", "instrument", "applicant", "status", "created_at")
    list_filter   = ("status",)
    search_fields = ("applicant__email", "instrument__serial_number", "instrument__name")
    raw_id_fields = ("applicant", "instrument")
