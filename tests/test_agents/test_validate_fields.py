"""Property-based tests for validate_fields conditional edge function.

Feature: gatekeeper-agent
Property 7: validate_fields routing correct based on required fields.
**Validates: Requirements 4.2, 4.6**
"""
from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from src.agents.nodes.validate_fields import validate_fields

# Strategy: each required field is either None or a non-empty string
optional_field = st.one_of(st.none(), st.text(min_size=1, max_size=50))


@settings(max_examples=100)
@given(
    visitor_name=optional_field,
    visitor_type=optional_field,
    apartment_code=optional_field,
)
def test_property7_validate_fields_routing(
    visitor_name: str | None,
    visitor_type: str | None,
    apartment_code: str | None,
):
    """Property 7: For ANY combination of {visitor_name, visitor_type, apartment_code}
    (each can be None or have a value), validate_fields returns 'issue_pass'
    IFF all three are non-None, else 'ask_missing_fields'.

    **Validates: Requirements 4.2, 4.6**
    """
    state = {
        "visitor_name": visitor_name,
        "visitor_type": visitor_type,
        "apartment_code": apartment_code,
    }

    result = validate_fields(state)

    all_present = (
        visitor_name is not None
        and visitor_type is not None
        and apartment_code is not None
    )

    if all_present:
        assert result == "issue_pass", (
            f"Expected 'issue_pass' when all fields present, got '{result}'"
        )
    else:
        assert result == "ask_missing_fields", (
            f"Expected 'ask_missing_fields' when fields missing, got '{result}'"
        )
