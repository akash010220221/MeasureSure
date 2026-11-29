from django.contrib import admin

from .models import Certificate, CertificateReminder


class CertificateReminderInline(admin.TabularInline):
    model = CertificateReminder
    extra = 0
    can_delete = False
    readonly_fields = ("stage", "sent_at")
    verbose_name_plural = "Expiry reminders sent"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    """View-only: certificates are issued on approval and revoked from the app."""

    list_display  = ("certificate_number", "request", "valid_from", "valid_until", "status_label")
    search_fields = ("certificate_number", "request__instrument__serial_number",
                     "request__applicant__email")
    readonly_fields = ("certificate_number", "verification_code", "request", "issued_at",
                       "valid_from", "valid_until", "issued_by", "revoked_at", "revoked_by",
                       "revoke_reason", "status_label", "snapshot")

    inlines = [CertificateReminderInline]

    @admin.display(description="Status")
    def status_label(self, obj):
        return obj.get_status_display()

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
