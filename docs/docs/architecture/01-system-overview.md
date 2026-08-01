# Gatekeeper AI - System Architecture Overview

## 1. Mục tiêu (Goals)
Dự án **Gatekeeper AI** được xây dựng với mục tiêu giải quyết tình trạng ùn tắc tại chốt bảo an chung cư. Hệ thống cho phép cư dân tạo mã QR bằng ngôn ngữ tự nhiên thông qua AI, và bảo an dùng Web App để quét QR. Tiêu chí: Nhanh, chính xác, triển khai web nhanh gọn.

## 2. Công nghệ (Tech Stack)
- **Frontend:** Next.js (Web App), TailwindCSS, `html5-qrcode` (Truy cập camera quét QR).
- **Backend:** Python FastAPI, Uvicorn.
- **AI Engine:** LangGraph (Quản lý luồng Agent), LLM (GPT-4o-mini).
- **Database:** Supabase (PostgreSQL) cho Auth và Data (users, visitors, passes, access_logs).
- **Deployment:** Vercel (Frontend), Railway/Render (Backend).

## 3. Kiến trúc tổng thể (High-level Architecture)
Áp dụng **Pragmatic Architecture** để đảm bảo tốc độ phát triển MVP trong vòng 14 ngày.

```text
[ Frontend (Next.js) ]
       |
       | (REST HTTP)
       v
[ Backend (FastAPI) ] <---(REST / gRPC)---> [ AI Agent Server (LangGraph) ]
       |                                             |
       +---------------------------------------------+
                            |
                     [ Supabase DB ]
```

### AI Resident Flow (Chat to QR)
`Resident Text -> Frontend -> FastAPI /chat -> LangGraph Agent -> Extract Intent -> Call Tool 'generate_qr_pass' -> Insert DB -> Return UUID Token -> Frontend Renders QR`

### Security Scan Flow (QR to Verify)
`Security Camera Scans QR -> Extracted UUID -> Frontend -> FastAPI /passes/verify -> Check DB (validity, expiry, limits) -> Update Log -> Return Granted/Denied -> UI Shows Green/Red`

## 4. Technical Trade-offs (Đánh đổi MVP)
- **Nền tảng:** Dùng Web App thay vì Native Mobile App để bỏ qua thời gian setup môi trường build iOS/Android, dễ hot-fix. Chấp nhận camera web chậm hơn native ~0.5s.
- **AI Scope:** Chỉ bóc tách thông tin sinh JSON QR, chưa làm AI duyệt ca đêm hay phân tích camera.
- **Bảo mật:** Dùng chuỗi UUID trơn (plain-text) nhúng vào QR thay vì mã hóa động phức tạp. Đủ cho mức MVP.
