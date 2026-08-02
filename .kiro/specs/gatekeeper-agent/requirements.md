# Requirements Document — GateKeeper Agent (phần Core AI)

## Introduction

Tài liệu này đặc tả yêu cầu cho **phần AI/Agent** của hệ thống GateKeeper AI: một
LangGraph agent giúp cư dân chung cư đăng ký khách, sửa/gia hạn/thu hồi pass và
tra cứu pass bằng hội thoại tiếng Việt tự nhiên.

Nguồn thiết kế gốc: `docs/agent-design.md` (thiết kế agent) và
`docs/database-schema.md` (schema 6 bảng, đã được hiện thực đầy đủ trong
`src/models/tables.py`).

**Phạm vi của spec này (do AI Engineer làm):**

- `src/agents/state.py` — AgentState đầy đủ
- `src/agents/graph.py` — LangGraph StateGraph với các node và conditional edge
- `src/agents/nodes/*` — classify_intent, extract_visitor_info, ask_missing_fields,
  issue_pass, resolve_target_pass, ask_which_pass, update_pass, query_passes, respond
- `src/agents/tools/*` — create_visitor_pass, list_active_passes, update_pass, revoke_pass
- `src/agents/prompts/*` — prompt cho phân loại ý định, trích xuất thông tin, sinh câu trả lời
- `src/services/*` — LLM service, time parser, token/OTP generator
- `src/models/schemas.py` — Pydantic schema cho request/response của endpoint agent
- `src/api/routes.py` — **chỉ** endpoint `POST /api/v1/chat` và `GET /api/v1/agent/health`
- `tests/*` và `eval/*` — unit test, property-based test, bộ đánh giá độ chính xác

**Ngoài phạm vi (do Web Developer làm — xem Phụ lục B):**

- Đăng ký / đăng nhập / phát hành & xác thực session (JWT), middleware auth
- `GET /api/v1/passes`, `PATCH /api/v1/passes/{id}` (CRUD pass không qua chat)
- `POST /api/v1/verify/qr`, `POST /api/v1/verify/otp` (logic thuần, không dùng LLM)
- Toàn bộ Frontend, việc render QR từ token thô

**Lưu ý về database:** PostgreSQL dùng chung do **phía AI deploy và sở hữu**, nên
việc tạo bảng, migration và seed dữ liệu test thuộc phía AI — không phụ thuộc BE.
Xem Phụ lục B.3b về quyền sở hữu schema.

---

## Glossary

- **Agent**: Toàn bộ LangGraph graph được compile trong `src/agents/graph.py`, nhận
  một lượt tin nhắn của cư dân và trả về một lượt phản hồi.
- **Intent_Classifier**: Node `classify_intent`, phân loại tin nhắn thành một trong
  bốn nhãn `create`, `update`, `query`, `unclear`.
- **Info_Extractor**: Node `extract_visitor_info`, trích xuất các trường thông tin
  khách từ tin nhắn và lịch sử hội thoại.
- **Time_Parser**: Service phân tích cụm thời gian tiếng Việt thành `datetime` có
  timezone.
- **Pass_Tools**: Bốn tool `create_visitor_pass`, `list_active_passes`,
  `update_pass`, `revoke_pass` trong `src/agents/tools/`.
- **Chat_API**: Endpoint `POST /api/v1/chat` do phía AI sở hữu (xem Phụ lục A.1).
- **Session_Context**: Đối tượng chứa `resident_id` và `role` được tầng BE giải mã
  từ session/JWT rồi tiêm vào Agent.
- **Conversation_Store**: Cơ chế lưu trạng thái hội thoại giữa các lượt, cho phép
  Agent nối lại ý định đang chờ (pending intent).
- **Pending_Intent**: Ý định đã được phân loại ở lượt trước nhưng chưa hoàn tất vì
  còn thiếu thông tin, được lưu trong Conversation_Store.
- **Pass**: Một bản ghi bảng `passes` — gồm một QR token và một OTP dùng chung
  `use_count` / `valid_until`.
- **Raw_Credentials**: Cặp `qr_token` (chuỗi `secrets.token_urlsafe(32)`) và
  `otp_code` (6 chữ số) ở dạng thô, chỉ trả về cho cư dân đúng một lần.
- **Owned_Pass**: Pass có `visitor.resident_id` bằng `resident_id` trong
  Session_Context.
- **Resident_Apartments**: Tập `apartment_code` của các `families` mà cư dân đang
  đăng nhập là thành viên (join qua `family_members`).
- **Evaluator**: Bộ script trong `eval/` đo độ chính xác phân loại ý định và trích
  xuất thông tin trên tập dữ liệu gán nhãn.
- **Local_Time**: Thời gian theo múi giờ `Asia/Ho_Chi_Minh`.

---

## Requirements

### Requirement 1: Phân loại ý định

**User Story:** Là cư dân, tôi muốn nhắn tin bằng lời nói tự nhiên và được hệ thống
hiểu tôi đang muốn tạo, sửa hay tra cứu pass, để tôi không phải học cú pháp lệnh.

#### Acceptance Criteria

1. WHEN Chat_API nhận một tin nhắn, THE Intent_Classifier SHALL gán cho tin nhắn
   đó đúng một nhãn trong tập `{create, update, query, unclear}`.
2. WHEN Intent_Classifier trả về nhãn ngoài tập `{create, update, query, unclear}`,
   THE Agent SHALL coi nhãn đó là `unclear`.
3. WHEN Intent_Classifier gán nhãn `unclear`, THE Agent SHALL trả về câu hỏi làm rõ
   liệt kê ba việc Agent làm được (tạo pass, sửa pass, tra cứu pass) và kết thúc lượt.
4. WHILE Conversation_Store chứa một Pending_Intent, THE Intent_Classifier SHALL
   dùng Pending_Intent làm ý định của lượt hiện tại khi tin nhắn mới được phân loại
   là `unclear`.
5. THE Intent_Classifier SHALL ghi nhãn ý định vào trường `intent` của AgentState.

---

### Requirement 2: Trích xuất thông tin khách

**User Story:** Là cư dân, tôi muốn nói "cho shipper Nam vào 7h tối nay căn A-1203"
và hệ thống tự tách ra tên, loại khách, căn hộ, thời hạn, để tôi không phải điền form.

#### Acceptance Criteria

1. WHEN `intent` là `create`, THE Info_Extractor SHALL trích xuất các trường
   `visitor_name`, `visitor_type`, `apartment_code`, `valid_until`, `max_uses`,
   `visitor_phone`, `note` từ tin nhắn và lịch sử hội thoại.
2. WHERE một trường không xuất hiện trong tin nhắn và lịch sử hội thoại, THE
   Info_Extractor SHALL gán trường đó giá trị `null`.
3. THE Info_Extractor SHALL chuẩn hoá `visitor_type` về một giá trị trong tập
   `{shipper, guest, helper, other}`.
4. THE Info_Extractor SHALL chuẩn hoá `apartment_code` về chữ in hoa và loại bỏ
   khoảng trắng ở hai đầu.
5. THE Info_Extractor SHALL trả về kết quả dưới dạng đối tượng khớp một Pydantic
   schema có tên `VisitorExtraction`.
6. IF phản hồi của LLM không khớp schema `VisitorExtraction`, THEN THE
   Info_Extractor SHALL thử lại tối đa một lần, và khi vẫn không khớp SHALL ghi
   `error = "extraction_failed"` vào AgentState.
7. THE Info_Extractor SHALL giữ nguyên các giá trị đã trích xuất ở lượt trước khi
   lượt hiện tại không cung cấp giá trị mới cho trường đó.

---

### Requirement 3: Phân tích thời gian tiếng Việt

**User Story:** Là cư dân, tôi muốn nói "7h tối nay", "tới mai", "trong 2 tiếng"
và hệ thống hiểu đúng mốc hết hạn, để pass không hết hạn sai lúc.

#### Acceptance Criteria

1. WHEN Info_Extractor trả về một cụm thời hạn dạng văn bản, THE Time_Parser SHALL
   chuyển cụm đó thành một `datetime` có timezone `Asia/Ho_Chi_Minh`.
2. THE Time_Parser SHALL hỗ trợ các dạng: giờ trong ngày ("7h tối nay", "8 giờ
   sáng mai"), mốc ngày tương đối ("tới mai", "đến chủ nhật", "3 ngày tới"),
   khoảng thời lượng ("trong 2 tiếng", "30 phút nữa") và ngày tuyệt đối
   ("20/03", "20/03/2026").
3. IF cụm thời gian phân tích ra mốc nhỏ hơn hoặc bằng thời điểm hiện tại, THEN THE
   Time_Parser SHALL trả về lỗi `past_time` kèm mốc đã phân tích được.
4. WHEN Time_Parser trả về lỗi `past_time`, THE Agent SHALL hỏi lại cư dân mốc hết
   hạn và kết thúc lượt.
5. IF Time_Parser không nhận dạng được cụm thời gian, THEN THE Agent SHALL áp dụng
   mặc định `valid_until = Local_Time hiện tại + 1 ngày` và SHALL nêu rõ mốc mặc
   định trong câu trả lời.
6. THE Time_Parser SHALL giới hạn `valid_until` trong khoảng tối đa 30 ngày kể từ
   thời điểm hiện tại, và khi cụm thời gian vượt quá SHALL hỏi lại cư dân.

---

### Requirement 4: Hỏi lại khi thiếu trường bắt buộc

**User Story:** Là cư dân, tôi muốn hệ thống hỏi thêm khi tôi nói thiếu, để pass
luôn có đủ thông tin cho bảo an.

#### Acceptance Criteria

1. THE Agent SHALL coi `visitor_name`, `visitor_type`, `apartment_code` là ba
   trường bắt buộc để tạo Pass.
2. WHEN có ít nhất một trường bắt buộc mang giá trị `null`, THE Agent SHALL ghi
   danh sách tên trường thiếu vào `missing_fields`, đặt `needs_clarification = true`
   và chuyển sang node `ask_missing_fields`.
3. WHEN node `ask_missing_fields` chạy, THE Agent SHALL sinh một câu hỏi tiếng Việt
   nêu tên toàn bộ trường còn thiếu trong một lượt duy nhất và kết thúc lượt.
4. WHEN node `ask_missing_fields` kết thúc lượt, THE Agent SHALL lưu vào
   Conversation_Store một Pending_Intent gồm `intent`, các trường đã trích xuất và
   `missing_fields`.
5. WHEN cư dân trả lời ở lượt tiếp theo, THE Agent SHALL hợp nhất giá trị mới vào
   Pending_Intent rồi kiểm tra lại các trường bắt buộc.
6. WHEN toàn bộ trường bắt buộc có giá trị khác `null`, THE Agent SHALL chuyển sang
   node `issue_pass`.
7. IF số lượt hỏi lại cho cùng một Pending_Intent đạt 3, THEN THE Agent SHALL xoá
   Pending_Intent và trả về thông báo đề nghị cư dân mô tả lại yêu cầu từ đầu.

---

### Requirement 5: Xác định căn hộ của cư dân

**User Story:** Là cư dân sở hữu nhiều căn, tôi muốn hệ thống hỏi rõ khách vào căn
nào, để pass không bị gắn sai căn hộ.

#### Acceptance Criteria

1. WHEN Agent cần `apartment_code`, THE Agent SHALL đọc Resident_Apartments từ
   database theo `resident_id` trong Session_Context.
2. WHERE Resident_Apartments chứa đúng một phần tử và cư dân không nêu căn hộ, THE
   Agent SHALL dùng phần tử đó làm `apartment_code`.
3. WHERE Resident_Apartments chứa nhiều hơn một phần tử và cư dân không nêu căn hộ,
   THE Agent SHALL hỏi cư dân chọn một căn kèm danh sách các `apartment_code` khả
   dụng và kết thúc lượt.
4. IF `apartment_code` do cư dân nêu không thuộc Resident_Apartments, THEN THE Agent
   SHALL từ chối tạo Pass và trả về thông báo kèm danh sách căn hợp lệ.
5. IF Resident_Apartments rỗng, THEN THE Agent SHALL trả về thông báo đề nghị cư dân
   liên hệ ban quản lý để gắn tài khoản vào căn hộ.

---

### Requirement 6: Cấp pass kèm QR token và OTP

**User Story:** Là cư dân, tôi muốn nhận mã QR và mã OTP ngay sau khi đăng ký khách,
để khách vào được cả khi điện thoại hết pin.

#### Acceptance Criteria

1. WHEN node `issue_pass` chạy, THE Pass_Tools SHALL tạo một bản ghi `visitors` và
   một bản ghi `passes` trong cùng một transaction database.
2. THE Pass_Tools SHALL sinh `qr_token` bằng `secrets.token_urlsafe(32)` và
   `otp_code` là 6 chữ số sinh bằng nguồn ngẫu nhiên mật mã.
3. THE Pass_Tools SHALL lưu vào database `token_hash = sha256(qr_token)` và
   `otp_hash = sha256(otp_code)`.
4. THE Pass_Tools SHALL đặt `valid_from = Local_Time hiện tại`, `max_uses = 1`,
   `use_count = 0`, `status = "active"`, `created_by_agent = true` khi cư dân không
   nêu giá trị khác.
5. THE Chat_API SHALL trả `qr_token` và `otp_code` dạng thô trong phản hồi của đúng
   lượt chat tạo Pass.
6. THE Agent SHALL loại `qr_token` và `otp_code` khỏi mọi log, mọi bản ghi
   Conversation_Store và mọi thông điệp lỗi.
7. IF `otp_code` sinh ra trùng với `otp_hash` của một Pass đang `active` cùng
   `apartment_code`, THEN THE Pass_Tools SHALL sinh lại `otp_code` tối đa 5 lần.
8. IF việc ghi database thất bại, THEN THE Pass_Tools SHALL rollback transaction và
   trả về lỗi `db_write_failed`, và THE Agent SHALL thông báo cho cư dân rằng chưa
   có pass nào được tạo.
9. THE Chat_API SHALL trả kèm `pass_id`, `visitor_name`, `apartment_code`,
   `valid_until`, `max_uses` để Frontend hiển thị.

---

### Requirement 7: Sửa pass đang có

**User Story:** Là cư dân, tôi muốn nói "cho khách đó vào thêm 2 lần" hoặc "gia hạn
tới mai", để không phải tạo pass mới.

#### Acceptance Criteria

1. WHEN `intent` là `update`, THE Agent SHALL gọi `list_active_passes` với
   `resident_id` từ Session_Context để lấy danh sách Owned_Pass đang `active`.
2. WHERE danh sách Owned_Pass đang `active` rỗng, THE Agent SHALL trả về thông báo
   không có pass nào đang hiệu lực và kết thúc lượt.
3. WHERE cư dân nêu tên khách khớp đúng một Owned_Pass đang `active`, THE Agent
   SHALL chọn Pass đó làm `target_pass_id`.
4. WHERE có nhiều hơn một Owned_Pass đang `active` khớp mô tả của cư dân, THE Agent
   SHALL hỏi cư dân chọn một pass kèm tên khách và mốc hết hạn của từng pass, rồi
   kết thúc lượt.
5. THE Agent SHALL cho phép sửa các trường `valid_until` và `max_uses`.
6. WHEN cập nhật `valid_until`, THE Agent SHALL áp dụng cùng luật phân tích thời gian
   của Requirement 3.
7. IF `max_uses` mới nhỏ hơn `use_count` hiện tại, THEN THE Pass_Tools SHALL từ chối
   cập nhật và trả về lỗi `max_uses_below_use_count`.
8. WHEN cập nhật thành công, THE Agent SHALL trả về giá trị trước và sau của các
   trường đã sửa.

---

### Requirement 8: Thu hồi pass

**User Story:** Là cư dân, tôi muốn nói "huỷ pass của Nam" để chặn khách vào ngay.

#### Acceptance Criteria

1. WHEN cư dân yêu cầu huỷ một Pass, THE Agent SHALL xác định `target_pass_id` theo
   cùng luật chọn pass của Requirement 7.
2. WHEN `target_pass_id` đã xác định, THE Pass_Tools SHALL đặt `status = "revoked"`
   cho Pass đó.
3. THE Agent SHALL yêu cầu cư dân xác nhận bằng một lượt hỏi lại trước khi thu hồi.
4. WHERE Pass đã ở trạng thái `revoked`, THE Pass_Tools SHALL trả về thành công kèm
   ghi chú Pass đã được thu hồi trước đó.

---

### Requirement 9: Tra cứu pass

**User Story:** Là cư dân, tôi muốn hỏi "khách nào đang còn hiệu lực?" để biết ai
sắp tới.

#### Acceptance Criteria

1. WHEN `intent` là `query`, THE Pass_Tools SHALL trả về các Owned_Pass thoả
   `status = "active"`, `valid_until >= Local_Time hiện tại` và `use_count < max_uses`.
2. THE Agent SHALL trình bày mỗi Pass kèm tên khách, loại khách, `apartment_code`,
   mốc hết hạn theo Local_Time và số lượt còn lại.
3. WHERE cư dân nêu điều kiện lọc theo tên khách hoặc căn hộ, THE Pass_Tools SHALL
   áp dụng điều kiện lọc đó cùng với điều kiện sở hữu.
4. WHERE kết quả rỗng, THE Agent SHALL trả về thông báo không có pass nào đang hiệu lực.
5. THE Pass_Tools SHALL giới hạn kết quả trả về tối đa 50 Pass, sắp xếp theo
   `valid_until` tăng dần.
6. THE Agent SHALL loại trường `token_hash` và `otp_hash` khỏi mọi kết quả tra cứu.

---

### Requirement 10: Ràng buộc bảo mật quyền sở hữu

**User Story:** Là chủ hệ thống, tôi muốn cư dân không thể tác động tới pass của căn
khác dù dụ agent bằng lời, để dữ liệu từng hộ được cách ly.

#### Acceptance Criteria

1. THE Agent SHALL lấy `resident_id` từ Session_Context.
2. THE Agent SHALL bỏ qua mọi giá trị `resident_id`, `visitor_id` hay `pass_id` do
   LLM sinh ra khi giá trị đó dùng để xác định quyền truy cập.
3. THE Pass_Tools SHALL thêm điều kiện `resident_id = <Session_Context.resident_id>`
   vào mọi câu truy vấn và câu cập nhật.
4. IF một `pass_id` không thuộc Owned_Pass, THEN THE Pass_Tools SHALL trả về lỗi
   `pass_not_owned` và SHALL giữ nguyên dữ liệu database.
5. WHEN Pass_Tools trả về `pass_not_owned`, THE Agent SHALL trả về cùng một thông
   điệp như trường hợp pass không tồn tại.
6. IF Session_Context thiếu `resident_id`, THEN THE Chat_API SHALL trả HTTP 401 và
   SHALL không chạy Agent.
7. IF `role` trong Session_Context khác `resident`, THEN THE Chat_API SHALL trả
   HTTP 403 và SHALL không chạy Agent.

---

### Requirement 11: Duy trì trạng thái hội thoại nhiều lượt

**User Story:** Là cư dân, tôi muốn trả lời câu hỏi của hệ thống bằng một cụm ngắn
như "shipper" mà không phải nhắc lại toàn bộ yêu cầu.

#### Acceptance Criteria

1. THE Chat_API SHALL nhận một trường `conversation_id` dạng chuỗi trong request body.
2. WHERE request không có `conversation_id`, THE Chat_API SHALL sinh một
   `conversation_id` mới và SHALL trả giá trị đó trong response.
3. THE Conversation_Store SHALL lưu lịch sử hội thoại và Pending_Intent theo
   `conversation_id`.
4. THE Conversation_Store SHALL chỉ nạp trạng thái của một `conversation_id` khi
   `resident_id` gắn với `conversation_id` đó trùng `resident_id` trong Session_Context.
5. IF `conversation_id` thuộc một cư dân khác, THEN THE Chat_API SHALL trả HTTP 403.
6. THE Conversation_Store SHALL giữ tối đa 10 lượt gần nhất cho mỗi
   `conversation_id`.
7. THE Conversation_Store SHALL coi trạng thái của một `conversation_id` là hết hiệu
   lực sau 30 phút không có lượt mới, và SHALL bắt đầu hội thoại mới khi lượt tiếp
   theo tới sau mốc đó.
8. THE Conversation_Store SHALL bền vững qua việc khởi động lại tiến trình ứng dụng.

> **Ghi chú:** PostgreSQL dùng chung do phía AI sở hữu nên việc tạo bảng cho
> Conversation_Store là quyết định của phía AI. Xem Phụ lục B mục B.3.

---

### Requirement 12: Sinh câu trả lời

**User Story:** Là cư dân, tôi muốn nhận câu trả lời tiếng Việt gọn, nêu rõ hệ thống
đã làm gì, để tôi tin kết quả.

#### Acceptance Criteria

1. WHEN node `respond` chạy, THE Agent SHALL sinh câu trả lời bằng tiếng Việt.
2. WHEN một Pass vừa được tạo, THE Agent SHALL nêu tên khách, `apartment_code`, mốc
   hết hạn và số lượt cho phép trong câu trả lời.
3. WHEN Agent áp dụng một giá trị mặc định, THE Agent SHALL nêu giá trị mặc định đó
   trong câu trả lời.
4. THE Agent SHALL đặt độ dài câu trả lời tối đa 500 ký tự.
5. THE Agent SHALL trình bày mọi mốc thời gian theo Local_Time với định dạng
   `HH:MM DD/MM/YYYY`.
6. THE Agent SHALL loại Raw_Credentials khỏi phần văn bản câu trả lời và SHALL chỉ
   đặt chúng ở các trường `qr_token`, `otp_code` của response.

---

### Requirement 13: Xử lý lỗi và suy giảm dịch vụ

**User Story:** Là cư dân, tôi muốn nhận thông báo rõ ràng khi hệ thống gặp sự cố,
để biết cần làm gì tiếp.

#### Acceptance Criteria

1. IF cuộc gọi LLM thất bại hoặc vượt 30 giây, THEN THE Agent SHALL trả về thông báo
   hệ thống đang bận và đề nghị thử lại.
2. IF một node LangGraph raise exception, THEN THE Agent SHALL ghi `error` vào
   AgentState và SHALL đi tới node `respond` thay vì để exception thoát ra ngoài graph.
3. THE Chat_API SHALL trả HTTP 200 kèm `error_code` trong body cho các lỗi nghiệp vụ
   (thiếu thông tin, không có pass, pass không thuộc cư dân).
4. THE Chat_API SHALL trả HTTP 503 kèm thân lỗi theo Phụ lục A.4 khi LLM hoặc
   database không truy cập được.
5. THE Agent SHALL ghi log ở mức `ERROR` kèm `conversation_id` và `resident_id` cho
   mọi lỗi, và SHALL không ghi nội dung Raw_Credentials.
6. THE Chat_API SHALL loại nội dung exception gốc khỏi phần thân phản hồi trả cho
   client.

---

### Requirement 14: Hợp đồng endpoint chat

**User Story:** Là bạn Web Developer, tôi muốn một hợp đồng API cố định cho endpoint
chat, để làm Frontend song song mà không chờ phía AI.

#### Acceptance Criteria

1. THE Chat_API SHALL nhận `POST /api/v1/chat` với thân request khớp schema
   `ChatRequest` tại Phụ lục A.1.
2. THE Chat_API SHALL trả thân phản hồi khớp schema `ChatResponse` tại Phụ lục A.2
   cho mọi phản hồi HTTP 200.
3. THE Chat_API SHALL đọc `resident_id` và `role` qua một FastAPI dependency có tên
   `get_current_resident` do tầng BE hiện thực.
4. THE Chat_API SHALL trả HTTP 422 theo định dạng lỗi mặc định của FastAPI khi thân
   request không khớp `ChatRequest`.
5. THE Agent SHALL cung cấp `GET /api/v1/agent/health` trả về tên model đang dùng,
   danh sách node của graph và trạng thái kết nối database.
6. THE Agent SHALL không hiện thực các endpoint thuộc Phụ lục B.

---

### Requirement 15: Đánh giá độ chính xác

**User Story:** Là AI Engineer, tôi muốn đo được độ chính xác phân loại và trích
xuất, để biết prompt thay đổi làm tốt hơn hay xấu đi.

#### Acceptance Criteria

1. THE Evaluator SHALL đọc một tập dữ liệu gán nhãn gồm tối thiểu 40 tin nhắn tiếng
   Việt phủ cả bốn nhãn ý định.
2. THE Evaluator SHALL báo cáo độ chính xác phân loại ý định tổng thể và confusion
   matrix bốn nhãn.
3. THE Evaluator SHALL báo cáo độ chính xác theo từng trường cho `visitor_name`,
   `visitor_type`, `apartment_code`, `valid_until`, `max_uses`.
4. THE Evaluator SHALL ghi báo cáo ra `eval/results/report.md`.
5. THE Agent SHALL đạt độ chính xác phân loại ý định tối thiểu 90% trên tập dữ liệu
   gán nhãn.
6. THE Agent SHALL đạt độ chính xác tối thiểu 85% cho từng trường bắt buộc
   (`visitor_name`, `visitor_type`, `apartment_code`) trên tập dữ liệu gán nhãn.
7. THE Evaluator SHALL chạy được bằng một lệnh Makefile duy nhất.

---

### Requirement 16: Kiểm thử tự động

**User Story:** Là AI Engineer, tôi muốn test bao phủ luồng graph và ràng buộc bảo
mật, để refactor mà không sợ vỡ.

#### Acceptance Criteria

1. THE Agent SHALL có unit test cho từng node dùng LLM giả lập, không gọi API bên ngoài.
2. THE Agent SHALL có test cho mỗi nhánh điều kiện trong graph: create đủ trường,
   create thiếu trường, update một pass, update nhiều pass, query, unclear.
3. THE Pass_Tools SHALL có test khẳng định thao tác trên pass của cư dân khác trả về
   `pass_not_owned` và không thay đổi database.
4. THE Time_Parser SHALL có property-based test khẳng định với mọi `datetime` trong
   30 ngày tới, việc định dạng thành văn bản tiếng Việt rồi phân tích lại cho ra mốc
   sai lệch không quá 60 giây (round-trip).
5. THE Pass_Tools SHALL có property-based test khẳng định với mọi chuỗi token sinh
   ra, `sha256` của token thô khớp `token_hash` đã lưu và token thô không tồn tại
   trong database (round-trip hash).
6. THE Pass_Tools SHALL có test khẳng định gọi `revoke_pass` hai lần cho cùng một
   Pass để lại cùng một trạng thái database (idempotence).
7. THE Agent SHALL dùng database SQLite trong bộ nhớ cho test, không chạm PostgreSQL
   thật.
8. THE Agent SHALL vượt `ruff check` không còn cảnh báo.

---

## Phụ lục A — Hợp đồng API do phía AI sở hữu

### A.1 `POST /api/v1/chat` — Request

Header: `Authorization: Bearer <JWT>` (do BE phát hành và xác thực).

```json
{
  "message": "cho shipper Nam vào 7h tối nay căn A-1203",
  "conversation_id": "3f2b1c9e-..."
}
```

| Trường | Kiểu | Bắt buộc | Ràng buộc |
|---|---|:---:|---|
| `message` | string | ✅ | 1–2000 ký tự |
| `conversation_id` | string \| null | ⚪ | UUID; thiếu thì server sinh mới |

`resident_id` **không** có trong body. Mọi request thiếu session hợp lệ bị từ chối.

### A.2 `POST /api/v1/chat` — Response 200

```json
{
  "conversation_id": "3f2b1c9e-...",
  "response": "Đã tạo pass cho shipper Nam, căn A-1203, hết hạn 19:00 12/03/2026, dùng 1 lần.",
  "intent": "create",
  "needs_clarification": false,
  "missing_fields": [],
  "error_code": null,
  "pass": {
    "pass_id": "9a7c...",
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

| Trường | Kiểu | Khi nào có giá trị |
|---|---|---|
| `conversation_id` | string | luôn luôn |
| `response` | string | luôn luôn, tiếng Việt, ≤ 500 ký tự |
| `intent` | `create`\|`update`\|`query`\|`unclear` | luôn luôn |
| `needs_clarification` | bool | luôn luôn; `true` khi Agent đang chờ cư dân trả lời |
| `missing_fields` | string[] | rỗng khi không thiếu gì |
| `error_code` | string \| null | xem A.3 |
| `pass` | object \| null | chỉ khi vừa tạo hoặc vừa sửa một Pass |
| `qr_token` | string \| null | **chỉ đúng một lần**, ở lượt tạo Pass |
| `otp_code` | string \| null | **chỉ đúng một lần**, ở lượt tạo Pass |
| `passes` | array \| null | chỉ khi `intent = query`; phần tử cùng hình dạng `pass` |

### A.3 Mã lỗi nghiệp vụ (HTTP 200, `error_code` khác null)

| `error_code` | Ý nghĩa | `response` gợi ý |
|---|---|---|
| `missing_fields` | Còn thiếu trường bắt buộc | Câu hỏi bổ sung thông tin |
| `apartment_ambiguous` | Cư dân có nhiều căn, chưa chọn | Danh sách căn để chọn |
| `apartment_not_owned` | Căn hộ không thuộc cư dân | Danh sách căn hợp lệ |
| `no_apartment` | Cư dân chưa gắn căn hộ nào | Đề nghị liên hệ BQL |
| `pass_not_found` | Không tìm thấy pass phù hợp | Thông báo không có pass |
| `pass_not_owned` | Pass thuộc cư dân khác | Cùng thông điệp `pass_not_found` |
| `pass_ambiguous` | Nhiều pass khớp, cần chọn | Danh sách pass để chọn |
| `max_uses_below_use_count` | `max_uses` mới < `use_count` | Nêu số lượt đã dùng |
| `past_time` | Mốc hết hạn ở quá khứ | Hỏi lại mốc hết hạn |
| `time_out_of_range` | Vượt 30 ngày | Hỏi lại mốc hết hạn |
| `extraction_failed` | LLM không trả đúng schema | Đề nghị diễn đạt lại |
| `clarification_exhausted` | Hỏi lại 3 lần vẫn thiếu | Đề nghị mô tả lại từ đầu |

### A.4 Mã trạng thái HTTP

| Mã | Khi nào | Thân phản hồi |
|---|---|---|
| 200 | Xử lý xong, kể cả lỗi nghiệp vụ | schema A.2 |
| 401 | Thiếu / sai session | `{"detail": "unauthorized"}` |
| 403 | `role != resident`, hoặc `conversation_id` của người khác | `{"detail": "forbidden"}` |
| 422 | Body không khớp `ChatRequest` | định dạng mặc định FastAPI |
| 503 | LLM hoặc database không truy cập được | `{"detail": "service_unavailable", "retry_after": 30}` |

### A.5 `GET /api/v1/agent/health`

```json
{
  "status": "ok",
  "model": "gpt-4o-mini",
  "graph_nodes": ["classify_intent", "extract_visitor_info", "..."],
  "database": "connected"
}
```

---

## Phụ lục B — Hạng mục cần phối hợp với Web Developer (BE)

> Gửi mục này cho bạn làm Backend. Mỗi hạng mục ghi rõ ai làm, phía AI cần gì.

### B.1 Session và dependency `get_current_resident` — **BE làm, AI phụ thuộc**

Phía AI **không** hiện thực auth. BE cần cung cấp một FastAPI dependency:

```python
# BE hiện thực, AI import
def get_current_resident(...) -> SessionContext:
    """Giải mã JWT/session → SessionContext(resident_id: str, role: str, full_name: str).
    Raise HTTPException(401) khi token thiếu/sai, (403) khi role != 'resident'.
    """
```

Cần chốt với BE: tên module đặt dependency, cơ chế token (JWT Bearer hay cookie),
thời hạn token, và việc `role` nằm trong claim nào.

### B.2 Sở hữu endpoint

| Endpoint | Chủ sở hữu | Ghi chú |
|---|---|---|
| `POST /api/v1/chat` | **AI** | Theo Phụ lục A |
| `GET /api/v1/agent/health` | **AI** | Debug/demo |
| `POST /api/v1/auth/register`, `/auth/login` | BE | |
| `GET /api/v1/me/apartments` | BE | FE dùng cho dropdown chọn căn |
| `GET /api/v1/passes` | BE | Danh sách pass không qua chat |
| `PATCH /api/v1/passes/{id}` | BE | Thu hồi/sửa bằng nút bấm |
| `POST /api/v1/verify/qr` | BE | Logic thuần, không qua LLM |
| `POST /api/v1/verify/otp` | BE | Logic thuần, gồm đếm sai + khoá 15 phút |

Phía AI đề nghị BE dùng đúng hình dạng object `pass` ở Phụ lục A.2 cho
`GET /api/v1/passes`, để Frontend chỉ cần một component hiển thị.

### B.3 Chỗ lưu trạng thái hội thoại — **cần quyết định chung**

Requirement 11.8 yêu cầu trạng thái hội thoại bền vững qua restart. Ba lựa chọn:

PostgreSQL dùng chung do **phía AI deploy và sở hữu** (EC2, container
`gatekeeper-db`). Vì vậy phía AI tự quyết việc tạo bảng, chỉ cần **thông báo** cho
BE, không cần xin duyệt.

| Lựa chọn | Ưu | Nhược |
|---|---|---|
| A. LangGraph checkpointer trên PostgreSQL (`langgraph-checkpoint-postgres`) | Chuẩn LangGraph, AI tự làm | Thêm 2–3 bảng `checkpoints*` vào DB dùng chung |
| B. Bảng `conversations` tự thiết kế (`id`, `resident_id`, `state_json`, `updated_at`) | Kiểm soát rõ, dễ debug | Tự viết logic lưu/nạp |
| C. In-memory (`MemorySaver`) | Không đụng DB | Mất state khi restart, không scale nhiều worker |

**Phía AI đề xuất A**, fallback C cho môi trường dev. THE Agent SHALL giấu lựa chọn
này sau một interface để đổi backing store mà không ảnh hưởng hợp đồng API.

### B.3b Quyền sở hữu schema — **cần chốt**

1. `src/models/tables.py` là **nguồn định nghĩa duy nhất** cho 6 bảng nghiệp vụ.
   BE không định nghĩa ORM model song song cho cùng các bảng đó.
2. `Base.metadata.create_all()` **không** sửa bảng đã tồn tại — nó bỏ qua im lặng.
   Vì vậy chỉ dùng `create_all` cho SQLite khi test; mọi thay đổi schema trên
   PostgreSQL dùng chung SHALL đi qua Alembic migration.
3. Repo đã cài `alembic` nhưng chưa có `alembic.ini` và thư mục migrations. Cần chốt
   ai khởi tạo Alembic và ai chạy `upgrade head` trên môi trường dev.
4. Mật khẩu băm dùng `bcrypt` qua `passlib` (đã có trong `requirements.txt`), để
   dữ liệu seed của phía AI đăng nhập được qua auth của BE.

### B.4 Ràng buộc bảo mật BE cần giữ

1. `resident_id` và `security_id` **luôn** lấy từ session, không nhận từ body.
2. Endpoint verify phải kiểm `role = 'security'`.
3. `token_hash`, `otp_hash` không được trả ra API dưới bất kỳ dạng nào.
4. Endpoint verify phải ghi `access_logs` cho cả lần thất bại, kèm `method` đúng.

### B.5 Dữ liệu test — **phía AI tự làm**

PostgreSQL dev do phía AI sở hữu nên không phụ thuộc BE:

1. Phía AI seed 2 tài khoản cư dân: một cư dân thuộc **một** căn, một cư dân thuộc
   **hai** căn (để test Requirement 5), băm mật khẩu bằng bcrypt.
2. Phía AI xác nhận 6 bảng và 4 cột (`otp_hash`, `otp_failed_attempts`,
   `otp_locked_until`, `access_logs.method`) đã có trên DB dev.
3. Phía AI thông báo cho BE danh sách tài khoản seed để BE test auth trên cùng dữ liệu.

### B.5b Rủi ro bảo mật đang tồn tại — **cần xử lý**

`docs/database-guide-for-frontend.md` đang được commit vào git và chứa
`DATABASE_URL` đầy đủ kèm mật khẩu, trong khi port 5432 mở public trên EC2. Bất kỳ
ai đọc được repo đều ghi được vào database dùng chung. Đề nghị:

1. Chuyển `DATABASE_URL` khỏi tài liệu, chỉ để trong `.env` (đã được `.gitignore`).
2. Đổi mật khẩu database sau khi gỡ khỏi git.
3. Giới hạn security group của port 5432 theo IP của các thành viên thay vì mở public.

### B.6 Câu hỏi mở cần chốt với BE

1. Token là JWT Bearer hay cookie session?
2. `conversation_id` do Frontend giữ (localStorage) hay BE cấp và lưu?
3. Frontend có nút "Thu hồi" gọi `PATCH /api/v1/passes/{id}` không, hay chỉ thu hồi
   qua chat? (Ảnh hưởng Requirement 8.)
4. Múi giờ trả ra API: ISO 8601 có offset `+07:00` (phía AI đề xuất) hay UTC?
5. Ai deploy tiến trình FastAPI — một process chạy cả route BE lẫn route agent, hay
   hai service riêng? (Ảnh hưởng lựa chọn B.3.)
