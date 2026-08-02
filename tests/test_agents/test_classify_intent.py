"""Unit tests cho classify_intent node.

Requirements: 1.1, 1.2, 1.4, 16.1
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agents.nodes.classify_intent import classify_intent
from src.models.schemas import IntentClassification


@pytest.fixture
def _mock_llm():
    """Patch get_llm in classify_intent module."""
    with patch("src.agents.nodes.classify_intent.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        structured_mock = MagicMock()
        structured_mock.ainvoke = AsyncMock()
        mock_llm.with_structured_output = MagicMock(return_value=structured_mock)
        mock_get_llm.return_value = mock_llm
        yield structured_mock


class TestClassifyIntentLabels:
    """Test 4 intent labels với mock LLM."""

    @pytest.mark.asyncio
    async def test_create_intent(self, _mock_llm):
        """LLM trả 'create' → state có intent='create'."""
        _mock_llm.ainvoke.return_value = IntentClassification(
            intent="create", confidence=0.95, reasoning="User wants to create a pass"
        )

        state = {"message": "Tạo pass cho anh Nam", "history": []}
        result = await classify_intent(state)

        assert result["intent"] == "create"

    @pytest.mark.asyncio
    async def test_update_intent(self, _mock_llm):
        """LLM trả 'update' → state có intent='update'."""
        _mock_llm.ainvoke.return_value = IntentClassification(
            intent="update", confidence=0.9, reasoning="User wants to update a pass"
        )

        state = {"message": "Gia hạn pass của chị Hoa", "history": []}
        result = await classify_intent(state)

        assert result["intent"] == "update"

    @pytest.mark.asyncio
    async def test_query_intent(self, _mock_llm):
        """LLM trả 'query' → state có intent='query'."""
        _mock_llm.ainvoke.return_value = IntentClassification(
            intent="query", confidence=0.88, reasoning="User wants to check passes"
        )

        state = {"message": "Danh sách pass đang active", "history": []}
        result = await classify_intent(state)

        assert result["intent"] == "query"

    @pytest.mark.asyncio
    async def test_unclear_intent(self, _mock_llm):
        """LLM trả 'unclear' → state có intent='unclear'."""
        _mock_llm.ainvoke.return_value = IntentClassification(
            intent="unclear", confidence=0.5, reasoning="Cannot determine intent"
        )

        state = {"message": "Xin chào", "history": []}
        result = await classify_intent(state)

        assert result["intent"] == "unclear"


class TestClassifyIntentFallback:
    """Test fallback khi LLM trả giá trị ngoài tập hợp lệ."""

    @pytest.mark.asyncio
    async def test_invalid_intent_falls_back_to_unclear(self, _mock_llm):
        """LLM trả giá trị ngoài VALID_INTENTS → normalize thành 'unclear'."""
        # Create a mock result with invalid intent
        mock_result = MagicMock()
        mock_result.intent = "delete"  # not a valid intent
        _mock_llm.ainvoke.return_value = mock_result

        state = {"message": "Xoá tất cả", "history": []}
        result = await classify_intent(state)

        assert result["intent"] == "unclear"

    @pytest.mark.asyncio
    async def test_empty_intent_falls_back_to_unclear(self, _mock_llm):
        """LLM trả intent rỗng → normalize thành 'unclear'."""
        mock_result = MagicMock()
        mock_result.intent = ""
        _mock_llm.ainvoke.return_value = mock_result

        state = {"message": "...", "history": []}
        result = await classify_intent(state)

        assert result["intent"] == "unclear"


class TestClassifyIntentPendingIntent:
    """Test pending_intent được giữ khi tin nhắn unclear (bổ sung thông tin)."""

    @pytest.mark.asyncio
    async def test_keeps_pending_intent_when_not_new_request(self, _mock_llm):
        """Tin nhắn bổ sung (không chứa keyword mới) → giữ intent cũ từ pending_intent."""
        state = {
            "message": "Nguyễn Văn Nam",  # no new-request keywords
            "history": [],
            "pending_intent": {
                "intent": "create",
                "extracted": {"visitor_name": None},
                "missing_fields": ["visitor_name"],
            },
        }

        result = await classify_intent(state)

        # Should keep the pending intent, not call LLM
        assert result["intent"] == "create"
        _mock_llm.ainvoke.assert_not_called()

    @pytest.mark.asyncio
    async def test_overrides_pending_intent_when_new_request(self, _mock_llm):
        """Tin nhắn mới (chứa keyword) → gọi LLM phân loại lại."""
        _mock_llm.ainvoke.return_value = IntentClassification(
            intent="query", confidence=0.9, reasoning="New request"
        )

        state = {
            "message": "Tra cứu pass của tôi",  # "tra cứu" is a new-request keyword
            "history": [],
            "pending_intent": {
                "intent": "create",
                "extracted": {"visitor_name": "Nam"},
                "missing_fields": [],
            },
        }

        result = await classify_intent(state)

        assert result["intent"] == "query"
        _mock_llm.ainvoke.assert_called_once()
