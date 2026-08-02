"""Property-based tests for response length enforcement.

Feature: gatekeeper-agent
Property 17: Response never exceeds 500 characters.
**Validates: Requirements 12.4**
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src.agents.nodes.respond import MAX_RESPONSE_LENGTH, respond


@settings(max_examples=100)
@given(
    llm_output=st.text(min_size=0, max_size=2000),
    intent=st.sampled_from(["create", "update", "query", "unclear"]),
    error_code=st.one_of(st.none(), st.text(min_size=1, max_size=30)),
)
@pytest.mark.asyncio
async def test_property17_response_never_exceeds_500_chars(
    llm_output: str, intent: str, error_code: str | None
):
    """Property 17: For ANY combination of state values, the respond node
    (with mocked LLM returning various length strings) should produce
    response with len <= 500 chars.

    **Validates: Requirements 12.4**
    """
    # Build a minimal state
    state = {
        "message": "test message",
        "resident_id": "user-1",
        "intent": intent,
        "error_code": error_code,
        "history": [],
    }

    # Mock LLM to return the arbitrary-length string
    mock_llm_result = MagicMock()
    mock_llm_result.content = llm_output

    mock_llm = MagicMock()
    mock_llm.ainvoke = AsyncMock(return_value=mock_llm_result)

    with patch("src.agents.nodes.respond.get_llm", return_value=mock_llm):
        result = await respond(state)

    assert len(result["response"]) <= MAX_RESPONSE_LENGTH
