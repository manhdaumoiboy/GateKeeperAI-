# TÀI LIỆU THIẾT KẾ API BACKEND — VKEEPER (Gatekeeper AI MVP)

**Phạm vi:** Định nghĩa toàn bộ REST API mà Backend (FastAPI) phải cung cấp để ghép nối với giao diện `vkeeper_app.html`, và hợp đồng dữ liệu (contract) giữa Backend và AI Engine (LangGraph + GPT-4o-mini).

**Căn cứ thiết kế:** ERD (`users`, `visitors`, `passes`, `access_logs`), tài liệu MVP Gatekeeper AI, và các màn hình trong giao diện: Auth, Chat AI, Dashboard (Quản lý mã), Lịch sử ra vào, Chốt an ninh, Thông tin cá nhân.

---

## 0. Quy ước chung

### 0.1. Base URL & versioning
```
https://api.vkeeper.app/v1
```

### 0.2. Xác thực (Authentication)
- JWT Bearer Token, sinh ra bởi Supabase Auth (hoặc backend tự issue nếu không dùng Supabase Auth trực tiếp).
- Mọi endpoint (trừ `/auth/register`, `/auth/login`) yêu cầu header:
```
Authorization: Bearer <access_token>
```
- Payload JWT tối thiểu cần có: `sub` (user id), `role` (`resident` | `security`), `apartment_code` (nullable với security).
- Backend dùng `role` trong token để phân quyền — **không** tin field `role` gửi lên từ body request.

### 0.3. Response envelope
Thành công:
```json
{
  "success": true,
  "data": { },
  "meta": { }
}
```
Lỗi:
```json
{
  "success": false,
  "error": {
    "code": "PASS_EXPIRED",
    "message": "Mã QR đã hết hạn"
  }
}
```

### 0.4. Mã lỗi chuẩn hoá (dùng chung toàn hệ thống)
| Code | HTTP | Ý nghĩa |
|---|---|---|
| `UNAUTHORIZED` | 401 | Token thiếu/hết hạn |
| `FORBIDDEN` | 403 | Đúng token nhưng sai role (vd resident gọi API security) |
| `VALIDATION_ERROR` | 422 | Payload không hợp lệ |
| `NOT_FOUND` | 404 | Không tìm thấy resource |
| `PASS_NOT_FOUND` | 404 | Token QR không tồn tại |
| `PASS_EXPIRED` | 200* | QR hết hạn (trả 200 + result=denied để FE hiển thị màn Đỏ, không phải lỗi hệ thống) |
| `PASS_ALREADY_USED` | 200* | QR đã dùng hết `max_uses` |
| `PASS_REVOKED` | 200* | QR bị thu hồi |
| `WRONG_OTP` | 200* | Mã OTP không đúng |
| `OTP_LOCKED` | 200* | OTP bị khoá do nhập sai nhiều lần |
| `AI_AGENT_TIMEOUT` | 504 | AI Engine không phản hồi kịp |
| `AI_LOW_CONFIDENCE` | 200* | AI không chắc chắn, cần hỏi lại resident |

\* Các lỗi nghiệp vụ liên quan tới xác thực QR **không** trả HTTP error, vì đây là kết quả nghiệp vụ hợp lệ (Đỏ/Xanh), không phải lỗi hệ thống. Xem mục 4.1.

### 0.5. Phân trang
```
?page=1&page_size=20
```
```json
"meta": { "page": 1, "page_size": 20, "total": 57, "total_pages": 3 }
```

---

## 1. MODULE: AUTHENTICATION

Tương ứng màn `auth-layout` (login-form, register-form, forgot-form).

### 1.1. `POST /auth/register`
Cư dân hoặc bảo an tạo tài khoản.

Request:
```json
{
  "full_name": "Nguyễn Thu Hà",
  "email": "thuha.nguyen@example.com",
  "password": "••••••••",
  "role": "resident",
  "apartment_code": "A2-1508",
  "phone": "0901234567"
}
```
- `apartment_code`: **bắt buộc** nếu `role = resident`; bỏ qua nếu `role = security`.
- Backend validate `apartment_code` đúng định dạng (vd regex `^[A-Z0-9]+-\d+$`), không bắt buộc verify tồn tại thực tế trong MVP.

Response `201`:
```json
{
  "success": true,
  "data": {
    "user": { "id": "uuid", "full_name": "...", "role": "resident", "apartment_code": "A2-1508" },
    "access_token": "jwt...",
    "token_type": "bearer"
  }
}
```

### 1.2. `POST /auth/login`
Request: `{ "email": "...", "password": "..." }`
Response `200`: giống 1.1 (user + access_token).

### 1.3. `GET /auth/me`
Trả thông tin user hiện tại từ token — dùng để FE giữ session khi reload trang.

### 1.4. Quên mật khẩu (`forgot-form`)
> **Lưu ý phạm vi:** Theo MoSCoW của tài liệu MVP, "Tính năng khôi phục / đổi mật khẩu" thuộc nhóm **Won't Have**. Form `forgot-form` đã có sẵn trên UI nhưng **không có API backend tương ứng trong MVP**. Đề xuất: giữ nút bấm trên UI nhưng disable, hoặc hiện toast "Tính năng sẽ ra mắt sau" thay vì gọi API thật.

### 1.5. Đăng nhập Google (nút "Đăng nhập/Đăng ký bằng Google")
> Không có trong MoSCoW Must Have. Nếu vẫn cần demo, dùng Supabase Auth OAuth có sẵn (`/auth/v1/authorize?provider=google`) thay vì tự xây — không cần thiết kế thêm endpoint riêng.

---

## 2. MODULE: CHAT AI (Cư dân đăng ký khách)

Tương ứng màn `chat-view`. Đây là API lõi của MVP.

### 2.1. `POST /chat/messages`
Cư dân gửi tin nhắn tự nhiên; backend gọi AI Agent, và nếu AI xác định đủ thông tin thì tự động tạo `visitor` + `pass`, trả về QR luôn trong cùng response (đúng luồng "happy path" 1 lượt như UI demo).

Request:
```json
{
  "conversation_id": "uuid-or-null",
  "message": "Tối nay 7 giờ có chị Huyền tới chơi tới 11 giờ"
}
```

Response — **trường hợp đủ thông tin, đã tạo QR**:
```json
{
  "success": true,
  "data": {
    "conversation_id": "uuid",
    "reply_text": "Đã tạo mã mời cho chị Huyền, hiệu lực 20:00–23:00 hôm nay.",
    "action": "pass_created",
    "pass": {
      "id": "uuid",
      "code": "VK-8829",
      "qr_payload": "https://vkeeper.app/verify/VK-8829",
      "visitor_name": "Chị Huyền",
      "visitor_type": "guest",
      "valid_from": "2026-08-01T20:00:00+07:00",
      "valid_until": "2026-08-01T23:00:00+07:00",
      "status": "active"
    },
    "qr_token": "token_chuoi_dai_an_toan",
    "otp_code": "123456"
  }
}
```

Response — **trường hợp AI thiếu thông tin, cần hỏi lại** (vd chưa rõ giờ vào/ra):
```json
{
  "success": true,
  "data": {
    "conversation_id": "uuid",
    "reply_text": "Anh/chị cho VKeeper biết khách sẽ về lúc mấy giờ nhé?",
    "action": "need_clarification",
    "pass": null
  }
}
```

Response — **AI không hiểu / ngoài phạm vi** (vd "hôm nay trời thế nào"):
```json
{
  "success": true,
  "data": {
    "conversation_id": "uuid",
    "reply_text": "VKeeper chỉ hỗ trợ tạo mã mời khách ra vào thôi ạ. Anh/chị cần đăng ký khách nào không?",
    "action": "out_of_scope",
    "pass": null
  }
}
```

Field `action` để FE quyết định render: bong bóng text thường, hay text + card QR (đúng như block QR trong `chat-view`).

**Latency budget:** endpoint này phải trả về trong **~5 giây** (chỉ tiêu Success Metrics của tài liệu MVP) — cần timeout + fallback nếu AI Engine chậm.

### 2.2. `GET /chat/conversations` *(Could Have — sidebar lịch sử chat)*
> Sidebar bên trái ("Đăng ký khách Shipper", "Hẹn thợ sửa ống nước"...) hiện đang là dữ liệu tĩnh trong HTML mẫu. **ERD hiện chưa có bảng lưu hội thoại** (`conversations`/`chat_messages`). Đây là gap cần quyết định:
> - Nếu giữ tính năng: cần thêm bảng `conversations(id, resident_id, title, created_at)` và `chat_messages(id, conversation_id, role, content, created_at)`.
> - Nếu bỏ (đúng tinh thần MVP "tập trung 100% happy path"): ẩn sidebar lịch sử chat khỏi bản demo, chỉ giữ 1 phiên chat hiện tại — **khuyến nghị chọn hướng này cho 14 ngày**.

---

## 3. MODULE: QUẢN LÝ MÃ (Dashboard — cư dân)

Tương ứng màn `dashboard-view`.

### 3.1. `GET /passes?status=active|expired`
Danh sách mã QR cư dân đã tạo, filter theo tab Đang hiệu lực / Hết hạn.

Response:
```json
{
  "success": true,
  "data": [
    {
      "id": "uuid",
      "code": "VK-2841",
      "visitor_name": "Trần Minh Quân",
      "visitor_type": "guest",
      "note": "19:00-23:00 • Cổng chính A",
      "status": "active",
      "used_at": "2026-07-28T19:05:00+07:00",
      "valid_until": "2026-07-28T23:00:00+07:00"
    }
  ],
  "meta": { "page": 1, "page_size": 20, "total": 2 }
}
```
- `status=active` → `passes.status IN ('active')` và `valid_until >= now()`.
- `status=expired` → `status IN ('used','revoked')` hoặc `valid_until < now()`.

### 3.2. `GET /passes/{id}`
Chi tiết 1 mã (dùng cho modal `info-modal` khi click vào 1 item).

### 3.3. `POST /passes/{id}/revoke` *(Should Have)*
Cư dân thu hồi mã trước hạn. Set `status = 'revoked'`.

### 3.4. Cronjob hết hạn tự động *(Should Have — theo MoSCoW)*
Không phải REST API, mà job chạy định kỳ (vd mỗi 5 phút):
```sql
UPDATE passes SET status = 'expired' WHERE status = 'active' AND valid_until < now();
```
Triển khai bằng Railway/Render cron hoặc Supabase Edge Function schedule.

---

## 4. MODULE: XÁC THỰC TẠI CHỐT (Bảo an)

Tương ứng màn `security-view`. Đây là API quan trọng thứ 2 — yêu cầu tốc độ phản hồi **~1.5 giây**.

### 4.1. `POST /access/verify/qr`
Bảo an quét QR (camera decode ra chuỗi token ở FE), gửi lên backend đối chiếu.

Request:
```json
{ "token": "VK-8829", "gate": "Cổng chính A" }
```

### 4.2. `POST /access/verify/otp`
Bảo an nhập tay mã căn hộ và mã OTP.

Request:
```json
{ "apartment_code": "A2-1508", "otp": "123456", "gate": "Cổng chính A" }
```

Response `200` — **luôn trả 200**, kết quả nghiệp vụ nằm trong `result`:
```json
{
  "success": true,
  "data": {
    "result": "granted",
    "visitor_name": "Chị Huyền",
    "visitor_type": "guest",
    "apartment_code": "A2-1508",
    "valid_until": "2026-08-01T23:00:00+07:00",
    "deny_reason": null
  }
}
```
Trường hợp từ chối:
```json
{
  "success": true,
  "data": {
    "result": "denied",
    "deny_reason": "PASS_EXPIRED",
    "visitor_name": "Chị Huyền"
  }
}
```
`deny_reason` ∈ `PASS_NOT_FOUND | PASS_EXPIRED | PASS_ALREADY_USED | PASS_REVOKED | WRONG_OTP | OTP_LOCKED`.

**Backend logic bắt buộc (transaction):**
1. Tìm `passes` theo `token` (nếu quét QR) hoặc theo `apartment_code` + `otp_hash` (nếu nhập OTP). Không thấy → `denied / PASS_NOT_FOUND` hoặc `WRONG_OTP`.
2. Check `status = 'active'` và `now() BETWEEN valid_from AND valid_until` và `use_count < max_uses`.
3. Nếu hợp lệ: tăng `use_count += 1`, nếu `use_count >= max_uses` thì set `status = 'used'`.
4. **Luôn** ghi 1 dòng vào `access_logs` (cả trường hợp granted lẫn denied) với `pass_id`, `security_id`, `scanned_token`, `result`, `deny_reason`, `scanned_at`.
5. Race condition: 2 bảo an quét cùng lúc 1 mã `max_uses=1` → dùng `SELECT ... FOR UPDATE` hoặc điều kiện `UPDATE ... WHERE use_count < max_uses` để tránh double-grant.

### 4.3. `GET /access/recent`
Danh sách "Lịch sử vào gần đây" hiển thị dưới khung quét mã của bảo an. Trả `access_logs` mới nhất (join `passes`, `visitors`), phân trang, mặc định 20 dòng gần nhất toàn chung cư (không lọc theo căn hộ, vì đây là góc nhìn bảo an).

---

## 5. MODULE: LỊCH SỬ RA VÀO (Cư dân)

Tương ứng màn `history-view` (góc nhìn cư dân — chỉ xem log liên quan tới căn hộ mình).

### 5.1. `GET /access-logs?from=&to=&apartment_code=`
- Backend **tự** lấy `apartment_code` từ JWT của cư dân đang đăng nhập, **không** nhận từ query param để tránh cư dân xem log căn hộ khác (IDOR).
- Trả về nhóm theo ngày để FE render (BE có thể trả flat list, FE tự group theo `scanned_at`).

Response item:
```json
{
  "id": "uuid",
  "visitor_name": "Trần Minh Quân",
  "note": "Khách đến chơi • Cổng chính A",
  "result": "granted",
  "scanned_at": "2026-07-28T19:05:00+07:00",
  "approver_name": "Bảo vệ Lê B",
  "method": "qr_scan",
  "created_by": "Nguyễn Thu Hà (Chủ hộ)",
  "pass_created_at": "2026-07-28T14:30:00+07:00",
  "valid_range": "19:00 - 23:00, 28/07/2026",
  "visitor_phone": "0912345678"
}
```
Các field `approver_name`, `created_by`, `method`... map đúng modal `history-modal` trong UI (Thời gian vào, Người duyệt, Phương thức, Người tạo mã, Tạo lúc, Hiệu lực).

### 5.2. `GET /access-logs/{id}`
Chi tiết 1 log (mở modal chi tiết).

> **Lưu ý:** dòng "Nguyễn Thu Hà ... Nhận diện FaceID ... Hệ thống tự động" trong mock UI là access log của chính cư dân (không qua QR khách) — ngoài phạm vi MVP (FaceID không có trong MoSCoW). Với MVP chỉ log các lượt quét QR khách qua bảo an; nếu muốn giữ dòng này trên UI demo, hardcode ở FE, backend không cần hỗ trợ FaceID.

---

## 6. MODULE: THÔNG TIN CÁ NHÂN

Tương ứng màn `profile-view`.

### 6.1. `GET /users/me`
Trả `full_name`, `email`, `phone`, `role`, `apartment_code`.

### 6.2. `PATCH /users/me`
Request: `{ "full_name": "...", "phone": "..." }` — cập nhật thông tin cơ bản (nút "Lưu thay đổi").
> Đổi email không nên cho phép trực tiếp trong MVP (ảnh hưởng auth) — nếu cần, tách endpoint riêng có xác thực lại.

### 6.3. "Thành viên trong hộ" (Household members)
> **Gap với ERD:** bảng `users` hiện chỉ có 1-1 user-per-apartment (không có khái niệm nhiều thành viên chung 1 căn hộ, không có trẻ em/không QR). Khối UI "Thêm thành viên" **không có bảng dữ liệu tương ứng**.
> Đề xuất cho MVP: **ẩn khối này khỏi bản demo** (không phải Must Have), hoặc nếu bắt buộc giữ để demo UI thì hiển thị dữ liệu tĩnh/giả lập ở FE, không cần API thật. Nếu triển khai thật ở giai đoạn sau, cần thêm bảng `household_members(id, apartment_code, user_id nullable, full_name, relation, has_qr_access boolean)`.

---

## 7. TỔNG HỢP ENDPOINT

| Method | Path | Role | Màn hình UI |
|---|---|---|---|
| POST | `/auth/register` | public | auth-layout |
| POST | `/auth/login` | public | auth-layout |
| GET | `/auth/me` | resident, security | mọi màn (session check) |
| POST | `/chat/messages` | resident | chat-view |
| GET | `/passes` | resident | dashboard-view |
| GET | `/passes/{id}` | resident | info-modal |
| POST | `/passes/{id}/revoke` | resident | dashboard-view *(Should Have)* |
| POST | `/access/verify/qr` | security | security-view |
| POST | `/access/verify/otp` | security | security-view |
| GET | `/access/recent` | security | security-view |
| GET | `/access-logs` | resident | history-view |
| GET | `/access-logs/{id}` | resident | history-modal |
| GET | `/users/me` | resident, security | profile-view |
| PATCH | `/users/me` | resident, security | profile-view |

---

## 8. HỢP ĐỒNG DỮ LIỆU VỚI AI ENGINE (nội bộ, không public)

Vì team chia 2 AI + 2 Web, nên tách rõ ranh giới: **AI Engine là 1 service/module nội bộ** mà Backend gọi vào, KHÔNG lộ ra ngoài Internet. Team AI xây và test độc lập theo đúng hợp đồng dưới đây, team Web chỉ cần gọi hàm/API này mà không cần hiểu logic LangGraph bên trong.

### 8.1. Endpoint nội bộ (nếu tách microservice) — `POST /internal/agent/extract`
Nếu AI Engine chạy chung process với FastAPI (import LangGraph trực tiếp), thay bằng lời gọi hàm Python `agent.invoke(...)` với cùng input/output schema dưới đây.

**Input:**
```json
{
  "message": "Tối nay 7 giờ có chị Huyền tới chơi tới 11 giờ",
  "conversation_history": [
    { "role": "user", "content": "..." },
    { "role": "assistant", "content": "..." }
  ],
  "context": {
    "resident_id": "uuid",
    "apartment_code": "A2-1508",
    "resident_name": "Nguyễn Thu Hà",
    "now": "2026-08-01T15:00:00+07:00"
  }
}
```

**Output:**
```json
{
  "intent": "create_pass",
  "confidence": 0.97,
  "missing_fields": [],
  "extracted": {
    "visitor_name": "Chị Huyền",
    "visitor_type": "guest",
    "phone": null,
    "note": null,
    "valid_from": "2026-08-01T20:00:00+07:00",
    "valid_until": "2026-08-01T23:00:00+07:00"
  },
  "reply_text": "Đã tạo mã mời cho chị Huyền, hiệu lực 20:00–23:00 hôm nay."
}
```
`intent` ∈ `create_pass | clarify | out_of_scope`.
`visitor_type` ∈ `guest | shipper | helper` (đúng enum ERD `visitors.visitor_type`).

Khi `intent = clarify`, `missing_fields` liệt kê field còn thiếu (vd `["valid_until"]`), Backend **không** gọi tool tạo pass, chỉ trả `reply_text` hỏi lại cho FE.

### 8.2. Tool `generate_qr_pass` (LangGraph tool contract)
Đây là tool duy nhất AI Agent được phép gọi (đúng nguyên tắc "AI Agent chỉ làm đúng một nhiệm vụ" trong tài liệu MVP).

```json
{
  "name": "generate_qr_pass",
  "parameters": {
    "visitor_name": "string, required",
    "visitor_type": "enum[guest, shipper, helper], required",
    "phone": "string, optional",
    "valid_from": "ISO8601 datetime, required",
    "valid_until": "ISO8601 datetime, required",
    "note": "string, optional"
  }
}
```
Khi tool được gọi, Backend (không phải AI) là bên thực thi ghi DB: tạo record `visitors`, tạo record `passes` với `token` (sinh mới, unique), `created_by_agent = true`. **AI không tự sinh UUID/token** — tránh trùng lặp và giữ quyền kiểm soát dữ liệu ở Backend.

### 8.3. Những gì Backend team cần AI team cung cấp (tài liệu bàn giao)
1. **Input/Output schema** ở mục 8.1 — đã thống nhất, cần AI team maintain version (breaking change phải báo trước).
2. **Danh sách intent** đầy đủ agent hỗ trợ (hiện tại: `create_pass`, `clarify`, `out_of_scope`) và khả năng mở rộng sau này.
3. **Ngưỡng confidence** để Backend quyết định auto-tạo pass hay hỏi lại (đề xuất: confidence ≥ 0.85 mới auto-tạo, dưới ngưỡng luôn trả `clarify`).
4. **Cách gọi:** in-process function call hay HTTP microservice — quyết định sớm vì ảnh hưởng latency budget 5 giây (in-process nhanh hơn, khuyến nghị cho MVP 14 ngày).
5. **Bộ test case mẫu** (câu tiếng Việt thường gặp: "chiều nay có shipper giao hàng", "cô giúp việc từ mai đến hết tuần"...) để Backend team viết integration test mà không cần chờ AI service sẵn sàng — AI team publish trước 1 bản **mock response** theo đúng schema.
6. **Giới hạn phạm vi câu hỏi**: agent phải biết từ chối lịch sự các yêu cầu ngoài phạm vi (không trả lời câu hỏi chung chung), trả `intent: out_of_scope`.
7. **Log/monitoring:** AI team cần log lại (ẩn danh) các câu input + intent/entity output để tính chỉ số **accuracy > 95%** theo Success Metrics — đề xuất ghi vào 1 bảng riêng `ai_extraction_logs` (ngoài `passes`) phục vụ đánh giá, không lẫn vào dữ liệu nghiệp vụ chính.

### 8.4. Những gì AI team cần Backend team cung cấp
1. Schema đầy đủ 4 bảng (`users`, `visitors`, `passes`, `access_logs`) — đã có ở ERD, đính kèm cùng tài liệu này.
2. Danh sách enum chuẩn: `visitor_type` (`guest|shipper|helper`), `pass.status` (`active|used|revoked|expired`), `access_logs.result` (`granted|denied`).
3. Cách format thời gian chuẩn toàn hệ thống: ISO 8601, timezone `+07:00` (Asia/Ho_Chi_Minh) — AI phải trả `valid_from`/`valid_until` đúng định dạng này để Backend parse trực tiếp không cần xử lý thêm.
4. Ngữ cảnh cư dân (`resident_id`, `apartment_code`, `now`) Backend đảm bảo luôn gửi kèm mỗi request để AI có thể tính giờ tương đối ("tối nay", "chiều mai") chính xác theo thời điểm thực + timezone.

---

## 9. Ghi chú tổng hợp về khoảng trống (gaps) cần team thống nhất trước khi code

| # | Vấn đề | Đề xuất |
|---|---|---|
| 1 | Sidebar lịch sử hội thoại chat chưa có bảng DB | Ẩn khỏi MVP, chỉ giữ 1 phiên chat |
| 2 | Form "Quên mật khẩu" có UI nhưng nằm trong Won't Have | Disable nút hoặc để backend log việc bấm nhưng không xử lý |
| 3 | "Thành viên trong hộ" không có bảng tương ứng | Ẩn khỏi MVP hoặc hardcode FE cho demo |
| 4 | Đăng nhập Google | Dùng thẳng Supabase OAuth, không tự viết API |
| 5 | Log "Nhận diện FaceID" trong mock UI | Ngoài scope MVP, chỉ hardcode ở FE nếu cần demo |
| 6 | Định dạng `code` hiển thị (`VK-8829`) vs `token`/`id` (UUID) trong ERD | Backend sinh thêm 1 field ngắn dễ đọc song song với UUID `id`, dùng làm nội dung QR + tra cứu, tránh lộ UUID dài trên QR |

---

**Tóm tắt để bàn giao nhanh cho 2 bạn Web:** implement theo đúng thứ tự mục 1 → 2 → 3 → 4 → 5 → 6 (đúng thứ tự Core Flow trong tài liệu MVP), mỗi mục có thể code song song vì API độc lập nhau; chỉ mục 2 (`POST /chat/messages`) phải chờ AI team publish schema mock ở mục 8.3.5 trước.
