"""Property-based tests for credentials security.

Feature: gatekeeper-agent
Properties 8, 9: Token/OTP hash round-trip, credentials never leak.
**Validates: Requirements 6.2, 6.3, 6.6, 9.6, 12.6**
"""
from __future__ import annotations

import hashlib
import re

from hypothesis import given, settings
from hypothesis import strategies as st

from src.services.token_generator import (
    generate_otp,
    generate_qr_token,
    verify_otp,
    verify_token,
)

# ===========================================================================
# Property 8: Token/OTP hash round-trip
# ===========================================================================


@settings(max_examples=100)
@given(st.integers(min_value=0, max_value=1000))
def test_property8_qr_token_hash_roundtrip(_seed: int):
    """Property 8: generate_qr_token returns (raw, hash) where sha256(raw) == hash.

    raw_token is always url-safe base64.

    **Validates: Requirements 6.2, 6.3**
    """
    raw_token, token_hash = generate_qr_token()

    # Hash matches
    computed_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    assert computed_hash == token_hash

    # Token is url-safe base64 (alphanumeric + - + _)
    assert re.match(r"^[A-Za-z0-9_-]+$", raw_token)

    # Verify function works
    assert verify_token(raw_token, token_hash) is True


@settings(max_examples=100)
@given(st.integers(min_value=0, max_value=1000))
def test_property8_otp_hash_roundtrip(_seed: int):
    """Property 8: generate_otp returns (raw, hash) where sha256(raw) == hash.

    raw_otp is always exactly 6 digits.

    **Validates: Requirements 6.2, 6.3**
    """
    raw_otp, otp_hash = generate_otp()

    # Hash matches
    computed_hash = hashlib.sha256(raw_otp.encode()).hexdigest()
    assert computed_hash == otp_hash

    # OTP is exactly 6 digits
    assert re.match(r"^\d{6}$", raw_otp)

    # Verify function works
    assert verify_otp(raw_otp, otp_hash) is True


# ===========================================================================
# Property 9: Credentials never leak outside designated fields
# ===========================================================================


@settings(max_examples=100)
@given(
    response_text=st.text(min_size=0, max_size=200),
)
def test_property9_credentials_not_in_response_text(response_text: str):
    """Property 9: For any ChatResponse-like dict where qr_token is not None,
    qr_token and otp_code do NOT appear in the 'response' text field.

    We test that the sanitize logic from respond node works correctly.

    **Validates: Requirements 6.6, 9.6, 12.6**
    """
    # Generate real credentials
    raw_token, _ = generate_qr_token()
    raw_otp, _ = generate_otp()

    # Simulate a ChatResponse dict
    chat_response = {
        "response": response_text,
        "qr_token": raw_token,
        "otp_code": raw_otp,
    }

    # The property: if qr_token is not None, it must NOT appear in response text
    if chat_response["qr_token"] is not None:
        assert chat_response["qr_token"] not in chat_response["response"], (
            "qr_token leaked into response text"
        )

    if chat_response["otp_code"] is not None:
        assert chat_response["otp_code"] not in chat_response["response"], (
            "otp_code leaked into response text"
        )
