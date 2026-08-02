"""Unit tests cho extract_visitor_info node.

Requirements: 2.1, 2.6, 2.7, 16.1
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agents.nodes.extract_visitor_info import extract_visitor_info
from src.models.schemas import VisitorExtraction


@pytest.fixture
def _mock_llm():
    """Patch get_llm in extract_visitor_info module."""
    with patch("src.agents.nodes.extract_visitor_info.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        structured_mock = MagicMock()
        structured_mock.ainvoke = AsyncMock()
        mock_llm.with_structured_output = MagicMock(return_value=structured_mock)
        mock_get_llm.return_value = mock_llm
        yield structured_mock


class TestExtractFullFields:
    """Test trích xuất đầy đủ trường với mock LLM."""

    @pytest.mark.asyncio
    async def test_extracts_all_fields(self, _mock_llm):
        """LLM trả đủ trường → state chứa đầy đủ thông tin đã chuẩn hoá."""
        _mock_llm.ainvoke.return_value = VisitorExtraction(
            visitor_name="Nguyễn Văn Nam",
            visitor_type="shipper",
            apartment_code="a-1203",
            valid_until_raw="7h tối nay",
            max_uses=2,
            visitor_phone="0901234567",
            note="Giao hàng Shopee",
        )

        state = {
            "message": "Cho shipper Nam vào căn a-1203 lúc 7h tối, 2 lần",
            "history": [],
        }
        result = await extract_visitor_info(state)

        assert result["visitor_name"] == "Nguyễn Văn Nam"
        assert result["visitor_type"] == "shipper"
        assert result["apartment_code"] == "A-1203"  # normalized to upper
        assert result["valid_until_raw"] == "7h tối nay"
        assert result["max_uses"] == 2
        assert result["visitor_phone"] == "0901234567"
        assert result["note"] == "Giao hàng Shopee"


class TestExtractMerge:
    """Test merge: giá trị cũ được giữ khi giá trị mới là None."""

    @pytest.mark.asyncio
    async def test_merge_keeps_old_values_when_new_is_none(self, _mock_llm):
        """Trường mới None + trường cũ có giá trị → giữ cũ."""
        _mock_llm.ainvoke.return_value = VisitorExtraction(
            visitor_name=None,  # new is None
            visitor_type="guest",  # new value
            apartment_code=None,  # new is None
            valid_until_raw=None,
            max_uses=None,
            visitor_phone=None,
            note=None,
        )

        state = {
            "message": "Khách đến chơi",
            "history": [],
            "pending_intent": {
                "intent": "create",
                "extracted": {
                    "visitor_name": "Trần Thị Hoa",
                    "visitor_type": None,
                    "apartment_code": "B-0501",
                },
            },
        }
        result = await extract_visitor_info(state)

        # Old values kept
        assert result["visitor_name"] == "Trần Thị Hoa"
        assert result["apartment_code"] == "B-0501"
        # New value applied
        assert result["visitor_type"] == "guest"

    @pytest.mark.asyncio
    async def test_merge_new_values_override_old(self, _mock_llm):
        """Trường mới có giá trị → ghi đè cũ."""
        _mock_llm.ainvoke.return_value = VisitorExtraction(
            visitor_name="Nguyễn Văn B",
            visitor_type="helper",
            apartment_code="c-0801",
            valid_until_raw=None,
            max_uses=None,
            visitor_phone=None,
            note=None,
        )

        state = {
            "message": "Thợ sửa ống nước Nguyễn Văn B, căn C-0801",
            "history": [],
            "pending_intent": {
                "intent": "create",
                "extracted": {
                    "visitor_name": "Trần Thị Hoa",
                    "visitor_type": "guest",
                    "apartment_code": "A-1203",
                },
            },
        }
        result = await extract_visitor_info(state)

        assert result["visitor_name"] == "Nguyễn Văn B"
        assert result["visitor_type"] == "helper"
        assert result["apartment_code"] == "C-0801"


class TestExtractRetry:
    """Test retry khi schema mismatch (lần 1 lỗi, lần 2 thành công)."""

    @pytest.mark.asyncio
    async def test_retry_on_schema_mismatch(self, _mock_llm):
        """Lần gọi đầu raise exception, lần 2 thành công → trả kết quả."""
        _mock_llm.ainvoke.side_effect = [
            Exception("Schema mismatch: unexpected format"),
            VisitorExtraction(
                visitor_name="Phạm Văn C",
                visitor_type="guest",
                apartment_code="d-0102",
                valid_until_raw=None,
                max_uses=None,
                visitor_phone=None,
                note=None,
            ),
        ]

        state = {
            "message": "Bạn tôi tên Phạm Văn C, căn D-0102",
            "history": [],
        }
        result = await extract_visitor_info(state)

        assert result["visitor_name"] == "Phạm Văn C"
        assert result["apartment_code"] == "D-0102"
        assert _mock_llm.ainvoke.call_count == 2

    @pytest.mark.asyncio
    async def test_both_retries_fail_returns_error(self, _mock_llm):
        """Cả 2 lần đều lỗi → trả error_code extraction_failed."""
        _mock_llm.ainvoke.side_effect = [
            Exception("Error 1"),
            Exception("Error 2"),
        ]

        state = {
            "message": "Cho khách vào nhà",
            "history": [],
        }
        result = await extract_visitor_info(state)

        assert result.get("error_code") == "extraction_failed"
