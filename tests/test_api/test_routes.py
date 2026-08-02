"""Unit tests cho API routes.

Requirements: 14.1, 14.2, 14.4, 14.5, 10.6, 10.7
"""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

# ===========================================================================
# Test: POST /api/v1/chat success
# ===========================================================================


class TestChatEndpoint:
    """Tests cho POST /api/v1/chat."""

    @pytest.mark.asyncio
    async def test_chat_success(self, client):
        """POST /api/v1/chat thành công với mock graph."""
        mock_result = {
            "intent": "create",
            "response": "Đã tạo pass cho khách.",
            "needs_clarification": False,
            "missing_fields": [],
            "error_code": None,
            "pass_created": None,
            "pass_updated": None,
            "queried_passes": None,
            "qr_token": None,
            "otp_code": None,
        }

        mock_graph = AsyncMock()
        mock_graph.ainvoke.return_value = mock_result

        with patch("src.api.routes.build_graph", return_value=mock_graph):
            response = await client.post(
                "/api/v1/chat",
                json={"message": "Tạo pass cho Nam"},
                headers={
                    "X-Resident-Id": "resident-1",
                    "X-Role": "resident",
                    "X-Full-Name": "Test User",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "create"
        assert data["response"] == "Đã tạo pass cho khách."
        assert "conversation_id" in data

    @pytest.mark.asyncio
    async def test_chat_with_conversation_id(self, client):
        """POST /api/v1/chat with existing conversation_id preserves it."""
        mock_result = {
            "intent": "unclear",
            "response": "Xin chào!",
            "needs_clarification": False,
            "missing_fields": [],
            "error_code": None,
            "pass_created": None,
            "pass_updated": None,
            "queried_passes": None,
            "qr_token": None,
            "otp_code": None,
        }

        mock_graph = AsyncMock()
        mock_graph.ainvoke.return_value = mock_result

        with patch("src.api.routes.build_graph", return_value=mock_graph):
            response = await client.post(
                "/api/v1/chat",
                json={
                    "message": "Xin chào",
                    "conversation_id": "test-conv-123",
                },
                headers={
                    "X-Resident-Id": "resident-1",
                    "X-Role": "resident",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == "test-conv-123"


# ===========================================================================
# Test: 401 when missing X-Resident-Id
# ===========================================================================


class TestAuthErrors:
    """Tests cho authentication/authorization errors."""

    @pytest.mark.asyncio
    async def test_401_missing_resident_id(self, client):
        """Missing X-Resident-Id header → 401."""
        response = await client.post(
            "/api/v1/chat",
            json={"message": "Hello"},
            # No X-Resident-Id header
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "unauthorized"

    @pytest.mark.asyncio
    async def test_403_wrong_role(self, client):
        """Role != resident → 403."""
        response = await client.post(
            "/api/v1/chat",
            json={"message": "Hello"},
            headers={
                "X-Resident-Id": "resident-1",
                "X-Role": "admin",  # not "resident"
            },
        )

        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "forbidden"


# ===========================================================================
# Test: 422 when body is invalid
# ===========================================================================


class TestValidationErrors:
    """Tests cho request body validation."""

    @pytest.mark.asyncio
    async def test_422_empty_message(self, client):
        """Empty message violates min_length=1 → 422."""
        response = await client.post(
            "/api/v1/chat",
            json={"message": ""},
            headers={
                "X-Resident-Id": "resident-1",
                "X-Role": "resident",
            },
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_422_missing_message(self, client):
        """Missing message field → 422."""
        response = await client.post(
            "/api/v1/chat",
            json={},
            headers={
                "X-Resident-Id": "resident-1",
                "X-Role": "resident",
            },
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_422_invalid_body(self, client):
        """Non-JSON body → 422."""
        response = await client.post(
            "/api/v1/chat",
            content="not json",
            headers={
                "X-Resident-Id": "resident-1",
                "X-Role": "resident",
                "Content-Type": "application/json",
            },
        )

        assert response.status_code == 422


# ===========================================================================
# Test: GET /api/v1/agent/health
# ===========================================================================


class TestHealthEndpoint:
    """Tests cho GET /api/v1/agent/health."""

    @pytest.mark.asyncio
    async def test_agent_health(self, client):
        """GET /api/v1/agent/health returns status, model, and graph info."""
        response = await client.get("/api/v1/agent/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "model" in data
        assert "graph_nodes" in data
        assert "database" in data
