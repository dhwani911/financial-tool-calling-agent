from app.oauth_client import generate_code_challenge, generate_code_verifier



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