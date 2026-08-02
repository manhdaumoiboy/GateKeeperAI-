"""Unit tests cho pass_tools: create, list, update, revoke."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.agents.tools.pass_tools import (
    create_visitor_pass,
    list_active_passes,
    revoke_pass,
    update_pass_tool,
)
from src.database import Base
from src.models.tables import Family, FamilyMember, Pass, User, Visitor


@pytest.fixture
def db_session():
    """SQLite in-memory session cho test (Requirement 16.7)."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def _seed_resident(db: Session, user_id: str = "user-1", email: str = "a@test.com") -> User:
    user = User(
        id=user_id,
        email=email,
        password_hash="hashed",
        full_name="Cư dân Test",
        role="resident",
        phone="0900000000",
    )
    db.add(user)
    db.flush()
    return user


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
    visitor_name: str = "Khách Test",
    status: str = "active",
    valid_until: datetime | None = None,
    max_uses: int = 1,
    use_count: int = 0,
) -> Pass:
    """Seed a visitor + pass directly for testing."""
    visitor = Visitor(
        resident_id=resident_id,
        apartment_code=apartment_code,
        name=visitor_name,
        visitor_type="guest",
        phone=None,
        note=None,
    )
    db.add(visitor)
    db.flush()

    if valid_until is None:
        valid_until = datetime.now(UTC) + timedelta(days=1)

    pass_obj = Pass(
        visitor_id=visitor.id,
        token_hash="hash_" + visitor_name,
        otp_hash="otp_hash_" + visitor_name,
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
# Tests: create_visitor_pass
# ===========================================================================


class TestCreateVisitorPass:
    """Tests cho create_visitor_pass."""

    def test_success_creates_visitor_and_pass(self, db_session: Session):
        """Tạo thành công visitor + pass, trả token + OTP."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        db_session.commit()

        valid_until = datetime.now(UTC) + timedelta(days=1)
        result = create_visitor_pass(
            db=db_session,
            resident_id="user-1",
            visitor_name="Nam",
            visitor_type="shipper",
            apartment_code="A-1203",
            valid_until=valid_until,
        )

        assert result.error is None
        assert result.pass_data is not None
        assert result.pass_data["visitor_name"] == "Nam"
        assert result.pass_data["visitor_type"] == "shipper"
        assert result.pass_data["apartment_code"] == "A-1203"
        assert result.pass_data["status"] == "active"
        assert result.pass_data["max_uses"] == 1
        assert result.pass_data["use_count"] == 0
        assert result.qr_token is not None
        assert result.otp_code is not None
        assert len(result.otp_code) == 6

    def test_apartment_not_owned_returns_error(self, db_session: Session):
        """Apartment không thuộc resident → error apartment_not_owned."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        db_session.commit()

        result = create_visitor_pass(
            db=db_session,
            resident_id="user-1",
            visitor_name="Nam",
            visitor_type="shipper",
            apartment_code="B-9999",
            valid_until=datetime.now(UTC) + timedelta(days=1),
        )

        assert result.error == "apartment_not_owned"
        assert result.pass_data is None

    def test_used_defaults_reported(self, db_session: Session):
        """Khi dùng max_uses=1 default, trả used_defaults."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        db_session.commit()

        result = create_visitor_pass(
            db=db_session,
            resident_id="user-1",
            visitor_name="Hoa",
            visitor_type="guest",
            apartment_code="A-1203",
            valid_until=datetime.now(UTC) + timedelta(hours=5),
        )

        assert result.error is None
        assert result.used_defaults == {"max_uses": 1}

    def test_custom_max_uses_no_default_reported(self, db_session: Session):
        """Khi max_uses != 1, used_defaults là None."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        db_session.commit()

        result = create_visitor_pass(
            db=db_session,
            resident_id="user-1",
            visitor_name="Hoa",
            visitor_type="guest",
            apartment_code="A-1203",
            valid_until=datetime.now(UTC) + timedelta(hours=5),
            max_uses=3,
        )

        assert result.error is None
        assert result.used_defaults is None


# ===========================================================================
# Tests: list_active_passes
# ===========================================================================


class TestListActivePasses:
    """Tests cho list_active_passes."""

    def test_returns_active_passes_for_resident(self, db_session: Session):
        """Trả pass active của cư dân."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam")
        db_session.commit()

        result = list_active_passes(db_session, "user-1")
        assert len(result) == 1
        assert result[0]["visitor_name"] == "Nam"

    def test_excludes_expired_passes(self, db_session: Session):
        """Pass hết hạn không xuất hiện."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_pass(
            db_session,
            "user-1",
            "A-1203",
            visitor_name="Expired",
            valid_until=datetime.now(UTC) - timedelta(hours=1),
        )
        db_session.commit()

        result = list_active_passes(db_session, "user-1")
        assert len(result) == 0

    def test_excludes_used_up_passes(self, db_session: Session):
        """Pass đã dùng hết lượt không xuất hiện."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Used", max_uses=1, use_count=1)
        db_session.commit()

        result = list_active_passes(db_session, "user-1")
        assert len(result) == 0

    def test_excludes_revoked_passes(self, db_session: Session):
        """Pass đã revoked không xuất hiện."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Revoked", status="revoked")
        db_session.commit()

        result = list_active_passes(db_session, "user-1")
        assert len(result) == 0

    def test_does_not_return_other_residents_passes(self, db_session: Session):
        """Không trả pass của cư dân khác."""
        _seed_resident(db_session, "user-1", "a@test.com")
        _seed_resident(db_session, "user-2", "b@test.com")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_apartment(db_session, "fam-2", "B-0501", "user-2")
        _seed_pass(db_session, "user-2", "B-0501", visitor_name="Other")
        db_session.commit()

        result = list_active_passes(db_session, "user-1")
        assert len(result) == 0

    def test_visitor_name_filter(self, db_session: Session):
        """Lọc theo tên khách (ILIKE)."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam Shipper")
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Hoa Guest")
        db_session.commit()

        result = list_active_passes(db_session, "user-1", visitor_name_filter="nam")
        assert len(result) == 1
        assert result[0]["visitor_name"] == "Nam Shipper"

    def test_apartment_filter(self, db_session: Session):
        """Lọc theo apartment_code."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_apartment(db_session, "fam-2", "B-0501", "user-1")
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam")
        _seed_pass(db_session, "user-1", "B-0501", visitor_name="Hoa")
        db_session.commit()

        result = list_active_passes(db_session, "user-1", apartment_filter="A-1203")
        assert len(result) == 1
        assert result[0]["visitor_name"] == "Nam"

    def test_does_not_expose_hashes(self, db_session: Session):
        """Kết quả không chứa token_hash, otp_hash."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam")
        db_session.commit()

        result = list_active_passes(db_session, "user-1")
        assert len(result) == 1
        assert "token_hash" not in result[0]
        assert "otp_hash" not in result[0]

    def test_ordered_by_valid_until_asc(self, db_session: Session):
        """Kết quả sắp xếp theo valid_until tăng dần."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        now = datetime.now(UTC)
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Later", valid_until=now + timedelta(days=3))
        _seed_pass(db_session, "user-1", "A-1203", visitor_name="Sooner", valid_until=now + timedelta(days=1))
        db_session.commit()

        result = list_active_passes(db_session, "user-1")
        assert len(result) == 2
        assert result[0]["visitor_name"] == "Sooner"
        assert result[1]["visitor_name"] == "Later"


# ===========================================================================
# Tests: update_pass_tool
# ===========================================================================


class TestUpdatePassTool:
    """Tests cho update_pass_tool."""

    def test_update_valid_until(self, db_session: Session):
        """Cập nhật valid_until thành công."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        pass_obj = _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam")
        db_session.commit()

        new_valid_until = datetime.now(UTC) + timedelta(days=5)
        result = update_pass_tool(
            db=db_session,
            resident_id="user-1",
            pass_id=pass_obj.id,
            updates={"valid_until": new_valid_until},
        )

        assert result.error is None
        assert result.pass_data is not None
        assert result.changes is not None
        assert "valid_until" in result.changes

    def test_update_max_uses(self, db_session: Session):
        """Cập nhật max_uses thành công."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        pass_obj = _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam", max_uses=1)
        db_session.commit()

        result = update_pass_tool(
            db=db_session,
            resident_id="user-1",
            pass_id=pass_obj.id,
            updates={"max_uses": 3},
        )

        assert result.error is None
        assert result.changes is not None
        assert result.changes["max_uses"]["before"] == 1
        assert result.changes["max_uses"]["after"] == 3

    def test_pass_not_owned_error(self, db_session: Session):
        """Pass thuộc cư dân khác → error pass_not_owned."""
        _seed_resident(db_session, "user-1", "a@test.com")
        _seed_resident(db_session, "user-2", "b@test.com")
        _seed_apartment(db_session, "fam-2", "B-0501", "user-2")
        pass_obj = _seed_pass(db_session, "user-2", "B-0501", visitor_name="Other")
        db_session.commit()

        result = update_pass_tool(
            db=db_session,
            resident_id="user-1",
            pass_id=pass_obj.id,
            updates={"max_uses": 5},
        )

        assert result.error == "pass_not_owned"
        assert result.pass_data is None

    def test_max_uses_below_use_count_error(self, db_session: Session):
        """max_uses mới < use_count → error."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        pass_obj = _seed_pass(
            db_session, "user-1", "A-1203", visitor_name="Nam", max_uses=5, use_count=3
        )
        db_session.commit()

        result = update_pass_tool(
            db=db_session,
            resident_id="user-1",
            pass_id=pass_obj.id,
            updates={"max_uses": 2},
        )

        assert result.error == "max_uses_below_use_count"

    def test_nonexistent_pass_returns_not_owned(self, db_session: Session):
        """Pass không tồn tại → error pass_not_owned."""
        _seed_resident(db_session, "user-1")
        db_session.commit()

        result = update_pass_tool(
            db=db_session,
            resident_id="user-1",
            pass_id="nonexistent-pass-id",
            updates={"max_uses": 5},
        )

        assert result.error == "pass_not_owned"


# ===========================================================================
# Tests: revoke_pass
# ===========================================================================


class TestRevokePass:
    """Tests cho revoke_pass."""

    def test_revoke_success(self, db_session: Session):
        """Thu hồi pass thành công."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        pass_obj = _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam")
        db_session.commit()

        result = revoke_pass(db_session, "user-1", pass_obj.id)

        assert result.success is True
        assert result.already_revoked is False
        assert result.error is None

        # Verify in DB
        db_session.refresh(pass_obj)
        assert pass_obj.status == "revoked"

    def test_revoke_idempotent(self, db_session: Session):
        """Thu hồi pass đã revoked → success + already_revoked=True (Requirement 16.6)."""
        _seed_resident(db_session, "user-1")
        _seed_apartment(db_session, "fam-1", "A-1203", "user-1")
        pass_obj = _seed_pass(db_session, "user-1", "A-1203", visitor_name="Nam", status="revoked")
        db_session.commit()

        result = revoke_pass(db_session, "user-1", pass_obj.id)

        assert result.success is True
        assert result.already_revoked is True

    def test_revoke_not_owned_error(self, db_session: Session):
        """Thu hồi pass của cư dân khác → error (Requirement 10.4)."""
        _seed_resident(db_session, "user-1", "a@test.com")
        _seed_resident(db_session, "user-2", "b@test.com")
        _seed_apartment(db_session, "fam-2", "B-0501", "user-2")
        pass_obj = _seed_pass(db_session, "user-2", "B-0501", visitor_name="Other")
        db_session.commit()

        result = revoke_pass(db_session, "user-1", pass_obj.id)

        assert result.success is False
        assert result.error == "pass_not_owned"

        # DB unchanged
        db_session.refresh(pass_obj)
        assert pass_obj.status == "active"

    def test_revoke_nonexistent_pass(self, db_session: Session):
        """Pass không tồn tại → error pass_not_owned."""
        _seed_resident(db_session, "user-1")
        db_session.commit()

        result = revoke_pass(db_session, "user-1", "nonexistent-id")

        assert result.success is False
        assert result.error == "pass_not_owned"
