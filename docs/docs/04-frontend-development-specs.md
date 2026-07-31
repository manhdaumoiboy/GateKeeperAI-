# Đặc tả Phát triển Frontend & Hướng dẫn Dùng API Mock (Frontend Specs)
**Dự án:** Gatekeeper AI (MVP)
**Tech Stack đề xuất:** Next.js (Web App) + TailwindCSS + Axios + thư viện quét QR (html5-qrcode)

Tài liệu này vạch ra các màn hình (Pages/Views) chính mà đội Frontend cần xây dựng cho MVP của Gatekeeper AI, kèm theo **dữ liệu Mock (Mock Data)** cho các API. Nhờ đó, Frontend có thể làm giao diện ngay lập tức mà không cần chờ Backend (FastAPI) code xong.

---

## 1. Cấu trúc Màn hình (Pages & Routes)

### 1.1 `/login` (Đăng nhập & Điều hướng)
*   **Mục tiêu:** Xác thực người dùng (Cư dân hoặc Bảo an) bằng SĐT/Email và Mật khẩu.
*   **Các Component chính:**
    *   `LoginForm`: Giao diện nhập thông tin.
    *   Logic phân quyền: Sau khi đăng nhập thành công, điều hướng `resident` sang `/resident` và `security` sang `/security`.

### 1.2 `/resident` (Trang dành cho Cư dân)
*   **Mục tiêu:** Cư dân chat bằng ngôn ngữ tự nhiên để AI (LangGraph) sinh mã QR ra vào cho khách.
*   **Các Component chính:**
    *   `ChatInterface`: Khung chat tương tác với AI (Text in -> QR code out).
    *   `QRPassCard`: Thẻ hiển thị mã QR (định danh bằng UUID sinh từ backend) kèm theo Tên khách, Loại khách (shipper, guest...), và thời gian hiệu lực.
    *   *(Could Have)* `HistoryView`: Danh sách các mã QR đã tạo và trạng thái hiện tại (active, used, revoked).

### 1.3 `/security` (Trang dành cho Bảo an - Quét QR)
*   **Mục tiêu:** Màn hình để bảo an dùng camera điện thoại quét và đối chiếu mã.
*   **Các Component chính:**
    *   `CameraScanner`: Viewport camera (sử dụng `html5-qrcode` hoặc tương đương). Yêu cầu tốc độ nhận diện nhanh, giảm thiểu độ trễ (~1.5s trả kết quả).
    *   `ScanResultOverlay`:
        *   **Xanh (Hợp lệ):** Báo khớp, còn hạn, hiển thị tên khách và căn hộ đến. Cập nhật mã thành "đã sử dụng".
        *   **Đỏ (Từ chối):** Báo lỗi (Sai mã, mã lạ, hết hạn).

---

## 2. API Mock Data (Tích hợp giao diện sớm)

Frontend có thể tạo thư mục `mocks/` trong source code hoặc dùng MSW (Mock Service Worker) / json-server.

### Mock 1: Đăng nhập
*   **Endpoint:** `POST /api/v1/auth/login`
```json
{
  "access_token": "eyJhbGci...",
  "user": {
    "id": "uuid-user-123",
    "full_name": "Nguyễn Văn A",
    "role": "resident",
    "apartment_code": "A-1205"
  }
}
```

### Mock 2: Chat với AI (Sinh QR Pass)
*   **Endpoint:** `POST /api/v1/chat`
*   **Mô tả:** Cư dân gửi text, AI nhận diện intent và gọi hàm backend để trả về vé. Thời gian phản hồi kỳ vọng ~5 giây.
*   **Request:** `{"message": "Cho bạn tôi là Tuấn vào nhà trong 30 phút nữa."}`
```json
{
  "reply": "Tôi đã tạo thành công mã QR cho anh Tuấn vào căn hộ A-1205. Mã có hiệu lực trong 30 phút.",
  "pass_data": {
    "id": "uuid-pass-1",
    "token": "random-uuid-string-for-qr",
    "visitor_name": "Tuấn",
    "visitor_type": "guest",
    "valid_until": "2026-07-31T14:30:00Z",
    "max_uses": 1
  }
}
```

### Mock 3: Quét và Kiểm tra QR (Verify)
*   **Endpoint:** `POST /api/v1/passes/verify`
*   **Mô tả:** Bảo an quét QR và gửi chuỗi UUID lên Backend để kiểm tra.
*   **Request:** `{"scanned_token": "random-uuid-string-for-qr"}`
*   **Response Xanh (Hợp lệ):**
```json
{
  "result": "granted",
  "visitor_name": "Tuấn",
  "apartment_code": "A-1205",
  "message": "Cho phép qua chốt."
}
```
*   **Response Đỏ (Từ chối):**
```json
{
  "result": "denied",
  "deny_reason": "expired",
  "message": "Mã QR đã quá hạn."
}
```
*(Các trạng thái `deny_reason`: `expired`, `not_found`, `used_up`, `revoked`)*

### Mock 4: Lấy danh sách Pass (Tùy chọn)
*   **Endpoint:** `GET /api/v1/passes`
```json
{
  "passes": [
    {
      "id": "uuid-pass-1",
      "visitor_name": "Tuấn",
      "status": "active",
      "valid_until": "2026-07-31T14:30:00Z"
    }
  ]
}
```

---

## 3. Khuyến nghị Frontend (Next Steps)
1. **Dựng UI bằng Mock Data:** Dùng các chuỗi JSON trên làm dữ liệu fix cứng (hoặc setup Mock Server) để thiết kế xong màn hình.
2. **Kiểm thử Camera web:** Ưu tiên số một của luồng Bảo an là tốc độ quét (Web App quét mã thường chậm hơn Native App). Cần test ngay thư viện `html5-qrcode` trên di động thực tế.
3. **Responsive Design:** Vì sử dụng trên điện thoại (Bảo an quét tại chốt), UI bắt buộc phải được tối ưu chuẩn Mobile First.

---

## 4. Quy định Cấu trúc Thư mục (Directory Structure)

Toàn bộ code giao diện sẽ được đặt trong thư mục `frontend/` ở root của project. Kiến trúc sử dụng **Next.js (App Router)**.

```text
frontend/
├── app/             # Chứa cấu trúc routing của Next.js (VD: /login, /resident, /security)
├── components/      # Chứa các Reusable React Components (UI như Button, Input, Modal)
├── lib/             # Chứa các utils function, cấu hình Axios API client
├── hooks/           # Chứa các Custom React Hooks (ví dụ: useAuth, useQRScanner)
├── public/          # Chứa tài nguyên tĩnh (images, icons)
└── styles/          # Chứa file cấu hình TailwindCSS toàn cục
```
