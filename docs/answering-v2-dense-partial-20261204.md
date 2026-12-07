# Đợt B: Chạy thật dense trên test2, dừng giữa chừng vì Gemini 503 (04/12/2026)

**Nhánh:** `feat/02-answering-eval` (`137ab75`). **Người duyệt:** Nhân, xác nhận ngày 04/12 là đã kiểm tra quota trong ngày. **Thư mục kết quả:** [eval/reports/answering_answering-v2-dense_20261204T033932Z_1e63380a/](../eval/reports/answering_answering-v2-dense_20261204T033932Z_1e63380a/).

**Run này chưa hoàn chỉnh và không phải kết quả đánh giá.** `compare` từ chối nó. Mặc định retrieval vẫn là dense.

## Đã chạy

- **Lệnh:** `plan --config eval/configs/answering-v2-dense.json --split test2`, rồi `run` với file approval khớp `plan_sha256` = `8a4938af…bba95`.
- **Cấu hình:**
  - Model `gemini-3.5-flash-lite`, prompt `rag-v1-claims`.
  - Retrieval `dense-e5-small-source-v1-350-o50-v2`, top_k 5.
  - Ngân sách 0 USD.
- **Thời gian:** ingest corpus mất 69 s, phần hỏi đáp chạy 941 s. Trong đó 721 s là chờ pacing (12 request mỗi 61 s, cách nhau ít nhất 5,1 s).
- **Dừng ở câu thứ 21/39 (v2q026, `multi_doc`):** `generateContent` trả **HTTP 503 overloaded**, API ghi `model_unavailable`.
  - Runner dừng đúng thiết kế (K-131) và liệt kê 18 câu chưa hỏi trong `not_asked`.
  - Dọn dẹp đã xong (`cleanup_completed: true`).
- **Request đã dùng:** 168, gồm 21 `generateContent` và 147 `countTokens`. Câu nào cũng nằm trong trần (2 lần sinh câu trả lời và 7 lần đếm token mỗi câu); ledger khớp số lần gửi trong `pacing.jsonl`.
- **Nguyên nhân:** 503 overloaded là máy chủ Google quá tải tạm thời. Đây không phải lỗi hết quota (sẽ là 429) và không phải lỗi pipeline.
- **Manifest ghi `working_tree_dirty: true`** vì chính thư mục report chưa được track lúc runner kiểm tra trạng thái git. Code chạy đúng commit `137ab75`.

## Số liệu sơ bộ (21 câu đã hỏi, chỉ để tham khảo)

| Slice | Đã hỏi | Status khớp | Citation hit | Ghi chú |
|---|---:|---:|---:|---|
| text | 7 | 7/7 | 7/7 | |
| table | 6 | 6/6 | 6/6 | v2q010 chỉ phủ 1/2 nhóm gold |
| identifier | 7 | 6/7 | 7/7 | v2q023 trả `partial` thay vì `grounded`, phủ 1/2 nhóm gold |
| multi_doc | 1 | 0/1 | 0/1 | v2q026 lỗi 503, tính 0 |

Không có câu nào từ chối nhầm.

**Vì sao chưa dùng được để kết luận:**
- Cả 21 câu đều là câu có đáp án. Mọi câu không có đáp án và hầu hết câu `multi_doc` nằm trong 18 câu chưa hỏi, mà đó là các nhóm cần nhất để so dense với hybrid.
- Chưa có run hybrid để so sánh.
- Chưa có người chấm đúng hay sai nội dung câu trả lời.

## Quyết định

- **Giữ mặc định `dense`.** Câu hỏi "có đổi mặc định sang hybrid không" vẫn để mở.
- **Tạm hoãn phần so sánh câu trả lời** theo lựa chọn của người dùng ngày 04/12, để làm việc khác trước.
- **Khi chạy lại:** chạy đủ 39 câu cho dense, ngày khác chạy hybrid, mỗi lần một file approval mới cho ngày chạy. Run mới có ledger riêng; lần chạy này không được ghép vào.
- **Có thể cân nhắc trước khi chạy lại** (đợt sửa code riêng, cần xác nhận): thử lại có giới hạn khi gặp riêng lỗi 503 overloaded, ví dụ 1 lần sau khoảng 30 s, vẫn tính vào ledger và trần. Mọi lỗi khác vẫn dừng ngay. **Đã làm 07/12** ([report](answering-retry-20261207.md), K-134).

## Giá trị của lần chạy này

- Lần chạy thật đầu tiên của runner K-131 cho thấy cơ chế an toàn hoạt động đúng:
  - Mọi request đi qua ledger trước khi gửi, không vượt trần.
  - Lỗi model bị ghi thành lỗi kỹ thuật, không bị coi là "thiếu căn cứ" (bất biến 10).
  - Dừng sớm nên không tốn thêm quota; dọn dẹp xong.
- p50 latency mỗi câu khoảng 41 s trong eval, chủ yếu là chờ pacing (8 lần gọi mỗi câu). Con số này không phải latency của người dùng thật.
