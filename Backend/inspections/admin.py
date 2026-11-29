from django.contrib import admin

from .models import Inspection, InspectionReading


class InspectionReadingInline(admin.TabularInline):
    """Read-only: readings are recorded by the officer in the app, and a
    completed inspection's PASS/FAIL result must not be edited afterwards."""

    model = InspectionReading
    extra = 0
    can_delete = False
    fields = ("reference_value", "indicated_value", "error", "mpe", "within_mpe", "created_at")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Inspection)
class InspectionAdmin(admin.ModelAdmin):
    """View-only. Inspections are created by scheduling them on a request
    (Officer Desk) and completed there, so every step is validated and audited."""

    list_display  = ("request", "officer", "scheduled_at", "status", "result")
    list_filter   = ("status", "result")
    search_fields = ("request__instrument__serial_number", "officer__email")
    inlines       = [InspectionReadingInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
