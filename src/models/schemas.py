"""Pydantic schemas cho GateKeeper Agent API và LLM structured output."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# === API Schemas ===


class ChatRequest(BaseModel):
    """Request body cho POST /api/v1/chat."""

    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: str | None = Field(
        None, description="UUID, None thì server sinh mới"
    )


class PassInfo(BaseModel):
    """Thông tin pass trả về trong response."""

    pass_id: str
    visitor_name: str
    visitor_type: str
    apartment_code: str
    valid_from: datetime
    valid_until: datetime
    max_uses: int
    use_count: int
    status: str


class ChatResponse(BaseModel):
    """Response body cho POST /api/v1/chat (HTTP 200)."""

    model_config = ConfigDict(populate_by_name=True)

    conversation_id: str
    response: str = Field(..., max_length=500)
    intent: Literal["create", "update", "query", "unclear"]
    needs_clarification: bool = False
    missing_fields: list[str] = []
    error_code: str | None = None
    pass_: PassInfo | None = Field(None, alias="pass")
    qr_token: str | None = None
    otp_code: str | None = None
    passes: list[PassInfo] | None = None


class ErrorResponse(BaseModel):
    """Response body cho lỗi HTTP 401/403/503."""

    detail: str
    retry_after: int | None = None


# === LLM Structured Output Schemas ===


class IntentClassification(BaseModel):
    """Output từ classify_intent LLM call."""

    intent: Literal["create", "update", "query", "unclear"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str


class VisitorExtraction(BaseModel):
    """Output từ extract_visitor_info LLM call."""

    visitor_name: str | None = None
    visitor_type: str | None = None
    apartment_code: str | None = None
    valid_until_raw: str | None = None
    max_uses: int | None = None
    visitor_phone: str | None = None
    note: str | None = None


class TimeParseOutput(BaseModel):
    """Output từ time parser LLM call."""

    iso_datetime: str | None = None
    interpretation: str
    confidence: float = Field(ge=0.0, le=1.0)
