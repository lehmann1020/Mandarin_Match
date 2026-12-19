import json
from pathlib import Path
from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework import status as s
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from vocab_app.models import Category, Word
from .serializers import RegisterSerializer, UserSerializer

STARTER_FILE = Path(settings.BASE_DIR) / "vocab_app" / "data" / "starter_categories.json"

def set_token_cookie(response, token):
    """HttpOnly: JavaScript cannot read the cookie."""
    response.set_cookie(
        key="token", 
        value=token, 
        httponly=True, 
        secure=settings.COOKIE_SECURE, 
        samesite="Lax")

def seed_starter_content(user):
    """Give a new user their own copy of the starter categories and words (called only by RegisterView)."""
    entries = json.loads(STARTER_FILE.read_text(encoding="utf-8"))
    for entry in entries:
        category = Category.objects.create(
            user=user, name=entry["name"], description=entry.get("description", "")
        )
        Word.objects.bulk_create([Word(category=category, **w) for w in entry["words"]])


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        seed_starter_content(user)                   # every user gets their own copy
        token, _ = Token.objects.get_or_create(user=user)
        response = Response(UserSerializer(user).data, status=s.HTTP_201_CREATED)
        set_token_cookie(response, token.key)
        return response


class LoginView(APIView):
    """Body: {"email": ..., "password": ...}. Django's backend looks users up by USERNAME_FIELD, which is email."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}      # a JSON list or string has no .get()
        email, password = body.get("email"), body.get("password")
        if not email or not password:
            return Response({"detail": "Email and password are required."}, status=s.HTTP_400_BAD_REQUEST)
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response({"detail": "Invalid email or password."}, status=s.HTTP_401_UNAUTHORIZED)
        token, _ = Token.objects.get_or_create(user=user)
        response = Response(UserSerializer(user).data, status=s.HTTP_200_OK)
        set_token_cookie(response, token.key)
        return response


class LogoutView(APIView):                           # needs a valid token (the default permission)
    def post(self, request):
        request.user.auth_token.delete()             # the token is gone, so it can never be used again
        response = Response(status=s.HTTP_204_NO_CONTENT)
        response.delete_cookie("token")
        return response


class MeView(APIView):                               # needs a valid token; request.user is the logged-in user
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request):
        request.user.delete()                        # their categories, words and token go with them (cascade)
        response = Response(status=s.HTTP_204_NO_CONTENT)
        response.delete_cookie("token")
        return response
