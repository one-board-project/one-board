from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.users.models import OneTimeToken, SocialIdentity, User


@pytest.mark.django_db
def test_admin_user_pages_load(client):
    admin = User.objects.create_superuser("root@example.com", "Root", "correct-horse-9")
    client.force_login(admin)

    for url in (
        reverse("admin:users_user_changelist"),
        reverse("admin:users_user_add"),
        reverse("admin:users_user_change", args=[admin.pk]),
    ):
        assert client.get(url).status_code == 200


@pytest.mark.django_db
def test_admin_social_identity_pages_load(client):
    admin = User.objects.create_superuser("root@example.com", "Root", "correct-horse-9")
    identity = SocialIdentity.objects.create(
        user=admin,
        provider=SocialIdentity.Provider.GOOGLE,
        subject="google-123",
    )
    client.force_login(admin)

    for url in (
        reverse("admin:users_socialidentity_changelist"),
        reverse("admin:users_socialidentity_add"),
        reverse("admin:users_socialidentity_change", args=[identity.pk]),
    ):
        assert client.get(url).status_code == 200


@pytest.mark.django_db
def test_admin_one_time_token_pages_load(client):
    admin = User.objects.create_superuser("root@example.com", "Root", "correct-horse-9")
    token = OneTimeToken.objects.create(
        user=admin,
        purpose=OneTimeToken.Purpose.VERIFY_EMAIL,
        token_hash="a" * 64,
        expires_at=timezone.now() + timedelta(hours=1),
    )
    client.force_login(admin)

    assert client.get(reverse("admin:users_onetimetoken_changelist")).status_code == 200
    assert (
        client.get(reverse("admin:users_onetimetoken_change", args=[token.pk])).status_code == 200
    )
    assert client.get(reverse("admin:users_onetimetoken_add")).status_code == 403
