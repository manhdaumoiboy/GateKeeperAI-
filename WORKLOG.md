# Worklog — Team Sparta

> Ghi lại tất cả công việc đã làm theo ngày. Ai làm gì, kết quả gì.

---

## 2026-07-25

| Member | Task | Status | Output | Time |
|--------|------|--------|--------|------|
| Quang | Setup Kiro AI logging hook | ✅ Done | Hook chạy, server BTC trả 202 | 2h |
| Quang | Fix _pyrun.sh + log_hook.py cho Kiro | ✅ Done | Commit 3fb4c69 trên core_ai | 1h |

**Tổng kết ngày:** Hoàn thành setup AI usage logging cho Kiro, đã test submit lên server BTC thành công.

---

## 2026-07-27 → 2026-07-29

| Member | Task | Status | Output | Time |
|--------|------|--------|--------|------|
| Quang | Thiết kế database schema (nhiều vòng) | ✅ Done | `docs/database-schema.md` + ERD | 4h |
| Quang | Thu thập feedback team → chỉnh schema | ✅ Done | Thêm family, token_hash, NOT NULL | 1.5h |

**Tổng kết ngày:** Chốt schema 6 bảng sau nhiều vòng review với team: users, families, family_members, visitors, passes, access_logs.

---

## 2026-08-01

| Member | Task | Status | Output | Time |
|--------|------|--------|--------|------|
| Quang | Code database layer (database.py + tables.py) | ✅ Done | 6 bảng SQLAlchemy, test pass | 1.5h |
| Quang | Deploy PostgreSQL lên EC2 (18.141.87.238) | ✅ Done | Container chạy, 6 bảng tạo xong | 0.5h |
| Quang | Tạo tài liệu cho web dev | ✅ Done | `docs/database-guide-for-frontend.md` | 0.5h |
| Quang | Cập nhật .env với DATABASE_URL thật | ✅ Done | Kết nối local→server OK | 0.1h |

**Tổng kết ngày:** Database deploy xong, cả BE + AI đã kết nối được. Tài liệu cho web dev sẵn sàng.

---

<!-- Format: copy block trên cho mỗi ngày làm việc -->
