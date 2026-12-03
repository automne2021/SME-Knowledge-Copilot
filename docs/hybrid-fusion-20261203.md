# 02-T3: Gộp kết quả bằng RRF và mode `hybrid` (03/12/2026)

**Nhánh:** `feat/02-hybrid-search`, chưa push. **Người làm:** Claude, theo xác nhận "Tiếp tục thực hiện đi" ngày 03/12 cho phạm vi T3 đã nêu.

**Không làm trong đợt này:**
- Không đổi mặc định (vẫn `dense`), không sửa UI hay frontend.
- Không index lại DB development, không gọi Gemini, không thêm dependency.

Giải thích kiến thức: KNOWLEDGE K-129. Lớp từ khóa: [02-T2](hybrid-lexical-20261203.md).

## Đã làm

- **`app/services/retrieval.py`**
  - `check_mode` nhận `dense` và `hybrid`. Mode khác, hoặc `hybrid` khi `LEXICAL_INDEX_ENABLED=false`, trả 422 `unsupported_retrieval_mode` trước mọi việc tốn tài nguyên.
  - `rrf_fuse`: tính `Σ 1/(k + rank)` chỉ trên thứ hạng, hòa điểm thì xếp theo chunk ID, và trả kèm hạng của từng nguồn.
  - `search` với `hybrid`:
    - Chạy dense như cũ, rồi BM25 với cùng filter workspace, generation và index version.
    - Mỗi nhánh được kiểm tra lại bằng SQL riêng, rồi mới gộp RRF và cắt `top_k`.
    - Lỗi vector ở nhánh từ khóa trả 503, không trả rỗng.
    - Ngưỡng cosine, nếu có, chỉ áp cho nhánh dense.
- **Response của `hybrid`:**
  - Mỗi hit có `score_type: "rrf"`.
  - `trace` thêm `fusion`, `lexical_candidate_count`, `lexical_sql_rejected_count` và `source_ranks` (chỉ ID và hạng).
  - `timings_ms` thêm `lexical_retrieval`.
  - Response của `dense` **không đổi**.
- **`app/services/chat.py`:** dùng `check_mode` thay cho câu kiểm tra cứng `!= "dense"`, nên chat nhận `retrieval_mode: "hybrid"` khi đã bật index. Trace hybrid được lưu cùng run như trace dense.
- **Cấu hình:** `RETRIEVAL_RRF_K=60` trong `config.py` và `.env.example`.
- **Spec v2.1:** mục 8.1 (pipeline), 10.3 (`mode`, trường mới, 422) và 17 (`RETRIEVAL_RRF_K`).
- **`RETRIEVAL_MODE_DEFAULT` hoãn tới 02-T4.** Schema giữ mặc định `"dense"`, vì mode nằm trong hash idempotency của chat; đổi mặc định của schema sẽ làm hash của request cũ khác đi. Frontend luôn gửi `"dense"` tường minh nên không bị ảnh hưởng.

## Test

**Mới trong `tests/test_lexical.py` (6 test, tổng file 23):**
- RRF tính tay: thứ tự, điểm, hạng `null` khi chunk chỉ có ở một nguồn, hòa điểm, danh sách rỗng.
- `check_mode` từ chối `sparse`, `HYBRID`, `None`, và `hybrid` khi chưa bật index.
- **PostgreSQL và Qdrant thật, dense giả xếp ngẫu nhiên:**
  - Hybrid đưa chunk khớp từ khóa lên hạng 1.
  - `source_ranks` khớp thứ tự hit và chỉ có ID/hạng.
  - Response dense không có trường hybrid.
  - `top_k` được tôn trọng.
- **Xóa giữa chừng:** tài liệu chuyển sang `deleting` ngay sau truy vấn vector thì bị SQL loại ở **cả hai** nhánh (`sql_rejected_count` = 1, `lexical_sql_rejected_count` = 1).
- **Lỗi vector:** `vector_timeout` ở nhánh từ khóa trả 503 `retrieval_unavailable`.

**Sửa test có sẵn:**
- `test_search.py`: mode `sparse` cũng trả 422.
- `test_chat.py`: `retrieval_mode` bằng `sparse` hoặc `null` cũng trả 422.

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| `pytest tests/test_lexical.py` | 23/23 đạt |
| Backend full (PostgreSQL và Qdrant thật) | **441/441** đạt (435 + 6 mới), 468 s, 1 cảnh báo Starlette có sẵn |
| Eval full (`pytest eval/tests`) | **502/502** đạt, 247 s |
| Ruff check và format (`backend/`) | Sạch |

Frontend không đổi nên không chạy lại.

## Giới hạn

- **Chưa có số đo chất lượng qua đường production.** Để đo cần một collection có index từ khóa và ingest lại corpus v2; việc này thuộc 02-T4.
- **RRF với hai nguồn trọng số bằng nhau** có thể để mất chunk chỉ đứng hạng 1 ở một nguồn (v2q054 trong spike). Tinh chỉnh ở T4, chỉ trên dev2.
- **UI chưa có lựa chọn mode.** Thêm vào UI cần xác nhận UI riêng.

**Tiến độ roadmap:** tính năng 02 đạt 3/5; M2 khoảng 86% (36/42 theo trọng số); tổng roadmap khoảng 26% (36/136).
