"""Validate authentication requests and serialize user information."""
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import serializers


class UserSummarySerializer(serializers.ModelSerializer):
    """Return the public user fields expected by KanMind."""

    fullname = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'fullname']


class RegistrationSerializer(serializers.ModelSerializer):
    """Create a user from a full name, email and matching passwords."""

    fullname = serializers.CharField(max_length=150, write_only=True)
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(
        min_length=8, write_only=True, trim_whitespace=False
    )
    repeated_password = serializers.CharField(
        write_only=True, trim_whitespace=False
    )

    class Meta:
        model = User
        fields = ['fullname', 'email', 'password', 'repeated_password']

    def validate_email(self, value):
        """Normalize the email and reject existing accounts."""
        email = value.lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('Email already registered.')
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError('Email already registered.')
        return email

    def validate(self, attrs):
        """Ensure both registration passwords match."""
        if attrs['password'] != attrs['repeated_password']:
            raise serializers.ValidationError(
                {'repeated_password': 'Passwords do not match.'}
            )
        return attrs

    def create(self, validated_data):
        """Create a user with a hashed password and name fields."""
        fullname = validated_data.pop('fullname')
        validated_data.pop('repeated_password')
        first_name, _, last_name = fullname.partition(' ')
        return User.objects.create_user(
            username=validated_data['email'],
            first_name=first_name,
            last_name=last_name.strip(),
            **validated_data
        )


class LoginSerializer(serializers.Serializer):
    """Authenticate existing users using their email address."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        """Authenticate the account using its email and password."""
        email = attrs['email']
        account = User.objects.filter(email__iexact=email).first()
        user = authenticate(
            username=account.username if account else email,
            password=attrs['password']
        )
        if account is None or user is None:
            raise serializers.ValidationError('Invalid email or password.')
        attrs['user'] = user
        return attrs


class EmailCheckSerializer(serializers.Serializer):
    """Validate an email address received as a query parameter."""

    email = serializers.EmailField()
