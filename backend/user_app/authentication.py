from rest_framework.authentication import TokenAuthentication


class CookieTokenAuthentication(TokenAuthentication):
    def authenticate(self, request):
        auth_token = request.COOKIES.get("token")
        if not auth_token:
            return None                      # no cookie: let the next authentication class try
        return self.authenticate_credentials(auth_token)