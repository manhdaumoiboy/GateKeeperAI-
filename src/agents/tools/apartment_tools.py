"""Tool truy vấn căn hộ của cư dân.

Dùng trong Agent để xác định Resident_Apartments — tập apartment_code
mà cư dân là thành viên (qua bảng family_members → families).
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from src.models.tables import Family, FamilyMember


def get_resident_apartments(db: Session, resident_id: str) -> list[str]:
    """Lấy danh sách apartment_code mà cư dân thuộc.

    Query: families JOIN family_members WHERE family_members.user_id = resident_id

    Args:
        db: SQLAlchemy session.
        resident_id: ID của cư dân (users.id).

    Returns:
        Danh sách apartment_code (có thể rỗng nếu cư dân chưa gắn căn hộ).
    """
    results = (
        db.query(Family.apartment_code)
        .join(FamilyMember, Family.id == FamilyMember.family_id)
        .filter(FamilyMember.user_id == resident_id)
        .all()
    )
    return [row[0] for row in results]
