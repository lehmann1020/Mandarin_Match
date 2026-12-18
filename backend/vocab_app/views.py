import random
import re

import requests
from django.shortcuts import get_object_or_404
from rest_framework import status as s
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import HSKWord, Word
from .serializers import CategorySerializer, HSKWordSerializer, WordSerializer
from .services import fetch_photo, lookup_english

MIN_GAME_WORDS = 4
MAX_GAME_WORDS = 6
# Better Unsplash search terms for categories whose bare name matches poorly ("Family" returned a dairy barn).
# A category's own `photo_search` text wins; anything not listed here is searched by its name.
PHOTO_QUERIES = {
    "animals": "wildlife animals",
    "travel": "airport travel",
    "family": "family portrait",
}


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
