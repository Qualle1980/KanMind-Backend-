"""Register boards in the Django administration."""
from django.contrib import admin

from .models import Board


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    """Manage boards and their members in the admin interface."""

    list_display = ('title', 'owner')
    search_fields = ('title', 'owner__username', 'owner__email')
    filter_horizontal = ('members',)
