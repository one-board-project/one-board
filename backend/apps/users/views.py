from django.conf import settings
from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import SocialIdentity, User
from .providers.github import GitHubOAuthError, fetch_github_profile
from .providers.google import GoogleOAuthError, GoogleOAuthNotConfigured, verify_google_id_token
from .serializers import (
    GitHubAuthSerializer,
    GoogleAuthSerializer,
    LoginSerializer,
    LogoutSerializer,
    PrivateUserSerializer,
    RegisterSerializer,
)
from .social_auth import SocialAccountInactive, SocialAuthError, get_or_create_social_user
from .tokens import InvalidRefreshToken, issue_tokens, revoke_refresh_token

INVALID_CREDENTIALS = "Email or password is incorrect."


def _auth_response(user, status_code=status.HTTP_200_OK):
    return Response(
        {
            **issue_tokens(user),
            "user": PrivateUserSerializer(user).data,
        },
        status=status_code,
    )


@api_view(["GET"])
def me(request):
    return Response(PrivateUserSerializer(request.user).data)


@api_view(["POST"])
def logout(request):
    serializer = LogoutSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        revoke_refresh_token(
            serializer.validated_data["refresh"],
            user_id=request.user.id,
        )
    except InvalidRefreshToken as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    if User.objects.filter(email=data["email"]).exists():
        return Response(
            {"email": ["An account with this email already exists."]},
            status=status.HTTP_409_CONFLICT,
        )

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                email=data["email"],
                full_name=data["full_name"],
                password=data["password"],
            )
    except IntegrityError:
        return Response(
            {"email": ["An account with this email already exists."]},
            status=status.HTTP_409_CONFLICT,
        )
    return _auth_response(user, status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    user = authenticate(request=request, email=data["email"], password=data["password"])
    if user is None:
        return Response({"detail": INVALID_CREDENTIALS}, status=status.HTTP_401_UNAUTHORIZED)
    return _auth_response(user)


@api_view(["POST"])
@permission_classes([AllowAny])
def google_auth(request):
    serializer = GoogleAuthSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        profile = verify_google_id_token(serializer.validated_data["id_token"])
    except GoogleOAuthNotConfigured:
        return Response(
            {"detail": "Google sign-in is not configured."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except GoogleOAuthError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        user = get_or_create_social_user(
            provider=SocialIdentity.Provider.GOOGLE,
            subject=profile.subject,
            email=profile.email,
            full_name=profile.full_name,
        )
    except SocialAccountInactive as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)
    except SocialAuthError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

    return _auth_response(user)


def _github_configured() -> bool:
    client_id = str(getattr(settings, "GITHUB_CLIENT_ID", "") or "").strip()
    client_secret = str(getattr(settings, "GITHUB_CLIENT_SECRET", "") or "").strip()
    return bool(client_id and client_secret)


@api_view(["POST"])
@permission_classes([AllowAny])
def github_auth(request):
    serializer = GitHubAuthSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    if not _github_configured():
        return Response(
            {"detail": "GitHub sign-in is not configured."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    data = serializer.validated_data
    try:
        profile = fetch_github_profile(data["code"], data["redirect_uri"])
    except GitHubOAuthError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        user = get_or_create_social_user(
            provider=SocialIdentity.Provider.GITHUB,
            subject=profile.subject,
            email=profile.email,
            full_name=profile.full_name,
        )
    except SocialAccountInactive as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)
    except SocialAuthError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

    return _auth_response(user)
