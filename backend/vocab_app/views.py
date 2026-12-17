import random
import re

import requests
from django.conf import settings
from django.core.cache import cache
from django.shortcuts import get_object_or_404
from pypinyin import Style, pinyin
from rest_framework import status as s
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import HSKWord, Word
from .serializers import CategorySerializer, HSKWordSerializer, WordSerializer

MIN_GAME_WORDS = 4
MAX_GAME_WORDS = 6
MYMEMORY_URL = "https://api.mymemory.translated.net/get"
UNSPLASH_URL = "https://api.unsplash.com/search/photos"
UTM = "utm_source=mandarin_match&utm_medium=referral"
HAS_HANZI = re.compile(r"[一-鿿]")
# Better Unsplash search terms for categories whose bare name matches poorly ("Family" returned a dairy barn).
# A category's own `photo_search` text wins; anything not listed here is searched by its name.
PHOTO_QUERIES = {
    "animals": "wildlife animals",
    "travel": "airport travel",
    "family": "family portrait",
}
HIT_TTL = 60 * 60 * 24 * 7      # 7 days
MISS_TTL = 60 * 10              # remember "no result" briefly so we don't hammer the API


def lookup_english(text):
    """English -> {hanzi, pinyin, english}, or None. Raises requests.RequestException if the API is down."""
    key = f"mymemory:{text.strip().lower()}"
    cached = cache.get(key)
    if cached is not None:
        return cached or None            # {} means a remembered miss

    params = {"q": text, "langpair": "en|zh-CN"}
    if settings.MYMEMORY_EMAIL:
        params["de"] = settings.MYMEMORY_EMAIL
    response = requests.get(MYMEMORY_URL, params=params, timeout=5)
    response.raise_for_status()
    payload = response.json()

    translated = (payload.get("responseData") or {}).get("translatedText", "").strip()
    ok = str(payload.get("responseStatus")) == "200" and HAS_HANZI.search(translated)
    if not ok:                           # error text, quota message, or untranslated echo
        cache.set(key, {}, MISS_TTL)
        return None

    result = {
        "hanzi": translated,
        "pinyin": " ".join(syllable[0] for syllable in pinyin(translated, style=Style.TONE)),
        "english": text.strip(),
    }
    cache.set(key, result, HIT_TTL)
    return result


def fetch_photo(query, used=()):
    """A photo for a category name that is not already in `used` (the photos other categories have taken), or None if Unsplash is unavailable or has no match. A failed request is not cached."""
    if not settings.UNSPLASH_ACCESS_KEY:
        return None
    key = f"unsplash:{query.strip().lower()}"
    photos = cache.get(key)
    if photos is None:                   # not cached yet: ask Unsplash for its top 5
        try:
            response = requests.get(
                UNSPLASH_URL,
                params={"query": query, "per_page": 5, "orientation": "landscape"},
                headers={"Authorization": f"Client-ID {settings.UNSPLASH_ACCESS_KEY}"},
                timeout=5,
            )
            response.raise_for_status()
        except requests.RequestException:
            return None                  # don't cache failures; the category still saves
        photos = [
            {
                "photo_url": photo["urls"]["small"],
                "photographer_name": photo["user"]["name"],
                "photographer_url": f'{photo["user"]["links"]["html"]}?{UTM}',
            }
            for photo in response.json().get("results", [])
        ]
        cache.set(key, photos, HIT_TTL if photos else 60 * 60)   # an empty list = "no photo found", remembered for an hour

    for photo in photos:                 # the first photo nobody else is using
        if photo["photo_url"] not in used:
            return photo
    return photos[0] if photos else None


def category_data(category, used=None):
    """A category as JSON, plus its word count and Unsplash photo. `used` holds the photos already given to other categories in the list."""
    used = set() if used is None else used
    data = CategorySerializer(category).data
    data["word_count"] = category.words.count()
    query = category.photo_search.strip() or PHOTO_QUERIES.get(category.name.strip().lower(), category.name)
    data["photo"] = fetch_photo(query, used)
    if data["photo"]:
        used.add(data["photo"]["photo_url"])
    return data


class AllCategories(APIView):
    def get(self, request):
        categories = request.user.categories.all()
        used = set()                                   # photos already given to a category in this list
        return Response([category_data(c, used) for c in categories], status=s.HTTP_200_OK)

    def post(self, request):
        data = request.data.copy()
        data["user"] = request.user.id                 # the owner comes from the login, never from the request body
        serializer = CategorySerializer(data=data)
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return Response(category_data(category), status=s.HTTP_201_CREATED)


class ACategory(APIView):
    def get(self, request, id):
        category = get_object_or_404(request.user.categories.all(), id=id)
        return Response(category_data(category), status=s.HTTP_200_OK)

    def put(self, request, id):
        category = get_object_or_404(request.user.categories.all(), id=id)
        data = request.data.copy()
        data["user"] = request.user.id
        serializer = CategorySerializer(category, data=data)
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return Response(category_data(category), status=s.HTTP_200_OK)

    def patch(self, request, id):
        category = get_object_or_404(request.user.categories.all(), id=id)
        data = request.data.copy()
        data["user"] = request.user.id
        serializer = CategorySerializer(category, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return Response(category_data(category), status=s.HTTP_200_OK)

    def delete(self, request, id):
        category = get_object_or_404(request.user.categories.all(), id=id)
        category.delete()
        return Response(status=s.HTTP_204_NO_CONTENT)


class CategoryWords(APIView):
    """The words of one category: list them, or add one."""

    def get(self, request, id):
        category = get_object_or_404(request.user.categories.all(), id=id)
        return Response(WordSerializer(category.words.all(), many=True).data, status=s.HTTP_200_OK)

    def post(self, request, id):
        category = get_object_or_404(request.user.categories.all(), id=id)
        data = request.data.copy()
        data["category"] = category.id
        serializer = WordSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=s.HTTP_201_CREATED)


class CategoryGame(APIView):
    """A random handful of the category's words for the match game."""

    def get(self, request, id):
        category = get_object_or_404(request.user.categories.all(), id=id)
        words = list(category.words.all())
        if len(words) < MIN_GAME_WORDS:
            return Response({"detail": f"Add at least {MIN_GAME_WORDS} words to play."}, status=s.HTTP_400_BAD_REQUEST)
        try:
            count = int(request.query_params.get("count", MAX_GAME_WORDS))
        except ValueError:
            count = MAX_GAME_WORDS
        count = max(MIN_GAME_WORDS, min(count, MAX_GAME_WORDS, len(words)))
        return Response(WordSerializer(random.sample(words, count), many=True).data, status=s.HTTP_200_OK)


class AWord(APIView):
    def get(self, request, id):
        word = get_object_or_404(Word, id=id, category__user=request.user)
        return Response(WordSerializer(word).data, status=s.HTTP_200_OK)

    def put(self, request, id):
        word = get_object_or_404(Word, id=id, category__user=request.user)
        data = request.data.copy()
        data["category"] = word.category.id            # a word cannot be moved to another category
        serializer = WordSerializer(word, data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=s.HTTP_200_OK)

    def patch(self, request, id):
        word = get_object_or_404(Word, id=id, category__user=request.user)
        data = request.data.copy()
        data["category"] = word.category.id
        serializer = WordSerializer(word, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=s.HTTP_200_OK)

    def delete(self, request, id):
        word = get_object_or_404(Word, id=id, category__user=request.user)
        word.delete()
        return Response(status=s.HTTP_204_NO_CONTENT)


class WordPhoto(APIView):
    """An Unsplash photo for one word. Only fetched when the user asks for it, so it uses no quota until then."""

    def get(self, request, id):
        word = get_object_or_404(Word, id=id, category__user=request.user)
        query = re.split(r"[;,]", word.english)[0].strip() or word.english   # "to eat; to have a meal" -> "to eat"
        photo = fetch_photo(query)
        if photo is None:
            return Response({"detail": "No photo found."}, status=s.HTTP_404_NOT_FOUND)
        return Response(photo, status=s.HTTP_200_OK)


class AllHSKWords(APIView):
    """The read-only HSK pool. Only get is defined, so POST / PUT / DELETE give 405 automatically."""

    def get(self, request):
        words = HSKWord.objects.order_by("hsk_level", "id")
        search = request.query_params.get("search", "").strip()
        if search:
            words = words.filter(english__icontains=search)
        level = request.query_params.get("level")
        if level and level.isdigit():
            words = words.filter(hsk_level=level)
        return Response(HSKWordSerializer(words[:25], many=True).data, status=s.HTTP_200_OK)   # first 25 matches


class LookupView(APIView):
    """Fallback for words that are not in the HSK pool: MyMemory + pypinyin."""

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        if not query:
            return Response({"detail": "Query parameter 'q' is required."}, status=s.HTTP_400_BAD_REQUEST)
        try:
            result = lookup_english(query)
        except requests.RequestException:
            return Response({"detail": "Translation service is unavailable."}, status=s.HTTP_502_BAD_GATEWAY)
        if result is None:
            return Response({"detail": "No translation found."}, status=s.HTTP_404_NOT_FOUND)
        return Response(result, status=s.HTTP_200_OK)
