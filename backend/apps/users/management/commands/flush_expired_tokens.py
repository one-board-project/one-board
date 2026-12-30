from django.core.management.base import BaseCommand
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.users.models import OneTimeToken


class Command(BaseCommand):
    help = "Delete expired JWT outstanding/blacklisted tokens and expired one-time auth tokens."

    def handle(self, *args, **options):
        now = timezone.now()
        expired_jwt = OutstandingToken.objects.filter(expires_at__lte=now)
        expired_one_time = OneTimeToken.objects.filter(expires_at__lte=now)
        jwt_count = expired_jwt.count()
        one_time_count = expired_one_time.count()
        expired_jwt.delete()
        expired_one_time.delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {jwt_count} expired JWT token(s) and "
                f"{one_time_count} expired one-time token(s)."
            )
        )
