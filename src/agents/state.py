"""AgentState — LangGraph state schema cho GateKeeper Agent.

Định nghĩa toàn bộ dữ liệu chảy qua graph dưới dạng TypedDict.
`total=False` cho phép tất cả fields optional vì mỗi node chỉ ghi một subset.
"""

from __future__ import annotations

from typing import TypedDict


class AgentState(TypedDict, total=False):
    """State schema cho LangGraph GateKeeper agent.

    Mỗi node đọc/ghi vào state này. Chia thành các phase rõ ràng
    theo luồng xử lý của graph.
    """

    # === Input (từ API layer) ===
    message: str  # tin nhắn cư dân vừa gõ
    resident_id: str  # TỪ SESSION, không phải LLM
    history: list[dict]  # lượt hội thoại trước (max 10)
    conversation_id: str  # UUID

    # === Phase 1: Classify ===
    intent: str  # create | update | query | unclear

    # === Phase 2: Extract (cho create) ===
    visitor_name: str | None
    visitor_type: str | None  # normalized: shipper|guest|helper|other
    apartment_code: str | None  # normalized: uppercase, trimmed
    valid_until_raw: str | None  # cụm thời gian thô
    max_uses: int | None
    visitor_phone: str | None
    note: str | None

    # === Phase 2b: Apartment resolution ===
    available_apartments: list[str]

    # === Phase 3: Validate ===
    missing_fields: list[str]
    needs_clarification: bool
    clarify_count: int  # đếm số lượt hỏi lại

    # === Phase 4: Issue/Update ===
    target_pass_id: str | None
    target_pass: dict | None
    pass_created: dict | None
    pass_updated: dict | None
    changes: dict | None
    queried_passes: list[dict] | None

    # === Credentials (chỉ 1 lượt) ===
    qr_token: str | None
    otp_code: str | None

    # === Conversation persistence ===
    pending_intent: dict | None  # {intent, extracted, missing_fields}

    # === Output ===
    response: str  # câu trả lời tiếng Việt ≤ 500 chars
    error: str | None
    error_code: str | None
    used_defaults: dict | None  # trường nào dùng default
