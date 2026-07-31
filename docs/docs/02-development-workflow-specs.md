# Quy Trình Phát Triển & Đặc Tả Công Việc (Development Workflow & Specs)
**Dự án:** Gatekeeper AI
**Quy mô nhân sự:** 4 người (2 AI, 2 Web/Hệ thống)
**Thời gian triển khai:** 2 tuần (14 ngày)

Tài liệu này quy định luồng làm việc, quy tắc quản lý mã nguồn, và chi tiết phân rã công việc cho dự án Gatekeeper AI. 

---

## 1. Quy tắc đặt tên Branch (GitHub Workflow)

Dự án áp dụng mô hình Git Flow. Tất cả các tính năng mới đều phải được tách từ nhánh `develop` và tạo Pull Request (PR) để review trước khi merge.

### 1.1 Cấu trúc nhánh (Branches)
*   `main`: Nhánh chứa mã nguồn ổn định, demo được.
*   `develop`: Nhánh tích hợp cho môi trường staging/testing.
*   `feature/*`: Nhánh phát triển tính năng mới.
*   `bugfix/*`: Nhánh sửa lỗi trong quá trình phát triển.
*   `hotfix/*`: Nhánh sửa lỗi khẩn cấp.

### 1.2 Quy tắc đặt tên nhánh Feature
*   **Frontend (Next.js):** `feature/fe-<epic>-<tên-task>`
    *   *Ví dụ:* `feature/fe-login-screen`, `feature/fe-qr-scanner`
*   **Backend (FastAPI):** `feature/be-<epic>-<tên-task>`
    *   *Ví dụ:* `feature/be-auth-jwt`, `feature/be-qr-generator`
*   **AI (LangGraph):** `feature/ai-<epic>-<tên-task>`
    *   *Ví dụ:* `feature/ai-langgraph-agent`

### 1.3 Quy tắc Commit Message (Conventional Commits)
Sử dụng cấu trúc: `<type>(<scope>): <subject>`
*   `feat(fe-qr)`: Thêm màn hình quét QR cho bảo an.
*   `fix(be-auth)`: Sửa lỗi verify JWT hết hạn.
*   `docs(specs)`: Cập nhật tài liệu API.

---

## 2. Đặc tả công việc chi tiết (Work Specs)

Vì thời gian triển khai rất ngắn (14 ngày), tập trung 100% vào luồng "Happy Path". Bỏ qua các tính năng nâng cao không thuộc scope MVP.

### EPIC 1: Hệ thống Đăng nhập (Authentication)
*   **Mục tiêu:** Xác thực Cư dân và Bảo an.
*   **FE:** Dựng màn hình `/login`, lưu token, điều hướng theo `role`.
*   **BE:** Viết API `POST /api/v1/auth/login`, xử lý JWT. Quản lý users trong Supabase/PostgreSQL.

### EPIC 2: AI Agent Đăng ký Khách (Resident Flow)
*   **Mục tiêu:** Cư dân nhắn tin với AI để tạo mã QR.
*   **FE:** Dựng màn hình `/resident` chứa khung chat và card hiển thị QR sinh ra.
*   **AI/BE:** Dựng LangGraph Agent (GPT-4o-mini). Nhận tin nhắn -> Trích xuất Tên, Thời gian -> Gọi Tool `generate_qr_pass` -> Lưu vào bảng `passes` (PostgreSQL) -> Trả về UUID QR.

### EPIC 3: Trạm Quét QR Bảo An (Security Flow)
*   **Mục tiêu:** Bảo an quét QR của khách và đối chiếu hợp lệ.
*   **FE:** Dựng màn hình `/security` mở camera quét QR (`html5-qrcode`). Bắn token lên Backend để check và hiển thị Xanh/Đỏ.
*   **BE:** Viết API `POST /api/v1/passes/verify`. Tra cứu UUID, kiểm tra thời hạn (`valid_until`), số lần dùng (`max_uses`), trả về `granted` hoặc `denied`, cập nhật bảng `access_logs`.
