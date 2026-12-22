from unittest.mock import patch

from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle

from user_app.models import AppUser
from vocab_app.models import Category, Word
from vocab_app.services import photo_cache_key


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
        fake.assert_called_once_with("to eat", index=None)
        with patch("vocab_app.views.fetch_photo", return_value=None):
            self.assertEqual(self.client.get(f"/api/v1/words/{word.id}/photo/").status_code, 404)

    def test_word_photo_uses_the_saved_choice_and_a_new_meaning_resets_it(self):
        word = Word.objects.create(category=self.category, hanzi="水", pinyin="shuǐ", english="water")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")
        response = self.client.patch(f"/api/v1/words/{word.id}/", {"photo_index": 2}, format="json")
        self.assertEqual(response.data["photo_index"], 2)
        with patch("vocab_app.views.fetch_photo", return_value=None) as fake:
            self.client.get(f"/api/v1/words/{word.id}/photo/")
        self.assertEqual(fake.call_args.kwargs["index"], 2)
        response = self.client.patch(f"/api/v1/words/{word.id}/", {"english": "river"}, format="json")
        self.assertIsNone(response.data["photo_index"])

    def test_category_photo_uses_a_better_search_term_when_one_is_set(self):
        Category.objects.create(user=self.alice, name="Animals")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice_token.key}")
        with patch("vocab_app.views.fetch_photo", return_value=None) as fake:
            self.assertEqual(self.client.get("/api/v1/categories/").status_code, 200)
        searched = [call.args[0] for call in fake.call_args_list]
        self.assertIn("wildlife animals", searched)    # Animals uses its hint
        self.assertIn("Food", searched)                # no hint: searched by name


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


class CategoryNameTests(APITestCase):
    def setUp(self):
        relax_throttles(self)
        self.alice = AppUser.objects.create_user(email="alice@example.com", username="alice", password="pass12345")
        self.bob = AppUser.objects.create_user(email="bob@example.com", username="bob", password="pass12345")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice.auth_token.key}")
        self.food = Category.objects.create(user=self.alice, name="Food")
        patcher = patch("vocab_app.views.fetch_photo", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, name):
        return self.client.post("/api/v1/categories/", {"name": name})

    def test_duplicate_name_ignores_case(self):
        for name in ["food", "FOOD", "Food", " food "]:
            response = self.post(name)
            self.assertEqual(response.status_code, 400, name)
        self.assertEqual(Category.objects.filter(user=self.alice).count(), 1)

    def test_extra_spaces_are_trimmed_and_collapsed(self):
        response = self.post("  Fast    Food ")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["name"], "Fast Food")
        self.assertEqual(self.post("fast food").status_code, 400)

    def test_renaming_to_another_categorys_name_in_a_different_case_is_rejected(self):
        other = Category.objects.create(user=self.alice, name="Travel")
        response = self.client.patch(f"/api/v1/categories/{other.id}/", {"name": "fOOd"})
        self.assertEqual(response.status_code, 400)

    def test_a_category_can_change_the_case_of_its_own_name(self):
        response = self.client.patch(f"/api/v1/categories/{self.food.id}/", {"name": "FOOD"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "FOOD")

    def test_other_users_can_use_the_same_name_in_any_case(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.bob.auth_token.key}")
        self.assertEqual(self.post("FOOD").status_code, 201)


class ChangePhotoTests(APITestCase):
    PHOTOS = [{"photo_url": f"https://example.com/{i}.jpg", "photographer_name": "Sam", "photographer_url": "https://example.com/sam"} for i in range(3)]

    def setUp(self):
        relax_throttles(self)
        self.alice = AppUser.objects.create_user(email="alice@example.com", username="alice", password="pass12345")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.alice.auth_token.key}")
        self.category = Category.objects.create(user=self.alice, name="Family")

    def test_fetch_photo_uses_the_cache_and_the_users_pick_wraps_around(self):
        from django.core.cache import cache
        from django.test import override_settings
        from vocab_app.services import fetch_photo
        cache.set(photo_cache_key("test pick"), self.PHOTOS, 60)
        with override_settings(UNSPLASH_ACCESS_KEY="x"):
            self.assertEqual(fetch_photo("test pick", index=1)["photo_url"], self.PHOTOS[1]["photo_url"])
            self.assertEqual(fetch_photo("test pick", index=4)["position"], 1)           # 4 % 3
            auto = fetch_photo("test pick", used={self.PHOTOS[0]["photo_url"]})           # automatic skips a photo already shown
            self.assertEqual((auto["position"], auto["total"]), (1, 3))
        cache.delete(photo_cache_key("test pick"))

    def test_change_photo_saves_the_pick_and_asks_for_it(self):
        with patch("vocab_app.views.fetch_photo", return_value=None) as fake:
            response = self.client.patch(f"/api/v1/categories/{self.category.id}/", {"photo_index": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["photo_index"], 2)
        self.assertEqual(fake.call_args.args[2], 2)

    def test_renaming_a_category_resets_the_photo_pick(self):
        self.category.photo_index = 2
        self.category.save()
        with patch("vocab_app.views.fetch_photo", return_value=None):
            response = self.client.patch(f"/api/v1/categories/{self.category.id}/", {"name": "Relatives"})
        self.assertIsNone(response.data["photo_index"])

    def test_other_users_cannot_change_my_categorys_photo(self):
        bob = AppUser.objects.create_user(email="bob@example.com", username="bob", password="pass12345")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {bob.auth_token.key}")
        self.assertEqual(self.client.patch(f"/api/v1/categories/{self.category.id}/", {"photo_index": 1}).status_code, 404)


class PhotoScreeningTests(APITestCase):
    @staticmethod
    def result(n, alt=None, description=None):
        return {"alt_description": alt, "description": description, "urls": {"small": f"https://example.com/{n}.jpg"},
                "user": {"name": "Sam", "links": {"html": "https://unsplash.com/@sam"}}}

    def test_photos_with_nude_captions_are_dropped_and_five_safe_ones_kept(self):
        from unittest.mock import MagicMock
        from django.core.cache import cache
        from django.test import override_settings
        from vocab_app.services import fetch_photo
        results = [
            self.result(0, alt="topless man wearing a cap"),
            self.result(1, alt="grayscale photo of NAKED woman"),
            self.result(2, alt="Black and white study of a nude human form"),
            self.result(3, description="A sensual portrait"),
            self.result(20, alt="a close up of a man's chest with no shirt on"),
            self.result(21, alt="shirtless man at the beach"),
            self.result(22, alt="a blurry photo of a person's torso"),
            self.result(23, alt="grayscale photo of a nipple"),
            {**self.result(24, alt="grayscale photo of persons face"), "id": "3aJaXFRnR1k"},   # mis-captioned torso, blocked by id
            *[self.result(n, alt=f"a hand holding a cup {n}") for n in range(4, 12)],
        ]
        reply = MagicMock(status_code=200)
        reply.json.return_value = {"results": results}
        cache.delete(photo_cache_key("screen test"))
        with override_settings(UNSPLASH_ACCESS_KEY="x"), patch("vocab_app.services.requests.get", return_value=reply) as get:
            first = fetch_photo("screen test", index=0)
        params = get.call_args.kwargs["params"]
        self.assertEqual((params["per_page"], params["content_filter"]), (10, "high"))
        self.assertEqual(first["total"], 5)                                   # only the safe ones, capped at 5
        kept = cache.get(photo_cache_key("screen test"))
        self.assertEqual([p["photo_url"] for p in kept], [f"https://example.com/{n}.jpg" for n in range(4, 9)])
        cache.delete(photo_cache_key("screen test"))

    def test_ordinary_captions_are_not_blocked(self):
        from vocab_app.services import is_safe
        for caption in ["a classical building", "grilled chicken breast with rice", "an assassin in a game", "a hand holding a cup"]:
            self.assertTrue(is_safe({"alt_description": caption}), caption)
        self.assertTrue(is_safe({"alt_description": None, "description": None}))


class SeedCategoryTests(APITestCase):
    def setUp(self):
        relax_throttles(self)
        from vocab_app.models import HSKWord
        self.user = AppUser.objects.create_user(email="seed@example.com", password="pass12345")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.user.auth_token.key}")
        for i in range(12):                              # more matches than the limit, harder levels created first
            HSKWord.objects.create(hanzi=f"食{i}", pinyin="shí", english=f"food item {i}", hsk_level=6 - i % 6)
        HSKWord.objects.create(hanzi="食物", pinyin="shí wù", english="food; foods", hsk_level=1)
        HSKWord.objects.create(hanzi="麦", pinyin="mài", english="seafood", hsk_level=1)   # "food" only inside another word

    def create(self, **body):
        with patch("vocab_app.views.fetch_photo", return_value=None):
            return self.client.post("/api/v1/categories/", {"name": "Food", **body}, format="json")

    def test_seeds_up_to_ten_matching_words_easiest_first(self):
        response = self.create(seed_words=True)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["seeded"], 10)
        self.assertEqual(response.data["word_count"], 10)
        words = Category.objects.get(id=response.data["id"]).words.all()
        self.assertNotIn("麦", [w.hanzi for w in words])                 # whole word only: "seafood" does not match
        self.assertEqual(words.filter(hsk_level=1).count(), 3)           # all three HSK 1 matches made the cut
        self.assertEqual(min(w.hsk_level for w in words), 1)

    def test_not_seeded_unless_asked(self):
        response = self.create()
        self.assertIsNone(response.data["seeded"])
        self.assertEqual(response.data["word_count"], 0)

    def test_no_match_starts_empty(self):
        with patch("vocab_app.views.fetch_photo", return_value=None):
            response = self.client.post("/api/v1/categories/", {"name": "Zzyzx", "seed_words": True}, format="json")
        self.assertEqual(response.data["seeded"], 0)
        self.assertEqual(response.data["word_count"], 0)

    def test_plural_name_matches_singular_word(self):
        from vocab_app.models import HSKWord
        HSKWord.objects.create(hanzi="猫", pinyin="māo", english="cat", hsk_level=1)
        with patch("vocab_app.views.fetch_photo", return_value=None):
            response = self.client.post("/api/v1/categories/", {"name": "cat", "seed_words": True}, format="json")
        self.assertEqual(response.data["seeded"], 1)


class SeedByTopicTests(APITestCase):
    def setUp(self):
        relax_throttles(self)
        from vocab_app.models import HSKWord
        self.user = AppUser.objects.create_user(email="topic@example.com", password="pass12345")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.user.auth_token.key}")
        HSKWord.objects.create(hanzi="红", pinyin="hóng", english="red", hsk_level=1, topics=["colors"])
        HSKWord.objects.create(hanzi="蓝", pinyin="lán", english="blue", hsk_level=1, topics=["colors"])
        HSKWord.objects.create(hanzi="狗", pinyin="gǒu", english="dog", hsk_level=1, topics=["animals"])
        HSKWord.objects.create(hanzi="宠", pinyin="chǒng", english="to dote on", hsk_level=5, topics=[])

    def seeded(self, name):
        with patch("vocab_app.views.fetch_photo", return_value=None):
            response = self.client.post("/api/v1/categories/", {"name": name, "seed_words": True}, format="json")
        return response.data["seeded"], sorted(Category.objects.get(id=response.data["id"]).words.values_list("hanzi", flat=True))

    def test_topic_tag_matches_even_when_the_name_is_not_in_the_meaning(self):
        self.assertEqual(self.seeded("Colors"), (2, ["红", "蓝"]))          # "red" and "blue" never say "colors"

    def test_singular_plural_and_case(self):
        self.assertEqual(self.seeded("color")[0], 2)
        self.assertEqual(self.seeded("COLORS")[0], 2)
        self.assertEqual(self.seeded("  Animal  "), (1, ["狗"]))

    def test_alias_names(self):
        self.assertEqual(self.seeded("Pets"), (1, ["狗"]))
        self.assertEqual(self.seeded("Colours")[0], 2)

    def test_untagged_name_still_starts_empty(self):
        self.assertEqual(self.seeded("Dancing"), (0, []))
