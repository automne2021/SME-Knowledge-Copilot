# 01-T4: Publish snapshot reviewed-v2 (03/12/2026)

**Nhánh:** `feat/01-eval-v2` (chưa push). **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 03/12.
**Không gọi model, không đụng DB development.** Chỉ đọc gói draft, ghi snapshot mới và chạy test.

## Đã làm

- **Publisher mới `eval/publish_questions_v2.py`.** Không dùng `publish_reviewed.py` của v1, vì publisher v1 bắt buộc hai người duyệt độc lập cho mọi câu.
  - **Kiểm gói draft:** mọi artifact sinh tự động phải khớp hash trong `corpus_manifest.json` của draft. Ba phiếu duyệt được miễn kiểm hash vì người đã sửa.
  - **Kiểm phiếu duyệt:**
    - `human_review.csv` có đủ 72 dòng, đúng thứ tự và split, tất cả `approved`, `annotator` khác `reviewer`.
    - Mỗi phiếu cá nhân dùng một mã người duyệt, hai phiếu dùng hai mã khác nhau.
    - Hai phiếu không được ghi bản viết lại khác nhau cho cùng một câu.
    - Có ít nhất 22 câu viết lại.
  - **Áp dụng câu viết lại:** `question` nhận bản viết lại, bản cũ giữ ở `draft_question`.
  - **Sửa đáp án:** áp dụng `answer_overrides.json`, chỉ cho câu đã có bản viết lại và phải có lý do. Bản cũ giữ ở `draft_expected_answer`.
  - Chạy lại `validate_questions` trên bộ câu đã duyệt. Gold evidence giữ nguyên.
  - **Manifest:**
    - `label_status: human_signoff_ai_prereviewed`, kèm `review_basis` là câu D2.
    - Danh sách câu viết lại và câu sửa đáp án.
    - `excluded_from_primary_score.scan` gồm 8 câu, lý do `pending_ocr` (D1).
    - Hash của mọi artifact.
  - **Bất biến:** ghi vào thư mục staging rồi đổi tên. Chạy lại chỉ xác nhận snapshot cũ khớp; nếu snapshot hoặc phiếu khác đi thì từ chối và yêu cầu dùng version mới.
- **`answer_overrides.json`:** đổi đáp án v2q020 thành "Lập biên bản BM-KHO-07, vì chênh lệch 3% vượt ngưỡng trên 2%". Đây là hệ quả của câu viết lại người duyệt đã chấp nhận ("Kiểm kê lệch 3% thì phải lập biểu mẫu nào?").
- **Builder:** `--verify` không so nội dung ba phiếu duyệt, chỉ yêu cầu chúng tồn tại.
  - Khi build lại (không phải verify), builder vẫn từ chối nếu phiếu khác bản xuất, nên không bao giờ ghi đè phiếu người đã sửa.
  - Test `test_checked_in_packet_reproduces_from_seed` đổi theo, các artifact khác vẫn phải khớp từng byte.
- **Snapshot `eval/snapshots/reviewed-v2/`:** 5,4 MB, gồm 14 tài liệu, câu hỏi đã duyệt, mapping, source blocks, provenance, ba phiếu và bản AI duyệt trước.
  - `published_at`: 2026-12-03T04:15:27Z.
  - SHA-256 của `corpus_manifest.json`: `6d2c136c…0b2c75`.
  - SHA-256 của `questions.jsonl`: `6857b6ab…5353f6`.

## Kết quả

| | Số câu |
|---|---:|
| Tổng | 72 (dev2 29, test2 43) |
| Câu được viết lại | 24 |
| Câu sửa đáp án | 1 (v2q020) |
| Loại khỏi điểm chính (scan, chờ OCR) | 8 (v2q057–v2q064) |
| Tính vào điểm chính | 64 |

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| Publisher và gói draft (`test_publish_questions_v2.py`, `test_questions_v2.py`) | **35/35** đạt |
| Toàn bộ eval (`pytest eval/tests`, PostgreSQL/Qdrant thật, inference giả) | **478/478** đạt, 224 s, 1 cảnh báo Starlette có sẵn |
| `python -m eval.build_questions_v2 --verify` | Đạt |
| Ruff check và format (cấu hình `backend/pyproject.toml`) trên 4 file đã sửa | Sạch |

**Test mới, trường hợp thành công:**
- Publish ra thư mục tạm, kiểm 24 câu viết lại, đáp án q020, 8 câu scan bị loại, gold giữ nguyên, draft không bị sửa.
- Publish lại cho đúng snapshot cũ.
- Snapshot trong repo khớp gói draft trong repo.

**Test mới, trường hợp thất bại:**
- Còn dòng `pending`.
- `annotator` trùng `reviewer` (không phân biệt hoa thường), hoặc thiếu `reviewer`.
- Hai phiếu cùng một mã người duyệt.
- Hai phiếu ghi bản viết lại khác nhau.
- Dưới 22 câu viết lại.
- Sửa đáp án cho câu chưa có bản viết lại.
- File draft bị sửa.
- Snapshot bị sửa, hoặc phiếu đổi sau khi đã publish.
- Output nằm trong thư mục draft.

Backend và frontend không đổi nên không chạy lại. Để chạy test eval, tôi bật lại container db/qdrant bằng `docker compose up -d --wait db qdrant`.

## Giới hạn

- **Không phải duyệt độc lập.** Hai phiếu cá nhân có nội dung giống nhau. Snapshot ghi đúng nguồn gốc: AI soạn, AI duyệt trước, người ký duyệt. Con số "hai người chấm độc lập" chỉ thuộc held-out v1.
- **`mapping.json` mang hash của câu hỏi draft.** Mapping chỉ nối gold span với chunk; câu viết lại không đổi gold, nên mapping vẫn đúng. Manifest ghi `draft_questions_sha256` để nối hai bản.
- **8 câu scan:** gold là trích seed của tác giả, chưa phải OCR. Khi làm roadmap 08, cần remap gold và publish version mới.
- Chưa chạy hệ thống trên v2. Việc đó là 01-T5 (runner hồi quy).

**Tiến độ roadmap:** tính năng 01 đạt 6/7; M2 khoảng 60%; tổng khoảng 19%.
