from django.utils import timezone
from rest_framework.test import APIClient

from apps.users.models import User


def make_user(name, verified=True):
    return User.objects.create_user(
        f"{name}@example.com",
        f"{name.title()} Private",
        email_verified_at=timezone.now() if verified else None,
    )


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client
