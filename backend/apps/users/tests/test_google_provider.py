import pytest
from django.test import override_settings
from google.auth import exceptions as google_auth_exceptions

from apps.users.providers import google

CLIENT_ID = "test-google-client.apps.googleusercontent.com"
ID_TOKEN = "header.payload.signature"


@pytest.fixture
def google_settings():
    with override_settings(GOOGLE_CLIENT_ID=CLIENT_ID):
        yield


@pytest.mark.usefixtures("google_settings")
def test_verify_google_id_token_success(monkeypatch):
    calls = {}

    def fake_verify(token, request, audience=None):
        calls.update(token=token, request=request, audience=audience)
        return {
            "sub": "google-123",
            "email": "  Ada@Example.com ",
            "email_verified": True,
            "name": "  Ada Lovelace  ",
        }

    monkeypatch.setattr(google.id_token, "verify_oauth2_token", fake_verify)

    profile = google.verify_google_id_token(f"  {ID_TOKEN}  ")

    assert profile == google.GoogleProfile(
        subject="google-123",
        email="ada@example.com",
        full_name="Ada Lovelace",
    )
    assert calls["token"] == ID_TOKEN
    assert calls["audience"] == CLIENT_ID
    assert calls["request"] is not None


@pytest.mark.usefixtures("google_settings")
@pytest.mark.parametrize("name", [None, "", "   "])
def test_verify_google_id_token_falls_back_to_email_name(monkeypatch, name):
    claims = {
        "sub": "google-123",
        "email": "ada.lovelace@example.com",
        "email_verified": True,
        "name": name,
    }
    monkeypatch.setattr(
        google.id_token,
        "verify_oauth2_token",
        lambda token, request, audience=None: claims,
    )

    profile = google.verify_google_id_token(ID_TOKEN)

    assert profile.full_name == "ada.lovelace"


@pytest.mark.usefixtures("google_settings")
@pytest.mark.parametrize(
    "error",
    [
        ValueError("malformed token"),
        google_auth_exceptions.GoogleAuthError("wrong issuer"),
        google_auth_exceptions.TransportError("network failure"),
    ],
)
def test_verify_google_id_token_rejects_verification_failures(monkeypatch, error):
    def fake_verify(token, request, audience=None):
        raise error

    monkeypatch.setattr(google.id_token, "verify_oauth2_token", fake_verify)

    with pytest.raises(google.GoogleOAuthError) as excinfo:
        google.verify_google_id_token(ID_TOKEN)

    assert excinfo.value
    assert ID_TOKEN not in str(excinfo.value)


@pytest.mark.usefixtures("google_settings")
@pytest.mark.parametrize(
    "claims",
    [
        {"sub": "google-123", "email": "ada@example.com", "email_verified": False},
        {"sub": "google-123", "email": "ada@example.com"},
        {"sub": "google-123", "email": "ada@example.com", "email_verified": "true"},
        {"email": "ada@example.com", "email_verified": True},
        {"sub": "google-123", "email_verified": True},
        [],
    ],
)
def test_verify_google_id_token_rejects_invalid_claims(monkeypatch, claims):
    monkeypatch.setattr(
        google.id_token,
        "verify_oauth2_token",
        lambda token, request, audience=None: claims,
    )

    with pytest.raises(google.GoogleOAuthError):
        google.verify_google_id_token(ID_TOKEN)


@pytest.mark.usefixtures("google_settings")
@pytest.mark.parametrize("token", ["", "   ", None])
def test_verify_google_id_token_rejects_empty_token(monkeypatch, token):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Verifier should not be called for an empty token")

    monkeypatch.setattr(google.id_token, "verify_oauth2_token", fail_if_called)

    with pytest.raises(google.GoogleOAuthError):
        google.verify_google_id_token(token)


@pytest.mark.parametrize("client_id", [None, "", "   "])
def test_verify_google_id_token_requires_client_id(monkeypatch, client_id):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Verifier should not be called without a client ID")

    monkeypatch.setattr(google.id_token, "verify_oauth2_token", fail_if_called)

    with override_settings(GOOGLE_CLIENT_ID=client_id):
        with pytest.raises(google.GoogleOAuthNotConfigured):
            google.verify_google_id_token(ID_TOKEN)
