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
TOKEN_RE = re.compile(r"[?&]token=([A-Za-z0-9_\-]+)")


def register(client=None, email="ada@example.com"):
    client = client or APIClient()
    return client.post(
        reverse("auth-register"),
        {"full_name": "Ada Obi", "email": email, "password": PASSWORD},
        format="json",
    )


def token_from_email(message):
    match = TOKEN_RE.search(message.body)
    assert match, message.body
    return match.group(1)


def test_register_sends_verification_email_with_hashed_token():
    response = register()

    assert response.status_code == 201
    assert response.json()["user"]["email_verified"] is False
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["ada@example.com"]
    assert "http://localhost:5173/auth/verify-email?token=" in message.body
    raw_token = token_from_email(message)

    token = OneTimeToken.objects.get(purpose=OneTimeToken.Purpose.VERIFY_EMAIL)
    assert token.token_hash != raw_token
    assert len(token.token_hash) == 64
    assert token.used_at is None
    assert token.expires_at > timezone.now()


def test_verify_email_consumes_token_and_marks_email_verified():
    response = register()
    raw_token = token_from_email(mail.outbox[0])

    verify = APIClient().post(
        reverse("auth-email-verify"),
        {"token": raw_token},
        format="json",
    )

    assert verify.status_code == 204
    user = User.objects.get(email="ada@example.com")
    assert user.email_verified_at is not None
    token = OneTimeToken.objects.get(purpose=OneTimeToken.Purpose.VERIFY_EMAIL)
    assert token.used_at is not None

    me = APIClient().get(
        reverse("auth-me"),
        HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}",
    )
    assert me.status_code == 200
    assert me.json()["email_verified"] is True

    reused = APIClient().post(
        reverse("auth-email-verify"),
        {"token": raw_token},
        format="json",
    )
    assert reused.status_code == 400
    assert reused.json() == {"detail": "Invalid or expired verification token."}


def test_verify_email_rejects_expired_token():
    register()
    raw_token = token_from_email(mail.outbox[0])
    OneTimeToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))

    response = APIClient().post(
        reverse("auth-email-verify"),
        {"token": raw_token},
        format="json",
    )

    assert response.status_code == 400
    assert User.objects.get(email="ada@example.com").email_verified_at is None


def test_verify_email_rejects_reset_token_and_garbage():
    user = User.objects.create_user("ada@example.com", "Ada", PASSWORD)
    reset_token = issue_one_time_token(user, OneTimeToken.Purpose.RESET_PASSWORD)

    for token in (reset_token, "not-a-token", ""):
        response = APIClient().post(
            reverse("auth-email-verify"),
            {"token": token},
            format="json",
        )
        assert response.status_code == 400


def test_resend_requires_auth_and_is_throttled():
    assert APIClient().post(reverse("auth-email-resend")).status_code == 401

    register()
    client = APIClient()
    second = register(email="b@example.com")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {second.json()['access']}")
    mail.outbox.clear()

    for _ in range(3):
        assert client.post(reverse("auth-email-resend")).status_code == 204

    assert client.post(reverse("auth-email-resend")).status_code == 429


def test_resend_replaces_previous_token_and_verifies_new_one():
    response = register()
    old_token = token_from_email(mail.outbox[0])
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
    mail.outbox.clear()

    resend = client.post(reverse("auth-email-resend"))
    assert resend.status_code == 204
    assert len(mail.outbox) == 1
    new_token = token_from_email(mail.outbox[0])
    assert new_token != old_token

    old_attempt = APIClient().post(
        reverse("auth-email-verify"),
        {"token": old_token},
        format="json",
    )
    assert old_attempt.status_code == 400

    new_attempt = APIClient().post(
        reverse("auth-email-verify"),
        {"token": new_token},
        format="json",
    )
    assert new_attempt.status_code == 204


def test_resend_is_noop_for_already_verified_user():
    response = register()
    raw_token = token_from_email(mail.outbox[0])
    APIClient().post(reverse("auth-email-verify"), {"token": raw_token}, format="json")
    mail.outbox.clear()
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")

    resend = client.post(reverse("auth-email-resend"))

    assert resend.status_code == 204
    assert len(mail.outbox) == 0
