import logging
from urllib.parse import urlencode

from django.conf import settings
from django.core.mail import EmailMessage, mailers

logger = logging.getLogger(__name__)


def _frontend_link(path: str, token: str) -> str:
    base = str(settings.FRONTEND_URL).rstrip("/")
    return f"{base}{path}?{urlencode({'token': token})}"


def _send(to_email: str, subject: str, body: str) -> None:
    message = EmailMessage(
        subject=subject,
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email],
    )
    try:
        mailers.default.send_messages([message])
    except Exception:
        logger.exception("Failed to send %s email to %s", subject, to_email)


def send_verification_email(user, token: str) -> None:
    link = _frontend_link("/auth/verify-email", token)
    _send(
        user.email,
        "Verify your OneBoard email",
        (
            f"Hi {user.full_name},\n\n"
            f"Verify your email address for OneBoard:\n{link}\n\n"
            "If you did not create an account, you can ignore this email."
        ),
    )


def send_password_reset_email(user, token: str) -> None:
    link = _frontend_link("/auth/reset-password", token)
    _send(
        user.email,
        "Reset your OneBoard password",
        (
            f"Hi {user.full_name},\n\n"
            f"Reset your OneBoard password using this link:\n{link}\n\n"
            "If you did not request a password reset, you can ignore this email."
        ),
    )


def send_password_changed_email(user) -> None:
    _send(
        user.email,
        "Your OneBoard password was changed",
        (
            f"Hi {user.full_name},\n\n"
            "Your OneBoard password was changed and all existing sessions were signed out.\n"
            "If this wasn't you, reset your password immediately."
        ),
    )
