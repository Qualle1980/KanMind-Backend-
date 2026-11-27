from rest_framework import serializers

from tasks_app.models import Task
from users_app.api.serializers import UserSummarySerializer


class TaskSummarySerializer(serializers.ModelSerializer):
    """Return task information for the board detail."""

    assignee = UserSummarySerializer(read_only=True)
    reviewer = UserSummarySerializer(read_only=True)

    class Meta:
        model = Task
        fields = [
            'id',
            'title',
            'description',
            'status',
            'priority',
            'assignee',
            'reviewer',
            'due_date',
        ]