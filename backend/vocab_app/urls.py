from django.urls import path

from .views import (
    ACategory, AllCategories, AllHSKWords, AWord,
    CategoryGame, CategoryWords, LookupView, WordPhoto,
)

urlpatterns = [
    path("categories/", AllCategories.as_view(), name="all_categories"),
    path("categories/<int:id>/", ACategory.as_view(), name="a_category"),
    path("categories/<int:id>/words/", CategoryWords.as_view(), name="category_words"),
    path("categories/<int:id>/game/", CategoryGame.as_view(), name="category_game"),
    path("words/<int:id>/", AWord.as_view(), name="a_word"),
    path("words/<int:id>/photo/", WordPhoto.as_view(), name="word_photo"),
    path("hsk-words/", AllHSKWords.as_view(), name="all_hsk_words"),
    path("lookup/", LookupView.as_view(), name="lookup"),
]