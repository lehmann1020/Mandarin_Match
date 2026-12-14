from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from user_app.models import AppUser
from vocab_app.models import Category


class VocabApiTests(APITestCase):
    def setUp(self):
        self.alice = AppUser.objects.create_user("alice", "alice@example.com", "pass12345")
        self.bob = AppUser.objects.create_user("bob", "bob@example.com", "pass12345")
        self.alice_token = Token.objects.create(user=self.alice)
        self.bob_token = Token.objects.create(user=self.bob)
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