"""Service phân tích cụm thời gian tiếng Việt thành datetime."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from src.config import get_settings
from src.models.schemas import TimeParseOutput
from src.services.llm import get_llm


@dataclass
class TimeParseResult:
    """Kết quả phân tích thời gian."""

    datetime: datetime | None  # timezone-aware, Asia/Ho_Chi_Minh
    error: str | None  # "past_time" | "out_of_range" | "unrecognized" | None
    raw_input: str


TIME_PARSE_SYSTEM_PROMPT = """\
Bạn là bộ phân tích thời gian tiếng Việt. Nhiệm vụ: chuyển cụm thời gian tiếng Việt \
thành datetime ISO 8601 với timezone Asia/Ho_Chi_Minh (+07:00).

Thời điểm hiện tại (tham chiếu): {reference_time}

Quy tắc:
- Trả ISO 8601 đầy đủ (vd: 2026-03-20T19:00:00+07:00)
- "tối nay" = ngày hiện tại, buổi tối (19:00)
- "sáng mai" = ngày mai, buổi sáng (08:00)
- "trong X tiếng/giờ" = thời điểm hiện tại + X giờ
- "X phút nữa" = thời điểm hiện tại + X phút
- "tới mai" = ngày mai, 08:00
- "X ngày tới" / "X ngày nữa" = ngày hiện tại + X ngày, 08:00
- "đến chủ nhật" = chủ nhật tới, 23:59
- Ngày tuyệt đối "20/03" = 20/03 năm hiện tại (hoặc năm sau nếu đã qua), 23:59
- Ngày tuyệt đối "20/03/2026" = 20/03/2026, 23:59
- Nếu không hiểu cụm thời gian, đặt iso_datetime = null và confidence thấp

Trả kết quả dưới dạng JSON theo schema:
- iso_datetime: chuỗi ISO 8601 hoặc null nếu không hiểu
- interpretation: giải thích ngắn bằng tiếng Việt
- confidence: số từ 0.0 đến 1.0
"""


async def parse_vietnamese_time(
    raw_text: str,
    reference_time: datetime | None = None,
) -> TimeParseResult:
    """Parse cụm thời gian tiếng Việt thành datetime.

    Approach: LLM-based structured output.
    - Input: raw_text (vd "7h tối nay", "tới mai", "trong 2 tiếng")
    - Reference: reference_time hoặc now() nếu None
    - Output: ISO datetime string → parse → validate

    Validation:
        - result <= now() → error="past_time"
        - result > now() + max_valid_days → error="out_of_range"
        - LLM không hiểu → error="unrecognized"
    """
    settings = get_settings()
    tz = ZoneInfo(settings.timezone)

    if reference_time is None:
        reference_time = datetime.now(tz)
    elif reference_time.tzinfo is None:
        reference_time = reference_time.replace(tzinfo=tz)

    # Build prompt and call LLM
    llm = get_llm()
    structured_llm = llm.with_structured_output(TimeParseOutput)

    prompt_text = TIME_PARSE_SYSTEM_PROMPT.format(
        reference_time=reference_time.isoformat()
    )

    try:
        result: TimeParseOutput = await structured_llm.ainvoke(
            [
                {"role": "system", "content": prompt_text},
                {"role": "user", "content": raw_text},
            ]
        )
    except Exception:
        return TimeParseResult(
            datetime=None,
            error="unrecognized",
            raw_input=raw_text,
        )

    # Check if LLM could not understand the time expression
    if result.iso_datetime is None or result.confidence < 0.3:
        return TimeParseResult(
            datetime=None,
            error="unrecognized",
            raw_input=raw_text,
        )

    # Parse the ISO datetime string
    try:
        parsed_dt = datetime.fromisoformat(result.iso_datetime)
        # Ensure timezone-aware with Asia/Ho_Chi_Minh
        if parsed_dt.tzinfo is None:
            parsed_dt = parsed_dt.replace(tzinfo=tz)
        else:
            parsed_dt = parsed_dt.astimezone(tz)
    except (ValueError, TypeError):
        return TimeParseResult(
            datetime=None,
            error="unrecognized",
            raw_input=raw_text,
        )

    # Validate: past time
    now = datetime.now(tz)
    if parsed_dt <= now:
        return TimeParseResult(
            datetime=parsed_dt,
            error="past_time",
            raw_input=raw_text,
        )

    # Validate: out of range (> max_valid_days from now)
    max_valid_days = settings.max_valid_days
    max_future = now + timedelta(days=max_valid_days)
    if parsed_dt > max_future:
        return TimeParseResult(
            datetime=parsed_dt,
            error="out_of_range",
            raw_input=raw_text,
        )

    # Valid result
    return TimeParseResult(
        datetime=parsed_dt,
        error=None,
        raw_input=raw_text,
    )
