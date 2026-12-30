from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


class InvalidRefreshToken(Exception):
    pass


def issue_tokens(user: User) -> dict[str, str]:
    """Return a new access/refresh JWT pair for the user.

    Keep token creation behind this helper so views do not depend on the
    underlying JWT implementation.
    """
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


def revoke_refresh_token(raw_token: str, *, user_id: int | None = None) -> None:
    """Blacklist a refresh token, optionally requiring it belongs to user_id."""
    try:
        refresh = RefreshToken(raw_token)
    except TokenError as exc:
        raise InvalidRefreshToken("Invalid or expired refresh token.") from exc

    if user_id is not None and str(refresh.get("user_id")) != str(user_id):
        raise InvalidRefreshToken("Invalid or expired refresh token.")

    refresh.blacklist()
