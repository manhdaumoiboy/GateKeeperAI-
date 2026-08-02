"""Shared test fixtures cho GateKeeper Agent tests.

Requirement 16.7: Dùng SQLite in-memory, không chạm PostgreSQL thật.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.database import Base
from src.main import app
from src.models.tables import Family, FamilyMember, Pass, User, Visitor

# ===========================================================================
# Async HTTP client fixture (existing)
# ===========================================================================


@pytest_asyncio.fixture
async def client():
    """Async HTTP client for testing API endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ===========================================================================
# Database fixture — SQLite in-memory (Requirement 16.7)
# ===========================================================================


@pytest.fixture
def db_session():
    """SQLite in-memory session cho test.

    Tạo toàn bộ bảng từ Base.metadata, cung cấp session rồi cleanup.
    Dùng check_same_thread=False cho SQLite.
    """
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


# ===========================================================================
# Mock LLM fixture
# ===========================================================================


@pytest.fixture
def mock_llm():
    """Mock ChatOpenAI trả structured output cố định.

    Hỗ trợ cả:
    - mock_llm.ainvoke(...)  → trả AsyncMock với content
    - mock_llm.with_structured_output(schema)  → trả object có .ainvoke()

    Usage in test:
        def test_something(mock_llm):
            # Cấu hình response tuỳ ý:
            # mock_llm.ainvoke.return_value.content = "custom response"
            ...
    """
    mock = MagicMock()

    # Default ainvoke returns an object with .content
    ainvoke_result = MagicMock()
    ainvoke_result.content = "Mocked LLM response"
    mock.ainvoke = AsyncMock(return_value=ainvoke_result)

    # with_structured_output returns a mock that also has .ainvoke
    structured_mock = MagicMock()
    structured_mock.ainvoke = AsyncMock(return_value=MagicMock())
    mock.with_structured_output = MagicMock(return_value=structured_mock)

    return mock


# ===========================================================================
# Sample data fixtures
# ===========================================================================


@pytest.fixture
def sample_resident(db_session: Session) -> dict:
    """Tạo cư dân thuộc 1 căn hộ (A-1203).

    Returns dict chứa user, family, family_member objects và IDs.
    """
    user = User(
        id="resident-1",
        email="resident1@test.com",
        password_hash="hashed_password",
        full_name="Nguyễn Văn A",
        role="resident",
        phone="0901234567",
    )
    db_session.add(user)
    db_session.flush()

    family = Family(
        id="family-1",
        apartment_code="A-1203",
        name="Gia đình Nguyễn",
    )
    db_session.add(family)
    db_session.flush()

    member = FamilyMember(
        id="member-1",
        family_id=family.id,
        user_id=user.id,
    )
    db_session.add(member)
    db_session.flush()
    db_session.commit()

    return {
        "user": user,
        "family": family,
        "member": member,
        "user_id": user.id,
        "apartment_code": "A-1203",
    }


@pytest.fixture
def sample_multi_resident(db_session: Session) -> dict:
    """Tạo cư dân thuộc 2 căn hộ (A-1203, B-0501).

    Returns dict chứa user, families, family_members và IDs.
    """
    user = User(
        id="resident-multi",
        email="multi@test.com",
        password_hash="hashed_password",
        full_name="Trần Thị B",
        role="resident",
        phone="0909876543",
    )
    db_session.add(user)
    db_session.flush()

    family_a = Family(
        id="family-a",
        apartment_code="A-1203",
        name="Gia đình Trần (A)",
    )
    db_session.add(family_a)
    db_session.flush()

    family_b = Family(
        id="family-b",
        apartment_code="B-0501",
        name="Gia đình Trần (B)",
    )
    db_session.add(family_b)
    db_session.flush()

    member_a = FamilyMember(
        id="member-a",
        family_id=family_a.id,
        user_id=user.id,
    )
    db_session.add(member_a)
    db_session.flush()

    member_b = FamilyMember(
        id="member-b",
        family_id=family_b.id,
        user_id=user.id,
    )
    db_session.add(member_b)
    db_session.flush()
    db_session.commit()

    return {
        "user": user,
        "families": [family_a, family_b],
        "members": [member_a, member_b],
        "user_id": user.id,
        "apartment_codes": ["A-1203", "B-0501"],
    }


@pytest.fixture
def sample_active_pass(db_session: Session, sample_resident: dict) -> dict:
    """Tạo pass đang active cho sample_resident.

    Returns dict chứa visitor, pass objects và IDs.
    """
    visitor = Visitor(
        id="visitor-1",
        resident_id=sample_resident["user_id"],
        apartment_code=sample_resident["apartment_code"],
        name="Khách Test",
        visitor_type="guest",
        phone="0912345678",
        note="Khách đến chơi",
    )
    db_session.add(visitor)
    db_session.flush()

    pass_obj = Pass(
        id="pass-1",
        visitor_id=visitor.id,
        token_hash="fake_token_hash_for_test",
        otp_hash="fake_otp_hash_for_test",
        status="active",
        valid_from=datetime.now(UTC),
        valid_until=datetime.now(UTC) + timedelta(days=1),
        max_uses=3,
        use_count=0,
        created_by_agent=True,
    )
    db_session.add(pass_obj)
    db_session.flush()
    db_session.commit()

    return {
        "visitor": visitor,
        "pass": pass_obj,
        "visitor_id": visitor.id,
        "pass_id": pass_obj.id,
    }
