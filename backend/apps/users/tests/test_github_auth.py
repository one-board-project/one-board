import pytest
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.users.models import SocialIdentity, User
from apps.users.providers.github import GitHubOAuthError, GitHubProfile

pytestmark = pytest.mark.django_db

REDIRECT_URI = "http://localhost:5173/auth/github/callback"
GITHUB_SETTINGS = {
    "GITHUB_CLIENT_ID": "test-github-client-id",
    "GITHUB_CLIENT_SECRET": "test-github-client-secret",
    "GITHUB_REDIRECT_URI": REDIRECT_URI,
}


def post_github(profile, monkeypatch, payload=None):
    calls = []

    def fake_fetch(code, redirect_uri):
        calls.append((code, redirect_uri))
        if isinstance(profile, Exception):
            raise profile
        return profile

    monkeypatch.setattr("apps.users.views.fetch_github_profile", fake_fetch)
    data = payload or {"code": "oauth-code", "redirect_uri": REDIRECT_URI}
    response = APIClient().post(reverse("auth-github"), data, format="json")
    return response, calls


@override_settings(**GITHUB_SETTINGS)
def test_github_signup_creates_user_identity_and_token(monkeypatch):
    profile = GitHubProfile("github-123", "ada@example.com", "Ada Lovelace")

    response, calls = post_github(profile, monkeypatch)

    assert response.status_code == 200
    assert calls == [("oauth-code", REDIRECT_URI)]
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
    assert user.has_usable_password() is False
    identity = SocialIdentity.objects.get(provider=SocialIdentity.Provider.GITHUB)
    assert (identity.user, identity.subject) == (user, "github-123")


@override_settings(**GITHUB_SETTINGS)
def test_github_access_token_authenticates_me_endpoint(monkeypatch):
    profile = GitHubProfile("github-123", "ada@example.com", "Ada Lovelace")
    register_response, _ = post_github(profile, monkeypatch)
    access = register_response.json()["access"]

    response = APIClient().get(
        reverse("auth-me"),
        HTTP_AUTHORIZATION=f"Bearer {access}",
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


@override_settings(**GITHUB_SETTINGS)
def test_github_login_reuses_existing_identity(monkeypatch):
    profile = GitHubProfile("github-123", "ada@example.com", "Ada Lovelace")

    first, _ = post_github(profile, monkeypatch)
    second, _ = post_github(profile, monkeypatch)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["user"]["id"] == second.json()["user"]["id"]
    assert User.objects.count() == 1
    assert SocialIdentity.objects.count() == 1


@override_settings(**GITHUB_SETTINGS)
def test_github_login_links_existing_email_account(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")
    original_pseudonym = user.pseudonym
    profile = GitHubProfile("github-123", "ada@example.com", "Ada Lovelace")

    response, _ = post_github(profile, monkeypatch)

    assert response.status_code == 200
    assert User.objects.count() == 1
    user.refresh_from_db()
    assert user.pseudonym == original_pseudonym
    assert not user.has_usable_password()
    assert user.email_verified_at is not None
    assert SocialIdentity.objects.filter(
        user=user,
        provider=SocialIdentity.Provider.GITHUB,
        subject="github-123",
    ).exists()


@override_settings(**GITHUB_SETTINGS)
def test_github_login_rejects_provider_error(monkeypatch):
    error = GitHubOAuthError("No verified primary email is available from GitHub.")

    response, _ = post_github(error, monkeypatch)

    assert response.status_code == 401
    assert response.json() == {"detail": "No verified primary email is available from GitHub."}
    assert not User.objects.exists()


@override_settings(GITHUB_CLIENT_ID="", GITHUB_CLIENT_SECRET="")
def test_github_login_returns_503_when_not_configured(monkeypatch):
    def fail_if_called(code, redirect_uri):
        raise AssertionError("Provider should not be called without credentials")

    monkeypatch.setattr("apps.users.views.fetch_github_profile", fail_if_called)

    response = APIClient().post(
        reverse("auth-github"),
        {"code": "oauth-code", "redirect_uri": REDIRECT_URI},
        format="json",
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "GitHub sign-in is not configured."}


@override_settings(**GITHUB_SETTINGS)
@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"code": "", "redirect_uri": REDIRECT_URI},
        {"code": "oauth-code", "redirect_uri": "not-a-url"},
        {"code": "oauth-code"},
        {"redirect_uri": REDIRECT_URI},
    ],
)
def test_github_login_validates_input(monkeypatch, payload):
    def fail_if_called(code, redirect_uri):
        raise AssertionError("Provider should not be called for invalid input")

    monkeypatch.setattr("apps.users.views.fetch_github_profile", fail_if_called)

    response = APIClient().post(reverse("auth-github"), payload, format="json")

    assert response.status_code == 400


@override_settings(**GITHUB_SETTINGS)
def test_github_login_rejects_inactive_user(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")
    user.is_active = False
    user.save()
    SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GITHUB,
        subject="github-123",
    )
    profile = GitHubProfile("github-123", "ada@example.com", "Ada Lovelace")

    response, _ = post_github(profile, monkeypatch)

    assert response.status_code == 401
    assert response.json() == {"detail": "This account is inactive."}
    assert not OutstandingToken.objects.exists()


@override_settings(**GITHUB_SETTINGS)
def test_github_login_does_not_link_inactive_email_account(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")
    user.is_active = False
    user.save()
    profile = GitHubProfile("github-123", "ada@example.com", "Ada Lovelace")

    response, _ = post_github(profile, monkeypatch)

    assert response.status_code == 401
    assert response.json() == {"detail": "This account is inactive."}
    assert not SocialIdentity.objects.exists()


@override_settings(**GITHUB_SETTINGS)
def test_github_login_rejects_conflicting_github_identity(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada Obi", "correct-horse-9")
    SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GITHUB,
        subject="old-github-subject",
    )
    profile = GitHubProfile("new-github-subject", "ada@example.com", "Ada Lovelace")

    response, _ = post_github(profile, monkeypatch)

    assert response.status_code == 409
    assert response.json() == {
        "detail": "This account is already linked to a different sign-in method."
    }
    assert SocialIdentity.objects.count() == 1
    assert not OutstandingToken.objects.exists()


@override_settings(
    GITHUB_CLIENT_ID="test-github-client-id",
    GITHUB_CLIENT_SECRET="test-github-client-secret",
    GITHUB_REDIRECT_URI="",
)
def test_github_login_returns_503_when_redirect_uri_not_configured(monkeypatch):
    def fail_if_called(code, redirect_uri):
        raise AssertionError("Provider should not be called without a redirect allowlist")

    monkeypatch.setattr("apps.users.views.fetch_github_profile", fail_if_called)

    response = APIClient().post(
        reverse("auth-github"),
        {"code": "oauth-code", "redirect_uri": REDIRECT_URI},
        format="json",
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "GitHub sign-in is not configured."}
