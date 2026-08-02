# Hướng dẫn Database cho Web Developer

> Tài liệu này giúp 2 bạn frontend/backend web hiểu cấu trúc database để code
> các chức năng đăng ký, đăng nhập, tạo QR, quét QR, hiển thị danh sách...
>
> **Database:** PostgreSQL (managed), kết nối qua `DATABASE_URL`.
> Sẽ bổ sung URL sau khi deploy.

---

## Thông tin kết nối

```
DATABASE_URL = <SẼ BỔ SUNG SAU KHI DEPLOY>
```

> Lưu trong file `.env` (không commit lên git).
> Cả BE lẫn AI agent đều dùng chung URL này → đọc/ghi chung 1 database.

---

## Tổng quan 6 bảng

```
families ──< family_members >── users
                                  │
                                  ├──< visitors ──< passes ──< access_logs
                                  │                              │
                                  └──────(bảo an quét)───────────┘
```

| Bảng | Mục đích | Ai đụng tới |
|------|----------|-------------|
| `users` | Tài khoản (cư dân + bảo an) | FE: đăng ký/đăng nhập, hiển thị profile |
| `families` | Hộ gia đình ≡ 1 căn hộ | FE: gom cư dân cùng căn |
| `family_members` | Nối user ↔ family | FE: lấy danh sách căn của cư dân |
| `visitors` | Khách được đăng ký | FE cư dân: xem danh sách khách |
| `passes` | Mã QR (token_hash) | FE cư dân: hiện QR; FE bảo an: verify |
| `access_logs` | Lịch sử quét | FE bảo an: hiện kết quả cho qua/từ chối |

---

## Chi tiết từng bảng — trường dữ liệu

### `users`

| Cột | Kiểu | Bắt buộc | Ghi chú cho FE |
|---|---|:---:|---|
| `id` | UUID | auto | Không cần hiển thị |
| `email` | TEXT | ✅ | Input đăng ký/đăng nhập |
| `password_hash` | TEXT | ✅ | **FE không bao giờ thấy trường này.** Gửi password thô qua API, BE hash |
| `full_name` | TEXT | ✅ | Hiển thị tên, input khi đăng ký |
| `role` | TEXT | ✅ | `'resident'` hoặc `'security'`. Dùng để phân giao diện |
| `phone` | TEXT | ✅ | Input bắt buộc khi đăng ký |
| `created_at` | TIMESTAMP | auto | |

### `families`

| Cột | Kiểu | Bắt buộc | Ghi chú cho FE |
|---|---|:---:|---|
| `id` | UUID | auto | |
| `apartment_code` | TEXT | ✅ | VD "A-1203". Unique — 1 mã = 1 hộ |
| `name` | TEXT | ⚪ | Tùy chọn, vd "Nhà A-1203" |
| `created_at` | TIMESTAMP | auto | |

### `family_members`

| Cột | Kiểu | Bắt buộc | Ghi chú cho FE |
|---|---|:---:|---|
| `id` | UUID | auto | |
| `family_id` | UUID (FK) | ✅ | Thuộc hộ nào |
| `user_id` | UUID (FK) | ✅ | Cư dân nào |
| `created_at` | TIMESTAMP | auto | |

> Quan hệ nhiều-nhiều. 1 cư dân có thể thuộc nhiều căn hộ.

### `visitors`

| Cột | Kiểu | Bắt buộc | Ghi chú cho FE |
|---|---|:---:|---|
| `id` | UUID | auto | |
| `resident_id` | UUID (FK) | ✅ | Cư dân nào đăng ký (lấy từ session) |
| `apartment_code` | TEXT | ✅ | Căn khách sẽ tới (chọn từ danh sách căn của cư dân) |
| `name` | TEXT | ✅ | **Bắt buộc** — tên khách |
| `visitor_type` | TEXT | ✅ | **Bắt buộc** — shipper / guest / helper |
| `phone` | TEXT | ⚪ | SĐT khách (tùy chọn) |
| `note` | TEXT | ⚪ | Ghi chú tùy ý |
| `created_at` | TIMESTAMP | auto | |

### `passes`

| Cột | Kiểu | Bắt buộc | Ghi chú cho FE |
|---|---|:---:|---|
| `id` | UUID | auto | |
| `visitor_id` | UUID (FK) | ✅ | Pass thuộc khách nào |
| `token_hash` | TEXT | ✅ | **FE không thấy.** FE nhận token thô từ API → sinh QR từ token thô đó |
| `otp_hash` | TEXT | ✅ | **FE không thấy.** FE nhận OTP thô từ API → hiển thị số to cho cư dân |
| `otp_failed_attempts` | INT | auto | Đếm lần nhập OTP sai (FE bảo an có thể hiện "còn X lần") |
| `otp_locked_until` | TIMESTAMP | ⚪ | NULL hoặc thời điểm hết khoá. FE bảo an kiểm nếu muốn hiện "thử lại sau X phút" |
| `status` | TEXT | ✅ | `active` / `used` / `revoked`. Hiển thị cho cư dân |
| `valid_from` | TIMESTAMP | ✅ | Hiệu lực từ |
| `valid_until` | TIMESTAMP | ✅ | Hết hạn. Hiển thị "còn X phút" |
| `max_uses` | INT | ✅ | Số lần dùng tối đa |
| `use_count` | INT | ✅ | Đã dùng bao nhiêu lần |
| `created_by_agent` | BOOL | auto | Đánh dấu do AI tạo |
| `created_at` | TIMESTAMP | auto | |

> **Quan trọng:** QR code chứa `token` thô (chuỗi random). OTP là 6 chữ số.
> DB chỉ lưu hash của cả hai. Token thô + OTP thô chỉ trả về FE **một lần** lúc tạo.
> Một pass = một QR + một OTP, dùng chung use_count/valid_until.

### `access_logs`

| Cột | Kiểu | Bắt buộc | Ghi chú cho FE |
|---|---|:---:|---|
| `id` | UUID | auto | |
| `pass_id` | UUID (FK) | ⚪ | NULL nếu mã quét không tồn tại |
| `security_id` | UUID (FK) | ✅ | Bảo an nào quét (lấy từ session) |
| `scanned_token` | TEXT | ✅ | Mã thực tế đã quét |
| `method` | TEXT | ✅ | `'qr'` \| `'otp'` — FE hiển thị khách vào bằng cách nào |
| `result` | TEXT | ✅ | `'granted'` hoặc `'denied'` |
| `deny_reason` | TEXT | ⚪ | NULL khi granted; lý do khi denied: expired/not_found/used_up/revoked |
| `scanned_at` | TIMESTAMP | auto | |

---

## Luồng nghiệp vụ cho FE

### 1. Đăng ký tài khoản CƯ DÂN

```
FE gửi: { email, password, full_name, phone, apartment_code }
BE xử lý:
  1. Hash password → lưu users (role='resident')
  2. Tìm families theo apartment_code
     - chưa có → tạo family mới
     - đã có   → dùng family sẵn (gom chung nhà)
  3. Thêm vào family_members
FE nhận: { user_id, role, token/session }
```

### 2. Đăng ký tài khoản BẢO AN

```
FE gửi: { email, password, full_name, phone }
BE xử lý:
  1. Hash password → lưu users (role='security')
  (Không tạo family, không cần apartment_code)
FE nhận: { user_id, role, token/session }
```

### 3. Đăng nhập

```
FE gửi: { email, password }
BE xử lý: verify password → trả JWT/session + user info (role, full_name)
FE:
  - Nếu role='resident'  → vào giao diện cư dân
  - Nếu role='security'  → vào giao diện bảo an
```

### 4. Cư dân đăng ký khách (qua chat AI)

```
Cư dân chat với agent (vd "cho shipper Nam vào 7h tối")
Agent trích xuất → tạo visitor + pass
API trả về: { visitor_id, token (thô), valid_until, ... }
FE: dùng token thô → sinh QR code → hiển thị cho cư dân
```

### 5. Bảo an quét QR

```
FE bảo an: camera quét QR → lấy token thô
FE gửi:  POST /api/v1/verify/qr { token }
BE xử lý:
  - hash token → tra passes theo token_hash
  - kiểm tra status, thời hạn, số lần dùng
  - trả kết quả + ghi access_logs (method='qr')
FE nhận: { result: 'granted'|'denied', deny_reason, visitor_info }
FE hiển thị:
  - Granted → ✅ "Cho qua" + thông tin khách + căn hộ
  - Denied  → ❌ + lý do (hết hạn / mã sai / hết lượt...)
```

### 5b. Bảo an nhập tay (OTP — khách hết pin / không mạng)

```
FE bảo an: chuyển sang tab "Nhập mã" → 2 ô: mã căn hộ + OTP
FE gửi:  POST /api/v1/verify/otp { apartment_code, otp }
BE xử lý:
  - kiểm tra otp_locked_until (nếu đang khoá → denied otp_locked)
  - hash OTP → tra passes theo apartment_code + otp_hash
  - sai → otp_failed_attempts++ (≥5 → khoá 15 phút)
  - đúng → kiểm tra status/thời hạn/số lần như QR
  - ghi access_logs (method='otp')
FE nhận: { result: 'granted'|'denied', deny_reason, visitor_info }
FE hiển thị:
  - Granted → ✅ tương tự QR
  - Denied (wrong_otp) → "Mã OTP không đúng"
  - Denied (otp_locked) → "OTP tạm khoá, thử lại sau X phút"
```

### 6. Cư dân xem danh sách khách + QR

```
FE gọi: GET /visitors (kèm session cư dân)
BE trả: danh sách visitors + passes (status, valid_until, use_count)
FE hiển thị:
  - Tên khách, loại, thời hạn
  - Trạng thái QR: active / expired / used
  - Nút "Thu hồi" → PATCH passes.status = 'revoked'
```

---

## Lưu ý quan trọng cho FE

1. **Password:** FE gửi password thô qua HTTPS. BE hash. FE **không bao giờ** nhận lại hash.
2. **Token QR:** FE nhận token thô **một lần** lúc tạo pass, dùng nó sinh hình QR (thư viện `qrcode.react` hoặc tương đương). DB không lưu token thô (chỉ lưu hash).
3. **Phân quyền:** FE kiểm tra `role` từ JWT/session để hiện đúng giao diện. Nhưng BE phải validate lại (không tin FE).
4. **Nhiều căn hộ:** 1 cư dân có thể thuộc nhiều family → khi đăng ký khách, FE nên cho chọn "khách vào căn nào" từ dropdown danh sách căn.
5. **deny_reason hiển thị:**
   - `null` (granted) → hiện "Cho qua"
   - `expired` → "Mã đã hết hạn"
   - `not_found` → "Mã không hợp lệ"
   - `used_up` → "Đã hết lượt sử dụng"
   - `revoked` → "Mã đã bị thu hồi"

---

## Thông tin deploy

| Mục | Giá trị |
|-----|---------|
| Provider | EC2 (ubuntu@18.141.87.238) |
| Container | `gatekeeper-db` (postgres:16-alpine via Docker Compose) |
| DATABASE_URL | `postgresql://gatekeeper:gk_s3cur3_pwd_2026@18.141.87.238:5432/gatekeeper_db` |
| Region | ap-southeast-1 |
| Ghi chú | Port 5432 mở. Dùng chung cho cả BE và AI agent. Thêm vào `.env` |
