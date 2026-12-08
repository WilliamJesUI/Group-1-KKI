from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Profile
from accounts.serializers import (
    DeleteAccountSerializer,
    LoginSerializer,
    ProfileSerializer,
    RegisterSerializer,
)


class AccountsAPIView(APIView):
    # API clients authenticate with: Authorization: Token <key>
    authentication_classes = [TokenAuthentication]


def own_profile(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def auth_response(user, request, status_code=status.HTTP_200_OK):
    token, _ = Token.objects.get_or_create(user=user)
    profile = ProfileSerializer(own_profile(user), context={"request": request}).data
    # This response is sent after successful registration/login, so the caller is the account owner.
    profile["email"] = user.email
    return Response({"token": token.key, "user": profile}, status=status_code)


class RegisterAPIView(AccountsAPIView):
    """POST /api/register/ creates an account and returns its API token."""

    permission_classes = [AllowAny]

    def post(self, request):
        if request.user.is_authenticated:
            return Response({"detail": "You are already authenticated."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return auth_response(user, request, status.HTTP_201_CREATED)


class LoginAPIView(AccountsAPIView):
    """POST /api/login/ with username and password; returns a token."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        return auth_response(serializer.validated_data["user"], request)


class LogoutAPIView(AccountsAPIView):
    """POST /api/logout/ revokes the token used for this request."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyProfileAPIView(AccountsAPIView):
    """
    GET    /api/profile/  my profile
    PATCH  /api/profile/  update selected fields
    PUT    /api/profile/  replace profile fields
    DELETE /api/profile/  delete account (send password and confirm=true)
    """

    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        return Response(ProfileSerializer(own_profile(request.user), context={"request": request}).data)

    def _update(self, request, partial):
        profile = own_profile(request.user)
        serializer = ProfileSerializer(profile, data=request.data, partial=partial, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        profile = own_profile(request.user)
        return Response(ProfileSerializer(profile, context={"request": request}).data)

    def patch(self, request):
        return self._update(request, partial=True)

    def put(self, request):
        return self._update(request, partial=False)

    def delete(self, request):
        serializer = DeleteAccountSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        # The user's token is removed automatically when the user is deleted.
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PublicProfileAPIView(AccountsAPIView):
    """GET /api/profile/<username>/ is public; only the owner receives their email."""

    permission_classes = [AllowAny]

    def get(self, request, username):
        user = get_object_or_404(User, username=username)
        return Response(ProfileSerializer(own_profile(user), context={"request": request}).data)
