from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import User
from .serializers import LoginSerializer, PrivateUserSerializer, RegisterSerializer
from .tokens import issue_token, revoke_token

INVALID_CREDENTIALS = "Email or password is incorrect."


def _token_response(user, status_code=status.HTTP_200_OK):
    return Response(
        {
            "token": issue_token(user),
            "user": PrivateUserSerializer(user).data,
        },
        status=status_code,
    )


@api_view(["GET"])
def me(request):
    return Response(PrivateUserSerializer(request.user).data)


@api_view(["POST"])
def logout(request):
    revoke_token(request.user)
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
    return _token_response(user, status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    user = authenticate(request=request, email=data["email"], password=data["password"])
    if user is None:
        return Response({"detail": INVALID_CREDENTIALS}, status=status.HTTP_401_UNAUTHORIZED)
    return _token_response(user)
