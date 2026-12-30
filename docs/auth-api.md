# Authentication API (PB-01 / FR-01.1–FR-01.4, plus FR-01.5–FR-01.6)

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

## User object

The authenticated user's own object (returned by auth endpoints and `/me/`):

```json
{
  "id": 1,
  "pseudonym": "SwiftOtter4821",
  "full_name": "Ada Obi",
  "email": "ada@example.com",
  "email_verified": false
}
```

`email_verified` is `true` once the address has been verified by a social
provider, by the email verification flow, or by a successful password reset.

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
- `429`: rate limit exceeded

A one-time email verification link is sent to the address (valid 24 hours by
default). Registration still returns tokens and logs the user in with
`email_verified: false`.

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
- `429`: rate limit exceeded (default 30/minute per IP and 5/minute per email+IP)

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
- `429`: rate limit exceeded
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
- `400`: missing/invalid request field, or `redirect_uri` not matching `GITHUB_REDIRECT_URI`
- `401`: provider exchange failure, missing verified primary email, or inactive account
- `409`: verified email already linked to a different GitHub identity
- `429`: rate limit exceeded
- `503`: GitHub OAuth is not configured (including missing `GITHUB_REDIRECT_URI`)

### `POST /api/auth/token/refresh/` — public

Request:

```json
{
  "refresh": "<refresh token>"
}
```

- `200`: `{ "access": "...", "refresh": "..." }`
  - The refresh token is rotated atomically: the old refresh token is blacklisted
    and a new refresh token is returned. Concurrent reuse of the same token only
    succeeds once.
- `400` / `401`: missing, invalid, expired, blacklisted, or inactive/deleted-user
  refresh token
- `429`: rate limit exceeded

### `POST /api/auth/email/verify/` — public

Request:

```json
{
  "token": "<token from the verification email>"
}
```

- `204`: email marked verified and the token consumed
- `400`: missing, invalid, expired, wrong-purpose, or already-used token
- `429`: rate limit exceeded

Tokens are single-use, stored only as SHA-256 hashes, and expire after
`EMAIL_VERIFICATION_TTL_SECONDS` (default 24 hours). Email links point to the
frontend (`FRONTEND_URL/auth/verify-email?token=...`); the frontend submits the
token via POST so email scanners prefetching the link cannot consume it.

### `POST /api/auth/email/resend/` — authenticated

Sends a fresh verification email and invalidates any previous unused
verification token. Returns `204` even if the address is already verified (no
email is sent in that case).

- `401`: missing/invalid access token
- `429`: rate limit exceeded (default 3/hour per user)

### `POST /api/auth/password/forgot/` — public

Request:

```json
{
  "email": "ada@example.com"
}
```

Always returns `200` with:

```json
{
  "detail": "If an account exists for that email, a password reset link has been sent."
}
```

Unknown and inactive accounts receive the same response and no email. Active
accounts receive a single-use reset link (`FRONTEND_URL/auth/reset-password?token=...`)
valid for `PASSWORD_RESET_TTL_SECONDS` (default 30 minutes).

- `400`: invalid email format
- `429`: rate limit exceeded (default 30/minute per IP and 5/minute per email+IP)

### `POST /api/auth/password/reset/` — public

Request:

```json
{
  "token": "<token from the reset email>",
  "password": "new-correct-horse-9"
}
```

- `204`: password updated, token consumed, other unused tokens cleared, all
  outstanding refresh tokens blacklisted, and `email_verified_at` set if it was
  null. A notification email is sent to the account owner.
- `400`: missing fields, weak password, or invalid/expired/wrong-purpose/used token
  (weak-password errors do not consume the token)
- `429`: rate limit exceeded

Access tokens issued before the reset remain valid until their 15-minute expiry.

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
3. Otherwise create a new active user with an unusable password, an
   auto-generated pseudonym, and `email_verified_at` set, then create the
   identity.

Pre-hijacking protection: when a provider is linked to an existing account whose
email was never verified, any usable password is removed and all outstanding
refresh tokens are blacklisted before the new tokens are issued. This prevents an
attacker who pre-registered the victim's email with a password from retaining
access after the real owner signs in with Google or GitHub. Access tokens already
issued to the attacker remain valid until their 15-minute expiry.

Concurrent first-time sign-ins retry once after an `IntegrityError` so a race
reuses the winning account instead of returning a 500.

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
- Verification and reset tokens are 256-bit random values stored only as SHA-256
  hashes, single-use, purpose-bound, and expiring. Links are built from
  `FRONTEND_URL`, never from the request `Host` header.

## Environment variables

```dotenv
GOOGLE_CLIENT_ID=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
GITHUB_REDIRECT_URI=http://localhost:5173/auth/github/callback
# Trusted reverse-proxy hop count (0 if Django is exposed directly).
NUM_PROXIES=1
# Optional throttle overrides (DRF parse_rate format).
THROTTLE_LOGIN=30/min
THROTTLE_LOGIN_EMAIL=5/min
THROTTLE_REGISTER=10/min
THROTTLE_OAUTH=10/min
THROTTLE_REFRESH=30/min
THROTTLE_LOGOUT=30/min
THROTTLE_EMAIL_VERIFY=30/min
THROTTLE_EMAIL_RESEND=3/hour
THROTTLE_PASSWORD_FORGOT=30/min
THROTTLE_PASSWORD_FORGOT_EMAIL=5/min
THROTTLE_PASSWORD_RESET=30/min
# Email links and one-time token lifetimes (seconds).
FRONTEND_URL=http://localhost:5173
DEFAULT_FROM_EMAIL=no-reply@oneboard.local
EMAIL_VERIFICATION_TTL_SECONDS=86400
PASSWORD_RESET_TTL_SECONDS=1800
```

## Abuse protection and operations

- Auth endpoints are throttled per IP, and login also per `(email, IP)` pair
  (see rates above); exceeded limits return `429`. Configure a shared cache
  backend in production so limits apply across workers, and set `NUM_PROXIES`
  to match the host's trusted proxy chain so `X-Forwarded-For` cannot be spoofed
  to bypass limits.
- Public endpoints disable JWT authentication, so a stale `Authorization` header
  does not block login, register, OAuth, or refresh.
- Periodically run `python manage.py flushexpiredtokens` (for example daily via
  cron) to remove expired outstanding/blacklisted refresh tokens.

## Scope notes

Email verification and password reset (FR-01.5–FR-01.6) are implemented here.
Interests onboarding (FR-01.7) remains separate backlog work and is not
implemented.
