# 01-T3 — Draft câu hỏi v2 và gói review

18/11/2026 · nhánh `feat/01-eval-v2`, base `7aa1509` · người dùng xác nhận “Thực hiện đi”
cho phương án 1 (tool draft riêng). Commit task xem `git log`, chưa push/merge. **Gói draft
đã sẵn sàng; tại ngày 18/11 T3 chưa đóng vì gate backend full chưa đạt.**
**Cập nhật 23/11/2026: gate đã đạt, T3 hoàn tất; tính năng 01 = 5/7.**
Kết quả đóng gate ở [phần cập nhật cuối report](#23112026--đóng-gate-backend-01-t3);
các kết quả ngày 18/11 dưới đây được giữ làm lịch sử. Nhãn vẫn chờ con người duyệt.

## Kết quả và phạm vi

Đã soạn **72 câu draft**, mỗi slice 8 câu, từ đủ **35 fact** trong registry. Các câu có đáp án
tham chiếu và provenance fact/seed block/row, giữ câu hỏi kiểu người dùng: điều kiện biên
10/20/50/200 triệu, hiệu lực phép năm, đề xuất chưa ban hành, mã biểu mẫu/kho/lỗi, giá tiền
công có chiết khấu/phụ phí, câu không dấu và câu nối tiếp có history. Mã fact gần chủ đề của
unanswerable nằm trong `related_fact_ids`, không biến thành gold chứng minh đáp án vắng mặt.

- [Worksheet cho người duyệt](../eval/datasets/draft-v2/worksheet.md).
- [Phiếu A](../eval/datasets/draft-v2/reviewer-a.csv), [phiếu B](../eval/datasets/draft-v2/reviewer-b.csv),
  [phiếu kết luận chung](../eval/datasets/draft-v2/human_review.csv).
- [Seed câu hỏi](../eval/seeds/questions_v2.json), [builder](../eval/build_questions_v2.py),
  [manifest](../eval/datasets/draft-v2/corpus_manifest.json),
  [mapping](../eval/datasets/draft-v2/mapping.json), [test](../eval/tests/test_questions_v2.py).

Mọi dòng review ban đầu **pending**, annotator/reviewer để trống. Hai người duyệt độc lập,
giải quyết và ghi bất đồng; ít nhất **22/72** câu cần con người viết lại trong `rewritten_question`.
Đây là đánh giá **nhãn dataset**, không phải chấm output RAG. Các lượt history cũng là fixture
tác giả viết, chưa phải output model. T3 dừng ở đây, không tự approve hoặc thực hiện T4/T5.

## Chia split và gold

Chia **29 dev2 / 43 test2** (40,28% / 59,72%) sau khi map nguồn. Nhóm bằng union-find theo
family, fact hỗ trợ đáp án, fact trong history, ID block parser thật và trang scan; không dùng
alias seed để tách các câu cùng nguồn ra hai split. Chọn gần 40/60 và ưu tiên đủ slice ở cả
hai phía, có họ unanswerable ở cả hai split. Phân bố slice không ép đều khi nhóm bằng chứng
lớn; không dùng test2 để chọn cấu hình/model/prompt.

| Slice | dev2 | test2 | Tổng |
|---|---:|---:|---:|
| conflict | 3 | 5 | 8 |
| follow_up | 5 | 3 | 8 |
| identifier | 1 | 7 | 8 |
| multi_doc | 4 | 4 | 8 |
| no_diacritics | 6 | 2 | 8 |
| scan | 4 | 4 | 8 |
| table | 2 | 6 | 8 |
| text | 1 | 7 | 8 |
| unanswerable | 3 | 5 | 8 |
| **Tổng** | **29** | **43** | **72** |

Loại câu giữ contract cũ: direct_fact 18, multi_section 3, conditional 13, paraphrase 3,
exact_identifier 11, cross_document 8, conflict 8, unanswerable 8. Tất cả multi_doc có gold
từ ít nhất hai tài liệu. Scan và follow_up cần tính năng 08/06 sau này, không báo baseline
hiện tại đã hỗ trợ chúng.

**102 gold evidence / 65 canonical source blocks:** 88 evidence text đã map tới parser
spans/chunk indices; 14 evidence của 8 câu scan giữ `pending_ocr`, không spans/chunks.
12 tài liệu text vẫn **177 chunk**, max 349 token (cấu hình E5 350/50), hai scan không chunk.
Toàn bộ 14 file được sao đúng hash vào gói review, không sửa corpus gốc hoặc regenerate file.

Gold text dùng quote NFC/whitespace/soft-hyphen theo production parser và offsets code point.
`map_quote` chỉ khớp chính xác ở vị trí đã chọn; missing/ambiguous fail, không fuzzy-match.
Mỗi fragment được kiểm tra hợp các **content** spans của chunk phủ đủ mọi ký tự; không lấy
context header lặp làm bằng chứng. DOCX table giữ table/row, PDF table giữ trang/hàng/bbox,
TXT/Markdown giữ dòng; không bịa số trang cho DOCX. Registry tag xác minh xuất xứ, không
thay người duyệt kiểm tra đáp án có được bằng chứng suy ra đầy đủ hay không.

**Scan:** builder chuyển nhãn định dạng `scan` của corpus builder thành `pdf` khi gọi
production parser; D13/D14 phải trả `needs_ocr`. Canonical text tham chiếu ở seed có provenance
`author_seed_pending_visual_human_review_not_ocr`, vị trí trang ảnh 1 và bản gốc để mở kiểm tra.
Không chèn text seed vào chunker/index, không chạy OCR. `expected_answer_status: grounded`
là mục tiêu khi có đủ bằng chứng sau OCR, không phải kết quả answering hiện tại.

## Tái tạo và bảo toàn

Chọn tool draft riêng thay vì nới `require_reviewed` trong mapping v1: tái dùng kiểm tra từng
câu và hàm quote mapping, nhưng không giả rằng gói draft đã được duyệt hoặc rằng whole-package
validator/publisher v1 hỗ trợ bảng/scan. Đánh đổi: T4 cần áp dụng review/remap và chuẩn bị
snapshot v2 riêng; 08 cần map lại nguồn OCR thật. Không thêm dependency hoặc đổi production.

```powershell
$env:PYTHONPATH='backend;.'
.\backend\.venv\Scripts\python.exe -B -m eval.build_questions_v2
.\backend\.venv\Scripts\python.exe -B -m eval.build_questions_v2 --output .cache/t3-rebuild-final
.\backend\.venv\Scripts\python.exe -B -m eval.build_questions_v2 --verify
```

Gói chính và rebuild độc lập khớp byte, gồm manifest và mọi artifact. Manifest ghi hash của
seed câu hỏi, parent corpus manifest và toàn bộ nội dung gói (kể cả các phiếu pending);
mapping ghi parser/chunker version, E5 revision và cấu hình 350/50. Tokenizer chỉ đọc local
cache, không tải model hoặc inference. Tổng kích thước gói tại thời điểm xuất: **5.595.733 byte**.

Preflight mọi artifact trước lần ghi đầu tiên, từ chối nếu file đã có khác byte. Nếu người
duyệt sửa CSV, rebuild/verify sẽ phát hiện khác draft gốc; không ghi đè, không kết luận human
review sai. Giữ các phiếu để áp dụng thay đổi ở đợt T4 được xác nhận. Rerun byte-identical
không thay mtime; `--verify` thiếu file phải fail mà không tạo thư mục.

## Kiểm chứng

Guard xác nhận **127.0.0.1:5433 / copilot_test**, khác development DB. Ban đầu Docker Desktop
chưa chạy, Qdrant từ chối kết nối. Đã mở Docker Desktop ẩn và `docker compose start db qdrant`
để khởi động đúng container hiện có, giữ volumes; Qdrant health sau đó **200**. Dừng web
stack bằng `scripts/web-dev.ps1 -Action Stop`, không khởi động API/worker/frontend khi test.
Virtualenv/Python312 và Docker/Git ngoài sandbox được automatic review chấp thuận; không cài
dependency. Backend và eval full có SQL/Qdrant chạy nối tiếp; test draft riêng chỉ offline.

| Kiểm tra | Kết quả |
|---|---|
| Test draft mới, lượt đầu | 20 passed / 17,09 s; trước khi thêm test đối chiếu canonical packet |
| Test draft cuối | 21 passed / 13,00 s; có đối chiếu canonical packet và seed cuối |
| Backend full lần 1 | 315 passed, 1 failed / 345,26 s; test deletion dưới đây |
| Backend test lỗi chạy riêng | 1 passed / 3,47 s; không phải bằng chứng sửa nguyên nhân |
| Backend full lần 2 | 315 passed, 1 failed / 294,11 s; cùng test/cùng assertion |
| Eval full | **464 passed / 226,21 s**, gồm 21 test draft; một warning Starlette/TestClient có sẵn |
| Ruff backend | check/format-check đạt; 78 file đã đúng định dạng |
| Ruff eval | check/format-check đạt; 73 file đã đúng định dạng |
| Tái tạo/verify | Rebuild độc lập + canonical verify đạt, không LLM/DB |

Lệnh thực tế (Python đặt `-B`, pytest tắt cache):

```powershell
# Trong backend/, hai full runs nối tiếp, có một lượt test riêng ở giữa:
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m pytest tests/test_deletion.py::test_late_upsert_after_delete_is_not_published_and_is_reconciled -q -p no:cacheprovider
# Từ gốc repo, full eval chỉ chạy khi backend đã kết thúc:
$env:PYTHONPATH='backend;.'
.\backend\.venv\Scripts\python.exe -B -m pytest eval/tests/test_questions_v2.py -q -p no:cacheprovider
.\backend\.venv\Scripts\python.exe -B -m pytest eval/tests -q -p no:cacheprovider
.\backend\.venv\Scripts\ruff.exe check --no-cache backend
.\backend\.venv\Scripts\ruff.exe format --check --no-cache backend
.\backend\.venv\Scripts\ruff.exe check --no-cache --config backend/pyproject.toml eval
.\backend\.venv\Scripts\ruff.exe format --check --no-cache --config backend/pyproject.toml eval
```

`git diff --check`/staged check đạt. Diff các đường dẫn backend/frontend, builder/mapping/
validator v1, corpus v1/v2/manifest và snapshot reviewed-v1 trống; 14 bản sao corpus trong
packet có hash trùng bản gốc. `.gitattributes` đã có `eval/datasets/** -text` và
`eval/seeds/** -text`, giữ byte được hash khi checkout trên Windows; không sửa cấu hình Git.

Test draft kiểm tra đủ count/slice/metadata, fact/family/physical-block/scan-page không rò,
mọi quote/vị trí/content coverage thật, bảng DOCX/PDF, scan deferred, history và câu không dấu.
Các corruption cases gồm fact lạ, fact sai nguồn, quote vắng, row ngoài bảng, scan sai slice,
history thiếu, multi_doc chỉ một tài liệu, ID trùng, mất evidence và mất chunk coverage.
Thử ghi đè review/mapping/questions phải thất bại **trước bất kỳ ghi file mới**; verify/rebuild
byte-identical giữ nguyên mtime; builder bị chặn network trong test tái lập. Các trường hợp
lỗi dùng lại fixture parser thật của lượt đầu để không tạo 14 subprocess mỗi case.

Lượt build ban đầu thất bại `unsupported_file_type` vì truyền nhãn `scan` vào parser; lượt
sửa đầu nhầm tên `pdf_scan` vẫn fail. Đã sửa đúng contract `scan` → `pdf` ở adapter draft,
không thay production parser. Các lượt cuối bắt buộc xác minh `needs_ocr` và không có chunk.
Ruff ban đầu báo các chuỗi hướng dẫn quá dài; chia chuỗi và format, lượt cuối đạt.

Backend full đầu: **315 passed, 1 failed / 345,26 s**, một warning Starlette/TestClient
có sẵn. `tests/test_deletion.py::test_late_upsert_after_delete_is_not_published_and_is_reconciled`
nhận `None` từ `cleanup(env).run_once()` tại assertion mong job completed; chưa đủ bằng chứng
để quy nguyên nhân cho timing, Docker hoặc sửa lỗi ở production. Chạy riêng đúng test, cùng
flags, đạt **1 passed / 3,47 s**. Full suite lần 2 vẫn **315 passed, 1 failed / 294,11 s**, cùng
test và assertion. Không sửa backend/timeout hoặc bỏ test; không tiếp tục chạy lặp để tìm
một lượt xanh rồi coi nguyên nhân đã được xử lý.

Đã mở rộng đọc `backend/tests/test_deletion.py`, `backend/tests/worker_support.py`,
`backend/app/services/jobs.py` và `backend/app/services/cleanup.py` để phân tích gate lỗi.
`JobQueue.claim` có `SKIP LOCKED` và cho phép trả `None` nếu chưa claim được hàng; test đang
đòi cleanup completed ngay trong một lần gọi. Đây là hướng điều tra đồng bộ test, **chưa có
trace chứng minh đúng hàng/lock nào gây lỗi trong hai full runs**. Inventory tiến trình tại
thời điểm kiểm tra chỉ thấy pytest của tác vụ, không thấy worker/web cùng repo. Không sửa
các file backend vì nằm ngoài phạm vi được xác nhận của T3; cần đợt bổ sung riêng để điều
tra/ổn định test mà giữ bất biến late-upsert, lease fencing và reconcile.

## Giới hạn và tiến độ (lịch sử 18/11/2026)

Chưa human review nhãn/tài liệu mới; chỉ D03 có duyệt văn phong từ đợt trước. Chưa publish
reviewed-v2, ingest corpus v2 vào DB/Qdrant, đo thời gian ingest, baseline dense/metric retrieval
hoặc answering. Không chạy lại held-out v1. Bộ phần mềm test qua DB/Qdrant không phải benchmark
corpus v2. Không đổi UI/API/migration/dependency/.env/model/prompt; không chạy frontend checks
vì frontend không đổi. **0 lời gọi Gemini, chi phí model 0 USD**.
Web stack giữ trạng thái dừng sau kiểm thử; hai container storage hiện có được giữ chạy.

Tính năng 01 giữ **4/7 task xong**. T3 đã có đủ gói review nhưng chưa đạt gate backend;
T4 chờ người dùng và đồng đội duyệt, T5 chưa bắt đầu. Không tự push/merge hoặc triển khai
task tiếp theo. Cập nhật KNOWLEDGE chủ đề evaluation/K-114 và bảng trạng thái roadmap, không
đánh dấu nhãn hoặc human review đã hoàn tất.

- **M1: 97,4% / 100%**, giữ số có bằng chứng theo AGENTS; không đọc/sửa PLAN.
- **Roadmap M2 24,39% / 100%** = `(2 × 1 + 4 × 2) / 41`;
  **tổng 7,75% / 100%** = `10 / 129`; M3 và M4 **0% / 100%**. Không cộng T3 khi gate chưa đạt.
- Đây là tiến độ khối lượng theo trọng số roadmap, không phải accuracy AI.

## 23/11/2026 — Đóng gate backend 01-T3

Người dùng xác nhận “Thực hiện đi” cho phạm vi đóng gate theo roadmap README mục 4.8.
Merge `main` tại `daabe26` vào `feat/01-eval-v2` tại `96e0a11`; commit đợt này xem
`git log`, chưa push và chưa merge vào `main`. Hai xung đột nằm ở KNOWLEDGE và bảng
roadmap: giữ K-114 cùng toàn bộ K-115–K-122, giữ trạng thái 00/03 mới từ main và gói T3.

Bản sửa `7113e2c` (00-T5) đã có trên main: test late-upsert dùng
`run_cleanup_until_claimed`, poll claim mỗi 50 ms trong tối đa 10 s thay vì đòi cleanup
claim thành công ngay lần đầu. `SKIP LOCKED` có thể trả `None` khi hàng đang bị khóa ngắn;
poll mô phỏng worker thật, vẫn fail nếu không claim được, giữ assertion completed,
lease fencing và reconcile. Không sửa thêm backend, timeout hoặc production trong đợt này.
Nguyên nhân khóa cụ thể vẫn là suy luận từ code, chưa có probe `pg_locks`; lượt full đạt
là bằng chứng hồi quy của bản merge, không chứng minh đã loại bỏ mọi lỗi timing.

### Môi trường và lệnh

Guard xác nhận `127.0.0.1:5433/copilot_test`, khác DB development; Qdrant ở
`http://127.0.0.1:6333`, fixture dùng collection test riêng. Dừng web stack bằng
`scripts/web-dev.ps1 -Action Stop`; hai container hiện có đang dừng nên chạy
`docker compose start db qdrant`, giữ volumes. Sau đó cả hai healthy.
Sandbox ban đầu chặn ghi Git, truy cập Docker/tiến trình và Python312 ngoài workspace;
các thao tác này được automatic review cho phép khi chạy ngoài sandbox. Không cài dependency.

Backend và eval chạy nối tiếp, bật `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`,
`PYTHONDONTWRITEBYTECODE=1`; Python dùng `-B`, pytest tắt cache:

```powershell
# Từ backend/:
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
# Từ gốc repo, sau khi backend kết thúc:
$env:PYTHONPATH='backend;.'
.\backend\.venv\Scripts\python.exe -B -m pytest eval/tests -q -p no:cacheprovider
.\backend\.venv\Scripts\ruff.exe check --no-cache backend
.\backend\.venv\Scripts\ruff.exe format --check --no-cache backend
.\backend\.venv\Scripts\ruff.exe check --no-cache --config backend/pyproject.toml eval
.\backend\.venv\Scripts\ruff.exe format --check --no-cache --config backend/pyproject.toml eval
```

| Kiểm tra 23/11 | Kết quả |
|---|---|
| Backend full, một lượt | **418 passed / 442,98 s**, gồm test late-upsert từng chặn T3 |
| Eval tooling full, một lượt sau backend | **464 passed / 260,95 s** |
| Ruff backend check / format-check | Đạt; 88 file đã đúng định dạng |
| Ruff eval check / format-check | Đạt; 73 file đã đúng định dạng |
| Bảo toàn gói draft | Diff với `96e0a11` trống cho toàn bộ `eval/datasets/draft-v2/`, seed, builder và test câu hỏi |
| Bảo toàn code từ main | Diff backend/frontend với `main` trống |
| Kiểm tra diff | `git diff --check` và staged check đạt; không còn conflict markers |

Mỗi suite có một `StarletteDeprecationWarning` về TestClient/httpx. Không sửa dependency
trong phạm vi gate. Provider test dùng fake/MockTransport; **0 lời gọi Gemini, 0 USD**.
Không chạy lại frontend lint/test/build hoặc browser trong đợt chỉ đóng gate backend;
frontend được nhận nguyên trạng từ main, không có thay đổi UI mới. Không chạy benchmark
retrieval/answering, không chạy lại held-out v1, không publish snapshot hoặc làm T4/T5.
Không regenerate câu hỏi/worksheet/phiếu duyệt; toàn bộ gói review giữ nguyên byte.

### Kết luận và tiến độ hiện tại

**Gate backend và eval đạt; T3 hoàn tất, tính năng 01 = 5/7.** T4 vẫn chờ hai người duyệt
nhãn độc lập; không đánh dấu human review hoàn tất. KNOWLEDGE chủ đề evaluation và K-123
ghi kết quả mới, giữ lịch sử lỗi K-114. Web stack giữ dừng, hai container storage giữ chạy.

- **M1: 97,4% / 100%**, theo trạng thái có bằng chứng trong AGENTS, không đọc/sửa PLAN.
- **Roadmap M2: 54,76% / 100%** = `(5 × 1 + 5 × 2 + 4 × 2) / 42 = 23/42`.
- **Tổng roadmap: 17,69% / 100%** = `23/130`; M3 và M4 **0% / 100%**.
- Mẫu số hiện tại tính cả 00-T5 (00 = 5/5); không dùng lại mẫu số lịch sử 41/129.
  Sửa số % nhầm trong phản hồi chuẩn bị đợt này; trước khi đóng T3 là M2 `21/42 = 50%`,
  tổng `21/130 = 16,15%`. Đây là tiến độ khối lượng, không phải accuracy AI.
