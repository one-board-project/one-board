from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .emails import (
    send_password_changed_email,
    send_password_reset_email,
    send_verification_email,
)
from .models import OneTimeToken, SocialIdentity, User
from .one_time_tokens import (
    find_valid_token,
    issue_one_time_token,
    reset_password_with_token,
    verify_email_with_token,
)
from .providers.google import GoogleOAuthError, GoogleOAuthNotConfigured, verify_google_id_token
from .serializers import (
    EmailVerifySerializer,
    GoogleAuthSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordForgotSerializer,
    PasswordResetSerializer,
    PrivateUserSerializer,
    RegisterSerializer,
)
from .social_auth import SocialAccountInactive, SocialAuthError, get_or_create_social_user

INVALID_CREDENTIALS = "Email or password is incorrect."
FORGOT_PASSWORD_RESPONSE = (
    "If an account exists for that email, a password reset link has been sent."
)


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


def _issue_email_verification(user: User):
    raw_token = issue_one_time_token(user, OneTimeToken.Purpose.VERIFY_EMAIL)
    send_verification_email(user, raw_token)
    return raw_token


@api_view(["GET"])
def me(request):
    return Response(PrivateUserSerializer(request.user).data)


@api_view(["POST"])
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
            verification_token = issue_one_time_token(
                user,
                OneTimeToken.Purpose.VERIFY_EMAIL,
            )
    except IntegrityError:
        return Response(
            {"email": ["An account with this email already exists."]},
            status=status.HTTP_409_CONFLICT,
        )
    send_verification_email(user, verification_token)
    return _auth_response(user, status.HTTP_201_CREATED)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def verify_email(request):
    serializer = EmailVerifySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    if verify_email_with_token(serializer.validated_data["token"]) is None:
        return Response(
            {"detail": "Invalid or expired verification token."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def resend_verification_email(request):
    if request.user.email_verified_at is None:
        _issue_email_verification(request.user)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def password_forgot(request):
    serializer = PasswordForgotSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = User.objects.filter(
        email=serializer.validated_data["email"],
        is_active=True,
    ).first()
    if user is not None:
        raw_token = issue_one_time_token(user, OneTimeToken.Purpose.RESET_PASSWORD)
        send_password_reset_email(user, raw_token)
    return Response({"detail": FORGOT_PASSWORD_RESPONSE})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def password_reset(request):
    serializer = PasswordResetSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    token = find_valid_token(data["token"], OneTimeToken.Purpose.RESET_PASSWORD)
    if token is None:
        return Response(
            {"detail": "Invalid or expired password reset token."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        validate_password(data["password"], user=token.user)
    except DjangoValidationError as exc:
        return Response({"password": list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

    user = reset_password_with_token(data["token"], data["password"])
    if user is None:
        return Response(
            {"detail": "Invalid or expired password reset token."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    send_password_changed_email(user)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authentication_classes([])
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
@authentication_classes([])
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
