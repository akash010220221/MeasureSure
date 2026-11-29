from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Extends Django's built-in UserAdmin so the custom fields
    (phone, organization, role) appear in the admin interface.
    """
    list_display  = ("email", "username", "get_full_name", "role", "is_active", "date_joined")
    list_filter   = ("role", "is_active", "is_staff")
    search_fields = ("email", "username", "first_name", "last_name")
    ordering      = ("-date_joined",)

    # Add custom fields to the change form fieldsets
    fieldsets = BaseUserAdmin.fieldsets + (
        (_("MeasureSure Profile"), {
            "fields": ("role", "phone", "organization"),
        }),
    )

    # Add custom fields to the add-user form
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (_("MeasureSure Profile"), {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "role", "phone", "organization"),
        }),
    )
