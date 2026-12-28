import pytest
from django.db import IntegrityError

from apps.users import models
from apps.users.models import User

pytestmark = pytest.mark.django_db


def test_create_user_assigns_pseudonym_and_hashes_password():
    user = User.objects.create_user("Ada@Example.com", "Ada Obi", "correct-horse-9")

    assert user.email == "ada@example.com"
    assert user.pseudonym
    assert user.check_password("correct-horse-9")
    assert not user.is_staff


def test_pseudonym_survives_later_saves():
    user = User.objects.create_user("ada@example.com", "Ada Obi")
    original = user.pseudonym
    user.full_name = "Ada Eze"
    user.save()
    user.refresh_from_db()

    assert user.pseudonym == original


def test_taken_pseudonym_is_skipped(monkeypatch):
    names = iter(["SwiftOtter1000", "SwiftOtter1000", "CalmHeron2000"])
    monkeypatch.setattr(models, "generate_pseudonym", lambda: next(names))

    first = User.objects.create_user("a@example.com", "A")
    second = User.objects.create_user("b@example.com", "B")

    assert (first.pseudonym, second.pseudonym) == ("SwiftOtter1000", "CalmHeron2000")


def test_email_is_unique_regardless_of_case():
    User.objects.create_user("ada@example.com", "Ada")

    with pytest.raises(IntegrityError):
        User.objects.create_user("ADA@example.com", "Someone Else")


def test_user_without_password_cannot_use_one():
    assert not User.objects.create_user("ada@example.com", "Ada").has_usable_password()


def test_create_superuser():
    admin = User.objects.create_superuser("root@example.com", "Root", "correct-horse-9")

    assert admin.is_staff and admin.is_superuser
