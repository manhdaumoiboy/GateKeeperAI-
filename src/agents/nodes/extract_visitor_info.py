"""Node trích xuất thông tin khách (visitor info extraction) cho GateKeeper Agent.

Trích xuất các trường thông tin khách từ tin nhắn + lịch sử hội thoại,
chuẩn hoá visitor_type và apartment_code, merge với giá trị cũ từ pending_intent.
"""

from __future__ import annotations

import json
import logging

from src.agents.prompts import EXTRACT_VISITOR_PROMPT
from src.agents.state import AgentState
from src.models.schemas import VisitorExtraction
from src.services.llm import get_llm

logger = logging.getLogger(__name__)

# Bảng ánh xạ từ khoá tiếng Việt → visitor_type chuẩn
_VISITOR_TYPE_KEYWORDS: dict[str, list[str]] = {
    "shipper": [
        "giao hàng",
        "ship",
        "shipper",
        "courier",
        "grab",
        "gojek",
        "bưu điện",
        "chuyển phát",
        "vận chuyển",
        "delivery",
    ],
    "guest": [
        "khách",
        "bạn",
        "bạn bè",
        "người thân",
        "họ hàng",
        "anh",
        "chị",
        "em",
        "guest",
        "thăm",
    ],
    "helper": [
        "thợ",
        "thợ sửa",
        "giúp việc",
        "kỹ thuật",
        "bảo trì",
        "dọn dẹp",
        "sửa chữa",
        "helper",
        "thợ điện",
        "thợ nước",
    ],
}

VALID_VISITOR_TYPES = {"shipper", "guest", "helper", "other"}


def normalize_visitor_type(raw: str | None) -> str | None:
    """Chuẩn hoá visitor_type về tập {shipper, guest, helper, other}.

    - None → None
    - Giá trị đã hợp lệ → trả nguyên
    - Thử keyword matching tiếng Việt
    - Fallback → "other"
    """
    if raw is None:
        return None

    normalized = raw.lower().strip()

    # Đã nằm trong tập hợp lệ
    if normalized in VALID_VISITOR_TYPES:
        return normalized

    # Keyword matching
    for visitor_type, keywords in _VISITOR_TYPE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in normalized:
                return visitor_type

    # Fallback
    return "other"


def normalize_apartment(code: str | None) -> str | None:
    """Chuẩn hoá apartment_code: upper().strip().

    - None → None
    - Khác None → upper().strip()
    """
    if code is None:
        return None
    return code.upper().strip()


def _format_history(history: list[dict]) -> str:
    """Format lịch sử hội thoại thành chuỗi cho prompt.

    Chỉ lấy tối đa 3 lượt gần nhất.
    """
    if not history:
        return "(không có lịch sử)"

    recent = history[-3:]
    lines: list[str] = []
    for entry in recent:
        role = entry.get("role", "unknown")
        content = entry.get("content", "")
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


async def extract_visitor_info(state: AgentState) -> dict:
    """Trích xuất thông tin khách từ tin nhắn cư dân.

    Logic:
    - Lấy giá trị đã trích xuất từ pending_intent (nếu có)
    - Gọi LLM với structured output (VisitorExtraction)
    - Retry 1 lần nếu LLM trả sai schema
    - Chuẩn hoá visitor_type và apartment_code
    - Merge: giữ giá trị cũ khi trường mới là None
    - Trả dict partial state update
    """
    # Lấy giá trị cũ từ pending_intent
    existing: dict = state.get("pending_intent", {}).get("extracted", {}) or {}

    # Chuẩn bị prompt
    prompt_text = EXTRACT_VISITOR_PROMPT.format(
        message=state["message"],
        history=_format_history(state.get("history", [])),
        existing=json.dumps(existing, ensure_ascii=False) if existing else "{}",
    )

    # Gọi LLM với structured output, retry 1 lần nếu lỗi
    llm = get_llm()
    structured_llm = llm.with_structured_output(VisitorExtraction)

    result: VisitorExtraction | None = None
    for attempt in range(2):
        try:
            result = await structured_llm.ainvoke(prompt_text)
            break
        except Exception:
            if attempt == 0:
                logger.warning(
                    "extract_visitor_info: LLM lỗi lần 1, retry..."
                )
                continue
            # Lần 2 vẫn lỗi → trả error
            logger.error(
                "extract_visitor_info: LLM lỗi lần 2, extraction_failed"
            )
            return {"error_code": "extraction_failed"}

    # Safety check (không nên xảy ra nhưng phòng ngừa)
    if result is None:
        return {"error_code": "extraction_failed"}

    # Chuyển sang dict
    extracted = result.model_dump()

    # Chuẩn hoá visitor_type
    extracted["visitor_type"] = normalize_visitor_type(extracted.get("visitor_type"))

    # Chuẩn hoá apartment_code
    extracted["apartment_code"] = normalize_apartment(extracted.get("apartment_code"))

    # Merge: giữ giá trị cũ khi trường mới là None
    for key, val in existing.items():
        if extracted.get(key) is None and val is not None:
            extracted[key] = val

    return extracted
