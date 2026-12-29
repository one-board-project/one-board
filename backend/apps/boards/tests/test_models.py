import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError

from apps.boards.models import Board, BoardMembership
from apps.users.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def ada():
    return User.objects.create_user("ada@example.com", "Ada Obi")


@pytest.fixture
def grace():
    return User.objects.create_user("grace@example.com", "Grace Eze")


def make_board(creator, topic="Data link layer"):
    return Board.objects.create(creator=creator, course_code="CSC315", topic=topic)


def test_each_board_gets_its_own_link_token(ada):
    first, second = make_board(ada), make_board(ada)

    assert first.token != second.token
    # The frontend only accepts letters and digits in a board link.
    assert first.token.isascii() and first.token.isalnum()


def test_user_cannot_be_on_two_active_boards(ada):
    BoardMembership.objects.create(board=make_board(ada), user=ada)

    with pytest.raises(IntegrityError, match="one_active_board_per_user"):
        BoardMembership.objects.create(board=make_board(ada), user=ada)


def test_user_cannot_have_two_memberships_of_one_board(ada):
    board = make_board(ada)
    BoardMembership.objects.create(board=board, user=ada, is_active=False)

    with pytest.raises(IntegrityError, match="unique_board_member"):
        BoardMembership.objects.create(board=board, user=ada)


def test_ending_a_board_frees_members_and_keeps_their_memberships(ada, grace):
    board = make_board(ada)
    for user in (ada, grace):
        BoardMembership.objects.create(board=board, user=user)

    board.end()

    assert board.is_ended
    assert board.memberships.count() == 2
    assert not board.memberships.filter(is_active=True).exists()
    BoardMembership.objects.create(board=make_board(grace), user=grace)


def test_ending_a_board_leaves_other_boards_alone(ada, grace):
    board, other = make_board(ada), make_board(grace)
    membership = BoardMembership.objects.create(board=other, user=grace)

    board.end()
    other.refresh_from_db()
    membership.refresh_from_db()

    assert not other.is_ended
    assert membership.is_active


def test_ending_twice_keeps_the_first_end_time(ada):
    board = make_board(ada)
    stale = Board.objects.get(pk=board.pk)
    board.end()

    stale.end()

    assert stale.ended_at == board.ended_at


def test_ended_board_cannot_be_reopened(ada):
    board = make_board(ada)
    board.end()
    board.ended_at = None

    with pytest.raises(ValidationError):
        board.save()

    board.refresh_from_db()
    assert board.is_ended


def test_creator_with_boards_cannot_be_deleted(ada):
    make_board(ada)

    with pytest.raises(ProtectedError):
        ada.delete()
