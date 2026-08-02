"""Property-based tests for time parser validation logic.

Feature: gatekeeper-agent
Properties 5, 6: Time round-trip and time validation.
**Validates: Requirements 3.1, 3.3, 3.6, 16.4**

NOTE: Since the actual parser uses LLM, we test the validation logic directly
by constructing TimeParseResult with known datetimes and verifying the validation
outcomes. We mock the LLM to return controlled ISO datetime strings.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src.services.time_parser import parse_vietnamese_time

TZ_HCM = ZoneInfo("Asia/Ho_Chi_Minh")


# ===========================================================================
# Property 5: Time round-trip (validation logic for valid future times)
# ===========================================================================


@settings(max_examples=50)
@given(
    hours_ahead=st.integers(min_value=1, max_value=24 * 29),  # 1 hour to 29 days
)
@pytest.mark.asyncio
async def test_property5_valid_future_time_passes_validation(hours_ahead: int):
    """Property 5: A valid future datetime within 30 days passes validation.

    We mock LLM to return the datetime as ISO string and verify parse_vietnamese_time
    returns no error.

    **Validates: Requirements 3.1, 16.4**
    """
    now = datetime.now(TZ_HCM)
    target_dt = now + timedelta(hours=hours_ahead)
    iso_str = target_dt.isoformat()

    # Mock LLM to return the target datetime
    mock_result = MagicMock()
    mock_result.iso_datetime = iso_str
    mock_result.interpretation = "test"
    mock_result.confidence = 0.9

    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(return_value=mock_result)

    mock_llm = MagicMock()
    mock_llm.with_structured_output = MagicMock(return_value=mock_structured_llm)

    with patch("src.services.time_parser.get_llm", return_value=mock_llm):
        result = await parse_vietnamese_time("trong vài giờ", reference_time=now)

    assert result.error is None
    assert result.datetime is not None


# ===========================================================================
# Property 6: Time validation — past times and out-of-range
# ===========================================================================


@settings(max_examples=50)
@given(
    hours_ago=st.integers(min_value=1, max_value=1000),
)
@pytest.mark.asyncio
async def test_property6_past_time_gives_error(hours_ago: int):
    """Property 6: Any datetime <= now() gives 'past_time' error.

    **Validates: Requirements 3.3, 3.6**
    """
    now = datetime.now(TZ_HCM)
    past_dt = now - timedelta(hours=hours_ago)
    iso_str = past_dt.isoformat()

    mock_result = MagicMock()
    mock_result.iso_datetime = iso_str
    mock_result.interpretation = "test"
    mock_result.confidence = 0.9

    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(return_value=mock_result)

    mock_llm = MagicMock()
    mock_llm.with_structured_output = MagicMock(return_value=mock_structured_llm)

    with patch("src.services.time_parser.get_llm", return_value=mock_llm):
        result = await parse_vietnamese_time("hôm qua", reference_time=now)

    assert result.error == "past_time"


@settings(max_examples=50)
@given(
    days_ahead=st.integers(min_value=31, max_value=365),
)
@pytest.mark.asyncio
async def test_property6_out_of_range_time_gives_error(days_ahead: int):
    """Property 6: Any datetime > now+30days gives 'out_of_range' error.

    **Validates: Requirements 3.3, 3.6**
    """
    now = datetime.now(TZ_HCM)
    future_dt = now + timedelta(days=days_ahead)
    iso_str = future_dt.isoformat()

    mock_result = MagicMock()
    mock_result.iso_datetime = iso_str
    mock_result.interpretation = "test"
    mock_result.confidence = 0.9

    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(return_value=mock_result)

    mock_llm = MagicMock()
    mock_llm.with_structured_output = MagicMock(return_value=mock_structured_llm)

    with patch("src.services.time_parser.get_llm", return_value=mock_llm):
        result = await parse_vietnamese_time("rất lâu nữa", reference_time=now)

    assert result.error == "out_of_range"
