from unittest.mock import patch

from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle

from user_app.models import AppUser
from vocab_app.models import Category, Word


def relax_throttles(test):
    """The 5/min anonymous throttle is real, so tests that send many anonymous requests lift it."""
    patcher = patch.dict(SimpleRateThrottle.THROTTLE_RATES, {"anon": "1000/min", "user": "1000/min"})
    patcher.start()
    test.addCleanup(patcher.stop)


class VocabApiTests(APITestCase):
    def setUp(self):
        relax_throttles(self)
        self.alice = AppUser.objects.create_user(email="alice@example.com", username="alice", password="pass12345")
        self.bob = AppUser.objects.create_user(email="bob@example.com", username="bob", password="pass12345")
        self.alice_token = self.alice.auth_token
        self.bob_token = self.bob.auth_token
        self.category = Category.objects.create(user=self.alice, name="Food")

    def test_other_users_category_is_hidden(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.bob_token.key}")
        response = self.client.get(f"/api/v1/categories/{self.category.id}/")
        self.assertEqual(response.status_code, 404)

    def test_cannot_add_word_to_someone_elses_category(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.bob_token.key}")
        response = self.client.post(
            f"/api/v1/categories/{self.category.id}/words/",
            {"hanzi": "水", "pinyin": "shuǐ", "english": "water"},
        )
        self.assertEqual(response.status_code, 404)

    def test_hsk_pool_is_read_only(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")
        self.assertEqual(self.client.post("/api/v1/hsk-words/", {}).status_code, 405)

    def test_unauthenticated_is_rejected(self):
        self.assertEqual(self.client.get("/api/v1/categories/").status_code, 401)

    def test_register_seeds_starter_categories(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {"username": "carol", "email": "carol@example.com", "password": "a-long-pass-123"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Category.objects.filter(user__username="carol").count(), 8)

    def test_word_photo_is_private_to_its_owner(self):
        word = Word.objects.create(category=self.category, hanzi="水", pinyin="shuǐ", english="water")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.bob_token.key}")
        self.assertEqual(self.client.get(f"/api/v1/words/{word.id}/photo/").status_code, 404)

    def test_word_photo_uses_first_meaning_and_handles_no_result(self):
        word = Word.objects.create(category=self.category, hanzi="吃", pinyin="chī", english="to eat; to have a meal")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")
        photo = {"photo_url": "https://example.com/p.jpg", "photographer_name": "Sam", "photographer_url": "https://example.com/sam"}
        with patch("vocab_app.views.fetch_photo", return_value=photo) as fake:
            response = self.client.get(f"/api/v1/words/{word.id}/photo/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["photo_url"], photo["photo_url"])
        fake.assert_called_once_with("to eat")
        with patch("vocab_app.views.fetch_photo", return_value=None):
            self.assertEqual(self.client.get(f"/api/v1/words/{word.id}/photo/").status_code, 404)

    def test_category_photo_uses_a_better_search_term_when_one_is_set(self):
        Category.objects.create(user=self.alice, name="Animals")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")
        with patch("vocab_app.views.fetch_photo", return_value=None) as fake:
            self.assertEqual(self.client.get("/api/v1/categories/").status_code, 200)
        searched = [call.args[0] for call in fake.call_args_list]
        self.assertIn("wildlife animals", searched)    # Animals uses its hint
        self.assertIn("Food", searched)                # no hint: searched by name

    def test_photo_search_text_overrides_the_name(self):
        Category.objects.create(user=self.alice, name="Animals", photo_search="cowboy hat")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")
        with patch("vocab_app.views.fetch_photo", return_value=None) as fake:
            response = self.client.get("/api/v1/categories/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("cowboy hat", [call.args[0] for call in fake.call_args_list])

    def test_photo_search_can_be_set_when_creating_a_category(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")
        with patch("vocab_app.views.fetch_photo", return_value=None):
            response = self.client.post("/api/v1/categories/", {"name": "Howdy", "photo_search": "cowboy hat"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["photo_search"], "cowboy hat")


class VocabFailurePathTests(APITestCase):
    def setUp(self):
        relax_throttles(self)
        self.alice = AppUser.objects.create_user(email="alice@example.com", username="alice", password="pass12345")
        self.bob = AppUser.objects.create_user(email="bob@example.com", username="bob", password="pass12345")
        self.alice_token = self.alice.auth_token
        self.bob_token = self.bob.auth_token
        self.category = Category.objects.create(user=self.alice, name="Food")
        self.word = Word.objects.create(category=self.category, hanzi="水", pinyin="shuǐ", english="water")

    def as_alice(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")

    def as_bob(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.bob_token.key}")

    def test_every_endpoint_needs_a_token(self):
        for url in ["/api/v1/categories/", f"/api/v1/categories/{self.category.id}/",
                    f"/api/v1/categories/{self.category.id}/words/", f"/api/v1/categories/{self.category.id}/game/",
                    f"/api/v1/words/{self.word.id}/", f"/api/v1/words/{self.word.id}/photo/",
                    "/api/v1/hsk-words/", "/api/v1/lookup/?q=water", "/api/v1/auth/me/"]:
            self.assertEqual(self.client.get(url).status_code, 401, url)

    def test_blank_category_name_is_rejected(self):
        self.as_alice()
        for name in ["", "   "]:
            response = self.client.post("/api/v1/categories/", {"name": name})
            self.assertEqual(response.status_code, 400, repr(name))
            self.assertIn("name", response.data)

    def test_blank_name_is_rejected_on_update_too(self):
        self.as_alice()
        response = self.client.patch(f"/api/v1/categories/{self.category.id}/", {"name": "   "})
        self.assertEqual(response.status_code, 400)

    def test_missing_category_name_is_rejected(self):
        self.as_alice()
        self.assertEqual(self.client.post("/api/v1/categories/", {}).status_code, 400)

    def test_duplicate_category_name_is_rejected_per_user(self):
        self.as_alice()
        self.assertEqual(self.client.post("/api/v1/categories/", {"name": "Food"}).status_code, 400)

    def test_two_users_can_use_the_same_category_name(self):
        self.as_bob()
        with patch("vocab_app.views.fetch_photo", return_value=None):
            self.assertEqual(self.client.post("/api/v1/categories/", {"name": "Food"}).status_code, 201)

    def test_other_users_cannot_change_or_delete_a_category_or_word(self):
        self.as_bob()
        self.assertEqual(self.client.patch(f"/api/v1/categories/{self.category.id}/", {"name": "Hacked"}).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/categories/{self.category.id}/").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/v1/words/{self.word.id}/", {"english": "x"}).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/words/{self.word.id}/").status_code, 404)
        self.assertTrue(Category.objects.filter(id=self.category.id).exists())
        self.assertTrue(Word.objects.filter(id=self.word.id).exists())

    def test_duplicate_word_in_a_category_is_rejected(self):
        self.as_alice()
        response = self.client.post(
            f"/api/v1/categories/{self.category.id}/words/",
            {"hanzi": "水", "pinyin": "shuǐ", "english": "water"},
        )
        self.assertEqual(response.status_code, 400)

    def test_game_needs_enough_words(self):
        self.as_alice()
        self.assertEqual(self.client.get(f"/api/v1/categories/{self.category.id}/game/").status_code, 400)

    def test_lookup_requires_a_query(self):
        self.as_alice()
        self.assertEqual(self.client.get("/api/v1/lookup/").status_code, 400)

    def test_login_with_wrong_password_is_rejected(self):
        response = self.client.post("/api/v1/auth/login/", {"email": "alice@example.com", "password": "wrong"})
        self.assertEqual(response.status_code, 401)
