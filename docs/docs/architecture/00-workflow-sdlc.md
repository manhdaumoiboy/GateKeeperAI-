# Production-Ready Software Development Life Cycle (SDLC) cho AI Agents

Tất cả AI Agents hoạt động trong repository này PHẢI tuân thủ nghiêm ngặt quy trình SDLC 5 bước sau đây để đảm bảo chất lượng code MVP cho dự án **Gatekeeper AI**.

## Step 1: Spec & Context Retrieval (Đọc Hiểu Yêu Cầu)
- **Hành động:** Khi nhận task, Agent KHÔNG ĐƯỢC code ngay.
- **Nhiệm vụ:**
  1. Đọc `/docs/architecture/01-system-overview.md` để hiểu hệ thống.
  2. Đọc file spec của feature (VD: backend-api-specs, frontend-specs).
  3. Quét qua codebase hiện tại để nhận diện các patterns đã có.
- **Bắt buộc:** Lập kế hoạch (Plan) trước khi chỉnh sửa.

## Step 2: Implementation & Atomic Commits (Thực Thi Code)
- **Hành động:** Viết code theo từng phần nhỏ (Atomic changes).
- **Quy chuẩn Backend (FastAPI & LangGraph):**
  - Database Models / Schemas rõ ràng.
  - Tách biệt logic Agent (LangGraph) và REST API (FastAPI).
- **Quy chuẩn Frontend (Next.js):**
  - Tách UI (Components) khỏi Logic (Hooks/API calls).
  - Tuân thủ Mobile First (TailwindCSS) vì Bảo an dùng điện thoại quét QR.

## Step 3: Self-Correction & Linters (Tự Đánh Giá Bằng Máy)
- **Hành động:** Phải dùng công cụ kiểm tra.
- **Backend:** Chạy `ruff` (linter) và `mypy` (type checker). Nếu có lỗi, tự sửa (Self-heal).
- **Frontend:** Chạy `eslint` và `tsc` (TypeScript compiler) để check kiểu dữ liệu.

## Step 4: Testing & Validation (Kiểm Thử)
- **Hành động:** Đảm bảo luồng Happy Path chạy thông suốt.
- Đặc biệt đối với AI LangGraph, phải đảm bảo Agent trích xuất JSON chuẩn và gọi Tool `generate_qr_pass` chính xác.

## Step 5: Memory Sync & Documentation (Đồng Bộ Trí Nhớ)
- Nếu có quyết định kiến trúc mới, Agent BẮT BUỘC phải ghi log lại hoặc cập nhật tài liệu trong `/docs`.
