from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AppUser


class AppUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "username", "is_staff")
    search_fields = ("email", "username")
    fieldsets = (
        (None, {"fields": ("email", "username", "first_name", "last_name", "password")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "username", "password1", "password2")}),
    )


admin.site.register(AppUser, AppUserAdmin)
