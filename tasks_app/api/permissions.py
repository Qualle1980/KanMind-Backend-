from rest_framework.permissions import BasePermission


class IsTaskBoardMemberOrCreator(BasePermission):
    """Allow board access for updates and restrict task deletion."""

    def has_object_permission(self, request, view, obj):
        """Allow member updates and creator or board owner deletion."""
        user = request.user
        if request.method == 'DELETE':
            return obj.creator_id == user.id or obj.board.owner_id == user.id
        return obj.board.members.filter(pk=user.id).exists()


class IsCommentAuthor(BasePermission):
    """Allow only the author to delete a comment."""

    def has_object_permission(self, request, view, obj):
        """Check whether the current user wrote the comment."""
        return obj.author_id == request.user.id
