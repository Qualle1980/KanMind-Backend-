"""Authentication and user lookup endpoints."""
from django.contrib.auth.models import User
from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .serializers import (
    EmailCheckSerializer,
    LoginSerializer,
    RegistrationSerializer,
    UserSummarySerializer,
)


def auth_data(user):
    """Return the response contract shared by registration and login."""
    token, _ = Token.objects.get_or_create(user=user)
    return {
        'token': token.key,
        'fullname': user.get_full_name(),
        'email': user.email,
        'user_id': user.pk,
    }


class RegistrationView(generics.GenericAPIView):
    """Register a new account and issue its authentication token."""

    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Validate registration data and create an account."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(auth_data(user), status=status.HTTP_201_CREATED)


class LoginView(generics.GenericAPIView):
    """Issue an authentication token after a successful email login."""

    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Validate login credentials and return authentication data."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(auth_data(serializer.validated_data['user']))


class EmailCheckView(generics.GenericAPIView):
    """Find a registered user by email for an authenticated requester."""

    serializer_class = EmailCheckSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return public user details for a matching email address."""
        serializer = self.get_serializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        return Response(UserSummarySerializer(user).data)
