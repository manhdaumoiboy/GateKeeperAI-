"""Node phân loại ý định (intent classification) cho GateKeeper Agent.

Phân loại tin nhắn cư dân thành một trong bốn nhãn:
create, update, query, unclear.
"""

from __future__ import annotations

from src.agents.prompts import CLASSIFY_INTENT_PROMPT
from src.agents.state import AgentState
from src.models.schemas import IntentClassification
from src.services.llm import get_llm

VALID_INTENTS = {"create", "update", "query", "unclear"}

# Từ khoá cho thấy tin nhắn là yêu cầu mới (không phải bổ sung cho pending_intent)
_NEW_REQUEST_KEYWORDS = [
    "tạo",
    "cho",
    "đăng ký",
    "tra cứu",
    "danh sách",
    "gia hạn",
    "huỷ",
    "hủy",
    "thu hồi",
    "kiểm tra",
]


def _is_new_request(message: str) -> bool:
    """Heuristic: tin nhắn có chứa từ khoá yêu cầu mới không.

    Nếu không chứa bất kỳ keyword nào → coi như phần bổ sung cho pending_intent.
    """
    msg_lower = message.lower()
    return any(kw in msg_lower for kw in _NEW_REQUEST_KEYWORDS)


def format_history(history: list[dict]) -> str:
    """Format lịch sử hội thoại thành chuỗi cho prompt.

    Mỗi entry có "role" và "content".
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


async def classify_intent(state: AgentState) -> dict:
    """Phân loại ý định từ tin nhắn cư dân.

    Logic:
    - Nếu có pending_intent và tin nhắn mới không phải yêu cầu mới
      → giữ intent cũ (cư dân đang bổ sung thông tin).
    - Ngược lại, gọi LLM với structured output để phân loại.
    - Normalize: nếu intent ngoài tập hợp lệ → "unclear".
    """
    # Nếu có pending_intent và tin nhắn mới là phần bổ sung → giữ intent cũ
    pending = state.get("pending_intent")
    if pending and not _is_new_request(state["message"]):
        return {"intent": pending["intent"]}

    # Gọi LLM với structured output
    llm = get_llm()
    structured_llm = llm.with_structured_output(IntentClassification)

    prompt_text = CLASSIFY_INTENT_PROMPT.format(
        message=state["message"],
        history=format_history(state.get("history", [])),
    )

    result = await structured_llm.ainvoke(prompt_text)

    # Normalize intent: ngoài tập hợp lệ → "unclear"
    intent = result.intent if result.intent in VALID_INTENTS else "unclear"
    return {"intent": intent}
