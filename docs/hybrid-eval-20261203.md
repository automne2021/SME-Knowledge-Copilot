# 02-T4: Đo hybrid qua đường production: dev2, chốt cấu hình, test2 một lần (03/12/2026)

**Nhánh:** `feat/02-hybrid-search`, chưa push. **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 03/12, gồm cả lần chạy test2.

**Điều kiện đo:**
- 0 lần gọi LLM. E5-small chạy local trên CPU.
- Mỗi lần chạy ingest corpus v2 vào `copilot_test` và một collection Qdrant tạm (có index từ khóa khi chạy hybrid), chạy xong thì dọn.
- Search đi qua API `/api/v1/search` thật, gồm cả bước kiểm tra lại bằng SQL.

## Đã làm

- **`eval/regression.py`**
  - Config có `mode` (`dense` hoặc `hybrid`), `rrf_k` và `candidate_k`.
  - Runner bật index từ khóa cho collection tạm, rồi trả lại cấu hình toàn cục sau khi chạy.
  - Manifest ghi `retrieval_mode`, `rrf_k` và `candidate_k`.
- **test2 được bảo vệ:**
  - Phải có cờ `--confirm-test2`.
  - Runner từ chối nếu `eval/reports/` đã có report test2 cho cùng config.
- **Config:**
  - `hybrid-e5-bm25-v2.json` (`rrf_k=60`, `candidate_k=20`).
  - Hai biến thể để tinh chỉnh trên dev2: `rrf_k=10`; và `candidate_k=10`.
- **Test mới (eval):**
  - Chạy hybrid với embedder giả: nhánh từ khóa tìm được câu không dấu, cấu hình toàn cục được trả lại.
  - test2 thiếu cờ thì bị từ chối; test2 chạy lần hai thì bị từ chối.

## dev2: tinh chỉnh (22 câu có đáp án)

| Cấu hình | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | Không dấu R@5 (n=6) | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dense (baseline 01-T5) | 0,561 | 0,841 | 0,811 | 0,785 | 0,909 | 0,667 | 98 | 156 |
| hybrid `rrf_k=60`, c20 | 0,606 | 0,909 | 0,852 | 0,841 | 0,955 | 0,833 | 120 | 160 |
| hybrid `rrf_k=10`, c20 | 0,606 | 0,909 | 0,848 | 0,838 | 0,955 | 0,833 | 120 | 170 |
| **hybrid `rrf_k=60`, c10** (chốt) | 0,606 | **0,955** | **0,867** | **0,864** | **1,000** | **1,000** | 177 | 218 |

- **Hybrid `rrf_k=60`, c20 qua API khớp đúng con số dense+B của spike 02-T1** (R@5 0,909, tốt lên 4 câu, kém đi 1). Việc đổi từ điển sang hash ở 02-T2 không làm lệch kết quả.
- **`rrf_k=10` không giúp gì.** Chunk chỉ đứng hạng 1 ở một nguồn vẫn thua chunk có mặt ở cả hai danh sách.
- **`candidate_k=10` lấy lại được v2q054.** Mỗi nhánh còn ít ứng viên hơn, nên ít chunk "có mặt ở cả hai danh sách nhưng hạng thấp" vượt lên chunk đúng.
  - So với dense: tốt lên 5 câu, kém đi 1 (v2q071, vẫn nằm trong top-5).
- **Chốt `hybrid-e5-bm25-rrf60-c10-v2`** theo R@5 rồi MRR@5 trên dev2.
  - **Cảnh báo:** biến thể này được thử chính vì v2q054, trên 22 câu, nên dev2 có thể đang đánh giá quá cao. test2 dưới đây mới là số để kết luận.

## test2: chạy một lần (39 câu được chấm: 34 có đáp án, 5 không có đáp án; 4 câu scan bị loại vì chờ OCR)

| Cấu hình | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| dense | **0,583** | 0,897 | **0,843** | 0,840 | 0,941 | 111 | 167 |
| hybrid `rrf_k=60`, c10 | 0,510 | **0,975** | 0,810 | **0,858** | **1,000** | 199 | 237 |
| Δ | −0,074 | **+0,078** | −0,033 | +0,018 | **+0,059** | +89 | +70 |

**Recall@5 theo slice** (n là số câu có đáp án):

| Slice | n | dense | hybrid |
|---|---:|---:|---:|
| no_diacritics | 2 | 0,000 | **1,000** |
| conflict | 5 | 0,800 | 0,933 |
| multi_doc | 4 | 0,875 | 0,875 |
| identifier | 7 | 1,000 | 1,000 |
| table | 6 | 1,000 | 1,000 |
| text | 7 | 1,000 | 1,000 |
| follow_up | 3 | 1,000 | 1,000 |

**Câu thay đổi:**
- **Tốt lên (6):**
  - v2q053 và v2q056 (không dấu): từ trượt hẳn thành có trong top-5.
  - v2q030 (multi_doc) và v2q040 (conflict): phủ đủ evidence.
  - v2q013 (table) và v2q068 (follow_up): lên hạng cao hơn.
- **Kém đi (6):**
  - v2q003, v2q011, v2q012, v2q026, v2q039: **vẫn có trong top-5**, chỉ tụt từ hạng 1 xuống hạng 2.
  - v2q027 (multi_doc): R@5 từ 1,0 xuống 0,5, mất một trong hai evidence.

**Kiểm tra vận hành:** cả hai lần chạy test2 đều không có lỗi kỹ thuật (`technical_failures` = 0) và đều dọn dẹp xong. Cả 5 câu không có đáp án đều có kết quả trả về ở cả hai cấu hình, vì chưa có ngưỡng score; đây là giới hạn đã biết (K-059).

## Đọc kết quả

- **Hybrid tăng độ phủ:** trên test2, câu có đáp án gần như luôn có evidence trong top-5 (Hit@5 1,0). Câu không dấu, điểm yếu rõ nhất của dense, được sửa ở cả dev2 (6/6) lẫn test2 (2/2).
- **Đổi lại, hạng 1 kém đi.** Trên test2, RRF đẩy một chunk khớp nhiều từ khóa lên trên chunk dense đúng ở 5 câu.
  - Với RAG, context đưa vào model là top-5, nên R@5 và Hit@5 ảnh hưởng tới câu trả lời nhiều hơn R@1.
  - Nhưng hạng cũng có ý nghĩa: thứ tự evidence và việc cắt theo ngân sách token có thể làm rơi chunk ở cuối. Chỉ answering eval mới cho biết đánh đổi này lời hay lỗ.
- **Latency** tăng khoảng 90 ms ở p50 và 70 ms ở p95, vẫn xa ngưỡng 1,5 s của roadmap. Số đo trên một laptop dao động: trên dev2, biến thể c10 còn chậm hơn c20 dù ít ứng viên hơn, nên chênh lệch dưới 100 ms chưa đáng tin.
- **Mẫu nhỏ:** test2 có 34 câu có đáp án, nhưng slice không dấu chỉ có 2 câu. Tốt lên 6 câu và kém đi 6 câu theo cách đếm của `compare`; khác nhau ở chỗ câu tốt lên có câu từ trượt hẳn thành có, còn câu kém đi hầu hết chỉ tụt hạng.

## Đề xuất về mặc định

**Chưa đổi mặc định trong đợt này.** Đề xuất bước tiếp theo:
1. **Chạy answering eval** (Gemini, ngân sách riêng, đợt xác nhận riêng) cho dense và hybrid c10 trên cùng bộ câu. Tiêu chí: strict success và citation không kém dense.
2. **Nếu đạt:**
   - Thêm `RETRIEVAL_MODE_DEFAULT`, với hash idempotency tính theo mode đã chọn để không đổi hash cũ (K-129).
   - Bật `LEXICAL_INDEX_ENABLED` và tạo collection mới.
   - Ingest lại DB development.
3. **Nếu không đạt:** giữ dense làm mặc định; hybrid vẫn dùng được khi gửi `mode: "hybrid"` (sau khi bật index).

Từ góc nhìn retrieval thuần, hybrid c10 là lựa chọn tốt hơn cho RAG (R@5 và Hit@5 cao hơn, sửa được câu không dấu), với cái giá là R@1 thấp hơn.

## Report thô

| Lần chạy | Thư mục |
|---|---|
| dev2 dense (baseline) | `eval/reports/regression_dense-e5-small-source-v1-350-o50-v2_20261203T045656Z_94e3d5c5/` |
| dev2 hybrid `rrf_k=60`, c20 | `eval/reports/regression_hybrid-e5-bm25-rrf60-c20-v2_20261203T102245Z_a9ab15f2/` |
| dev2 hybrid `rrf_k=10`, c20 | `eval/reports/regression_hybrid-e5-bm25-rrf10-c20-v2_20261203T102404Z_af86e54e/` |
| dev2 hybrid `rrf_k=60`, c10 | `eval/reports/regression_hybrid-e5-bm25-rrf60-c10-v2_20261203T102503Z_52d10879/` |
| **test2 dense** | `eval/reports/regression_dense-e5-small-source-v1-350-o50-v2_20261203T102623Z_b04d0c26/` |
| **test2 hybrid c10** | `eval/reports/regression_hybrid-e5-bm25-rrf60-c10-v2_20261203T102721Z_c3effb7d/` |

**Về `working_tree_dirty: true` trong manifest:**
- Lần chạy hybrid c20 trên dev2 dùng commit `bc6f222`. Hai biến thể dev2 và hai lần test2 dùng `fbdba01` (chỉ thêm 2 file config biến thể).
- Cờ bật vì các thư mục report của lần chạy trước chưa được commit. Code không bị sửa giữa các lần chạy.

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| Eval full (`pytest eval/tests`, PostgreSQL và Qdrant thật) | **504/504** đạt (502 + 2 mới), 248 s |
| Ruff check và format (file eval đã sửa) | Sạch |

Backend và frontend không đổi trong đợt này. Lần chạy backend gần nhất là 441/441 ở 02-T3.

**Tiến độ roadmap:** tính năng 02 đạt 4/5 (T5 reranker là tùy chọn); M2 khoảng 93% (39/42 theo trọng số); tổng roadmap khoảng 29% (39/136).
