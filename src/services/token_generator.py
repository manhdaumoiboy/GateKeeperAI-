"""Token and OTP generation/verification for GateKeeper pass system.

Provides cryptographically secure token and OTP generation with SHA-256 hashing,
and timing-safe verification functions.
"""

import hashlib
import hmac
import secrets


def generate_qr_token() -> tuple[str, str]:
    """Generate a QR token and its SHA-256 hash.

    Returns:
        Tuple of (raw_token, token_hash) where:
        - raw_token: URL-safe base64 encoded random token (32 bytes)
        - token_hash: SHA-256 hex digest of raw_token
    """
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    return raw_token, token_hash


def generate_otp() -> tuple[str, str]:
    """Generate a 6-digit OTP and its SHA-256 hash.

    Uses cryptographically secure random source to generate a 6-digit number
    (100000-999999), zero-padded to ensure exactly 6 digits.

    Returns:
        Tuple of (raw_otp, otp_hash) where:
        - raw_otp: 6-digit string (zero-padded)
        - otp_hash: SHA-256 hex digest of raw_otp
    """
    raw_otp_int = secrets.randbelow(900000) + 100000
    raw_otp = str(raw_otp_int).zfill(6)
    otp_hash = hashlib.sha256(raw_otp.encode()).hexdigest()
    return raw_otp, otp_hash


def verify_token(raw_token: str, stored_hash: str) -> bool:
    """Verify a raw QR token against a stored hash using timing-safe comparison.

    Args:
        raw_token: The raw token string to verify.
        stored_hash: The stored SHA-256 hex digest to compare against.

    Returns:
        True if the SHA-256 hash of raw_token matches stored_hash.
    """
    computed_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    return hmac.compare_digest(computed_hash, stored_hash)


def verify_otp(raw_otp: str, stored_hash: str) -> bool:
    """Verify a raw OTP against a stored hash using timing-safe comparison.

    Args:
        raw_otp: The raw OTP string to verify.
        stored_hash: The stored SHA-256 hex digest to compare against.

    Returns:
        True if the SHA-256 hash of raw_otp matches stored_hash.
    """
    computed_hash = hashlib.sha256(raw_otp.encode()).hexdigest()
    return hmac.compare_digest(computed_hash, stored_hash)
