from rest_framework.authtoken.models import Token

from .models import User


def issue_token(user: User) -> str:
    """Return the user's API token, creating it on first use.

    Keep token creation and revocation behind these helpers so the auth
    backend can be replaced without changing views.
    """
    token, _ = Token.objects.get_or_create(user=user)
    return token.key


def revoke_token(user: User) -> None:
    """Invalidate all API tokens for the user."""
    Token.objects.filter(user=user).delete()
