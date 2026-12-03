# 02-T2: Lớp từ khóa BM25 sparse trong Qdrant (03/12/2026)

**Nhánh:** `feat/02-hybrid-search`, chưa push. **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 03/12, sau khi người dùng chọn phương án B ở [02-T1](hybrid-spike-20261203.md).

**Không làm trong đợt này:**
- Không đổi mặc định search, chưa thêm mode `hybrid` vào API (thuộc 02-T3).
- Không index lại DB development.
- Không gọi Gemini, không thêm dependency, không tạo migration.

Quyết định thiết kế: [ADR RAG-09](decisions/0009-vietnamese-bm25-sparse-layer.md). Giải thích kiến thức: KNOWLEDGE K-128.

## Đã làm

| File | Thay đổi |
|---|---|
| `backend/app/services/lexical.py` (mới) | Tách từ (âm tiết NFC chữ thường + bigram; tài liệu lưu cả dạng có dấu và bỏ dấu; câu hỏi giữ nguyên dạng); hash term blake2b 32 bit; `document_vector` (phần tần suất từ của BM25); `query_vector`; `lexical_search` (scope SQL, filter Qdrant, kiểm tra lại bằng SQL) |
| `backend/app/services/vectors.py` | `ensure_collection` và `check_collection` nhận cấu hình từ khóa: tạo hoặc yêu cầu sparse vector `text` (`modifier: idf`) và `lexical_hash` trong metadata; `query_sparse`; `verify(..., sparse=)` so đúng term indices của từng point |
| `backend/app/services/retrieval.py` | Tách `_compatible`, `compatible_snapshots`, `revalidate_candidates` ra khỏi `search`, để dense và lexical dùng chung một quy tắc kiểm tra lại; hành vi dense không đổi |
| `backend/app/services/embeddings.py` | `apply_lexical`: khi bật, cấu hình từ khóa đi vào `index_version`; khi tắt trả về profile cũ |
| `backend/app/worker.py` | Khi bật: point có `{"": dense, "text": sparse}`, `verify` kiểm tra sparse; startup tạo hoặc kiểm tra collection với cấu hình từ khóa |
| `backend/app/core/config.py`, `.env.example` | `LEXICAL_INDEX_ENABLED=false`, `LEXICAL_AVG_CHUNK_TOKENS=170` (trung bình đo trên 177 chunk corpus v2 là 172 âm tiết) |
| Spec v2.1 mục 12.2 và 17 | Ghi lựa chọn BM25 lexical, danh tính index và cấu hình |
| `backend/tests/test_lexical.py` (mới) | 17 test |

**Đã thử trước trên Qdrant 1.20** bằng collection tạm, xóa ngay sau đó:
- Collection có vector dense không tên kèm sparse `text` nhận point dạng `{"": [...], "text": {...}}`.
- Truy vấn dense không cần `using`.
- Point thiếu sparse trả `vector: {}` khi scroll.

## Test

**Unit (7):**
- Bỏ dấu (gồm `đ`), chuẩn NFD về NFC, bigram, câu hỏi giữ nguyên dạng.
- Hash ổn định (đối chiếu blake2b trực tiếp).
- Vector tài liệu sắp xếp và không trùng index; BM25 phạt chunk dài và bão hòa theo tần suất.
- Câu chỉ có dấu câu cho query rỗng.
- Cờ tắt thì profile giữ nguyên; cờ bật hoặc đổi tham số thì ra `index_version` khác.

**Integration trên PostgreSQL và Qdrant thật (10), embedder dense giả:**
- Câu không dấu "mat khau phai doi sau bao nhieu ngay" tìm đúng chunk có dấu, đứng đầu.
- `BM-09` đứng đầu, trên tài liệu chứa `BM-07`.
- Tài liệu `deleting` không xuất hiện, dù Qdrant vẫn còn point.
- Workspace khác: SQL scope trả `no_ready_documents`, riêng filter của Qdrant cũng trả rỗng; cùng filter với workspace chủ thì có kết quả.
- Generation cũ không xuất hiện.
- Search dense vẫn chạy trên collection có sparse.
- `verify` từ chối point chỉ có dense khi manifest yêu cầu sparse.
- Collection chỉ có dense, hoặc `k1` khác, bị từ chối (`vector_fingerprint_mismatch`).
- `lexical_search` trả 503 nếu profile không có lớp từ khóa.
- Worker với cờ tắt vẫn ghi vector dense dạng list như cũ.

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| `pytest tests/test_lexical.py` | 17/17 đạt |
| Backend full (`pytest`, từ `backend/`, PostgreSQL và Qdrant thật) | **435/435** đạt (418 cũ + 17 mới), 426 s, 1 cảnh báo Starlette có sẵn |
| Eval full (`pytest eval/tests`) | **502/502** đạt, 240 s |
| Ruff check và format (`backend/`) | Sạch |

Frontend không đổi nên không chạy lại.

## Giới hạn

- **Bật tính năng cần collection mới và ingest lại**, tương tự reindex của roadmap 09. DB development chưa được ingest lại; dữ liệu đang có vẫn chạy dense như cũ.
- **Độ dài trung bình chunk là hằng số cấu hình**, đổi giá trị thì ra index version mới.
- **Chưa có số đo qua API.** Số đo chất lượng hiện chỉ có từ spike 02-T1, nơi tokenizer giống lớp này nhưng dùng từ điển thay vì hash. 02-T4 sẽ đo lại trên dev2 qua đường production.

**Tiến độ roadmap:** tính năng 02 đạt 2/5; M2 khoảng 79% (33/42 theo trọng số); tổng roadmap khoảng 24% (33/136).
