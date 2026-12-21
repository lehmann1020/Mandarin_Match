from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from .models import Category, HSKWord, Word


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "user", "name", "description", "photo_index", "created_at"]
        extra_kwargs = {"user": {"write_only": True}}

    def validate_name(self, value):
        return " ".join(value.split())                 # "  Fast   Food " -> "Fast Food"

    def validate(self, attrs):
        name = attrs.get("name")
        if name is not None:                           # the name is being set: no other category of this user may match it, ignoring case
            user = attrs.get("user") or self.instance.user
            same = Category.objects.filter(user=user, name__iexact=name).exclude(pk=getattr(self.instance, "pk", None))
            if same.exists():
                raise ValidationError("You already have a category with that name.")
        return attrs

    def update(self, instance, validated_data):
        renamed = "name" in validated_data and validated_data["name"] != instance.name
        if renamed and "photo_index" not in validated_data:
            validated_data["photo_index"] = None       # a new name means a new search, so the old choice no longer applies
        return super().update(instance, validated_data)


class WordSerializer(serializers.ModelSerializer):
    class Meta:
        model = Word
        fields = ["id", "category", "hanzi", "pinyin", "english", "hsk_level", "photo_index", "created_at"]
        extra_kwargs = {"category": {"write_only": True}}

    def update(self, instance, validated_data):
        changed = "english" in validated_data and validated_data["english"] != instance.english
        if changed and "photo_index" not in validated_data:
            validated_data["photo_index"] = None       # a new meaning means a new search, so the old choice no longer applies
        return super().update(instance, validated_data)


class HSKWordSerializer(serializers.ModelSerializer):
    class Meta:
        model = HSKWord
        fields = ["id", "hanzi", "pinyin", "english", "hsk_level"]