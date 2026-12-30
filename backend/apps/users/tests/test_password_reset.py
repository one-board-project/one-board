import re
from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.users.models import OneTimeToken, User
from apps.users.one_time_tokens import issue_one_time_token

pytestmark = pytest.mark.django_db

PASSWORD = "correct-horse-9"
NEW_PASSWORD = "another-strong-pass-42"
TOKEN_RE = re.compile(r"[?&]token=([A-Za-z0-9_\-]+)")
FORGOT_MESSAGE = "If an account exists for that email, a password reset link has been sent."


def request_reset(email="ada@example.com"):
    return APIClient().post(
        reverse("auth-password-forgot"),
        {"email": email},
        format="json",
    )


def token_from_email(message):
    match = TOKEN_RE.search(message.body)
    assert match, message.body
    return match.group(1)


def test_forgot_password_sends_email_for_active_account():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)

    response = request_reset("ADA@Example.com")

    assert response.status_code == 200
    assert response.json() == {"detail": FORGOT_MESSAGE}
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["ada@example.com"]
    assert "http://localhost:5173/auth/reset-password?token=" in message.body
    raw_token = token_from_email(message)
    token = OneTimeToken.objects.get(purpose=OneTimeToken.Purpose.RESET_PASSWORD)
    assert token.token_hash != raw_token
    assert token.used_at is None
    assert token.expires_at > timezone.now()


def test_forgot_password_is_generic_for_unknown_and_inactive_accounts():
    inactive = User.objects.create_user("inactive@example.com", "Inactive", PASSWORD)
    inactive.is_active = False
    inactive.save()
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    existing_response = request_reset("ada@example.com")
    mail.outbox.clear()
    unknown_response = request_reset("nobody@example.com")
    inactive_response = request_reset("inactive@example.com")

    assert existing_response.status_code == 200
    assert existing_response.json() == {"detail": FORGOT_MESSAGE}
    assert unknown_response.status_code == 200
    assert unknown_response.json() == {"detail": FORGOT_MESSAGE}
    assert inactive_response.status_code == 200
    assert inactive_response.json() == {"detail": FORGOT_MESSAGE}
    assert len(mail.outbox) == 0


def test_password_reset_updates_password_verifies_email_and_revokes_sessions():
    user = User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    login = APIClient().post(
        reverse("auth-login"),
        {"email": "ada@example.com", "password": PASSWORD},
        format="json",
    )
    old_refresh = login.json()["refresh"]
    request_reset()
    raw_token = token_from_email(mail.outbox[0])

    response = APIClient().post(
        reverse("auth-password-reset"),
        {"token": raw_token, "password": NEW_PASSWORD},
        format="json",
    )

    assert response.status_code == 204
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)
    assert not user.check_password(PASSWORD)
    assert user.email_verified_at is not None
    token = OneTimeToken.objects.get(purpose=OneTimeToken.Purpose.RESET_PASSWORD)
    assert token.used_at is not None

    old_login = APIClient().post(
        reverse("auth-login"),
        {"email": "ada@example.com", "password": PASSWORD},
        format="json",
    )
    assert old_login.status_code == 401
    new_login = APIClient().post(
        reverse("auth-login"),
        {"email": "ada@example.com", "password": NEW_PASSWORD},
        format="json",
    )
    assert new_login.status_code == 200

    old_refresh_attempt = APIClient().post(
        reverse("auth-token-refresh"),
        {"refresh": old_refresh},
        format="json",
    )
    assert old_refresh_attempt.status_code == 401

    assert len(mail.outbox) == 2
    assert "password was changed" in mail.outbox[1].subject.lower()


def test_password_reset_token_is_single_use():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    request_reset()
    raw_token = token_from_email(mail.outbox[0])
    first = APIClient().post(
        reverse("auth-password-reset"),
        {"token": raw_token, "password": NEW_PASSWORD},
        format="json",
    )
    second = APIClient().post(
        reverse("auth-password-reset"),
        {"token": raw_token, "password": "third-strong-pass-77"},
        format="json",
    )

    assert first.status_code == 204
    assert second.status_code == 400
    assert second.json() == {"detail": "Invalid or expired password reset token."}


def test_password_reset_rejects_expired_token():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    request_reset()
    raw_token = token_from_email(mail.outbox[0])
    OneTimeToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))

    response = APIClient().post(
        reverse("auth-password-reset"),
        {"token": raw_token, "password": NEW_PASSWORD},
        format="json",
    )

    assert response.status_code == 400
    assert User.objects.get(email="ada@example.com").check_password(PASSWORD)


def test_password_reset_rejects_weak_password_without_consuming_token():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    request_reset()
    raw_token = token_from_email(mail.outbox[0])

    weak = APIClient().post(
        reverse("auth-password-reset"),
        {"token": raw_token, "password": "tiny"},
        format="json",
    )
    assert weak.status_code == 400
    assert "password" in weak.json()
    assert OneTimeToken.objects.get(purpose=OneTimeToken.Purpose.RESET_PASSWORD).used_at is None

    strong = APIClient().post(
        reverse("auth-password-reset"),
        {"token": raw_token, "password": NEW_PASSWORD},
        format="json",
    )
    assert strong.status_code == 204


def test_password_reset_rejects_verification_token():
    user = User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    verify_token = issue_one_time_token(user, OneTimeToken.Purpose.VERIFY_EMAIL)

    response = APIClient().post(
        reverse("auth-password-reset"),
        {"token": verify_token, "password": NEW_PASSWORD},
        format="json",
    )

    assert response.status_code == 400
    assert "reset" in response.json()["detail"].lower()


def test_forgot_password_is_rate_limited_per_email_and_ip():
    User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    client = APIClient()

    for _ in range(5):
        response = client.post(
            reverse("auth-password-forgot"),
            {"email": "ada@example.com"},
            format="json",
        )
        assert response.status_code == 200

    blocked = client.post(
        reverse("auth-password-forgot"),
        {"email": "ada@example.com"},
        format="json",
    )

    assert blocked.status_code == 429
