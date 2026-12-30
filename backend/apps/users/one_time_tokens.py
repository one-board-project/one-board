import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from .models import OneTimeToken, User


def _digest(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _ttl_seconds(purpose: str) -> int:
    if purpose == OneTimeToken.Purpose.VERIFY_EMAIL:
        return settings.EMAIL_VERIFICATION_TTL_SECONDS
    if purpose == OneTimeToken.Purpose.RESET_PASSWORD:
        return settings.PASSWORD_RESET_TTL_SECONDS
    raise ValueError(f"Unsupported token purpose: {purpose}")


def issue_one_time_token(user: User, purpose: str) -> str:
    """Create a new single-use token, invalidating earlier unused ones."""
    raw_token = secrets.token_urlsafe(32)
    now = timezone.now()
    with transaction.atomic():
        # Serialize token issuance per user so two concurrent requests cannot
        # both leave an unused token behind.
        User.objects.select_for_update().filter(pk=user.pk).exists()
        OneTimeToken.objects.filter(
            user=user,
            purpose=purpose,
            used_at__isnull=True,
        ).delete()
        OneTimeToken.objects.create(
            user=user,
            purpose=purpose,
            token_hash=_digest(raw_token),
            expires_at=now + timedelta(seconds=_ttl_seconds(purpose)),
        )
    return raw_token


def _is_valid_token(token: OneTimeToken | None, now) -> bool:
    return (
        token is not None
        and token.used_at is None
        and token.expires_at > now
        and token.user.is_active
    )


def _locked_valid_token(raw_token: str, purpose: str) -> OneTimeToken | None:
    if not isinstance(raw_token, str) or not raw_token.strip():
        return None
    token = (
        OneTimeToken.objects.select_for_update()
        .select_related("user")
        .filter(token_hash=_digest(raw_token.strip()), purpose=purpose)
        .first()
    )
    return token if _is_valid_token(token, timezone.now()) else None


def find_valid_token(raw_token: str, purpose: str) -> OneTimeToken | None:
    """Read-only token lookup used before password validation."""
    if not isinstance(raw_token, str) or not raw_token.strip():
        return None
    token = (
        OneTimeToken.objects.select_related("user")
        .filter(token_hash=_digest(raw_token.strip()), purpose=purpose)
        .first()
    )
    return token if _is_valid_token(token, timezone.now()) else None


def verify_email_with_token(raw_token: str) -> User | None:
    if not isinstance(raw_token, str) or not raw_token.strip():
        return None
    now = timezone.now()
    with transaction.atomic():
        token = _locked_valid_token(raw_token, OneTimeToken.Purpose.VERIFY_EMAIL)
        if token is None:
            return None
        token.used_at = now
        token.save(update_fields=["used_at"])
        user = token.user
        if user.email_verified_at is None:
            user.email_verified_at = now
            user.save(update_fields=["email_verified_at"])
    return user


def reset_password_with_token(raw_token: str, new_password: str) -> User | None:
    """Set a new password, verify the email, and revoke all refresh tokens."""
    if not isinstance(raw_token, str) or not raw_token.strip():
        return None
    now = timezone.now()
    with transaction.atomic():
        token = _locked_valid_token(raw_token, OneTimeToken.Purpose.RESET_PASSWORD)
        if token is None:
            return None
        token.used_at = now
        token.save(update_fields=["used_at"])

        user = token.user
        user.set_password(new_password)
        update_fields = ["password"]
        if user.email_verified_at is None:
            user.email_verified_at = now
            update_fields.append("email_verified_at")
        user.save(update_fields=update_fields)

        OneTimeToken.objects.filter(user=user, used_at__isnull=True).exclude(pk=token.pk).delete()
        for outstanding in OutstandingToken.objects.filter(user=user, expires_at__gt=now):
            BlacklistedToken.objects.get_or_create(token=outstanding)
    return user
