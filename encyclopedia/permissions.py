from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsCollectionOwner(BasePermission):
    """Only the user who owns a collection may access or change it."""

    message = "You do not have permission to access this collection."

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id
