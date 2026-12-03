from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient
from apps.accounts.models import User


class UserTests(TestCase):
    def test_password_is_hashed(self):
        user = User.objects.create_user(
            username="student", email="student@example.com", password="StudentPass123!"
        )
        self.assertNotEqual(user.password, "StudentPass123!")
        self.assertTrue(user.check_password("StudentPass123!"))

    def test_user_can_have_two_groups(self):
        user = User.objects.create_user(
            username="both", email="both@example.com", password="StudentPass123!"
        )
        tenant_group, _ = Group.objects.get_or_create(name="Tenant")
        landlord_group, _ = Group.objects.get_or_create(name="Landlord")
        user.groups.set([tenant_group, landlord_group])
        self.assertEqual(user.groups.count(), 2)


class AuthenticationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_registration_login_logout_and_refresh(self):
        registration = self.client.post("/api/auth/register/", {
            "email": "newuser@example.com",
            "password": "StrongPassword2026!",
            "groups": ["Tenant", "Landlord"],
        }, format="json")
        self.assertEqual(registration.status_code, 201)

        user = User.objects.get(email="newuser@example.com")
        self.assertTrue(user.groups.filter(name="Tenant").exists())
        self.assertTrue(user.groups.filter(name="Landlord").exists())

        login = self.client.post("/api/auth/login/", {
            "email": "newuser@example.com",
            "password": "StrongPassword2026!",
        }, format="json")
        self.assertEqual(login.status_code, 200)
        refresh_token = login.data["refresh"]

        refresh = self.client.post("/api/auth/refresh/", {
            "refresh": refresh_token,
        }, format="json")
        self.assertEqual(refresh.status_code, 200)

        logout = self.client.post("/api/auth/logout/", {
            "refresh": refresh_token,
        }, format="json")
        self.assertEqual(logout.status_code, 200)

        refresh_after_logout = self.client.post("/api/auth/refresh/", {
            "refresh": refresh_token,
        }, format="json")
        self.assertEqual(refresh_after_logout.status_code, 401)
