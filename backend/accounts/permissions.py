from rest_framework.permissions import BasePermission

from .models import User


class HasRole(BasePermission):
    """Allow access only to authenticated users whose role is in `allowed_roles`.

    Use the ready-made subclasses below, or `HasRole.for_roles(...)`.
    """

    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.allowed_roles)

    @classmethod
    def for_roles(cls, *roles):
        return type("HasRole_" + "_".join(roles), (cls,), {"allowed_roles": roles})


class IsAdmin(HasRole):
    allowed_roles = (User.Role.ADMIN,)


class IsPatient(HasRole):
    allowed_roles = (User.Role.PATIENT,)


class IsStaffMember(HasRole):
    """Admin, doctor or receptionist."""

    allowed_roles = (User.Role.ADMIN, User.Role.DOCTOR, User.Role.RECEPTIONIST)


class IsAdminOrReceptionist(HasRole):
    allowed_roles = (User.Role.ADMIN, User.Role.RECEPTIONIST)
