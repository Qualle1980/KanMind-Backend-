from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied

from boards_app.models import Board
from tasks_app.models import Comment, Task
from users_app.api.serializers import UserSummarySerializer


class TaskSummarySerializer(serializers.ModelSerializer):
    """Return task information for the board detail."""

    assignee = UserSummarySerializer(read_only=True)
    reviewer = UserSummarySerializer(read_only=True)
    comments_count = serializers.IntegerField(
        source='comments.count', read_only=True
    )

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'status', 'priority',
            'assignee', 'reviewer', 'due_date', 'comments_count',
        ]


class TaskSerializer(TaskSummarySerializer):
    """Create tasks and return full task information."""

    board = serializers.IntegerField(source='board_id', min_value=1)
    assignee_id = serializers.PrimaryKeyRelatedField(
        source='assignee', queryset=User.objects.all(),
        required=False, allow_null=True, write_only=True
    )
    reviewer_id = serializers.PrimaryKeyRelatedField(
        source='reviewer', queryset=User.objects.all(),
        required=False, allow_null=True, write_only=True
    )

    class Meta(TaskSummarySerializer.Meta):
        fields = [
            'id', 'board', 'title', 'description', 'status', 'priority',
            'assignee', 'reviewer', 'assignee_id', 'reviewer_id',
            'due_date', 'comments_count',
        ]

    def validate_board(self, value):
        """Check board existence and access before creation."""
        board = Board.objects.filter(pk=value).first()
        if board is None:
            raise NotFound('Board not found.')
        user = self.context['request'].user
        if not board.members.filter(pk=user.id).exists():
            raise PermissionDenied('You are not a member of this board.')
        return value

    def validate(self, attrs):
        """Validate task assignments against the selected board."""
        board = self.get_validation_board(attrs)
        self.validate_board_members(attrs, board)
        return attrs

    def get_validation_board(self, attrs):
        """Return the board and prevent changes to its ID."""
        if self.instance is None:
            return Board.objects.get(pk=attrs['board_id'])
        board_id = self.initial_data.get('board', self.instance.board_id)
        if board_id != self.instance.board_id or isinstance(board_id, bool):
            raise serializers.ValidationError(
                {'board': 'The board cannot be changed.'}
            )
        return self.instance.board

    def validate_board_members(self, attrs, board):
        """Ensure the assignee and reviewer are board members."""
        for field in ('assignee', 'reviewer'):
            user = attrs.get(field, getattr(self.instance, field, None))
            if user is None:
                continue
            if not board.members.filter(pk=user.id).exists():
                raise serializers.ValidationError(
                    {field + '_id': 'The user must be a board member.'}
                )


class TaskUpdateSerializer(TaskSerializer):
    """Update a task without changing its board."""

    class Meta(TaskSerializer.Meta):
        fields = [
            'id', 'title', 'description', 'status', 'priority',
            'assignee', 'reviewer', 'assignee_id', 'reviewer_id', 'due_date',
        ]


class CommentSerializer(serializers.ModelSerializer):
    """Serialize comments belonging to a task."""

    author = serializers.CharField(
        source='author.get_full_name',
        read_only=True
    )

    class Meta:
        model = Comment
        fields = [
            'id',
            'created_at',
            'author',
            'content',
        ]
        read_only_fields = [
            'id',
            'created_at',
            'author',
        ]
