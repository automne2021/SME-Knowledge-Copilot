# 02-T1: So sánh hai cách tìm từ khóa, A và B (03/12/2026)

**Nhánh:** `feat/02-hybrid-search`, tạo từ `main` `49698c5`, chưa push. **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 03/12.

**Phạm vi:**
- Đợt này chỉ đo. Không sửa `backend/app`, không tạo migration, không đụng DB development.
- Không gọi Gemini; E5-small chạy local trên CPU.
- Chỉ dùng `dev2`, chưa chạy `test2`.

**Report thô:** [`eval/reports/lexical_spike_20261203T080737Z_63d1eb4b/`](../eval/reports/lexical_spike_20261203T080737Z_63d1eb4b/comparison.md). Mỗi cấu hình có một thư mục con cùng định dạng với runner hồi quy, nên dùng được ngay với `python -B -m eval.compare`.

## Đã làm

- **`eval/lexical_spike.py`**
  - Dùng lại pipeline ingest của runner hồi quy: workspace tạm trong `copilot_test` và collection Qdrant tạm, chạy xong thì xóa.
  - Sau khi ingest, dựng hai chỉ mục từ khóa trên cùng 177 chunk đang active.
  - Mỗi câu hỏi được chạy với 5 cấu hình (bảng dưới).
- **Tách từ (không thêm thư viện):**
  - Chuẩn hóa Unicode NFC, đổi chữ thường, tách âm tiết theo ký tự chữ/số. Ví dụ `BM-KHO-07` thành `bm`, `kho`, `07`.
  - Cộng thêm cặp âm tiết liền nhau (bigram), ví dụ `mật_khẩu`, để xấp xỉ từ ghép.
  - **Tài liệu** được index cả dạng có dấu và dạng bỏ dấu, cùng vị trí. Bỏ dấu gồm cả `đ`→`d`.
  - **Câu hỏi** giữ nguyên dạng của nó. Câu không dấu khớp với dạng bỏ dấu của tài liệu. Câu có dấu chỉ khớp đúng dạng có dấu, nên "bán" không khớp nhầm sang "bạn".
- **Phương án A, full-text của PostgreSQL:**
  - Bảng phụ `chunk_id → tsvector` có index GIN, xếp hạng bằng `ts_rank_cd`, câu truy vấn nối các từ bằng OR.
  - Điều kiện tài liệu ready, revision và generation active, đúng workspace được lọc ngay trong câu SQL.
- **Phương án B, sparse vector của Qdrant:**
  - Collection sparse dùng `modifier: idf`. Trọng số phía tài liệu là phần tần suất từ của BM25 (`k1=1,2`, `b=0,75`); Qdrant nhân thêm IDF, nên kết quả tương đương BM25.
  - Lọc theo workspace và generation trong Qdrant, sau đó **kiểm tra lại bằng SQL** giống hệt luồng dense.
- **Gộp kết quả:** dùng RRF (`k=60`), mỗi nguồn lấy 20 kết quả đầu. Chỉ gộp theo thứ hạng, không cộng điểm thô.
- **Test `eval/tests/test_lexical_spike.py`, 11 test:**
  - Unit: bỏ dấu (gồm `đ`), chuẩn NFC, bigram, câu không dấu khớp tài liệu có dấu, mã biểu mẫu khớp theo cụm, BM25 bão hòa, RRF tính tay, tên bảng/collection bị chặn.
  - Integration trên PostgreSQL và Qdrant thật, dùng embedder giả: chạy đủ 5 cấu hình; A và B đều tìm được câu không dấu v2q049, v2q054; output đọc được bằng `compare`; bảng, collection và thư mục tạm đều bị xóa.

## Kết quả trên dev2

22 câu có đáp án, 3 câu không có đáp án; 4 câu scan bị loại vì chờ OCR. Top-10 được chấm theo đúng bộ chấm của runner hồi quy.

Kiểm tra độ tin cậy của phép đo: cấu hình dense cho **đúng từng số** của baseline 01-T5 (R@1 0,561, R@5 0,841, MRR@5 0,811, nDCG@5 0,785, Hit@5 0,909).

| Cấu hình | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| dense (baseline) | 0,561 | 0,841 | 0,811 | 0,785 | 0,909 | 59,2 | 100,8 |
| chỉ A (`ts_rank_cd`) | 0,561 | 0,735 | 0,759 | 0,714 | 0,818 | 24,7 | 66,2 |
| **chỉ B (BM25 sparse)** | **0,674** | **0,932** | **0,902** | **0,887** | **0,955** | **7,4** | **9,7** |
| dense + A (RRF) | 0,606 | 0,773 | 0,803 | 0,759 | 0,864 | 93,8 | 155,7 |
| dense + B (RRF) | 0,606 | 0,909 | 0,852 | 0,841 | 0,955 | 67,3 | 110,1 |

**Recall@5 theo slice** (n là số câu có đáp án):

| Slice | n | dense | A | B | dense+A | dense+B |
|---|---:|---:|---:|---:|---:|---:|
| no_diacritics | 6 | 0,667 | 0,833 | **1,000** | 0,833 | 0,833 |
| multi_doc | 4 | 0,750 | 0,500 | 0,875 | 0,625 | 0,750 |
| follow_up | 5 | 1,000 | 0,800 | 0,800 | 0,800 | 1,000 |
| conflict | 3 | 0,833 | 0,833 | 1,000 | 0,833 | 1,000 |
| table | 2 | 1,000 | 0,833 | 1,000 | 1,000 | 1,000 |
| identifier | 1 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 |
| text | 1 | 1,000 | 0,000 | 1,000 | 0,000 | 1,000 |

**Câu thay đổi so với dense** (xét Recall@5, nếu bằng nhau thì xét MRR@5):

| Cấu hình | Tốt lên | Kém đi |
|---|---|---|
| chỉ A | 3: v2q015, v2q055, v2q069 | 6: v2q008, v2q016, v2q029, v2q032, v2q049, v2q071 |
| **chỉ B** | **6**: v2q015, v2q029, v2q034, v2q049, v2q054, v2q055 | **2**: v2q069, v2q071 (đều là câu nối tiếp) |
| dense + A | 3: v2q049, v2q055, v2q069 | 4: v2q008, v2q029, v2q032, v2q071 |
| dense + B | 4: v2q015, v2q034, v2q049, v2q055 | 1: v2q071 |

**Kích thước và thời gian dựng index** (177 chunk, 86.522 postings):

| | A | B |
|---|---|---|
| Kích thước | 3,4 MB (bảng và GIN) | 24.327 từ trong từ điển |
| Thời gian dựng | 0,44 s | 0,60 s |

Corpus nhỏ nên thời gian dựng index không phải yếu tố quyết định.

## Đọc kết quả

- **A thua vì `ts_rank_cd` không có IDF.**
  - Các từ phổ biến như "thì", "có", "là" được tính ngang với từ hiếm, nên câu truy vấn OR bị các chunk dài, nhiều từ thông dụng chiếm chỗ.
  - Hệ quả: gộp dense với A còn kém hơn dense một mình (R@5 0,773 so với 0,841).
- **B mạnh nhất ở câu không dấu:** 6/6 câu, so với 4/6 của dense.
  - v2q054 trượt hẳn với dense (không nằm trong 20 kết quả đầu), nhưng B xếp hạng 1.
- **RRF vẫn để mất v2q054.** Chunk đúng chỉ có trong danh sách của B (hạng 1, điểm 1/61). Các chunk có mặt trong cả hai danh sách ở hạng thấp hơn có tổng điểm cao hơn. Đây là giới hạn đã biết của RRF với hai nguồn và trọng số bằng nhau. Vì vậy dense+B (0,909) thấp hơn chỉ B (0,932).
- **Từ khóa thua dense ở câu nối tiếp.** Câu như "Vậy nếu mở ERP từ nhà thì phải kết nối gì trước?" có ít từ khóa đặc trưng; dense nắm ý tốt hơn.
  - Gộp dense+B giữ được 5/5 câu nối tiếp ở Recall@5, chỉ B thì còn 4/5. Đây là lý do vẫn nên gộp thay vì chỉ dùng từ khóa.

## Giới hạn, phải đọc trước khi kết luận

- **Mẫu nhỏ.** Chỉ có 22 câu. B hơn dense 6 câu và kém 2 câu; dense+B hơn 4 câu và kém 1 câu. Đây là tín hiệu, chưa phải kết luận thống kê.
- **Bộ câu có thể thiên về từ khóa.** Câu hỏi v2 do AI soạn từ chính văn bản nguồn, nên dễ trùng từ với tài liệu. Người dùng thật có thể diễn đạt khác hơn, làm từ khóa kém đi.
- **Đã chỉnh trên dev2:** chưa thử biến thể nào khác (k của RRF, trọng số từng nguồn, số ứng viên, bỏ stopword cho A). Mọi tinh chỉnh ở T4 chỉ làm trên dev2, sau đó mới chạy `test2` một lần.
- **Latency của hybrid** là tổng dense + từ khóa + gộp, đo tuần tự và trong cùng tiến trình (không qua HTTP), nên không so trực tiếp được với p50 98 ms của baseline đo qua API.
- **Từ điển của B được dựng từ chính corpus.** Bản production cần ánh xạ từ sang chỉ số ổn định, ví dụ hash 32 bit, để worker và lúc truy vấn không phải giữ trạng thái chung.

## So sánh công sức triển khai (cho 02-T2)

| | A. PostgreSQL full-text | B. Qdrant sparse + IDF |
|---|---|---|
| Chất lượng đo được | Kém dense | Tốt nhất |
| Schema | Migration thêm cột `tsvector` và GIN, cộng backfill | Không đổi schema SQL |
| Index | Không phải index lại Qdrant | Collection hoặc index version mới có named sparse vector, phải index lại toàn bộ |
| Publish nguyên tử | Dễ: ghi cùng transaction với chunk | Dùng lại luồng upsert, verify và publish đang có của dense (cùng point ID, cùng generation) |
| Xóa và dọn dẹp | Tự động theo chunk | Tự động nếu sparse nằm chung point với dense |
| Kiểm tra lại bằng SQL | Có sẵn trong câu truy vấn | Giống dense (code đã có) |
| Thêm dependency | Không | Không |

## Khuyến nghị: chọn B

Lý do:
- B là BM25 thật, tốt nhất ở mọi chỉ số, nhanh nhất, và sửa được đúng điểm yếu chính của baseline (câu không dấu).
- A muốn bắt kịp phải tự làm thêm IDF hoặc stopword, tức là tự viết lại phần B đã có sẵn.

Hướng cho T2/T3 nếu chọn B:
- **Named sparse vector chung point với dense**, kèm index version mới. Như vậy publish, verify và xóa đi theo đúng luồng đã kiểm chứng.
- **Từ khóa là hash ổn định** thay cho từ điển.
- **Mode `hybrid`** dùng RRF, mặc định vẫn là `dense`.
- **Ở T4 so ít nhất ba cấu hình trên dev2:** dense, dense+B và chỉ B. Thử thêm RRF có trọng số hoặc k khác để không mất v2q054. Chốt một cấu hình rồi mới chạy `test2` một lần.

**Cần người dùng quyết định:** chọn A hay B cho 02-T2. Tôi dừng ở đây, chưa làm T2.

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| `pytest eval/tests/test_lexical_spike.py` (PostgreSQL và Qdrant thật, embedder giả) | 11/11 đạt |
| Toàn bộ eval (`pytest eval/tests`, PostgreSQL và Qdrant thật, inference giả) | **502/502** đạt, 236 s, 1 cảnh báo Starlette có sẵn |
| Ruff check và format trên 2 file mới (cấu hình `backend/pyproject.toml`) | Sạch |
| Chạy spike thật trên dev2 | 25 câu × 5 cấu hình; đã dọn dẹp (`cleanup_completed: true`); 0 lần gọi LLM |

Backend và frontend không đổi nên không chạy lại test của hai phần đó.

**Tiến độ roadmap:** tính năng 02 đạt 1/5; M2 khoảng 71% (30/42 theo trọng số); tổng roadmap khoảng 22% (30/136).
