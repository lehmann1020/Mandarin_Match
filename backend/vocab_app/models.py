from django.conf import settings
from django.db import models


class Category(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    photo_index = models.PositiveSmallIntegerField(null=True, blank=True)   # which of the cached photos the user picked; null = automatic
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="unique_category_name_per_user"),
        ]

    def __str__(self):
        return f"{self.name} ({self.user})"


class Word(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="words")
    hanzi = models.CharField(max_length=50)
    pinyin = models.CharField(max_length=100)          # tone marks, e.g. "nǐ hǎo"
    english = models.CharField(max_length=255)
    hsk_level = models.PositiveSmallIntegerField(null=True, blank=True)   # null = not from the pool
    photo_index = models.PositiveSmallIntegerField(null=True, blank=True)   # which of the cached photos the user picked; null = first
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["category", "hanzi"], name="unique_hanzi_per_category"),
        ]

    def __str__(self):
        return f"{self.hanzi} ({self.pinyin})"


class HSKWord(models.Model):
    """Read-only vocabulary pool, loaded with `manage.py loaddata hsk_words.json`. Not user data."""
    hanzi = models.CharField(max_length=50)
    pinyin = models.CharField(max_length=100)
    english = models.TextField()
    hsk_level = models.PositiveSmallIntegerField()
    topics = models.JSONField(default=list, blank=True)   # everyday topics the word belongs to, e.g. ["food", "drink"]; used to seed new categories

    class Meta:
        ordering = ["hsk_level", "id"]
        constraints = [
            models.UniqueConstraint(fields=["hanzi", "pinyin"], name="unique_hsk_hanzi_pinyin"),
        ]

    def __str__(self):
        return f"{self.hanzi} ({self.pinyin}) HSK{self.hsk_level}"
