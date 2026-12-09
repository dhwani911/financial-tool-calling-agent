import secrets
import hashlib
import base64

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