from urllib.parse import parse_qs

import httpx
import pytest
from django.test import override_settings

from apps.users.providers import github

CLIENT_ID = "test-client-id"
CLIENT_SECRET = "super-secret-client-value"
ACCESS_TOKEN = "gho_super-secret-access-token"
PRIMARY_EMAIL = "ada.lovelace@example.com"


@pytest.fixture
def github_settings():
    with override_settings(
        GITHUB_CLIENT_ID=CLIENT_ID,
        GITHUB_CLIENT_SECRET=CLIENT_SECRET,
    ):
        yield


def install_transport(monkeypatch, handler):
    transport = httpx.MockTransport(handler)

    def make_client():
        return httpx.Client(transport=transport)

    monkeypatch.setattr(github, "_client", make_client)


def base_handler(requests, *, user=None, emails=None, token_payload=None):
    user_payload = (
        user
        if user is not None
        else {
            "id": 12345,
            "login": "octocat",
            "name": "  Ada Lovelace  ",
        }
    )
    email_payload = (
        emails
        if emails is not None
        else [
            {"email": "other@example.com", "primary": False, "verified": True},
            {"email": f"  {PRIMARY_EMAIL.upper()}  ", "primary": True, "verified": True},
        ]
    )
    token_body = token_payload or {
        "access_token": ACCESS_TOKEN,
        "token_type": "bearer",
        "scope": "",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url == httpx.URL(github.TOKEN_URL):
            return httpx.Response(200, json=token_body)
        if request.url == httpx.URL(github.USER_URL):
            return httpx.Response(200, json=user_payload)
        if request.url == httpx.URL(github.EMAILS_URL):
            return httpx.Response(200, json=email_payload)
        raise AssertionError(f"Unexpected request: {request.url}")

    return handler


def assert_error_is_sanitized(error):
    message = str(error)
    for sensitive in (CLIENT_SECRET, ACCESS_TOKEN, PRIMARY_EMAIL, "other@example.com"):
        assert sensitive not in message
        assert sensitive.upper() not in message


@pytest.mark.usefixtures("github_settings")
def test_fetch_github_profile_success(monkeypatch):
    requests = []
    install_transport(monkeypatch, base_handler(requests))

    profile = github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert profile == github.GitHubProfile(
        subject="12345",
        email=PRIMARY_EMAIL,
        full_name="Ada Lovelace",
    )

    token_request, user_request, emails_request = requests
    assert token_request.method == "POST"
    assert token_request.headers["Accept"] == "application/json"
    form = parse_qs(token_request.content.decode())
    assert form == {
        "code": ["oauth-code"],
        "redirect_uri": ["https://example.com/callback"],
        "client_id": [CLIENT_ID],
        "client_secret": [CLIENT_SECRET],
    }
    for request in requests:
        assert request.extensions.get("timeout")

    for request in (user_request, emails_request):
        assert request.method == "GET"
        assert request.headers["Authorization"] == f"Bearer {ACCESS_TOKEN}"
        assert request.headers["User-Agent"]


@pytest.mark.usefixtures("github_settings")
@pytest.mark.parametrize("name", [None, "", "   "])
def test_fetch_github_profile_falls_back_to_login(monkeypatch, name):
    requests = []
    user = {"id": 987654, "login": "octocat", "name": name}
    install_transport(monkeypatch, base_handler(requests, user=user))

    profile = github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert profile.subject == "987654"
    assert profile.full_name == "octocat"
    assert profile.email == PRIMARY_EMAIL


@pytest.mark.usefixtures("github_settings")
def test_fetch_github_profile_strips_access_token(monkeypatch):
    requests = []
    token_payload = {"access_token": f"  {ACCESS_TOKEN}  "}
    install_transport(monkeypatch, base_handler(requests, token_payload=token_payload))

    github.fetch_github_profile("oauth-code", "https://example.com/callback")

    for request in requests[1:]:
        assert request.headers["Authorization"] == f"Bearer {ACCESS_TOKEN}"


@pytest.mark.usefixtures("github_settings")
@pytest.mark.parametrize(
    ("user", "emails"),
    [
        ([], [{"email": PRIMARY_EMAIL, "primary": True, "verified": True}]),
        ({"login": "octocat"}, [{"email": PRIMARY_EMAIL, "primary": True, "verified": True}]),
        ({"id": 1, "login": "octocat"}, {"email": PRIMARY_EMAIL}),
    ],
)
def test_fetch_github_profile_rejects_malformed_payloads(monkeypatch, user, emails):
    requests = []
    install_transport(monkeypatch, base_handler(requests, user=user, emails=emails))

    with pytest.raises(github.GitHubOAuthError) as excinfo:
        github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert_error_is_sanitized(excinfo.value)


@pytest.mark.usefixtures("github_settings")
@pytest.mark.parametrize(
    "emails",
    [
        [],
        [{"email": PRIMARY_EMAIL, "primary": True, "verified": False}],
        [{"email": PRIMARY_EMAIL, "primary": False, "verified": True}],
        [{"email": PRIMARY_EMAIL, "primary": True}],
    ],
)
def test_fetch_github_profile_requires_verified_primary_email(monkeypatch, emails):
    requests = []
    install_transport(monkeypatch, base_handler(requests, emails=emails))

    with pytest.raises(github.GitHubOAuthError) as excinfo:
        github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert_error_is_sanitized(excinfo.value)


@pytest.mark.usefixtures("github_settings")
@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={"error": "bad_verification_code"}),
        httpx.Response(
            200,
            json={"error": "bad_verification_code", "error_description": CLIENT_SECRET},
        ),
        httpx.Response(200, json={"token_type": "bearer"}),
    ],
)
def test_token_exchange_failure(monkeypatch, response):
    requests = []

    def handler(request):
        requests.append(request)
        if request.url == httpx.URL(github.TOKEN_URL):
            return response
        raise AssertionError(f"Unexpected request: {request.url}")

    install_transport(monkeypatch, handler)

    with pytest.raises(github.GitHubOAuthError) as excinfo:
        github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert_error_is_sanitized(excinfo.value)
    assert len(requests) == 1


@pytest.mark.usefixtures("github_settings")
@pytest.mark.parametrize("failing_url", [github.USER_URL, github.EMAILS_URL])
def test_github_api_failure(monkeypatch, failing_url):
    requests = []

    def handler(request):
        requests.append(request)
        if request.url == httpx.URL(github.TOKEN_URL):
            return httpx.Response(200, json={"access_token": ACCESS_TOKEN})
        if request.url == httpx.URL(failing_url):
            return httpx.Response(
                500,
                json={"message": f"failure {ACCESS_TOKEN} {CLIENT_SECRET} {PRIMARY_EMAIL}"},
            )
        return httpx.Response(200, json={"id": 1, "login": "octocat"})

    install_transport(monkeypatch, handler)

    with pytest.raises(github.GitHubOAuthError) as excinfo:
        github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert_error_is_sanitized(excinfo.value)


@pytest.mark.usefixtures("github_settings")
def test_token_exchange_network_error_is_sanitized(monkeypatch):
    def handler(request):
        raise httpx.ConnectError(f"failed {CLIENT_SECRET} {ACCESS_TOKEN}")

    install_transport(monkeypatch, handler)

    with pytest.raises(github.GitHubOAuthError) as excinfo:
        github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert_error_is_sanitized(excinfo.value)


@pytest.mark.parametrize(
    ("client_id", "client_secret"),
    [
        (None, None),
        ("", CLIENT_SECRET),
        (CLIENT_ID, ""),
        (None, CLIENT_SECRET),
        (CLIENT_ID, None),
    ],
)
def test_missing_settings_raises(monkeypatch, client_id, client_secret):
    def fail_if_called():
        raise AssertionError("HTTP client should not be created without credentials")

    monkeypatch.setattr(github, "_client", fail_if_called)

    with override_settings(
        GITHUB_CLIENT_ID=client_id,
        GITHUB_CLIENT_SECRET=client_secret,
    ):
        with pytest.raises(github.GitHubOAuthError) as excinfo:
            github.fetch_github_profile("oauth-code", "https://example.com/callback")

    assert_error_is_sanitized(excinfo.value)
    if client_secret:
        assert client_secret not in str(excinfo.value)
