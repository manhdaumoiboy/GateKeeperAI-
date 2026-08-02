"""Node xác định apartment_code hợp lệ cho cư dân (apartment resolution).

Gọi get_resident_apartments() để lấy danh sách căn hộ mà cư dân thuộc,
sau đó quyết định apartment_code dựa trên logic:
- 0 căn → error no_apartment
- 1 căn + chưa nêu → tự chọn
- Nhiều căn + chưa nêu → hỏi (ambiguous)
- Nêu sai → error apartment_not_owned
- Nêu đúng → xác nhận
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from src.agents.state import AgentState
from src.agents.tools.apartment_tools import get_resident_apartments


async def resolve_apartment(state: AgentState, db: Session) -> dict:
    """Xác định apartment_code hợp lệ cho cư dân.

    Args:
        state: AgentState chứa resident_id và apartment_code (nếu đã trích xuất).
        db: SQLAlchemy session để truy vấn DB.

    Returns:
        Dict partial state update:
        - Thành công: {"apartment_code": "..."} (confirmed)
        - Lỗi: {"error_code": "...", "needs_clarification": True, ...}
    """
    apartments = get_resident_apartments(db, state["resident_id"])

    # Cư dân không thuộc căn hộ nào
    if not apartments:
        return {"error_code": "no_apartment", "needs_clarification": True}

    extracted_apt = state.get("apartment_code")

    # Cư dân đã nêu apartment_code trong tin nhắn
    if extracted_apt:
        if extracted_apt in apartments:
            return {"apartment_code": extracted_apt}
        else:
            return {
                "error_code": "apartment_not_owned",
                "available_apartments": apartments,
                "needs_clarification": True,
            }

    # Cư dân chưa nêu — tự chọn nếu chỉ có 1 căn
    if len(apartments) == 1:
        return {"apartment_code": apartments[0]}

    # Nhiều căn → cần hỏi cư dân chọn
    return {
        "error_code": "apartment_ambiguous",
        "available_apartments": apartments,
        "needs_clarification": True,
    }
