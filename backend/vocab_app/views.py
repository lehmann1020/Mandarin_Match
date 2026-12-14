import random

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


def lookup_english(text):
    key = f"mymemory:{text.strip().lower()}"
    result = cache.get(key)
    if result:
        return result

    params = {"q": text, "langpair": "en|zh-CN"}
    response = requests.get("https://api.mymemory.translated.net/get", params=params, timeout=5)
    response.raise_for_status()
    translated = response.json()["responseData"]["translatedText"]

    result = {
        "hanzi": translated,
        "pinyin": " ".join(p[0] for p in pinyin(translated, style=Style.TONE)),
        "english": text,
    }
    cache.set(key, result, 60 * 60 * 24)
    return result


def fetch_photo(query):
    key = f"unsplash:{query.strip().lower()}"
    data = cache.get(key)
    if data:
        return data

    try:
        response = requests.get(
            "https://api.unsplash.com/search/photos",
            params={"query": query, "per_page": 1},
            headers={"Authorization": f"Client-ID {settings.UNSPLASH_ACCESS_KEY}"},
            timeout=5,
        )
        response.raise_for_status()
    except requests.RequestException:
        return None

    results = response.json()["results"]
    if not results:
        return None
    photo = results[0]
    data = {
        "photo_url": photo["urls"]["small"],
        "photographer_name": photo["user"]["name"],
        "photographer_url": photo["user"]["links"]["html"] + "?utm_source=mandarin_match&utm_medium=referral",
    }
    cache.set(key, data, 60 * 60 * 24)
    return data


def category_data(category):
    """A category as JSON, plus its word count and Unsplash photo."""
    data = CategorySerializer(category).data
    data["word_count"] = category.words.count()
    data["photo"] = fetch_photo(category.name)
    return data


class AllCategories(APIView):
    def get(self, request):
        categories = request.user.categories.all()
        return Response([category_data(c) for c in categories], status=s.HTTP_200_OK)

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


class AllHSKWords(APIView):
    """The read-only HSK pool. Only get is defined, so POST / PUT / DELETE give 405 automatically."""

    def get(self, request):
        words = HSKWord.objects.all()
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
