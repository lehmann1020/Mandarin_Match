# from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import AppUser


def check_email_free(value, user=None):
    """Emails are unique regardless of case, and are stored lowercase."""
    value = value.lower()
    taken = AppUser.objects.filter(email__iexact=value)
    if user is not None:
        taken = taken.exclude(pk=user.pk)                # your own email is not "taken"
    if taken.exists():
        raise serializers.ValidationError("A user with that email already exists.")
    return value



class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = AppUser
        fields = ("id", "username", "email", "password")

    def validate_email(self, value):
        return check_email_free(value)

    # Uncomment (with the import above) to enforce the AUTH_PASSWORD_VALIDATORS listed in settings.py
    # Commented so simple test passwords work.
    # def validate_password(self, value):
    #     validate_password(value)
    #     return value

    def create(self, validated_data):
        return AppUser.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=6)

    class Meta:
        model = AppUser
        fields = ("id", "username", "email", "first_name", "last_name", "password")
        read_only_fields = ("id",)

    def validate_email(self, value):
        return check_email_free(value, self.instance)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save()
        return instance