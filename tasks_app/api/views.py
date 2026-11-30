from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import (
    NotFound,
    PermissionDenied,
    ValidationError,
)
from rest_framework.permissions import IsAuthenticated

from tasks_app.models import Comment, Task

from .permissions import IsCommentAuthor, IsTaskBoardMemberOrCreator
from .serializers import (
    CommentSerializer,
    TaskSerializer,
    TaskUpdateSerializer,
)


def validate_delete_id(value):
    """Reject malformed numeric IDs before a deletion lookup."""
    if not value.isascii() or not value.isdecimal():
        raise ValidationError("Invalid ID.")


class TaskCreateView(generics.CreateAPIView):
    """Create a task on an accessible board."""

    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        """Assign the authenticated user as the task creator."""
        serializer.save(creator=self.request.user)


class TaskAssignmentListView(generics.ListAPIView):
    """List tasks assigned to the authenticated user."""

    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]
    assignment_field = "assignee"

    def get_queryset(self):
        """Return assigned tasks on boards accessible to the user."""
        user = self.request.user
        return (
            Task.objects.filter(
                Q(board__owner=user) | Q(board__members=user),
                **{self.assignment_field: user}
            )
            .distinct()
            .order_by("id")
        )


class TaskReviewingListView(TaskAssignmentListView):
    """List tasks to review."""

    assignment_field = "reviewer"


class TaskDetailView(generics.UpdateAPIView, generics.DestroyAPIView):
    """Update or delete an existing task."""

    queryset = Task.objects.all()
    serializer_class = TaskUpdateSerializer
    permission_classes = [IsAuthenticated, IsTaskBoardMemberOrCreator]
    http_method_names = ["patch", "delete", "options"]

    def get_object(self):
        """Validate the task ID before retrieving the task."""
        try:
            validate_delete_id(self.kwargs["pk"])
        except ValidationError:
            if self.request.method != "DELETE":
                raise NotFound() from None
            raise
        return super().get_object()


class CommentListCreateView(generics.ListCreateAPIView):
    """List and create comments for a task."""

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]

    def get_task(self):
        """Retrieve the task and verify board membership."""
        task = get_object_or_404(Task, pk=self.kwargs["task_id"])

        if not task.board.members.filter(pk=self.request.user.id).exists():
            raise PermissionDenied("You are not a member of this board.")

        return task

    def get_queryset(self):
        """Return task comments in chronological order."""
        task = self.get_task()
        return task.comments.all().order_by("created_at", "id")

    def perform_create(self, serializer):
        """Save the comment with its task and authenticated author."""
        serializer.save(task=self.get_task(), author=self.request.user)


class CommentDeleteView(generics.DestroyAPIView):
    """Allow authors to delete their own comments."""

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated, IsCommentAuthor]
    lookup_url_kwarg = 'comment_id'

    def get_object(self):
        """Validate both IDs before retrieving the comment for deletion."""
        validate_delete_id(self.kwargs["task_id"])
        validate_delete_id(self.kwargs["comment_id"])
        return super().get_object()

    def get_queryset(self):
        """Restrict comment deletion to the task in the URL."""
        return Comment.objects.filter(
            task_id=self.kwargs['task_id']
        )
