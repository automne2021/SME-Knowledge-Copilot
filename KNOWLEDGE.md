# KNOWLEDGE — Học SME Knowledge Copilot theo chủ đề

> **Phiên bản 2 (13/11/2026).** Bản này tổ chức lại kiến thức giai đoạn M1 theo chủ đề để học và ôn phỏng vấn. Nội dung gốc 105 mục K-001 → K-105 (theo dòng thời gian, đầy đủ chi tiết và số đo) được giữ nguyên tại [docs/history/knowledge-archive-m1.md](docs/history/knowledge-archive-m1.md).
>
> Mã `K-xxx` vẫn là định danh ổn định: mỗi chủ đề ghi các mã liên quan, tra chi tiết trong archive bằng tìm kiếm.

## Cách dùng

- **Học lần đầu:** đọc mục 1 (bức tranh tổng thể), rồi từng chủ đề 2–11 theo thứ tự. Mỗi chủ đề có: *Khái niệm* → *Cách làm trong project* → *Vì sao, đã loại gì* → *Bằng chứng* → *Tự kiểm tra*.
- **Ôn phỏng vấn:** mục 12 (số đo chính), 13 (các bug đáng kể), câu tự kiểm tra cuối mỗi chủ đề, và bộ Q&A riêng `docs/interview-qa.md` (chỉ lưu ở máy local, không commit).
- **Ghi kiến thức mới (cho người và AI assistant):**
  1. Thêm một mục ngắn ở **mục 15 — Nhật ký quyết định**, mã tiếp theo `K-106`, `K-107`…
  2. Sửa đoạn chủ đề liên quan nếu kiến thức đổi (giữ dòng cũ dạng "Trước đây … ; từ <ngày> …").
  3. Phân biệt rõ năm mức: *đề xuất* · *quyết định thiết kế* · *đã triển khai* · *đã kiểm chứng* (kèm lệnh, điều kiện, kết quả thật) · *đã thay thế* (giữ lý do cũ).
  4. Không ghi secret, dữ liệu riêng tư, toàn văn hội thoại; số đo luôn kèm mẫu số và điều kiện.

---

## 1. Bức tranh tổng thể

**Bài toán:** nhân viên công ty nhỏ hỏi về quy định nội bộ (nghỉ phép, chiết khấu, bảo mật…). Hệ thống trả lời **kèm trích dẫn mở được tới đúng đoạn gốc**, và nói "chưa đủ bằng chứng" khi tài liệu không có thông tin.

**Vì sao RAG cố định, không phải agent hay fine-tune (K-001):** câu hỏi luôn đi một đường: tìm đoạn liên quan → chọn ngữ cảnh → LLM tổng hợp → kiểm tra output. Agent chỉ cần khi model phải tự chọn công cụ; fine-tune không cho cơ chế cập nhật/xóa tài liệu hay mở nguồn cho từng câu trả lời. Đây là lý do *hoãn*, không phải kết luận rằng chúng kém hơn.

### Vòng đời một tài liệu

```text
Upload (API, admin) ─► lưu file theo UUID + SHA-256, tạo document/revision/job (1 transaction)
   └► Worker claim job (FOR UPDATE SKIP LOCKED, lease 60s, heartbeat 15s)
        └► Parse (subprocess, timeout 60s) ─► Chunk 350 token / overlap 50, giữ vị trí nguồn
             └► Embed E5 (child process, CPU) ─► Upsert Qdrant (generation riêng)
                  └► Kiểm tra đủ point theo manifest ─► 1 transaction SQL: ready + active generation
Xóa (admin) ─► 1 transaction: deleting + che lịch sử + tạo cleanup job ─► worker dọn vector/file/text
```

### Vòng đời một câu hỏi

```text
POST /chat/query ─► kiểm tra chủ phiên, idempotency (client_request_id), tạo query_run "running"
   └► Retrieval: SQL snapshot tài liệu ready ─► E5 "query:" ─► Qdrant top-20 ─► SQL kiểm tra lại ─► top-5
        └► Context: countTokens của Gemini, ngân sách 4.000 token evidence, cấp ID E1…En SAU khi đóng gói
             └► Gemini (JSON claims) ─► validate schema + ID ─► sai thì repair tối đa 1 lần ─► sai nữa: 502
                  └► Khóa tài liệu, kiểm tra nguồn lần cuối ─► 1 transaction: message + citations + completed
```

### Mười bất biến (nói bằng lời thường)

1. Quyền lấy từ token đã xác thực; admin cũng không đọc chat của người khác.
2. Chỉ dùng tài liệu `ready`, đúng phiên bản, đúng workspace; luôn kiểm tra lại bằng SQL, không tin Qdrant một mình.
3. Tài liệu chỉ `ready` khi đủ mọi chunk; bản dở dang không bao giờ được tìm thấy.
4. Retry an toàn nhờ generation và ràng buộc DB; không hứa "exactly-once".
5. Xóa là chặn dùng **ngay khi commit**, dọn dẹp sau; lịch sử không "hồi sinh" nội dung đã xóa.
6. Trích dẫn chỉ trỏ vào đoạn thật sự gửi cho model; tên file, vị trí, đoạn trích do backend dựng.
7. Output của model là dữ liệu không đáng tin: kiểm tra, sửa tối đa 1 lần, còn sai là lỗi.
8. Trích dẫn hợp lệ chưa chứng minh câu trả lời đúng nghĩa; không biến score thành "độ tin cậy %".
9. Tài liệu là dữ liệu, không phải mệnh lệnh: không cho model công cụ, SQL, shell hay URL tự do.
10. Lỗi phải là lỗi: lỗi model/vector/DB không bao giờ giả thành "không có thông tin".

---

## 2. Ingestion: đưa tài liệu vào an toàn và giữ được nguồn

**Khái niệm**
- *Token* khác *từ* và khác *ký tự*. Ngân sách chunk phải tính bằng tokenizer của model embedding.
- *Provenance*: mỗi đoạn biết mình đến từ trang/đoạn/dòng/hàng bảng nào, để trích dẫn mở đúng chỗ.
- Hai hệ thống (filesystem và SQL, hay SQL và Qdrant) **không có transaction chung**; phải thiết kế thứ tự ghi và đường bù trừ.

**Cách làm trong project**
- **Upload (K-043):** stream theo khối 64 KiB, giới hạn tổng bytes và bytes file (Starlette `max_part_size` chỉ giới hạn field không phải file). Kiểm extension + MIME + chữ ký file. Hash SHA-256 trên bytes gốc, lưu theo UUID. Partial unique index `(workspace, sha256)` chặn trùng kể cả khi hai request đồng thời → đúng 1 response 202 và 1 response 409. Dedup theo workspace (không toàn cục, tránh lộ tài liệu của workspace khác).
- **File + SQL (K-044):** ghi file trước, rồi document → revision → job, chỉ trả 202 sau commit. Rollback thì xóa file; mất xác nhận commit thì đọc lại để quyết định giữ hay dọn; DB không trả lời được thì giữ file và log ID để đối soát.
- **Upload vào thư mục (K-116, 19/11/2026):** multipart nhận thêm một `folder_id` UUID tùy chọn; đăng ký kiểm tra workspace và giữ khóa folder tới commit trong cùng transaction document/revision/job. Lỗi scope sau khi lưu stream đi qua đường dọn file hiện hữu; dedup vẫn theo hash/workspace nên upload trùng ở thư mục khác không âm thầm chuyển tài liệu. Giữ giới hạn tổng request, bytes file và số part, không nhận identity từ form. [API](backend/app/api/uploads.py), [service](backend/app/services/uploads.py), [test](backend/tests/test_document_folders.py).
- **Hồi quy caller eval (K-116):** eval gọi trực tiếp `register_upload`, vì vậy T2 chạy cả suite eval với inference giả. Hai fixture SQL còn pin revision `20261103_rag04` trước T1 nên assertion thất bại khi migrate lên `20261118_folders`; cập nhật đúng revision đã duyệt, giữ kiểm tra schema/cleanup thay vì bỏ assertion hoặc hạ schema để làm test xanh. Không đổi evaluator, nhãn hay metric AI. [Capture SQL](eval/tests/test_runtime_capture_sql.py), [final runner SQL](eval/tests/test_final_runner_sql.py), [kết quả](docs/folders-20261119.md).
- **Parser (K-045):** PyMuPDF 1.28.2, python-docx 1.2.0. Chuẩn hóa hẹp: NFC, gộp khoảng trắng, soft hyphen `U+00AD` → `-` (bug thật: `BM­09`, K-023). Offset tính theo code point trên text đã chuẩn hóa. DOCX không bịa số trang. Giới hạn: 200 trang, 2.000 entry ZIP / 100 MiB (chống ZIP bomb), 2 triệu ký tự, 20.000 block, 5.000 chunk. PDF không có chữ → `needs_ocr`. Parser chạy trong **subprocess** với timeout 60 s vì timeout bằng thread không dừng được code C bị treo. Bảng PDF có kẻ khung và bảng DOCX được tách theo hàng, giữ header.
- **Chunking (K-003, K-046):** tách theo cấu trúc rồi giới hạn 350 token tính cả `passage: `, heading và special token; overlap 50; không gộp xuyên trang hay xuyên heading; cắt ở ranh giới từ. Header lặp lại mang `role=context`, nội dung mang `role=content`. Ví dụ vì sao cần: tách "giảm tối đa 5%" khỏi "trừ khi có phê duyệt" làm câu trả lời mất điều kiện.

**Vì sao, đã loại gì:** cắt theo số ký tự không kiểm được ngân sách token; cửa sổ token cố định dễ cắt ngang điều kiện; lưu bytes trong PostgreSQL làm DB phình; OCR và layout AI hoãn vì CPU và ngân sách 0 USD. PyMuPDF là AGPL, cần xem license trước khi phân phối thương mại.

**Bằng chứng:** fixture thật cho scan, trắng, mã hóa, hỏng, ZIP bomb, NFD, CRLF; fault injection ở flush/commit không để lại rác; corpus 10 tài liệu → 54 block → 14 chunk, chunk dài nhất 162 token (chưa stress giới hạn 512).

**Tự kiểm tra**
1. Ngân sách 350 token tính trên phần nào? → Toàn bộ input embedding: prefix `passage: `, heading, text, special token.
2. Vì sao parser chạy subprocess? → Để kill thật được code native bị treo; thread chỉ ngừng chờ.
3. Hai request upload cùng file cùng lúc, chuyện gì xảy ra? → Partial unique index cho đúng một bản ghi; request kia nhận 409 kèm ID tài liệu đã có.

---

## 3. Embedding và retrieval

**Khái niệm**
- *Embedding* (văn bản → vector để tìm gần nghĩa) và *LLM* (sinh câu trả lời) là hai lựa chọn độc lập; *số chiều vector* khác *context window* (K-002).
- E5 cần prefix theo vai trò: `query:` cho câu hỏi, `passage:` cho đoạn tài liệu (K-030, K-056).
- *Cosine score không phải xác suất đúng.*
- Model ID chưa đủ để tái lập: phải pin **revision** và fingerprint file.

**Cách làm trong project**
- **Model (K-029, K-050):** `intfloat/multilingual-e5-small`, 384 chiều, revision `614241f6…`, fingerprint SHA-256 của 6 file, `trust_remote_code=False`, chỉ đọc cache local (thiếu cache là lỗi, không tự tải). Mean pooling theo attention mask rồi chuẩn hóa L2. `truncation=False`: input > 512 token bị từ chối (để không âm thầm cắt mất điều kiện). Chạy trong một child process lâu dài; timeout 120 s mỗi batch thì kill. Vector NaN, toàn 0 hoặc sai chiều bị từ chối trước khi vào Qdrant. Fingerprint gồm cả pooling/prefix/dtype: hai model cùng 384 chiều vẫn là hai không gian khác nhau.
- **PostgreSQL là nguồn sự thật, Qdrant chỉ tìm ứng viên (K-004):** payload Qdrant chỉ chứa ID; text, tên file, vị trí lấy từ SQL.
- **Hai lớp lọc (K-055):** Qdrant lọc workspace + generation + index version; sau đó SQL đọc lại ứng viên để kiểm `ready`/active/lifecycle hiện tại. Nếu chỉ lọc sau retrieval, vector cũ hoặc ngoài quyền có thể chiếm hết suất ứng viên.
- **Phạm vi thư mục (K-117, 03-T3):** SQL xác minh toàn bộ folder thuộc workspace rồi resolve document ready trong hợp các folder, giao với document IDs tường minh. Giữ validation lifecycle của document IDs trước khi lấy giao; scope sai không bị che bởi kết quả rỗng. Gửi generation đã resolve vào bộ lọc Qdrant, không nhân bản folder payload hoặc reindex khi chuyển thư mục. Query mới đọc lại SQL; snapshot không phải quyền truy cập theo folder. [Retrieval](backend/app/services/retrieval.py), [test tích hợp](backend/tests/test_folder_scope.py).
- **Tham số:** candidate 20, top 5, cosine, **không có ngưỡng score**. Transaction đọc/auth kết thúc trước khi gọi model hay Qdrant. Model nạp lazy khi có tài liệu hợp lệ; đang bận thì trả 429 thay vì xếp hàng vô hạn.
- **Mã lỗi theo scope:** ID ngoài quyền hoặc không tồn tại → 404; tài liệu của mình chưa ready → 409; đang xóa → 410; lỗi kỹ thuật → 503 `retrieval_unavailable`.
- **Mở nguồn an toàn (K-057):** kiểm workspace/status trước khi đọc file; chỉ phục vụ revision active; PDF trả bytes gốc, TXT/MD trả `text/plain` + `nosniff`, DOCX trả text đã trích; `no-store`, CSP sandbox, tên file được làm sạch, path phải nằm trong storage root; checksum sai hay file mất → 410.

**Vì sao, đã loại gì:** BGE-M3 hoãn vì RAM trống ít và chưa có cache; hybrid/reranker hoãn để không đổi nhiều biến một lúc (K-009); pgvector đáng cân nhắc nhưng spec đã chọn Qdrant để học retrieval.

**Bằng chứng (K-059, dev 15 câu):** Recall@1 = 11/13, Recall@3/@5 = 13/13, MRR = 0,923; latency p50 83 ms. Hai câu "không có đáp án" có top score 0,845 và 0,838, *cao hơn* top score thấp nhất của câu có đáp án (0,843) → **không ngưỡng nào tách được**, nên giữ cutoff None và để bước trả lời quyết định từ chối.

**Tự kiểm tra**
1. Vì sao không đặt ngưỡng cosine để từ chối trả lời? → Số đo cho thấy điểm của câu không có đáp án chồng lên câu có đáp án; cosine không phải xác suất.
2. Vì sao payload Qdrant chỉ chứa ID? → Để mọi thứ người dùng thấy đều đọc lại từ SQL, nơi quyết định quyền và trạng thái hiện tại.
3. Đổi model embedding cần làm gì? → Collection/fingerprint mới và reindex toàn bộ; không chỉ đổi tên model trong `.env`.

---

## 4. Context, sinh câu trả lời và trích dẫn

**Khái niệm:** ba lớp kiểm tra khác nhau (K-006):
- *Schema hợp lệ*: JSON đúng cấu trúc.
- *Citation hợp lệ*: ID có trong context đã gửi.
- *Faithfulness*: nguồn thật sự hỗ trợ câu nói đó. Ví dụ E1 nói "tối đa 5%" nhưng model viết "giảm 10% [E1]": hai lớp đầu đạt, lớp ba sai.

**Cách làm trong project**
- **Ngân sách token phải theo tokenizer của LLM (K-062):** đếm bằng `countTokens` native của Gemini trên toàn request (system, câu hỏi, khung evidence, schema), không dùng tokenizer E5 hay `len/4`. Evidence tối đa 4.000; output tối đa 800 (gồm thinking); margin 256; trần app 32.768. Chunk giữ nguyên: quá lớn thì bỏ và xét chunk sau. ID `E1…` cấp **sau** khi đóng gói xong.
- **Output có kiểu (K-063):** Pydantic strict, `extra=forbid`, tối đa 12 claim × 1.000 ký tự, ID phải thuộc final context. `grounded` phải có claim; `partial` phải nêu phần thiếu; `insufficient_evidence` có claims rỗng; mâu thuẫn phải là `partial` với ≥ 2 evidence. Model chỉ thấy câu hỏi và ID/text evidence; tên file, vị trí, URL do backend dựng từ SQL.
- **Repair tối đa 1 lần** trên cùng context; sai lần hai → 502. **Không** xóa citation sai rồi giữ kết luận (kết luận khi đó mất chứng cứ).
- **Deadline và lỗi (K-065, K-105):** HTTPX timeout theo phase không chặn tổng thời gian, nên bọc `asyncio.timeout`. Mỗi lời gọi tối đa **60 s** (trước 13/11 là 120 s), cả câu hỏi tối đa 150 s. Lỗi kỹ thuật → 503/504, chỉ thiếu bằng chứng thật mới là `insufficient_evidence` (200). Lỗi provider giữ mã `model_unavailable` kèm `details.reason`: `quota` (429), `overloaded` (5xx), `rejected` (4xx khác), `network`. Không tự retry.
- **Idempotency và đồng thời (K-064):** hash gồm câu hỏi đã trim + session + filter + mode + top-k; unique `(session, client_request_id)`; partial unique cho run đang chạy → mỗi session tối đa 1 câu đang chạy. Không giữ lock khi gọi model. Lúc publish: khóa tài liệu theo thứ tự UUID, kiểm tra lại, ghi message + citations + completed trong 1 transaction. Mất xác nhận commit thì replay tìm thấy kết quả đã lưu, không gọi model lần hai.
- **Folder snapshot/replay (K-117):** hash thêm tập folder đã sắp xếp; chỉ thêm khi không rỗng để request cũ vẫn replay sau cập nhật. Config giữ `filters` cũ, thêm `folder_ids` và `resolved_document_ids` từ retrieval thành công, kể cả scope rỗng; ID đã resolve không phải final hits. Replay không resolve lại folder vì di chuyển là metadata, chưa phải đổi quyền; nguồn vẫn được revalidate theo ready/revision/generation/deletion như trước. Thay hash của cả request không chọn folder sẽ phá retry run cũ; lưu folder ở Qdrant sẽ tạo bài toán đồng bộ chưa cần. [Chat](backend/app/services/chat.py), [contract](SME_Knowledge_Copilot_RAG_Specification.md#88-session-query-run-và-câu-hỏi-nối-tiếp).
- **Prompt injection (K-099):** tài liệu được bao bằng delimiter, model không có công cụ. Khi test, phải **chứng minh nội dung tấn công thực sự nằm trong context gửi đi** trước khi kết luận model "đã bỏ qua" nó.

**Tự kiểm tra**
1. Vì sao không dùng tokenizer E5 để tính ngân sách cho Gemini? → Mỗi model có tokenizer riêng; ngân sách phải đúng với model nhận request.
2. Model trả citation `E99` không có trong context, xử lý thế nào? → Repair 1 lần; vẫn sai thì 502, không giữ claim.
3. Vì sao lỗi 429 của Google không trả cho người dùng là 429? → 429 của app dành cho "app đang bận" (`model_busy`); lỗi quota provider là `model_unavailable` + `reason: quota`.

---

## 5. Worker, đồng thời và tính bền vững

**Khái niệm**
- *Lease*: quyền xử lý tạm thời có hạn, gia hạn bằng heartbeat.
- *Generation*: mỗi lần thử có không gian dữ liệu riêng.
- *Fencing*: worker mất lease không được ghi nữa.
- *Idempotent* ≠ *exactly-once*. `SKIP LOCKED` chỉ giảm tranh chấp row, không tự có lease hay retry (K-005).

**Cách làm trong project**
- **Queue trong PostgreSQL (K-049):** claim bằng `FOR UPDATE SKIP LOCKED` trong transaction ngắn; khóa document trước job theo thứ tự cố định; không giữ lock khi inference. Heartbeat 15 s, lease 60 s theo đồng hồ DB. Lease token + generation dùng để fence mọi lần ghi (stage, persist, publish, fail). Point ID = UUIDv5(generation, chunk), ổn định trong một attempt.
- **Kiểm thử heartbeat bằng trạng thái đã commit (K-109):** giữ fake inference bằng `Event`, đọc lease qua session mới và chờ hai giá trị tăng liên tiếp với deadline `monotonic` 10 s. Lease 30 s chỉ áp dụng trong test này để giảm phụ thuộc lịch CPU; heartbeat vẫn 0,2 s. Lease còn hạn không đủ chứng minh heartbeat hoạt động: phải quan sát gia hạn khi inference chưa được thả, kiểm tra lấy được khóa document `NOWAIT`, rồi worker hoàn tất. So hạn lease với đồng hồ PostgreSQL, tránh lệch giờ host/container. Xem [test](backend/tests/test_worker.py) và [report 00-T1](docs/housekeeping-20261115.md#00-t1--ổn-định-test-heartbeat).
- **Publish nguyên tử qua hai hệ thống (K-051):** đóng băng manifest (ID, số lượng, hash) trước khi embed → upsert `wait=true` → scroll cả generation so đúng ID/số lượng/payload → **một transaction SQL** đặt revision ready + active generation + job completed. SQL là nơi quyết định.
- **Retry (K-052):** tối đa 3 lần, backoff mũ 5 s → 60 s có jitter; chỉ lỗi tạm thời tự retry (lỗi parse, OCR, config là vĩnh viễn); admin retry thủ công khi `retryable=true`. Sweeper mỗi 60 s dọn generation không active và không được trích dẫn, sau thời gian chờ ≥ 1 giờ.
- **Ràng buộc ở DB (K-038):** partial unique chặn upload trùng, 2 job active cùng loại, 2 câu hỏi chạy cùng session; composite FK ép scope (người tạo + workspace, revision + document). DB **không** chứng minh được đủ vector hay text đúng; phần đó do manifest và kiểm tra.
- **Cleanup sau xóa (K-070):** dùng lại lease/heartbeat/backoff; xóa vector theo filter `workspace AND document` với `wait=true` rồi kiểm tra rỗng; xóa file kiểm path chuẩn, từ chối symlink. Sweeper xóa lại vector của tài liệu đã xóa để xử lý upsert đến muộn: lease không hủy được một HTTP request đã rời process.
- **Đồng bộ test late-upsert (K-116, bổ sung được duyệt 19/11/2026):** test cũ chạy cleanup ngay sau delete trong khi heartbeat cũ có thể đang giữ khóa document; `SKIP LOCKED` được phép bỏ qua row và trả None, nên claim lần đầu không phải bảo đảm. Test nay chờ Event khi `touch` đã ném `LeaseLost` ra ngoài SQL session trước khi cleanup; vẫn giữ upsert bị chặn, worker mất lease và reconciliation xóa late points. Không thay production queue/timeout, không thêm sleep hoặc retry che lỗi. Chưa chọn tắt heartbeat vì sẽ mất tình huống concurrency cần kiểm chứng. [Test](backend/tests/test_deletion.py), [kết quả và giới hạn](docs/folders-20261119.md).

**Vì sao, đã loại gì:** FastAPI `BackgroundTasks` không bền qua restart; Redis/Celery thêm hạ tầng chưa cần; distributed transaction vượt khả năng hạ tầng.

**Bằng chứng:** hai claim không bao giờ cùng sở hữu một job; kill process thật sau batch Qdrant đầu rồi restart → generation mới đủ point, token cũ bị từ chối; test barrier dừng worker đúng ở upsert/count/generate rồi cho delete chen vào (K-071).

**Tự kiểm tra**
1. Worker A hết lease nhưng vẫn đang embed; điều gì ngăn A ghi đè kết quả của B? → Fencing bằng lease token + generation ở mỗi lần ghi.
2. Vì sao không publish từng batch vector? → Query sẽ thấy một tài liệu chỉ có một phần nội dung.
3. Vì sao sweeper phải xóa lại vector của tài liệu đã xóa? → Một upsert đã gửi trước khi mất lease có thể đến Qdrant sau khi cleanup chạy.

---

## 6. Xóa tài liệu và quyền riêng tư

**Khái niệm:** ẩn nút trên UI không phải phân quyền (K-008). Xóa an toàn = **chặn trước, dọn sau** (soft-disable + durable cleanup), không phải transaction phân tán.

**Cách làm trong project**
- **Một transaction SQL khi xóa (K-068):** khóa document, chuyển `deleting`, tăng `lifecycle_version`, bỏ con trỏ active, hủy lease ingest, che các câu trả lời liên quan, tạo cleanup job. Mốc commit là mốc từ đó câu hỏi mới không dùng nguồn này. Câu hỏi đang chạy dùng nguồn này → `failed/source_changed` (409).
- **Che theo context đã dùng, không chỉ theo citation:** câu trả lời có thể chịu ảnh hưởng của đoạn được gửi cho model mà không được cite, kể cả câu từ chối trả lời (K-068, K-092).
- **Tối thiểu hóa dữ liệu (K-069):** trace trong SQL chỉ lưu ID, version, hash và offset; prompt chỉ nằm trong RAM. `SourceCheckedProvider` kiểm tra lại SQL **trước mỗi lời gọi**, kể cả `countTokens`, vì `countTokens` cũng gửi text ra ngoài.
- **Lịch sử chat (K-040, K-105):** mỗi lần đọc lịch sử đều kiểm tra lại SQL hiện tại; nguồn không hợp lệ thì che nội dung. Chủ phiên xóa cuộc trò chuyện là **xóa hẳn** citations → messages → runs → session (soft delete buộc mọi truy vấn thêm điều kiện, và không bất biến nào cần giữ). Đang có câu hỏi chạy → 409.
- **UI:** panel nguồn đọc lại mỗi lần hiển thị, gặp 404/409/410 thì xóa nội dung; không cache đoạn trích để "xem offline" (K-079). Từ 13/11, khi quay lại tab UI tải lại lịch sử **ở nền** thay vì xóa trắng; bất biến thật vẫn ở backend (K-105).

**Tự kiểm tra**
1. Vì sao không chỉ xóa vector trong Qdrant? → Text vẫn còn trong SQL, file và lịch sử; cleanup có thể dở dang; worker cũ có thể ghi lại.
2. Vì sao kiểm tra nguồn trước cả `countTokens`? → Lời gọi đó cũng gửi nội dung tài liệu ra provider.
3. Cam kết cứng của thao tác xóa là gì? → Mọi câu hỏi bắt đầu sau commit xóa không dùng nguồn đó; câu đang bay bị chặn ở bước publish.

---

## 7. Xác thực và phân quyền

**Cách làm trong project**
- **Mật khẩu khác token (K-039):** mật khẩu do người chọn có entropy thấp → Argon2id (chậm, tốn bộ nhớ, có salt). Token là 32 byte ngẫu nhiên (~256 bit) → chỉ cần lưu SHA-256. Opaque token thay JWT (không cần quản lý secret/rotation); đổi lại mỗi request tra DB. TTL 1 giờ; role và `is_active` đọc lại mỗi request. User không tồn tại vẫn verify một dummy hash (chống dò user qua thời gian). Lỗi luôn là 401 chung.
- **Phân quyền theo tài nguyên (K-040):** scope lấy từ token, không từ body. Tài nguyên ngoài workspace hoặc không tồn tại → **404** (không lộ sự tồn tại); thiếu quyền → 403; chưa đăng nhập → 401. Session gắn chủ, admin không bypass.
- **Envelope:** `{data, request_id}` / `{error: {code, message, details}, request_id}`, header `X-Request-ID`, `Cache-Control: no-store`. Không echo input hay log traceback/tham số SQL.
- **Seed (K-041):** ID cố định cho `demo.admin`/`demo.member`, mật khẩu đọc từ `.env` (12–128 ký tự, hai tài khoản phải khác nhau), một transaction, chạy lại không reset mật khẩu hay nâng quyền.
- **Logout (K-105):** `POST /auth/logout` thu hồi **đúng token đang gửi**; tab/máy khác vẫn đăng nhập.
- **Thư mục theo workspace (K-115, 18/11/2026):** trước 03-T1 chưa có phân loại; từ 03-T1, `folders` có unique index `(workspace_id, lower(name))` để chống tên trùng cả khi request đồng thời; FK kép creator/workspace và folder/workspace chặn dữ liệu chéo scope ngay tại PostgreSQL. FK đơn `ON DELETE SET NULL` chỉ đổi `folder_id`, tránh vô tình NULL cả `workspace_id` nếu đặt SET NULL trên FK kép. API member chỉ đọc, admin ghi; chỉ lỗi unique index tên được đổi thành 409, lỗi DB khác vẫn là lỗi kỹ thuật.
- **Xóa thư mục khác xóa tài liệu (K-115):** API khóa folder `FOR UPDATE` rồi chặn xóa khi còn bất kỳ document row nào, kể cả tombstone. Số tài liệu ready chỉ phục vụ hiển thị, không dùng để quyết định thư mục rỗng. Cách này không xóa dây chuyền; FK SET NULL bảo vệ dữ liệu khi có thao tác trực tiếp ở DB. Đổi lại tombstone vẫn chặn xóa folder; nếu cần quy tắc chỉ tính tài liệu còn sống phải chốt contract/test riêng. [Service](backend/app/services/folders.py), [test](backend/tests/test_folders.py), [migration test](backend/tests/test_folder_migration.py).
- **Gán và lọc tài liệu (K-116):** `PATCH /documents/{id}` admin nhận UUID/null để chuyển/bỏ phân loại; list/detail/PATCH trả `folder_id`. Scope sai trả 404; nguồn trong workspace đã xóa trả 410. Gán giữ `FOR KEY SHARE` trên folder đích rồi `FOR UPDATE` trên document, dùng `populate_existing` để đọc lại lifecycle sau chờ khóa thay vì tin object ORM cũ; không đổi revision/generation/job. FK kép tiếp tục chặn update chéo workspace ở DB. Lọc list là SQL trước limit, chưa phải search/chat scope (T3). Chỉ check-then-update không khóa có race với delete; khóa folder `FOR UPDATE` cho mọi lần gán sẽ tuần tự hóa không cần thiết. Chọn key-share để các lần gán cùng folder vẫn chạy song song; xem lại khi có bulk move hoặc chính sách folder mới. [Service](backend/app/services/documents.py), [test](backend/tests/test_document_folders.py), [report](docs/folders-20261119.md).
- **Phía client (K-078):** token theo tab trong `sessionStorage`; client kiểm token trước và sau khi đọc response để response 401 của token cũ không đăng xuất token mới.

**Tự kiểm tra**
1. Vì sao token chỉ cần SHA-256 mà mật khẩu cần Argon2id? → Token đã đủ ngẫu nhiên; mật khẩu thì không, nên cần hash chậm để chống dò.
2. Vì sao tài liệu của workspace khác trả 404 thay vì 403? → 403 xác nhận tài nguyên tồn tại.
3. Tên database trong `CREATE DATABASE` có dùng bind parameter được không? → Không, đó là identifier; dùng `psycopg.sql.Identifier` (K-015).

---

## 8. Đánh giá (evaluation)

**Khái niệm (K-007, K-025)**
- **Retrieval:**
  - *Hit@K*: có ít nhất một bằng chứng trong top K.
  - *Recall@K*: tỉ lệ nhóm bằng chứng được tìm thấy.
  - *All-evidence*: đủ mọi nhóm.
  - Ví dụ câu cần 2 nhóm mà tìm được 1: Hit = 1, Recall = 1/2, All-evidence = 0.
  - *MRR*: nghịch đảo hạng đầu tiên có nhóm hoàn chỉnh.
- **Abstention (từ chối trả lời):**
  - *Precision*: các lần từ chối có đúng không.
  - *Recall*: các câu thật sự thiếu nguồn có được từ chối không.
  - *False-abstention*: tỉ lệ từ chối nhầm câu có đáp án.
  - Lỗi kỹ thuật **không** tính là từ chối đúng.
- **Đánh giá retrieval trước generation.** *Oracle context* (đưa thẳng gold vào model) là công cụ chẩn đoán: vẫn sai thì lỗi ở prompt/schema/model, không ở retriever (K-066).

**Cách làm trong project**
- **Dữ liệu (K-022, K-023, K-027):**
  - 10 tài liệu giả lập tiếng Việt và 45 câu hỏi: 15 dev, 30 test; 6 câu không có đáp án.
  - Gold bám **nguồn canonical** (block, vị trí, quote), không bám chunk UUID, vì chunk đổi khi đổi cấu hình.
  - Chia dev/test theo *họ câu hỏi* để paraphrase không rò sang test.
  - Hai người duyệt độc lập; publish snapshot bất biến `reviewed-v1` có hash.
  - **Corpus v2 (kế hoạch, K-107):** 14 tài liệu của một công ty hư cấu, viết như văn bản thật (dài, có bảng, phiên bản mâu thuẫn, mã định danh, email không dấu, PDF scan). Mọi con số quan trọng nằm trong *fact registry* làm nguồn sự thật cho cả tài liệu lẫn gold. Spec: [01-corpus-v2-spec.md](docs/roadmap/01-corpus-v2-spec.md).
  - **Builder corpus v2 (K-111, 01-T2a):** seed dùng block có cấu trúc và fact tag; DOCX giữ `Heading N`, `Table Grid` và header/context qua parser. Ghim core properties, thứ tự và timestamp ZIP; PDF dùng PyMuPDF Story, font tiếng Việt qua tham số, tự xuống trang và bảng có đường kẻ để `lines_strict` nhận. Manifest ghi hash file/seed/font và version thư viện; preflight mọi đầu ra, từ chối khác byte. Chọn thư viện hiện có thay vì soạn tay Word (khó tái tạo) hoặc thêm reportlab (chưa cần dependency mới); xem lại nếu bảng/layout phức tạp vượt khả năng Story. Người dùng duyệt D03 làm chuẩn, giữ nguyên hash; D02/D04/D05 đã viết, tổng 4 tài liệu → 173 block → 50 chunk E5 local. Bản review tách `.cache/`, bản chính ở `eval/datasets/corpus_v2/`; khi mở rộng, build output mới rồi kiểm tra diff trước khi cập nhật có chủ ý. Đây là kiểm chứng corpus/parser, chưa phải metric retrieval hoặc human review nhãn. Xem [report](docs/corpus-v2-20261115.md).
  - **Schema câu hỏi v2 (K-110, đã kiểm chứng cấu trúc):** `dataset_version: "v2"` phân biệt split `dev2/test2`, `slice` chia 9 nhóm đánh giá mà vẫn giữ `question_type`. Chỉ `follow_up` có `history` bắt buộc không rỗng, mỗi lượt có `role/content`, kết thúc bằng `assistant`; câu hiện tại nằm riêng ở `question`. Metadata v1 có thể để nguyên, không viết lại snapshot đã khóa. Validator kiểm tra cấu trúc/gold và chống rò rỉ giữa split; không chứng minh nhãn đúng hoặc tự duyệt thay con người. Chi tiết: [contract](eval/README.md#schema-câu-hỏi-v2--01-t1), [test](eval/tests/test_dataset.py), [report](docs/eval-v2-20261115.md).
- **Chấm khớp bằng chứng (K-058):** các quote thay thế trong một nhóm là OR, các span dựng một quote là AND, các nhóm cần cho câu trả lời là AND; span hợp trên cùng block, phủ ≥ 80% là đạt; lệch mapping thì fail, không loại câu khỏi mẫu số. Remap gold không fuzzy match (K-047).
- **Mở rộng corpus T2b (K-112, đã viết và kiểm chứng artifact):** D01 và D07 mỗi file 10 trang, D06 7 trang có bảng mã, D08 Markdown có bảng; cộng T2a/b là 8 tài liệu, 109.118 ký tự parser, 531 block, 134 chunk local E5, tối đa 349 token. SLA ở trang 7 D07 tạo bằng chứng nằm sâu giữa điều khoản khác; D01 giữ phép 2025 để đối chiếu D02, không làm đồng nhất hai phiên bản. Markdown từ seed giữ nguồn `line_range`/header context và UTF-8/LF thay vì soạn file rời dễ drift hoặc thêm thư viện chưa cần thiết; TXT/scan chờ T2c. Chuẩn hóa so PDF bằng đúng `parsing.normalize` (NFC/whitespace/soft hyphen), vì glyph giống nhau có thể có code point khác; kiểm tra mọi đoạn/cell và ảnh, không chỉ số trang. Header cột mã D06 đủ rộng giúp mã không bị ngắt dòng. Hai build cuối và bản chính khớp byte, giữ nguyên D02–D05; chưa human review tài liệu mới hoặc benchmark retrieval. [Report](docs/corpus-v2-20261115.md#01-t2b--d01-d06-d07-d08), [test](eval/tests/test_corpus_v2.py).
- **Chốt corpus T2c (K-113, đã viết và kiểm chứng):** đủ 14 file, 35 fact; 12 file text → 129.547 ký tự, 667 block, 177 chunk local E5 (max 349); hai PDF ảnh một trang không text/font, production parser trả `needs_ocr`, nên có 0 chunk đến khi làm OCR. D09 có 16 cặp hỏi đáp; D10 giữ đề xuất nâng ngưỡng chưa ban hành, D11 giữ email ASCII không dấu trừ notice bắt buộc; D12 có bảng tiền công/phụ phí/chiết khấu và F-BG-01..03; F-SCAN-01..06 khóa dữ kiện scan cho giai đoạn sau. Raster hóa 150 dpi bằng PyMuPDF có sẵn thay vì thêm dependency hoặc để text ẩn; kiểm tra pixel ảnh nhúng với nguồn và kiểm tra `needs_ocr` bảo đảm không vô tình đi qua text layer. Các ô xanh chỉ mô phỏng giấy đã điền, chưa là benchmark chữ viết tay. D12 cần ngắt Story trước đoạn thủ tục cuối để tránh dải nền bảng lạc sang trang sau; D10 dùng phân trang tự nhiên để đủ 2 trang. Hai build cuối và canonical khớp byte, giữ nguyên D01–D08; nguồn đúng fact và chủ đề unanswerable được kiểm tra cả dạng không dấu. Backend 316/316, eval 443/443 (76 corpus) và Ruff đạt; chưa human review/nhãn/baseline v2; không suy metric retrieval từ số chunk hoặc test phần mềm. [Report](docs/corpus-v2-20261115.md#01-t2c--d09d14-chốt-corpus), [builder](eval/build_corpus_v2.py), [test](eval/tests/test_corpus_v2.py).
- **Draft nhãn v2 (K-114, 01-T3):** 72 câu/9 slice, 29 dev2/43 test2; giữ cùng family, fact cả history, block parser và trang scan ở cùng split để tránh một câu đổi cách hỏi nhưng lộ nguồn sang test. Gold text có vị trí/offset thật, map bằng `map_quote` và kiểm tra đủ content coverage qua chunk; registry tag là nguồn xuất xứ, chưa chứng minh nhãn đúng ngữ nghĩa. Scan vẫn `needs_ocr`; gold trích từ seed trên trang ảnh chỉ để người duyệt đối chiếu, không tạo parser spans/chunks. Dùng builder draft riêng thay vì nới guard reviewed của v1 hoặc thêm text ẩn vào scan; đánh đổi là T4 phải áp dụng review/remap trước publish, 08 phải map OCR. Hai người duyệt độc lập, ≥22/72 câu viết lại, mọi phiếu ban đầu pending; preflight tất cả artifacts bảo vệ phiếu đã sửa. [Gói review](eval/datasets/draft-v2/worksheet.md), [contract](eval/README.md#gói-draft-câu-hỏi-v2--01-t3), [report](docs/eval-v2-draft-20261118.md).
- **Đóng gate draft (K-123, 23/11/2026):** merge main để nhận bản sửa test 00-T5 thay vì sửa pipeline eval hoặc bỏ gate. Backend full 418/418 và eval full 464/464 đạt nối tiếp trên bản merge; Ruff đạt. T3 hoàn tất (01 = 5/7), còn human review/T4 vẫn chờ; gói draft giữ nguyên byte. Đây là kiểm chứng phần mềm, chưa là baseline chất lượng v2. Lỗi ngày 18/11 ở K-114 vẫn giữ làm lịch sử. [Bằng chứng và giới hạn](docs/eval-v2-draft-20261118.md#23112026--đóng-gate-backend-01-t3).
- **Kỷ luật chạy model thật (K-086 → K-097):**
  - **Ledger trước khi gọi:** SQLite `BEGIN IMMEDIATE` giữ chỗ trước mỗi request, không hoàn lại khi mất response (fail-closed).
  - **Pacing:** cửa sổ 61 s, ≤ 12 request, cách nhau ≥ 5,1 s.
  - **Held-out chạy một lần sau khi đóng băng cấu hình:** không tune trên test, không retry câu lỗi. Một lần chạy bị ngắt thì dùng *continuation* giữ allowance, ghi rõ là hai phiên.
  - **Người chấm:** hai người chấm độc lập trên phiếu riêng; giữ bất đồng.
- **Ranh giới bằng chứng (K-080, K-090, K-098):** test phần mềm ≠ đo chất lượng ("91 eval test" không phải "91 câu đúng"); smoke tương thích ≠ benchmark; acceptance là "đạt theo phạm vi bằng chứng đã ghi".

**Bằng chứng chính:** xem mục 12.

**Tự kiểm tra**
1. Vì sao báo 29/30 thay vì 29/29? → Mẫu số là 30 câu đã lên kế hoạch; câu lỗi provider vẫn tính.
2. Vì sao gold không bám chunk UUID? → Đổi chunk size hay generation thì UUID đổi dù dữ kiện không đổi.
3. Vì sao phải đo context thật đã gửi chứ không suy từ citation? → Suy từ citation làm sai mẫu số faithfulness và giấu lỗi ở bước đóng gói context (K-088).

---

## 9. Frontend và trải nghiệm người dùng

**Nguyên tắc chính:** UI phải **trung thực với contract** (K-081).
- API không có phân trang thì không vẽ phân trang giả.
- API không stream thì không giả hiệu ứng gõ chữ.
- Không suy % tiến độ từ thời gian.
- Đồng hồ chờ là thời gian thật, kèm khoảng thường gặp (K-105).
- Tiến độ ingest lấy từ `stage` và số chunk mà worker ghi.

**Cách làm trong project**
- **Stack:** React + TypeScript + Vite + Tailwind; context cho identity/sessions/source, hooks cho vòng đời; native `<dialog>`.
- **UI v2 (K-105):**
  - Sidebar trái, trang Lịch sử (nhóm theo ngày giờ Việt Nam), đổi tên/xóa cuộc trò chuyện có xác nhận.
  - Chip phạm vi tài liệu, sao chép câu trả lời kèm nguồn.
  - Font Be Vietnam Pro **tự host** (không gửi request ra Google), bảng màu slate + một màu nhấn #1D4ED8.
- **Hiển thị an toàn (K-079):** text để React escape; không render HTML/Markdown của tài liệu; PDF dùng object URL và thu hồi khi đóng/đăng xuất; request mở nguồn chỉ dựng từ ID + bearer.
- **Phản hồi lỗi:** một hộp lỗi cho mỗi lỗi, câu chữ theo mã lỗi và `details.reason`, có nút "Hỏi lại".
- **Ba lớp bằng chứng UI (K-080):** test jsdom, smoke HTTP thật, và E2E trên trình duyệt thật; không cộng gộp thành "đã nghiệm thu".
- **Thư mục trên UI (K-118, 03-T4):** danh sách Tài liệu gửi `folder_id` tới backend để lọc trước limit 100, thay vì lọc cục bộ có thể bỏ sót tài liệu trong thư mục. Bộ lọc vẫn có mặt khi rỗng; hủy request cũ và bỏ kết quả đến trễ khi đổi thư mục. Admin tạo/đổi tên/xóa, chuyển/bỏ phân loại và upload vào thư mục; member chỉ đọc/chọn scope. Đổi tên và xóa cần xác nhận, lỗi giữ dialog; `ready_document_count=0` không chứng minh thư mục rỗng vì tombstone cũng chặn xóa. [UI](frontend/src/pages/DocumentsPage.tsx), [dialog](frontend/src/features/folders/FolderDialogs.tsx).
- **Scope và phục hồi (K-118):** gửi tối đa 20 folder ID cùng tối đa 50 document ID; backend tính hợp folder rồi giao document, tránh resolve folder từ danh sách UI bị limit. “Tất cả” xóa cả hai filter; mất folder giữ chip/chặn câu hỏi mới thay vì tự mở rộng nguồn. Retry pending vẫn dùng payload/ID gốc; pending cũ thiếu `folder_ids` được chấp nhận. Tên chip tải lại theo ID khi focus hoặc thay đổi trong tab, không dùng tên làm identity. Chưa dùng cache toàn cục hay đồng bộ nhiều tab vì tăng cơ chế invalidation; cân nhắc khi cần realtime hoặc có số đo tải danh sách. [Picker](frontend/src/features/folders/ScopePicker.tsx), [pending](frontend/src/features/chat/pending.ts), [test](frontend/src/features/folders/FolderUI.test.tsx).

**Bài học từ trình duyệt thật**
- **Dialog tự đóng (K-083):** React StrictMode mount → cleanup → mount, còn sự kiện `close` của `<dialog>` được đưa vào hàng đợi; listener mới nhận sự kiện cũ. Sửa: bỏ qua `close` khi dialog vẫn đang mở. jsdom bắn đồng bộ nên test không thấy.
- **Tailwind preflight** đặt `margin: 0` cho `<dialog>` → dialog dính góc; thêm `margin: auto`.
- **Khi người dùng thử thật (13/11):**
  - Hai bong bóng câu hỏi: server lưu câu hỏi trước khi client biết run ID.
  - Spinner và rung khi chuyển tab: `focus` + `visibilitychange` cùng xóa rồi tải lại; thanh cuộn ẩn/hiện làm trang dịch ngang. Sửa bằng debounce + tải nền + `scrollbar-gutter: stable`.

**Tự kiểm tra**
1. Vì sao test jsdom pass mà dialog vẫn lỗi trên trình duyệt? → jsdom bắn sự kiện `close` đồng bộ, trình duyệt thật thì xếp hàng.
2. Mất mạng khi đang chờ câu trả lời, client làm gì? → Giữ nguyên `client_request_id` để hỏi lại trạng thái, không sinh ID mới (K-078).

---

## 10. Vận hành, môi trường và tái lập

**Cách làm trong project**
- **Topology M1, phương án A (K-102):** Compose chỉ chạy PostgreSQL và Qdrant (pin theo **digest**, healthcheck thật: `pg_isready`, `/readyz`); API, worker, frontend chạy trên Windows bằng `start-web.cmd`. Migration và seed là bước riêng. Container hóa đủ chờ lock Torch cho Linux (roadmap [11](docs/roadmap/11-deploy-linux-docker.md)).
- **Dùng `127.0.0.1`, không dùng `localhost` (K-105):** `localhost` có thể phân giải sang `::1` trước; Docker chỉ mở cổng IPv4 nên kết nối có lúc treo. Đổi xong, bộ test backend từ 566 s còn khoảng 320 s.
- **Container chạy ≠ dịch vụ sẵn sàng; tag ≠ digest (K-019).** Trong container, `localhost` là chính container đó (K-020).
- **Launcher (K-084, K-085):** supervisor ẩn cho từng dịch vụ, xác định quyền sở hữu tiến trình bằng command line + executable + PID + thời điểm tạo (không tin PID trong file). Biến môi trường ghi đè dotenv, nên launcher bỏ các override LLM kế thừa; `-NoAI` để chạy không gọi Gemini. Launcher từ chối khởi động khi pytest đang chạy (tránh dùng chung hàng đợi).
- **Dependency (K-018, K-029):** manifest ghi khoảng phiên bản, lock ghi phiên bản đã resolve; tách runtime/dev/worker lock; frontend `npm ci`. Model pin revision + fingerprint.
- **Source ≠ trạng thái runtime (K-074):** Git không mang venv, `node_modules`, volume, weights hay `.env`; máy mới phải khôi phục theo runbook và kiểm fingerprint model.
- **Line ending (K-028, K-101):** `core.autocrlf=true` làm hash theo bytes khác sau commit dù nội dung không đổi; `.gitattributes` đặt `-text` cho dữ liệu đã hash. Release phải nói rõ hash theo bytes hay theo nội dung.
- **DB test an toàn (K-015):** guard fail-closed: driver đúng, host loopback hoặc `db`, tên kết thúc `_test` và khác DB dev, URL không có query string.
- **Migration (K-037):** chỉ bổ sung, không xóa dữ liệu legacy; autogenerate không tự viết backfill/CHECK nên phải review; downgrade có guard từ chối khi đã có dữ liệu RAG.
- **Assertion migration head (K-117):** test eval dùng `ScriptDirectory.from_config(...).get_current_head()` so với `alembic_version`, giữ phát hiện drift nhưng không sửa literal mỗi lần thêm migration. `get_current_head()` cũng báo lỗi nếu có nhiều head; chưa hỗ trợ nhiều nhánh migration. `CLAUDE.md` ghi head source `20261118_folders`, không suy ra DB development đã migrate. [Capture test](eval/tests/test_runtime_capture_sql.py), [runner test](eval/tests/test_final_runner_sql.py).
- **Git (K-061):** quét secret trên **bytes đã stage**; quét theo giá trị thật trong `.env` bắt được mật khẩu tự đặt mà regex bỏ sót (K-104); không force-push.
- **Ngân sách model (K-031 → K-034, K-095):** 0 USD, free tier, không fallback trả phí. Key ≠ billing tier ≠ quota; quota tính theo project (tạo key mới không tăng quota). Quota ngày làm mới lúc 0 giờ giờ Thái Bình Dương (khoảng 15:00 giờ Việt Nam). Chi phí chưa đối soát hóa đơn ghi `null`, không ghi 0.

**Tự kiểm tra**
1. Vì sao pin image theo digest? → Tag có thể bị trỏ sang image khác; digest định danh đúng nội dung.
2. Test pass ở máy cũ có chứng minh máy mới chạy được không? → Không; môi trường runtime phải được khôi phục và kiểm lại.
3. Vì sao `.gitattributes` đặt `-text` cho dataset? → Để autocrlf không đổi bytes của file đã được hash.

---

## 11. Quy trình làm việc của nhóm

- **Xác nhận theo phạm vi (K-011):** mọi thay đổi chờ câu "Thực hiện đi" cho đúng phạm vi đã trình bày; mở rộng phạm vi cần xác nhận mới. Chi tiết: [AGENTS.md](AGENTS.md).
- **Tiến độ theo khối lượng có bằng chứng (K-026):** trọng số cố định theo bước nhân tỉ lệ đầu việc đã có bằng chứng; không tăng % vì thêm docs hay test; % không phải accuracy.
- **Audit trước khi code (K-012):** đừng tin tên bảng hay thư mục; đối chiếu contract với source thật.
- **Ưu tiên bằng chứng chất lượng trước mở rộng tính năng (K-086).**
- **README cho người ngoài nhóm (K-103):** bài toán, tính năng, ảnh, cách hoạt động, kết quả có mẫu số; nhật ký nội bộ để ở PLAN và report.
- **GIF demo có thể tái tạo (K-108):** Edge headless qua CDP và WebSocket của Node 24 quay UI thật; `gifenc@1.0.3` cài riêng trong `.cache/tools/gif/`. Chỉ rút đoạn chờ model và ghi chú ngay dưới GIF. Lưu khung PNG để ghép lại mà không gọi Gemini; nén phần pixel không đổi bằng transparency với disposal 1 để giữ đủ 10 fps. Xem [script](scripts/record_demo_gif.mjs) và [report 00-T4](docs/housekeeping-20261115.md).
- **Sau M1:** việc mới theo [roadmap](docs/roadmap/README.md), mỗi task một đợt xác nhận.
- **Giữ ngữ cảnh giữa các phiên AI bằng file, không bằng trí nhớ (K-107):** spec, fact registry, bảng trạng thái và report cuối task là "bộ nhớ"; phiên mới đọc lại chúng thay vì kéo dài một phiên đến khi context bị tóm tắt.

---

## 12. Các số đo chính (M1)

| Số đo | Giá trị | Điều kiện |
|---|---|---|
| Held-out thành công đầu-cuối | **29/30** (q023 lỗi HTTP 503, vẫn tính) | 30 câu, chạy một lần sau freeze, hai phiên continuation (K-096, K-097) |
| Faithfulness / citation đúng / đầy đủ | 34/34 claim · 36/36 link · 34/34 claim | Hai người chấm, 29/29 khớp, không cần phân xử |
| Từ chối đúng | 4/4 câu không có đáp án, 0/25 từ chối nhầm | Held-out |
| Retrieval held-out | Recall@5 = 1,0 · MRR@5 ≈ 0,98 | 26 câu có đáp án |
| Latency trả lời | p50 ≈ 38,8 s · p95 ≈ 44,9 s · max 45,5 s | Gồm thời gian giãn request của eval; retrieval p50 ≈ 0,59 s |
| Dev retrieval baseline | Recall@1 11/13 · Recall@5 13/13 | 15 câu dev (K-059) |
| Ingest | Cold 1 tài liệu 13,0 s (load model 10,2 s) · warm 10 tài liệu 4,6 s | Máy dev cũ (K-053) |
| Test phần mềm | 316 backend · 277 eval tooling · 49 frontend | 13/11/2026 |
| Chi phí | 0 USD theo cấu hình free tier | Chưa đối soát hóa đơn |

Giới hạn khi trích dẫn số: dữ liệu **giả lập và nhỏ**; không phải độ chính xác trên tài liệu doanh nghiệp thật.

---

## 13. Các bug đáng kể (dùng để kể khi phỏng vấn)

| Bug | Nguyên nhân | Bài học | Mã |
|---|---|---|---|
| Soft hyphen làm lệch gold | PyMuPDF trích `BM­09` | Chuẩn hóa hẹp có test, không nới tới mức gộp `ẹ`/`ệ` | K-023 |
| API trả nhầm job cũ | Hai timestamp trùng nhau | Xếp hạng bằng window function, ưu tiên job active | K-052 |
| Fault injection ở commit không chạy | Service đã flush nên `Session.dirty` rỗng | Test lỗi phải assert lỗi đã thật sự được bơm | K-071 |
| Dự toán 19 lời gọi đếm token, thực tế 21 | File MD có heading riêng → thêm chunk | Dự toán quota theo số chunk thật; giữ nguyên report thất bại | K-067 |
| Ledger SQLite giữ file trên Windows | `sqlite3.Connection` làm context manager không đóng kết nối | Dùng `contextlib.closing` | K-087 |
| `TimeoutError` bị phân loại là lỗi ledger | `TimeoutError` là lớp con của `OSError` | Bắt exception cụ thể trước | K-088 |
| Dialog tự đóng | StrictMode + sự kiện `close` xếp hàng | jsdom không thay được trình duyệt thật | K-083 |
| 96/167 file lệch hash sau commit | CRLF ở working tree, LF trong Git | Ghi rõ hash bytes hay hash nội dung | K-101 |
| Kiểm tra "không có X" luôn pass | Script so trường không tồn tại | Kiểm tra phủ định phải dùng thuộc tính chắc chắn có | K-102 |
| Report ghi sai "đã thu hồi token" | Script bỏ qua status code của request dọn dẹp | Request dọn dẹp cũng phải kiểm kết quả | K-104 |
| Gemini treo 142,8 s, UI hiện hai hộp lỗi | Lời gọi generate chờ hết timeout 120 s | Phân loại lỗi provider, timeout 60 s, một hộp lỗi rõ ràng | K-105 |
| Test treo hơn 10 phút | `localhost` → `::1`, Docker chỉ mở IPv4 | Dùng `127.0.0.1` | K-105 |

---

## 14. Thuật ngữ

| Thuật ngữ | Nghĩa ngắn |
|---|---|
| RAG | Tìm đoạn tài liệu liên quan rồi đưa cho LLM tổng hợp câu trả lời |
| Chunk | Đoạn tài liệu đã cắt theo ngân sách token để embed |
| Embedding | Vector biểu diễn nghĩa của văn bản |
| Dense retrieval | Tìm theo độ gần vector; khác lexical (theo từ khóa) |
| Hybrid / RRF | Kết hợp dense và lexical; Reciprocal Rank Fusion gộp theo hạng |
| Reranker | Model chấm lại top ứng viên chính xác hơn nhưng chậm hơn |
| Grounded / partial / insufficient_evidence | Trả lời đủ nguồn / một phần / chưa đủ bằng chứng |
| Abstention | Hệ thống chủ động từ chối trả lời khi thiếu nguồn |
| Faithfulness | Nguồn thật sự hỗ trợ nội dung câu trả lời |
| Gold evidence | Bằng chứng chuẩn do người duyệt gắn cho câu hỏi eval |
| Held-out / test split | Phần dữ liệu chỉ chạy một lần sau khi đã đóng băng cấu hình |
| Oracle context | Đưa thẳng gold vào model để tách lỗi retrieval khỏi lỗi generation |
| Lease / heartbeat | Quyền xử lý tạm thời có hạn / tín hiệu gia hạn |
| Generation (worker) | Không gian dữ liệu riêng của một lần xử lý tài liệu |
| Fencing | Chặn worker đã mất quyền khỏi việc ghi |
| Idempotency | Gửi lại cùng request không tạo thêm tác dụng phụ |
| Manifest | Danh sách đóng băng (ID, số lượng, hash) dùng để kiểm tra đủ dữ liệu |
| Soft-disable / tombstone | Đánh dấu ngừng dùng trước khi dọn dữ liệu thật |
| Fingerprint | Hash định danh chính xác model/cấu hình/index |
| Fail-closed | Khi không chắc chắn thì từ chối, không cho qua |

### Bảng tra mã K-xxx theo chủ đề

Mức học: **in đậm** = nên đọc chi tiết trong archive; thường = đọc khi cần; *(lịch sử)* = chủ yếu là số liệu tiến độ của một thời điểm.

| Chủ đề | Mã |
|---|---|
| Tổng quan, kiến trúc | **K-001**, **K-004**, K-009 |
| Ingestion | **K-003**, **K-043**, **K-044**, **K-045**, **K-046**, **K-051**, **K-116** |
| Embedding, retrieval, mở nguồn | **K-002**, **K-029**, **K-030**, **K-050**, **K-055**, **K-056**, **K-057**, **K-059**, **K-117**, **K-127**, **K-128**, **K-129**, **K-130** |
| Context, sinh câu trả lời, trích dẫn | **K-006**, K-031, **K-035**, **K-062**, **K-063**, **K-065**, **K-099**, **K-117** |
| Worker, đồng thời | **K-005**, **K-038**, **K-049**, **K-052**, **K-064**, **K-070**, **K-071**, **K-116** |
| Xóa, quyền riêng tư | **K-008**, **K-068**, **K-069** |
| Auth, phân quyền | **K-015**, **K-039**, **K-040**, K-041, **K-078**, **K-115**, **K-116** |
| Đánh giá | **K-007**, **K-022**, **K-023**, K-024, **K-025**, **K-027**, **K-047**, **K-058**, **K-066**, **K-067**, **K-086**, **K-087**, **K-088**, K-089, **K-090**, K-091, **K-092**, **K-093**, K-094, **K-095**, **K-096**, **K-097**, K-098, K-100, **K-130**, **K-131**, **K-132**, **K-133**, **K-134**, **K-136** |
| Frontend, UX | K-076, K-077, **K-079**, **K-080**, **K-081**, K-082, **K-083**, **K-105** |
| Vận hành, môi trường | K-013, K-014, K-016, K-017 *(lịch sử)*, K-018, **K-019**, K-020, K-021, K-028, **K-037**, **K-061**, **K-074**, K-075, K-084, K-085, **K-101**, **K-102**, K-104, **K-117** |
| Model và chi phí | K-031, K-033, K-034, **K-095** |
| Quy trình, tiến độ | K-010, K-011, K-012, K-026, K-032 *(lịch sử)*, K-036, K-042 *(lịch sử)*, K-048 *(lịch sử)*, K-053, K-054, K-060 *(lịch sử)*, K-072 *(lịch sử)*, K-073 *(lịch sử)*, K-103, **K-135**, **K-137** |

---

## 15. Nhật ký quyết định (từ 13/11/2026)

Mỗi mục: **K-số — tiêu đề** · ngày · loại · 2–5 dòng (quyết định, lý do, bằng chứng, link report). Các mục K-001 → K-105 nằm trong [archive](docs/history/knowledge-archive-m1.md); tóm tắt theo chủ đề ở trên.

### K-106 — Tổ chức lại KNOWLEDGE và lập roadmap cho Codex

13/11/2026 · quy trình · đã triển khai.
- KNOWLEDGE cũ (1.558 dòng, 105 mục theo thời gian) khó dùng để học. Chuyển nguyên bản vào `docs/history/`, viết bản này theo chủ đề với câu tự kiểm tra.
- Từ nay ghi mục mới ở đây và cập nhật chủ đề liên quan.
- Roadmap sau M1 ở [docs/roadmap/](docs/roadmap/README.md): mỗi tính năng một file dạng ticket, mỗi task một đợt xác nhận, tiến độ roadmap tính riêng với % của M1.

### K-107 — Corpus v2 giống văn bản thật, có fact registry

15/11/2026 · đánh giá, quy trình · kế hoạch (chưa triển khai).
- Corpus v1 mỗi file chỉ khoảng 500 ký tự và lặp cụm "trong bộ dữ liệu mẫu", nên Recall@5 = 1,0 nói được ít. Corpus v2 là 14 tài liệu của công ty hư cấu "Thiên Lam": văn bản hành chính có Điều/Khoản, 2 tài liệu dài 10–12 trang, bảng kẻ khung, thông báo 2026 mâu thuẫn sổ tay 2025, biên bản chỉ có *đề xuất*, email không dấu, 2 PDF scan.
- **Fact registry** là nguồn sự thật duy nhất: tài liệu chỉ lệch registry ở chỗ cố ý cài bẫy, và T3 lấy gold từ đó. Phương án để Codex tự viết tự do rồi mới trích gold bị loại vì dễ sinh mâu thuẫn ngoài ý muốn.
- v1 và v2 ingest vào workspace riêng khi eval, vì chủ đề trùng nhưng số khác.
- Chia T2 thành 3 phiên Codex, phiên đầu dừng ở 1 tài liệu mẫu để người dùng duyệt văn phong; ngữ cảnh giữa các phiên giữ bằng spec và bảng trạng thái. GIF demo thành task 00-T4, công cụ ghép GIF cài tạm ngoài dependency.

### K-108 — Quay demo từ UI thật, tách quay và ghép GIF

15/11/2026 · công cụ demo, quy trình · đã triển khai và kiểm chứng.
- Chọn Edge CDP + Node 24 và `gifenc@1.0.3` cài trong cache; không thêm Puppeteer/Playwright hoặc dependency vào app. PNG gốc giúp sửa phần ghép ảnh mà không tiêu thêm lượt hỏi model.
- GIF dùng bảng màu và transparency/disposal 1 cho pixel không đổi, giữ thời lượng khung 100 ms; encode toàn ảnh lặp lại vượt giới hạn 5 MB. Video giữ màu tốt hơn nhưng README cần ảnh động xem ngay; cân nhắc video khi cần demo dài hoặc âm thanh.
- Lượt quay đầu gặp `session_busy` khi auto-send trong development StrictMode; backend vẫn hoàn tất. Script chuẩn bị phiên trống trước khi quay và từ chối khung có lỗi; không sửa app trong task này. Xem [script](scripts/record_demo_gif.mjs), [report](docs/housekeeping-20261115.md).
- Bản cuối: 15 s, 960×600, 150 khung/10 fps, 484.047 bytes; giải mã kiểm tra đủ 150 khung. Hai lượt hỏi dùng 2 generation, countTokens suy ra 14; backend lần cuối 316/316 đạt sau hai lỗi setup Qdrant tạm thời đã ghi trong report.

### K-109 — Chứng minh heartbeat bằng lease đã gia hạn

15/11/2026 · kiểm thử worker · đã triển khai và kiểm chứng.
- Ngủ cố định 2,2 s với lease 2 s phụ thuộc lịch thread/DB khi máy bận; thay bằng polling lease đã commit trong lúc fake inference bị chặn, yêu cầu hai lần tăng và timeout rõ ràng. Chỉ tăng lease của test này lên 30 s; giữ logic worker và fixture dùng chung.
- Chỉ tăng thời gian ngủ vẫn dễ chập chờn; mock heartbeat/DB không chứng minh thread thật ghi được PostgreSQL. Chọn quan sát DB thật, chấp nhận test vẫn có giới hạn thời gian và phụ thuộc hạ tầng; xem lại nếu timeout/lock contention còn xuất hiện.
- Đạt 20/20 lượt riêng; tắt heartbeat trong tiến trình kiểm tra âm làm test fail đúng với 0 lần gia hạn. Backend đạt 316/316 ở lượt 2 và 4; lượt 1 lỗi timeout Qdrant, lượt 3 lỗi guard đường dẫn upload (đều đạt khi chạy riêng, chưa sửa nguyên nhân gốc). Ruff đạt; xem [report 00-T1](docs/housekeeping-20261115.md#00-t1--ổn-định-test-heartbeat).

### K-110 — Schema eval v2 giữ tương thích v1 và khóa phạm vi history

15/11/2026 · schema đánh giá · đã triển khai; kết quả kiểm chứng ở [report 01-T1](docs/eval-v2-20261115.md).
- Phân nhánh bằng `dataset_version` trên từng câu: thiếu trường hiểu là v1, v2 bắt buộc có slice và split riêng; giữ guard family/source span để không chuyển gold held-out v1 sang dev2. Giới hạn phủ 9 slice suy ra tối thiểu 68 câu mới, không phải số câu đã tạo hay accuracy.
- Theo contract người dùng duyệt, `history` là danh sách `{role, content}` chỉ cho `follow_up`, không rỗng và kết thúc bằng `assistant`; nội dung/role sai bị từ chối, không sửa ngầm. Danh sách chuỗi mất vai trò người nói; dùng object và validator Python hiện có tránh thêm dependency/schema thứ hai, xem lại khi cần công cụ ngoài Python tiêu thụ schema máy đọc được.
- Test dùng bản sao/fixtures tạm và review `pending`; chưa tạo corpus v2 hay phát hành nhãn. Snapshot v1 được kiểm tra chỉ đọc; các số đo retrieval/generation v2 chờ T5 và đợt model riêng.
- Đạt 115 test schema/validator, toàn bộ eval 367/367 và backend 316/316 ở lượt chạy riêng sau eval. Hai lượt backend trước lỗi setup index Qdrant 2 s; lượt sạch không chứng minh đã sửa nguyên nhân timeout. Chọn chạy suite backend riêng để giảm tải dùng chung, chưa quy kết nguyên nhân cho đồng thời; giữ traceback/kết quả từng lượt trong report.

### K-111 — D03 làm mẫu và sinh corpus T2a có thể tái tạo

15/11/2026 · corpus đánh giá · 01-T2a đã triển khai và kiểm chứng.
- Seed block + python-docx pin core properties/ZIP; PDF dùng Story với font truyền qua tham số và bảng kẻ khung. Preflight/hash ngăn ghi đè artifact; output review riêng giúp mở rộng seed có kiểm soát. Soạn tay khó tái tạo, reportlab cần dependency mới nên chưa chọn; xem lại khi layout phức tạp hơn. [Builder](eval/build_corpus_v2.py), [test](eval/tests/test_corpus_v2.py).
- Mốc đầu 33 test/D03 dừng chờ duyệt; người dùng sau đó duyệt D03, giữ nguyên byte và ghi spec mục 8. D02–D05 hiện có 13 trang, 3 bảng, 173 block, 50 chunk E5 local (tối đa 349 token); thêm F-MH-04 vào registry để cố định mã biểu mẫu. Đây chưa phải nhãn hoặc benchmark AI. [Report](docs/corpus-v2-20261115.md).
- Renderer skill thiếu `pdf2image`; dùng Word sẵn có xuất PDF QA rồi PyMuPDF xem ảnh đủ các trang, không thêm dependency. Test phân trang raw PDF ban đầu vướng NBSP; chuẩn hóa whitespace như parser để kiểm tra đủ nội dung, giữ bằng chứng lượt lỗi/kiểm chứng lại trong report.
- Backend toàn bộ đạt 316/316, eval 412/412 (gồm 45 test corpus mới), Ruff backend/eval đạt. Không gọi Gemini, không chạy lại held-out v1, không tự duyệt nhãn hoặc triển khai T2b/T2c.

### K-112 — Văn bản dài và bảng Markdown trong corpus T2b

15/11/2026 · corpus đánh giá, kiểm thử · đã triển khai; bằng chứng cuối ở [report](docs/corpus-v2-20261115.md#01-t2b--d01-d06-d07-d08).
- D01/D07 viết theo chương có điều khoản riêng, SLA ở trang 7 D07; D06 giữ bảng mã và thêm F-KHO-03, D08 giữ bảng thời hạn. Chống lặp đoạn/câu giúp phát hiện độn chữ cơ học, chưa thay human review; D03 là chuẩn đã duyệt, tài liệu mới chỉ “đã viết”.
- Chọn xuất Markdown từ block seed sẵn có, UTF-8/LF và nguồn dòng ổn định; soạn file rời dễ lệch fact, thêm parser/dependency Markdown chưa cần. Xem lại khi cần cấu trúc bảng phức tạp; hiện không đổi production parser hoặc nhánh PDF/DOCX, TXT/scan thuộc T2c. [Builder](eval/build_corpus_v2.py).
- So toàn văn raw PDF thất bại vì Unicode tương đương/soft hyphen; dùng đúng chuẩn hóa production, vẫn yêu cầu đủ mọi đoạn/chữ ký/cell và giới hạn layout. Cột mã D06 ban đầu ngắt mã, sửa header đủ rộng rồi render lại; ba test PDF cuối đạt. [Test](eval/tests/test_corpus_v2.py).
- Hai build cuối độc lập + rebuild bản chính khớp; D02–D05 giữ byte, cộng dồn 8 file → 531 block → 134 chunk (max 349 token). Đã xem đủ 27 trang PDF mới; backend 316/316, eval 428/428 (61 corpus), Ruff backend/eval đạt. 0 Gemini, chưa có metric retrieval v2 hay nhãn được duyệt.

### K-113 — Corpus đủ 14 tài liệu và scan không có text layer

15/11/2026 · corpus đánh giá, kiểm thử · 01-T2c đã triển khai và kiểm chứng; kết quả cuối tại [report](docs/corpus-v2-20261115.md#01-t2c--d09d14-chốt-corpus).
- TXT giữ nguồn dòng UTF-8/LF và email không dấu; scan render seed 150 dpi rồi chèn ảnh vào PDF mới thay vì giữ text ẩn hoặc thêm thư viện. Kiểm tra toàn bộ pixel, không text/font và đúng `needs_ocr`; xem lại cách mô phỏng khi cần benchmark chữ viết tay/OCR thật. [Builder](eval/build_corpus_v2.py), [test](eval/tests/test_corpus_v2.py).
- Bổ sung F-BG-01..03/F-SCAN-01..06, không đổi fact đã khóa; D10 phân biệt đề xuất 15 triệu với quy định hiện hành. D10 tự phân trang, D12 ngắt Story có chủ ý để tránh dải nền bảng lặp; render lại đủ 6 trang mới cuối.
- Hai build độc lập/canonical khớp, giữ 8 artifact cũ; đủ 14 file, 35 fact, 667 block, 177 chunk/max 349 từ 12 file text, hai scan 0 chunk. Đây chưa là nhãn human review hoặc metric AI; 0 Gemini, chưa triển khai T3.
- Backend cuối 316/316, eval 443/443 (76 corpus), Ruff đạt. Full backend đầu có 1 lỗi barrier 15 s ở test upload đồng thời; chạy riêng và full sau đạt nhưng chưa chứng minh nguyên nhân thời gian đã được sửa. Giữ cả bằng chứng lỗi và lượt đạt trong report, không sửa backend ngoài phạm vi corpus.

### K-114 — Gói draft v2 tách khỏi snapshot reviewed và OCR

18/11/2026 · đánh giá, nhãn và kiểm thử · 01-T3 đã viết gói draft, chưa đóng gate backend; bằng chứng tại [report](docs/eval-v2-draft-20261118.md).
- Builder riêng tái dùng validator từng câu/`map_quote`, giữ guard reviewed v1; 72 câu, 8 mỗi slice, chia 29/43 theo nhóm family/fact/block/trang scan thay vì chia ngẫu nhiên có rò nguồn. [Code](eval/build_questions_v2.py), [seed](eval/seeds/questions_v2.json).
- Text kiểm tra quote/location và đủ content coverage; scan chỉ có gold author seed, vẫn `needs_ocr`/`pending_ocr`, không bịa OCR hoặc chunk. Nới tool v1 hay chèn text ẩn bị loại vì làm mờ bằng chứng đã được duyệt/đã đọc; xem lại tích hợp ở T4/08 sau human review/OCR.
- Worksheet và ba CSV ban đầu pending, cần hai người độc lập và ≥22 câu viết lại; preflight trước mọi ghi bảo vệ phiếu. Test phần mềm chứng minh cấu trúc/mapping/bảo toàn, không là accuracy hoặc nhãn human approved. [Test](eval/tests/test_questions_v2.py).
- Eval full 464/464 (21 test draft), Ruff đạt; backend full hai lần 315/316 cùng lỗi deletion cleanup trả None. Chạy riêng đạt nhưng chưa rõ nguyên nhân; không sửa backend ngoài phạm vi, không tăng số task xong, cần đợt xác nhận riêng cho gate này.

### K-115 — Thư mục dùng SQL scope và hai FK để giữ workspace

18/11/2026 · schema, phân quyền · 03-T1 đã triển khai và kiểm chứng; K-114 đã dùng trên nhánh draft eval, giữ mã riêng để tránh trùng khi merge.
- Chọn unique index `(workspace_id, lower(name))` và composite FK thay vì chỉ check ở service để chặn race/scope sai; chưa dùng `citext` vì thêm extension, chưa thêm Unicode normalization khi contract chưa yêu cầu. FK đơn SET NULL + FK kép scope giữ workspace NOT NULL, không cần SQL đặc thù `SET NULL (folder_id)` trong ORM. [Model](backend/app/models/knowledge.py), [migration](backend/alembic/versions/2026_11_18_1000-20261118_folders_folder_schema.py).
- API xóa khóa folder rồi kiểm tra mọi document row; ready count chỉ hiển thị. Không cascade tài liệu, đổi lại tombstone vẫn chặn xóa; muốn chỉ tính tài liệu sống phải chốt lại contract/test. Downgrade có folder data bị từ chối để tránh mất phân loại.
- Backend **351/351**, gồm **35** test mới; Ruff và Alembic drift check đạt; probe hai transaction xác nhận FK/row lock chặn nhau và dữ liệu probe đã dọn. Chỉ DB test, 0 Gemini/0 USD; chưa triển khai T2–T4, migrate DB development hoặc khởi động lại web. [Report](docs/folders-20261118.md).

### K-116 — Gán thư mục giữ SQL scope, khóa lifecycle và đường bù trừ upload

19/11/2026 · API, đồng thời, kiểm thử · 03-T2 đã triển khai và kiểm chứng, gồm phần bổ sung đồng bộ test cleanup được duyệt riêng.
- Gán/bỏ folder qua admin PATCH, upload tùy chọn và list filter trước limit; metadata trả `folder_id`. Dùng key-share folder rồi khóa/read lại document thay vì check-then-update hoặc khóa độc quyền mọi lần gán; không đổi lifecycle/revision/vector, không reindex. [Service](backend/app/services/documents.py).
- Upload giữ transaction document/revision/job, cleanup file khi scope sai và dedup theo workspace/hash. Hai assertion eval đổi sang revision T1, giữ kiểm tra schema/cleanup; bổ sung được duyệt đồng bộ test late-upsert bằng tín hiệu `LeaseLost` sau nhả SQL lock, không đổi production hoặc metric/inference.
- Backend cuối **385/385**, targeted **86/86** (34 test T2), cleanup chạy lặp **5/5**, eval **443/443**, Ruff backend/eval đạt. Giữ lịch sử lỗi cleanup trước sửa và Qdrant setup timeout trong report, không tuyên bố loại bỏ mọi lỗi timing. 0 Gemini/0 USD; chưa T3/UI/migrate development. [Bằng chứng và giới hạn](docs/folders-20261119.md).

### K-117 — Resolve folder scope bằng SQL và giữ replay tương thích

19/11/2026 · Retrieval, idempotency, kiểm thử · 03-T3 đã triển khai và kiểm chứng.
- Resolve hợp folder rồi giao document IDs trước Qdrant; kiểm tra toàn bộ scope/lifecycle trước khi lấy giao để không che lỗi bằng scope rỗng. Không đồng bộ folder payload hoặc reindex vì SQL đã là nguồn phân loại; cân nhắc lại khi có quyền riêng theo folder. [Code](backend/app/services/retrieval.py).
- Hash folder đã sort, bỏ key mới khi không chọn folder để giữ hash run cũ; config lưu folder và document snapshot sau retrieval thành công. Replay giữ phạm vi lịch sử, nguồn vẫn revalidate; query mới resolve lại. Không hash danh sách document đã resolve vì dữ liệu chuyển folder không được biến retry cùng input thành conflict. [Chat](backend/app/services/chat.py).
- Cleanup upload missing/foreign đã có ở T2; mở rộng test service trực tiếp và kiểm tra cả revision/job, không sửa production khi chưa có lỗi tái hiện. Hai test eval đọc Alembic head qua `ScriptDirectory`, vẫn đối chiếu revision SQL; tránh literal drift khi có migration tiếp theo.
- Backend cuối **418/418** (32 ca scope mới, 1 upload service bổ sung), eval **443/443**, Ruff đạt. Targeted đầu 107/107 trước bốn ca biên bổ sung; full kiểm chứng bản cuối. 0 Gemini/0 USD, chưa UI hoặc migrate development. [Report](docs/folders-20261119.md#03-t3--lọc-theo-thư-mục-khi-search-và-chat).

### K-118 — UI thư mục giữ scope backend và payload retry

19/11/2026 · Frontend, phân loại, phục hồi request · 03-T4 đã triển khai và kiểm chứng tự động.
- Lọc danh sách qua API trước limit; hỏi đáp gửi folder ID thay vì resolve từ 100 document UI. Giữ lựa chọn khi folder mất/lỗi, chặn câu hỏi mới thay vì tự mở rộng scope; pending giữ payload/ID gốc và tương thích bản cũ. [Chủ đề và đánh đổi](#9-frontend-và-trải-nghiệm-người-dùng).
- Native dialog xác nhận đổi tên/xóa, admin ghi/member đọc; ready count không quyết định được xóa. Chưa thêm cache toàn cục/realtime nhiều tab; giữ hook và events theo stack hiện có. [UI và test](frontend/src/features/folders/FolderUI.test.tsx).
- Frontend **74/74** (+25), targeted cuối **21/21**, lint/build/format đạt; backend **418/418**, Ruff đạt. Browser bị công cụ chặn URL policy, chưa kiểm chứng layout/E2E thật; chưa migrate development, không chạy lại eval tooling, 0 Gemini/0 USD. [Bằng chứng và giới hạn](docs/folders-20261119.md#03-t4--ui-thư-mục-tài-liệu-và-phạm-vi-hỏi-đáp).

### K-119 — Migrate development, merge thư mục và ghi nhận test cleanup chập chờn

20/11/2026 · vận hành, quy trình · đã triển khai.
- DB development migrate `20261103_rag04 → 20261118_folders` (không seed, không xóa dữ liệu); smoke API: `/folders` trả rỗng, 10 tài liệu `ready` có `folder_id`. Người dùng kiểm tra UI thư mục trên trình duyệt, đánh giá tạm ổn; `feat/03-folders` merge vào `main`.
- `test_late_upsert_after_delete_is_not_published_and_is_reconciled` fail 2/3 lượt full backend ở 03-T2, chạy riêng đạt. Giả thuyết: `claim` dùng `SKIP LOCKED` trả `None` khi heartbeat đang khóa document. Ghi thành roadmap 00-T5, chỉ sửa test; chạy lại riêng trước khi kết luận lỗi thật.

### K-120 — Test cleanup sau late upsert: poll claim thay vì gọi một lần

20/11/2026 · test, đồng thời · đã triển khai (00-T5).
- **Vấn đề:** `JobQueue.claim` dùng `FOR UPDATE ... SKIP LOCKED`. Khi dòng document đang bị một transaction ngắn khác khóa (ví dụ heartbeat), claim trả `None`. Đây là hành vi đúng: worker thật chỉ việc poll lại. Test cũ coi lần claim đầu tiên trả `None` là lỗi, nên thỉnh thoảng fail khi chạy full suite.
- **Chọn:** helper test `run_cleanup_until_claimed`, poll mỗi 50 ms, tối đa 10 s, giữ nguyên bước chờ event heartbeat của 03-T2.
  - **Phương án khác chưa chọn:** sleep cố định (chậm và vẫn đoán mò); tắt heartbeat trong test (mất đúng race cần kiểm tra); đổi claim sang chờ khóa (sai thiết kế worker, ngoài phạm vi).
- **Đánh đổi:** test chịu được khóa ngắn nhưng vẫn fail nếu job không bao giờ claim được (sau 10 s), nên không che lỗi thật.
- **Kiểm chứng:**
  - Chạy riêng 20/20 đạt.
  - Full backend 2 lượt đều 418/418.
  - Nguyên nhân gốc vẫn là suy luận từ code, chưa có probe khóa.
- **Xem lại khi:** test này fail lại với thông báo "Cleanup job was never claimed". Khi đó cần probe `pg_locks` lúc fail, vì đó có thể là lỗi production.

### K-121 — Hộp xác nhận xóa focus vào nút Hủy

20/11/2026 · frontend, accessibility · đã triển khai (00-T2).
- **Vấn đề:** `<dialog>.showModal()` tự focus phần tử focus được đầu tiên (nút đóng X). Thuộc tính React `autoFocus` chạy lúc commit, **trước** `useEffect` gọi `showModal()`, nên bị ghi đè. Hộp xóa phiên đã có `autoFocus` nhưng thực tế không có tác dụng.
- **Chọn:** prop `initialFocus` (ref) trên `Dialog`, gọi `focus()` ngay sau `showModal()`. Ref được giữ trong một ref khác để effect vẫn chỉ chạy một lần, không phá guard StrictMode.
  - **Phương án khác chưa chọn:** tìm phần tử có `autofocus` trong DOM (ngầm, khó đọc); focus bằng `setTimeout` (chập chờn, có thể nháy focus).
- **Phạm vi:** chỉ các hộp phá hủy (xóa tài liệu, phiên, thư mục). Hộp nhập liệu (upload, đổi tên, tạo) giữ hành vi mặc định.
- **Kiểm chứng:** test giả lập `showModal()` focus phần tử đầu như trình duyệt; bỏ dòng sửa thì test fail. Frontend 79/79. Chưa kiểm tra trên trình duyệt thật.

### K-122 — Kiểm kê legacy Operations: giữ, xóa hay để sau

20/11/2026 · schema, nợ kỹ thuật · đề xuất (00-T3), chưa triển khai.
- **Đo được:** 8 bảng legacy đều 0 dòng trên DB development; không router, service hay frontend nào dùng. Chúng còn trong `models/__init__.py` vì Alembic autogenerate sẽ đề xuất DROP nếu bỏ model mà không có migration chủ đích.
- **Đề xuất:** dọn theo ba nhóm rủi ro tăng dần: C (code chết, không đụng DB) → A (migration drop 8 bảng, dừng nếu có dữ liệu, có downgrade) → B (siết `processing_jobs`/role, chạm worker).
  - **Vì sao không drop ngay:** quy tắc repo cấm tự drop dữ liệu legacy; máy khác có thể còn dữ liệu; bảng job là phần nhạy nhất về đồng thời.
  - **Vì sao không giữ mãi:** schema dư làm khó giải thích kiến trúc khi phỏng vấn và dễ gây nhầm khi viết migration mới.
- **Kiểm chứng:** `grep` theo tên model và đếm dòng `READ ONLY`; giới hạn ghi trong [báo cáo](docs/legacy-inventory-20261120.md).

### K-123 — Đóng gate T3 bằng bản sửa test từ main, giữ nguyên nhãn draft

23/11/2026 · đánh giá, hồi quy · 01-T3 hoàn tất; thay trạng thái gate còn mở tại K-114, giữ lịch sử lỗi.
- Merge `main` (`daabe26`, gồm `7113e2c`) vào nhánh eval, giữ cả K-114 và K-115–K-122. Poll claim 00-T5 phù hợp `SKIP LOCKED`; không chọn bỏ test/chỉ chạy riêng hoặc sửa production để làm gate xanh. Chưa có probe khóa; xem lại nếu poll hết hạn. [Bản sửa](backend/tests/test_deletion.py), [giải thích](#k-120--test-cleanup-sau-late-upsert-poll-claim-thay-vì-gọi-một-lần).
- Backend **418/418**, eval **464/464** chạy nối tiếp, Ruff backend/eval đạt; gói draft giữ nguyên byte, fake inference, **0 Gemini/0 USD**. Chỉ nhận frontend từ main, không chạy lại frontend/browser; không có UI mới. [Report](docs/eval-v2-draft-20261118.md#23112026--đóng-gate-backend-01-t3).
- 01 = **5/7**, human review/T4 vẫn chờ; không publish hoặc làm T5. Trọng số hiện tại: M2 **23/42 = 54,76%**, toàn roadmap **23/130 = 17,69%** (tính cả 00-T5), không dùng mẫu số lịch sử 41/129 hoặc suy accuracy từ test phần mềm.

### K-124 — AI duyệt trước nhãn v2, người kiểm phần bị đánh dấu

23/11/2026 · evaluation, quy trình · đã làm bước AI; phần người và tooling T4 chưa làm.
- **Bối cảnh:** gói 72 câu v2 (01-T3) cần hai người duyệt độc lập. Người dùng muốn giảm công. Để AI điền thay phiếu người sẽ làm sai nguồn gốc nhãn, và câu do AI soạn mà AI duyệt dễ cùng bỏ sót một kiểu lỗi.
- **Chọn:** Claude duyệt trước, ghi vào file riêng `eval/datasets/draft-v2/ai-prereview.{csv,md}` với mã `ai-claude-opus-5.5`. Người duyệt 6 câu bị đánh dấu, 10 câu mẫu ngẫu nhiên (seed 20261123) và chọn bản viết lại. Báo cáo ghi đúng cách làm.
  - **Phương án khác chưa chọn:** AI điền phiếu người (sai nguồn gốc); bỏ hẳn bước duyệt (gold không được kiểm); một người duyệt toàn bộ (vẫn tốn 2–3 giờ).
- **Kết quả AI (chưa phải kết quả người):**
  - 0 lỗi dữ kiện.
  - 6 câu cần người quyết: 3 trùng, 2 kém tự nhiên, 1 câu nối tiếp không cần lịch sử.
  - 24 bản viết lại đề xuất.
  - 8 câu "không trả lời được" được xác minh trên toàn bộ text parse của 12 tài liệu.
- **Đánh đổi:** câu AI cho là ổn chỉ được người kiểm qua mẫu, nên lỗi hiếm có thể lọt. Mẫu 10 câu chỉ phát hiện được lỗi xuất hiện thường xuyên.
- **Xem lại khi:** người tìm thấy lỗi trong mẫu (khi đó mở rộng mẫu hoặc duyệt toàn bộ); hoặc 01-T4 cần sửa validator để nhận nguồn "AI duyệt trước".
- **Cập nhật 03/12/2026, kết quả người duyệt:**
  - Cả 72 câu `approved`, 6 câu bị đánh dấu được giữ, chấp nhận cả 24 câu viết lại.
  - Hai phiếu cá nhân giống nhau, nên v2 **không** được mô tả là duyệt độc lập.
  - D1: loại 8 câu scan khỏi điểm chính tới khi có OCR.
  - D2: mô tả "AI-drafted, source-verified questions with human review of flagged items and a random audit sample".
  - Việc còn lại thuộc 01-T4: sửa đáp án v2q020 theo câu viết lại; validator nhận nguồn duyệt này.

### K-125 — Publisher riêng cho reviewed-v2, ghi đúng nguồn gốc nhãn

03/12/2026 · evaluation · đã triển khai (01-T4).
- **Vấn đề:** publisher v1 coi "approved" là hai người duyệt độc lập. Bộ v2 được AI soạn, AI duyệt trước, rồi người ký duyệt. Dùng lại publisher v1 sẽ gắn nhãn `human_reviewed` sai nguồn gốc.
- **Chọn:** script riêng `eval/publish_questions_v2.py`.
  - Manifest `label_status: human_signoff_ai_prereviewed` và `review_basis` ghi đúng cách duyệt.
  - Câu viết lại và đáp án sửa đều giữ bản draft (`draft_question`, `draft_expected_answer`), để truy được thay đổi.
  - Đáp án chỉ được sửa qua `answer_overrides.json`, cho câu đã có bản viết lại, kèm lý do.
  - 8 câu scan nằm trong `excluded_from_primary_score` (D1), không xóa khỏi bộ, vì nhãn vẫn đúng cho khi có OCR.
  - **Phương án khác chưa chọn:** mở rộng publisher v1 bằng cờ (trộn hai chính sách duyệt trong một hàm, dễ nhầm); sửa thẳng `questions.jsonl` của draft (mất dấu draft, phá kiểm tra hash).
- **Builder `--verify`** bỏ qua nội dung ba phiếu duyệt, vì phiếu là input của người, không phải output sinh tự động. Build lại vẫn từ chối ghi đè phiếu.
- **Kiểm chứng:** 13 test publisher (thành công, chạy lại idempotent, 9 trường hợp từ chối); eval 478/478.
- **Giới hạn:** `mapping.json` vẫn mang hash câu draft (gold không đổi). Hai phiếu cá nhân giống nhau, nên v2 không được mô tả là duyệt độc lập.
- **Xem lại khi:** OCR (roadmap 08) cần remap scan → publish `reviewed-v3`; hoặc cần duyệt lại câu hỏi → version mới, không sửa snapshot.

### K-126 — Runner hồi quy v2: dùng lại bộ chấm gold, không sửa runner v1

03/12/2026 · evaluation, retrieval · đã triển khai (01-T5).
- **Chọn:** `eval/regression.py` viết harness riêng (setup, ingest, search, dọn dẹp) và dùng lại `retrieval_gold` cùng `span_metrics`, qua một hàm chuyển đổi mapping v2 sang định dạng v1.
  - **Phương án khác chưa chọn:** refactor `run_retrieval_eval.py` thành thư viện chung (đụng runner đã đóng băng của số liệu M1, rủi ro làm mốc v1 không tái lập được); viết bộ chấm mới (mất các kiểm tra gold lệch dữ liệu ingest đã được chứng minh ở Bước 07).
  - **Đánh đổi:** khoảng 80 dòng setup và dọn dẹp bị lặp. Khi có runner thứ ba thì nên tách chung.
- **Metric:** thêm nDCG@5 (relevance nhị phân theo evidence group, mỗi group chỉ tính một lần ở hạng đầu tiên được phủ đủ) và metric theo slice có mẫu số. Lỗi kỹ thuật tính 0 điểm, không bỏ khỏi mẫu số.
- **`compare`** từ chối khi khác dataset, split hoặc tập câu, để không so sánh hai thứ khác nhau.
- **Kết quả đo (dev2, 22 câu có đáp án, E5-small dense):** R@5 0,841, MRR@5 0,811, nDCG@5 0,785, Hit@5 0,909; no_diacritics R@5 0,667 (2/6 câu trượt hẳn). Ingest 62,5 s, search p50 98 ms. Đây là mốc cho tính năng 02.
- **Xem lại khi:** search API nhận lịch sử hội thoại (roadmap 06, khi đó câu nối tiếp nên gửi kèm lịch sử); có OCR (bỏ loại trừ scan); hoặc chạy `test2` cho một cấu hình đã chốt (cần ngân sách và xác nhận riêng).

### K-127 — Spike từ khóa tiếng Việt: BM25 sparse (Qdrant) thắng `ts_rank_cd` (PostgreSQL)

03/12/2026 · retrieval, evaluation · **đề xuất, chờ người dùng chọn** (02-T1, chỉ đo, chưa vào code chính).
- **Bối cảnh:** dense E5 trượt câu không dấu (no_diacritics R@5 0,667 trên dev2). Từ khóa thường bắt được mã biểu mẫu và câu không dấu mà embedding bỏ sót.
- **Tách từ không thêm thư viện:**
  - Chuẩn NFC, chữ thường, âm tiết theo ký tự chữ/số, cộng bigram âm tiết liền nhau để xấp xỉ từ ghép.
  - Tài liệu index cả dạng có dấu và dạng bỏ dấu (gồm `đ`→`d`). Câu hỏi giữ nguyên dạng của nó, để câu có dấu không khớp nhầm ("bán" ≠ "bạn") còn câu không dấu vẫn tìm được văn bản có dấu.
  - `pyvi` và `underthesea` chưa cần, vì bigram đã đủ cho kết quả dưới đây.
- **Hai phương án:**
  - **A:** `tsvector` + GIN + `ts_rank_cd` trong PostgreSQL.
  - **B:** named sparse vector trong Qdrant với `modifier: idf`. Trọng số tài liệu là phần tần suất từ của BM25 (`k1=1,2`, `b=0,75`), nên tích với IDF chính là BM25. Ứng viên vẫn được kiểm tra lại bằng SQL.
- **Gộp kết quả:** RRF `k=60`, chỉ dùng thứ hạng. Cosine và điểm BM25 không cùng thang đo nên không cộng điểm thô.
- **Kết quả đo (dev2, 22 câu có đáp án, top-10):**

  | Cấu hình | R@5 | MRR@5 | Câu không dấu |
  |---|---:|---:|---:|
  | dense | 0,841 | 0,811 | 4/6 |
  | A | 0,735 | — | — |
  | B | 0,932 | 0,902 | 6/6 |
  | dense+A | 0,773 | — | — |
  | dense+B | 0,909 | 0,852 | — |

  Search p50 của B: 7 ms. Cấu hình dense tái tạo đúng từng số của baseline 01-T5.
- **Vì sao A thua:** `ts_rank_cd` không có IDF, nên các từ thông dụng như "thì", "có", "là" kéo các chunk dài lên đầu. Gộp với A còn làm dense kém đi.
- **Bài học về RRF:** chunk chỉ đứng hạng 1 ở một nguồn được 1/61 điểm, có thể thua chunk đứng giữa cả hai danh sách. Vì thế dense+B để mất v2q054, câu mà B một mình xếp hạng 1. Ở T4 cần thử k hoặc trọng số theo nguồn, chỉ trên dev2.
- **Đánh đổi của B:**
  - Phải index lại Qdrant với index version mới, và cần ánh xạ từ sang chỉ số ổn định (hash) thay cho từ điển.
  - Đổi lại không cần migration SQL. Nếu sparse nằm chung point với dense thì publish, verify và xóa dùng đúng luồng đã kiểm chứng.
- **Giới hạn:**
  - Chỉ có 22 câu: B hơn dense 6 câu, kém 2 câu (đều là câu nối tiếp).
  - Câu hỏi do AI soạn từ chính tài liệu nên có thể thiên về khớp từ khóa.
  - Chưa chạy `test2`.
- **Xem lại khi:** `test2` cho kết quả ngược với dev2; có câu hỏi thật từ người dùng (phản hồi, roadmap 07); hoặc corpus lớn hơn nhiều, khi đó dung lượng index và từ đồng âm sau khi bỏ dấu mới đáng lo.

### K-128 — Lớp BM25 sparse: chung point với dense, bật bằng cờ, kiểm tra lại bằng SQL

03/12/2026 · retrieval, ingestion · đã triển khai (02-T2), mặc định tắt. ADR [RAG-09](docs/decisions/0009-vietnamese-bm25-sparse-layer.md).
- **Chọn:** BM25 là named sparse vector `text` trên **cùng point** với vector dense không tên.
  - Worker tính phần tần suất từ của BM25 (`k1`, `b`, độ dài trung bình chunk lấy từ cấu hình); Qdrant nhân IDF.
  - Từ được hash blake2b 32 bit nên không cần từ điển chung giữa worker và API.
- **Vì sao chung point:** publish, verify, xóa, dọn orphan và reconcile đều đi theo point ID và generation. Gắn sparse vào point sẵn có thì các luồng đã kiểm chứng (bất biến 3 và 5) không phải nhân đôi. Collection sparse riêng sẽ cần đồng bộ hai nơi.
- **Danh tính index:**
  - Khi bật, `apply_lexical` đưa cấu hình từ khóa vào `index_version`, đồng thời ghi `lexical_hash` vào metadata collection.
  - Collection chỉ có dense, hoặc cấu hình BM25/tách từ khác, đều bị từ chối, nên không thể trộn tài liệu index kiểu cũ với kiểu mới.
  - Khi tắt, profile được trả về nguyên đối tượng cũ: không đổi index version, payload hay dạng vector.
- **Verify chặt hơn:** khi bật, `verify` đọc lại vector `text` của từng point và so đúng tập term index. Point được upsert chỉ có dense thì không được publish. Đây là điều Qdrant cho thấy rõ: point thiếu sparse trả `vector: {}`.
- **Tách hàm dùng chung:** phần kiểm tra lại bằng SQL của dense được tách thành `revalidate_candidates`; `lexical_search` gọi lại đúng hàm đó. Hai nhánh không thể lệch nhau về quy tắc phạm vi. Hành vi dense giữ nguyên: suite backend cũ đạt.
- **Kiểm chứng:** 17 test mới trên PostgreSQL và Qdrant thật:
  - Câu không dấu tìm được chunk có dấu; mã `BM-09` đứng đầu thay vì `BM-07`.
  - Tài liệu `deleting` bị loại dù Qdrant còn point.
  - Workspace khác không thấy gì, kể cả khi chỉ dùng filter của Qdrant.
  - Generation cũ bị loại.
  - Search dense vẫn chạy trên collection có sparse.
  - Verify từ chối point thiếu sparse.
  - Collection chỉ có dense bị từ chối khi bật cờ.
- **Giới hạn:**
  - Bật tính năng cần collection mới và ingest lại (DB development chưa làm).
  - Độ dài trung bình 170 đo trên corpus eval v2 (172), chưa chắc đúng với tài liệu thật.
  - API chưa dùng lớp này, nên chưa có số đo hybrid end-to-end qua API (02-T3, 02-T4).
- **Xem lại khi:** đổi tokenizer hoặc tham số (tạo index version mới); hoặc khi có reindex tự động (roadmap 09) để bật mặc định mà không cần ingest lại thủ công.

### K-129 — Mode `hybrid`: RRF sau khi kiểm tra lại từng nhánh, mặc định vẫn dense

03/12/2026 · retrieval, API · đã triển khai (02-T3).
- **Thứ tự xử lý:** dense lấy 20 ứng viên → BM25 lấy 20 ứng viên → **mỗi nhánh kiểm tra lại bằng SQL riêng** → RRF → cắt `top_k`.
  - Kiểm tra trước khi gộp, để một chunk đã bị xóa không chiếm một hạng trong RRF rồi đẩy chunk hợp lệ xuống.
  - Hai nhánh dùng đúng một hàm `revalidate_candidates`.
- **RRF chỉ dùng thứ hạng.** Cosine (−1 đến 1) và BM25 (không có trần) khác thang đo. Cộng thô thì nhánh có số lớn thắng, không liên quan độ liên quan. `k=60` là hằng số kinh điển (Cormack 2009), cấu hình qua `RETRIEVAL_RRF_K`; khi hòa điểm thì xếp theo chunk ID để kết quả ổn định.
- **Trace:** `source_ranks` ghi hạng từng nguồn cho mỗi hit (chỉ ID và hạng, không có text, đúng quy tắc log). Nhờ đó giải thích được vì sao một chunk lên top, ví dụ BM25 hạng 1 nhưng dense không có.
- **Mặc định vẫn `dense`.**
  - Schema giữ mặc định `"dense"`, vì `retrieval_mode` nằm trong hash idempotency của chat. Đổi mặc định của schema sẽ làm hash của request cũ khác đi.
  - Khi muốn đổi mặc định, nên đọc giá trị từ cấu hình rồi hash theo mode đã chọn. Việc này để tới 02-T4, sau khi có kết quả test2.
- **Hybrid khi chưa bật index từ khóa trả 422, không phải 503.** Đây là chế độ deployment chưa hỗ trợ (lỗi phía yêu cầu), không phải sự cố tạm thời. Lỗi được chặn trước khi tạo run hay gọi model.
- **Ngưỡng cosine chỉ áp cho nhánh dense.** Chưa có ngưỡng đã hiệu chỉnh nào (K-059), và một chunk BM25 tốt không nên bị loại vì cosine thấp.
- **Giới hạn đã biết từ spike (K-127):** RRF với hai nguồn trọng số bằng nhau có thể để mất chunk chỉ đứng hạng 1 ở một nguồn (v2q054). Tinh chỉnh `k` hoặc trọng số làm ở 02-T4, chỉ trên dev2.
- **Kiểm chứng:**
  - Unit: RRF tính tay (gồm hạng `null`, hòa điểm, danh sách rỗng); `check_mode` từ chối mode lạ, `None`, viết hoa sai, và hybrid khi chưa bật index.
  - PostgreSQL và Qdrant thật:
    - Hybrid đưa chunk khớp từ khóa lên đầu dù dense xếp ngẫu nhiên.
    - `top_k` được tôn trọng.
    - Tài liệu bị xóa ngay sau khi truy vấn vector thì bị SQL loại ở **cả hai** nhánh.
    - Lỗi vector ở nhánh từ khóa trả 503.
    - Response dense không có trường mới.
  - Test API search và chat có sẵn thêm mode lạ.

### K-130 — Hybrid qua production: test2 tăng R@5 nhưng giảm R@1; chưa đổi mặc định

03/12/2026 · evaluation, retrieval · đã đo (02-T4); đổi mặc định chờ answering eval.
- **Quy trình chống overfit:**
  - Tinh chỉnh chỉ trên dev2 (3 cấu hình hybrid), chốt một cấu hình, rồi chạy test2 đúng một lần cho cấu hình đó và cho dense.
  - Runner chặn test2 nếu thiếu `--confirm-test2` hoặc config đã có report test2.
- **dev2 (22 câu có đáp án):**
  - Hybrid c20 qua API cho R@5 0,909, khớp spike.
  - `rrf_k=10` không giúp gì.
  - `candidate_k=10` cho R@5 0,955 và Hit@5 1,0, lấy lại v2q054. Ít ứng viên hơn thì ít chunk "có mặt ở cả hai danh sách nhưng hạng thấp" vượt lên chunk chỉ đứng đầu một nguồn.
- **test2 (34 câu có đáp án), dense → hybrid c10:**
  - R@5 0,897 → **0,975**; Hit@5 0,941 → **1,0**; câu không dấu 0/2 → 2/2.
  - Nhưng R@1 0,583 → **0,510** và MRR@5 0,843 → 0,810.
  - Tốt lên 6 câu, kém đi 6 câu. Câu kém đi phần lớn chỉ tụt từ hạng 1 xuống hạng 2; riêng v2q027 mất một evidence.
- **Bài học:**
  - Hybrid đổi độ chính xác ở hạng 1 lấy độ phủ ở top-5. RRF với hai nguồn trọng số bằng nhau có thể đẩy một chunk khớp nhiều từ khóa lên trên chunk dense đúng.
  - Với RAG, top-5 mới là context, nên độ phủ thường quan trọng hơn. Nhưng điều này phải chứng minh bằng answering eval, không suy ra từ số retrieval.
- **Chưa đổi mặc định.** Bước tiếp theo là answering eval có ngân sách cho dense và hybrid c10. Nếu không kém dense thì mới thêm `RETRIEVAL_MODE_DEFAULT`, bật index và ingest lại.
- **Giới hạn:**
  - Slice không dấu của test2 chỉ có 2 câu.
  - Latency đo trên laptop dao động (biến thể c10 chậm hơn c20 trên dev2 dù ít ứng viên hơn), nên chênh lệch dưới 100 ms không có ý nghĩa.
  - test2 giờ đã "dùng": mọi tinh chỉnh tiếp theo phải dùng dev2, và cần bộ held-out mới nếu muốn có số độc lập.
- **Xem lại khi:** có answering eval; có reranker (T5) để sửa hạng 1; có câu hỏi thật của người dùng.

### K-131 — Runner chấm câu trả lời v2: phê duyệt gắn với plan, ledger một lần, chấm tự động có giới hạn

03/12/2026 · evaluation, model và chi phí · đã triển khai (đợt A), chưa gọi Gemini.
- **Bối cảnh:** muốn biết hybrid (R@5 cao hơn, R@1 thấp hơn, K-130) có làm câu trả lời tốt hơn không, phải chạy toàn bộ RAG với Gemini. Runner M1 gắn cứng vào bộ v1 và mode dense.
- **Chọn:** runner riêng `eval/answering_v2.py` với ba lệnh `plan`, `run`, `compare`. Dùng lại `GuardedProvider`, `RequestLedger` và pacing của M1, không sửa chúng.
- **Phê duyệt gắn với plan:**
  - `plan` in `plan_sha256`, gồm danh sách câu, trần số lần gọi, model, prompt và config.
  - File approval phải chứa đúng hash đó cùng hai xác nhận free tier/quota của ngày chạy.
  - Đổi bất kỳ thứ gì (split, config, bộ câu) thì phải duyệt lại. Phê duyệt được kiểm **trước khi** tạo thư mục hay ledger.
- **An toàn quota:**
  - Mỗi lệnh gọi được ghi vào ledger trước khi gửi; hết trần thì dừng; ledger được tạo kiểu độc quyền (exclusive create) nên không thể reset.
  - Run dừng ở lỗi đầu tiên, không thử lại, liệt kê câu chưa hỏi. `compare` chỉ nhận run hoàn chỉnh.
- **Chấm tự động có giới hạn:**
  - Đo được: trạng thái câu trả lời khớp kỳ vọng, từ chối đúng hoặc nhầm, citation hợp lệ, citation phủ gold evidence.
  - Không đo: câu trả lời đúng nghĩa (bất biến 8: citation hợp lệ chưa chứng minh claim đúng).
  - Vì vậy `compare` xuất phiếu chỉ gồm các câu mà hai mode khác nhau, để người chấm ít việc nhất mà vẫn quyết định được.
- **Phương án chưa chọn:**
  - **LLM làm giám khảo:** tốn thêm quota, và model chấm model cùng họ có thiên lệch. Có thể làm sau, có hiệu chỉnh bằng phiếu người.
  - **So khớp chuỗi với `expected_answer`:** câu trả lời tiếng Việt diễn đạt khác nhau nên dễ sai.
- **Giới hạn:** harness ingest và dọn dẹp từng có ba bản sao (đã gom 04/12, K-133). Câu nối tiếp chỉ gửi câu hỏi cuối.
- **Xem lại khi:** có kết quả đợt B; khi thêm lịch sử hội thoại (roadmap 06); hoặc khi refactor harness.

### K-132 — Đợt B dense bị Gemini 503 làm đứt ở câu 21/39: giữ mặc định dense, hoãn so sánh câu trả lời

04/12/2026 · evaluation, vận hành model · kết quả đo được (một phần), không phải kết quả đánh giá.
- **Đã chạy:** dense trên test2 với Gemini thật, approval của Nhân khớp `plan_sha256`. Dừng ở v2q026 vì `generateContent` trả **503 overloaded**. Dùng 168 request (21 sinh câu trả lời, 147 đếm token), dọn dẹp xong. [Report](docs/answering-v2-dense-partial-20261204.md).
- **Số liệu sơ bộ trên 20 câu trả lời xong:** status khớp 19/20, citation hit 20/20, không từ chối nhầm. Cả 21 câu đã hỏi đều là câu có đáp án, nên **không đại diện cho split** và không so được với hybrid.
- **Quyết định:** giữ mặc định `dense`; người dùng chọn hoãn phần so sánh câu trả lời để làm việc khác. Không ghép run này với run sau, vì mỗi run có ledger và approval riêng.
- **Kiến thức rút ra:**
  - **503 khác 429.** 503 overloaded là phía Google quá tải tạm thời; 429 là hết quota. Chính sách "dừng ở lỗi đầu tiên" coi cả hai như nhau. Cách này an toàn cho quota, nhưng với run dài (khoảng 26 phút), một lỗi tạm thời cũng làm mất cả run.
  - **Latency eval khác latency người dùng.** Khoảng 41 s mỗi câu ở đây phần lớn là chờ pacing (8 lần gọi mỗi câu, cách nhau ít nhất 5,1 s).
- **Phương án cho lần sau (chưa chọn, cần xác nhận riêng):**
  - Thử lại có giới hạn chỉ cho 503 overloaded: tối đa 1 lần sau khoảng 30 s, tính vào ledger và trần mỗi câu. Lỗi khác vẫn dừng ngay.
  - Cho phép chạy tiếp từ `not_asked`: ít tốn quota hơn, nhưng làm phức tạp chuyện "một plan, một run, một ledger". Vì vậy chưa ưu tiên.
- **Xem lại khi:** chạy lại dense và hybrid đủ 39 câu; hoặc khi lỗi 503 lặp lại.

### K-133 — Gom harness của ba runner eval v2 vào `eval/harness.py`; runner M1 giữ nguyên

04/12/2026 · evaluation, chất lượng code · đã triển khai, không gọi model. [Report](docs/eval-harness-refactor-20261204.md).
- **Bối cảnh:** regression, lexical spike và answering v2 chép cùng một đoạn harness khoảng 150 dòng: cấu hình tạm, DB test, kiểm tra job, collection tạm, workspace, ingest, dọn dẹp. Phần dọn dẹp là chỗ bảo vệ DB test, nên sửa một chỗ mà quên hai chỗ là rủi ro thật.
- **Chọn:**
  - Module `eval/harness.py` gồm vài hàm và hai context manager: `overridden_settings` và `SyntheticWorkspace`.
  - Mỗi runner giữ phần riêng: hỏi search, chat với ledger, hoặc index lexical tạm.
  - Ba runner bớt 490 dòng.
- **Vì sao dùng context manager thay vì base class:**
  - `with` bảo đảm dọn dẹp và trả lại cấu hình theo cú pháp, kể cả khi lỗi. Đây đúng là điều cần chứng minh.
  - Base class kiểu "template method" buộc ba runner rất khác nhau vào cùng một khung; khi phỏng vấn cũng khó giải thích luồng hơn.
- **Vì sao không gom runner M1:** chúng đã tạo ra số liệu M1 (held-out 29/30, benchmark Bước 07). Đụng vào chúng thì phải chứng minh lại số liệu cũ. Cùng lý do với K-126.
- **Hai lỗi tiềm ẩn được sửa nhờ gom:**
  - Cấu hình toàn cục không được trả lại nếu lỗi xảy ra giữa lúc đổi cấu hình và lúc vào `try`.
  - Hook dọn index riêng của spike bị lỗi thì toàn bộ phần dọn chung bị bỏ qua. Bây giờ phần dọn chung vẫn chạy, `cleanup_completed` vẫn là `false`.
- **Kiểm chứng:**
  - So hình dạng đầu ra trước và sau trên 5 lần chạy giả: 0 khác biệt, sau khi loại các trường vốn dao động giữa hai lần chạy trước refactor.
  - 5 test mới cho harness (3 test trên PostgreSQL và Qdrant thật).
  - Test SQL cũ của ba runner không phải sửa.
- **Kiến thức:** trước khi refactor code tạo số liệu, hãy chụp "hình dạng" đầu ra rồi so sau khi sửa. Chạy chụp hai lần trước khi sửa để biết trường nào vốn dao động; nếu không sẽ nhầm nhiễu thành lỗi do refactor.
- **Xem lại khi:** thêm runner eval mới (dùng harness ngay); hoặc khi cần chạy lại runner M1 (lúc đó mới cân nhắc chuyển, kèm chứng minh số liệu).

### K-134 — Runner chấm câu trả lời v2 thử lại 1 lần khi Gemini quá tải, vẫn qua ledger

07/12/2026 · evaluation, vận hành model · đã triển khai, không gọi Gemini. [Report](docs/answering-retry-20261207.md).
- **Bối cảnh:** run dense ngày 04/12 mất cả 168 request vì một lỗi 503 overloaded ở câu 21/39 (K-132). Chính sách "dừng ở lỗi đầu tiên" (K-131) an toàn cho quota nhưng làm run dài dễ đứt vì lỗi tạm thời.
- **Chọn:** lớp `OverloadRetry` trong `eval/answering_v2.py`, bọc **ngoài** `GuardedProvider`.
  - Chỉ thử lại lỗi `model_unavailable` có `reason: overloaded` (HTTP 5xx).
  - Tối đa 1 lần mỗi câu, 5 lần mỗi run, chờ 30 s, và chỉ khi deadline còn hơn 30 + 20 s.
  - Quota (429), bị từ chối, mạng, timeout, ledger, output sai vẫn dừng ngay.
  - Trần mỗi câu 2/7 → 3/8; trần run test2 78/273 → 83/278. Chính sách nằm trong plan nên `plan_sha256` đổi.
- **Vì sao bọc ngoài guard:** thứ tự wrapper quyết định lần gọi lại có bị ghi sổ hay không. Retry ngoài guard thì mỗi lần thử đều được ghi ledger trước khi gửi và đi qua pacing; retry trong guard thì lần thử thứ hai lọt khỏi ledger.
- **Vì sao chỉ 503, không 429:** 429 là hết quota; chờ 30 s không giải quyết, thử lại chỉ tốn thêm. 503 là quá tải tạm thời, thường hết sau vài chục giây.
- **Phương án chưa chọn:**
  - **Chạy tiếp từ `not_asked`:** tiết kiệm hơn nhưng phá nguyên tắc "một plan, một run, một ledger" và phải ghép hai run.
  - **Thử lại nhiều lần có backoff mũ:** tốn quota và thời gian; mỗi câu đã bị giới hạn bởi deadline 150 s.
  - **Thêm retry vào API chat cho người dùng thật:** đã quyết định không tự retry (K-105); người dùng thấy lỗi và tự gửi lại.
- **Không đổi:** `GuardedProvider`, `RequestLedger` và `request_bound` của M1; API chat.
- **Kiểm chứng:** 10 test đơn vị cho điều kiện thử lại; 2 test chạy thật (quá tải rồi thành công, quá tải liên tục). Test cũ "lỗi không có reason phải dừng run" vẫn đạt.
- **Xem lại khi:** chạy lại dense và hybrid trên test2; nếu 5 lượt của run hết, đó là dấu hiệu Google quá tải kéo dài, nên đổi ngày chạy chứ không tăng giới hạn.

### K-135 — Thử dùng AI skill để viết tài liệu BA

29/12/2026 · quy trình, phân tích nghiệp vụ · đã viết [PRD](docs/ba/prd.md), [user story](docs/ba/user-stories.md), [bảng truy vết](docs/ba/traceability.md), [sơ đồ](docs/ba/diagrams/README.md), [kế hoạch phỏng vấn](docs/ba/interview-plan.md); chưa phỏng vấn ai.
- **Bối cảnh:** spec v2.1 mô tả hệ thống rất kỹ nhưng chưa có bằng chứng từ người dùng, quy trình hiện tại hay chỉ số phía người dùng.
- **Chọn:** 6 skill cài ở thư mục cá nhân `~/.claude/skills`, không nằm trong repo. Đều giấy phép MIT, đã đọc nội dung và script trước khi cài.
  - `user-story-writer`, `bpmn-modeling`, `ba-diagrams` từ `lechithinh/ba-claude-skills` (`891d752`).
  - `create-prd`, `interview-script`, `summarize-interview` từ `phuryn/pm-skills` (`9af7bfd`).
- **Không viết SRS riêng:** spec v2.1 đã giữ vai trò đó. Hai nguồn yêu cầu dễ lệch nhau, nên tài liệu BA chỉ dẫn mã FR, UC, AT-R về spec.
- **Phân vai sơ đồ:** BPMN cho quy trình của con người (AS-IS, TO-BE), UML sequence cho các thành phần gọi nhau, UML activity cho xử lý một tài liệu. Trộn chi tiết kỹ thuật vào BPMN làm người nghiệp vụ không đọc nổi.
- **Nhận xét sau khi dùng:**
  - **Tốt:** trình mô phỏng token của `bpmn-modeling` chỉ ra một nhánh chưa có kịch bản nào đi qua (đã xem nguồn nhưng chưa đủ chắc). `create-prd` buộc đưa điều chưa biết vào mục giả định. `interview-script` hỏi chuyện đã xảy ra thay vì hỏi "có dùng không".
  - **Phải sửa tay:** bản BPMN đầu đạt lint 0 lỗi nhưng mũi tên chạy xuyên qua ô. Sửa bằng cách bỏ gateway gộp thừa, đưa nhánh "Không" xuống hàng riêng và rút TO-BE từ 27 còn 18 node.
  - **Không dùng đầu ra Mermaid của `ba-diagrams`:** nó vẽ use case bằng flowchart, không phải ký hiệu UML. Ba sơ đồ UML viết bằng PlantUML; skill này chỉ giúp chọn loại sơ đồ.
- **Bài học:** đúng cú pháp chưa có nghĩa là đọc được. Mỗi sơ đồ phải được dựng thành hình và nhìn bằng mắt.
- **Phương án chưa chọn:** BMAD (cả một quy trình phát triển, chồng lên cách làm hiện tại); `drawio-skill` (giấy phép bản mới loại trừ Claude); BABOK_ANALYST (ít người dùng, không sinh file BPMN).
- **Kiểm chứng:** BPMN lint 0 lỗi, 10 kịch bản không bị kẹt; 31 test trong bảng truy vết đều tồn tại; không link hỏng. Chưa chạy lại test vì không đổi code.
- **Giới hạn:** project cá nhân, không có người dùng doanh nghiệp để phỏng vấn, nên nhu cầu và quy trình AS-IS giữ là giả định. KR1, KR2 chưa đo; chỉ số chính là KR3, đo bằng bộ câu hỏi có đáp án. Không dùng AI đóng vai người dùng để thay thế.
- **Xem lại khi:** có người dùng thử thật, để cập nhật giả định A1–A6, sơ đồ AS-IS và thứ tự roadmap.

### K-136 — Trần request phải cộng khớp ở đúng kích thước thật; thử lại dùng lô riêng

29/12/2026 · evaluation, sửa lỗi · đã sửa. [Report](docs/answering-retry-20261207.md).
- **Lỗi:** K-134 tăng trần mỗi câu thêm 1 nhưng trần cả run chỉ thêm 5. Với 39 câu, các lô cộng lại 117 > 83, ledger từ chối và run không khởi động được. Không tốn quota.
- **Vì sao 534 test đạt mà vẫn hỏng:** mọi test chạy thật dùng 4 câu. Bất đẳng thức n × 3 ≤ 2n + 5 đúng khi n ≤ 5, nên mẫu nhỏ che mất lỗi.
- **Sửa:** trần mỗi câu trở lại 2/7; lần thử lại lấy từ lô `overload_retry` 5/5 dùng chung. Các lô cộng lại đúng bằng trần run. Không đụng `RequestLedger` của M1.
- **Phương án chưa chọn:** nâng trần run lên 117/312 (cho phép gọi nhiều hơn mức đã duyệt); nới kiểm tra của ledger (bỏ mất chính cơ chế vừa bắt được lỗi).
- **Bài học:**
  - Giới hạn phụ thuộc số lượng phải được test ở kích thước thật, không chỉ ở mẫu nhỏ cho nhanh.
  - Trước khi tốn quota, chạy thử cả run với provider giả. Lần này mất 86 giây.
  - Trên Windows, script dùng `LocalEmbedder` phải có `if __name__ == "__main__"`. Thiếu dòng đó, tiến trình con chạy lại cả script và lỗi hiện ra thành `embedding_timeout`.
- **Xem lại khi:** đổi số lượt thử lại hoặc cách chia lô.

### K-137 — Sửa tài liệu BA theo góp ý: thêm NFR và rủi ro AI, sửa nghĩa của sơ đồ

29/12/2026 · phân tích nghiệp vụ, sửa lỗi · theo góp ý của người dùng sau khi đọc bản đầu (K-135).
- **Lỗ hổng lớn nhất:** bản đầu chỉ truy vết yêu cầu chức năng. Đã thêm [nfr.md](docs/ba/nfr.md) với 12 NFR (6 đạt, 6 một phần, ghi rõ chỗ thiếu), 6 rủi ro riêng của AI, và US-11 cho prompt injection (AT-R14).
- **Sơ đồ đúng cú pháp nhưng sai nghĩa,** công cụ lint không bắt được:
  - Sequence: ghi chú nói trả 502 nhưng luồng vẫn chạy tới bước lưu. Sửa bằng khung `break` cho từng lỗi, thêm 409 `source_changed`.
  - BPMN: đồng hồ "chờ quá lâu" gắn vào việc của người phụ trách, trong khi người chờ là nhân viên. Chuyển vào bước "Chờ trả lời" của nhân viên; người phụ trách thành một bên riêng, trao đổi bằng message flow.
  - BPMN: báo lỗi là ngõ cụt. Thêm lựa chọn thử lại hoặc hỏi người, và lỗi ở bước tìm kiếm.
- **Người phụ trách là pool riêng dù cùng công ty:** quy ước thường gặp là cùng tổ chức thì dùng lane. Ở đây nhân viên không điều khiển được khi nào họ trả lời, và điều cần thể hiện là sự chờ đợi.
- **Nhất quán giữa các file:** ưu tiên trong PRD và story từng lệch nhau. Đã kiểm bằng script: mọi kịch bản có When và Then, ưu tiên khớp, AT-R01–23 đều được truy vết, test được dẫn đều tồn tại.
- **Tiếng Anh:** chỉ một trang tóm tắt [docs/ba/README.md](docs/ba/README.md), không dịch cả bộ, để không phải sửa hai nơi.
- **Bài học:** với sơ đồ, hãy đi theo từng nhánh lỗi và hỏi "sau đó chuyện gì xảy ra, ai đang làm việc này". Lint và mô phỏng không trả lời được hai câu đó.
- **Xem lại khi:** có người dùng thử, hoặc khi một NFR "một phần" được bổ sung bằng chứng.
