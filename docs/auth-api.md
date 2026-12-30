# Authentication API (PB-01 / FR-01.1–FR-01.4)

All endpoints are under `/api/auth/`. Authenticated requests send:

```http
Authorization: Token <token>
```

`token` is the opaque token returned by register, login, Google, or GitHub auth.
Keep token creation/revocation behind `apps.users.tokens` so the auth backend can
be swapped for JWT later without changing views.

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

- `201`: `{ "token": "...", "user": { ... } }`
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

- `200`: `{ "token": "...", "user": { ... } }`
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

- `200`: `{ "token": "...", "user": { ... } }`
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

- `200`: `{ "token": "...", "user": { ... } }`
- `400`: missing/invalid request field
- `401`: provider exchange failure, missing verified primary email, or inactive account
- `409`: verified email already linked to a different GitHub identity
- `503`: GitHub OAuth is not configured

### `GET /api/auth/me/` — authenticated

Returns `200` with the signed-in user's private object. Missing/invalid tokens
return `401`.

### `POST /api/auth/logout/` — authenticated

Revokes the user's token and returns `204`. Subsequent requests with that token
return `401`.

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
