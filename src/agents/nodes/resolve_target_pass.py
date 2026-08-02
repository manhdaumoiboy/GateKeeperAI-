"""Node tìm pass mục tiêu cho update/revoke — GateKeeper Agent.

Gọi list_active_passes, dùng simple name matching (substring, case-insensitive)
từ message để tìm pass phù hợp.
Requirements: 7.1, 7.2, 7.3, 7.4
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from src.agents.state import AgentState
from src.agents.tools.pass_tools import list_active_passes


def _match_passes_by_name(message: str, passes: list[dict]) -> list[dict]:
    """Simple name matching: substring match, case-insensitive.

    Tìm các pass có visitor_name xuất hiện (dạng substring) trong message.
    Nếu không match bất kỳ → trả toàn bộ (let caller decide).
    """
    msg_lower = message.lower()
    matched = []

    for p in passes:
        visitor_name = p.get("visitor_name", "")
        if visitor_name and visitor_name.lower() in msg_lower:
            matched.append(p)

    return matched


async def resolve_target_pass(state: AgentState, db: Session) -> dict:
    """Tìm pass đang active khớp mô tả của cư dân.

    Logic:
    - Gọi list_active_passes(db, resident_id)
    - 0 pass → error pass_not_found
    - Dùng simple name matching (substring, case-insensitive) từ message
    - 1 match → target_pass_id + target_pass
    - Multiple matches → error pass_ambiguous, needs_clarification
    - No substring match → nếu chỉ có 1 pass tổng → chọn luôn, nếu nhiều → ambiguous
    """
    passes = list_active_passes(db, state["resident_id"])

    if not passes:
        return {"error_code": "pass_not_found", "queried_passes": []}

    # Simple name matching from message
    matched = _match_passes_by_name(state["message"], passes)

    # Nếu không match bất kỳ tên nào
    if not matched:
        if len(passes) == 1:
            # Chỉ có 1 pass active → chọn luôn
            return {
                "target_pass_id": passes[0]["pass_id"],
                "target_pass": passes[0],
            }
        else:
            # Nhiều pass, không biết chọn cái nào
            return {
                "error_code": "pass_ambiguous",
                "queried_passes": passes,
                "needs_clarification": True,
            }

    if len(matched) == 1:
        return {
            "target_pass_id": matched[0]["pass_id"],
            "target_pass": matched[0],
        }

    # Multiple matches
    return {
        "error_code": "pass_ambiguous",
        "queried_passes": matched,
        "needs_clarification": True,
    }
