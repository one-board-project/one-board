"""GitHub OAuth provider client."""

from dataclasses import dataclass

import httpx
from django.conf import settings

TOKEN_URL = "https://github.com/login/oauth/access_token"
USER_URL = "https://api.github.com/user"
EMAILS_URL = "https://api.github.com/user/emails"
REQUEST_TIMEOUT = httpx.Timeout(10.0)


@dataclass(frozen=True)
class GitHubProfile:
    subject: str
    email: str
    full_name: str


class GitHubOAuthError(Exception):
    pass


def _client() -> httpx.Client:
    return httpx.Client(timeout=REQUEST_TIMEOUT)


def _credentials() -> tuple[str, str]:
    client_id = getattr(settings, "GITHUB_CLIENT_ID", "") or ""
    client_secret = getattr(settings, "GITHUB_CLIENT_SECRET", "") or ""
    if not str(client_id).strip() or not str(client_secret).strip():
        raise GitHubOAuthError("GitHub OAuth credentials are not configured.")
    return str(client_id), str(client_secret)


def _json_object(response: httpx.Response, message: str) -> dict:
    try:
        payload = response.json()
    except ValueError:
        raise GitHubOAuthError(message) from None
    if not isinstance(payload, dict):
        raise GitHubOAuthError(message)
    return payload


def _get_json(client: httpx.Client, url: str, headers: dict[str, str]) -> dict | list:
    try:
        response = client.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
    except httpx.HTTPError:
        raise GitHubOAuthError("GitHub API request failed.") from None
    if not response.is_success:
        raise GitHubOAuthError("GitHub API request failed.")
    try:
        payload = response.json()
    except ValueError:
        raise GitHubOAuthError("GitHub API request failed.") from None
    if not isinstance(payload, (dict, list)):
        raise GitHubOAuthError("GitHub API request failed.")
    return payload


def fetch_github_profile(code: str, redirect_uri: str) -> GitHubProfile:
    client_id, client_secret = _credentials()

    with _client() as client:
        try:
            token_response = client.post(
                TOKEN_URL,
                data={
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
                headers={"Accept": "application/json"},
                timeout=REQUEST_TIMEOUT,
            )
        except httpx.HTTPError:
            raise GitHubOAuthError("GitHub token exchange failed.") from None

        if not token_response.is_success:
            raise GitHubOAuthError("GitHub token exchange failed.")

        payload = _json_object(token_response, "GitHub token exchange failed.")
        if payload.get("error"):
            raise GitHubOAuthError("GitHub token exchange failed.")

        access_token = payload.get("access_token")
        if not isinstance(access_token, str) or not access_token.strip():
            raise GitHubOAuthError("GitHub token exchange failed.")
        access_token = access_token.strip()

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "one-board",
        }

        user = _get_json(client, USER_URL, headers)
        if not isinstance(user, dict) or user.get("id") is None:
            raise GitHubOAuthError("GitHub user response was invalid.")

        emails = _get_json(client, EMAILS_URL, headers)
        if not isinstance(emails, list):
            raise GitHubOAuthError("GitHub email response was invalid.")

        primary_email = None
        for entry in emails:
            if (
                isinstance(entry, dict)
                and entry.get("primary") is True
                and entry.get("verified") is True
            ):
                email = entry.get("email")
                if isinstance(email, str) and email.strip():
                    primary_email = email.strip().lower()
                    break

        if primary_email is None:
            raise GitHubOAuthError("No verified primary email is available from GitHub.")

        full_name = (user.get("name") or "").strip() or (user.get("login") or "").strip()
        return GitHubProfile(
            subject=str(user["id"]),
            email=primary_email,
            full_name=full_name,
        )
