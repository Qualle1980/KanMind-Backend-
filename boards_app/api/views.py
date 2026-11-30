from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from boards_app.models import Board

from .permissions import IsBoardOwnerOrMember
from .serializers import (
    BoardDetailSerializer,
    BoardSerializer,
    BoardUpdateSerializer,
)


class BoardViewSet(viewsets.ModelViewSet):
    """Manage boards for authenticated users."""

    serializer_class = BoardSerializer
    permission_classes = [
        IsAuthenticated,
        IsBoardOwnerOrMember,
    ]
    http_method_names = [
        'get', 'post', 'patch', 'delete', 'head', 'options'
    ]

    def get_queryset(self):
        """Return boards based on the requested action."""
        user = self.request.user

        if self.action == 'list':
            return Board.objects.filter(
                Q(owner=user) | Q(members=user)
            ).distinct()

        return Board.objects.all()

    def perform_create(self, serializer):
        """Set the current user as board owner."""
        serializer.save(owner=self.request.user)

    def get_serializer_class(self):
        """Select the serializer depending on the action."""
        if self.action == 'retrieve':
            return BoardDetailSerializer

        if self.action == 'partial_update':
            return BoardUpdateSerializer

        return BoardSerializer
