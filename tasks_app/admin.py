"""Register tasks in the Django administration."""
from django.contrib import admin

from .models import Comment, Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Manage task assignments, status and priority."""

    list_display = ('title', 'board', 'status', 'priority', 'due_date')
    list_filter = ('status', 'priority', 'due_date')
    search_fields = ('title', 'description', 'board__title')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Manage comments and their associated tasks."""

    list_display = ('task', 'author', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('content', 'task__title', 'author__username')
    readonly_fields = ('created_at',)
