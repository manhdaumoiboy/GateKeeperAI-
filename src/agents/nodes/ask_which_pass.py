"""Node sinh câu hỏi liệt kê pass candidates — GateKeeper Agent.

Khi cư dân có nhiều pass phù hợp, liệt kê để họ chọn.
Requirements: 7.4
"""

from __future__ import annotations

from src.agents.state import AgentState


def _format_pass_option(idx: int, pass_info: dict) -> str:
    """Format 1 pass candidate thành dòng mô tả tiếng Việt."""
    visitor_name = pass_info.get("visitor_name", "?")
    valid_until = pass_info.get("valid_until", "?")

    # Format valid_until nếu là datetime object
    if hasattr(valid_until, "strftime"):
        valid_until_str = valid_until.strftime("%H:%M %d/%m/%Y")
    else:
        valid_until_str = str(valid_until)

    return f"{idx}. {visitor_name} (hết hạn: {valid_until_str})"


async def ask_which_pass(state: AgentState) -> dict:
    """Sinh câu hỏi liệt kê pass candidates cho cư dân chọn.

    Lấy danh sách pass candidates từ state['queried_passes'],
    sinh response tiếng Việt liệt kê từng pass kèm tên khách + valid_until.
    """
    candidates = state.get("queried_passes") or []

    if not candidates:
        return {
            "response": "Mình không tìm thấy pass nào phù hợp.",
            "error_code": "pass_not_found",
        }

    lines = ["Bạn muốn thao tác với pass nào? Đây là các pass phù hợp:"]
    for idx, p in enumerate(candidates, start=1):
        lines.append(_format_pass_option(idx, p))

    lines.append("\nBạn chọn số hoặc nêu tên khách nhé!")

    return {
        "response": "\n".join(lines),
        "needs_clarification": True,
        "pending_intent": {
            "intent": state.get("intent", "update"),
            "extracted": {},
            "candidates": candidates,
        },
    }
