"""Node cập nhật pass — GateKeeper Agent.

Trích xuất updates từ message (valid_until_raw, max_uses), parse time,
gọi update_pass_tool().
Requirements: 7.5, 7.6, 7.7, 7.8
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from src.agents.state import AgentState
from src.agents.tools.pass_tools import update_pass_tool
from src.services.time_parser import parse_vietnamese_time


def _extract_max_uses(message: str) -> int | None:
    """Trích xuất max_uses từ message bằng regex đơn giản.

    Tìm pattern: "X lần", "X lượt", "max X"
    """
    patterns = [
        r"(\d+)\s*(?:lần|lượt)",
        r"max\s*(\d+)",
        r"tối đa\s*(\d+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, message.lower())
        if match:
            return int(match.group(1))
    return None


def _extract_time_raw(message: str) -> str | None:
    """Trích xuất cụm thời gian thô từ message.

    Tìm các pattern thời gian tiếng Việt phổ biến.
    Nếu không tìm thấy → trả toàn bộ message để LLM xử lý.
    """
    # Patterns cho thời gian
    time_patterns = [
        r"(?:đến|tới|hết hạn|gia hạn đến|gia hạn tới)\s+(.+?)(?:\.|$|\n|,)",
        r"(\d+\s*(?:ngày|tiếng|giờ|phút)\s*(?:nữa|tới)?)",
        r"(\d{1,2}[/\-]\d{1,2}(?:[/\-]\d{2,4})?)",
        r"((?:sáng|tối|chiều|trưa)\s*(?:nay|mai))",
        r"((?:thứ|chủ nhật)\s*\w*\s*(?:tới|này)?)",
    ]

    msg = message.strip()
    for pattern in time_patterns:
        match = re.search(pattern, msg, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    return None


async def update_pass(state: AgentState, db: Session) -> dict:
    """Cập nhật pass: trích xuất updates từ message, parse time, gọi tool.

    Logic:
    1. Trích xuất max_uses và valid_until_raw từ message
    2. Parse time nếu có
    3. Gọi update_pass_tool()
    4. Xử lý lỗi: pass_not_owned → hiển thị pass_not_found
    """
    message = state["message"]
    updates: dict = {}

    # --- Trích xuất max_uses ---
    max_uses = _extract_max_uses(message)
    if max_uses is not None:
        updates["max_uses"] = max_uses

    # --- Trích xuất và parse time ---
    time_raw = _extract_time_raw(message)
    if time_raw:
        parse_result = await parse_vietnamese_time(time_raw)

        if parse_result.error == "past_time":
            return {
                "error_code": "past_time",
                "needs_clarification": True,
                "response": (
                    "Thời gian bạn nêu đã qua rồi. "
                    "Vui lòng cho mình mốc thời gian trong tương lai nhé!"
                ),
            }

        if parse_result.error == "out_of_range":
            return {
                "error_code": "time_out_of_range",
                "needs_clarification": True,
                "response": (
                    "Thời gian vượt quá giới hạn 30 ngày. "
                    "Vui lòng chọn thời hạn trong vòng 30 ngày tới."
                ),
            }

        if parse_result.error is None and parse_result.datetime is not None:
            updates["valid_until"] = parse_result.datetime

    # Nếu không trích xuất được gì
    if not updates:
        return {
            "error_code": "no_updates_found",
            "needs_clarification": True,
            "response": (
                "Mình không hiểu bạn muốn cập nhật gì. "
                "Bạn có thể nêu rõ thời gian mới hoặc số lượt sử dụng nhé!"
            ),
        }

    # --- Gọi tool ---
    target_pass_id = state.get("target_pass_id")
    if not target_pass_id:
        return {"error_code": "pass_not_found"}

    result = update_pass_tool(
        db=db,
        resident_id=state["resident_id"],
        pass_id=target_pass_id,
        updates=updates,
    )

    # Xử lý lỗi: pass_not_owned → hiển thị pass_not_found (ẩn chi tiết)
    if result.error == "pass_not_owned":
        return {"error_code": "pass_not_found"}

    if result.error == "max_uses_below_use_count":
        return {
            "error_code": "max_uses_below_use_count",
            "needs_clarification": True,
            "response": (
                "Số lượt mới không thể nhỏ hơn số lượt đã sử dụng. "
                "Vui lòng chọn giá trị lớn hơn."
            ),
        }

    if result.error:
        return {"error_code": "db_write_failed", "error": result.error}

    return {
        "pass_updated": result.pass_data,
        "changes": result.changes,
    }
