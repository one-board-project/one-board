import secrets
import string

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

TOKEN_ALPHABET = string.ascii_lowercase + string.digits
TOKEN_LENGTH = 10


def generate_token():
    """Return the random part of a board's shareable link."""
    return "".join(secrets.choice(TOKEN_ALPHABET) for _ in range(TOKEN_LENGTH))


class Board(models.Model):
    """A single study session. Once ended, it is archived and never reopened."""

    # Deleting a creator must not delete an archive that other members can still open.
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_boards"
    )
    course_code = models.CharField(max_length=20)
    topic = models.CharField(max_length=120)
    token = models.CharField(max_length=20, unique=True, default=generate_token, editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    ended_at = models.DateTimeField(null=True, blank=True, editable=False)

    def __str__(self):
        return f"{self.course_code} {self.topic}"

    def save(self, *args, **kwargs):
        if self.pk and not self.is_ended:
            if Board.objects.filter(pk=self.pk, ended_at__isnull=False).exists():
                raise ValidationError("An ended board cannot be reopened.")
        super().save(*args, **kwargs)

    @property
    def is_ended(self):
        return self.ended_at is not None

    def end(self):
        """Archive the board and free its members to join another one.

        Does nothing if the board has already ended. Memberships are kept for the
        peer count and for access to the archive.
        """
        with transaction.atomic():
            board = Board.objects.select_for_update().get(pk=self.pk)
            if not board.is_ended:
                board.ended_at = timezone.now()
                board.save(update_fields=["ended_at"])
                board.memberships.filter(is_active=True).update(is_active=False)
        self.ended_at = board.ended_at


class BoardMembership(models.Model):
    """Records that a user has joined a board. It is kept after the board ends."""

    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="board_memberships"
    )
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["board", "user"], name="unique_board_member"),
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_active=True),
                name="one_active_board_per_user",
            ),
        ]

    def __str__(self):
        return f"{self.user} on {self.board}"
