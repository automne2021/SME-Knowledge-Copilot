# RAG-09: Lớp từ khóa tiếng Việt bằng BM25 sparse trong Qdrant

- **Ngày:** 03/12/2026.
- **Trạng thái:** đã chọn (người dùng chọn B sau 02-T1). Đã triển khai lớp index và hàm tìm ứng viên ở 02-T2, mặc định **tắt**. Chưa đưa vào API search và chat; việc đó thuộc 02-T3.
- **Nguồn:** spec mục 12.2; roadmap [02](../roadmap/02-hybrid-search-reranker.md); số đo ở [spike 02-T1](../hybrid-spike-20261203.md); triển khai ở [report 02-T2](../hybrid-lexical-20261203.md).

## Vấn đề

Dense E5-small trượt câu hỏi gõ không dấu (no_diacritics R@5 0,667 trên dev2), và có thể trượt mã biểu mẫu như `BM-09`. Cần thêm một nhánh tìm theo từ khóa, nhưng vẫn giữ các bất biến:
- Scope do backend quyết định.
- Chỉ trả nguồn ready và active.
- Publish nguyên vẹn.
- Xóa thì phải chặn retrieval trước khi dọn dẹp.

## Quyết định

- **BM25 dưới dạng named sparse vector `text` trên chính point dense.** Vector dense vẫn là vector không tên.
  - Qdrant áp IDF (`modifier: idf`).
  - Worker tính phần tần suất từ của BM25 (`k1=1,2`, `b=0,75`, độ dài trung bình chunk lấy từ cấu hình, mặc định 170 âm tiết).
- **Tách từ không thêm thư viện:**
  - Chuẩn NFC, chữ thường, âm tiết theo ký tự chữ/số, cộng bigram âm tiết liền nhau.
  - Tài liệu index cả dạng có dấu và dạng bỏ dấu (gồm `đ`→`d`); câu hỏi giữ nguyên dạng.
  - Mỗi từ hash thành số 32 bit cố định (blake2b), nên worker và API không chia sẻ từ điển.
- **Danh tính index:** cấu hình từ khóa nằm trong `index_version` và trong metadata collection (`lexical_hash`).
  - Collection chỉ có dense, hoặc cấu hình tách từ/BM25 khác, đều bị từ chối với lỗi `vector_fingerprint_mismatch`.
  - Bật tính năng cần collection mới và ingest lại.
- **Publish nguyên vẹn:** worker upsert dense và sparse trong cùng một point. Bước `verify` đối chiếu đúng tập term index của từng point; point thiếu vector từ khóa thì không được publish.
  - Xóa, dọn orphan và reconcile không đổi, vì sparse nằm chung point.
- **Kiểm tra lại bằng SQL:** ứng viên từ khóa đi qua đúng hàm `revalidate_candidates` của dense: document ready, revision và generation active, lifecycle, workspace, payload.
- **Cờ cấu hình:** `LEXICAL_INDEX_ENABLED=false` mặc định. Khi tắt, profile, `index_version`, payload và vector dense giống hệt trước đây.

## Phương án khác

| Phương án | Vì sao chưa chọn |
|---|---|
| A. PostgreSQL `tsvector` + `ts_rank_cd` | Không có IDF nên từ thông dụng lấn át. Trên dev2 kém dense (R@5 0,735) và làm hybrid kém đi (0,773). Muốn sửa phải tự viết IDF. |
| Collection sparse riêng | Hai collection phải publish, verify và xóa đồng bộ, nên tăng gấp đôi đường lỗi. |
| Thêm sparse vào collection hiện có | Phải đổi schema vector đang chạy; trộn point có và không có sparse làm bước verify mơ hồ. |
| Từ điển term → index | Worker và API phải giữ chung trạng thái. Hash 32 bit đơn giản hơn, va chạm hiếm và chỉ gây nhiễu nhỏ. |
| `pyvi` / `underthesea` | Thêm dependency. Bigram đã đủ cho số đo 02-T1; xem xét lại nếu câu từ ghép trượt nhiều. |
| Learned sparse (BGE-M3, SPLADE) | Cần model mới và tải weights. Spec 12.2 yêu cầu không gọi nhầm learned sparse là BM25. |

## Đánh đổi và điều kiện xem lại

- **Bật tính năng cần collection mới và ingest lại** (tương tự reindex của roadmap 09).
- **Độ dài trung bình chunk là hằng số.** Nếu corpus thật khác nhiều so với corpus eval, cần đo lại rồi đổi cấu hình; việc đổi sẽ tạo index version mới.
- **Hash va chạm** cộng dồn trọng số của hai từ. Xác suất rất thấp với 2^32 ô.
- **Xem lại khi:**
  - test2 cho kết quả ngược với dev2.
  - Có câu hỏi thật của người dùng.
  - Corpus lớn tới mức từ đồng âm sau khi bỏ dấu ("ban" ← "bàn"/"bán"/"bạn") gây nhiễu đáng kể.
