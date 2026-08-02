"""Node sinh câu trả lời tiếng Việt — GateKeeper Agent.

Build context từ state, gọi LLM với RESPOND_PROMPT,
enforce max 500 chars, KHÔNG bao giờ chứa qr_token/otp_code trong text.
Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6
"""

from __future__ import annotations

import json
import logging
import re

from src.agents.prompts import RESPOND_PROMPT
from src.agents.state import AgentState
from src.services.llm import get_llm

logger = logging.getLogger(__name__)

# Max response length (chars)
MAX_RESPONSE_LENGTH = 500


def _build_response_context(state: AgentState) -> str:
    """Build context string từ state cho RESPOND_PROMPT.

    Tổng hợp thông tin theo ý định và kết quả xử lý.
    """
    parts: list[str] = []

    # Error information
    error_code = state.get("error_code")
    if error_code:
        parts.append(f"Lỗi: {error_code}")
        if state.get("error"):
            parts.append(f"Chi tiết: {state['error']}")

    # Pass created
    if state.get("pass_created"):
        pass_data = state["pass_created"]
        parts.append(f"Pass đã tạo: {json.dumps(pass_data, ensure_ascii=False, default=str)}")
        if state.get("used_defaults"):
            parts.append(
                f"Giá trị mặc định đã dùng: "
                f"{json.dumps(state['used_defaults'], ensure_ascii=False)}"
            )

    # Pass updated
    if state.get("pass_updated"):
        pass_data = state["pass_updated"]
        parts.append(f"Pass đã cập nhật: {json.dumps(pass_data, ensure_ascii=False, default=str)}")
        if state.get("changes"):
            parts.append(
                f"Thay đổi: {json.dumps(state['changes'], ensure_ascii=False, default=str)}"
            )

    # Queried passes
    if state.get("queried_passes") is not None:
        passes = state["queried_passes"]
        if passes:
            # Format concise list for LLM
            pass_summaries = []
            for p in passes[:10]:  # Limit to 10 for context
                summary = (
                    f"{p.get('visitor_name', '?')} "
                    f"({p.get('visitor_type', '?')}, "
                    f"căn {p.get('apartment_code', '?')}, "
                    f"hết hạn: {p.get('valid_until', '?')})"
                )
                pass_summaries.append(summary)
            parts.append(f"Danh sách pass ({len(passes)} kết quả):")
            parts.extend(pass_summaries)
        else:
            parts.append("Không có pass nào đang active.")

    # Available apartments (for ambiguous cases)
    if state.get("available_apartments"):
        parts.append(
            f"Căn hộ khả dụng: {', '.join(state['available_apartments'])}"
        )

    # Missing fields
    if state.get("missing_fields"):
        parts.append(f"Trường thiếu: {', '.join(state['missing_fields'])}")

    # Needs clarification
    if state.get("needs_clarification"):
        parts.append("Cần hỏi lại cư dân.")

    if not parts:
        parts.append("Không có thông tin bổ sung.")

    return "\n".join(parts)


def _sanitize_response(text: str, state: AgentState) -> str:
    """Loại bỏ qr_token và otp_code khỏi response text nếu vô tình lọt vào.

    An toàn bổ sung: kiểm tra và xoá bất kỳ chuỗi nào match token/OTP.
    """
    qr_token = state.get("qr_token")
    otp_code = state.get("otp_code")

    if qr_token and qr_token in text:
        text = text.replace(qr_token, "[ẩn]")

    if otp_code and otp_code in text:
        text = text.replace(otp_code, "[ẩn]")

    # Regex pattern for common token-like strings (base64url 32+ chars)
    text = re.sub(r"[A-Za-z0-9_-]{32,}", "[ẩn]", text)

    # Regex pattern for 6-digit codes that might be OTP
    # Only remove if looks standalone (not part of apartment code etc)
    text = re.sub(r"(?<![A-Za-z0-9])\d{6}(?![A-Za-z0-9])", "[ẩn]", text)

    return text


async def respond(state: AgentState) -> dict:
    """Sinh câu trả lời tiếng Việt gọn dựa trên kết quả trong state.

    Logic:
    1. Nếu đã có response sẵn (từ node trước) → dùng luôn
    2. Nếu không → build context, gọi LLM với RESPOND_PROMPT
    3. Enforce max 500 chars (truncate nếu cần)
    4. KHÔNG bao giờ chứa qr_token/otp_code trong text
    """
    # Nếu node trước đã set response (ask_missing_fields, revoke, etc.) → dùng luôn
    existing_response = state.get("response")
    if existing_response and state.get("needs_clarification"):
        # Đảm bảo an toàn
        sanitized = _sanitize_response(existing_response, state)
        return {"response": sanitized[:MAX_RESPONSE_LENGTH]}

    # Build context
    context = _build_response_context(state)
    intent = state.get("intent", "unclear")
    error_code = state.get("error_code")

    # Gọi LLM
    llm = get_llm()
    prompt_text = RESPOND_PROMPT.format(
        intent=intent,
        error_code=error_code or "không có",
        context=context,
    )

    try:
        result = await llm.ainvoke(prompt_text)
        response_text = result.content if hasattr(result, "content") else str(result)
    except Exception:
        logger.exception("respond node: LLM call failed")
        response_text = (
            "Xin lỗi, hệ thống đang bận. Bạn vui lòng thử lại sau nhé!"
        )

    # Enforce max 500 chars
    response_text = response_text[:MAX_RESPONSE_LENGTH]

    # Sanitize: KHÔNG bao giờ chứa qr_token/otp_code
    response_text = _sanitize_response(response_text, state)

    return {"response": response_text}
