from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission


class IsGoalOwner(BasePermission):
    """Logged in to use the goal endpoints; owning the goal is checked per object."""

    message = "You can only manage your own goals."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id


def check_goal_owner(request, goal):
    # Function-based API views don't run object permissions by themselves,
    # so the views call this. The queryset already only holds the user's own goals;
    # this is a second lock in case that queryset is ever widened by mistake.
    if not IsGoalOwner().has_object_permission(request, None, goal):
        raise PermissionDenied(IsGoalOwner.message)