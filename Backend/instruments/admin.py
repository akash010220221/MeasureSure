from django.contrib import admin

from .models import Instrument


@admin.register(Instrument)
class InstrumentAdmin(admin.ModelAdmin):
    list_display  = ("name", "serial_number", "category", "accuracy_class", "owner", "created_at")
    list_filter   = ("category", "accuracy_class")
    search_fields = ("name", "serial_number", "manufacturer", "owner__email")
    raw_id_fields = ("owner",)
