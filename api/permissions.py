from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """Only Admin role users."""
    message = 'Admin access required.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'Admin')


class IsStaff(BasePermission):
    """Only Staff (Petugas) role users."""
    message = 'Staff access required.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'Petugas')


class IsMember(BasePermission):
    """Only Member (Anggota) role users."""
    message = 'Member access required.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'Anggota')


class IsAdminOrStaff(BasePermission):
    """Admin or Staff users."""
    message = 'Admin or Staff access required.'

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            request.user.role in ('Admin', 'Petugas')
        )


class IsAdminOnly(BasePermission):
    """Only Admin — for user management."""
    message = 'Only administrators can perform this action.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'Admin')


class IsAdminOrStaffOrReadOnly(BasePermission):
    """Admin/Staff write, authenticated users read."""
    message = 'Admin or Staff required for write operations.'

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in ('Admin', 'Petugas')


class IsOwnerOrAdminOrStaff(BasePermission):
    """Object owner, Admin, or Staff."""

    def has_object_permission(self, request, view, obj):
        if request.user.role in ('Admin', 'Petugas'):
            return True
        owner = getattr(obj, 'user', None) or getattr(obj, 'member', None)
        return bool(owner and owner == request.user)


class IsOwnerOrAdmin(BasePermission):
    """Object owner or Admin."""

    def has_object_permission(self, request, view, obj):
        if request.user.role == 'Admin':
            return True
        owner = getattr(obj, 'user', None) or getattr(obj, 'member', None)
        return bool(owner and owner == request.user)
