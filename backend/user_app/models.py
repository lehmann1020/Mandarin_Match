from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models
from django.utils import timezone
from rest_framework.authtoken.models import Token


class AppUserManager(BaseUserManager):
    def create_user(self, email, username, password=None, **extra_fields):
        if not email:
            raise ValueError("Email field is required")
        user = self.model(email=self.normalize_email(email), username=username, **extra_fields)
        user.set_password(password)
        user.save()
        Token.objects.create(user=user)              # every user gets a token the moment they exist
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, username, password, **extra_fields)


class AppUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=150, unique=True, validators=[UnicodeUsernameValidator()])   # shown in the navbar
    first_name = models.CharField(max_length=150, blank=True)      # optional
    last_name = models.CharField(max_length=150, blank=True)       # optional
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "email"            # users log in with their email
    REQUIRED_FIELDS = ["username"]      # still collected at registration and by createsuperuser

    objects = AppUserManager()

    def __str__(self):
        return self.email
