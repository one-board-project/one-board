"""Google OAuth provider client (ID token verification)."""

from dataclasses import dataclass

from django.conf import settings
from google.auth import exceptions as google_auth_exceptions
from google.auth.transport.requests import Request
from google.oauth2 import id_token


@dataclass(frozen=True)
class GoogleProfile:
    subject: str
    email: str
    full_name: str


class GoogleOAuthError(Exception):
    pass


class GoogleOAuthNotConfigured(GoogleOAuthError):
    pass


def _client_id() -> str:
    client_id = str(getattr(settings, "GOOGLE_CLIENT_ID", "") or "").strip()
    if not client_id:
        raise GoogleOAuthNotConfigured("Google OAuth client ID is not configured.")
    return client_id


def verify_google_id_token(token: str) -> GoogleProfile:
    client_id = _client_id()
    if not isinstance(token, str) or not token.strip():
        raise GoogleOAuthError("Google ID token is invalid.")

    try:
        claims = id_token.verify_oauth2_token(
            token.strip(),
            Request(),
            audience=client_id,
        )
    except (ValueError, google_auth_exceptions.GoogleAuthError):
        raise GoogleOAuthError("Google ID token is invalid.") from None

    if not isinstance(claims, dict):
        raise GoogleOAuthError("Google ID token is invalid.")

    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject.strip():
        raise GoogleOAuthError("Google account is missing a subject identifier.")
    if not isinstance(email, str) or not email.strip():
        raise GoogleOAuthError("Google account is missing an email address.")
    if claims.get("email_verified") is not True:
        raise GoogleOAuthError("Google account email is not verified.")

    email = email.strip().lower()
    name = (claims.get("name") or "").strip()
    full_name = name or email.partition("@")[0] or "Google User"
    return GoogleProfile(
        subject=subject.strip(),
        email=email,
        full_name=full_name[:150],
    )
