"""Node sinh câu hỏi về trường thiếu cho GateKeeper Agent.

Sinh câu hỏi tiếng Việt liệt kê trường bắt buộc còn thiếu,
đếm số lượt hỏi lại, lưu pending_intent.
Requirements: 4.3, 4.4, 4.7
"""

from __future__ import annotations

from src.agents.state import AgentState
from src.models.schemas import VisitorExtraction

# Bảng ánh xạ tên trường → mô tả tiếng Việt
_FIELD_NAMES_VI: dict[str, str] = {
    "visitor_name": "tên khách",
    "visitor_type": "loại khách (shipper/guest/helper/other)",
    "apartment_code": "mã căn hộ",
}


async def ask_missing_fields(state: AgentState) -> dict:
    """Sinh câu hỏi tiếng Việt nêu trường thiếu, lưu pending_intent.

    Logic:
    - Xác định trường bắt buộc còn thiếu
    - Tăng clarify_count; nếu >= 3 → reset pending_intent + thông báo mô tả lại
    - Lưu pending_intent với giá trị đã trích xuất để merge lượt sau
    """
    required = ["visitor_name", "visitor_type", "apartment_code"]
    missing = [f for f in required if not state.get(f)]

    # Đếm số lượt đã hỏi
    clarify_count = state.get("clarify_count", 0) + 1

    if clarify_count >= 3:
        return {
            "response": (
                "Mình không lấy đủ thông tin sau nhiều lần hỏi. "
                "Bạn mô tả lại yêu cầu từ đầu nhé!"
            ),
            "error_code": "clarification_exhausted",
            "needs_clarification": False,
            "pending_intent": None,
            "clarify_count": clarify_count,
        }

    missing_vi = [_FIELD_NAMES_VI[f] for f in missing]

    # Build extracted dict from current state
    extracted = {
        key: state.get(key)
        for key in VisitorExtraction.model_fields
    }

    return {
        "response": (
            f"Mình cần thêm thông tin: {', '.join(missing_vi)}. "
            "Bạn cho mình biết nhé!"
        ),
        "needs_clarification": True,
        "missing_fields": missing,
        "clarify_count": clarify_count,
        "pending_intent": {
            "intent": "create",
            "extracted": extracted,
            "missing_fields": missing,
        },
    }
