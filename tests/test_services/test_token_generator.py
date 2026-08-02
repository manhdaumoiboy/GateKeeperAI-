"""Tests for src/services/token_generator.py.

Covers unit tests for generate_qr_token, generate_otp, verify_token, verify_otp
and property-based tests for hash round-trip (Property 8).
"""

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

# --- Unit Tests ---


class TestGenerateQrToken:
    def test_returns_tuple_of_two_strings(self):
        result = generate_qr_token()
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert isinstance(result[0], str)
        assert isinstance(result[1], str)

    def test_raw_token_is_url_safe_base64(self):
        raw_token, _ = generate_qr_token()
        # URL-safe base64 uses A-Z, a-z, 0-9, -, _
        assert re.fullmatch(r"[A-Za-z0-9_-]+", raw_token)

    def test_token_hash_is_sha256_hex(self):
        _, token_hash = generate_qr_token()
        assert re.fullmatch(r"[0-9a-f]{64}", token_hash)

    def test_hash_matches_raw_token(self):
        raw_token, token_hash = generate_qr_token()
        expected = hashlib.sha256(raw_token.encode()).hexdigest()
        assert token_hash == expected

    def test_different_calls_produce_different_tokens(self):
        token1, _ = generate_qr_token()
        token2, _ = generate_qr_token()
        assert token1 != token2


class TestGenerateOtp:
    def test_returns_tuple_of_two_strings(self):
        result = generate_otp()
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert isinstance(result[0], str)
        assert isinstance(result[1], str)

    def test_otp_is_exactly_6_digits(self):
        raw_otp, _ = generate_otp()
        assert re.fullmatch(r"\d{6}", raw_otp)

    def test_otp_value_in_valid_range(self):
        raw_otp, _ = generate_otp()
        assert 100000 <= int(raw_otp) <= 999999

    def test_otp_hash_is_sha256_hex(self):
        _, otp_hash = generate_otp()
        assert re.fullmatch(r"[0-9a-f]{64}", otp_hash)

    def test_hash_matches_raw_otp(self):
        raw_otp, otp_hash = generate_otp()
        expected = hashlib.sha256(raw_otp.encode()).hexdigest()
        assert otp_hash == expected


class TestVerifyToken:
    def test_valid_token_returns_true(self):
        raw_token, token_hash = generate_qr_token()
        assert verify_token(raw_token, token_hash) is True

    def test_wrong_token_returns_false(self):
        _, token_hash = generate_qr_token()
        assert verify_token("wrong_token", token_hash) is False

    def test_wrong_hash_returns_false(self):
        raw_token, _ = generate_qr_token()
        assert verify_token(raw_token, "a" * 64) is False

    def test_empty_token_returns_false(self):
        _, token_hash = generate_qr_token()
        assert verify_token("", token_hash) is False


class TestVerifyOtp:
    def test_valid_otp_returns_true(self):
        raw_otp, otp_hash = generate_otp()
        assert verify_otp(raw_otp, otp_hash) is True

    def test_wrong_otp_returns_false(self):
        _, otp_hash = generate_otp()
        assert verify_otp("000000", otp_hash) is False

    def test_wrong_hash_returns_false(self):
        raw_otp, _ = generate_otp()
        assert verify_otp(raw_otp, "b" * 64) is False

    def test_empty_otp_returns_false(self):
        _, otp_hash = generate_otp()
        assert verify_otp("", otp_hash) is False


# --- Property-Based Tests (Property 8: Token/OTP hash round-trip) ---


class TestProperty8TokenOtpHashRoundTrip:
    """Property 8: Token/OTP hash round-trip.

    For any pair (raw_token, token_hash) returned by generate_qr_token(),
    and pair (raw_otp, otp_hash) returned by generate_otp():
    sha256(raw_token).hexdigest() == token_hash
    sha256(raw_otp).hexdigest() == otp_hash
    raw_otp always matches regex ^\\d{6}$
    raw_token is always url-safe base64.

    **Validates: Requirements 6.2, 6.3, 16.5**
    """

    @given(st.integers(min_value=0, max_value=99))
    @settings(max_examples=100)
    def test_qr_token_hash_round_trip(self, _iteration: int):
        """sha256(raw_token) == token_hash for every generated token."""
        raw_token, token_hash = generate_qr_token()
        computed = hashlib.sha256(raw_token.encode()).hexdigest()
        assert computed == token_hash

    @given(st.integers(min_value=0, max_value=99))
    @settings(max_examples=100)
    def test_qr_token_is_url_safe(self, _iteration: int):
        """raw_token is always URL-safe base64."""
        raw_token, _ = generate_qr_token()
        assert re.fullmatch(r"[A-Za-z0-9_-]+", raw_token)

    @given(st.integers(min_value=0, max_value=99))
    @settings(max_examples=100)
    def test_otp_hash_round_trip(self, _iteration: int):
        """sha256(raw_otp) == otp_hash for every generated OTP."""
        raw_otp, otp_hash = generate_otp()
        computed = hashlib.sha256(raw_otp.encode()).hexdigest()
        assert computed == otp_hash

    @given(st.integers(min_value=0, max_value=99))
    @settings(max_examples=100)
    def test_otp_is_always_6_digits(self, _iteration: int):
        """raw_otp always matches ^\\d{6}$."""
        raw_otp, _ = generate_otp()
        assert re.fullmatch(r"\d{6}", raw_otp)

    @given(st.integers(min_value=0, max_value=99))
    @settings(max_examples=100)
    def test_verify_token_round_trip(self, _iteration: int):
        """verify_token(raw, hash) is True for generated pairs."""
        raw_token, token_hash = generate_qr_token()
        assert verify_token(raw_token, token_hash) is True

    @given(st.integers(min_value=0, max_value=99))
    @settings(max_examples=100)
    def test_verify_otp_round_trip(self, _iteration: int):
        """verify_otp(raw, hash) is True for generated pairs."""
        raw_otp, otp_hash = generate_otp()
        assert verify_otp(raw_otp, otp_hash) is True
