import pytest
from django.urls import reverse

from apps.users.models import SocialIdentity, User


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
