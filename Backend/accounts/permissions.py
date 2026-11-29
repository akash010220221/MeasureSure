from rest_framework.permissions import BasePermission


class IsApplicant(BasePermission):
    """Allow access only to users with the Applicant role."""
    message = "Only applicants can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "applicant"
        )


class IsOfficer(BasePermission):
    """Allow access only to Verification Officers."""
    message = "Only verification officers can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "officer"
        )


class IsAdminRole(BasePermission):
    """Allow access only to Administrators (role field, not is_staff)."""
    message = "Only administrators can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "admin"
        )


class IsOfficerOrAdmin(BasePermission):
    """Allow Officers and Administrators."""
    message = "Only officers or administrators can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in ("officer", "admin")
        )


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission.
    Allows access if the requesting user owns the object
    (via obj.applicant or obj.owner) or is an admin.
    """
    message = "You do not have permission to access this object."

    def has_object_permission(self, request, view, obj):
        if request.user.role == "admin":
            return True
        for attr in ("applicant_id", "owner_id"):
            if hasattr(obj, attr):
                return getattr(obj, attr) == request.user.id
        return False
