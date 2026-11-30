from rest_framework.permissions import BasePermission


class IsBoardOwnerOrMember(BasePermission):
    """Allow access to board owners and members."""

    def has_object_permission(self, request, view, obj):
        """Allow owner or member access, but only owner deletion."""
        user = request.user

        if request.method == 'DELETE':
            return obj.owner == user

        return (
            obj.owner == user
            or obj.members.filter(id=user.id).exists()
        )
