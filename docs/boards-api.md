# Study board API (PB-02)

All endpoints are under `/api/boards/` and need a signed-in user (see
[auth-api.md](auth-api.md)). A user can be on only one active board at a time.

## Endpoints

### `GET /api/boards/`

The user's boards, for the homepage. `active_board` is `null` when there is none.
Past boards are listed newest first.

```json
{
  "active_board": {
    "id": 7,
    "course_code": "CSC315",
    "topic": "Data link layer",
    "people_count": 2,
    "link": "https://app.example/j/k3v9x2m4qa",
    "is_creator": true
  },
  "past_boards": [
    {
      "id": 3,
      "course_code": "CSC311",
      "topic": "Process scheduling",
      "people_count": 7,
      "status": "ended",
      "date": "2026-12-19",
      "is_creator": false
    }
  ]
}
```

- `people_count` is everyone who has joined, including the user.
- `is_creator` says whether the user owns the board. Only the creator can end it.

### `POST /api/boards/`

Creates a board from `course_code` and `topic`, and joins the user to it. Any
signed-in user can create one.

- `201`: the active board, as above
- `400`: field validation errors
- `409`: the user is already on an active board

### `POST /api/boards/join/`

Joins the board behind a link. Send its last part as `token`. Joining the same
board again changes nothing.

- `200`: the active board, as above
- `400`: missing token
- `404`: no board has this link
- `409`: the user is already on another active board
- `410`: the board has ended

### `POST /api/boards/<id>/end/`

Ends the board for everyone. An ended board cannot be reopened. Ending it again
changes nothing.

- `200`: the past board, as in `past_boards`
- `403`: the user is not the creator
- `404`: no such board, or the user never joined it

## Environment variables

`FRONTEND_URL` is where users open the app. Board links start with it, so set it
in staging and production. It defaults to `http://localhost:5173`.

## Scope notes

- Requiring a verified email to create a board waits for email verification (#42).
- Notes and questions are not part of these responses yet (#7 and #11).
- Leaving a board (#39) will add the `left` status.
