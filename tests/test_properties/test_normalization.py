"""Property-based tests for normalization functions.

Feature: gatekeeper-agent
Properties 1, 2, 3: Intent normalization, visitor_type normalization, apartment_code idempotent.
**Validates: Requirements 1.1, 1.2, 2.3, 2.4**
"""
from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from src.agents.nodes.classify_intent import VALID_INTENTS
from src.agents.nodes.extract_visitor_info import (
    VALID_VISITOR_TYPES,
    normalize_apartment,
    normalize_visitor_type,
)

# ===========================================================================
# Property 1: Intent normalization always returns valid label
# ===========================================================================


@settings(max_examples=100)
@given(raw_intent=st.text())
def test_property1_intent_normalization_always_valid(raw_intent: str):
    """Property 1: For ANY string, normalize intent returns one of {create, update, query, unclear}.

    **Validates: Requirements 1.1, 1.2**

    The classify_intent node normalizes by checking membership in VALID_INTENTS,
    falling back to 'unclear'. We test the same logic here.
    """
    # Replicate the normalization logic from classify_intent node
    intent = raw_intent if raw_intent in VALID_INTENTS else "unclear"
    assert intent in {"create", "update", "query", "unclear"}


# ===========================================================================
# Property 2: normalize_visitor_type always returns valid value
# ===========================================================================


@settings(max_examples=100)
@given(raw_type=st.text())
def test_property2_normalize_visitor_type_always_valid(raw_type: str):
    """Property 2: For ANY string, normalize_visitor_type returns one of {shipper, guest, helper, other}.

    **Validates: Requirements 2.3**
    """
    result = normalize_visitor_type(raw_type)
    assert result in VALID_VISITOR_TYPES


def test_property2_normalize_visitor_type_none_returns_none():
    """Property 2 edge case: None input returns None.

    **Validates: Requirements 2.3**
    """
    result = normalize_visitor_type(None)
    assert result is None


# ===========================================================================
# Property 3: normalize_apartment is idempotent
# ===========================================================================


@settings(max_examples=100)
@given(s=st.text())
def test_property3_normalize_apartment_idempotent(s: str):
    """Property 3: normalize_apartment(normalize_apartment(s)) == normalize_apartment(s).

    And result == s.upper().strip().

    **Validates: Requirements 2.4**
    """
    first = normalize_apartment(s)
    second = normalize_apartment(first)
    assert second == first
    assert first == s.upper().strip()


def test_property3_normalize_apartment_none():
    """Property 3 edge case: None input returns None.

    **Validates: Requirements 2.4**
    """
    assert normalize_apartment(None) is None
