# Database Schema — GateKeeper AI (MVP)

> Thiết kế database cho hệ thống quản lý ra vào chung cư. BE và AI dùng chung
> một PostgreSQL (kết nối qua `DATABASE_URL`).

## Tổng quan quan hệ

```mermaid
erDiagram
    families ||--o{ family_members : "gồm nhiều thành viên"
    users ||--o{ family_members : "thuộc nhiều nhà"
    users ||--o{ visitors : "cư dân đăng ký"
    visitors ||--o{ passes : "được cấp QR"
    passes ||--o{ access_logs : "được quét"
    users ||--o{ access_logs : "bảo an quét"

    users {
        uuid id PK
        text email UK
        text password_hash
        text full_name
        text role "resident | security"
        text phone
        timestamptz created_at
    }

    families {
        uuid id PK
        text apartment_code UK "vd A-1203"
        text name
        timestamptz created_at
    }

    family_members {
        uuid id PK
        uuid family_id FK
        uuid user_id FK
        timestamptz created_at
    }

    visitors {
        uuid id PK
        uuid resident_id FK
        text apartment_code
        text name "BAT BUOC"
        text visitor_type "BAT BUOC"
        text phone
        text note
        timestamptz created_at
    }

    passes {
        uuid id PK
        uuid visitor_id FK
        text token_hash UK "hash cua token QR"
        text status "active|used|revoked"
        timestamptz valid_from
        timestamptz valid_until
        int max_uses
        int use_count
        bool created_by_agent
        timestamptz created_at
    }

    access_logs {
        uuid id PK
        uuid pass_id FK "null neu ma la"
        uuid security_id FK
        text scanned_token
        text result "granted|denied"
        text deny_reason
        timestamptz scanned_at
    }
```

## Luồng dữ liệu

```
1. Cư dân chat "cho shipper Nam vào 7h tối nay, căn A-1203"
   → Agent trích xuất: name=Nam, type=shipper, apartment=A-1203, valid_until
   → tạo 1 visitors + 1 passes
   → token thô sinh ra → tạo QR + trả cho cư dân → DB chỉ lưu token_hash

2. Bảo an quét QR (chứa token thô)
   → hash token quét được → tra passes theo token_hash
   → kiểm tra: status=active, now ∈ [valid_from, valid_until], use_count < max_uses
   → granted:  use_count++, ghi access_logs (result=granted)
   → denied:   ghi access_logs (result=denied, deny_reason)
```

---

## Chi tiết các bảng

### 1. `users` — Tài khoản (cư dân + bảo an)

| Cột | Kiểu | Ràng buộc | Mô tả |
|-----|------|-----------|-------|
| `id` | UUID | PK, default gen_random_uuid() | |
| `email` | TEXT | UNIQUE, NOT NULL | Đăng nhập |
| `password_hash` | TEXT | NOT NULL | Băm mật khẩu (bcrypt/argon2) |
| `full_name` | TEXT | NOT NULL | Tên hiển thị |
| `role` | TEXT | NOT NULL, CHECK in ('resident','security') | Quyết định giao diện |
| `phone` | TEXT | **NOT NULL** | Bắt buộc — để bảo an gọi trực tiếp khi có sự cố |
| `created_at` | TIMESTAMPTZ | default now() | |

> Căn hộ của cư dân được mô hình hóa qua `families` + `family_members`.
> Bảo an không thuộc family nào.

### 2a. `families` — Hộ gia đình (mỗi family ≡ một căn hộ)

| Cột | Kiểu | Ràng buộc | Mô tả |
|-----|------|-----------|-------|
| `id` | UUID | PK, default gen_random_uuid() | |
| `apartment_code` | TEXT | UNIQUE, NOT NULL | Mã căn hộ, vd "A-1203" |
| `name` | TEXT | NULL | Tên gọi hộ (tùy chọn, vd "Nhà A-1203") |
| `created_at` | TIMESTAMPTZ | default now() | |

> Mỗi căn hộ là một family. `apartment_code` UNIQUE → nhiều người cùng đăng ký
> một căn sẽ được gom vào **cùng một family** (không tạo trùng).

### 2b. `family_members` — Thành viên của hộ (user ↔ family)

| Cột | Kiểu | Ràng buộc | Mô tả |
|-----|------|-----------|-------|
| `id` | UUID | PK, default gen_random_uuid() | |
| `family_id` | UUID | FK→families, NOT NULL | Thuộc hộ nào |
| `user_id` | UUID | FK→users, NOT NULL | Cư dân nào |
| `created_at` | TIMESTAMPTZ | default now() | |

> UNIQUE(family_id, user_id) — tránh thêm trùng. Quan hệ nhiều-nhiều: một cư dân
> có thể thuộc nhiều family (nhiều căn), một family có nhiều thành viên.
>
> **Luồng đăng ký:** cư dân nhập mã căn "A-1203" → tìm `families` theo
> apartment_code → chưa có thì tạo mới → thêm cư dân vào `family_members`.

### 3. `visitors` — Khách được đăng ký

| Cột | Kiểu | Ràng buộc | Mô tả |
|-----|------|-----------|-------|
| `id` | UUID | PK, default gen_random_uuid() | |
| `resident_id` | UUID | FK→users, NOT NULL | Cư dân đăng ký |
| `apartment_code` | TEXT | NOT NULL | Căn khách sẽ tới (chọn từ danh sách của cư dân) |
| `name` | TEXT | **NOT NULL** | Tên khách — bắt buộc |
| `visitor_type` | TEXT | **NOT NULL** | 'shipper' \| 'guest' \| 'helper'... — bắt buộc |
| `phone` | TEXT | NULL | |
| `note` | TEXT | NULL | Ghi chú tự do |
| `created_at` | TIMESTAMPTZ | default now() | |

> `name` và `visitor_type` giờ bắt buộc. Nếu cư dân chat thiếu, agent phải hỏi
> lại cho đủ trước khi tạo pass (đây là loop trong LangGraph).

### 4. `passes` — Mã QR ra vào (bảng trung tâm)

| Cột | Kiểu | Ràng buộc | Mô tả |
|-----|------|-----------|-------|
| `id` | UUID | PK, default gen_random_uuid() | |
| `visitor_id` | UUID | FK→visitors, NOT NULL | Pass của khách nào |
| `token_hash` | TEXT | UNIQUE, NOT NULL, INDEXED | **Hash (SHA-256) của token QR** |
| `status` | TEXT | NOT NULL, default 'active' | 'active'\|'used'\|'revoked' |
| `valid_from` | TIMESTAMPTZ | NOT NULL | Bắt đầu hiệu lực (mặc định now()) |
| `valid_until` | TIMESTAMPTZ | NOT NULL | Hết hạn (mặc định now() + 1 ngày) |
| `max_uses` | INT | NOT NULL, default 1 | Số lần dùng cho phép |
| `use_count` | INT | NOT NULL, default 0 | Đã dùng bao nhiêu lần |
| `created_by_agent` | BOOL | default true | Do agent tạo |
| `created_at` | TIMESTAMPTZ | default now() | |

> **Token lưu dạng hash, không lưu thô.** Token thô chỉ tồn tại lúc tạo QR trả
> cho cư dân. DB lưu `token_hash = SHA-256(token)`. Khi verify, bảo an quét được
> token thô → hash lại → so với `token_hash`. Nếu DB lộ cũng không tạo được QR
> giả. Hệ quả: không hiển thị lại QR cũ (mất thì tạo mới).

### 5. `access_logs` — Nhật ký ra vào

| Cột | Kiểu | Ràng buộc | Mô tả |
|-----|------|-----------|-------|
| `id` | UUID | PK, default gen_random_uuid() | |
| `pass_id` | UUID | FK→passes, NULL | NULL nếu quét mã lạ |
| `security_id` | UUID | FK→users, NOT NULL | Bảo an quét |
| `scanned_token` | TEXT | NOT NULL | Mã thực tế đã quét (kể cả sai) |
| `result` | TEXT | NOT NULL | 'granted' \| 'denied' |
| `deny_reason` | TEXT | NULL | NULL khi granted; 'expired'\|'not_found'\|'used_up'\|'revoked' khi denied |
| `scanned_at` | TIMESTAMPTZ | default now() | |

> Ghi cả lần quét thất bại (mã không tồn tại) → phục vụ evaluation và cảnh báo.
> `deny_reason` chỉ có giá trị khi `result='denied'`. Khi `granted` thì NULL —
> màn hình bảo an dựa vào `result` để hiển thị (granted → "Cho qua",
> denied → hiện `deny_reason`).

---

## Chỉ mục (indexes) quan trọng

- `passes.token_hash` — UNIQUE index (verify tra theo hash, cần nhanh)
- `families.apartment_code` — UNIQUE (tra family theo mã căn khi đăng ký)
- `family_members.user_id` — lấy danh sách căn/hộ của cư dân
- `visitors.resident_id` — cư dân xem danh sách khách của mình
- `access_logs.scanned_at` — truy vấn log theo thời gian
- `access_logs.pass_id` — join lấy thông tin khách khi xem log

## Giá trị mặc định (logic agent, không phải ràng buộc DB)

| Trường hợp | Mặc định |
|---|---|
| Không nói thời hạn | `valid_until = now() + 1 ngày` |
| Không nói số lần | `max_uses = 1` |
| Bắt đầu hiệu lực | `valid_from = now()` |

## Logic verify (khi bảo an quét)

```
Quét → token thô → hash → tra passes theo token_hash:
  ├─ không tìm thấy         → denied (not_found)
  ├─ status = revoked       → denied (revoked)
  ├─ now > valid_until      → denied (expired)
  ├─ use_count >= max_uses  → denied (used_up)
  └─ hợp lệ  → granted: use_count++ → ghi access_logs
```

## Quyết định thiết kế

| Quyết định | Lựa chọn | Lý do |
|-----------|----------|-------|
| Nhiều người / một căn | `families` + `family_members` | Gom người cùng căn vào 1 family; cư dân cũng có thể thuộc nhiều family |
| Khóa chính | UUID | Không lộ số lượng bản ghi |
| Token | Lưu **hash** (SHA-256) | DB lộ cũng không tạo được QR giả |
| name + visitor_type | **NOT NULL** | Đảm bảo log ra vào luôn có thông tin khách |
| users.phone | **NOT NULL** | Bảo an gọi cư dân khi có sự cố |
| deny_reason | NULL (chỉ set khi denied) | Chuẩn dữ liệu; FE hiển thị dựa vào `result` |
| Trạng thái expired | Suy ra từ valid_until | Không cần job nền |
| Auth | Tự dựng (mặc định) | Độc lập; đổi sang Supabase sau nếu cần |

## Mở rộng sau MVP (không làm bây giờ)

- Bảng `apartments` chuẩn hóa (khi có vai BQL quản lý căn hộ + xác minh chủ sở hữu)
- Bảng `alerts` — khi làm anomaly detection / HITL
