"""Node tra cứu pass — GateKeeper Agent.

Trích xuất filter từ message, gọi list_active_passes().
Requirements: 9.1, 9.2, 9.3, 9.4
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from src.agents.state import AgentState
from src.agents.tools.pass_tools import list_active_passes


def _extract_query_filters(message: str) -> dict:
    """Trích xuất filter từ message bằng simple keyword extraction.

    Tìm:
    - Tên khách: sau "của", "cho", "tên" (lấy 1-3 từ tiếp theo)
    - Apartment: pattern căn hộ (vd: A101, B2-03, etc.)

    Returns: dict with optional keys "visitor_name", "apartment_code"
    """
    filters: dict = {}
    msg = message.strip()

    # Tìm apartment code pattern: letter(s) + number(s), possible dash
    apt_pattern = r"\b([A-Za-z]\d+(?:[-\.]\d+)?)\b"
    apt_match = re.search(apt_pattern, msg)
    if apt_match:
        filters["apartment_code"] = apt_match.group(1).upper()

    # Tìm tên khách: sau từ khoá "của", "cho", "tên"
    # Tên = chuỗi các từ viết hoa đầu (hoặc tiếng Việt), dừng khi gặp stop words
    stop_words = {"ở", "tại", "căn", "phòng", "đến", "từ", "trong", "pass", "hết"}
    name_patterns = [
        r"(?:của|cho|tên)\s+([A-ZÀ-Ỹa-zà-ỹ]+(?:\s+[A-ZÀ-Ỹa-zà-ỹ]+){0,3})",
        r"pass\s+(?:của\s+)?([A-ZÀ-Ỹa-zà-ỹ]+(?:\s+[A-ZÀ-Ỹa-zà-ỹ]+){0,3})",
    ]
    for pattern in name_patterns:
        name_match = re.search(pattern, msg, re.IGNORECASE)
        if name_match:
            candidate = name_match.group(1).strip()
            # Trim stop words from the end
            words = candidate.split()
            trimmed = []
            for w in words:
                if w.lower() in stop_words:
                    break
                trimmed.append(w)
            candidate = " ".join(trimmed).strip()
            # Bỏ qua nếu là từ khoá chung hoặc rỗng
            skip_words_final = {"khách", "căn", "hộ", "pass", "mình", "tôi", "em", "anh", "chị"}
            if candidate and candidate.lower() not in skip_words_final:
                filters["visitor_name"] = candidate
                break

    return filters


async def query_passes(state: AgentState, db: Session) -> dict:
    """Tra cứu pass đang active, áp filter nếu cư dân nêu.

    Logic:
    1. Trích xuất filter từ message (tên khách, apartment)
    2. Gọi list_active_passes() với filter
    3. Trả queried_passes
    """
    filters = _extract_query_filters(state["message"])

    passes = list_active_passes(
        db=db,
        resident_id=state["resident_id"],
        visitor_name_filter=filters.get("visitor_name"),
        apartment_filter=filters.get("apartment_code"),
        limit=50,
    )

    return {"queried_passes": passes}
