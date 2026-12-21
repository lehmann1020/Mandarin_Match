from unittest.mock import patch

from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle

from .models import AppUser, default_username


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
        self.assertEqual(user.email, "sam@example.com")        # stored lowercase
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

    def test_password_needs_at_least_six_characters(self):
        short = self.client.post("/api/v1/auth/register/", {"email": "pw@example.com", "password": "12345"})
        self.assertEqual(short.status_code, 400)
        self.assertIn("password", short.data)
        self.assertEqual(self.client.post("/api/v1/auth/register/", {"email": "pw@example.com", "password": "123456"}).status_code, 201)
        self.client.post("/api/v1/auth/login/", {"email": "pw@example.com", "password": "123456"})
        self.assertEqual(self.client.patch("/api/v1/auth/me/", {"password": "abcde"}).status_code, 400)     # changing it follows the same rule
        self.assertEqual(self.client.patch("/api/v1/auth/me/", {"password": "abcdef"}).status_code, 200)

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

    def test_username_is_optional_and_defaults_to_a_title_cased_start_of_the_email(self):
        response = self.client.post("/api/v1/auth/register/", {"email": "Cy@Example.com", "password": "a-long-pass-123"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["username"], "Cy")
        named = self.client.post("/api/v1/auth/register/", {"username": "Cy Two", "email": "cy2@example.com", "password": "a-long-pass-123"})
        self.assertEqual(named.data["username"], "Cy Two")

    def test_clearing_the_username_goes_back_to_the_default(self):
        self.client.post("/api/v1/auth/register/", {"username": "Dot", "email": "dot@example.com", "password": "a-long-pass-123"})
        self.client.post("/api/v1/auth/login/", {"email": "dot@example.com", "password": "a-long-pass-123"})
        response = self.client.patch("/api/v1/auth/me/", {"username": "  "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "Dot")

    def test_usernames_do_not_have_to_be_unique(self):
        AppUser.objects.create_user(email="a@example.com", username="Sam", password="pass12345")
        response = self.client.post("/api/v1/auth/register/", {"username": "Sam", "email": "b@example.com", "password": "a-long-pass-123"})
        self.assertEqual(response.status_code, 201)

    def test_login_ignores_the_case_of_the_email(self):
        self.client.post("/api/v1/auth/register/", {"username": "kim", "email": "Kim@Example.com", "password": "a-long-pass-123"})
        self.assertEqual(AppUser.objects.get(username="kim").email, "kim@example.com")
        for email in ["kim@example.com", "KIM@EXAMPLE.COM", "Kim@Example.com"]:
            response = self.client.post("/api/v1/auth/login/", {"email": email, "password": "a-long-pass-123"})
            self.assertEqual(response.status_code, 200, email)

    def test_emails_are_unique_ignoring_case(self):
        AppUser.objects.create_user(email="lee@example.com", username="lee", password="pass12345")
        response = self.client.post("/api/v1/auth/register/", {"username": "lee2", "email": "LEE@example.com", "password": "a-long-pass-123"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)

    def test_changing_email_is_lowercased_and_cannot_take_anothers(self):
        AppUser.objects.create_user(email="max@example.com", username="max", password="pass12345")
        self.client.post("/api/v1/auth/register/", {"username": "ann", "email": "ann@example.com", "password": "a-long-pass-123"})
        self.client.post("/api/v1/auth/login/", {"email": "ann@example.com", "password": "a-long-pass-123"})
        self.assertEqual(self.client.patch("/api/v1/auth/me/", {"email": "MAX@example.com"}).status_code, 400)
        response = self.client.patch("/api/v1/auth/me/", {"email": "Ann.New@Example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], "ann.new@example.com")
        self.assertEqual(self.client.patch("/api/v1/auth/me/", {"email": "ANN.NEW@example.com"}).status_code, 200)   # your own email is fine
        self.client.post("/api/v1/auth/logout/")
        self.assertEqual(self.client.post("/api/v1/auth/login/", {"email": "ann.new@example.com", "password": "a-long-pass-123"}).status_code, 200)   # the new email logs in

    def test_default_username_is_the_start_of_the_email_with_a_capital(self):
        for email, expected in [("kim@example.com", "Kim"), ("john.smith@example.com", "John.smith"),
                                ("ANN_LEE-99@example.com", "Ann_lee-99"), ("o'brien@example.com", "O'brien"),
                                ("sam+work@example.com", "Sam+work")]:
            self.assertEqual(default_username(email), expected, email)
        user = AppUser.objects.create_user(email="John.Smith@Example.com", password="pass12345")
        self.assertEqual(user.username, "John.smith")
        self.assertEqual(AppUser.objects.create_user(email="x@example.com", username="mcX", password="pass12345").username, "mcX")

    def test_deleting_the_account_removes_the_user_and_everything_they_own(self):
        from vocab_app.models import Category, Word
        self.client.post("/api/v1/auth/register/", {"username": "gone", "email": "gone@example.com", "password": "a-long-pass-123"})
        self.client.post("/api/v1/auth/login/", {"email": "gone@example.com", "password": "a-long-pass-123"})
        keeper = AppUser.objects.create_user(email="keeper@example.com", password="pass12345")
        kept = Category.objects.create(user=keeper, name="Mine")
        Word.objects.create(category=kept, hanzi="水", pinyin="shuǐ", english="water")
        gone = AppUser.objects.get(email="gone@example.com")
        self.assertTrue(Category.objects.filter(user=gone).exists())            # the 8 starter categories
        response = self.client.delete("/api/v1/auth/me/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(AppUser.objects.filter(email="gone@example.com").exists())
        self.assertFalse(Category.objects.filter(user_id=gone.id).exists())
        self.assertFalse(Word.objects.filter(category__user_id=gone.id).exists())
        self.assertFalse(Token.objects.filter(user_id=gone.id).exists())
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 401)  # the cookie no longer works
        self.assertTrue(Category.objects.filter(id=kept.id).exists())            # other users are untouched
        self.assertEqual(Word.objects.filter(category=kept).count(), 1)

    def test_deleting_the_account_needs_a_login(self):
        self.assertEqual(self.client.delete("/api/v1/auth/me/").status_code, 401)
