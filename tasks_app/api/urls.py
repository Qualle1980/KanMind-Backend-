"""Task and comment API routes."""
from django.urls import path

from .views import (
    TaskAssignmentListView,
    TaskCreateView,
    TaskDetailView,
    TaskReviewingListView,
    CommentListCreateView,
    CommentDeleteView,
)


urlpatterns = [
    path('tasks/', TaskCreateView.as_view(), name='task-create'),
    path(
        'tasks/assigned-to-me/',
        TaskAssignmentListView.as_view(),
        name='task-assigned',
    ),
    path(
        'tasks/reviewing/',
        TaskReviewingListView.as_view(),
        name='task-reviewing',
    ),
    path('tasks/<str:pk>/', TaskDetailView.as_view(), name='task-detail'),

    # Comment endpoints
    path(
        'tasks/<int:task_id>/comments/',
        CommentListCreateView.as_view(),
        name='comment-list-create'
    ),
    path(
        'tasks/<str:task_id>/comments/<str:comment_id>/',
        CommentDeleteView.as_view(),
        name='comment-delete'
    ),
]