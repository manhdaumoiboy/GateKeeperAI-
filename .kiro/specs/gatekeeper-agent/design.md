# Design Document — GateKeeper Agent (Core AI)

## Tổng quan (Overview)

GateKeeper Agent là một LangGraph-based AI agent phục vụ cư dân chung cư qua giao diện
chat tiếng Việt. Agent xử lý ba nhóm ý định chính: **tạo pass** (đăng ký khách),
**sửa/thu hồi pass** và **tra cứu pass**. Agent được triển khai dưới dạng FastAPI
endpoint, dùng chung PostgreSQL với tầng Web, và giữ trạng thái hội thoại nhiều lượt
qua LangGraph checkpointer.

**Nguyên tắc thiết kế cốt lõi:**

- **Bảo mật quyền sở hữu**: `resident_id` luôn lấy từ session, mọi truy vấn đều kèm
  điều kiện sở hữu — LLM chọn "sửa gì", code quyết định "được sửa cái nào".
- **Hợp đồng rõ ràng**: Endpoint `POST /api/v1/chat` có schema cố định để Web Dev
  code song song.
- **Tách biệt LLM logic và DB logic**: Node dùng LLM để hiểu ngôn ngữ, tool thực thi
  DB operation với validation riêng — LLM không bao giờ sinh SQL hay trực tiếp
  quyết định quyền truy cập.
- **Fallback graceful**: Mọi exception trong graph đều bị bắt, chuyển sang node
  `respond` với thông báo lỗi — agent không bao giờ trả 500 cho lỗi nghiệp vụ.

---

## Kiến trúc (Architecture)

### High-Level Architecture

```mermaid
graph TB
    subgraph Client
        FE[Frontend - React]
    end

    subgraph FastAPI Process
        AUTH[get_current_resident<br/>dependency - BE cung cấp]
        ROUTE[POST /api/v1/chat<br/>routes.py]
        GRAPH[LangGraph StateGraph<br/>graph.py]
        TOOLS[Pass Tools<br/>tools/]
        STORE[Conversation Store<br/>LangGraph Checkpointer]
    end

    subgraph External
        LLM_API[OpenAI API<br/>gpt-4o-mini]
        DB[(PostgreSQL<br/>Shared DB)]
    end

    FE -->|HTTP + JWT| AUTH
    AUTH -->|SessionContext| ROUTE
    ROUTE -->|invoke graph| GRAPH
    GRAPH -->|call| LLM_API
    GRAPH -->|call| TOOLS
    TOOLS -->|SQLAlchemy| DB
    STORE -->|checkpointer| DB
```

### Quyết định kiến trúc

| Quyết định | Lựa chọn | Lý do |
|---|---|---|
| Graph framework | LangGraph StateGraph | Hỗ trợ rẽ nhánh, loop hỏi lại, checkpointer native |
| LLM | gpt-4o-mini | Đủ cho classify + extract tiếng Việt, chi phí thấp |
| Checkpointer (prod) | `langgraph-checkpoint-postgres` | Bền vững qua restart, cùng DB hiện có |
| Checkpointer (dev/test) | `MemorySaver` | Nhanh, không cần DB, dễ reset |
| ORM | SQLAlchemy 2.0 typed | Đã có sẵn 6 bảng trong `src/models/tables.py` |
| Time parsing | LLM-based (structured output) | Tiếng Việt đa dạng, rule-based quá phức tạp; LLM hiểu ngữ cảnh |
| Auth dependency | Stub `get_current_resident` | AI dev trước, BE cung cấp implementation thật sau |
| Migration | Alembic (chưa init, sẽ init) | Quản lý schema thay đổi trên PG shared |

---

## Thành phần và Giao diện (Components and Interfaces)

### Cấu trúc thư mục

```
src/
├── agents/
│   ├── __init__.py
│   ├── state.py              # AgentState TypedDict
│   ├── graph.py              # build_graph(), compile StateGraph
│   ├── nodes/
│   │   ├── __init__.py
│   │   ├── classify_intent.py
│   │   ├── extract_visitor_info.py
│   │   ├── validate_fields.py       # conditional edge function
│   │   ├── ask_missing_fields.py
│   │   ├── resolve_apartment.py
│   │   ├── issue_pass.py
│   │   ├── resolve_target_pass.py
│   │   ├── ask_which_pass.py
│   │   ├── update_pass.py
│   │   ├── query_passes.py
│   │   ├── revoke_pass.py
│   │   └── respond.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── pass_tools.py            # create, list, update, revoke
│   │   └── apartment_tools.py       # get_resident_apartments
│   └── prompts/
│       ├── __init__.py
│       ├── classify.py              # CLASSIFY_INTENT_PROMPT
│       ├── extract.py               # EXTRACT_VISITOR_PROMPT
│       └── respond.py               # RESPOND_PROMPT
├── api/
│   ├── __init__.py
│   ├── deps.py                      # get_current_resident stub, get_db
│   └── routes.py                    # /api/v1/chat, /api/v1/agent/health
├── services/
│   ├── __init__.py
│   ├── llm.py                       # get_llm()
│   ├── time_parser.py               # parse_vietnamese_time()
│   ├── token_generator.py           # generate_qr_token(), generate_otp()
│   └── conversation_store.py        # ConversationStoreInterface + factory
├── models/
│   ├── __init__.py
│   ├── tables.py                    # 6 ORM models (đã có)
│   └── schemas.py                   # Pydantic: ChatRequest, ChatResponse, etc.
├── config.py                        # Settings
├── database.py                      # engine, SessionLocal, get_db
└── main.py                          # FastAPI app
```

### LangGraph StateGraph — Luồng chi tiết

```mermaid
graph TD
    START([START]) --> classify[classify_intent]

    classify -->|intent=create| extract[extract_visitor_info]
    classify -->|intent=update| resolve_pass[resolve_target_pass]
    classify -->|intent=query| query[query_passes]
    classify -->|intent=unclear| ask_clarify[respond - unclear]

    extract --> resolve_apt[resolve_apartment]
    resolve_apt -->|apartment resolved| validate{validate_fields}
    resolve_apt -->|ambiguous/not_owned| respond_apt_err[respond - apartment error]

    validate -->|missing fields| ask_missing[ask_missing_fields]
    validate -->|all fields OK| issue[issue_pass]

    resolve_pass -->|0 passes| respond_no_pass[respond - no active pass]
    resolve_pass -->|1 pass| check_revoke{is revoke?}
    resolve_pass -->|multiple| ask_which[ask_which_pass]

    check_revoke -->|yes| confirm_revoke[respond - confirm revoke]
    check_revoke -->|no| update[update_pass]

    issue --> respond_ok[respond]
    update --> respond_ok
    query --> respond_ok
    ask_missing --> END([END])
    ask_which --> END
    ask_clarify --> END
    respond_apt_err --> END
    respond_no_pass --> END
    confirm_revoke --> END
    respond_ok --> END
```

### Node Specifications


#### 1. `classify_intent` node

**Trách nhiệm:** Phân loại tin nhắn thành `create | update | query | unclear`.

**Input từ state:** `message`, `history`, `pending_intent`

**Output vào state:** `intent`

**Logic:**
```python
async def classify_intent(state: AgentState) -> dict:
    # Nếu có pending_intent và tin nhắn mới là phần bổ sung → giữ intent cũ
    if state.get("pending_intent") and not _is_new_request(state["message"]):
        return {"intent": state["pending_intent"]["intent"]}

    # Gọi LLM với structured output
    result = await llm.with_structured_output(IntentClassification).ainvoke(
        CLASSIFY_INTENT_PROMPT.format(
            message=state["message"],
            history=format_history(state.get("history", []))
        )
    )

    intent = result.intent if result.intent in VALID_INTENTS else "unclear"
    return {"intent": intent}
```

**Prompt structure (`CLASSIFY_INTENT_PROMPT`):**
- System: "Bạn là bộ phân loại ý định. Chỉ trả về một trong: create, update, query, unclear."
- Kèm ví dụ few-shot tiếng Việt cho mỗi nhãn
- User: tin nhắn hiện tại + 3 lượt gần nhất

---

#### 2. `extract_visitor_info` node

**Trách nhiệm:** Trích xuất thông tin khách từ tin nhắn + history.

**Input:** `message`, `history`, `pending_intent` (nếu có giá trị cũ)

**Output:** `visitor_name`, `visitor_type`, `apartment_code`, `valid_until_raw`,
`max_uses`, `visitor_phone`, `note`

**Logic:**
```python
async def extract_visitor_info(state: AgentState) -> dict:
    # Merge giá trị cũ từ pending_intent
    existing = state.get("pending_intent", {}).get("extracted", {})

    result = await llm.with_structured_output(VisitorExtraction).ainvoke(
        EXTRACT_VISITOR_PROMPT.format(
            message=state["message"],
            history=format_history(state.get("history", [])),
            existing=json.dumps(existing, ensure_ascii=False),
        )
    )

    # Chuẩn hoá
    extracted = result.model_dump()
    if extracted.get("visitor_type"):
        extracted["visitor_type"] = normalize_visitor_type(extracted["visitor_type"])
    if extracted.get("apartment_code"):
        extracted["apartment_code"] = extracted["apartment_code"].upper().strip()

    # Merge: giữ giá trị cũ nếu trường mới là None
    for key, val in existing.items():
        if extracted.get(key) is None and val is not None:
            extracted[key] = val

    return extracted
```

**Schema `VisitorExtraction`:**
```python
class VisitorExtraction(BaseModel):
    visitor_name: str | None = None
    visitor_type: str | None = None       # raw, sẽ normalize sau
    apartment_code: str | None = None
    valid_until_raw: str | None = None    # cụm thời gian thô, vd "7h tối nay"
    max_uses: int | None = None
    visitor_phone: str | None = None
    note: str | None = None
```

**Retry logic:** Nếu LLM trả JSON không khớp schema → thử lại 1 lần. Nếu vẫn fail →
`{"error": "extraction_failed"}`.

---

#### 3. `resolve_apartment` node

**Trách nhiệm:** Xác định apartment_code hợp lệ cho cư dân.

**Input:** `apartment_code` (từ extraction), `resident_id`

**Output:** `apartment_code` (confirmed) hoặc `error_code`

**Logic:**
```python
async def resolve_apartment(state: AgentState, db: Session) -> dict:
    apartments = get_resident_apartments(db, state["resident_id"])

    if not apartments:
        return {"error_code": "no_apartment", "needs_clarification": True}

    extracted_apt = state.get("apartment_code")

    if extracted_apt:
        if extracted_apt in apartments:
            return {"apartment_code": extracted_apt}
        else:
            return {
                "error_code": "apartment_not_owned",
                "available_apartments": apartments,
                "needs_clarification": True,
            }

    if len(apartments) == 1:
        return {"apartment_code": apartments[0]}

    return {
        "error_code": "apartment_ambiguous",
        "available_apartments": apartments,
        "needs_clarification": True,
    }
```

---

#### 4. `validate_fields` (conditional edge function)

**Trách nhiệm:** Kiểm tra 3 trường bắt buộc đã đủ chưa → route sang `issue_pass`
hoặc `ask_missing_fields`.

```python
def validate_fields(state: AgentState) -> str:
    required = ["visitor_name", "visitor_type", "apartment_code"]
    missing = [f for f in required if not state.get(f)]
    if missing:
        return "ask_missing_fields"
    return "issue_pass"
```

---

#### 5. `ask_missing_fields` node

**Trách nhiệm:** Sinh câu hỏi tiếng Việt nêu tên trường thiếu, lưu pending_intent.

**Output:** `response`, `needs_clarification = True`, `missing_fields`, `pending_intent`

```python
async def ask_missing_fields(state: AgentState) -> dict:
    required = ["visitor_name", "visitor_type", "apartment_code"]
    missing = [f for f in required if not state.get(f)]

    # Đếm số lượt đã hỏi
    clarify_count = state.get("clarify_count", 0) + 1
    if clarify_count >= 3:
        return {
            "response": "Mình không lấy đủ thông tin sau nhiều lần hỏi. "
                        "Bạn mô tả lại yêu cầu từ đầu nhé!",
            "error_code": "clarification_exhausted",
            "needs_clarification": False,
            "pending_intent": None,
        }

    field_names_vi = {
        "visitor_name": "tên khách",
        "visitor_type": "loại khách (shipper/guest/helper/other)",
        "apartment_code": "mã căn hộ",
    }
    missing_vi = [field_names_vi[f] for f in missing]

    return {
        "response": f"Mình cần thêm thông tin: {', '.join(missing_vi)}. Bạn cho mình biết nhé!",
        "needs_clarification": True,
        "missing_fields": missing,
        "clarify_count": clarify_count,
        "pending_intent": {
            "intent": "create",
            "extracted": {k: state.get(k) for k in VisitorExtraction.model_fields},
            "missing_fields": missing,
        },
    }
```

---

#### 6. `issue_pass` node

**Trách nhiệm:** Parse time, gọi tool `create_visitor_pass`, lưu kết quả.

**Logic:**
```python
async def issue_pass(state: AgentState, db: Session) -> dict:
    # 1. Parse valid_until
    valid_until_raw = state.get("valid_until_raw")
    if valid_until_raw:
        parse_result = parse_vietnamese_time(valid_until_raw)
        if parse_result.error == "past_time":
            return {"error_code": "past_time", "needs_clarification": True, ...}
        if parse_result.error == "out_of_range":
            return {"error_code": "time_out_of_range", "needs_clarification": True, ...}
        if parse_result.error == "unrecognized":
            valid_until = now_hcm() + timedelta(days=1)  # default
        else:
            valid_until = parse_result.datetime
    else:
        valid_until = now_hcm() + timedelta(days=1)

    # 2. Gọi tool
    result = create_visitor_pass(
        db=db,
        resident_id=state["resident_id"],
        visitor_name=state["visitor_name"],
        visitor_type=state["visitor_type"],
        apartment_code=state["apartment_code"],
        valid_until=valid_until,
        max_uses=state.get("max_uses", 1),
        visitor_phone=state.get("visitor_phone"),
        note=state.get("note"),
    )

    if result.error:
        return {"error_code": "db_write_failed", "error": result.error}

    return {
        "pass_created": result.pass_data,
        "qr_token": result.qr_token,    # raw, chỉ lần này
        "otp_code": result.otp_code,    # raw, chỉ lần này
        "used_defaults": result.used_defaults,
    }
```

---

#### 7. `resolve_target_pass` node

**Trách nhiệm:** Tìm pass đang active khớp mô tả của cư dân.

```python
async def resolve_target_pass(state: AgentState, db: Session) -> dict:
    passes = list_active_passes(db, state["resident_id"])

    if not passes:
        return {"error_code": "pass_not_found", "active_passes": []}

    # Dùng LLM matching tên khách từ message với danh sách pass
    matched = match_pass_by_description(
        state["message"], state.get("history", []), passes
    )

    if len(matched) == 1:
        return {"target_pass_id": matched[0].id, "target_pass": matched[0]}
    elif len(matched) > 1:
        return {
            "error_code": "pass_ambiguous",
            "candidate_passes": matched,
            "needs_clarification": True,
        }
    else:
        return {"error_code": "pass_not_found", "active_passes": passes}
```

---

#### 8. `update_pass` node

**Trách nhiệm:** Cập nhật `valid_until` và/hoặc `max_uses` cho target pass.

```python
async def update_pass_node(state: AgentState, db: Session) -> dict:
    updates = extract_pass_updates(state["message"], state.get("history", []))

    if "valid_until_raw" in updates:
        parse_result = parse_vietnamese_time(updates["valid_until_raw"])
        # Áp dụng cùng logic time validation như issue_pass
        ...

    result = update_pass_tool(
        db=db,
        resident_id=state["resident_id"],
        pass_id=state["target_pass_id"],
        updates=updates,
    )

    if result.error == "pass_not_owned":
        return {"error_code": "pass_not_found"}  # cùng message, ẩn thông tin
    if result.error == "max_uses_below_use_count":
        return {"error_code": "max_uses_below_use_count", ...}

    return {"pass_updated": result.pass_data, "changes": result.changes}
```

---

#### 9. `query_passes` node

**Trách nhiệm:** Tra cứu pass đang active, áp filter nếu cư dân nêu.

```python
async def query_passes(state: AgentState, db: Session) -> dict:
    filters = extract_query_filters(state["message"])
    passes = list_active_passes(
        db=db,
        resident_id=state["resident_id"],
        visitor_name_filter=filters.get("visitor_name"),
        apartment_filter=filters.get("apartment_code"),
        limit=50,
    )
    return {"queried_passes": passes}
```

---

#### 10. `respond` node

**Trách nhiệm:** Sinh câu trả lời tiếng Việt gọn dựa trên kết quả trong state.

```python
async def respond(state: AgentState) -> dict:
    # Xác định ngữ cảnh trả lời
    context = build_response_context(state)

    response_text = await llm.ainvoke(
        RESPOND_PROMPT.format(
            context=context,
            intent=state["intent"],
            error_code=state.get("error_code"),
        )
    )

    # Enforce max 500 chars
    response_text = response_text[:500]

    # KHÔNG bao giờ chứa qr_token hay otp_code trong text
    return {"response": response_text}
```

---

### Tool Specifications

#### `create_visitor_pass`

```python
def create_visitor_pass(
    db: Session,
    resident_id: str,
    visitor_name: str,
    visitor_type: str,
    apartment_code: str,
    valid_until: datetime,
    max_uses: int = 1,
    visitor_phone: str | None = None,
    note: str | None = None,
) -> CreatePassResult:
    """Tạo visitor + pass trong một transaction.

    Returns:
        CreatePassResult(
            pass_data: PassInfo,    # thông tin pass đã tạo
            qr_token: str,          # token thô (chỉ trả 1 lần)
            otp_code: str,          # OTP thô (chỉ trả 1 lần)
            used_defaults: dict,    # trường nào dùng giá trị mặc định
            error: str | None,
        )

    Security:
        - Verify apartment_code thuộc resident qua family_members
        - OTP collision check: nếu trùng otp_hash cùng apartment + active → sinh lại (max 5)
        - Rollback nếu bất kỳ bước nào fail
    """
```

#### `list_active_passes`

```python
def list_active_passes(
    db: Session,
    resident_id: str,
    visitor_name_filter: str | None = None,
    apartment_filter: str | None = None,
    limit: int = 50,
) -> list[PassInfo]:
    """Lấy pass đang active của cư dân.

    Điều kiện:
        - JOIN visitors ON passes.visitor_id = visitors.id
        - WHERE visitors.resident_id = resident_id
        - AND passes.status = 'active'
        - AND passes.valid_until >= now()
        - AND passes.use_count < passes.max_uses
        - ORDER BY passes.valid_until ASC
        - LIMIT limit

    Không trả token_hash, otp_hash.
    """
```

#### `update_pass_tool`

```python
def update_pass_tool(
    db: Session,
    resident_id: str,
    pass_id: str,
    updates: dict,  # {"valid_until": datetime} | {"max_uses": int} | cả hai
) -> UpdatePassResult:
    """Cập nhật pass, kiểm tra quyền sở hữu.

    Validation:
        - pass.visitor.resident_id == resident_id → nếu không: error="pass_not_owned"
        - max_uses mới >= use_count hiện tại → nếu không: error="max_uses_below_use_count"

    Returns trước/sau.
    """
```

#### `revoke_pass`

```python
def revoke_pass(
    db: Session,
    resident_id: str,
    pass_id: str,
) -> RevokePassResult:
    """Thu hồi pass (status → 'revoked').

    Idempotent: nếu pass đã 'revoked' → trả thành công + ghi chú.
    Security: kiểm tra sở hữu trước.
    """
```

#### `get_resident_apartments`

```python
def get_resident_apartments(db: Session, resident_id: str) -> list[str]:
    """Lấy danh sách apartment_code mà cư dân thuộc.

    Query: families JOIN family_members
           WHERE family_members.user_id = resident_id
    Returns: list of apartment_code strings
    """
```

---

### Service Specifications

#### `time_parser.py`

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class TimeParseResult:
    datetime: datetime | None  # timezone-aware, Asia/Ho_Chi_Minh
    error: str | None          # "past_time" | "out_of_range" | "unrecognized" | None
    raw_input: str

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
        - result > now() + 30 days → error="out_of_range"
        - LLM không hiểu → error="unrecognized"

    Supported formats:
        - Giờ trong ngày: "7h tối nay", "8 giờ sáng mai"
        - Mốc ngày: "tới mai", "đến chủ nhật", "3 ngày tới"
        - Khoảng: "trong 2 tiếng", "30 phút nữa"
        - Tuyệt đối: "20/03", "20/03/2026"
    """
```

#### `token_generator.py`

```python
import hashlib
import secrets

def generate_qr_token() -> tuple[str, str]:
    """Sinh QR token.
    Returns: (raw_token, token_hash)
        - raw_token = secrets.token_urlsafe(32)
        - token_hash = sha256(raw_token).hexdigest()
    """

def generate_otp() -> tuple[str, str]:
    """Sinh OTP 6 chữ số.
    Returns: (raw_otp, otp_hash)
        - raw_otp = 6 chữ số, nguồn ngẫu nhiên mật mã
        - otp_hash = sha256(raw_otp).hexdigest()
    """

def verify_token(raw_token: str, stored_hash: str) -> bool:
    """So sánh hash(raw) với stored_hash."""

def verify_otp(raw_otp: str, stored_hash: str) -> bool:
    """So sánh hash(raw_otp) với stored_hash."""
```

#### `conversation_store.py`

```python
from abc import ABC, abstractmethod
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
# from langgraph.checkpoint.postgres import PostgresSaver  # prod

class ConversationStoreInterface(ABC):
    """Interface ẩn implementation checkpointer."""

    @abstractmethod
    def get_checkpointer(self) -> BaseCheckpointSaver: ...

def get_conversation_store(env: str, database_url: str | None = None) -> BaseCheckpointSaver:
    """Factory: trả MemorySaver cho dev/test, PostgresSaver cho prod.

    Config:
        - max_history: 10 lượt (cấu hình qua Settings)
        - ttl: 30 phút
    """
    if env in ("development", "test"):
        return MemorySaver()
    else:
        # PostgresSaver với connection từ database_url
        from langgraph.checkpoint.postgres import PostgresSaver
        return PostgresSaver.from_conn_string(database_url)
```

---

### API Layer

#### `src/api/deps.py`

```python
from dataclasses import dataclass
from fastapi import Depends, HTTPException, Request
from src.database import get_db

@dataclass
class SessionContext:
    resident_id: str
    role: str
    full_name: str

async def get_current_resident(request: Request) -> SessionContext:
    """STUB — BE sẽ cung cấp implementation thật.

    Dev mode: đọc từ header X-Resident-Id hoặc trả resident cố định.
    Prod mode: BE giải mã JWT → SessionContext.
    """
    # --- STUB for AI development ---
    resident_id = request.headers.get("X-Resident-Id")
    if not resident_id:
        raise HTTPException(status_code=401, detail="unauthorized")
    role = request.headers.get("X-Role", "resident")
    if role != "resident":
        raise HTTPException(status_code=403, detail="forbidden")
    full_name = request.headers.get("X-Full-Name", "Cư dân Test")
    return SessionContext(resident_id=resident_id, role=role, full_name=full_name)
```

#### `src/api/routes.py`

```python
@router.post("/api/v1/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    session: SessionContext = Depends(get_current_resident),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Endpoint chính — nhận tin nhắn, chạy agent, trả phản hồi."""

@router.get("/api/v1/agent/health")
async def agent_health(db: Session = Depends(get_db)) -> dict:
    """Health check: model name, graph nodes, DB status."""
```

#### Pydantic Schemas (`src/models/schemas.py`)

```python
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: str | None = Field(None, description="UUID, None thì server sinh mới")

class PassInfo(BaseModel):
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
    detail: str
    retry_after: int | None = None
```

---

## Mô hình Dữ liệu (Data Models)

### AgentState TypedDict

```python
class AgentState(TypedDict, total=False):
    # === Input (từ API layer) ===
    message: str                    # tin nhắn cư dân vừa gõ
    resident_id: str                # TỪ SESSION, không phải LLM
    history: list[dict]             # lượt hội thoại trước (max 10)
    conversation_id: str            # UUID

    # === Phase 1: Classify ===
    intent: str                     # create | update | query | unclear

    # === Phase 2: Extract (cho create) ===
    visitor_name: str | None
    visitor_type: str | None        # normalized: shipper|guest|helper|other
    apartment_code: str | None      # normalized: uppercase, trimmed
    valid_until_raw: str | None     # cụm thời gian thô
    max_uses: int | None
    visitor_phone: str | None
    note: str | None

    # === Phase 2b: Apartment resolution ===
    available_apartments: list[str]

    # === Phase 3: Validate ===
    missing_fields: list[str]
    needs_clarification: bool
    clarify_count: int              # đếm số lượt hỏi lại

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
    pending_intent: dict | None     # {intent, extracted, missing_fields}

    # === Output ===
    response: str                   # câu trả lời tiếng Việt ≤ 500 chars
    error: str | None
    error_code: str | None
    used_defaults: dict | None      # trường nào dùng default
```

### Pydantic Models cho LLM Structured Output

```python
class IntentClassification(BaseModel):
    """Output từ classify_intent LLM call."""
    intent: Literal["create", "update", "query", "unclear"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str  # internal, không trả user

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
    iso_datetime: str | None = None     # ISO 8601 with timezone
    interpretation: str                  # giải thích bằng tiếng Việt
    confidence: float = Field(ge=0.0, le=1.0)
```

### ORM Models (đã có, source of truth: `src/models/tables.py`)

6 bảng: `users`, `families`, `family_members`, `visitors`, `passes`, `access_logs`.

Không thay đổi schema hiện tại. Các bảng phụ cho LangGraph checkpointer sẽ do
`langgraph-checkpoint-postgres` tự tạo khi khởi động.

### Alembic — Khởi tạo

```bash
# Khởi tạo alembic (AI Engineer thực hiện)
alembic init alembic
# Sửa alembic.ini: sqlalchemy.url = env variable
# Sửa alembic/env.py: import Base từ src.database, target_metadata = Base.metadata
# Tạo migration đầu tiên từ existing tables
alembic revision --autogenerate -m "initial schema from existing tables"
```

---

## Correctness Properties

*Một property là đặc tính hoặc hành vi phải đúng trên mọi lần thực thi hợp lệ của
hệ thống — về bản chất là một phát biểu hình thức về điều hệ thống phải làm.
Properties đóng vai trò cầu nối giữa đặc tả con người đọc được và đảm bảo tính đúng
đắn mà máy kiểm chứng được.*

---

### Property 1: Intent normalization luôn trả nhãn hợp lệ

*For any* chuỗi đầu ra từ LLM (bao gồm chuỗi rỗng, chuỗi ngẫu nhiên, giá trị
ngoài tập hợp lệ), hàm normalize intent SHALL luôn trả về đúng một giá trị thuộc
tập `{create, update, query, unclear}`.

**Validates: Requirements 1.1, 1.2**

---

### Property 2: Chuẩn hoá visitor_type luôn trả giá trị hợp lệ

*For any* chuỗi đầu vào (bao gồm tiếng Việt có dấu, viết tắt, chữ hoa/thường,
chuỗi rỗng), hàm `normalize_visitor_type()` SHALL luôn trả về một giá trị thuộc tập
`{shipper, guest, helper, other}`.

**Validates: Requirements 2.3**

---

### Property 3: Chuẩn hoá apartment_code là idempotent

*For any* chuỗi `s`, `normalize_apartment(normalize_apartment(s)) == normalize_apartment(s)`,
và kết quả luôn bằng `s.upper().strip()`.

**Validates: Requirements 2.4**

---

### Property 4: Merge extraction giữ nguyên giá trị cũ khi giá trị mới là None

*For any* hai đối tượng `VisitorExtraction` `existing` và `new_extraction`, hàm merge
SHALL đảm bảo: với mọi trường `f`, nếu `new_extraction.f` là `None` và `existing.f`
khác `None`, thì kết quả merge có `result.f == existing.f`.

**Validates: Requirements 2.7, 4.5**

---

### Property 5: Time_Parser round-trip (format → parse ≈ gốc)

*For any* `datetime` `t` nằm trong khoảng `[now, now + 30 ngày]` với timezone
`Asia/Ho_Chi_Minh`, việc format `t` thành cụm thời gian tiếng Việt rồi gọi
`parse_vietnamese_time()` SHALL trả về một `datetime` sai lệch không quá 60 giây so
với `t`.

**Validates: Requirements 3.1, 16.4**

---

### Property 6: Time validation — quá khứ và vượt 30 ngày bị từ chối

*For any* `datetime` `t` thoả `t <= now()`, `parse_vietnamese_time` SHALL trả về
`error = "past_time"`. *For any* `datetime` `t` thoả `t > now() + 30 ngày`,
`parse_vietnamese_time` SHALL trả về `error = "out_of_range"`.

**Validates: Requirements 3.3, 3.6**

---

### Property 7: validate_fields routing chính xác theo trường bắt buộc

*For any* `AgentState` chứa tổ hợp bất kỳ của ba trường `visitor_name`,
`visitor_type`, `apartment_code` (mỗi trường có thể `None` hoặc có giá trị), hàm
`validate_fields` SHALL trả về `"issue_pass"` khi và chỉ khi cả ba trường đều khác
`None`, ngược lại trả về `"ask_missing_fields"`.

**Validates: Requirements 4.2, 4.6**

---

### Property 8: Token/OTP hash round-trip

*For any* cặp `(raw_token, token_hash)` trả về bởi `generate_qr_token()`, và cặp
`(raw_otp, otp_hash)` trả về bởi `generate_otp()`: `sha256(raw_token).hexdigest() == token_hash`
và `sha256(raw_otp).hexdigest() == otp_hash`. Đồng thời `raw_otp` luôn khớp regex
`^\d{6}$` và `raw_token` luôn là url-safe base64.

**Validates: Requirements 6.2, 6.3, 16.5**

---

### Property 9: Credentials không bao giờ lộ ra ngoài trường chuyên dụng

*For any* `ChatResponse` mà `qr_token is not None`: `qr_token` và `otp_code` SHALL
không xuất hiện trong trường `response` (text), không xuất hiện trong state được lưu
vào Conversation_Store, và không xuất hiện trong kết quả query passes.

**Validates: Requirements 6.6, 9.6, 12.6**

---

### Property 10: Ownership enforcement — cách ly dữ liệu giữa cư dân

*For any* `(resident_id_A, pass_thuộc_resident_B)` với `A ≠ B`, mọi thao tác
`update_pass`, `revoke_pass`, và `list_active_passes` được gọi với `resident_id_A`
SHALL không trả về và không sửa đổi pass của `resident_B`. Cụ thể:
`update_pass` và `revoke_pass` SHALL trả lỗi `pass_not_owned` và database không thay
đổi.

**Validates: Requirements 10.3, 10.4**

---

### Property 11: Revoke pass là idempotent

*For any* pass `p` thuộc cư dân, sau khi gọi `revoke_pass(resident_id, p.id)` lần
đầu, gọi `revoke_pass(resident_id, p.id)` lần hai SHALL trả về thành công và trạng
thái database giống hệt sau lần gọi đầu (status vẫn là `"revoked"`, các trường khác
không đổi).

**Validates: Requirements 8.4, 16.6**

---

### Property 12: Query passes chỉ trả pass hợp lệ, giới hạn 50, sắp xếp đúng

*For any* tập passes trong database (gồm cả active, expired, revoked, pass của người
khác), `list_active_passes(db, resident_id)` SHALL chỉ trả về pass thoả đồng thời:
`visitor.resident_id == resident_id`, `status == "active"`, `valid_until >= now()`,
`use_count < max_uses`. Kết quả SHALL có `len <= 50` và SHALL sắp xếp theo
`valid_until` tăng dần.

**Validates: Requirements 9.1, 9.3, 9.5**

---

### Property 13: Conversation isolation — cross-resident access bị chặn

*For any* `conversation_id` thuộc `resident_A`, khi `resident_B` (B ≠ A) gửi request
với cùng `conversation_id`, THE Chat_API SHALL trả HTTP 403 và SHALL không nạp bất kỳ
trạng thái nào của conversation đó.

**Validates: Requirements 11.4, 11.5**

---

### Property 14: max_uses update validation

*For any* pass có `use_count = n`, khi gọi `update_pass` với `max_uses = m` mà
`m < n`, THE Pass_Tools SHALL từ chối cập nhật, trả lỗi
`max_uses_below_use_count`, và database không thay đổi.

**Validates: Requirements 7.7**

---

### Property 15: Pending intent được sử dụng khi tin nhắn mới là unclear

*For any* `AgentState` chứa `pending_intent` hợp lệ (có `intent` thuộc tập hợp lệ),
khi tin nhắn mới được phân loại là `unclear`, THE Intent_Classifier SHALL trả về
`intent == pending_intent["intent"]` thay vì `unclear`.

**Validates: Requirements 1.4**

---

### Property 16: Lịch sử hội thoại giới hạn 10 lượt

*For any* conversation có `N` lượt (N > 10), Conversation_Store SHALL chỉ lưu và nạp
đúng 10 lượt gần nhất. `len(loaded_history) == min(N, 10)`.

**Validates: Requirements 11.6**

---

### Property 17: Response không vượt 500 ký tự

*For any* kết quả xử lý của graph (bất kỳ intent, bất kỳ error_code), trường
`response` trong `ChatResponse` SHALL có `len(response) <= 500`.

**Validates: Requirements 12.4**

---

## Xử lý Lỗi (Error Handling)

### Chiến lược tổng quát

```mermaid
graph LR
    A[Node raises exception] --> B{Loại lỗi?}
    B -->|LLM timeout/failure| C[error_code=null<br/>response=busy message<br/>HTTP 503 nếu tất cả retry fail]
    B -->|DB unavailable| D[HTTP 503<br/>retry_after=30]
    B -->|Business logic error| E[HTTP 200<br/>error_code set<br/>response=thông báo tiếng Việt]
    B -->|Validation error| F[HTTP 422<br/>FastAPI default]
    B -->|Auth error| G[HTTP 401/403]
```

### Error flow trong graph

Mỗi node được wrap trong try-except:

```python
async def safe_node_wrapper(node_fn, state: AgentState) -> dict:
    try:
        return await node_fn(state)
    except LLMTimeoutError:
        return {
            "error": "llm_timeout",
            "response": "Hệ thống đang bận, bạn thử lại sau vài giây nhé!",
        }
    except DatabaseError:
        raise  # Để route handler bắt → 503
    except Exception as e:
        logger.error(
            "Node error",
            extra={"conversation_id": state.get("conversation_id"),
                   "resident_id": state.get("resident_id"),
                   "error": str(e)},
        )
        return {
            "error": str(e),
            "response": "Đã có lỗi xảy ra, bạn thử lại nhé.",
        }
```

### Bảng mã lỗi và hành vi

| Lỗi | Nơi phát sinh | HTTP | error_code | Hành vi |
|---|---|---|---|---|
| LLM timeout > 30s | Bất kỳ node nào gọi LLM | 200 hoặc 503 | null | Retry 1 lần, nếu vẫn fail → 503 |
| DB connection lost | Tool hoặc checkpointer | 503 | - | `{"detail": "service_unavailable", "retry_after": 30}` |
| Schema extraction fail | extract_visitor_info | 200 | `extraction_failed` | Retry 1 lần, nếu vẫn fail → hỏi diễn đạt lại |
| Thiếu trường bắt buộc | validate_fields | 200 | `missing_fields` | Hỏi lại, lưu pending |
| Apartment mơ hồ | resolve_apartment | 200 | `apartment_ambiguous` | Liệt kê căn |
| Apartment không thuộc | resolve_apartment | 200 | `apartment_not_owned` | Liệt kê căn hợp lệ |
| Không có apartment | resolve_apartment | 200 | `no_apartment` | Liên hệ BQL |
| Pass không tìm thấy | resolve_target_pass | 200 | `pass_not_found` | Thông báo |
| Nhiều pass khớp | resolve_target_pass | 200 | `pass_ambiguous` | Liệt kê để chọn |
| Pass không thuộc sở hữu | Pass_Tools | 200 | `pass_not_found` | Cùng message (ẩn info) |
| max_uses < use_count | update_pass | 200 | `max_uses_below_use_count` | Nêu use_count hiện tại |
| Thời gian quá khứ | issue_pass/update_pass | 200 | `past_time` | Hỏi lại mốc |
| Thời gian > 30 ngày | issue_pass/update_pass | 200 | `time_out_of_range` | Hỏi lại mốc |
| Hỏi lại 3 lần | ask_missing_fields | 200 | `clarification_exhausted` | Reset pending |
| Session thiếu/sai | deps.py | 401 | - | `{"detail": "unauthorized"}` |
| Role không phải resident | deps.py | 403 | - | `{"detail": "forbidden"}` |
| Conversation ID người khác | routes.py | 403 | - | `{"detail": "forbidden"}` |

### Logging

- Level `ERROR`: mọi exception + conversation_id + resident_id
- Level `WARNING`: LLM retry, schema mismatch
- Level `INFO`: intent classified, pass created/updated/revoked
- **NEVER log**: qr_token, otp_code, token_hash, otp_hash, password_hash

---

## Testing Strategy

### Tổng quan

Dual testing approach: unit tests cho specific examples + property-based tests cho
universal properties. Agent dùng SQLite in-memory cho mọi test (không chạm PG thật).

### Cấu trúc test

```
tests/
├── conftest.py                      # fixtures: db, mock_llm, sample_state
├── test_agents/
│   ├── test_classify_intent.py      # unit + PBT
│   ├── test_extract_visitor_info.py # unit
│   ├── test_validate_fields.py      # PBT (Property 7)
│   ├── test_graph_flow.py           # integration test per branch
│   └── test_error_handling.py       # unit
├── test_tools/
│   ├── test_pass_tools.py           # unit + PBT (Properties 10, 11, 12, 14)
│   └── test_apartment_tools.py      # unit
├── test_services/
│   ├── test_time_parser.py          # PBT (Properties 5, 6)
│   ├── test_token_generator.py      # PBT (Property 8)
│   └── test_conversation_store.py   # PBT (Properties 13, 16)
├── test_api/
│   ├── test_routes.py               # unit + integration
│   └── test_deps.py                 # unit
└── test_properties/
    ├── test_normalization.py        # PBT (Properties 1, 2, 3)
    ├── test_merge.py                # PBT (Property 4)
    ├── test_credentials.py          # PBT (Properties 8, 9)
    └── test_response.py             # PBT (Property 17)
```

### Property-Based Testing

**Library:** `hypothesis` (Python standard cho PBT, đã proven với pytest)

**Cấu hình:**
- Minimum 100 iterations per property (via `@settings(max_examples=100)`)
- Mỗi test có comment tag: `# Feature: gatekeeper-agent, Property N: <title>`

**Dependency bổ sung cần thêm vào `requirements.txt`:**
```
hypothesis>=6.100.0
```

### Unit Test Strategy

- **LLM giả lập:** Mock `ChatOpenAI` trả kết quả cố định cho mỗi test case
- **Database:** SQLite in-memory, fixture tạo bảng + seed data trước mỗi test
- **Fixtures chính:**
  - `db_session`: SQLite session với schema 6 bảng
  - `mock_llm`: trả structured output cố định
  - `sample_resident`: user + family + family_member cho 1 căn
  - `sample_multi_resident`: user thuộc 2 căn
  - `sample_active_pass`: pass đang active
- **Coverage branches:** mỗi nhánh conditional edge trong graph được test riêng

### Integration Test Strategy

- Test full graph invoke (end-to-end) với mock LLM
- Test API endpoint với TestClient (httpx)
- Test conversation multi-turn flow

### Test chạy bằng

```bash
# Unit + Property tests
pytest tests/ -v --tb=short

# Chỉ property tests
pytest tests/test_properties/ -v

# Lint
ruff check src/ tests/

# Evaluation
make eval
```

---
