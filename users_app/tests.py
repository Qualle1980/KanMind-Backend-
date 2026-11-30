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
        self.assertEqual(set(response.data), {
            "token", "fullname", "email", "user_id"
        })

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
        payload = {
            **self.payload, "password": "short", "repeated_password": "short"
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)


class LoginAPITests(APITestCase):
    """Verify login credentials and token authentication."""

    def setUp(self):
        """Create an account and valid login credentials."""
        self.url = "/api/login/"
        self.payload = {
            "email": "max@example.com", "password": "ExamplePassword123"
        }
        self.user = User.objects.create_user(
            username=self.payload["email"],
            email=self.payload["email"],
            password=self.payload["password"],
            first_name="Max", last_name="Mustermann"
        )

    def test_login_success(self):
        """Return the documented authentication response."""
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 200)
        token = Token.objects.get(user=self.user)
        self.assertEqual(response.data, {
            "token": token.key,
            "fullname": "Max Mustermann",
            "email": self.user.email,
            "user_id": self.user.pk,
        })

    def test_existing_token_is_reused(self):
        """Return the existing token on another successful login."""
        token = Token.objects.create(user=self.user)
        response = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["token"], token.key)

    def test_wrong_password(self):
        """Reject incorrect login credentials."""
        payload = {**self.payload, "password": "WrongPassword123"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Token.objects.filter(user=self.user).exists())

    def test_unknown_email(self):
        """Reject login for an unknown account."""
        payload = {**self.payload, "email": "unknown@example.com"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_missing_password(self):
        """Require a password for login."""
        response = self.client.post(
            self.url, {"email": self.user.email}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_login_email_case(self):
        """Allow login regardless of email letter case."""
        payload = {**self.payload, "email": "MAX@example.com"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 200)


class EmailCheckAPITests(APITestCase):
    """Verify authenticated user lookup by email."""

    def setUp(self):
        """Create a requester and a registered user to find."""
        self.url = "/api/email-check/"
        requester = User.objects.create_user(username="requester")
        self.user = User.objects.create_user(
            username="max@example.com", email="max@example.com",
            first_name="Max", last_name="Mustermann"
        )
        token = Token.objects.create(user=requester)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_existing_email(self):
        """Return only the documented public user fields."""
        response = self.client.get(self.url, {"email": self.user.email})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {
            "id": self.user.pk,
            "email": self.user.email,
            "fullname": "Max Mustermann",
        })

    def test_unknown_email(self):
        """Return not found for an unregistered email address."""
        response = self.client.get(self.url, {"email": "other@example.com"})
        self.assertEqual(response.status_code, 404)

    def test_invalid_email(self):
        """Reject an incorrectly formatted email address."""
        response = self.client.get(self.url, {"email": "invalid-email"})
        self.assertEqual(response.status_code, 400)

    def test_missing_email(self):
        """Require the email query parameter."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 400)

    def test_unauthenticated_request(self):
        """Reject requests without an authentication token."""
        self.client.credentials()
        response = self.client.get(self.url, {"email": self.user.email})
        self.assertEqual(response.status_code, 401)

    def test_invalid_token(self):
        """Reject requests with an invalid authentication token."""
        self.client.credentials(HTTP_AUTHORIZATION="Token invalid-token")
        response = self.client.get(self.url, {"email": self.user.email})
        self.assertEqual(response.status_code, 401)

    def test_email_case(self):
        """Find registered users regardless of email letter case."""
        response = self.client.get(self.url, {"email": "MAX@example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.user.pk)
