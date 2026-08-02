"""Unit tests cho get_resident_apartments."""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.database import Base
from src.models.tables import Family, FamilyMember, User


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


def _seed_user(db: Session, user_id: str, email: str) -> User:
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
    return user


def _seed_family(db: Session, family_id: str, apartment_code: str) -> Family:
    family = Family(id=family_id, apartment_code=apartment_code)
    db.add(family)
    db.flush()
    return family


def _seed_member(db: Session, family_id: str, user_id: str) -> FamilyMember:
    member = FamilyMember(family_id=family_id, user_id=user_id)
    db.add(member)
    db.flush()
    return member


class TestGetResidentApartments:
    """Test suite cho get_resident_apartments."""

    def test_returns_empty_when_no_membership(self, db_session: Session):
        """Cư dân chưa gắn căn hộ nào → trả list rỗng."""
        from src.agents.tools.apartment_tools import get_resident_apartments

        _seed_user(db_session, "user-1", "a@test.com")
        db_session.commit()

        result = get_resident_apartments(db_session, "user-1")
        assert result == []

    def test_returns_single_apartment(self, db_session: Session):
        """Cư dân thuộc đúng 1 căn → trả list 1 phần tử."""
        from src.agents.tools.apartment_tools import get_resident_apartments

        _seed_user(db_session, "user-1", "a@test.com")
        _seed_family(db_session, "fam-1", "A-1203")
        _seed_member(db_session, "fam-1", "user-1")
        db_session.commit()

        result = get_resident_apartments(db_session, "user-1")
        assert result == ["A-1203"]

    def test_returns_multiple_apartments(self, db_session: Session):
        """Cư dân thuộc nhiều căn → trả tất cả apartment_code."""
        from src.agents.tools.apartment_tools import get_resident_apartments

        _seed_user(db_session, "user-1", "a@test.com")
        _seed_family(db_session, "fam-1", "A-1203")
        _seed_family(db_session, "fam-2", "B-0501")
        _seed_member(db_session, "fam-1", "user-1")
        _seed_member(db_session, "fam-2", "user-1")
        db_session.commit()

        result = get_resident_apartments(db_session, "user-1")
        assert sorted(result) == ["A-1203", "B-0501"]

    def test_does_not_return_other_residents_apartments(self, db_session: Session):
        """Chỉ trả căn hộ của resident_id truyền vào, không lẫn cư dân khác."""
        from src.agents.tools.apartment_tools import get_resident_apartments

        _seed_user(db_session, "user-1", "a@test.com")
        _seed_user(db_session, "user-2", "b@test.com")
        _seed_family(db_session, "fam-1", "A-1203")
        _seed_family(db_session, "fam-2", "B-0501")
        _seed_member(db_session, "fam-1", "user-1")
        _seed_member(db_session, "fam-2", "user-2")
        db_session.commit()

        result = get_resident_apartments(db_session, "user-1")
        assert result == ["A-1203"]

    def test_nonexistent_resident_returns_empty(self, db_session: Session):
        """resident_id không tồn tại → trả list rỗng."""
        from src.agents.tools.apartment_tools import get_resident_apartments

        result = get_resident_apartments(db_session, "nonexistent")
        assert result == []
