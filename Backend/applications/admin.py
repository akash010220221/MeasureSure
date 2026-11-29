from django.contrib import admin

from .models import StatusChange, VerificationRequest


class StatusChangeInline(admin.TabularInline):
    model = StatusChange
    extra = 0
    can_delete = False
    readonly_fields = ("from_status", "to_status", "changed_by", "remarks", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(VerificationRequest)
class VerificationRequestAdmin(admin.ModelAdmin):
    list_display  = ("reference", "instrument", "applicant", "status", "assigned_officer", "created_at")
    list_filter   = ("status",)
    search_fields = ("applicant__email", "instrument__serial_number", "instrument__name")
    raw_id_fields = ("applicant", "instrument", "assigned_officer")
    # Status only changes through the officer workflow so every move is audited
    readonly_fields = ("status", "remarks")
    inlines = [StatusChangeInline]
