# Đặc tả Phát triển API & Database (Backend API Specs)
**Dự án:** Gatekeeper AI
**Tech Stack đề xuất:** Python (FastAPI) + PostgreSQL (Self-hosted trên EC2) + LangGraph (AI Agent)

Tài liệu này định nghĩa cấu trúc dữ liệu và các API Core để đội Backend và AI có thể phát triển MVP Gatekeeper AI.

---

## 1. Kiến trúc Database (PostgreSQL - SQLAlchemy)

Hệ thống quản lý cư dân, vé vào cửa, và nhật ký quét mã với 4 bảng chính:

1. **Bảng `users`**:
   - `id`: UUID (PK)
   - `email`: TEXT (Unique)
   - `password_hash`: TEXT
   - `full_name`: TEXT
   - `role`: TEXT (`resident` hoặc `security`)
   - `apartment_code`: TEXT (dành cho resident)

2. **Bảng `visitors`**:
   - `id`: UUID (PK)
   - `resident_id`: UUID (FK -> users)
   - `apartment_code`: TEXT
   - `name`: TEXT
   - `visitor_type`: TEXT (`shipper`, `guest`, v.v.)
   - `phone`: TEXT

3. **Bảng `passes` (Mã QR - Trung tâm)**:
   - `id`: UUID (PK)
   - `visitor_id`: UUID (FK -> visitors)
   - `token`: TEXT (Unique, Nội dung mã QR sinh ngẫu nhiên)
   - `status`: TEXT (`active`, `used`, `revoked`)
   - `valid_from`: TIMESTAMPTZ
   - `valid_until`: TIMESTAMPTZ
   - `max_uses`: INT (Mặc định 1)
   - `use_count`: INT (Mặc định 0)

4. **Bảng `access_logs` (Nhật ký ra vào)**:
   - `id`: UUID (PK)
   - `pass_id`: UUID (FK -> passes, Null nếu mã lạ)
   - `security_id`: UUID (FK -> users)
   - `scanned_token`: TEXT
   - `result`: TEXT (`granted`, `denied`)
   - `deny_reason`: TEXT (`expire`, `not_found`, `used_up`, `revoked`)

---

## 2. Danh sách API cốt lõi (Core REST API Endpoints)

*Base URL: `/api/v1`*

### EPIC 1: Authentication

#### `POST /auth/login`
*   **Mô tả:** Đăng nhập lấy JWT Token.
*   **Request:** `{"email": "...", "password": "..."}`
*   **Response (200 OK):** `{"access_token": "...", "user": {"id": "...", "role": "resident"}}`

### EPIC 2: Chat & QR Generation (Resident)

#### `POST /chat`
*   **Mô tả:** API gọi Agent LangGraph. Phân tích intent, tự động gọi tool insert vào Database nếu đủ dữ liệu.
*   **Request:** `{"message": "Khách đến phòng A102 trong 1 tiếng"}`
*   **Response (200 OK):**
    ```json
    {
      "reply": "QR đã được tạo...",
      "pass_data": {
        "id": "uuid",
        "token": "qr-token-string",
        "valid_until": "...",
        "visitor_name": "Khách"
      }
    }
    ```

#### `GET /passes`
*   **Mô tả:** Lấy danh sách lịch sử thẻ Pass của cư dân hiện tại.
*   **Response (200 OK):** Danh sách các passes.

### EPIC 3: Security & Verification (Bảo an)

#### `POST /passes/verify`
*   **Mô tả:** Bảo an gửi nội dung QR quét được lên hệ thống để đối chiếu.
*   **Request:** `{"scanned_token": "qr-token-string"}`
*   **Logic Verify:** 
    - Tra cứu `token` trong bảng `passes`.
    - Nếu không thấy -> `denied` (lý do: `not_found`).
    - Nếu thấy: kiểm tra `status` == 'active', `valid_until` > `now()`, `use_count` < `max_uses`.
    - Nếu hợp lệ -> tăng `use_count`, nếu `use_count == max_uses` thì chuyển status thành `used`. Trả về `granted`. Ghi log vào `access_logs`.
*   **Response (200 OK):**
    ```json
    {
      "result": "granted",
      "visitor_name": "Khách",
      "apartment_code": "A102"
    }
    ```

---

## 3. Quy định Cấu trúc Thư mục (Directory Structure)

Dự án được chia làm 2 service tách biệt cho phần xử lý nghiệp vụ:

1. **`backend/`**: FastAPI server xử lý REST API, Auth, Database CRUD.
2. **`ai-agent/`**: AI Server (LangGraph) chuyên biệt cho luồng xử lý ngôn ngữ tự nhiên.

```text
backend/                 # REST API Server
├── api/                 # Chứa các Router của FastAPI (e.g., auth.py, passes.py)
├── models/              # Chứa định nghĩa DB Schema (SQLAlchemy/SQLModel)
├── services/            # Chứa Logic nghiệp vụ xử lý chính
├── core/                # Chứa các config hệ thống, security, dependencies
├── main.py              # File entry point khởi chạy ứng dụng FastAPI
└── config.py            # File load environment variables

ai-agent/                # AI Agent Server
├── agents/              # Chứa logic cho LangGraph AI Agent
├── tools/               # Chứa các custom tools cho Agent (VD: generate_qr_pass)
├── core/                # Config kết nối LLM, Prompts
├── server.py            # File entry point chạy Agent server (FastAPI/LangServe)
└── config.py            # Config variables cho AI
```
