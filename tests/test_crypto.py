import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def test_roundtrip():
    from app.core.crypto import encrypt, decrypt
    key = b"test-key-exactly-32-bytes-padded"
    plaintext = "super-secret-token-abc123"
    token = encrypt(plaintext, key)
    assert token != plaintext
    assert decrypt(token, key) == plaintext

def test_different_ciphertexts():
    from app.core.crypto import encrypt
    key = b"test-key-exactly-32-bytes-padded"
    c1 = encrypt("hello", key)
    c2 = encrypt("hello", key)
    assert c1 != c2  # random nonce each time

def test_bad_key_raises():
    from app.core.crypto import encrypt, decrypt
    import pytest
    key = b"test-key-exactly-32-bytes-padded"
    bad = b"wrong-key-exactly-32-bytes-xxxxx"
    token = encrypt("value", key)
    with pytest.raises(Exception):
        decrypt(token, bad)
