from django.contrib import admin

from .models import EmailLog


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    """Read-only record of every notification email attempt."""

    list_display  = ("created_at", "status", "kind", "to_email", "subject", "request")
    list_filter   = ("status", "kind")
    search_fields = ("to_email", "subject", "request__id")
    readonly_fields = ("created_at", "status", "kind", "recipient", "to_email", "subject",
                       "request", "error", "body")
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
