# API Contract — Hướng dẫn cho Backend Developer

> Tài liệu này mô tả **tất cả** những gì BE cần biết để hoàn thiện phần backend
> của hệ thống GateKeeper AI. Bao gồm: JWT format, endpoints BE cần làm,
> cách gọi AI endpoint, và ràng buộc bảo mật.

---

## 1. JWT Format (chốt)

### Payload

```json
{
  "sub": "550e8400-e29b-41d4-a716-446655440000",
  "role": "resident",
  "full_name": "Nguyễn Văn A",
  "iat": 1717200000,
  "exp": 1717286400
}
```

| Claim | Kiểu | Mô tả |
|---|---|---|
| `sub` | UUID string | `users.id` — đây chính là `resident_id` hoặc `security_id` |
| `role` | `"resident"` \| `"security"` | Phân quyền giao diện + API |
| `full_name` | string | Tên hiển thị |
| `iat` | unix timestamp | Thời điểm phát hành |
| `exp` | unix timestamp | Hết hạn (đề xuất: 24 giờ) |

### Header gửi request

```
Authorization: Bearer <jwt_token>
```

### Signing

- Algorithm: `HS256`
- Secret: biến môi trường `JWT_SECRET` (đặt trong `.env`, **không commit**)

---

## 2. Endpoints BE cần hoàn thiện

### 2.1 Auth

#### `POST /api/v1/auth/register`

**Request:**
```json
{
  "email": "nguyenvana@gmail.com",
  "password": "matkhau123",
  "full_name": "Nguyễn Văn A",
  "phone": "0901234567",
  "role": "resident",
  "apartment_code": "A-1203"
}
```

> `apartment_code` bắt buộc khi `role = "resident"`.
> Khi `role = "security"`, không cần `apartment_code`.

**Logic BE:**
1. Hash password bằng `bcrypt` (passlib)
2. Tạo record trong `users`
3. Nếu `role = "resident"`:
   - Tìm `families` theo `apartment_code`
   - Chưa có → tạo family mới
   - Thêm record vào `family_members`
4. Trả JWT token

**Response 201:**
```json
{
  "access_token": "eyJhbG...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "email": "nguyenvana@gmail.com",
    "full_name": "Nguyễn Văn A",
    "role": "resident"
  }
}
```

**Errors:**
- 409: email đã tồn tại
- 422: thiếu trường bắt buộc

---

#### `POST /api/v1/auth/login`

**Request:**
```json
{
  "email": "nguyenvana@gmail.com",
  "password": "matkhau123"
}
```

**Response 200:**
```json
{
  "access_token": "eyJhbG...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "email": "nguyenvana@gmail.com",
    "full_name": "Nguyễn Văn A",
    "role": "resident"
  }
}
```

**Errors:**
- 401: sai email hoặc password

---

### 2.2 Middleware: Gọi AI Chat endpoint

Khi Frontend gửi tin nhắn chat, BE **proxy** request tới AI endpoint. Cách làm:

```
Frontend → POST /api/v1/chat (kèm JWT)
BE middleware:
  1. Verify JWT → lấy sub, role, full_name
  2. Nếu role != "resident" → trả 403
  3. Forward request tới logic AI (cùng process) kèm headers:
     - X-Resident-Id: <sub từ JWT>
     - X-Role: <role từ JWT>
     - X-Full-Name: <full_name từ JWT>
```

> **Lưu ý:** Nếu deploy 1 process (BE + AI chung), BE chỉ cần thay hàm
> `get_current_resident` trong `src/api/deps.py` từ đọc headers sang giải mã JWT trực tiếp.
> Không cần proxy.

**Cách đơn giản nhất (1 process):** Sửa `src/api/deps.py`:

```python
import jwt
from fastapi import HTTPException, Request

async def get_current_resident(request: Request) -> SessionContext:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(401, "unauthorized")
    
    token = auth_header.split(" ")[1]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "token_expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "unauthorized")
    
    if payload.get("role") != "resident":
        raise HTTPException(403, "forbidden")
    
    return SessionContext(
        resident_id=payload["sub"],
        role=payload["role"],
        full_name=payload["full_name"],
    )
```

---

### 2.3 Pass Management (ngoài chat)

#### `GET /api/v1/passes`

> Cư dân xem danh sách pass của mình (tab quản lý QR).

**Headers:** `Authorization: Bearer <jwt>`

**Query params (optional):**
- `status`: filter theo status (`active`, `used`, `revoked`)
- `limit`: default 50
- `offset`: default 0

**Response 200:**
```json
{
  "passes": [
    {
      "pass_id": "uuid",
      "visitor_name": "Nam",
      "visitor_type": "shipper",
      "apartment_code": "A-1203",
      "valid_from": "2026-03-12T10:15:00+07:00",
      "valid_until": "2026-03-12T19:00:00+07:00",
      "max_uses": 1,
      "use_count": 0,
      "status": "active"
    }
  ],
  "total": 5
}
```

**Logic:**
- Filter: `visitors.resident_id = <sub từ JWT>`
- JOIN `visitors` ON `passes.visitor_id = visitors.id`
- **KHÔNG trả** `token_hash`, `otp_hash`

---

#### `PATCH /api/v1/passes/{pass_id}`

> Cư dân sửa hoặc thu hồi pass từ giao diện (nút bấm).

**Headers:** `Authorization: Bearer <jwt>`

**Request:**
```json
{
  "status": "revoked"
}
```

Hoặc sửa thời hạn/số lượt:
```json
{
  "valid_until": "2026-03-15T23:59:00+07:00",
  "max_uses": 5
}
```

**Logic:**
1. Kiểm tra pass thuộc cư dân đang đăng nhập (JOIN visitors → check `resident_id = sub`)
2. Không thuộc → 404 (không nói "pass thuộc người khác")
3. `max_uses` mới < `use_count` hiện tại → 400 `{"detail": "max_uses_below_use_count"}`
4. Cập nhật fields cho phép: `status`, `valid_until`, `max_uses`

**Response 200:**
```json
{
  "pass_id": "uuid",
  "visitor_name": "Nam",
  "visitor_type": "shipper",
  "apartment_code": "A-1203",
  "valid_from": "2026-03-12T10:15:00+07:00",
  "valid_until": "2026-03-15T23:59:00+07:00",
  "max_uses": 5,
  "use_count": 0,
  "status": "active"
}
```

---

### 2.4 Verify (Bảo an dùng)

#### `POST /api/v1/verify/qr`

**Headers:** `Authorization: Bearer <jwt>` (role phải là `security`)

**Request:**
```json
{
  "token": "xJ8_kd93mF2..."
}
```

**Logic:**
1. Check `role = "security"` → nếu không → 403
2. `hash = sha256(token).hexdigest()`
3. Tra `passes` WHERE `token_hash = hash`
4. Không tìm thấy → denied (not_found)
5. Tìm thấy → kiểm tra:
   - `status = "revoked"` → denied (revoked)
   - `now() > valid_until` → denied (expired)
   - `use_count >= max_uses` → denied (used_up)
   - Hợp lệ → `use_count += 1`, granted
6. Ghi `access_logs` (method='qr', result, deny_reason, security_id=sub)

**Response 200:**
```json
{
  "result": "granted",
  "deny_reason": null,
  "visitor": {
    "name": "Nam",
    "visitor_type": "shipper",
    "apartment_code": "A-1203"
  },
  "pass": {
    "valid_until": "2026-03-12T19:00:00+07:00",
    "use_count": 1,
    "max_uses": 3
  }
}
```

Khi denied:
```json
{
  "result": "denied",
  "deny_reason": "expired",
  "visitor": null,
  "pass": null
}
```

---

#### `POST /api/v1/verify/otp`

**Headers:** `Authorization: Bearer <jwt>` (role = `security`)

**Request:**
```json
{
  "apartment_code": "A-1203",
  "otp": "418302"
}
```

**Logic:**
1. Check `role = "security"` → 403 nếu không
2. Tìm passes active theo `apartment_code`:
   - JOIN `visitors` WHERE `apartment_code = request.apartment_code`
   - AND `passes.status = 'active'`
   - AND `passes.valid_until >= now()`
   - AND `passes.use_count < passes.max_uses`
3. Kiểm tra `otp_locked_until`:
   - Nếu `otp_locked_until > now()` → denied (otp_locked)
4. `hash = sha256(otp).hexdigest()`
5. Tìm pass có `otp_hash = hash` trong kết quả bước 2
6. Không tìm thấy:
   - `otp_failed_attempts += 1`
   - Nếu `otp_failed_attempts >= 5` → set `otp_locked_until = now() + 15 phút`
   - denied (wrong_otp)
7. Tìm thấy:
   - Reset `otp_failed_attempts = 0`
   - `use_count += 1`
   - granted
8. Ghi `access_logs` (method='otp')

**Response:** cùng format với verify/qr

---

### 2.5 Tiện ích

#### `GET /api/v1/me/apartments`

> Frontend dùng cho dropdown "chọn căn hộ" khi tạo pass thủ công.

**Headers:** `Authorization: Bearer <jwt>`

**Response 200:**
```json
{
  "apartments": ["A-1203", "B-0501"]
}
```

**Logic:** JOIN `family_members` + `families` WHERE `user_id = sub`

---

## 3. AI Chat Endpoint (đã có sẵn — BE chỉ cần gọi)

### `POST /api/v1/chat`

**Request:**
```json
{
  "message": "cho shipper Nam vào 7h tối nay căn A-1203",
  "conversation_id": "3f2b1c9e-..." 
}
```

> `conversation_id`: null lần đầu → AI sinh mới. Các lần sau gửi lại giá trị AI trả về.

**Headers cần có (sau khi verify JWT):**
```
X-Resident-Id: <sub từ JWT>
X-Role: resident
X-Full-Name: <full_name từ JWT>
```

**Response 200:**
```json
{
  "conversation_id": "3f2b1c9e-...",
  "response": "Đã tạo pass cho shipper Nam, căn A-1203, hết hạn 19:00 12/03/2026.",
  "intent": "create | update | query | unclear",
  "needs_clarification": false,
  "missing_fields": [],
  "error_code": null,
  "pass": {
    "pass_id": "uuid",
    "visitor_name": "Nam",
    "visitor_type": "shipper",
    "apartment_code": "A-1203",
    "valid_from": "2026-03-12T10:15:00+07:00",
    "valid_until": "2026-03-12T19:00:00+07:00",
    "max_uses": 1,
    "use_count": 0,
    "status": "active"
  },
  "qr_token": "xJ8_kd93...",
  "otp_code": "418302",
  "passes": null
}
```

| Trường | Khi nào có giá trị |
|---|---|
| `pass` | Khi vừa tạo hoặc sửa pass |
| `qr_token` | **Chỉ 1 lần** — lượt tạo pass. FE dùng để sinh QR image |
| `otp_code` | **Chỉ 1 lần** — lượt tạo pass. FE hiển thị cho cư dân |
| `passes` | Khi intent = query (danh sách pass) |
| `needs_clarification` | true = AI đang hỏi thêm, FE chờ user trả lời |

**HTTP status codes:**
- 200: mọi trường hợp thành công (kể cả lỗi nghiệp vụ, xem `error_code`)
- 401: thiếu/sai auth
- 403: role != resident, hoặc conversation_id của người khác
- 422: body không hợp lệ
- 503: AI service không khả dụng

---

## 4. Ràng buộc bảo mật (BẮT BUỘC)

| # | Quy tắc |
|---|---|
| 1 | `resident_id` và `security_id` **LUÔN** lấy từ JWT (`sub`), **KHÔNG BAO GIỜ** nhận từ request body |
| 2 | Endpoint verify (`/verify/qr`, `/verify/otp`) phải check `role = "security"` |
| 3 | `token_hash` và `otp_hash` **KHÔNG BAO GIỜ** trả ra API |
| 4 | Endpoint verify phải ghi `access_logs` cho CẢ lần granted lẫn denied |
| 5 | `PATCH /api/v1/passes/{id}` phải verify pass thuộc cư dân đang đăng nhập |
| 6 | Pass không thuộc cư dân → trả 404 (không nói "thuộc người khác") |
| 7 | OTP sai 5 lần → khoá 15 phút (`otp_locked_until = now() + 15min`) |
| 8 | Mật khẩu hash bằng `bcrypt` (dùng `passlib[bcrypt]` đã có trong requirements.txt) |

---

## 5. Database

- **Schema:** 6 bảng đã được define trong `src/models/tables.py` — đây là source of truth
- **Chi tiết:** xem `docs/database-schema.md`
- **Kết nối:** `DATABASE_URL` trong `.env`
- **ORM:** SQLAlchemy 2.0 (typed) — BE có thể import `from src.models.tables import User, Pass, ...`
- **Migration:** Alembic (chưa init, phía AI sẽ init)

---

## 6. Timezone

Mọi datetime trả ra API dùng **ISO 8601 với offset `+07:00`** (Asia/Ho_Chi_Minh).

Ví dụ: `"2026-03-12T19:00:00+07:00"`

---

## 7. Checklist cho BE

- [ ] `POST /api/v1/auth/register` (resident + security)
- [ ] `POST /api/v1/auth/login`
- [ ] Sửa `src/api/deps.py` → verify JWT thật (thay stub headers)
- [ ] `GET /api/v1/passes` (filter theo resident đang đăng nhập)
- [ ] `PATCH /api/v1/passes/{id}` (thu hồi + sửa)
- [ ] `POST /api/v1/verify/qr`
- [ ] `POST /api/v1/verify/otp` (kèm logic khoá 5 lần)
- [ ] `GET /api/v1/me/apartments`
- [ ] Seed 2 tài khoản test (1 cư dân 1 căn, 1 cư dân 2 căn)

---

## 8. Cách test nhanh (không cần FE)

```bash
# 1. Đăng nhập
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "resident1@test.com", "password": "test123"}'
# → lấy access_token

# 2. Chat với AI
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"message": "cho shipper Nam vào 7h tối nay căn A-1203", "conversation_id": null}'

# 3. Xem danh sách pass
curl http://localhost:8000/api/v1/passes \
  -H "Authorization: Bearer <token>"
```
