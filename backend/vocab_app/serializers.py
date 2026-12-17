from rest_framework import serializers

from .models import Category, HSKWord, Word


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "user", "name", "description", "photo_search", "created_at"]
        extra_kwargs = {"user": {"write_only": True}}


class WordSerializer(serializers.ModelSerializer):
    class Meta:
        model = Word
        fields = ["id", "category", "hanzi", "pinyin", "english", "hsk_level", "created_at"]
        extra_kwargs = {"category": {"write_only": True}}


class HSKWordSerializer(serializers.ModelSerializer):
    class Meta:
        model = HSKWord
        fields = ["id", "hanzi", "pinyin", "english", "hsk_level"]