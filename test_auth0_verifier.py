import anyio

from app.auth0_token_verifier import Auth0TokenVerifier
from app.oauth_client import login_with_browser, exchange_authorization_code


async def main():
    print("Starting Auth0 authentication...")

    authorization = login_with_browser()
    tokens = exchange_authorization_code(authorization)

    print("\nAccess token received:", bool(tokens.access_token))

    verifier = Auth0TokenVerifier()

    print("\nValidating access token...")

    access_token = await verifier.verify_token(tokens.access_token)

    if access_token is None:
        print("Token validation failed.")
        return

    print("\nToken validation successful!")
    print("JWT scope claim:", access_token.claims.get("scope"))
    print("JWT permissions claim:", access_token.claims.get("permissions"))
    print("Client ID:", access_token.client_id)
    print("Subject available:", bool(access_token.subject))
    print("Scopes:", access_token.scopes)
    print("Expiration:", access_token.expires_at)
    print("Resource:", access_token.resource)


if __name__ == "__main__":
    anyio.run(main)