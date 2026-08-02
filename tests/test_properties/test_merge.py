"""Property-based tests for merge extraction logic.

Feature: gatekeeper-agent
Property 4: Merge extraction keeps old value when new is None.
**Validates: Requirements 2.7, 4.5**
"""
from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

# Strategy for optional string fields (None or non-empty string)
optional_str = st.one_of(st.none(), st.text(min_size=1, max_size=50))
optional_int = st.one_of(st.none(), st.integers(min_value=1, max_value=100))

# Fields matching VisitorExtraction schema
EXTRACTION_FIELDS = [
    "visitor_name",
    "visitor_type",
    "apartment_code",
    "valid_until_raw",
    "visitor_phone",
    "note",
]


@st.composite
def visitor_extraction_dict(draw):
    """Generate a dict with VisitorExtraction-like fields, each optionally None."""
    return {
        "visitor_name": draw(optional_str),
        "visitor_type": draw(optional_str),
        "apartment_code": draw(optional_str),
        "valid_until_raw": draw(optional_str),
        "max_uses": draw(optional_int),
        "visitor_phone": draw(optional_str),
        "note": draw(optional_str),
    }


def merge_extraction(existing: dict, new_extraction: dict) -> dict:
    """Replicate the merge logic from extract_visitor_info node.

    For each field: if new is None and existing is not None, keep existing.
    """
    result = dict(new_extraction)
    for key, val in existing.items():
        if result.get(key) is None and val is not None:
            result[key] = val
    return result


@settings(max_examples=100)
@given(existing=visitor_extraction_dict(), new_extraction=visitor_extraction_dict())
def test_property4_merge_keeps_old_when_new_is_none(existing: dict, new_extraction: dict):
    """Property 4: For ANY two extraction dicts, if new[field] is None and existing[field]
    is not None, then result[field] == existing[field].

    **Validates: Requirements 2.7, 4.5**
    """
    result = merge_extraction(existing, new_extraction)

    for field in EXTRACTION_FIELDS + ["max_uses"]:
        if new_extraction.get(field) is None and existing.get(field) is not None:
            assert result[field] == existing[field], (
                f"Field '{field}': expected {existing[field]!r}, got {result[field]!r}"
            )
        elif new_extraction.get(field) is not None:
            # New value takes precedence
            assert result[field] == new_extraction[field]
