from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import OneTimeToken, User

pytestmark = pytest.mark.django_db


def test_flush_expired_tokens_deletes_only_expired_rows():
    user = User.objects.create_user("ada@example.com", "Ada", "correct-horse-9")
    active_refresh = RefreshToken.for_user(user)
    expired_refresh = RefreshToken.for_user(user)
    OutstandingToken.objects.filter(jti=expired_refresh["jti"]).update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )
    expired_outstanding = OutstandingToken.objects.get(jti=expired_refresh["jti"])
    BlacklistedToken.objects.create(token=expired_outstanding)
    now = timezone.now()
    expired_one_time = OneTimeToken.objects.create(
        user=user,
        purpose=OneTimeToken.Purpose.VERIFY_EMAIL,
        token_hash="a" * 64,
        expires_at=now - timedelta(seconds=1),
    )
    active_one_time = OneTimeToken.objects.create(
        user=user,
        purpose=OneTimeToken.Purpose.RESET_PASSWORD,
        token_hash="b" * 64,
        expires_at=now + timedelta(hours=1),
    )

    out = StringIO()
    call_command("flush_expired_tokens", stdout=out)

    assert "Deleted 1 expired JWT token(s)" in out.getvalue()
    assert "1 expired one-time token(s)" in out.getvalue()
    assert not OutstandingToken.objects.filter(jti=expired_refresh["jti"]).exists()
    assert OutstandingToken.objects.filter(jti=active_refresh["jti"]).exists()
    assert not OneTimeToken.objects.filter(pk=expired_one_time.pk).exists()
    assert OneTimeToken.objects.filter(pk=active_one_time.pk).exists()
