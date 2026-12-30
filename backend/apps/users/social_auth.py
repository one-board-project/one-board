from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import SocialIdentity, User


class SocialAuthError(Exception):
    pass


class SocialAccountInactive(SocialAuthError):
    pass


def get_or_create_social_user(
    *,
    provider: str,
    subject: str,
    email: str,
    full_name: str,
) -> User:
    """Resolve an OAuth profile to a user, linking by verified email when needed."""

    normalized_email = User.clean_email(email)
    with transaction.atomic():
        identity = (
            SocialIdentity.objects.select_related("user")
            .filter(provider=provider, subject=subject)
            .first()
        )
        if identity is not None:
            if not identity.user.is_active:
                raise SocialAccountInactive("This account is inactive.")
            return identity.user

        user = User.objects.filter(email=normalized_email).first()
        if user is not None:
            if not user.is_active:
                raise SocialAccountInactive("This account is inactive.")
        else:
            user = User.objects.create_user(
                email=normalized_email,
                full_name=full_name[:150],
                password=None,
                email_verified_at=timezone.now(),
            )

        try:
            SocialIdentity.objects.create(
                user=user,
                provider=provider,
                subject=subject,
            )
        except IntegrityError as exc:
            raise SocialAuthError(
                "This account is already linked to a different sign-in method."
            ) from exc

    return user
