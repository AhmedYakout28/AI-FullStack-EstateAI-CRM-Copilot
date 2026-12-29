from app.core.security import AuthUser, create_access_token, decode_access_token, hash_password, verify_password


def test_password_hashing_and_verification():
    encoded = hash_password("DemoPass!2026")
    assert encoded.startswith("scrypt$")
    assert verify_password("DemoPass!2026", encoded)
    assert not verify_password("wrong-password", encoded)


def test_access_token_round_trip():
    user = AuthUser(7, 3, "agent@example.test", "Demo Agent", "agent", 11)
    token = create_access_token(user, expires_seconds=300)
    assert decode_access_token(token) == user
