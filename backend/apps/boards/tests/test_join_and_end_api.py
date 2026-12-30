import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection, transaction
from django.urls import reverse
from rest_framework.test import APIClient

from apps.boards import services
from apps.boards.models import Board, BoardMembership

from .helpers import client_for, make_user

pytestmark = pytest.mark.django_db


@pytest.fixture
def ada():
    return make_user("ada")


@pytest.fixture
def grace():
    return make_user("grace")


@pytest.fixture
def board(ada):
    return services.create_board(ada, "CSC315", "Data link layer")


def join(user, token):
    return client_for(user).post(reverse("board-join"), {"token": token})


def end(user, board):
    return client_for(user).post(reverse("board-end", args=[board.pk]))


def test_join_and_end_need_a_signed_in_user(board):
    client = APIClient()

    # 403 with the current default authentication, 401 once token auth (#1) is merged.
    for response in (
        client.post(reverse("board-join"), {"token": board.token}),
        client.post(reverse("board-end", args=[board.pk])),
    ):
        assert response.status_code in (401, 403)
    board.refresh_from_db()
    assert board.memberships.count() == 1
    assert not board.is_ended


def test_join_adds_the_user_to_the_board(board, grace):
    response = join(grace, board.token)

    assert response.status_code == 200
    assert response.json()["id"] == board.id
    assert response.json()["people_count"] == 2
    assert response.json()["is_creator"] is False
    home = client_for(grace).get(reverse("boards")).json()
    assert home["active_board"] == response.json()


def test_join_accepts_a_token_in_capitals(board, grace):
    assert join(grace, board.token.upper()).status_code == 200


def test_joining_again_returns_the_same_board(board, grace):
    first = join(grace, board.token)
    second = join(grace, board.token)

    assert second.status_code == 200
    assert second.json() == first.json()


def test_join_needs_a_token(grace):
    response = client_for(grace).post(reverse("board-join"), {})

    assert response.status_code == 400
    assert list(response.json()) == ["token"]


def test_join_unknown_board(grace):
    assert join(grace, "nosuchboard").status_code == 404


def test_join_ended_board(board, grace):
    board.end()

    assert join(grace, board.token).status_code == 410
    assert not BoardMembership.objects.filter(user=grace).exists()


def test_join_while_on_another_active_board(board, grace):
    other = services.create_board(grace, "CSC311", "Scheduling")

    assert join(grace, board.token).status_code == 409
    assert grace.board_memberships.get().board == other


def test_creator_ends_the_board_for_everyone(board, ada, grace):
    join(grace, board.token)

    response = end(ada, board)

    assert response.status_code == 200
    assert response.json()["status"] == "ended"
    assert response.json()["people_count"] == 2
    assert response.json()["is_creator"] is True
    for user in (ada, grace):
        assert client_for(user).get(reverse("boards")).json() == {
            "active_board": None,
            "past_boards": [{**response.json(), "is_creator": user == ada}],
        }


def test_other_members_cannot_end_the_board(board, grace):
    join(grace, board.token)

    assert end(grace, board).status_code == 403
    board.refresh_from_db()
    assert not board.is_ended


def test_board_is_hidden_from_users_who_have_not_joined(board, grace):
    assert end(grace, board).status_code == 404
    board.refresh_from_db()
    assert not board.is_ended


def test_ending_again_keeps_the_first_end_time(board, ada):
    end(ada, board)
    board.refresh_from_db()
    ended_at = board.ended_at

    assert end(ada, board).status_code == 200
    board.refresh_from_db()
    assert board.ended_at == ended_at


def join_during(action, user, token):
    """Send a join request that arrives after `action` has run but before it is committed."""

    def request():
        try:
            return join(user, token).status_code
        finally:
            connection.close()

    def request_is_waiting():
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT EXISTS (SELECT 1 FROM pg_locks WHERE NOT granted"
                " AND pg_backend_pid() = ANY(pg_blocking_pids(pid)))"
            )
            return cursor.fetchone()[0]

    with ThreadPoolExecutor(max_workers=1) as pool:
        with transaction.atomic():
            action()
            status = pool.submit(request)
            deadline = time.monotonic() + 5
            while not request_is_waiting():
                assert not status.done(), "The join did not wait for the other request."
                assert time.monotonic() < deadline, "The join never reached the database lock."
                time.sleep(0.01)
        return status.result(timeout=5)


@pytest.mark.django_db(transaction=True)
def test_join_while_the_board_is_ending(board, grace):
    assert join_during(board.end, grace, board.token) == 410
    assert not BoardMembership.objects.filter(user=grace).exists()


@pytest.mark.django_db(transaction=True)
def test_joining_two_boards_at_once_keeps_only_one(board, grace):
    other = services.create_board(make_user("alan"), "CSC311", "Scheduling")

    status = join_during(lambda: services.join_board(grace, board.token), grace, other.token)

    assert status == 409
    assert grace.board_memberships.get().board == board


@pytest.mark.django_db(transaction=True)
def test_joining_one_board_twice_at_once(board, grace):
    status = join_during(lambda: services.join_board(grace, board.token), grace, board.token)

    assert status == 200
    assert Board.objects.get().memberships.filter(user=grace).count() == 1
