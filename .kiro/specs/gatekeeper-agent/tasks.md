# Implementation Plan: GateKeeper Agent (Core AI)

## Overview

Triển khai GateKeeper Agent — LangGraph-based AI agent phục vụ cư dân chung cư đăng ký/sửa/tra cứu pass khách qua hội thoại tiếng Việt. Tiếp cận: xây dựng từ nền tảng (state, config, services) lên tools, nodes, graph wiring, API layer, rồi tests.

**Stack:** Python 3.14, FastAPI, LangGraph, LangChain, SQLAlchemy 2.0, OpenRouter API, pytest, hypothesis.

**Lưu ý:** ORM models (`src/models/tables.py`) đã có sẵn — KHÔNG tạo lại. Code hiện tại là boilerplate cần viết lại hoàn toàn.

## Tasks

- [x] 1. Thiết lập nền tảng: config, database, dependencies
  - [x] 1.1 Cập nhật `src/config.py` — thêm cấu hình OpenRouter và agent
    - Thêm `openrouter_api_key` (env: `OPENROUTER_API_KEY`), `openrouter_base_url` (default `https://openrouter.ai/api/v1`), `model_name` (default `gpt-4o-mini`)
    - Thêm `max_conversation_history: int = 10`, `conversation_ttl_minutes: int = 30`, `max_valid_days: int = 30`
    - Thêm `timezone: str = "Asia/Ho_Chi_Minh"`
    - Xoá field `openai_api_key` cũ nếu không cần, hoặc giữ fallback
    - _Requirements: 11.6, 11.7, 3.6_

  - [x] 1.2 Cập nhật `src/services/llm.py` — cấu hình ChatOpenAI qua OpenRouter
    - `ChatOpenAI(base_url=settings.openrouter_base_url, api_key=settings.openrouter_api_key, model=settings.model_name, temperature=settings.llm_temperature)`
    - Export hàm `get_llm() -> ChatOpenAI`
    - _Requirements: 14.5_

  - [x] 1.3 Cập nhật `requirements.txt` — thêm dependencies còn thiếu
    - Thêm `hypothesis>=6.100.0`, `langgraph-checkpoint-postgres>=2.0.0`
    - Đảm bảo `langchain-openai>=0.3.0`, `langgraph>=0.2.0` đã có
    - _Requirements: 16.1_

  - [x] 1.4 Cập nhật `.env.example` — thêm biến môi trường mới
    - Thêm `OPENROUTER_API_KEY=`, `OPENROUTER_BASE_URL=https://openrouter.ai/api/v1`, `MODEL_NAME=gpt-4o-mini`
    - _Requirements: 14.5_

- [x] 2. Xây dựng AgentState và Pydantic schemas
  - [x] 2.1 Viết `src/agents/state.py` — định nghĩa AgentState TypedDict
    - Đầy đủ các trường theo design: message, resident_id, history, conversation_id, intent, visitor_name, visitor_type, apartment_code, valid_until_raw, max_uses, visitor_phone, note, available_apartments, missing_fields, needs_clarification, clarify_count, target_pass_id, target_pass, pass_created, pass_updated, changes, queried_passes, qr_token, otp_code, pending_intent, response, error, error_code, used_defaults
    - _Requirements: 1.5, 2.1, 4.2_

  - [x] 2.2 Viết `src/models/schemas.py` — Pydantic schemas cho API và LLM structured output
    - `ChatRequest(message: str, conversation_id: str | None)`
    - `ChatResponse(conversation_id, response, intent, needs_clarification, missing_fields, error_code, pass_, qr_token, otp_code, passes)`
    - `PassInfo(pass_id, visitor_name, visitor_type, apartment_code, valid_from, valid_until, max_uses, use_count, status)`
    - `ErrorResponse(detail, retry_after)`
    - `IntentClassification(intent, confidence, reasoning)`
    - `VisitorExtraction(visitor_name, visitor_type, apartment_code, valid_until_raw, max_uses, visitor_phone, note)`
    - `TimeParseOutput(iso_datetime, interpretation, confidence)`
    - _Requirements: 14.1, 14.2, 2.5_

- [x] 3. Xây dựng services layer
  - [x] 3.1 Viết `src/services/token_generator.py` — sinh QR token và OTP
    - `generate_qr_token() -> tuple[str, str]`: `secrets.token_urlsafe(32)`, sha256 hash
    - `generate_otp() -> tuple[str, str]`: 6 chữ số random mật mã, sha256 hash
    - `verify_token(raw_token, stored_hash) -> bool`
    - `verify_otp(raw_otp, stored_hash) -> bool`
    - _Requirements: 6.2, 6.3_

  - [x] 3.2 Viết `src/services/time_parser.py` — phân tích cụm thời gian tiếng Việt
    - `TimeParseResult` dataclass: datetime, error, raw_input
    - `parse_vietnamese_time(raw_text, reference_time?) -> TimeParseResult`
    - Dùng LLM structured output (`TimeParseOutput`) để phân tích
    - Validate: quá khứ → `past_time`, >30 ngày → `out_of_range`, không hiểu → `unrecognized`
    - Timezone: `Asia/Ho_Chi_Minh`
    - _Requirements: 3.1, 3.2, 3.3, 3.5, 3.6_

  - [x] 3.3 Viết `src/services/conversation_store.py` — factory cho checkpointer
    - `get_conversation_store(env, database_url?) -> BaseCheckpointSaver`
    - Dev/test: `MemorySaver()`
    - Prod: `PostgresSaver.from_conn_string(database_url)`
    - _Requirements: 11.3, 11.8_

- [x] 4. Checkpoint — đảm bảo foundation hoạt động
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Xây dựng tools (DB operations)
  - [x] 5.1 Viết `src/agents/tools/apartment_tools.py` — truy vấn căn hộ cư dân
    - `get_resident_apartments(db: Session, resident_id: str) -> list[str]`
    - Query: families JOIN family_members WHERE user_id = resident_id
    - _Requirements: 5.1_

  - [x] 5.2 Viết `src/agents/tools/pass_tools.py` — CRUD pass operations
    - `CreatePassResult`, `UpdatePassResult`, `RevokePassResult` dataclasses
    - `create_visitor_pass(db, resident_id, visitor_name, visitor_type, apartment_code, valid_until, max_uses, visitor_phone?, note?) -> CreatePassResult`
      - Verify apartment thuộc resident qua family_members
      - Tạo visitor + pass trong 1 transaction
      - Sinh token + OTP, lưu hash, kiểm tra OTP collision (max 5 lần sinh lại)
      - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.7, 6.8_
    - `list_active_passes(db, resident_id, visitor_name_filter?, apartment_filter?, limit=50) -> list[PassInfo]`
      - WHERE resident_id match, status=active, valid_until >= now(), use_count < max_uses
      - ORDER BY valid_until ASC, LIMIT 50
      - Không trả token_hash, otp_hash
      - _Requirements: 9.1, 9.3, 9.5, 9.6_
    - `update_pass_tool(db, resident_id, pass_id, updates) -> UpdatePassResult`
      - Kiểm tra sở hữu (pass_not_owned nếu không match)
      - Validate max_uses >= use_count
      - _Requirements: 7.5, 7.7, 10.3, 10.4_
    - `revoke_pass(db, resident_id, pass_id) -> RevokePassResult`
      - Kiểm tra sở hữu, đặt status='revoked'
      - Idempotent: đã revoked → thành công + ghi chú
      - _Requirements: 8.2, 8.4, 10.3, 10.4_

- [x] 6. Xây dựng prompts
  - [x] 6.1 Viết `src/agents/prompts/__init__.py` và các prompt modules
    - `src/agents/prompts/classify.py`: `CLASSIFY_INTENT_PROMPT` — system prompt phân loại ý định, few-shot tiếng Việt cho create/update/query/unclear
    - `src/agents/prompts/extract.py`: `EXTRACT_VISITOR_PROMPT` — prompt trích xuất thông tin khách, kèm schema mong muốn
    - `src/agents/prompts/respond.py`: `RESPOND_PROMPT` — prompt sinh câu trả lời tiếng Việt gọn ≤500 chars, không chứa credentials
    - _Requirements: 1.1, 2.1, 12.1, 12.4_

- [x] 7. Xây dựng nodes
  - [x] 7.1 Viết `src/agents/nodes/classify_intent.py`
    - Nếu có pending_intent và tin nhắn mới không phải yêu cầu mới → giữ intent cũ
    - Gọi LLM `with_structured_output(IntentClassification)`
    - Normalize intent: ngoài tập hợp lệ → `unclear`
    - _Requirements: 1.1, 1.2, 1.4, 1.5_

  - [x] 7.2 Viết `src/agents/nodes/extract_visitor_info.py`
    - Merge giá trị cũ từ pending_intent
    - Gọi LLM `with_structured_output(VisitorExtraction)`
    - Chuẩn hoá visitor_type → {shipper, guest, helper, other}
    - Chuẩn hoá apartment_code → upper().strip()
    - Merge: giữ giá trị cũ khi trường mới là None
    - Retry 1 lần nếu LLM trả sai schema
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_

  - [x] 7.3 Viết `src/agents/nodes/resolve_apartment.py`
    - Gọi `get_resident_apartments(db, resident_id)`
    - Logic: 0 căn → error no_apartment, 1 căn tự chọn, nhiều căn + không nêu → hỏi, nêu sai → lỗi apartment_not_owned
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

  - [x] 7.4 Viết `src/agents/nodes/validate_fields.py` — conditional edge function
    - Kiểm tra 3 trường bắt buộc: visitor_name, visitor_type, apartment_code
    - Trả `"issue_pass"` hoặc `"ask_missing_fields"`
    - _Requirements: 4.1, 4.2, 4.6_

  - [x] 7.5 Viết `src/agents/nodes/ask_missing_fields.py`
    - Sinh câu hỏi tiếng Việt nêu trường thiếu
    - Đếm clarify_count, >= 3 → reset pending_intent + thông báo mô tả lại
    - Lưu pending_intent: {intent, extracted, missing_fields}
    - _Requirements: 4.3, 4.4, 4.7_

  - [x] 7.6 Viết `src/agents/nodes/issue_pass.py`
    - Parse valid_until_raw qua `parse_vietnamese_time()`
    - Xử lý lỗi time: past_time, out_of_range, unrecognized → default +1 ngày
    - Gọi `create_visitor_pass()` tool
    - Trả pass_created, qr_token, otp_code, used_defaults
    - _Requirements: 3.1, 3.3, 3.5, 6.1, 6.4, 6.5, 12.3_

  - [x] 7.7 Viết `src/agents/nodes/resolve_target_pass.py`
    - Gọi `list_active_passes(db, resident_id)`
    - 0 pass → error pass_not_found
    - Dùng LLM matching tên khách từ message
    - 1 match → target_pass_id, nhiều → pass_ambiguous + hỏi
    - _Requirements: 7.1, 7.2, 7.3, 7.4_

  - [x] 7.8 Viết `src/agents/nodes/ask_which_pass.py`
    - Sinh câu hỏi liệt kê pass candidates (tên khách + valid_until)
    - _Requirements: 7.4_

  - [x] 7.9 Viết `src/agents/nodes/update_pass.py`
    - Trích xuất updates từ message (valid_until_raw, max_uses)
    - Parse time nếu có, validate
    - Gọi `update_pass_tool()`
    - _Requirements: 7.5, 7.6, 7.7, 7.8_

  - [x] 7.10 Viết `src/agents/nodes/revoke_pass.py`
    - Xác nhận ý định thu hồi (hỏi confirm nếu lần đầu)
    - Gọi `revoke_pass()` tool
    - _Requirements: 8.1, 8.2, 8.3, 8.4_

  - [x] 7.11 Viết `src/agents/nodes/query_passes.py`
    - Trích xuất filter từ message (tên khách, apartment)
    - Gọi `list_active_passes()` với filter
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

  - [x] 7.12 Viết `src/agents/nodes/respond.py`
    - Build context từ state (intent, error_code, pass_created, etc.)
    - Gọi LLM với RESPOND_PROMPT
    - Enforce max 500 chars
    - KHÔNG bao giờ chứa qr_token/otp_code trong text
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6_

- [x] 8. Checkpoint — đảm bảo nodes hoạt động riêng lẻ
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 9. Wiring: LangGraph StateGraph
  - [x] 9.1 Viết `src/agents/graph.py` — build_graph() và compile
    - Tạo StateGraph(AgentState)
    - Add nodes: classify_intent, extract_visitor_info, resolve_apartment, ask_missing_fields, issue_pass, resolve_target_pass, ask_which_pass, update_pass, revoke_pass, query_passes, respond
    - Add conditional edges:
      - START → classify_intent
      - classify_intent → {create: extract, update: resolve_target_pass, query: query_passes, unclear: respond}
      - extract → resolve_apartment
      - resolve_apartment → validate_fields (conditional) → {issue_pass, ask_missing_fields}
      - resolve_apartment (error) → respond
      - resolve_target_pass → {1 pass: check revoke/update, multiple: ask_which_pass, 0: respond}
      - issue_pass → respond
      - update_pass → respond
      - query_passes → respond
      - ask_missing_fields → END
      - ask_which_pass → END
      - respond → END
    - Compile graph với checkpointer từ `get_conversation_store()`
    - _Requirements: 1.1, 4.6, 7.1, 9.1_

- [x] 10. Xây dựng API layer
  - [x] 10.1 Viết `src/api/deps.py` — stub auth dependency
    - `SessionContext` dataclass: resident_id, role, full_name
    - `get_current_resident(request)`: đọc headers X-Resident-Id, X-Role, X-Full-Name
    - Trả 401 nếu thiếu resident_id, 403 nếu role != resident
    - _Requirements: 10.1, 10.6, 10.7, 14.3_

  - [x] 10.2 Viết `src/api/routes.py` — endpoint chat và health
    - `POST /api/v1/chat`: nhận ChatRequest, chạy graph, trả ChatResponse
      - Sinh conversation_id nếu thiếu
      - Kiểm tra conversation ownership (403 nếu cross-resident)
      - Xử lý exception: DB error → 503, business error → 200 + error_code
      - Loại exception gốc khỏi response
    - `GET /api/v1/agent/health`: trả model name, graph nodes, DB status
    - _Requirements: 11.1, 11.2, 11.4, 11.5, 13.3, 13.4, 13.6, 14.1, 14.2, 14.4, 14.5_

  - [x] 10.3 Cập nhật `src/main.py` — mount router, error handlers
    - Import và include router
    - Global exception handler cho DatabaseError → 503
    - CORS middleware
    - _Requirements: 13.4, 14.6_

- [x] 11. Xây dựng error handling và logging
  - [x] 11.1 Viết `safe_node_wrapper` trong graph hoặc utility
    - Try-except cho mỗi node: LLMTimeoutError → response bận, DatabaseError → raise, Exception → log + response lỗi
    - Log ERROR kèm conversation_id, resident_id
    - KHÔNG log qr_token, otp_code, token_hash, otp_hash
    - _Requirements: 13.1, 13.2, 13.5, 13.6_

- [x] 12. Checkpoint — đảm bảo full flow hoạt động
  - Ensure all tests pass, ask the user if questions arise.

- [x] 13. Viết unit tests
  - [x] 13.1 Viết `tests/conftest.py` — fixtures chung
    - `db_session`: SQLite in-memory, tạo bảng từ Base.metadata
    - `mock_llm`: mock ChatOpenAI trả structured output cố định
    - `sample_resident`: user + family + family_member (1 căn)
    - `sample_multi_resident`: user thuộc 2 căn
    - `sample_active_pass`: pass đang active cho resident
    - _Requirements: 16.7_

  - [x] 13.2 Viết `tests/test_agents/test_classify_intent.py`
    - Test 4 intent labels với mock LLM
    - Test fallback khi LLM trả giá trị ngoài tập hợp lệ
    - Test pending_intent được giữ khi tin nhắn unclear
    - _Requirements: 1.1, 1.2, 1.4, 16.1_

  - [x] 13.3 Viết `tests/test_agents/test_extract_visitor_info.py`
    - Test trích xuất đầy đủ trường
    - Test merge giá trị cũ khi giá trị mới None
    - Test retry khi schema mismatch
    - _Requirements: 2.1, 2.6, 2.7, 16.1_

  - [x] 13.4 Viết `tests/test_agents/test_graph_flow.py`
    - Test flow create đủ trường (end-to-end mock)
    - Test flow create thiếu trường → ask_missing
    - Test flow update 1 pass
    - Test flow update nhiều pass → ask_which
    - Test flow query
    - Test flow unclear
    - _Requirements: 16.2_

  - [x] 13.5 Viết `tests/test_tools/test_pass_tools.py`
    - Test create_visitor_pass thành công
    - Test ownership enforcement: thao tác pass người khác → pass_not_owned, DB không đổi
    - Test revoke idempotent: gọi 2 lần cho cùng pass → cùng kết quả
    - Test max_uses < use_count → bị từ chối
    - _Requirements: 10.3, 10.4, 8.4, 7.7, 16.3, 16.6_

  - [x] 13.6 Viết `tests/test_tools/test_apartment_tools.py`
    - Test trả danh sách apartment cho resident
    - Test trả rỗng khi resident không thuộc family nào
    - _Requirements: 5.1_

  - [x] 13.7 Viết `tests/test_api/test_routes.py`
    - Test POST /api/v1/chat thành công
    - Test 401 khi thiếu X-Resident-Id
    - Test 403 khi role != resident
    - Test 422 khi body không hợp lệ
    - Test GET /api/v1/agent/health
    - _Requirements: 14.1, 14.2, 14.4, 14.5, 10.6, 10.7_

  - [x] 13.8 Viết `tests/test_services/test_token_generator.py`
    - Test generate_qr_token format và hash match
    - Test generate_otp: 6 chữ số, hash match
    - Test verify_token và verify_otp
    - _Requirements: 6.2, 6.3_

- [x] 14. Viết property-based tests
  - [x] 14.1 Viết `tests/test_properties/test_normalization.py`
    - **Property 1: Intent normalization luôn trả nhãn hợp lệ**
    - **Property 2: Chuẩn hoá visitor_type luôn trả giá trị hợp lệ**
    - **Property 3: Chuẩn hoá apartment_code là idempotent**
    - **Validates: Requirements 1.1, 1.2, 2.3, 2.4**

  - [x] 14.2 Viết `tests/test_properties/test_merge.py`
    - **Property 4: Merge extraction giữ nguyên giá trị cũ khi giá trị mới là None**
    - **Validates: Requirements 2.7, 4.5**

  - [x] 14.3 Viết `tests/test_properties/test_credentials.py`
    - **Property 8: Token/OTP hash round-trip**
    - **Property 9: Credentials không bao giờ lộ ra ngoài trường chuyên dụng**
    - **Validates: Requirements 6.2, 6.3, 6.6, 9.6, 12.6**

  - [x] 14.4 Viết `tests/test_agents/test_validate_fields.py`
    - **Property 7: validate_fields routing chính xác theo trường bắt buộc**
    - **Validates: Requirements 4.2, 4.6**

  - [x] 14.5 Viết `tests/test_tools/test_pass_tools_pbt.py`
    - **Property 10: Ownership enforcement — cách ly dữ liệu giữa cư dân**
    - **Property 11: Revoke pass là idempotent**
    - **Property 12: Query passes chỉ trả pass hợp lệ, giới hạn 50, sắp xếp đúng**
    - **Property 14: max_uses update validation**
    - **Validates: Requirements 10.3, 10.4, 8.4, 9.1, 9.5, 7.7**

  - [x] 14.6 Viết `tests/test_services/test_time_parser_pbt.py`
    - **Property 5: Time_Parser round-trip (format → parse ≈ gốc)**
    - **Property 6: Time validation — quá khứ và vượt 30 ngày bị từ chối**
    - **Validates: Requirements 3.1, 3.3, 3.6, 16.4**

  - [x] 14.7 Viết `tests/test_services/test_conversation_store_pbt.py`
    - **Property 13: Conversation isolation — cross-resident access bị chặn**
    - **Property 16: Lịch sử hội thoại giới hạn 10 lượt**
    - **Validates: Requirements 11.4, 11.5, 11.6**

  - [x] 14.8 Viết `tests/test_properties/test_response.py`
    - **Property 17: Response không vượt 500 ký tự**
    - **Validates: Requirements 12.4**

- [x] 15. Lint và quality checks
  - [x] 15.1 Chạy `ruff check src/ tests/` và sửa mọi lỗi
    - Đảm bảo zero warnings
    - _Requirements: 16.8_

- [x] 16. Final checkpoint — đảm bảo toàn bộ tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks đánh dấu `*` là optional (property-based tests) — có thể bỏ qua cho MVP nhanh hơn
- Mỗi task tham chiếu requirements cụ thể để dễ truy vết
- ORM models (`src/models/tables.py`) đã có sẵn, KHÔNG tạo lại
- Mọi test dùng SQLite in-memory, không chạm PostgreSQL thật
- OpenRouter API key cấu hình qua env `OPENROUTER_API_KEY`, base_url `https://openrouter.ai/api/v1`
- Stub auth dependency dùng headers (X-Resident-Id, X-Role, X-Full-Name) cho dev
- Conversation store: MemorySaver cho dev/test, PostgresSaver cho prod
