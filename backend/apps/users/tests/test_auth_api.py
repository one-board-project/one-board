import pytest
from django.urls import reverse
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.permissions import IsAuthenticated
from rest_framework.settings import api_settings
from rest_framework.test import APIClient

from apps.users.models import User
from apps.users.serializers import PrivateUserSerializer, PublicUserSerializer
from apps.users.tokens import issue_token, revoke_token

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {issue_token(user)}")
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
    }


def test_invalid_token_is_rejected():
    response = APIClient().get(reverse("auth-me"), HTTP_AUTHORIZATION="Token not-a-real-token")

    assert response.status_code == 401


def test_logout_revokes_the_token(auth_client, user):
    token = Token.objects.get(user=user)

    response = auth_client.post(reverse("auth-logout"))

    assert response.status_code == 204
    assert not Token.objects.filter(user=user).exists()
    response = APIClient().get(reverse("auth-me"), HTTP_AUTHORIZATION=f"Token {token.key}")
    assert response.status_code == 401


def test_issue_token_is_stable_and_revoke_token_deletes_it(user):
    first = issue_token(user)
    second = issue_token(user)

    assert first == second
    revoke_token(user)
    assert not Token.objects.filter(user=user).exists()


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


def test_global_auth_defaults_use_tokens_and_require_authentication():
    assert api_settings.DEFAULT_AUTHENTICATION_CLASSES == [TokenAuthentication]
    assert api_settings.DEFAULT_PERMISSION_CLASSES == [IsAuthenticated]
