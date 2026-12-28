import pytest
from django.urls import reverse

from apps.users.models import User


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
