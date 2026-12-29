import pytest
from django.urls import reverse

from apps.boards.models import Board, BoardMembership
from apps.users.models import User


@pytest.mark.django_db
def test_admin_board_pages_load(client):
    admin = User.objects.create_superuser("root@example.com", "Root", "correct-horse-9")
    board = Board.objects.create(creator=admin, course_code="CSC315", topic="Data link layer")
    BoardMembership.objects.create(board=board, user=admin)
    client.force_login(admin)

    for url in (
        reverse("admin:boards_board_changelist"),
        reverse("admin:boards_board_change", args=[board.pk]),
    ):
        assert client.get(url).status_code == 200
    assert client.get(reverse("admin:boards_board_add")).status_code == 403
