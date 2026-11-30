"""Tests for the user authentication API."""

from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class RegistrationAPITests(APITestCase):
    """Verify account creation and registration validation."""

    def setUp(self):
        """Prepare valid registration data."""
        self.url = "/api/registration/"
        self.payload = {
            "fullname": "Max Mustermann",
            "email": "max@example.com",
            "password": "ExamplePassword123",
            "repeated_password": "ExamplePassword123",
        }

    def test_registration_success(self):
        """Return user information and a valid token."""
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email=self.payload["email"])
        self.assertEqual(response.data["user_id"], user.pk)
        self.assertEqual(response.data["fullname"], self.payload["fullname"])
        self.assertEqual(response.data["email"], user.email)
        token = Token.objects.get(user=user)
        self.assertEqual(response.data["token"], token.key)
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertEqual(set(response.data), {"token", "fullname", "email", "user_id"})

    def test_password_mismatch(self):
        """Reject different passwords without creating an account."""
        payload = {**self.payload, "repeated_password": "Different123"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(email=payload["email"]).exists())

    def test_duplicate_email(self):
        """Reject an email address that is already registered."""
        self.client.post(self.url, self.payload, format="json")
        payload = {**self.payload, "email": "MAX@example.com"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_invalid_email(self):
        """Reject an invalid email address."""
        payload = {**self.payload, "email": "invalid-email"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_missing_fullname(self):
        """Require the full name during registration."""
        payload = self.payload.copy()
        payload.pop("fullname")
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_short_password(self):
        """Reject passwords below the configured minimum length."""
        payload = {**self.payload, "password": "short", "repeated_password": "short"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
