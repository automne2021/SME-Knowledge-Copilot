# Đợt A: Runner chấm câu trả lời trên eval v2, dense và hybrid (03/12/2026)

**Nhánh:** `feat/02-answering-eval`, tạo từ `main` `aecf2a4`, chưa push. **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 03/12 cho đợt A.

**Không gọi Gemini trong đợt này.** Mọi test dùng provider giả có nhãn. Backend và frontend không đổi.

## Vì sao cần runner mới

Runner held-out của M1 (`eval/final_runner.py`, `final_eval.py`) gắn cứng vào bộ v1:
- Đúng 30 câu, split `test`.
- Yêu cầu nhãn `human_reviewed`, nên không nhận bộ v2 có nhãn `human_signoff_ai_prereviewed`.
- Layout manifest khác.
- Chỉ cho mode dense (`runtime_capture.py`).

Sửa runner đó sẽ đụng tới công cụ đã tạo ra số liệu M1, nên tôi viết runner riêng (cùng lý do với K-126).

## Đã làm

### `eval/answering_v2.py`

**`plan`:**
- Không gọi model, không đụng DB.
- In danh sách câu được chấm, câu bị loại (scan chờ OCR), trần số lần gọi, pacing, ước tính thời gian và `plan_sha256`.

**`run`:**
- **Kiểm phê duyệt trước khi tạo bất cứ thứ gì.** Cần file approval có:
  - `plan_sha256` khớp plan;
  - `free_tier_confirmed` và `quota_confirmed` đều `true`;
  - `budget_usd` bằng 0;
  - `approved_by`.
- **Ingest** corpus v2 vào `copilot_test` và một collection tạm. Collection có index BM25 khi config chọn hybrid, với `rrf_k` và `candidate_k` lấy từ config retrieval đã chốt.
- **Gọi API chat thật:** mỗi câu một session, chỉ gửi câu hỏi cuối, có `retrieval_mode`.
- **Ledger một lần:** mọi lệnh Gemini đi qua `GuardedProvider` và `RequestLedger` của M1.
  - Lệnh được ghi trước khi gửi; hết trần thì dừng và không hoàn lại.
  - Trần mỗi câu: 2 lần sinh câu trả lời, 7 lần đếm token.
- **Pacing:** dùng lại `native_pacing` của M1 (12 request mỗi 61 s, cách nhau ít nhất 5,1 s).
- **Dừng ở lỗi đầu tiên** để không đốt quota. (Từ 07/12: lỗi quá tải được thử lại 1 lần, K-134; trần mỗi câu thành 3/8.) Các câu chưa hỏi được liệt kê trong `not_asked`, không chấm. Run như vậy bị `compare` từ chối.
- **Dọn dẹp:** chat sessions, runs, messages, citations, tài liệu, user, workspace, collection và file. Sau đó trả lại cấu hình toàn cục.

**Chấm tự động** (lỗi kỹ thuật tính 0, không bỏ khỏi mẫu số):

| Chỉ số | Ý nghĩa |
|---|---|
| `status_match` | `answer_status` khớp `expected_answer_status` |
| `correct_abstention` | Từ chối đúng ở câu không có đáp án |
| `false_abstention` | Từ chối nhầm ở câu có đáp án |
| `citations_valid` | Mọi citation trỏ tới chunk thuộc corpus đang active |
| `citation_recall` | Tỉ lệ nhóm gold evidence được citation phủ (cùng bộ chấm span của retrieval) |
| `citation_hit` | Có phủ ít nhất một nhóm gold |

**Chưa có điểm đúng/sai nội dung câu trả lời.** Phần đó cần người chấm.

**`compare`:**
- So sánh hai run theo slice. Từ chối nếu khác dataset, split, prompt hoặc model.
- Xuất **phiếu chấm CSV** chỉ gồm các câu mà hai mode khác nhau về trạng thái trả lời hoặc độ phủ citation. Phiếu ghi một lần, không ghi đè. Cột: câu hỏi, đáp án mong đợi, hai câu trả lời, `base_correct`, `candidate_correct`, `reviewer`, `notes`.

### Config
- `eval/configs/answering-v2-dense.json` trỏ tới `dense-e5-v2.json`.
- `eval/configs/answering-v2-hybrid.json` trỏ tới `hybrid-e5-bm25-rrf60-c10-v2.json`.
- Cả hai dùng model `gemini-3.5-flash-lite` và prompt `rag-v1-claims`.

## Ước tính cho đợt B (từ `plan`)

| Split | Câu được chấm | Trần mỗi mode (sinh câu trả lời / đếm token) | Dự kiến mỗi mode | Thời gian mỗi mode |
|---|---:|---|---:|---:|
| test2 | 39 (bỏ 4 câu scan) | 78 / 273 | khoảng 312 request | khoảng 26 phút |
| dev2 | 25 (bỏ 4 câu scan) | 50 / 175 | khoảng 200 request | khoảng 17 phút |

Theo hạn mức người dùng ghi ở M1 (500 request mỗi ngày), chạy cả hai mode trên test2 có thể vượt nếu lệnh đếm token cũng bị tính. Vì vậy đề xuất **mỗi mode chạy một ngày**.

## Test

**`eval/tests/test_answering_v2.py` (13 test):**
- Plan đếm đúng 39 và 25 câu, đúng trần.
- Approval sai hash, thiếu xác nhận, ngân sách khác 0 hoặc thiếu người duyệt đều bị từ chối (5 trường hợp).
- Chấm điểm:
  - Câu trả lời đủ căn cứ có citation phủ gold.
  - Citation lệch gold, citation lạ, từ chối nhầm, lỗi kỹ thuật tính 0.
  - Từ chối đúng và sai ở câu không có đáp án.
- `compare` chỉ đưa câu khác nhau vào phiếu; phiếu không ghi đè; từ chối khi khác split.
- **PostgreSQL và Qdrant thật, embedder và provider giả:**
  - Run hybrid: mọi lệnh gọi provider có trong ledger, dọn sạch, cấu hình được trả lại.
  - Provider lỗi: run dừng ngay câu đầu, câu đó không bị coi là "thiếu căn cứ".
  - Approval sai split: bị chặn trước khi tạo file.

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| `pytest eval/tests/test_answering_v2.py` | 13/13 đạt |
| Eval full (`pytest eval/tests`, PostgreSQL và Qdrant thật) | **517/517** đạt, 259 s (lần chạy đầu 516 đạt, 1 lỗi; xem dưới) |
| Ruff check và format (file mới) | Sạch |

**Sửa test chập chờn có từ 02-T4:**
- `test_regression_sql.py::test_hybrid_regression_builds_keyword_index_and_reports_mode` từng khẳng định hit@5 cho hybrid khi dùng embedder giả. Embedder giả trả cùng một vector cho mọi chunk, nên hạng dense phụ thuộc chunk ID ngẫu nhiên, và RRF có lúc đẩy chunk đúng ra khỏi top-5.
- Test giờ chỉ kiểm phần nối dây: chỉ dùng D11, mọi câu đều completed và có hit. Chất lượng xếp hạng hybrid đã có test tất định trong `backend/tests/test_lexical.py`.
- Chạy riêng 3 lần đều đạt.

## Giới hạn

- **Điểm tự động không chấm nội dung.** Đúng/sai cần người chấm theo phiếu.
- **Câu nối tiếp chỉ gửi câu hỏi cuối,** vì search chưa nhận lịch sử (roadmap 06), giống runner hồi quy.
- ~~Harness ingest và dọn dẹp có ba bản sao~~ (regression, spike, answering). **Đã gom 04/12** vào `eval/harness.py` ([report](eval-harness-refactor-20261204.md), K-133).
- **Approval là lời xác nhận của người dùng, không phải giới hạn chi phí phía Google.** Pacing không kiểm soát được các client khác dùng chung project.

## Đợt B (cần xác nhận riêng)

**Cập nhật 04/12:** run dense đầu tiên dừng ở câu 21/39 vì Gemini 503 overloaded; người dùng chọn hoãn phần so sánh. Xem [report đợt B](answering-v2-dense-partial-20261204.md) và K-132. Các bước dưới đây vẫn đúng khi quay lại.

1. Bạn kiểm tra quota trong ngày, rồi tạo file approval từ `plan_sha256`. Tôi chuẩn bị sẵn mẫu.
2. Ngày 1: `run` dense trên test2. Ngày 2: `run` hybrid trên test2.
3. `compare` để lấy phiếu; Nhân và Vy chấm các câu khác nhau.
4. Viết report và quyết định có đổi mặc định hay không.
