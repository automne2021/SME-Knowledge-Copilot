# AI duyệt trước gói câu hỏi v2 (không phải human review)

> **Người duyệt:** `ai-claude-opus-5.5` (Claude, ngày 23/11/2026). Đây **không** phải phiếu của người: không thay `reviewer-a.csv`, `reviewer-b.csv` hay `human_review.csv`.
> **Mục đích:** giảm việc cho hai người duyệt. Người chỉ xem các câu bị đánh dấu và một mẫu ngẫu nhiên, thay vì đọc cả 72 câu.
> **Kết quả từng câu:** [ai-prereview.csv](ai-prereview.csv).

## Đã kiểm gì

- **Đáp án khớp nguồn:** đối chiếu từng đáp án với đoạn gold, gồm số liệu, mốc biên (đúng 10/20/50/200 triệu, đúng 2%, đúng 4 giờ), ngày hiệu lực và văn bản thay thế.
- **Phép tính:** q007 (trần phạt 10%), q016 (300.000 đ), q067 (15 ngày).
- **Câu không trả lời được:** parse toàn bộ 12 tài liệu có text bằng parser backend và tìm từ khóa cho 8 câu. Không có thông tin về gửi xe, thưởng Tết, Wi-Fi, tài khoản ngân hàng, doanh thu, mức lương bằng tiền hay hoa hồng. Ý "chỉ áp dụng trong nước" của q043 có căn cứ ở Điều 1 D03.
- **Bảng D03:** gold chỉ có dòng dữ liệu, nhưng parser gắn dòng tiêu đề vào `context_ids`, nên chunk truy xuất vẫn có tên cột.
- **Câu có trùng hoặc kém tự nhiên không:** câu hỏi có nhắc mã tài liệu nội bộ (D04, D10, D12) hay không; câu nối tiếp có thật sự cần lịch sử hội thoại hay không.

**Không kiểm:** retrieval hay chunk ID (đó là việc của test tooling), và hai trang ảnh D13/D14 (không đọc ảnh; đáp án scan chỉ được đối chiếu với fact registry).

## Kết quả

- **0 lỗi dữ kiện:** không câu nào có đáp án sai so với nguồn.
- **6 câu cần người quyết** (`needs_human`):

| Câu | Vấn đề | Đề xuất |
|---|---|---|
| v2q020 | Gần trùng v2q072 (cùng mốc đúng 2%, cùng test2) | Đổi thành câu tra mã biểu mẫu (có bản viết lại) |
| v2q025 | Cùng v2q033 và v2q034, ba câu dev2 hỏi 12 hay 14 ngày phép | Cân nhắc giữ hai câu |
| v2q026 | Gần trùng v2q035 (cùng F-HR-04, cùng test2) | Bỏ một câu hoặc đổi trọng tâm |
| v2q029 | Ghép hai fact không liên quan | Nối bằng một tình huống (có bản viết lại, gold giữ nguyên) |
| v2q031 | Nhắc "theo D12", ghép gượng | Bản viết lại tự nhiên |
| v2q071 | Câu nối tiếp nhưng không cần lịch sử để hiểu | Đổi history hoặc câu hỏi (sẽ đổi gold) |

- **24 câu có bản viết lại đề xuất** (cột `suggested_rewrite`), vượt mức tối thiểu 22/72. Gold giữ nguyên với mọi bản viết lại, trừ v2q071 chưa có bản viết lại. Đây chỉ là gợi ý: người duyệt chấp nhận, sửa hoặc bỏ rồi mới ghi vào `rewritten_question` trong phiếu của mình.

## Quyết định cần người dùng

- **D1. Cách chấm slice scan (v2q057–v2q064).** D13 và D14 là PDF ảnh, pipeline hiện trả `needs_ocr` nên hệ thống không thể trả lời. Hai lựa chọn:
  - **(a)** Loại khỏi điểm hồi quy cho tới khi có OCR (roadmap 08), và báo riêng số câu được từ chối đúng cách.
  - **(b)** Chấm ngay với kỳ vọng "không đủ bằng chứng".

  Đề xuất **(a)**, vì nhãn `grounded` là đích đúng cho sau này.
- **D2. Cách ghi trong báo cáo và README:** "Gói v2 do AI (Codex) soạn, AI (Claude) duyệt trước, người kiểm tra các câu bị đánh dấu và mẫu ngẫu nhiên." Không ghi "hai người duyệt độc lập toàn bộ".

## Việc của hai người duyệt

Mỗi người làm độc lập, khoảng 30–45 phút:

1. **Đọc 6 câu `needs_human`** và ghi quyết định vào phiếu cá nhân.
2. **Kiểm 10 câu mẫu ngẫu nhiên** trong số câu AI cho là ổn (cột `human_sample = yes`, seed 20261123): v2q006, v2q022, v2q024, v2q028, v2q040, v2q041, v2q058, v2q060, v2q063, v2q069. Nếu thấy lỗi ở mẫu, ghi lại: đó là bằng chứng lần duyệt AI bỏ sót, và nên mở rộng mẫu.
3. **Chọn bản viết lại:** chấp nhận hoặc sửa ít nhất 22 bản viết lại.
4. **Thống nhất kết luận** vào `human_review.csv`, chỉ cho các câu hai người thực sự xem. Các câu còn lại ghi rõ là "theo AI duyệt trước".

**Lưu ý tooling:** validator hiện yêu cầu hai mã người duyệt cho mọi câu. Cách làm này cần 01-T4 nhận thêm nguồn duyệt "AI duyệt trước" (contract sửa có xác nhận). Không sửa trong đợt này.

## Kết quả duyệt (03/12/2026)

- **Phiếu:** `reviewer-a.csv` (`nhan`), `reviewer-b.csv` (`vy`), `human_review.csv` (annotator `vy`, reviewer `nhan`). Cả 72 câu `approved`. Hai phiếu cá nhân có nội dung giống nhau, nên **không** coi là duyệt độc lập.
- **6 câu `needs_human`:** người duyệt quyết **giữ** cả 6.
- **Câu viết lại:** chấp nhận cả **24** gợi ý của AI. Đã chép vào `rewritten_question` của hai phiếu, ghi chú "chấp nhận gợi ý viết lại của AI (ai-prereview)".
- **D1:** loại 8 câu scan (v2q057–v2q064) khỏi điểm hồi quy chính cho tới khi có OCR (roadmap 08). Báo riêng số câu được từ chối đúng cách.
- **D2:** cách ghi trong báo cáo, README và CV: *"AI-drafted, source-verified questions with human review of flagged items and a random audit sample."* Không ghi là hai người duyệt độc lập; con số duyệt độc lập chỉ thuộc held-out v1.

**Ghi chú cho 01-T4:**
- `python -m eval.build_questions_v2 --verify` sẽ báo `Artifact differs: human_review.csv` sau khi phiếu đã điền. Đây là điều dự kiến: verify chỉ kiểm gói draft gốc. T4 cần đọc phiếu, áp dụng `rewritten_question` và publish thành snapshot mới.
- **v2q020:** bản viết lại ("Kiểm kê lệch 3% thì phải lập biểu mẫu nào?") đổi trọng tâm câu hỏi, nên `expected_answer` phải đổi thành "BM-KHO-07"; gold evidence giữ nguyên. 23 câu viết lại còn lại giữ nguyên đáp án.
- Validator cần chấp nhận nguồn duyệt này (AI duyệt trước + người ký duyệt) thay vì yêu cầu hai phiếu độc lập. Sửa contract trong T4 sau khi người dùng xác nhận.
