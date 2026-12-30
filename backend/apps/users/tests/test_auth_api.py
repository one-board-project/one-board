import pytest
from django.urls import reverse
from rest_framework.permissions import IsAuthenticated
from rest_framework.settings import api_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import User
from apps.users.serializers import PrivateUserSerializer, PublicUserSerializer

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")


def issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


@pytest.fixture
def tokens(user):
    return issue_tokens(user)


@pytest.fixture
def auth_client(tokens):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return client


def test_auth_endpoints_require_authentication():
    client = APIClient()

    assert client.get(reverse("auth-me")).status_code == 401
    assert client.post(reverse("auth-logout")).status_code == 401


def test_me_returns_only_the_signed_in_users_details(auth_client, user):
    response = auth_client.get(reverse("auth-me"))

    assert response.status_code == 200
    assert response.json() == {
        "id": user.id,
        "pseudonym": user.pseudonym,
        "full_name": "Ada Obi",
        "email": "ada@example.com",
        "email_verified": False,
    }


def test_invalid_access_token_is_rejected():
    response = APIClient().get(
        reverse("auth-me"),
        HTTP_AUTHORIZATION="Bearer not-a-real-token",
    )

    assert response.status_code == 401


def test_refresh_endpoint_rotates_and_blacklists_old_refresh_token(tokens):
    client = APIClient()

    response = client.post(
        reverse("auth-token-refresh"),
        {"refresh": tokens["refresh"]},
        format="json",
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access", "refresh"}
    assert body["refresh"] != tokens["refresh"]
    assert (
        client.get(
            reverse("auth-me"),
            HTTP_AUTHORIZATION=f"Bearer {body['access']}",
        ).status_code
        == 200
    )

    reused = client.post(
        reverse("auth-token-refresh"),
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert reused.status_code == 401


def test_logout_blacklists_refresh_token(auth_client, tokens):
    response = auth_client.post(
        reverse("auth-logout"),
        {"refresh": tokens["refresh"]},
        format="json",
    )

    assert response.status_code == 204
    reused = APIClient().post(
        reverse("auth-token-refresh"),
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert reused.status_code == 401


def test_logout_requires_refresh_token(auth_client):
    response = auth_client.post(reverse("auth-logout"), {}, format="json")

    assert response.status_code == 400
    assert "refresh" in response.json()


def test_logout_rejects_another_users_refresh_token(auth_client):
    other = User.objects.create_user("grace@example.com", "Grace Hopper", "correct-horse-9")
    other_tokens = issue_tokens(other)

    response = auth_client.post(
        reverse("auth-logout"),
        {"refresh": other_tokens["refresh"]},
        format="json",
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid or expired refresh token."}
    assert (
        APIClient()
        .post(
            reverse("auth-token-refresh"),
            {"refresh": other_tokens["refresh"]},
            format="json",
        )
        .status_code
        == 200
    )


def test_logout_rejects_invalid_refresh_token(auth_client):
    response = auth_client.post(
        reverse("auth-logout"),
        {"refresh": "not-a-token"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid or expired refresh token."}


def test_logout_rejects_reusing_a_revoked_refresh_token(auth_client, tokens):
    first = auth_client.post(
        reverse("auth-logout"),
        {"refresh": tokens["refresh"]},
        format="json",
    )
    second = auth_client.post(
        reverse("auth-logout"),
        {"refresh": tokens["refresh"]},
        format="json",
    )

    assert first.status_code == 204
    assert second.status_code == 400
    assert second.json() == {"detail": "Invalid or expired refresh token."}


def test_public_user_serializer_never_exposes_private_fields(user):
    data = PublicUserSerializer(user).data

    assert data == {"id": user.id, "pseudonym": user.pseudonym}
    assert "email" not in data
    assert "full_name" not in data


def test_user_serializers_cannot_change_pseudonym_or_email(user):
    original_pseudonym = user.pseudonym
    serializer = PrivateUserSerializer(
        user,
        data={"pseudonym": "ChangedName", "email": "someone-else@example.com"},
        partial=True,
    )
    assert serializer.is_valid()

    serializer.save()
    user.refresh_from_db()

    assert user.pseudonym == original_pseudonym
    assert user.email == "ada@example.com"


def test_global_auth_defaults_use_jwt_and_require_authentication():
    assert api_settings.DEFAULT_AUTHENTICATION_CLASSES == [JWTAuthentication]
    assert api_settings.DEFAULT_PERMISSION_CLASSES == [IsAuthenticated]
