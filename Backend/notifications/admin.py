from django.contrib import admin

from .models import EmailLog, SmsLog


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    """Read-only record of every notification email attempt."""

    list_display  = ("created_at", "status", "backend", "kind", "to_email", "subject", "request")
    list_filter   = ("status", "backend", "kind")
    search_fields = ("to_email", "subject", "request__id")
    readonly_fields = ("created_at", "status", "backend", "kind", "recipient", "to_email", "subject",
                       "request", "error", "body")
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SmsLog)
class SmsLogAdmin(admin.ModelAdmin):
    """Read-only record of every SMS attempt."""

    list_display  = ("created_at", "status", "backend", "kind", "to_number", "request")
    list_filter   = ("status", "backend", "kind")
    search_fields = ("to_number", "body", "request__id")
    readonly_fields = ("created_at", "status", "backend", "kind", "recipient", "to_number",
                       "request", "error", "body")
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
