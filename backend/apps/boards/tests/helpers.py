from rest_framework.test import APIClient

from apps.users.models import User


def make_user(name):
    return User.objects.create_user(f"{name}@example.com", f"{name.title()} Private")


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client
