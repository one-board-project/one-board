from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.exceptions import APIException

from .models import Board, BoardMembership


class AlreadyOnActiveBoard(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "You are already on an active board."
    default_code = "already_on_active_board"


def create_board(creator, course_code, topic):
    """Create a board with its creator as the first member."""
    # If the membership is refused, the board is rolled back with it.
    with transaction.atomic():
        board = Board.objects.create(creator=creator, course_code=course_code, topic=topic)
        _add_member(board, creator)
    return board


def _add_member(board, user):
    try:
        with transaction.atomic():
            BoardMembership.objects.create(board=board, user=user)
    except IntegrityError as error:
        # The database decides, so two requests at the same moment cannot both succeed.
        if "one_active_board_per_user" in str(error):
            raise AlreadyOnActiveBoard from error
        raise
