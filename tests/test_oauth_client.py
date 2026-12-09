from app.oauth_client import generate_code_challenge, generate_code_verifier
import json

from unittest.mock import patch, MagicMock

from app.oauth_client import refresh_access_token


def test_code_verifier_generation():

    verifier = generate_code_verifier()

    assert isinstance(verifier, str)
    assert 43 <= len(verifier) <= 128


def test_code_challenge_generation():

    verifier = generate_code_verifier()

    challenge = generate_code_challenge(verifier)

    assert isinstance(challenge, str)
    assert len(challenge) == 43


def test_same_verifier_produces_same_challenge():

    verifier = "test_verifier_for_pkce"

    challenge_1 = generate_code_challenge(verifier)
    challenge_2 = generate_code_challenge(verifier)

    assert challenge_1 == challenge_2
    

@patch("app.oauth_client.get_auth0_configuration")
@patch("app.oauth_client.urllib.request.urlopen")
def test_refresh_access_token(mock_urlopen, mock_config):

    mock_config.return_value = {
        "domain": "example.auth0.com",
        "client_id": "test-client-id",
        "audience": "https://financial-agent-mcp",
        "redirect_uri": "http://localhost:8765/callback",
        "scope": "openid profile offline_access",
    }

    mock_response = MagicMock()

    mock_response.read.return_value = json.dumps({
        "access_token": "new-access-token",
        "refresh_token": "new-refresh-token",
        "token_type": "Bearer",
        "expires_in": 86400,
        "scope": "openid profile offline_access",
    }).encode("utf-8")

    mock_urlopen.return_value.__enter__.return_value = mock_response

    result = refresh_access_token("old-refresh-token")

    assert result.access_token == "new-access-token"
    assert result.refresh_token == "new-refresh-token"
    assert result.token_type == "Bearer"
    assert result.expires_in == 86400


def test_refresh_access_token_rejects_empty_token():

    import pytest

    with pytest.raises(ValueError):
        refresh_access_token("")