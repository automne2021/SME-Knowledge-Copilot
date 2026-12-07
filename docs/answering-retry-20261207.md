# Thử lại có giới hạn khi Gemini quá tải, cho runner chấm câu trả lời v2 (07/12/2026)

**Nhánh:** `feat/02-retry-503`, tạo từ `main` `c49e5e8`, chưa push. **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 07/12.

**Không gọi Gemini.** Chỉ đổi `eval/answering_v2.py` và test của nó. Backend, frontend và `eval/final_budget.py` của M1 không đổi.

## Vì sao làm

Ngày 04/12, run dense trên test2 dừng ở câu 21/39 vì một lỗi HTTP 503 "overloaded" của Gemini ([report](answering-v2-dense-partial-20261204.md), K-132). Đây là lỗi tạm thời phía Google, nhưng chính sách "dừng ở lỗi đầu tiên" khiến cả run 168 request trở thành vô dụng. Muốn chạy lại so sánh dense và hybrid thì cần chịu được kiểu lỗi này mà không mở cửa cho việc đốt quota.

## Đã làm

**`OverloadRetry`** bọc **ngoài** `GuardedProvider`:

```
chat service → OverloadRetry → GuardedProvider (ghi ledger trước) → Gemini adapter → pacing (httpx)
```

- Vì retry nằm ngoài guard, **lần gọi lại cũng được ghi vào ledger trước khi gửi** và đi qua pacing như mọi request khác. Đặt ngược lại thì lần gọi lại sẽ lọt khỏi ledger.
- **Chỉ thử lại khi** lỗi là `model_unavailable` với `details.reason == "overloaded"` (adapter Gemini gán cho HTTP 5xx), **và** cả ba điều kiện sau đều đúng:
  - câu hỏi còn lượt (tối đa **1** lần mỗi câu);
  - cả run còn lượt (tối đa **5** lần mỗi run);
  - deadline của câu còn hơn 30 s chờ cộng 20 s làm việc.
- Chờ **30 s** rồi gọi lại đúng lời gọi đó (sinh câu trả lời hoặc đếm token). Lần thứ hai lỗi nữa thì run dừng như cũ.
- **Không thử lại:** hết quota (429, `reason: quota`), bị từ chối (4xx), lỗi mạng, timeout, lỗi ledger, output không hợp lệ, và lỗi không có `reason`.

**Trần request:**

| | Trước | Sau |
|---|---|---|
| Mỗi câu (sinh câu trả lời / đếm token) | 2 / 7 | 3 / 8 |
| Cả run test2 (39 câu) | 78 / 273 | 83 / 278 |

- Trần mỗi câu tăng 1 cho mỗi loại vì lần thử lại có thể rơi vào bất kỳ loại nào; trần cả run chỉ tăng 5 mỗi loại, đúng bằng giới hạn thử lại của run.
- Chính sách thử lại nằm **trong plan**, nên `plan_sha256` đổi: mọi file approval cũ hết hiệu lực.
- Số request dự kiến không đổi (khoảng 312 mỗi mode test2, khoảng 26 phút); trần chỉ là giới hạn trên.
- `plan` test2 mới (07/12): dense `11a0661f…` (trước là `8a4938af…`), hybrid `ee5e3c43…`.

**Ghi lại:**
- Mỗi dòng kết quả có `overload_retries` (0 hoặc 1).
- Manifest có danh sách `overload_retries` (câu nào, lời gọi nào).
- `summary.md` in số lần thử lại.

## Kiểm chứng

**Test mới trong `eval/tests/test_answering_v2.py`:**
- Đơn vị (10 trường hợp):
  - Quá tải ở lần sinh câu trả lời hoặc đếm token: thử lại 1 lần sau 30 s, trừ đúng lượt.
  - Quá tải hai lần: lỗi, không có lần gọi thứ ba.
  - Không thử lại với quota, bị từ chối, lỗi không có `reason`, timeout, hết lượt của câu, hết lượt của run, deadline không đủ.
- Chạy thật trên PostgreSQL và Qdrant với provider giả:
  - Quá tải một lần rồi thành công: run hoàn tất, ledger có thêm đúng 1 lần sinh câu trả lời, dòng đầu có `overload_retries: 1`.
  - Quá tải liên tục: run dừng ở câu đầu sau 1 lần thử lại, 17 câu còn lại không hỏi.
- Test cũ "lỗi provider phải dừng run" vẫn giữ nguyên và vẫn đạt: lỗi không có `reason` không được thử lại.

| Kiểm tra | Kết quả |
|---|---|
| `pytest eval/tests/test_answering_v2.py` | **25/25** đạt (13 cũ + 12 mới) |
| Eval full (PostgreSQL và Qdrant thật) | **534/534** đạt, 333 s |
| Ruff check và format | Sạch |

## Giới hạn

- Thử lại làm một câu chậm thêm ít nhất 30 s. Không ảnh hưởng người dùng thật vì cơ chế chỉ có trong runner eval; API chat vẫn không tự thử lại (K-105).
- Nếu Google quá tải kéo dài, 5 lượt của run sẽ hết và run vẫn dừng. Đó là chủ đích: không đổi quota lấy may rủi.
- Câu được thử lại vẫn tính latency gồm cả 30 s chờ; report sẽ nêu khi so sánh latency.
