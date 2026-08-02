"""Tests for src/services/time_parser.py.

Covers unit tests for parse_vietnamese_time with mocked LLM responses.
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import pytest

from src.models.schemas import TimeParseOutput
from src.services.time_parser import TimeParseResult, parse_vietnamese_time

TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def _make_time_parse_output(
    iso_datetime: str | None = None,
    interpretation: str = "test",
    confidence: float = 0.9,
) -> TimeParseOutput:
    return TimeParseOutput(
        iso_datetime=iso_datetime,
        interpretation=interpretation,
        confidence=confidence,
    )


def _patch_llm(mock_output):
    """Create a properly configured mock for the LLM chain."""
    mock_get_llm = patch("src.services.time_parser.get_llm")
    return mock_get_llm, mock_output


class TestParseVietnameseTimeValid:
    """Test valid time parsing scenarios."""

    @pytest.mark.asyncio
    async def test_valid_future_time(self):
        """A valid future datetime should return no error."""
        now = datetime.now(TZ)
        future_dt = now + timedelta(hours=3)
        iso_str = future_dt.isoformat()

        mock_output = _make_time_parse_output(iso_datetime=iso_str, confidence=0.95)

        # Mock the structured LLM chain
        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("trong 3 tiếng")

        assert isinstance(result, TimeParseResult)
        assert result.error is None
        assert result.datetime is not None
        assert result.datetime.tzinfo is not None
        assert result.raw_input == "trong 3 tiếng"

    @pytest.mark.asyncio
    async def test_valid_time_within_30_days(self):
        """A time within 30 days should be accepted."""
        now = datetime.now(TZ)
        future_dt = now + timedelta(days=15)
        iso_str = future_dt.isoformat()

        mock_output = _make_time_parse_output(iso_datetime=iso_str, confidence=0.9)

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("15 ngày nữa")

        assert result.error is None
        assert result.datetime is not None


class TestParseVietnameseTimePast:
    """Test past time detection."""

    @pytest.mark.asyncio
    async def test_past_time_returns_error(self):
        """A datetime in the past should return past_time error."""
        now = datetime.now(TZ)
        past_dt = now - timedelta(hours=2)
        iso_str = past_dt.isoformat()

        mock_output = _make_time_parse_output(iso_datetime=iso_str, confidence=0.9)

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("2 tiếng trước")

        assert result.error == "past_time"
        assert result.datetime is not None
        assert result.raw_input == "2 tiếng trước"


class TestParseVietnameseTimeOutOfRange:
    """Test out-of-range time detection."""

    @pytest.mark.asyncio
    async def test_beyond_30_days_returns_error(self):
        """A datetime more than 30 days in the future should return out_of_range."""
        now = datetime.now(TZ)
        far_future = now + timedelta(days=45)
        iso_str = far_future.isoformat()

        mock_output = _make_time_parse_output(iso_datetime=iso_str, confidence=0.9)

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("45 ngày nữa")

        assert result.error == "out_of_range"
        assert result.datetime is not None


class TestParseVietnameseTimeUnrecognized:
    """Test unrecognized time expressions."""

    @pytest.mark.asyncio
    async def test_llm_returns_null_iso_datetime(self):
        """When LLM can't parse, iso_datetime is None → unrecognized."""
        mock_output = _make_time_parse_output(
            iso_datetime=None,
            interpretation="Không hiểu",
            confidence=0.1,
        )

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("abc xyz")

        assert result.error == "unrecognized"
        assert result.datetime is None

    @pytest.mark.asyncio
    async def test_low_confidence_returns_unrecognized(self):
        """When confidence < 0.3, treat as unrecognized."""
        now = datetime.now(TZ)
        future_dt = now + timedelta(hours=1)

        mock_output = _make_time_parse_output(
            iso_datetime=future_dt.isoformat(),
            confidence=0.2,
        )

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("something unclear")

        assert result.error == "unrecognized"
        assert result.datetime is None

    @pytest.mark.asyncio
    async def test_llm_exception_returns_unrecognized(self):
        """When LLM raises an exception, treat as unrecognized."""
        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(side_effect=Exception("LLM error"))

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("lỗi gì đó")

        assert result.error == "unrecognized"
        assert result.datetime is None

    @pytest.mark.asyncio
    async def test_invalid_iso_string_returns_unrecognized(self):
        """When LLM returns invalid ISO string, treat as unrecognized."""
        mock_output = _make_time_parse_output(
            iso_datetime="not-a-date",
            confidence=0.9,
        )

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time("invalid")

        assert result.error == "unrecognized"
        assert result.datetime is None


class TestParseVietnameseTimeReferenceTime:
    """Test reference_time parameter handling."""

    @pytest.mark.asyncio
    async def test_custom_reference_time(self):
        """Custom reference_time should be used instead of now()."""
        now = datetime.now(TZ)
        ref_time = now + timedelta(hours=1)
        future_dt = now + timedelta(hours=5)
        iso_str = future_dt.isoformat()

        mock_output = _make_time_parse_output(iso_datetime=iso_str, confidence=0.9)

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time(
                "5 tiếng nữa", reference_time=ref_time
            )

        assert result.error is None
        assert result.datetime is not None

    @pytest.mark.asyncio
    async def test_naive_reference_time_gets_timezone(self):
        """A naive reference_time should get Asia/Ho_Chi_Minh timezone applied."""
        now = datetime.now(TZ)
        ref_time_naive = now.replace(tzinfo=None)  # naive version of now
        future_dt = now + timedelta(hours=5)
        iso_str = future_dt.isoformat()

        mock_output = _make_time_parse_output(iso_datetime=iso_str, confidence=0.9)

        mock_chain = AsyncMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_output)

        mock_llm_instance = MagicMock()
        mock_llm_instance.with_structured_output = MagicMock(
            return_value=mock_chain
        )

        with patch("src.services.time_parser.get_llm", return_value=mock_llm_instance):
            result = await parse_vietnamese_time(
                "3 giờ chiều", reference_time=ref_time_naive
            )

        assert result.error is None
        assert result.datetime is not None
        assert result.datetime.tzinfo is not None
