import os
import secrets
import hashlib
import base64
import webbrowser
from dataclasses import dataclass
from urllib.parse import urlencode, urlsplit, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import urllib.request
import urllib.error
from app.openai_client import load_environment_variables

@dataclass(frozen=True)
class OAuthAuthorization:
    """
    Stores the authorization code and PKCE verifier.

    These values are required for exchanging the
    authorization code for an access token.
    """
    code: str
    code_verifier: str
    
    
@dataclass(frozen=True)
class OAuthTokenResponse:
    access_token: str
    refresh_token: str | None
    id_token: str | None
    token_type: str
    expires_in: int
    scope: str | None
    
def generate_code_verifier() -> str:
	"""
	Generate a cryptographically secure PKCE code verifier.
	"""
	
	return secrets.token_urlsafe(64)                            # Generates a secure random verifier.

def generate_code_challenge(code_verifier: str) -> str:
    """
    Generate an S256 PKCE code challenge from the verifier.
    """

    verifier_bytes = code_verifier.encode("ascii")

    sha256_digest = hashlib.sha256(verifier_bytes).digest()
	
    code_challenge = base64.urlsafe_b64encode(                      # Encodes the hash for use in a URL.
        sha256_digest
    ).decode("ascii").rstrip("=")

    return code_challenge

def get_auth0_configuration():
    """
    Load and validate Auth0 configuration.
    """
    load_environment_variables()

    configuration = {
        "domain": os.getenv("AUTH0_DOMAIN"),
        "client_id": os.getenv("AUTH0_CLIENT_ID"),
        "audience": os.getenv("AUTH0_AUDIENCE"),
        "redirect_uri": os.getenv("AUTH0_REDIRECT_URI"),
        "scope": os.getenv("AUTH0_SCOPE"),
    }

    for key, value in configuration.items():
        if not value or not value.strip():
            raise RuntimeError(f"Auth0 configuration '{key}' is missing.")

    return configuration


def build_authorization_url(code_challenge: str, state:str) -> str:
    """
    Build the Auth0 OAuth authorization URL.
    """

    configuration = get_auth0_configuration()

    domain = configuration["domain"].strip()

    # Support either a hostname or an https:// hostname.
    if domain.startswith("https://"):
        domain = domain[len("https://"):]

    domain = domain.rstrip("/")

    if "/" in domain or "?" in domain or "#" in domain:
        raise ValueError("AUTH0_DOMAIN must contain only the Auth0 hostname.")

    parameters = {
        "response_type": "code",
        "client_id": configuration["client_id"],
        "redirect_uri": configuration["redirect_uri"],
        "audience": configuration["audience"],
        "scope": configuration["scope"],
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }

    return (
        f"https://{domain}/authorize?"
        f"{urlencode(parameters)}"
    )




def create_callback_handler(expected_state, expected_path):
    """
    Create an HTTP callback handler that validates OAuth state.
    """

    class OAuthCallbackHandler(BaseHTTPRequestHandler):

        def do_GET(self):

            parsed_url = urlsplit(self.path)

            if parsed_url.path != expected_path:
                self.send_error(404, "Invalid callback path.")
                return

            parameters = parse_qs(parsed_url.query)

            returned_states = parameters.get("state", [])

            if (
                len(returned_states) != 1
                or not secrets.compare_digest(
                    returned_states[0],
                    expected_state
                )
            ):
                self.send_error(400, "Invalid OAuth state.")
                return

            errors = parameters.get("error", [])

            if errors:
                description = parameters.get(
                    "error_description",
                    ["Authorization failed."]
                )[0]

                self.server.oauth_result = {
                    "error": description
                }

                self.send_response(400)
                self.end_headers()
                self.wfile.write(
                    b"Authorization failed. You can close this browser window."
                )
                return

            authorization_codes = parameters.get("code", [])

            if len(authorization_codes) != 1:
                self.send_error(400, "Missing or invalid authorization code.")
                return

            self.server.oauth_result = {
                "code": authorization_codes[0]
            }

            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()

            self.wfile.write(
                b"""
                <html>
                    <body>
                        <h2>Authentication successful!</h2>
                        <p>You can close this browser window.</p>
                    </body>
                </html>
                """
            )

        def log_message(self, format, *args):
            # Avoid logging callback query parameters.
            pass

    return OAuthCallbackHandler


def login_with_browser() -> OAuthAuthorization:
    """
    Start the OAuth Authorization Code Flow with PKCE.

    Opens Auth0 in the browser and waits for the
    authorization callback on localhost.
    """

    configuration = get_auth0_configuration()

    redirect_uri = configuration["redirect_uri"]

    parsed_redirect = urlsplit(redirect_uri)

    if (
        parsed_redirect.scheme != "http"
        or parsed_redirect.hostname not in ("localhost", "127.0.0.1")
        or not parsed_redirect.port
        or parsed_redirect.query
        or parsed_redirect.fragment
    ):
        raise ValueError(
            "Redirect URI must use http://localhost or "
            "http://127.0.0.1 with a port."
        )

    code_verifier = generate_code_verifier()

    code_challenge = generate_code_challenge(code_verifier)

    state = secrets.token_urlsafe(32)

    authorization_url = build_authorization_url(
        code_challenge,
        state
    )

    callback_handler = create_callback_handler(
        expected_state=state,
        expected_path=parsed_redirect.path
    )

    # Bind only to the local machine.
    with HTTPServer(
        ("127.0.0.1", parsed_redirect.port),
        callback_handler
    ) as server:

        server.timeout = 1
        server.oauth_result = None

        print("Opening Auth0 login in your browser...")

        browser_opened = webbrowser.open(
            authorization_url,
            new=1
        )

        if not browser_opened:
            print("Could not open the browser automatically.")
            print("Please open the authorization URL manually:")
            print(authorization_url)

        print("Waiting for OAuth callback...")

        import time

        deadline = time.monotonic() + 180

        while server.oauth_result is None:
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    "OAuth authorization timed out."
                )

            server.handle_request()

        result = server.oauth_result

    if "error" in result:
        raise RuntimeError(
            f"Auth0 authorization failed: {result['error']}"
        )

    print("OAuth authorization successful!")

    return OAuthAuthorization(
        code=result["code"],
        code_verifier=code_verifier
    )

def exchange_authorization_code(
    authorization: OAuthAuthorization
) -> OAuthTokenResponse:
    """
    Exchange an authorization code for OAuth tokens
    using the PKCE code verifier.
    """

    configuration = get_auth0_configuration()

    domain = configuration["domain"].strip()

    if domain.startswith("https://"):
        domain = domain[len("https://"):]

    domain = domain.rstrip("/")

    token_url = f"https://{domain}/oauth/token"

    payload = {
        "grant_type": "authorization_code",
        "client_id": configuration["client_id"],
        "code": authorization.code,
        "redirect_uri": configuration["redirect_uri"],
        "code_verifier": authorization.code_verifier,
        "audience": configuration["audience"],
    }

    request_data = urlencode(payload).encode("utf-8")

    request = urllib.request.Request(
        token_url,
        data=request_data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            token_data = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")

        try:
            details = json.loads(error_body)
            description = details.get(
                "error_description",
                details.get("error", "Token exchange failed.")
            )
        except json.JSONDecodeError:
            description = "Token exchange failed."

        raise RuntimeError(
            f"Auth0 token exchange failed: {description}"
        ) from None

    except urllib.error.URLError:
        raise RuntimeError(
            "Unable to connect to the Auth0 token endpoint."
        ) from None

    access_token = token_data.get("access_token")

    if not access_token:
        raise RuntimeError(
            "Auth0 response did not contain an access token."
        )

    return OAuthTokenResponse(
        access_token=access_token,
        refresh_token=token_data.get("refresh_token"),
        id_token=token_data.get("id_token"),
        token_type=token_data.get("token_type", "Bearer"),
        expires_in=token_data.get("expires_in", 0),
        scope=token_data.get("scope"),
    )

def refresh_access_token(
    refresh_token: str
) -> OAuthTokenResponse:
    """
    Obtain a new access token using an existing refresh token.
    """

    if not refresh_token or not refresh_token.strip():
        raise ValueError("Refresh token cannot be empty.")

    configuration = get_auth0_configuration()

    domain = configuration["domain"].strip()

    if domain.startswith("https://"):
        domain = domain[len("https://"):]

    domain = domain.rstrip("/")

    token_url = f"https://{domain}/oauth/token"

    payload = {
        "grant_type": "refresh_token",
        "client_id": configuration["client_id"],
        "refresh_token": refresh_token,
    }

    request_data = urlencode(payload).encode("utf-8")

    request = urllib.request.Request(
        token_url,
        data=request_data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            token_data = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        error_body = error.read().decode(
            "utf-8",
            errors="replace"
        )

        try:
            details = json.loads(error_body)
            description = details.get(
                "error_description",
                details.get("error", "Token refresh failed.")
            )
        except json.JSONDecodeError:
            description = "Token refresh failed."

        raise RuntimeError(
            f"Auth0 token refresh failed: {description}"
        ) from None

    except urllib.error.URLError:
        raise RuntimeError(
            "Unable to connect to the Auth0 token endpoint."
        ) from None

    access_token = token_data.get("access_token")

    if not access_token:
        raise RuntimeError(
            "Auth0 response did not contain an access token."
        )

    return OAuthTokenResponse(
        access_token=access_token,

        # Auth0 may rotate refresh tokens.
        # If it does not return a new one, retain the existing token.
        refresh_token=token_data.get(
            "refresh_token",
            refresh_token
        ),

        id_token=token_data.get("id_token"),
        token_type=token_data.get("token_type", "Bearer"),
        expires_in=token_data.get("expires_in", 0),
        scope=token_data.get("scope"),
    )