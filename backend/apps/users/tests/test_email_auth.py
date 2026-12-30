import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.users.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "correct-horse-9"


def register_payload(**overrides):
    payload = {
        "full_name": "Ada Obi",
        "email": "Ada@Example.com",
        "password": PASSWORD,
    }
    payload.update(overrides)
    return payload


def test_register_creates_user_and_returns_tokens_and_private_profile():
    client = APIClient()

    response = client.post(reverse("auth-register"), register_payload(), format="json")

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"access", "refresh", "user"}
    assert body["access"] and body["refresh"]
    user = User.objects.get(email="ada@example.com")
    assert user.check_password(PASSWORD)
    assert body["user"] == {
        "id": user.id,
        "pseudonym": user.pseudonym,
        "full_name": "Ada Obi",
        "email": "ada@example.com",
        "email_verified": False,
    }
    assert "password" not in body["user"]


def test_registered_user_can_use_returned_access_token():
    client = APIClient()
    response = client.post(reverse("auth-register"), register_payload(), format="json")
    access = response.json()["access"]

    response = client.get(reverse("auth-me"), HTTP_AUTHORIZATION=f"Bearer {access}")

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


def test_register_rejects_duplicate_email_case_insensitively():
    User.objects.create_user("ada@example.com", "Ada Obi", PASSWORD)
    client = APIClient()

    response = client.post(
        reverse("auth-register"),
        register_payload(email="ADA@EXAMPLE.COM"),
        format="json",
    )

    assert response.status_code == 409
    assert response.json() == {"email": ["An account with this email already exists."]}
    assert User.objects.filter(email="ada@example.com").count() == 1


def test_register_rejects_weak_password():
    response = APIClient().post(
        reverse("auth-register"),
        register_payload(password="tiny"),
        format="json",
    )

    assert response.status_code == 400
    assert "password" in response.json()
    assert "tiny" not in response.content.decode()
    assert not User.objects.exists()


def test_register_requires_all_fields():
    response = APIClient().post(reverse("auth-register"), {}, format="json")

    assert response.status_code == 400
    assert set(response.json()) == {"full_name", "email", "password"}
    assert not User.objects.exists()


def test_login_returns_tokens_and_profile_with_case_insensitive_email():
    user = User.objects.create_user("ada@example.com", "Ada Obi", PASSWORD)
    client = APIClient()

    response = client.post(
        reverse("auth-login"),
        {"email": "ADA@Example.com", "password": PASSWORD},
        format="json",
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access", "refresh", "user"}
    assert body["access"] and body["refresh"]
    assert body["user"] == {
        "id": user.id,
        "pseudonym": user.pseudonym,
        "full_name": "Ada Obi",
        "email": "ada@example.com",
        "email_verified": False,
    }
    assert "password" not in body["user"]
    assert (
        client.get(
            reverse("auth-me"),
            HTTP_AUTHORIZATION=f"Bearer {body['access']}",
        ).status_code
        == 200
    )


def test_login_rejects_wrong_password_and_unknown_email_identically():
    User.objects.create_user("ada@example.com", "Ada Obi", PASSWORD)
    client = APIClient()

    wrong_password = client.post(
        reverse("auth-login"),
        {"email": "ada@example.com", "password": "wrong-password-1"},
        format="json",
    )
    unknown_email = client.post(
        reverse("auth-login"),
        {"email": "nobody@example.com", "password": PASSWORD},
        format="json",
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert (
        wrong_password.json()
        == unknown_email.json()
        == {"detail": "Email or password is incorrect."}
    )


def test_inactive_user_cannot_login():
    user = User.objects.create_user("ada@example.com", "Ada Obi", PASSWORD)
    user.is_active = False
    user.save()

    response = APIClient().post(
        reverse("auth-login"),
        {"email": "ada@example.com", "password": PASSWORD},
        format="json",
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Email or password is incorrect."}
