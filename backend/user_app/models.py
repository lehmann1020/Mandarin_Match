from django.db import models
from django.contrib.auth.models import AbstractUser


class AppUser(AbstractUser):
    email = models.EmailField(unique=True)
    USERNAME_FIELD = "email"            # users log in with their email, like the curriculum's AppUser
    REQUIRED_FIELDS = ["username"]      # still collected at registration (shown in the navbar)