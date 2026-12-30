import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.users.models import SocialIdentity, User
from apps.users.providers.google import (
    GoogleOAuthError,
    GoogleOAuthNotConfigured,
    GoogleProfile,
)

pytestmark = pytest.mark.django_db


def post_google(profile, monkeypatch, token="valid-id-token"):
    monkeypatch.setattr(
        "apps.users.views.verify_google_id_token",
        lambda value: profile,
    )
    return APIClient().post(
        reverse("auth-google"),
        {"id_token": token},
        format="json",
    )


def test_google_signup_creates_user_identity_and_token(monkeypatch):
    profile = GoogleProfile("google-123", "ada@example.com", "Ada Lovelace")

    response = post_google(profile, monkeypatch)

    assert response.status_code == 200
    body = response.json()
    user = User.objects.get(email="ada@example.com")
    assert body["user"] == {
        "id": user.id,
        "pseudonym": user.pseudonym,
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "email_verified": True,
    }
    assert body["access"] and body["refresh"]
    assert "password" not in body["user"]
    assert user.check_password("anything") is False
    assert user.has_usable_password() is False
    identity = SocialIdentity.objects.get(provider=SocialIdentity.Provider.GOOGLE)
    assert (identity.user, identity.subject) == (user, "google-123")


def test_google_access_token_authenticates_me_endpoint(monkeypatch):
    profile = GoogleProfile("google-123", "ada@example.com", "Ada Lovelace")
    register_response = post_google(profile, monkeypatch)
    access = register_response.json()["access"]

    response = APIClient().get(
        reverse("auth-me"),
        HTTP_AUTHORIZATION=f"Bearer {access}",
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


def test_google_login_reuses_existing_identity(monkeypatch):
    profile = GoogleProfile("google-123", "ada@example.com", "Ada Lovelace")

    first = post_google(profile, monkeypatch)
    second = post_google(profile, monkeypatch)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["user"]["id"] == second.json()["user"]["id"]
    assert User.objects.count() == 1
    assert SocialIdentity.objects.count() == 1


def test_google_login_links_existing_email_account(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")
    original_pseudonym = user.pseudonym
    profile = GoogleProfile("google-123", "ADA@Example.com", "Ada Lovelace")

    response = post_google(profile, monkeypatch)

    assert response.status_code == 200
    assert User.objects.count() == 1
    user.refresh_from_db()
    assert user.pseudonym == original_pseudonym
    assert not user.has_usable_password()
    assert user.email_verified_at is not None
    assert SocialIdentity.objects.filter(
        user=user,
        provider=SocialIdentity.Provider.GOOGLE,
        subject="google-123",
    ).exists()


def test_google_signup_marks_email_verified(monkeypatch):
    profile = GoogleProfile("google-123", "ada@example.com", "Ada Lovelace")

    post_google(profile, monkeypatch)

    user = User.objects.get(email="ada@example.com")
    assert user.email_verified_at is not None


def test_google_login_rejects_invalid_token(monkeypatch):
    def fail(value):
        raise GoogleOAuthError("Google ID token is invalid.")

    monkeypatch.setattr("apps.users.views.verify_google_id_token", fail)

    response = APIClient().post(
        reverse("auth-google"),
        {"id_token": "bad"},
        format="json",
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Google ID token is invalid."}
    assert not User.objects.exists()


def test_google_login_returns_503_when_not_configured(monkeypatch):
    def fail(value):
        raise GoogleOAuthNotConfigured("Google OAuth client ID is not configured.")

    monkeypatch.setattr("apps.users.views.verify_google_id_token", fail)

    response = APIClient().post(
        reverse("auth-google"),
        {"id_token": "token"},
        format="json",
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Google sign-in is not configured."}


def test_google_login_requires_id_token():
    response = APIClient().post(reverse("auth-google"), {}, format="json")

    assert response.status_code == 400
    assert "id_token" in response.json()


def test_google_login_rejects_inactive_user(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")
    user.is_active = False
    user.save()
    SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GOOGLE,
        subject="google-123",
    )
    profile = GoogleProfile("google-123", "ada@example.com", "Ada Lovelace")

    response = post_google(profile, monkeypatch)

    assert response.status_code == 401
    assert response.json() == {"detail": "This account is inactive."}
    assert not OutstandingToken.objects.exists()


def test_google_login_rejects_conflicting_google_identity(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")
    SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GOOGLE,
        subject="old-google-subject",
    )
    profile = GoogleProfile("new-google-subject", "ada@example.com", "Ada Lovelace")

    response = post_google(profile, monkeypatch)

    assert response.status_code == 409
    assert response.json() == {
        "detail": "This account is already linked to a different sign-in method."
    }
    assert SocialIdentity.objects.count() == 1
    assert not OutstandingToken.objects.exists()
