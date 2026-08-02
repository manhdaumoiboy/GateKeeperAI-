"""Node thu hồi pass — GateKeeper Agent.

Hỏi xác nhận nếu lần đầu, sau đó gọi revoke_pass() tool.
Requirements: 8.1, 8.2, 8.3, 8.4
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from src.agents.state import AgentState
from src.agents.tools.pass_tools import revoke_pass as revoke_pass_tool

# Từ khoá xác nhận đồng ý
_CONFIRM_KEYWORDS = [
    "có",
    "ok",
    "yes",
    "đúng",
    "ừ",
    "uh",
    "xác nhận",
    "đồng ý",
    "chắc chắn",
    "rồi",
]


def _is_confirmation(message: str) -> bool:
    """Kiểm tra tin nhắn có phải xác nhận đồng ý không.

    Simple keyword check, case-insensitive.
    """
    msg_lower = message.lower().strip()
    return any(kw in msg_lower for kw in _CONFIRM_KEYWORDS)


async def revoke_pass(state: AgentState, db: Session) -> dict:
    """Thu hồi pass: hỏi xác nhận lần đầu, sau đó gọi tool.

    Logic:
    - Nếu needs_clarification chưa set cho revoke (lần đầu) → hỏi confirm
    - Nếu nhận được confirmation → gọi revoke_pass() tool
    - Nếu từ chối → cancel
    """
    target_pass_id = state.get("target_pass_id")
    target_pass = state.get("target_pass")

    if not target_pass_id:
        return {"error_code": "pass_not_found"}

    # Kiểm tra xem đây là lần đầu hay đã hỏi confirm rồi
    pending = state.get("pending_intent") or {}
    already_asked = pending.get("revoke_confirm_asked", False)

    if not already_asked:
        # Lần đầu → hỏi xác nhận
        visitor_name = ""
        if target_pass and isinstance(target_pass, dict):
            visitor_name = target_pass.get("visitor_name", "")

        confirm_msg = (
            f"Bạn muốn thu hồi pass của {visitor_name}? "
            "Sau khi thu hồi, khách sẽ không thể vào được nữa. "
            "Xác nhận nhé! (có/không)"
            if visitor_name
            else "Bạn xác nhận muốn thu hồi pass này? (có/không)"
        )

        return {
            "response": confirm_msg,
            "needs_clarification": True,
            "pending_intent": {
                "intent": "update",
                "extracted": {},
                "revoke_confirm_asked": True,
                "target_pass_id": target_pass_id,
            },
        }

    # Đã hỏi confirm → kiểm tra câu trả lời
    if not _is_confirmation(state["message"]):
        return {
            "response": "OK, mình không thu hồi pass này.",
            "needs_clarification": False,
            "pending_intent": None,
        }

    # Xác nhận → gọi tool revoke
    result = revoke_pass_tool(
        db=db,
        resident_id=state["resident_id"],
        pass_id=target_pass_id,
    )

    if result.error == "pass_not_owned":
        return {"error_code": "pass_not_found"}

    if result.error:
        return {"error_code": "db_write_failed", "error": result.error}

    if result.already_revoked:
        return {
            "pass_updated": {"status": "revoked", "pass_id": target_pass_id},
            "response": "Pass này đã được thu hồi trước đó rồi.",
            "pending_intent": None,
        }

    return {
        "pass_updated": {"status": "revoked", "pass_id": target_pass_id},
        "pending_intent": None,
    }
