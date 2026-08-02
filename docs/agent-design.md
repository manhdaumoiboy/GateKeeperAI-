# Agent Design — GateKeeper AI (Core AI)

> Thiết kế phần core AI: LangGraph agent cho cư dân đăng ký / sửa pass khách.
> Phần BE + FE do thành viên khác code — xem mục **Contract cho Web** ở cuối.

---

## 1. Phạm vi Agent

Agent phục vụ **cư dân** qua giao diện chat. Ba việc agent làm:

| Ý định | Hành động DB | Ví dụ câu nói |
|--------|--------------|---------------|
| `create` | INSERT `visitors` + `passes` | "cho shipper Nam vào 7h tối nay" |
| `update` | UPDATE `passes` | "cho khách đó vào thêm 2 lần", "gia hạn tới mai" |
| `query` | SELECT `visitors` + `passes` | "khách nào đang còn hiệu lực?" |

Việc **quét QR/OTP của bảo an KHÔNG qua agent** — đó là API thuần của BE
(tra DB + so hash), không cần LLM.

## 2. Nguyên tắc bảo mật (bắt buộc)

1. **`resident_id` luôn lấy từ session đăng nhập, KHÔNG BAO GIỜ từ output LLM.**
   Mọi query/update đều kèm `WHERE resident_id = <session>`.
   → LLM chọn "sửa gì", code quyết định "được sửa cái nào".
2. Tool từ chối nếu pass không thuộc cư dân đang chat (chống dụ agent sửa pass
   của căn khác).
3. Token QR và OTP chỉ trả về **một lần** lúc tạo; DB chỉ lưu hash.

## 3. State schema

```python
class AgentState(TypedDict, total=False):
    # Input
    message: str              # câu cư dân vừa gõ
    resident_id: str          # TỪ SESSION, không phải LLM
    history: list[dict]       # hội thoại trước đó

    # Phân loại
    intent: str               # create | update | query | unclear

    # Dữ liệu trích xuất (create)
    visitor_name: str
    visitor_type: str
    apartment_code: str
    valid_until: str
    max_uses: int

    # Dữ liệu trích xuất (update)
    target_pass_id: str
    updates: dict             # {max_uses: 3} hoặc {valid_until: ...}

    # Kiểm tra
    missing_fields: list[str] # trường bắt buộc còn thiếu
    needs_clarification: bool

    # Output
    response: str             # câu trả lời cho cư dân
    qr_token: str             # token thô (chỉ 1 lần)
    otp_code: str             # OTP thô (chỉ 1 lần)
    error: str
```

## 4. Luồng LangGraph

```mermaid
graph TD
    START --> classify[classify_intent]
    classify -->|create| extract[extract_visitor_info]
    classify -->|update| resolve[resolve_target_pass]
    classify -->|query| query[query_passes]
    classify -->|unclear| ask1[ask_clarification]

    extract --> validate{đủ trường bắt buộc?}
    validate -->|thiếu| ask2[ask_missing_fields]
    validate -->|đủ| issue[issue_pass]

    resolve --> disambig{nhiều pass active?}
    disambig -->|nhiều| ask3[ask_which_pass]
    disambig -->|1 pass| update[update_pass]

    issue --> respond[respond]
    update --> respond
    query --> respond
    ask1 --> END
    ask2 --> END
    ask3 --> END
    respond --> END
```

### Mô tả node

| Node | Việc làm |
|------|----------|
| `classify_intent` | LLM phân loại: create / update / query / unclear |
| `extract_visitor_info` | LLM trích xuất name, type, apartment, thời hạn, số lần |
| `validate` (edge) | Kiểm tra `name`, `visitor_type`, `apartment_code` đã đủ chưa |
| `ask_missing_fields` | Hỏi lại cư dân trường còn thiếu → kết thúc lượt, chờ trả lời |
| `issue_pass` | Sinh token + OTP, INSERT visitors + passes, trả QR/OTP |
| `resolve_target_pass` | Tra pass active của cư dân để biết sửa cái nào |
| `ask_which_pass` | Nhiều pass → hỏi "sửa pass của Nam hay Hoa?" |
| `update_pass` | UPDATE passes (max_uses / valid_until) |
| `query_passes` | Liệt kê pass đang active |
| `respond` | Sinh câu trả lời tự nhiên |

### Vì sao cần LangGraph (không phải chuỗi hàm)

- **Rẽ nhánh:** 4 intent khác nhau
- **Loop hỏi lại:** thiếu trường bắt buộc → hỏi → cư dân trả lời → quay lại validate
- **Loop chọn pass:** nhiều pass active → hỏi rõ pass nào

## 5. Trường bắt buộc & mặc định

**Bắt buộc (thiếu thì agent hỏi lại):**
- `visitor_name` (NOT NULL trong DB)
- `visitor_type` (NOT NULL trong DB)
- `apartment_code` — nếu cư dân thuộc nhiều family thì phải hỏi rõ căn nào

**Mặc định (không hỏi):**

| Trường | Mặc định |
|--------|----------|
| `valid_from` | `now()` |
| `valid_until` | `now() + 1 ngày` |
| `max_uses` | `1` |

## 6. Tools

| Tool | Input | Output | Ghi chú |
|------|-------|--------|---------|
| `create_visitor_pass` | resident_id, name, type, apartment, valid_until, max_uses | pass_id, qr_token, otp_code | Sinh + hash token/OTP, INSERT |
| `list_active_passes` | resident_id | danh sách pass | Chỉ pass của cư dân đó |
| `update_pass` | resident_id, pass_id, updates | pass đã sửa | Kiểm quyền sở hữu trước khi UPDATE |
| `revoke_pass` | resident_id, pass_id | ok | status → 'revoked' |

Mọi tool nhận `resident_id` từ session và tự áp điều kiện sở hữu.

## 7. Sinh QR & OTP

```
Tạo pass:
  token = secrets.token_urlsafe(32)     → QR code (chuỗi dài, khó dò)
  otp   = 6 chữ số random               → dự phòng khi khách hết pin/không mạng

  DB lưu: token_hash = sha256(token)
          otp_hash   = sha256(otp)

  Trả về cư dân: token thô + otp thô (CHỈ MỘT LẦN)
```

**Một pass = một QR + một OTP**, dùng chung `use_count` và `valid_until`
→ khách không lách được giới hạn bằng cách đổi phương thức.

## 8. Verify (phần BE làm, không qua agent)

```
Cách 1 — Quét QR:
  hash(token) → tra passes.token_hash

Cách 2 — Nhập tay (khách hết pin/không mạng):
  mã căn hộ + OTP → tra pass theo apartment_code + otp_hash
    ├─ sai       → otp_failed_attempts++ → denied (wrong_otp)
    └─ ≥ 5 lần   → otp_locked_until = now()+15min → denied (otp_locked)

Sau khi tìm được pass, kiểm tra chung:
  status='active'? now ≤ valid_until? use_count < max_uses?
    → granted: use_count++ | denied: lý do
    → ghi access_logs kèm method='qr' | 'otp'
```

---

## 9. Contract cho Web (gửi bạn làm BE + FE)

### Thay đổi DB đã áp dụng (đã migrate trên server)

**Bảng `passes` — thêm 3 cột:**

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| `otp_hash` | TEXT, indexed | Hash SHA-256 của OTP 6 số |
| `otp_failed_attempts` | INT default 0 | Đếm lần nhập OTP sai |
| `otp_locked_until` | TIMESTAMPTZ NULL | Khoá tạm sau 5 lần sai (15 phút) |

**Bảng `access_logs` — thêm 1 cột:**

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| `method` | VARCHAR(10) default 'qr' | `'qr'` \| `'otp'` |

`deny_reason` có thêm 2 giá trị: `wrong_otp`, `otp_locked`.

### API mà BE cần cung cấp cho Agent

Agent gọi trực tiếp DB qua `src/database.py` (chung process), **không cần API**.
Nhưng BE cần expose các endpoint sau cho FE:

| Endpoint | Method | Dùng cho | Request | Response |
|----------|--------|----------|---------|----------|
| `/api/v1/chat` | POST | FE cư dân chat với agent | `{message}` + session | `{response, qr_token?, otp_code?}` |
| `/api/v1/passes` | GET | FE cư dân xem danh sách | session | danh sách pass |
| `/api/v1/verify/qr` | POST | FE bảo an quét QR | `{token}` + session | `{result, deny_reason, visitor_info}` |
| `/api/v1/verify/otp` | POST | FE bảo an nhập tay | `{apartment_code, otp}` + session | `{result, deny_reason, visitor_info}` |

### Điều FE cần lưu ý

1. **Màn hình bảo an cần 2 chế độ:** quét QR **và** nhập tay (mã căn hộ + OTP).
2. **Khi agent tạo pass**, response chứa `qr_token` + `otp_code` — FE hiện QR
   (từ `qr_token`) và hiện OTP dạng số to, dễ đọc. **Chỉ nhận được một lần.**
3. **deny_reason mới** cần hiển thị:
   - `wrong_otp` → "Mã OTP không đúng"
   - `otp_locked` → "OTP đã bị tạm khoá do nhập sai nhiều lần"
4. **Session bắt buộc:** mọi request phải kèm session để BE lấy `resident_id` /
   `security_id`. Agent không nhận id từ FE body.
