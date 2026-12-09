import os

import jwt
from jwt import PyJWKClient
from jwt.exceptions import PyJWTError

from mcp.server.auth.provider import AccessToken, TokenVerifier

from app.oauth_client import load_environment_variables


class Auth0TokenVerifier(TokenVerifier):
    """
    Verify Auth0 access tokens for the Financial MCP Server.
    """

    def __init__(self):
        load_environment_variables()

        self.domain = os.getenv("AUTH0_DOMAIN", "").strip()
        self.audience = os.getenv("AUTH0_AUDIENCE", "").strip()

        if not self.domain or not self.audience:
            raise RuntimeError(
                "AUTH0_DOMAIN and AUTH0_AUDIENCE must be configured."
            )

        # Normalize the Auth0 domain.
        self.domain = self.domain.removeprefix("https://").rstrip("/")

        self.issuer = f"https://{self.domain}/"

        # Auth0 publishes its public signing keys here.
        self.jwks_client = PyJWKClient(
            f"{self.issuer}.well-known/jwks.json"
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        """
        Validate an Auth0 JWT and return an MCP AccessToken.
        """

        try:
            # Find the public signing key corresponding to the JWT's kid.
            signing_key = self.jwks_client.get_signing_key_from_jwt(token)

            # Verify signature and standard JWT claims.
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
                options={
                    "require": ["exp", "iat", "iss", "aud", "sub"],
                },
            )

            # Auth0 may represent permissions separately from OAuth scopes.
            scopes = claims.get("scope", "").split()
            permissions = claims.get("permissions", [])

            granted_permissions = [
                permission
                for permission in permissions
                if isinstance(permission, str)
            ]

            # Combine both forms of authorization claims.
            all_scopes = sorted(set(scopes + granted_permissions))

            # Auth0 client ID is normally represented by azp or client_id.
            client_id = claims.get("azp") or claims.get("client_id")

            if not client_id:
                return None

            return AccessToken(
                token=token,
                client_id=client_id,
                scopes=all_scopes,
                expires_at=claims.get("exp"),
                resource=self.audience,
                subject=claims.get("sub"),
                claims=claims,
            )

        except (PyJWTError, ValueError, TypeError):
            return None