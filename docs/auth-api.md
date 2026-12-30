# Authentication API (PB-01 / FR-01.1–FR-01.4)

All endpoints are under `/api/auth/`. Authenticated requests send:

```http
Authorization: Bearer <access>
```

Authentication uses JWT access/refresh tokens via `djangorestframework-simplejwt`.
Register, login, Google, and GitHub auth return:

```json
{
  "access": "<short-lived access token>",
  "refresh": "<refresh token>",
  "user": { ... }
}
```

Access tokens expire after **15 minutes** and refresh tokens after **7 days**.
Refresh tokens rotate on use; the old refresh token is blacklisted after rotation.
Keep token creation/revocation behind `apps.users.tokens` so views do not depend
on JWT internals.

## User object

The authenticated user's own object (returned by auth endpoints and `/me/`):

```json
{
  "id": 1,
  "pseudonym": "SwiftOtter4821",
  "full_name": "Ada Obi",
  "email": "ada@example.com"
}
```

`full_name` and `email` are private to the signed-in user. Anything shown to
peers must use only:

```json
{
  "id": 1,
  "pseudonym": "SwiftOtter4821"
}
```

The `pseudonym` is unique, auto-assigned on account creation, and read-only.

## Endpoints

### `POST /api/auth/register/` — public

Request:

```json
{
  "full_name": "Ada Obi",
  "email": "ada@example.com",
  "password": "correct-horse-9"
}
```

- `201`: `{ "access": "...", "refresh": "...", "user": { ... } }`
- `400`: field validation errors (including weak password)
- `409`: `{ "email": ["An account with this email already exists."] }`

Passwords are validated with Django's configured validators and hashed; emails
are trimmed and lowercased.

### `POST /api/auth/login/` — public

Request:

```json
{
  "email": "ada@example.com",
  "password": "correct-horse-9"
}
```

- `200`: `{ "access": "...", "refresh": "...", "user": { ... } }`
- `400`: missing/invalid field format
- `401`: `{ "detail": "Email or password is incorrect." }`

Wrong passwords, unknown emails, and inactive accounts receive the same `401`
response to avoid account enumeration.

### `POST /api/auth/google/` — public

Request:

```json
{
  "id_token": "<Google Identity Services ID token>"
}
```

The backend verifies the token's signature, issuer, expiry, and audience against
`GOOGLE_CLIENT_ID`, then requires `email_verified: true`.

- `200`: `{ "access": "...", "refresh": "...", "user": { ... } }`
- `400`: missing/invalid request field
- `401`: invalid token, unverified email, or inactive account
- `409`: verified email already linked to a different Google identity
- `503`: Google OAuth is not configured

### `POST /api/auth/github/` — public

Request:

```json
{
  "code": "<GitHub OAuth code>",
  "redirect_uri": "https://app.example/auth/github/callback"
}
```

The backend exchanges the code using `GITHUB_CLIENT_ID` and
`GITHUB_CLIENT_SECRET`, fetches the GitHub user and emails, and requires a
verified primary email.

- `200`: `{ "access": "...", "refresh": "...", "user": { ... } }`
- `400`: missing/invalid request field
- `401`: provider exchange failure, missing verified primary email, or inactive account
- `409`: verified email already linked to a different GitHub identity
- `503`: GitHub OAuth is not configured

### `POST /api/auth/token/refresh/` — public

Request:

```json
{
  "refresh": "<refresh token>"
}
```

- `200`: `{ "access": "...", "refresh": "..." }`
  - The refresh token is rotated: the old refresh token is blacklisted and a new
    refresh token is returned.
- `400` / `401`: missing, invalid, expired, or blacklisted refresh token

### `GET /api/auth/me/` — authenticated

Returns `200` with the signed-in user's private object. Missing/invalid access
tokens return `401`.

### `POST /api/auth/logout/` — authenticated

Request:

```json
{
  "refresh": "<refresh token to revoke>"
}
```

Blacklists the supplied refresh token and returns `204`. The refresh token must
belong to the authenticated user; invalid/foreign tokens return `400`, and
missing/invalid access tokens return `401`. Access tokens remain stateless until
their 15-minute expiry, so clients should discard their access token on logout.

## Provider account linking

1. Look up `SocialIdentity` by `(provider, subject)` and sign in that user.
2. Otherwise look up a user by the provider's verified, normalized email and
   link the new identity to that account.
3. Otherwise create a new active user with an unusable password and an
   auto-generated pseudonym, then create the identity.

Inactive accounts are rejected. A user can have at most one identity per
provider.

## Protection and privacy rules

- DRF's global default permission is `IsAuthenticated`; public endpoints
  explicitly opt out with `AllowAny`. New board, note, question, material, and
  archive endpoints therefore require auth by default.
- Use `PrivateUserSerializer` only for a user's own response.
- Use `PublicUserSerializer` for any user data exposed to peers.
- Never include `full_name`, `email`, password hashes, or provider tokens in
  peer-facing responses.

## Environment variables

```dotenv
GOOGLE_CLIENT_ID=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
```

## Scope notes

`FR-01.5–FR-01.7` (email verification tick, password reset, interests onboarding)
are separate backlog issues (#42 and #43) and are intentionally not implemented
here.
