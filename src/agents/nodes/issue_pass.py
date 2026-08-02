"""Node tạo pass cho khách (issue pass) — GateKeeper Agent.

Parse thời gian, gọi create_visitor_pass tool, trả kết quả.
Requirements: 3.1, 3.3, 3.5, 6.1, 6.4, 6.5, 12.3
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from src.agents.state import AgentState
from src.agents.tools.pass_tools import create_visitor_pass
from src.config import get_settings
from src.services.time_parser import parse_vietnamese_time


def _now_hcm() -> datetime:
    """Lấy thời gian hiện tại theo timezone Asia/Ho_Chi_Minh."""
    settings = get_settings()
    tz = ZoneInfo(settings.timezone)
    return datetime.now(tz)


async def issue_pass(state: AgentState, db: Session) -> dict:
    """Tạo visitor pass mới.

    Logic:
    1. Parse valid_until_raw qua parse_vietnamese_time()
    2. Xử lý lỗi time:
       - past_time → return error
       - out_of_range → return error
       - unrecognized → default +1 ngày
    3. Gọi create_visitor_pass() tool
    4. Trả pass_created, qr_token, otp_code, used_defaults
    """
    used_defaults: dict = {}

    # --- 1. Parse valid_until ---
    valid_until_raw = state.get("valid_until_raw")
    if valid_until_raw:
        parse_result = await parse_vietnamese_time(valid_until_raw)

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

        if parse_result.error == "unrecognized" or parse_result.datetime is None:
            # Default +1 ngày
            valid_until = _now_hcm() + timedelta(days=1)
            used_defaults["valid_until"] = "1 ngày (mặc định)"
        else:
            valid_until = parse_result.datetime
    else:
        # Không có valid_until_raw → default +1 ngày
        valid_until = _now_hcm() + timedelta(days=1)
        used_defaults["valid_until"] = "1 ngày (mặc định)"

    # --- 2. Determine max_uses ---
    max_uses = state.get("max_uses") or 1
    if not state.get("max_uses"):
        used_defaults["max_uses"] = 1

    # --- 3. Gọi tool ---
    result = create_visitor_pass(
        db=db,
        resident_id=state["resident_id"],
        visitor_name=state["visitor_name"],
        visitor_type=state["visitor_type"],
        apartment_code=state["apartment_code"],
        valid_until=valid_until,
        max_uses=max_uses,
        visitor_phone=state.get("visitor_phone"),
        note=state.get("note"),
    )

    if result.error:
        return {"error_code": "db_write_failed", "error": result.error}

    return {
        "pass_created": result.pass_data,
        "qr_token": result.qr_token,
        "otp_code": result.otp_code,
        "used_defaults": used_defaults if used_defaults else None,
    }
