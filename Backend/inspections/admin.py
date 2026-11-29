from django.contrib import admin

from .models import Inspection, InspectionReading


class InspectionReadingInline(admin.TabularInline):
    model = InspectionReading
    extra = 0
    readonly_fields = ("error", "within_mpe")


@admin.register(Inspection)
class InspectionAdmin(admin.ModelAdmin):
    list_display  = ("request", "officer", "scheduled_at", "status", "result")
    list_filter   = ("status", "result")
    raw_id_fields = ("request", "officer")
    inlines       = [InspectionReadingInline]
