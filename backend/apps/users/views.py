import hashlib

from django.conf import settings
from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
    throttle_scope,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import SocialIdentity, User
from .providers.github import GitHubOAuthError, fetch_github_profile
from .providers.google import GoogleOAuthError, GoogleOAuthNotConfigured, verify_google_id_token
from .serializers import (
    GitHubAuthSerializer,
    GoogleAuthSerializer,
    LoginSerializer,
    LogoutSerializer,
    PrivateUserSerializer,
    RefreshSerializer,
    RegisterSerializer,
)
from .social_auth import SocialAccountInactive, SocialAuthError, get_or_create_social_user

INVALID_CREDENTIALS = "Email or password is incorrect."


class LoginEmailRateThrottle(SimpleRateThrottle):
    """Limit failed-prone login attempts per email address and client IP.

    Keying on both keeps brute-force protection for one account while avoiding
    blocking every student sharing a single campus NAT address.
    """

    scope = "login_email"

    def get_cache_key(self, request, view):
        data = request.data
        email = data.get("email") if hasattr(data, "get") else None
        if not isinstance(email, str) or not email.strip():
            return None
        ident = self.get_ident(request)
        digest = hashlib.sha256(f"{User.clean_email(email)}:{ident}".encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}


def _auth_response(user, status_code=status.HTTP_200_OK):
    refresh = RefreshToken.for_user(user)
    return Response(
        {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": PrivateUserSerializer(user).data,
        },
        status=status_code,
    )


@api_view(["GET"])
def me(request):
    return Response(PrivateUserSerializer(request.user).data)


@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
@throttle_scope("logout")
def logout(request):
    serializer = LogoutSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    invalid = Response(
        {"detail": "Invalid or expired refresh token."},
        status=status.HTTP_400_BAD_REQUEST,
    )
    try:
        refresh = RefreshToken(serializer.validated_data["refresh"])
    except TokenError:
        return invalid
    if str(refresh.get("user_id")) != str(request.user.id):
        return invalid
    refresh.blacklist()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([ScopedRateThrottle])
@throttle_scope("refresh")
def token_refresh(request):
    serializer = RefreshSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    invalid = Response(
        {"detail": "Invalid or expired refresh token."},
        status=status.HTTP_401_UNAUTHORIZED,
    )
    try:
        refresh = RefreshToken(serializer.validated_data["refresh"])
    except TokenError:
        return invalid

    jti = refresh.get(api_settings.JTI_CLAIM)
    user_id = refresh.get(api_settings.USER_ID_CLAIM)
    # Lock the outstanding token row so two concurrent refreshes with the same
    # token cannot both succeed before the old token is blacklisted.
    with transaction.atomic():
        outstanding = OutstandingToken.objects.select_for_update().filter(jti=jti).first()
        if outstanding is not None and BlacklistedToken.objects.filter(token=outstanding).exists():
            return invalid
        try:
            user = User.objects.get(pk=user_id)
        except (User.DoesNotExist, ValueError, TypeError):
            return invalid
        if not user.is_active:
            return invalid

        refresh.blacklist()
        refresh.set_jti()
        refresh.set_exp()
        refresh.set_iat()
        refresh.outstand()

    return Response({"access": str(refresh.access_token), "refresh": str(refresh)})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([ScopedRateThrottle])
@throttle_scope("register")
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
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([ScopedRateThrottle, LoginEmailRateThrottle])
@throttle_scope("login")
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    user = authenticate(request=request, email=data["email"], password=data["password"])
    if user is None:
        return Response({"detail": INVALID_CREDENTIALS}, status=status.HTTP_401_UNAUTHORIZED)
    return _auth_response(user)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([ScopedRateThrottle])
@throttle_scope("oauth")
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
    redirect_uri = str(getattr(settings, "GITHUB_REDIRECT_URI", "") or "").strip()
    return bool(client_id and client_secret and redirect_uri)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([ScopedRateThrottle])
@throttle_scope("oauth")
def github_auth(request):
    serializer = GitHubAuthSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    if not _github_configured():
        return Response(
            {"detail": "GitHub sign-in is not configured."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    data = serializer.validated_data
    allowed_redirect = str(getattr(settings, "GITHUB_REDIRECT_URI", "") or "").strip()
    if data["redirect_uri"] != allowed_redirect:
        return Response(
            {"redirect_uri": ["This redirect URI is not allowed."]},
            status=status.HTTP_400_BAD_REQUEST,
        )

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
