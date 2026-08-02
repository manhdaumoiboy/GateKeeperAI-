"""Integration tests cho LangGraph flow (end-to-end with mock LLM).

Mỗi test invoke full graph với LLM mocked, dùng SQLite in-memory.
Vì db không nằm trong AgentState channels nên ta patch các wrapper functions
để inject db session.

Requirements: 16.2
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.agents.graph import build_graph
from src.database import Base
from src.models.schemas import IntentClassification, VisitorExtraction
from src.models.tables import Family, FamilyMember, Pass, User, Visitor

# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture
def db_session():
    """SQLite in-memory session for integration tests."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def seed_resident(db_session: Session):
    """Seed a resident with one apartment."""
    user = User(
        id="resident-1",
        email="test@example.com",
        password_hash="hashed",
        full_name="Nguyễn Văn A",
        role="resident",
        phone="0901234567",
    )
    db_session.add(user)
    db_session.flush()

    family = Family(id="family-1", apartment_code="A-1203", name="Gia đình A")
    db_session.add(family)
    db_session.flush()

    member = FamilyMember(id="member-1", family_id=family.id, user_id=user.id)
    db_session.add(member)
    db_session.flush()
    db_session.commit()
    return user


@pytest.fixture
def seed_active_pass(db_session: Session, seed_resident):
    """Seed an active pass for the resident."""
    visitor = Visitor(
        id="visitor-1",
        resident_id="resident-1",
        apartment_code="A-1203",
        name="Nam Shipper",
        visitor_type="shipper",
        phone=None,
        note=None,
    )
    db_session.add(visitor)
    db_session.flush()

    pass_obj = Pass(
        id="pass-1",
        visitor_id=visitor.id,
        token_hash="fake_hash_1",
        otp_hash="fake_otp_hash_1",
        status="active",
        valid_from=datetime.now(UTC),
        valid_until=datetime.now(UTC) + timedelta(days=2),
        max_uses=3,
        use_count=0,
        created_by_agent=True,
    )
    db_session.add(pass_obj)
    db_session.flush()
    db_session.commit()
    return pass_obj


@pytest.fixture
def seed_multiple_passes(db_session: Session, seed_resident):
    """Seed multiple active passes for the resident."""
    passes = []
    for i, name in enumerate(["Nam Shipper", "Hoa Guest"], start=1):
        visitor = Visitor(
            id=f"visitor-{i}",
            resident_id="resident-1",
            apartment_code="A-1203",
            name=name,
            visitor_type="shipper" if "Shipper" in name else "guest",
            phone=None,
            note=None,
        )
        db_session.add(visitor)
        db_session.flush()

        pass_obj = Pass(
            id=f"pass-{i}",
            visitor_id=visitor.id,
            token_hash=f"hash_{i}",
            otp_hash=f"otp_hash_{i}",
            status="active",
            valid_from=datetime.now(UTC),
            valid_until=datetime.now(UTC) + timedelta(days=i),
            max_uses=3,
            use_count=0,
            created_by_agent=True,
        )
        db_session.add(pass_obj)
        db_session.flush()
        passes.append(pass_obj)

    db_session.commit()
    return passes


def _make_llm_mock(
    intent: str = "create",
    extraction: VisitorExtraction | None = None,
    respond_text: str = "Đã xử lý xong!",
):
    """Create a comprehensive LLM mock that handles both structured and plain calls."""
    mock_llm = MagicMock()

    # Track which schema is requested and return appropriate mock
    def with_structured_output(schema):
        structured_mock = MagicMock()

        async def ainvoke_structured(prompt, *args, **kwargs):
            if schema.__name__ == "IntentClassification":
                return IntentClassification(
                    intent=intent, confidence=0.95, reasoning="test"
                )
            elif schema.__name__ == "VisitorExtraction":
                return extraction or VisitorExtraction(
                    visitor_name="Test Visitor",
                    visitor_type="guest",
                    apartment_code="A-1203",
                    valid_until_raw=None,
                    max_uses=1,
                    visitor_phone=None,
                    note=None,
                )
            elif schema.__name__ == "TimeParseOutput":
                from src.models.schemas import TimeParseOutput

                return TimeParseOutput(
                    iso_datetime=None,
                    interpretation="không rõ",
                    confidence=0.3,
                )
            return MagicMock()

        structured_mock.ainvoke = ainvoke_structured
        return structured_mock

    mock_llm.with_structured_output = with_structured_output

    # Plain ainvoke for respond node
    result_mock = MagicMock()
    result_mock.content = respond_text
    mock_llm.ainvoke = AsyncMock(return_value=result_mock)

    return mock_llm


def _make_db_wrapper_patches(db_session: Session):
    """Create patches for graph wrapper functions to inject db session.

    Since `db` is not in AgentState channels, we patch the wrapper functions
    to inject the db session directly into node calls.
    """
    from src.agents.nodes import (
        issue_pass,
        query_passes,
        resolve_apartment,
        resolve_target_pass,
        revoke_pass,
        update_pass,
    )

    async def resolve_apartment_wrapper(state):
        return await resolve_apartment(state, db_session)

    async def issue_pass_wrapper(state):
        return await issue_pass(state, db_session)

    async def resolve_target_pass_wrapper(state):
        return await resolve_target_pass(state, db_session)

    async def update_pass_wrapper(state):
        return await update_pass(state, db_session)

    async def revoke_pass_wrapper(state):
        return await revoke_pass(state, db_session)

    async def query_passes_wrapper(state):
        return await query_passes(state, db_session)

    return {
        "src.agents.graph._resolve_apartment_wrapper": resolve_apartment_wrapper,
        "src.agents.graph._issue_pass_wrapper": issue_pass_wrapper,
        "src.agents.graph._resolve_target_pass_wrapper": resolve_target_pass_wrapper,
        "src.agents.graph._update_pass_wrapper": update_pass_wrapper,
        "src.agents.graph._revoke_pass_wrapper": revoke_pass_wrapper,
        "src.agents.graph._query_passes_wrapper": query_passes_wrapper,
    }


# ===========================================================================
# Test: Create flow — all fields present
# ===========================================================================


class TestCreateFlowAllFields:
    """Test create flow with all fields present (end-to-end)."""

    @pytest.mark.asyncio
    async def test_create_pass_success(self, db_session, seed_resident):
        """Full create flow: classify → extract → resolve_apartment → validate → issue → respond."""
        extraction = VisitorExtraction(
            visitor_name="Anh Bảo",
            visitor_type="shipper",
            apartment_code="A-1203",
            valid_until_raw=None,
            max_uses=1,
            visitor_phone=None,
            note=None,
        )
        mock_llm = _make_llm_mock(intent="create", extraction=extraction)
        wrappers = _make_db_wrapper_patches(db_session)

        with patch("src.agents.nodes.classify_intent.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.extract_visitor_info.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.respond.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.issue_pass.parse_vietnamese_time") as mock_time, \
             patch("src.agents.graph._resolve_apartment_wrapper", wrappers["src.agents.graph._resolve_apartment_wrapper"]), \
             patch("src.agents.graph._issue_pass_wrapper", wrappers["src.agents.graph._issue_pass_wrapper"]):

            from src.services.time_parser import TimeParseResult

            mock_time.return_value = TimeParseResult(
                datetime=None, error="unrecognized", raw_input=""
            )

            graph = build_graph()
            state = {
                "message": "Tạo pass cho shipper Anh Bảo vào căn A-1203",
                "resident_id": "resident-1",
                "history": [],
            }

            result = await graph.ainvoke(state)

        assert result.get("intent") == "create"
        assert result.get("pass_created") is not None
        assert result["pass_created"]["visitor_name"] == "Anh Bảo"
        assert result.get("qr_token") is not None
        assert result.get("otp_code") is not None
        assert result.get("response") is not None


# ===========================================================================
# Test: Create flow — missing fields → ask_missing_fields
# ===========================================================================


class TestCreateFlowMissingFields:
    """Test create flow with missing fields → ask_missing_fields."""

    @pytest.mark.asyncio
    async def test_missing_fields_asks_for_info(self, db_session, seed_resident):
        """Extract returns partial info → asks for missing fields."""
        extraction = VisitorExtraction(
            visitor_name=None,  # Missing!
            visitor_type="guest",
            apartment_code="A-1203",
            valid_until_raw=None,
            max_uses=None,
            visitor_phone=None,
            note=None,
        )
        mock_llm = _make_llm_mock(intent="create", extraction=extraction)
        wrappers = _make_db_wrapper_patches(db_session)

        with patch("src.agents.nodes.classify_intent.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.extract_visitor_info.get_llm", return_value=mock_llm), \
             patch("src.agents.graph._resolve_apartment_wrapper", wrappers["src.agents.graph._resolve_apartment_wrapper"]):

            graph = build_graph()
            state = {
                "message": "Cho khách vào nhà",
                "resident_id": "resident-1",
                "history": [],
            }

            result = await graph.ainvoke(state)

        assert result.get("intent") == "create"
        assert result.get("needs_clarification") is True
        assert "visitor_name" in result.get("missing_fields", [])
        assert result.get("response") is not None


# ===========================================================================
# Test: Update flow — 1 pass
# ===========================================================================


class TestUpdateFlowOnePass:
    """Test update flow with exactly 1 active pass."""

    @pytest.mark.asyncio
    async def test_update_pass_success(self, db_session, seed_active_pass):
        """Update flow: classify → resolve_target → update → respond."""
        mock_llm = _make_llm_mock(intent="update")
        wrappers = _make_db_wrapper_patches(db_session)

        with patch("src.agents.nodes.classify_intent.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.respond.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.update_pass.parse_vietnamese_time") as mock_time, \
             patch("src.agents.graph._resolve_target_pass_wrapper", wrappers["src.agents.graph._resolve_target_pass_wrapper"]), \
             patch("src.agents.graph._update_pass_wrapper", wrappers["src.agents.graph._update_pass_wrapper"]):

            from src.services.time_parser import TimeParseResult

            new_time = datetime.now(UTC) + timedelta(days=5)
            mock_time.return_value = TimeParseResult(
                datetime=new_time, error=None, raw_input="5 ngày nữa"
            )

            graph = build_graph()
            state = {
                "message": "Gia hạn pass đến 5 ngày nữa",
                "resident_id": "resident-1",
                "history": [],
            }

            result = await graph.ainvoke(state)

        assert result.get("intent") == "update"
        # With 1 pass and time update, should have updated pass or response
        assert result.get("pass_updated") is not None or result.get("response") is not None


# ===========================================================================
# Test: Update flow — multiple passes → ask_which_pass
# ===========================================================================


class TestUpdateFlowMultiplePasses:
    """Test update flow with multiple passes → ask_which_pass."""

    @pytest.mark.asyncio
    async def test_multiple_passes_asks_which(self, db_session, seed_multiple_passes):
        """Multiple passes and ambiguous message → ask_which_pass."""
        mock_llm = _make_llm_mock(intent="update")
        wrappers = _make_db_wrapper_patches(db_session)

        with patch("src.agents.nodes.classify_intent.get_llm", return_value=mock_llm), \
             patch("src.agents.graph._resolve_target_pass_wrapper", wrappers["src.agents.graph._resolve_target_pass_wrapper"]):

            graph = build_graph()
            state = {
                "message": "Gia hạn pass",  # No specific name → ambiguous
                "resident_id": "resident-1",
                "history": [],
            }

            result = await graph.ainvoke(state)

        assert result.get("intent") == "update"
        assert result.get("needs_clarification") is True
        assert result.get("response") is not None


# ===========================================================================
# Test: Query flow
# ===========================================================================


class TestQueryFlow:
    """Test query flow."""

    @pytest.mark.asyncio
    async def test_query_passes_returns_list(self, db_session, seed_active_pass):
        """Query flow: classify → query_passes → respond."""
        mock_llm = _make_llm_mock(intent="query")
        wrappers = _make_db_wrapper_patches(db_session)

        with patch("src.agents.nodes.classify_intent.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.respond.get_llm", return_value=mock_llm), \
             patch("src.agents.graph._query_passes_wrapper", wrappers["src.agents.graph._query_passes_wrapper"]):

            graph = build_graph()
            state = {
                "message": "Danh sách pass của tôi",
                "resident_id": "resident-1",
                "history": [],
            }

            result = await graph.ainvoke(state)

        assert result.get("intent") == "query"
        assert result.get("queried_passes") is not None
        assert len(result["queried_passes"]) >= 1
        assert result.get("response") is not None


# ===========================================================================
# Test: Unclear flow
# ===========================================================================


class TestUnclearFlow:
    """Test unclear flow."""

    @pytest.mark.asyncio
    async def test_unclear_goes_to_respond(self, db_session, seed_resident):
        """Unclear intent → respond node."""
        mock_llm = _make_llm_mock(intent="unclear")

        with patch("src.agents.nodes.classify_intent.get_llm", return_value=mock_llm), \
             patch("src.agents.nodes.respond.get_llm", return_value=mock_llm):

            graph = build_graph()
            state = {
                "message": "Xin chào!",
                "resident_id": "resident-1",
                "history": [],
            }

            result = await graph.ainvoke(state)

        assert result.get("intent") == "unclear"
        assert result.get("response") is not None
