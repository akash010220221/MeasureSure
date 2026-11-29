from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError as DRFValidationError

from .models import AssignmentChange, FeeRate, RequestDocument, StatusChange, VerificationRequest
from .services import assign_officer, assignment_error

User = get_user_model()


def _active_officers():
    return User.objects.filter(role="officer", is_active=True).order_by("first_name", "email")


class StatusChangeInline(admin.TabularInline):
    model = StatusChange
    extra = 0
    can_delete = False
    readonly_fields = ("from_status", "to_status", "changed_by", "remarks", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


class AssignmentChangeInline(admin.TabularInline):
    model = AssignmentChange
    extra = 0
    can_delete = False
    readonly_fields = ("from_officer", "to_officer", "changed_by", "created_at")
    verbose_name_plural = "Assignment history"

    def has_add_permission(self, request, obj=None):
        return False


class RequestDocumentInline(admin.TabularInline):
    """Listed for reference; files are downloaded from the app (they need a login token)."""

    model = RequestDocument
    extra = 0
    can_delete = False
    fields = ("doc_type", "original_name", "size", "uploaded_by", "uploaded_at")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(FeeRate)
class FeeRateAdmin(admin.ModelAdmin):
    """Fee charged per instrument category. A category with no rate is free."""

    list_display = ("category", "amount", "updated_at")


class VerificationRequestAdminForm(forms.ModelForm):
    class Meta:
        model = VerificationRequest
        fields = ["assigned_officer"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["assigned_officer"]
        field.queryset = _active_officers()
        field.label = "Assigned officer"
        field.help_text = "Only active Verification Officers are listed. Leave empty to unassign."

    def clean_assigned_officer(self):
        officer = self.cleaned_data.get("assigned_officer")
        if self.instance.pk and officer != self.instance.assigned_officer:
            error = assignment_error(self.instance, officer)
            if error:
                raise forms.ValidationError(error)
        return officer


def _make_assign_action(officer):
    def action(modeladmin, request, queryset):
        done, skipped = 0, []
        for vr in queryset:
            try:
                assign_officer(vr.pk, officer, request.user)
                done += 1
            except DRFValidationError as exc:
                skipped.append(f"{vr.reference}: {exc.detail['officer'][0]}")
        modeladmin.message_user(
            request, f"{done} request(s) assigned to {officer.get_full_name() or officer.email}.",
            messages.SUCCESS,
        )
        for msg in skipped:
            modeladmin.message_user(request, f"Skipped {msg}", messages.WARNING)

    action.__name__ = f"assign_to_officer_{officer.pk}"
    return action, action.__name__, f"Assign to {officer.get_full_name() or officer.email}"


@admin.register(VerificationRequest)
class VerificationRequestAdmin(admin.ModelAdmin):
    form          = VerificationRequestAdminForm
    list_display  = ("reference", "instrument", "applicant", "status", "assigned_officer", "created_at")
    list_filter   = ("status", "verification_type", "fee_status", "assigned_officer")
    search_fields = ("applicant__email", "instrument__serial_number", "instrument__name")
    # Status and ownership only change through the audited workflow
    readonly_fields = ("applicant", "instrument", "status", "remarks", "verification_type",
                       "fee_amount", "fee_status", "payment_reference", "payment_date", "fee_note",
                       "created_at", "updated_at")
    fields = ("applicant", "instrument", "status", "verification_type", "assigned_officer",
              "remarks", "fee_amount", "fee_status", "payment_reference", "payment_date",
              "fee_note", "created_at", "updated_at")
    inlines = [RequestDocumentInline, AssignmentChangeInline, StatusChangeInline]

    def has_add_permission(self, request):
        return False  # requests are created by applicants in the app

    def get_actions(self, request):
        # One "Assign to <officer>" bulk action per active officer
        actions = super().get_actions(request)
        for officer in _active_officers():
            func, name, desc = _make_assign_action(officer)
            actions[name] = (func, name, desc)
        return actions

    def save_model(self, request, obj, form, change):
        # Route assignment through the service so it is validated and logged
        if change and "assigned_officer" in form.changed_data:
            assign_officer(obj.pk, form.cleaned_data["assigned_officer"], request.user)
