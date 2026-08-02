"""Property-based tests for pass_tools.

Feature: gatekeeper-agent
Properties 10, 11, 12, 14: Ownership enforcement, revoke idempotent,
query validity, max_uses validation.
**Validates: Requirements 10.3, 10.4, 8.4, 9.1, 9.5, 7.7**
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.agents.tools.pass_tools import (
    list_active_passes,
    revoke_pass,
    update_pass_tool,
)
from src.database import Base
from src.models.tables import Family, FamilyMember, Pass, User, Visitor

# ===========================================================================
# Fixtures / helpers
# ===========================================================================


@pytest.fixture
def db_session():
    """SQLite in-memory session for PBT tests."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _make_db():
    """Create a fresh in-memory DB session (for use inside hypothesis tests)."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


def _seed_resident(db: Session, user_id: str, email: str) -> None:
    user = User(
        id=user_id,
        email=email,
        password_hash="hashed",
        full_name="Test User",
        role="resident",
        phone="0900000000",
    )
    db.add(user)
    db.flush()


def _seed_apartment(db: Session, family_id: str, apartment_code: str, user_id: str) -> None:
    family = Family(id=family_id, apartment_code=apartment_code)
    db.add(family)
    db.flush()
    member = FamilyMember(family_id=family_id, user_id=user_id)
    db.add(member)
    db.flush()


def _seed_pass(
    db: Session,
    resident_id: str,
    apartment_code: str,
    visitor_name: str = "Khách",
    status: str = "active",
    valid_until: datetime | None = None,
    max_uses: int = 3,
    use_count: int = 0,
) -> Pass:
    visitor = Visitor(
        resident_id=resident_id,
        apartment_code=apartment_code,
        name=visitor_name,
        visitor_type="guest",
    )
    db.add(visitor)
    db.flush()

    if valid_until is None:
        valid_until = datetime.now(UTC) + timedelta(days=1)

    pass_obj = Pass(
        visitor_id=visitor.id,
        token_hash=f"hash_{visitor_name}_{id(visitor)}",
        otp_hash=f"otp_{visitor_name}_{id(visitor)}",
        status=status,
        valid_from=datetime.now(UTC),
        valid_until=valid_until,
        max_uses=max_uses,
        use_count=use_count,
        created_by_agent=True,
    )
    db.add(pass_obj)
    db.flush()
    return pass_obj


# ===========================================================================
# Property 10: Ownership enforcement
# ===========================================================================


@settings(max_examples=50)
@given(
    new_max_uses=st.integers(min_value=1, max_value=100),
)
def test_property10_ownership_enforcement_update(new_max_uses: int):
    """Property 10: update with wrong resident_id returns error, DB unchanged.

    **Validates: Requirements 10.3, 10.4**
    """
    db = _make_db()
    try:
        # Setup: two residents, pass belongs to user-A
        _seed_resident(db, "user-A", "a@test.com")
        _seed_resident(db, "user-B", "b@test.com")
        _seed_apartment(db, "fam-A", "APT-A", "user-A")
        _seed_apartment(db, "fam-B", "APT-B", "user-B")
        pass_obj = _seed_pass(db, "user-A", "APT-A", visitor_name="Guest-A")
        db.commit()

        original_max_uses = pass_obj.max_uses

        # user-B tries to update user-A's pass
        result = update_pass_tool(
            db=db,
            resident_id="user-B",
            pass_id=pass_obj.id,
            updates={"max_uses": new_max_uses},
        )

        assert result.error == "pass_not_owned"
        assert result.pass_data is None

        # DB unchanged
        db.refresh(pass_obj)
        assert pass_obj.max_uses == original_max_uses
    finally:
        db.close()


@settings(max_examples=50)
@given(
    _dummy=st.integers(min_value=0, max_value=100),
)
def test_property10_ownership_enforcement_revoke(_dummy: int):
    """Property 10: revoke with wrong resident_id returns error, DB unchanged.

    **Validates: Requirements 10.3, 10.4**
    """
    db = _make_db()
    try:
        _seed_resident(db, "user-A", "a@test.com")
        _seed_resident(db, "user-B", "b@test.com")
        _seed_apartment(db, "fam-A", "APT-A", "user-A")
        _seed_apartment(db, "fam-B", "APT-B", "user-B")
        pass_obj = _seed_pass(db, "user-A", "APT-A", visitor_name="Guest-A")
        db.commit()

        # user-B tries to revoke user-A's pass
        result = revoke_pass(db=db, resident_id="user-B", pass_id=pass_obj.id)

        assert result.success is False
        assert result.error == "pass_not_owned"

        # DB unchanged
        db.refresh(pass_obj)
        assert pass_obj.status == "active"
    finally:
        db.close()


# ===========================================================================
# Property 11: Revoke is idempotent
# ===========================================================================


@settings(max_examples=50)
@given(
    _dummy=st.integers(min_value=0, max_value=100),
)
def test_property11_revoke_idempotent(_dummy: int):
    """Property 11: Calling revoke twice gives same result.

    **Validates: Requirements 8.4**
    """
    db = _make_db()
    try:
        _seed_resident(db, "user-1", "user@test.com")
        _seed_apartment(db, "fam-1", "APT-1", "user-1")
        pass_obj = _seed_pass(db, "user-1", "APT-1", visitor_name="Guest")
        db.commit()

        # First revoke
        result1 = revoke_pass(db=db, resident_id="user-1", pass_id=pass_obj.id)
        assert result1.success is True

        db.refresh(pass_obj)
        status_after_first = pass_obj.status

        # Second revoke
        result2 = revoke_pass(db=db, resident_id="user-1", pass_id=pass_obj.id)
        assert result2.success is True
        assert result2.already_revoked is True

        # DB state unchanged after second call
        db.refresh(pass_obj)
        assert pass_obj.status == status_after_first
        assert pass_obj.status == "revoked"
    finally:
        db.close()


# ===========================================================================
# Property 12: list_active_passes only returns valid passes
# ===========================================================================


@settings(max_examples=50)
@given(
    num_active=st.integers(min_value=0, max_value=5),
    num_expired=st.integers(min_value=0, max_value=3),
    num_revoked=st.integers(min_value=0, max_value=3),
    num_used_up=st.integers(min_value=0, max_value=3),
    num_other_resident=st.integers(min_value=0, max_value=3),
)
def test_property12_list_only_valid_passes(
    num_active: int,
    num_expired: int,
    num_revoked: int,
    num_used_up: int,
    num_other_resident: int,
):
    """Property 12: list_active_passes only returns passes with status=active,
    not expired, use_count < max_uses, max 50, sorted by valid_until ASC.

    **Validates: Requirements 9.1, 9.5**
    """
    db = _make_db()
    try:
        _seed_resident(db, "user-1", "user1@test.com")
        _seed_resident(db, "user-2", "user2@test.com")
        _seed_apartment(db, "fam-1", "APT-1", "user-1")
        _seed_apartment(db, "fam-2", "APT-2", "user-2")

        now = datetime.now(UTC)

        # Active passes for user-1
        for i in range(num_active):
            _seed_pass(
                db, "user-1", "APT-1",
                visitor_name=f"Active-{i}",
                status="active",
                valid_until=now + timedelta(days=i + 1),
                max_uses=3,
                use_count=0,
            )

        # Expired passes for user-1
        for i in range(num_expired):
            _seed_pass(
                db, "user-1", "APT-1",
                visitor_name=f"Expired-{i}",
                status="active",
                valid_until=now - timedelta(hours=1),
                max_uses=3,
                use_count=0,
            )

        # Revoked passes for user-1
        for i in range(num_revoked):
            _seed_pass(
                db, "user-1", "APT-1",
                visitor_name=f"Revoked-{i}",
                status="revoked",
                valid_until=now + timedelta(days=1),
                max_uses=3,
                use_count=0,
            )

        # Used-up passes for user-1
        for i in range(num_used_up):
            _seed_pass(
                db, "user-1", "APT-1",
                visitor_name=f"UsedUp-{i}",
                status="active",
                valid_until=now + timedelta(days=1),
                max_uses=2,
                use_count=2,
            )

        # Other resident's passes
        for i in range(num_other_resident):
            _seed_pass(
                db, "user-2", "APT-2",
                visitor_name=f"OtherResident-{i}",
                status="active",
                valid_until=now + timedelta(days=1),
                max_uses=3,
                use_count=0,
            )

        db.commit()

        # Query
        result = list_active_passes(db, "user-1")

        # Only active passes returned
        assert len(result) == num_active
        assert len(result) <= 50

        # All returned passes are valid
        for p in result:
            assert p["status"] == "active"

        # Sorted by valid_until ASC
        for i in range(len(result) - 1):
            assert result[i]["valid_until"] <= result[i + 1]["valid_until"]
    finally:
        db.close()


# ===========================================================================
# Property 14: max_uses update < use_count is rejected
# ===========================================================================


@settings(max_examples=50)
@given(
    use_count=st.integers(min_value=1, max_value=50),
    delta=st.integers(min_value=1, max_value=20),
)
def test_property14_max_uses_below_use_count_rejected(use_count: int, delta: int):
    """Property 14: max_uses update < use_count is rejected.

    **Validates: Requirements 7.7**
    """
    db = _make_db()
    try:
        _seed_resident(db, "user-1", "user@test.com")
        _seed_apartment(db, "fam-1", "APT-1", "user-1")
        pass_obj = _seed_pass(
            db, "user-1", "APT-1",
            visitor_name="Guest",
            max_uses=use_count + 10,  # ensure max_uses > use_count initially
            use_count=use_count,
        )
        db.commit()

        # Try to update max_uses to something less than use_count
        new_max_uses = use_count - delta  # guaranteed < use_count
        result = update_pass_tool(
            db=db,
            resident_id="user-1",
            pass_id=pass_obj.id,
            updates={"max_uses": new_max_uses},
        )

        assert result.error == "max_uses_below_use_count"
        assert result.pass_data is None

        # DB unchanged
        db.refresh(pass_obj)
        assert pass_obj.max_uses == use_count + 10
    finally:
        db.close()
