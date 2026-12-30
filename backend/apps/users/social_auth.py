from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from .models import SocialIdentity, User

MAX_LINK_ATTEMPTS = 2


class SocialAuthError(Exception):
    pass


class SocialAccountInactive(SocialAuthError):
    pass


def _mark_email_verified_and_strip_untrusted_credentials(user: User) -> None:
    """Deliver ownership of an existing email account to the verified provider.

    A password account created before email verification existed could belong to
    an attacker who registered someone else's address. On the first verified
    social sign-in we drop that password and revoke every outstanding refresh
    token so only the verified owner keeps access.
    """
    if user.email_verified_at is not None:
        return

    now = timezone.now()
    if user.has_usable_password():
        user.set_unusable_password()
        for token in OutstandingToken.objects.filter(user=user, expires_at__gt=now):
            BlacklistedToken.objects.get_or_create(token=token)
    user.email_verified_at = now
    user.save(update_fields=["password", "email_verified_at"])


def _resolve_social_user(*, provider: str, subject: str, email: str, full_name: str) -> User:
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
            _mark_email_verified_and_strip_untrusted_credentials(user)
        else:
            user = User.objects.create_user(
                email=normalized_email,
                full_name=full_name[:150],
                password=None,
                email_verified_at=timezone.now(),
            )

        SocialIdentity.objects.create(
            user=user,
            provider=provider,
            subject=subject,
        )
    return user


def get_or_create_social_user(
    *,
    provider: str,
    subject: str,
    email: str,
    full_name: str,
) -> User:
    """Resolve an OAuth profile to a user, linking by verified email when needed.

    Concurrent first-time sign-ins can collide on either the user's email or the
    social identity unique constraints. The transaction is rolled back and the
    lookup retried once so the losing request signs in to the created account
    instead of leaking an IntegrityError as a 500.
    """

    for attempt in range(MAX_LINK_ATTEMPTS):
        try:
            return _resolve_social_user(
                provider=provider,
                subject=subject,
                email=email,
                full_name=full_name,
            )
        except IntegrityError as exc:
            if attempt + 1 >= MAX_LINK_ATTEMPTS:
                raise SocialAuthError(
                    "This account is already linked to a different sign-in method."
                ) from exc

    raise AssertionError("unreachable")
