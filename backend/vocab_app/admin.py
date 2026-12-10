from django.contrib import admin
from .models import Category, HSKWord, Word

admin.site.register(Category)
admin.site.register(Word)
admin.site.register(HSKWord)