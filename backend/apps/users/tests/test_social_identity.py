import pytest
from django.db import IntegrityError

from apps.users.models import SocialIdentity, User

pytestmark = pytest.mark.django_db


def make_user(email):
    return User.objects.create_user(email, "Test User")


def test_social_identity_links_provider_subject_to_user():
    user = make_user("ada@example.com")

    identity = SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GOOGLE,
        subject="google-123",
    )

    assert str(identity) == "google:google-123"
    assert list(user.social_identities.all()) == [identity]


def test_provider_subject_cannot_be_linked_to_two_users():
    first = make_user("ada@example.com")
    second = make_user("grace@example.com")
    SocialIdentity.objects.create(
        user=first,
        provider=SocialIdentity.Provider.GITHUB,
        subject="github-123",
    )

    with pytest.raises(IntegrityError):
        SocialIdentity.objects.create(
            user=second,
            provider=SocialIdentity.Provider.GITHUB,
            subject="github-123",
        )


def test_user_cannot_link_the_same_provider_twice():
    user = make_user("ada@example.com")
    SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GOOGLE,
        subject="google-123",
    )

    with pytest.raises(IntegrityError):
        SocialIdentity.objects.create(
            user=user,
            provider=SocialIdentity.Provider.GOOGLE,
            subject="google-456",
        )


def test_user_can_link_different_providers():
    user = make_user("ada@example.com")

    SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GOOGLE,
        subject="shared-subject",
    )
    SocialIdentity.objects.create(
        user=user,
        provider=SocialIdentity.Provider.GITHUB,
        subject="shared-subject",
    )

    assert user.social_identities.count() == 2
