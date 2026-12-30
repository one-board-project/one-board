import pytest
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users import social_auth
from apps.users.models import SocialIdentity, User
from apps.users.providers.google import GoogleProfile
from apps.users.social_auth import SocialAuthError, get_or_create_social_user

pytestmark = pytest.mark.django_db

PASSWORD = "correct-horse-9"
GITHUB_SETTINGS = {
    "GITHUB_CLIENT_ID": "test-github-client-id",
    "GITHUB_CLIENT_SECRET": "test-github-client-secret",
    "GITHUB_REDIRECT_URI": "http://localhost:5173/auth/github/callback",
}


def issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def test_social_link_strips_unverified_password_and_refresh_tokens(monkeypatch):
    User.objects.create_user("victim@example.com", "Victim", PASSWORD)
    attacker_tokens = (
        APIClient()
        .post(
            reverse("auth-login"),
            {"email": "victim@example.com", "password": PASSWORD},
            format="json",
        )
        .json()
    )
    monkeypatch.setattr(
        "apps.users.views.verify_google_id_token",
        lambda value: GoogleProfile("google-victim", "victim@example.com", "Victim"),
    )

    response = APIClient().post(
        reverse("auth-google"),
        {"id_token": "valid-id-token"},
        format="json",
    )

    assert response.status_code == 200
    user = User.objects.get(email="victim@example.com")
    assert not user.has_usable_password()
    assert user.email_verified_at is not None

    password_login = APIClient().post(
        reverse("auth-login"),
        {"email": "victim@example.com", "password": PASSWORD},
        format="json",
    )
    assert password_login.status_code == 401

    refresh = APIClient().post(
        reverse("auth-token-refresh"),
        {"refresh": attacker_tokens["refresh"]},
        format="json",
    )
    assert refresh.status_code == 401


def test_social_link_does_not_log_out_existing_social_only_accounts(monkeypatch):
    user = User.objects.create_user("ada@example.com", "Ada", email_verified_at=None)
    tokens = issue_tokens(user)
    profile = GoogleProfile("google-123", "ada@example.com", "Ada")
    monkeypatch.setattr("apps.users.views.verify_google_id_token", lambda value: profile)

    response = APIClient().post(
        reverse("auth-google"),
        {"id_token": "token"},
        format="json",
    )

    assert response.status_code == 200
    refresh = APIClient().post(
        reverse("auth-token-refresh"),
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert refresh.status_code == 200


def test_social_linking_retries_after_a_concurrent_integrity_error(monkeypatch):
    real_resolve = social_auth._resolve_social_user
    calls = {"count": 0}

    def flaky_resolve(**kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            raise IntegrityError("duplicate key")
        return real_resolve(**kwargs)

    monkeypatch.setattr(social_auth, "_resolve_social_user", flaky_resolve)

    user = get_or_create_social_user(
        provider=SocialIdentity.Provider.GOOGLE,
        subject="google-123",
        email="ada@example.com",
        full_name="Ada",
    )

    assert calls["count"] == 2
    assert SocialIdentity.objects.filter(user=user, subject="google-123").exists()


def test_social_linking_turns_persistent_integrity_error_into_auth_error(monkeypatch):
    def always_conflict(**kwargs):
        raise IntegrityError("duplicate key")

    monkeypatch.setattr(social_auth, "_resolve_social_user", always_conflict)

    with pytest.raises(SocialAuthError, match="already linked"):
        get_or_create_social_user(
            provider=SocialIdentity.Provider.GOOGLE,
            subject="google-123",
            email="ada@example.com",
            full_name="Ada",
        )


def test_login_is_rate_limited():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    client = APIClient()
    payload = {"email": "ada@example.com", "password": "wrong-password-1"}

    for _ in range(5):
        assert client.post(reverse("auth-login"), payload, format="json").status_code == 401

    blocked = client.post(reverse("auth-login"), payload, format="json")

    assert blocked.status_code == 429


def test_register_is_rate_limited():
    client = APIClient()

    for _ in range(10):
        response = client.post(reverse("auth-register"), {}, format="json")
        assert response.status_code == 400

    assert client.post(reverse("auth-register"), {}, format="json").status_code == 429


def test_refresh_is_rate_limited():
    client = APIClient()

    for _ in range(30):
        response = client.post(reverse("auth-token-refresh"), {"refresh": "bad"}, format="json")
        assert response.status_code == 401

    assert (
        client.post(reverse("auth-token-refresh"), {"refresh": "bad"}, format="json").status_code
        == 429
    )


def test_public_login_ignores_stale_authorization_header():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)

    response = APIClient().post(
        reverse("auth-login"),
        {"email": "ada@example.com", "password": PASSWORD},
        format="json",
        HTTP_AUTHORIZATION="Bearer expired-or-garbage",
    )

    assert response.status_code == 200


def test_refresh_for_deleted_user_returns_401():
    user = User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    tokens = issue_tokens(user)
    user.delete()

    response = APIClient().post(
        reverse("auth-token-refresh"),
        {"refresh": tokens["refresh"]},
        format="json",
    )

    assert response.status_code == 401


def test_refresh_for_inactive_user_returns_401():
    user = User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    tokens = issue_tokens(user)
    user.is_active = False
    user.save()

    response = APIClient().post(
        reverse("auth-token-refresh"),
        {"refresh": tokens["refresh"]},
        format="json",
    )

    assert response.status_code == 401


def test_database_rejects_case_insensitive_duplicate_email():
    User.objects.create_user("ada@example.com", "Ada")
    other = User.objects.create_user("grace@example.com", "Grace")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.filter(pk=other.pk).update(email="ADA@EXAMPLE.COM")


@override_settings(**GITHUB_SETTINGS)
def test_github_rejects_redirect_uri_not_in_allowlist(monkeypatch):
    def fail_if_called(code, redirect_uri):
        raise AssertionError("Provider should not be called for a disallowed redirect URI")

    monkeypatch.setattr("apps.users.views.fetch_github_profile", fail_if_called)

    response = APIClient().post(
        reverse("auth-github"),
        {"code": "oauth-code", "redirect_uri": "https://evil.example/callback"},
        format="json",
    )

    assert response.status_code == 400
    assert "redirect_uri" in response.json()


def test_login_rate_limit_cannot_be_bypassed_with_spoofed_forwarded_for():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    client = APIClient()
    payload = {"email": "ada@example.com", "password": "wrong-password-1"}

    for index in range(5):
        response = client.post(
            reverse("auth-login"),
            payload,
            format="json",
            HTTP_X_FORWARDED_FOR=f"10.0.0.{index}, 127.0.0.1",
        )
        assert response.status_code == 401

    blocked = client.post(
        reverse("auth-login"),
        payload,
        format="json",
        HTTP_X_FORWARDED_FOR="10.0.0.99, 127.0.0.1",
    )

    assert blocked.status_code == 429


def test_login_limit_does_not_block_different_emails_on_shared_ip():
    client = APIClient()

    for index in range(6):
        response = client.post(
            reverse("auth-login"),
            {"email": f"student{index}@example.com", "password": "wrong-password-1"},
            format="json",
        )
        assert response.status_code == 401
