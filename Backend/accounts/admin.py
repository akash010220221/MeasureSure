from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User


def _make_set_role_action(role):
    """Build a bulk action "Set role to <label>" for the user list page."""

    def action(modeladmin, request, queryset):
        # Never let an admin change their own role here (avoids locking yourself out)
        skipped_self = queryset.filter(pk=request.user.pk).exists()
        queryset = queryset.exclude(pk=request.user.pk)

        # Officers still handling open requests keep their role until reassigned
        if role != User.Role.OFFICER:
            busy = queryset.filter(
                role=User.Role.OFFICER,
                assigned_requests__status__in=["submitted", "under_review", "inspection_scheduled"],
            ).distinct()
            for officer in busy:
                modeladmin.message_user(
                    request,
                    f"{officer.email} was skipped — reassign their open requests first.",
                    messages.WARNING,
                )
            queryset = queryset.exclude(pk__in=busy.values("pk"))

        updated = queryset.update(role=role)
        modeladmin.message_user(
            request, f"{updated} user(s) set to {User.Role(role).label}.", messages.SUCCESS
        )
        if skipped_self:
            modeladmin.message_user(
                request, "Your own account was skipped — you cannot change your own role.",
                messages.WARNING,
            )

    action.__name__ = f"set_role_{role}"
    action.short_description = f"Set role to {User.Role(role).label}"
    return action


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Extends Django's built-in UserAdmin so the custom fields
    (phone, organization, role) appear in the admin interface.
    """
    list_display  = ("email", "username", "get_full_name", "role", "email_verified", "is_staff", "is_active", "date_joined")
    list_filter   = ("role", "email_verified", "is_active", "is_staff")
    search_fields = ("email", "username", "first_name", "last_name")
    ordering      = ("-date_joined",)
    actions       = [_make_set_role_action(r) for r in User.Role.values]

    # Show the MeasureSure profile (role) right after Personal info, above Permissions
    _base = BaseUserAdmin.fieldsets
    fieldsets = _base[:2] + (
        (_("MeasureSure Profile"), {
            "fields": ("role", "email_verified", "phone", "organization"),
        }),
    ) + _base[2:]

    # Add custom fields to the add-user form
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (_("MeasureSure Profile"), {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "role", "email_verified", "phone", "organization"),
        }),
    )
