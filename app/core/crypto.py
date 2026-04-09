"""AES-256-GCM encryption for tokens and API keys."""
import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_NONCE_SIZE = 12  # 96-bit nonce recommended for GCM

def _pad_key(key: bytes) -> bytes:
    """Ensure key is exactly 32 bytes (AES-256)."""
    if len(key) >= 32:
        return key[:32]
    return key.ljust(32, b"\x00")

def encrypt(plaintext: str, key: bytes) -> str:
    """Encrypt plaintext string → base64-encoded nonce+ciphertext."""
    aesgcm = AESGCM(_pad_key(key))
    nonce  = os.urandom(_NONCE_SIZE)
    ct     = aesgcm.encrypt(nonce, plaintext.encode(), None)
    return base64.urlsafe_b64encode(nonce + ct).decode()

def decrypt(token: str, key: bytes) -> str:
    """Decrypt base64-encoded nonce+ciphertext → plaintext string."""
    raw    = base64.urlsafe_b64decode(token.encode())
    nonce  = raw[:_NONCE_SIZE]
    ct     = raw[_NONCE_SIZE:]
    aesgcm = AESGCM(_pad_key(key))
    return aesgcm.decrypt(nonce, ct, None).decode()
