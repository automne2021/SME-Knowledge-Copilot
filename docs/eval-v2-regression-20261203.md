# 01-T5: Runner hồi quy và baseline dense trên dev2 (03/12/2026)

**Nhánh:** `feat/01-eval-v2` (chưa push). **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 03/12.
**Không gọi LLM, chi phí model 0 USD.** Chạy trên DB `copilot_test` và một collection Qdrant tạm; cả hai đã được dọn sau khi chạy.

## Đã làm

- **`eval/regression.py`:**
  - Kiểm hash snapshot `reviewed-v2`.
  - Chọn câu theo split và loại các câu trong `excluded_from_primary_score` (8 câu scan, 4 trong số đó thuộc dev2). Report liệt kê các câu bị loại.
  - Chuyển `mapping.json` v2 sang định dạng mà `retrieval_gold` đang đọc, để dùng lại bộ kiểm tra gold không lệch với dữ liệu đã ingest và cách chấm phủ ≥80% span.
  - Ingest 12 tài liệu có text qua API upload thật cùng worker; bỏ qua D13/D14 (`needs_ocr`) và ghi lý do vào report.
  - Gọi `POST /api/v1/search` thật (dense, top-10).
  - Metric tổng và theo slice: Recall@1, Recall@5, MRR@5, nDCG@5, Hit@5, p50/p95 latency, kèm mẫu số. Câu lỗi kỹ thuật bị tính 0 điểm, không bị bỏ khỏi mẫu số.
  - Dọn workspace, user, token, document, chunk, job, collection và thư mục lưu file, kể cả khi chạy lỗi.
  - Chỉ cho chạy `dev2`. Chạy `test2` cần một đợt xác nhận riêng.
- **`eval/compare.py`:**
  - In bảng chênh lệch metric theo slice, liệt kê câu tốt lên và câu kém đi (xét Recall@5 trước, hòa thì xét MRR@5).
  - Từ chối so sánh khi hai report khác dataset, khác split, khác tập câu, hoặc report không ở trạng thái `completed`.
- **Config `eval/configs/dense-e5-v2.json`:** chép từ `dense.json` (E5-small, chunk 350/50, candidate 20, không có ngưỡng score), đổi split thành `dev2`.
  - `index_version` khớp runtime: `9851b494…`.
  - Cấu hình hệ thống không đổi.
- **Không sửa `run_retrieval_eval.py`** (runner v1 đã đóng băng). Phần setup và dọn dẹp lặp lại có chủ đích, lý do ghi ở K-126.

## Baseline dense E5-small trên dev2

Report: [`eval/reports/regression_dense-e5-small-source-v1-350-o50-v2_20261203T045656Z_94e3d5c5/`](../eval/reports/regression_dense-e5-small-source-v1-350-o50-v2_20261203T045656Z_94e3d5c5/summary.md).

- 25 câu được chấm, trong đó 22 có đáp án và 3 không trả lời được. 4 câu scan bị loại khỏi điểm.
- Ingest 12 tài liệu mất 62,5 s; cả lần chạy mất 70,1 s, gồm nạp model E5 trên CPU.

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0,561 | 0,841 | 0,811 | 0,785 | 0,909 | 98,1 | 156,0 |
| conflict | 3 | 3 | 0,500 | 0,833 | 1,000 | 0,844 | 1 | 110,4 | 118,1 |
| follow_up | 5 | 5 | 0,800 | 1,000 | 0,900 | 0,971 | 1 | 101,7 | 166,4 |
| identifier | 1 | 1 | 1,000 | 1,000 | 1,000 | 1,000 | 1 | 90,6 | 90,6 |
| multi_doc | 4 | 4 | 0,375 | 0,750 | 0,875 | 0,675 | 1 | 111,3 | 131,2 |
| no_diacritics | 6 | 6 | 0,500 | 0,667 | 0,583 | 0,605 | 0,667 | 95,9 | 99,4 |
| table | 2 | 2 | 0,167 | 1,000 | 0,667 | 0,772 | 1 | 107,5 | 140,6 |
| text | 1 | 1 | 1,000 | 1,000 | 1,000 | 1,000 | 1 | 77,0 | 77,0 |
| unanswerable | 3 | 0 | — | — | — | — | — | 100,2 | 156,0 |

**Đọc số:**
- **Câu không dấu là điểm yếu rõ nhất.** v2q054 ("Thu Bay tong dai…") và v2q055 ("Goi Tieu chuan…") không có gold nào trong top-5, vì embedding dense E5 khớp kém khi câu hỏi thiếu dấu còn tài liệu có dấu. Đây là mục tiêu trực tiếp của hybrid search (tính năng 02).
- **Câu nhiều tài liệu và câu xung đột** chỉ tìm được một trong hai nguồn ở v2q029, v2q031 và v2q034 (Recall@5 = 0,5). Câu trả lời lúc đó có thể thiếu vế, ví dụ không thấy văn bản sửa đổi.
- **Câu không trả lời được:** 3/3 câu đều có kết quả trả về, vì hệ thống chưa có ngưỡng score. Từ chối trả lời là việc của tầng sinh câu trả lời, nên retrieval không đo được điểm này.
- **Câu nối tiếp** chỉ gửi câu hỏi cuối mà vẫn đạt R@5 = 1. Lý do là câu hỏi v2 vẫn mang đủ từ khóa, nên chưa đo được giá trị của việc viết lại câu hỏi (roadmap 06).
- **Mẫu số nhỏ:** text, identifier và table chỉ có 1–2 câu ở dev2. Không nên kết luận theo các slice này; số chính là cột Tổng.

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| Unit test (`test_regression.py`) | **12/12** đạt |
| Test PostgreSQL/Qdrant thật với embedder giả (`test_regression_sql.py`, 2 tài liệu, 7 câu) | **1/1** đạt; kiểm cả việc dọn DB, collection và thư mục lưu file |
| Toàn bộ eval (`pytest eval/tests`, PostgreSQL/Qdrant thật, inference giả) | **491/491** đạt, 277 s, 1 cảnh báo Starlette có sẵn |
| Ruff check và format (cấu hình `backend/pyproject.toml`) | Sạch |

**Test mới, trường hợp thành công:**
- Chọn câu dev2 và loại câu scan.
- Chuyển mapping v2 trên snapshot thật.
- nDCG khớp ví dụ tính tay.
- Gom metric theo slice với mẫu số và latency.
- `compare` liệt kê đúng câu tốt lên và kém đi.

**Test mới, trường hợp thất bại:**
- Gold scan không được chấm.
- Snapshot bị sửa.
- Câu nằm ngoài split.
- Lỗi kỹ thuật tính 0 điểm, không bị bỏ.
- `compare` từ chối khi khác dataset, split hoặc tập câu, hoặc khi report chạy lỗi.

## Giới hạn

- **Baseline chạy trên code chưa commit.** Report ghi commit `c4f14f6` kèm `working_tree_dirty: true`, vì runner được commit cùng report trong đợt này. Muốn có mốc sạch thì chạy lại sau commit; cấu hình retrieval không đổi nên số dự kiến giống hệt.
- **Chỉ đo retrieval.** Chưa đo câu trả lời, trích dẫn hay khả năng từ chối trên v2. Theo roadmap, việc đó chỉ chạy trên `test2` khi một tính năng chốt cấu hình, trong một đợt có ngân sách riêng.
- **Câu nối tiếp chưa dùng lịch sử hội thoại.**
- **Lúc test SQL fail lần đầu (embedder giả thiếu `encode_query`),** DB và collection vẫn được dọn sạch. Tuy vậy còn sót 2 thư mục lưu file rỗng: `backend/.cache/regression/02db4616` và `92c1c91f`. Trong đó không có file nào. Runner hiện đã tự xóa thư mục rỗng.

**Tiến độ roadmap:** tính năng 01 đạt 7/7; M2 khoảng 64%; tổng khoảng 21%.
