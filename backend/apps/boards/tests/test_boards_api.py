from datetime import UTC, datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.boards.models import Board, BoardMembership
from apps.users.models import User

pytestmark = pytest.mark.django_db

NEW_BOARD = {"course_code": "CSC315", "topic": "Data link layer"}


def make_user(name, verified=True):
    return User.objects.create_user(
        f"{name}@example.com",
        f"{name.title()} Private",
        email_verified_at=timezone.now() if verified else None,
    )


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def ada():
    return make_user("ada")


def test_boards_need_a_signed_in_user():
    # 403 with the current default authentication, 401 once token auth (#1) is merged.
    assert APIClient().get(reverse("boards")).status_code in (401, 403)
    assert APIClient().post(reverse("boards"), NEW_BOARD).status_code in (401, 403)
    assert not Board.objects.exists()


def test_create_board_returns_its_link_and_joins_the_creator(ada, settings):
    settings.FRONTEND_URL = "https://oneboard.example"

    response = client_for(ada).post(reverse("boards"), NEW_BOARD)

    board = Board.objects.get()
    assert response.status_code == 201
    assert response.json() == {
        "id": board.id,
        "course_code": "CSC315",
        "topic": "Data link layer",
        "people_count": 1,
        "link": f"https://oneboard.example/j/{board.token}",
    }
    assert board.creator == ada
    assert board.memberships.get().user == ada


def test_unverified_user_cannot_create_a_board_but_can_see_their_boards():
    client = client_for(make_user("grace", verified=False))

    response = client.post(reverse("boards"), NEW_BOARD)

    assert response.status_code == 403
    assert response.json() == {"detail": "Verify your email address to create a study board."}
    assert not Board.objects.exists()
    assert client.get(reverse("boards")).status_code == 200


def test_course_code_and_topic_are_tidied(ada):
    response = client_for(ada).post(
        reverse("boards"), {"course_code": " csc315 ", "topic": " Data link layer "}
    )

    assert response.json()["course_code"] == "CSC315"
    assert response.json()["topic"] == "Data link layer"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("course_code", "   "),
        ("course_code", "C" * 21),
        ("course_code", "ß" * 20),  # 40 letters once in capitals
        ("topic", ""),
        ("topic", "t" * 121),
    ],
)
def test_invalid_board_details_are_rejected(ada, field, value):
    response = client_for(ada).post(reverse("boards"), {**NEW_BOARD, field: value})

    assert response.status_code == 400
    assert list(response.json()) == [field]


def test_user_on_an_active_board_cannot_create_another(ada):
    client = client_for(ada)
    client.post(reverse("boards"), NEW_BOARD)

    response = client.post(reverse("boards"), {**NEW_BOARD, "topic": "Physical layer"})

    assert response.status_code == 409
    assert response.json() == {"detail": "You are already on an active board."}
    assert Board.objects.count() == 1


def test_user_can_create_another_board_after_the_first_ends(ada):
    client = client_for(ada)
    client.post(reverse("boards"), NEW_BOARD)
    Board.objects.get().end()

    assert client.post(reverse("boards"), NEW_BOARD).status_code == 201


def test_home_is_empty_for_a_new_user(ada):
    response = client_for(ada).get(reverse("boards"))

    assert response.json() == {"active_board": None, "past_boards": []}


def test_home_counts_everyone_on_the_active_board(ada):
    client = client_for(ada)
    created = client.post(reverse("boards"), NEW_BOARD).json()
    BoardMembership.objects.create(board=Board.objects.get(), user=make_user("grace"))

    response = client.get(reverse("boards"))

    assert response.json() == {"active_board": {**created, "people_count": 2}, "past_boards": []}
    assert "Private" not in response.text
    assert "example.com" not in response.text


def test_home_lists_past_boards_newest_first(ada):
    # 23:30 UTC on the 18th is already the 19th in Lagos.
    for topic, ended_at in (
        ("Older", datetime(2026, 12, 10, 12, tzinfo=UTC)),
        ("Newer", datetime(2026, 12, 18, 23, 30, tzinfo=UTC)),
    ):
        board = Board.objects.create(
            creator=ada, course_code="CSC315", topic=topic, ended_at=ended_at
        )
        BoardMembership.objects.create(board=board, user=ada, is_active=False)

    past = client_for(ada).get(reverse("boards")).json()["past_boards"]

    assert [(board["topic"], board["status"], board["date"]) for board in past] == [
        ("Newer", "ended", "2026-12-19"),
        ("Older", "ended", "2026-12-10"),
    ]


def test_home_leaves_out_boards_the_user_never_joined(ada):
    grace = make_user("grace")
    client_for(grace).post(reverse("boards"), NEW_BOARD)
    ended = Board.objects.create(creator=grace, course_code="CSC311", topic="Scheduling")
    ended.end()

    response = client_for(ada).get(reverse("boards"))

    assert response.json() == {"active_board": None, "past_boards": []}
