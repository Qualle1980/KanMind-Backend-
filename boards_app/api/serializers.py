from rest_framework import serializers
from boards_app.models import Board
from users_app.api.serializers import UserSummarySerializer
from tasks_app.api.serializers import TaskSummarySerializer


#classes

class BoardSerializer(serializers.ModelSerializer):
    """Serializer for board information."""

    member_count = serializers.IntegerField(
        source='members.count', read_only=True
    )
    ticket_count = serializers.IntegerField(
        source='tasks.count', read_only=True
    )
    tasks_to_do_count = serializers.SerializerMethodField()
    tasks_high_prio_count = serializers.SerializerMethodField()
    owner_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Board
        fields = [
            'id',
            'title',
            'members',
            'member_count',
            'ticket_count',
            'tasks_to_do_count',
            'tasks_high_prio_count',
            'owner_id',
        ]
        extra_kwargs = {
            'members': {'write_only': True}
        }

    def get_tasks_to_do_count(self, obj):
        """Return the number of tasks with to-do status."""
        return obj.tasks.filter(status='to-do').count()

    def get_tasks_high_prio_count(self, obj):
        """Return the number of high-priority tasks."""
        return obj.tasks.filter(priority='high').count()

class BoardDetailSerializer(serializers.ModelSerializer):
    """Return board details with members and tasks."""

    owner_id = serializers.IntegerField(read_only=True)
    members = UserSummarySerializer(many=True, read_only=True)
    tasks = TaskSummarySerializer(many=True, read_only=True)

    class Meta:
        model = Board
        fields = ['id', 'title', 'owner_id', 'members', 'tasks']


class BoardUpdateSerializer(serializers.ModelSerializer):
    """Update board information and members."""

    owner_data = UserSummarySerializer(
        source='owner', read_only=True
    )
    members_data = UserSummarySerializer(
        source='members', many=True, read_only=True
    )

    class Meta:
        model = Board
        fields = [
            'id',
            'title',
            'members',
            'owner_data',
            'members_data',
        ]
        extra_kwargs = {
            'members': {'write_only': True}
        }