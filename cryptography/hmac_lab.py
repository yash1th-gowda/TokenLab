"""HMAC-SHA256 generation and verification without embedded secrets."""

import hashlib
import hmac


def generate_hmac_sha256(secret_key: bytes, message: bytes) -> str:
    """Return a hexadecimal HMAC-SHA256 tag for the supplied message."""
    if not secret_key:
        raise ValueError("secret_key must not be empty")
    return hmac.new(secret_key, message, hashlib.sha256).hexdigest()


def verify_hmac_sha256(
    secret_key: bytes,
    message: bytes,
    signature_hex: str,
) -> bool:
    """Verify a hexadecimal HMAC tag using constant-time byte comparison."""
    expected = bytes.fromhex(generate_hmac_sha256(secret_key, message))
    try:
        supplied = bytes.fromhex(signature_hex)
    except ValueError:
        return False
    return hmac.compare_digest(expected, supplied)
