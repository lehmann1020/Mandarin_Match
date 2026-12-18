from unittest.mock import patch

from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle

from .models import AppUser


def relax_throttles(test):
    """The 5/min anonymous throttle is real, so tests that send many anonymous requests lift it."""
    patcher = patch.dict(SimpleRateThrottle.THROTTLE_RATES, {"anon": "1000/min", "user": "1000/min"})
    patcher.start()
    test.addCleanup(patcher.stop)


class AppUserManagerTests(APITestCase):
    def setUp(self):
        relax_throttles(self)

    def test_create_user_hashes_password_normalizes_email_and_makes_a_token(self):
        user = AppUser.objects.create_user(email="Sam@EXAMPLE.com", username="sam", password="pass12345")
        self.assertEqual(user.email, "Sam@example.com")        # domain lowercased
        self.assertTrue(user.check_password("pass12345"))
        self.assertNotEqual(user.password, "pass12345")
        self.assertTrue(Token.objects.filter(user=user).exists())
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_create_user_requires_an_email(self):
        with self.assertRaises(ValueError):
            AppUser.objects.create_user(email="", username="sam", password="pass12345")

    def test_create_superuser_sets_the_admin_flags(self):
        admin = AppUser.objects.create_superuser(email="root@example.com", username="root", password="pass12345")
        self.assertTrue(admin.is_staff and admin.is_superuser)

    def test_admin_pages_load_for_a_superuser(self):
        admin = AppUser.objects.create_superuser(email="root@example.com", username="root", password="pass12345")
        self.client.force_login(admin)
        for url in ["/admin/user_app/appuser/", "/admin/user_app/appuser/add/", f"/admin/user_app/appuser/{admin.id}/change/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_register_login_me_and_logout_still_work(self):
        response = self.client.post(
            "/api/v1/auth/register/", {"username": "dee", "email": "dee@example.com", "password": "a-long-pass-123"}
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(sorted(response.data), ["email", "first_name", "id", "last_name", "username"])
        login = self.client.post("/api/v1/auth/login/", {"email": "dee@example.com", "password": "a-long-pass-123"})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/me/").data["username"], "dee")
        self.assertEqual(self.client.post("/api/v1/auth/logout/").status_code, 204)

    def test_first_and_last_name_are_optional_but_can_be_set(self):
        self.client.post("/api/v1/auth/register/", {"username": "eve", "email": "eve@example.com", "password": "a-long-pass-123"})
        self.client.post("/api/v1/auth/login/", {"email": "eve@example.com", "password": "a-long-pass-123"})
        me = self.client.get("/api/v1/auth/me/").data
        self.assertEqual((me["first_name"], me["last_name"]), ("", ""))
        response = self.client.patch("/api/v1/auth/me/", {"first_name": "Eve", "last_name": "Lee"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["first_name"], "Eve")
