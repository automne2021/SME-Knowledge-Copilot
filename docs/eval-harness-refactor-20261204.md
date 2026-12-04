# Gom harness của các runner eval v2 (04/12/2026)

**Nhánh:** `refactor/eval-harness`, tạo từ `main` `75dc82e`, chưa push. **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 04/12.

**Không gọi Gemini, không đổi backend hay frontend.** Chỉ đổi code trong `eval/`.

## Vì sao làm

Ba runner viết trong roadmap 01–02 (`regression.py`, `lexical_spike.py`, `answering_v2.py`) cùng chép một đoạn harness khoảng 150 dòng:
- đổi rồi trả lại cấu hình toàn cục;
- tạo engine trên DB test đã xác minh;
- kiểm tra không có job ingest khác đang chạy;
- tạo collection tạm, workspace, user, app;
- upload và chạy worker;
- dọn dẹp DB, Qdrant và file.

Sửa một chỗ phải sửa ba chỗ. Chỗ dễ sai nhất lại là phần dọn dẹp, phần bảo vệ DB test.

## Đã làm

### `eval/harness.py` (mới)

| Thành phần | Việc |
|---|---|
| `select_corpus` | Chọn tài liệu cần ingest theo câu được chấm, giữ thứ tự manifest |
| `overridden_settings` | Context manager đổi cấu hình toàn cục và **luôn** trả lại, kể cả khi lỗi |
| `open_test_engine` | Engine chỉ trên `TEST_DATABASE_URL` sau khi xác minh khác DB dev |
| `git_state`, `dataset_label` | Thông tin commit và đường dẫn dataset cho manifest |
| `SyntheticWorkspace` | Context manager tạo workspace, user theo role, app, worker, collection; có `login`, `ingest`, `on_cleanup`; khi thoát luôn dọn chat, tài liệu, user, workspace, collection và file, rồi mới ghi `cleanup_completed` |

### Ba runner

- Mỗi runner chỉ còn phần riêng của nó:
  - **regression:** hỏi `/search`.
  - **answering:** ledger, pacing, chat. Hàm `ask` tách riêng một câu hỏi.
  - **spike:** hai index lexical tạm, đăng ký dọn qua `on_cleanup`.
- Số dòng: 2.094 → 1.604 (bớt 490 dòng). `harness.py` có 354 dòng, phần lớn là docstring và logic dọn dẹp chặt hơn.
- **Không đụng các runner M1** (`final_runner.py`, `run_answering_eval.py`, `ingestion_smoke.py`…). Chúng đã tạo ra số liệu M1 nên giữ nguyên (cùng lý do K-126).

## Hành vi

**Giữ nguyên:**
- Tên file đầu ra, các trường manifest, trạng thái run.
- Thứ tự kiểm tra: approval của answering vẫn được kiểm **trước khi** tạo thư mục hay ledger.
- Thứ tự dọn dẹp: gỡ publish tài liệu trước, rồi xóa job, chunk, revision, tài liệu, user, workspace.

**Thay đổi có chủ đích (đều theo hướng an toàn hơn):**
1. **Cấu hình được trả lại cả khi lỗi sớm.** Trước đây, nếu `runtime_factory` hoặc kiểm tra config frozen ném lỗi sau khi đã đổi cấu hình, cấu hình toàn cục không được trả lại. Bây giờ `overridden_settings` luôn trả lại.
2. **Hook dọn dẹp lỗi không còn bỏ dở phần dọn chung.** Trước đây, nếu spike không xóa được index lexical tạm, toàn bộ phần dọn DB, Qdrant và file bị bỏ qua. Bây giờ phần dọn chung vẫn chạy, rồi mới ném lỗi đầu tiên. `cleanup_completed` vẫn là `false` để report không nói sai.
3. **Regression và spike dọn thêm các bảng chat.** Vô hại vì workspace của chúng không có chat; nhờ vậy chỉ cần một bộ dọn dẹp.
4. Thông báo lỗi khi có job ingest khác giờ chung một câu: "Run in isolation; unrelated active jobs exist".

## Kiểm chứng

**So hình dạng đầu ra trước và sau** (script trong scratchpad, không commit):
- Chạy 5 lần với embedder và provider giả: regression dense, regression hybrid, spike, answering dense, answering hybrid.
- So danh sách file, khóa và giá trị manifest, khóa từng dòng kết quả, cấu hình toàn cục sau run.
- Bỏ qua giá trị các trường vốn dao động giữa hai lần chạy *trước* refactor: điểm xếp hạng (vì embedder giả xếp theo chunk ID ngẫu nhiên), thời gian, kích thước index, ID.
- **Kết quả: 0 khác biệt.**

**Test mới `eval/tests/test_harness.py`** (5 test; 3 test chạy trên PostgreSQL và Qdrant thật):
- `overridden_settings` trả lại giá trị khi có lỗi.
- `select_corpus` giữ thứ tự và thu hẹp mapping.
- Thân run ném lỗi sau khi ingest: số dòng các bảng về như cũ, collection và thư mục tạm bị xóa, `cleanup_completed` là `true`.
- Có job ingest đang chờ: workspace thứ hai bị từ chối nhưng vẫn tự dọn collection của nó.
- Hook dọn dẹp lỗi: hook sau vẫn chạy, dữ liệu chung vẫn bị xóa, `cleanup_completed` là `false`.

| Kiểm tra | Kết quả |
|---|---|
| `pytest eval/tests/test_harness.py` | 5/5 đạt |
| Eval full (`pytest eval/tests`, PostgreSQL và Qdrant thật) | **522/522** đạt, 310 s (lần chạy thứ hai; xem dưới) |
| Ruff check và format (cấu hình `backend/`) | Sạch |

Test SQL hiện có của ba runner không phải sửa assertion nào.

**Lần chạy eval full đầu tiên: 521/522, mất 93 phút** (bình thường khoảng 5 phút):
- Test thất bại là `test_corpus_v2.py::test_production_parser_length_and_real_chunks[D12-5000-6000]`. Test này chạy parser và chunker production trên D12, không dùng harness, không thuộc file nào bị sửa.
- Chạy lại riêng: 12/12 đạt, khoảng 3 s mỗi trường hợp. Chạy lại cả bộ: 522/522.
- Nguyên nhân khả dĩ: máy bị chậm hoặc ngủ giữa lần chạy (cả bộ chậm khoảng 20 lần), làm parse D12 vượt giới hạn cứng 60 s của parser (`parsing.py`). Lần chạy đó chỉ lưu vài dòng cuối nên **chưa thấy thông báo lỗi gốc**; đây là phỏng đoán, chưa phải kết luận.

## Giới hạn

- So sánh hình dạng dùng embedder giả, nên không chứng minh điểm số với E5 thật giữ nguyên. Tuy vậy, phần hỏi và chấm điểm chỉ được chuyển chỗ, không đổi logic.
- Các runner M1 vẫn còn bản sao harness riêng, có chủ đích.
