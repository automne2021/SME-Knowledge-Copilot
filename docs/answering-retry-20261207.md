# Thử lại có giới hạn khi Gemini quá tải, cho runner chấm câu trả lời v2 (07/12/2026)

**Nhánh:** `feat/02-retry-503`, tạo từ `main` `c49e5e8`, chưa push. **Người làm:** Claude, theo xác nhận "Thực hiện đi" ngày 07/12.

**Không gọi Gemini.** Chỉ đổi `eval/answering_v2.py` và test của nó. Backend, frontend và `eval/final_budget.py` của M1 không đổi.

> **Sửa ngày 29/12/2026 (K-136).** Cách chia trần ở bản 07/12 sai: trần từng câu cộng lại (117) vượt trần cả run (83), nên ledger từ chối và run đủ 39 câu **không thể khởi động**. Bảng trần dưới đây đã theo bản sửa. Xem mục "Lỗi trần request" ở cuối.

## Vì sao làm

Ngày 04/12, run dense trên test2 dừng ở câu 21/39 vì một lỗi HTTP 503 "overloaded" của Gemini ([report](answering-v2-dense-partial-20261204.md), K-132). Đây là lỗi tạm thời phía Google, nhưng chính sách "dừng ở lỗi đầu tiên" khiến cả run 168 request trở thành vô dụng. Muốn chạy lại so sánh dense và hybrid thì cần chịu được kiểu lỗi này mà không mở cửa cho việc đốt quota.

## Đã làm

**`OverloadRetry`** bọc **ngoài** `GuardedProvider`:

```
chat service → OverloadRetry ─ lần đầu → GuardedProvider, lô của câu hỏi ─┐
                             └ thử lại → GuardedProvider, lô thử lại ─────┴→ Gemini adapter → pacing (httpx)
```

- Vì retry nằm ngoài guard, **lần gọi lại cũng được ghi vào ledger trước khi gửi** và đi qua pacing như mọi request khác. Đặt ngược lại thì lần gọi lại sẽ lọt khỏi ledger.
- **Chỉ thử lại khi** lỗi là `model_unavailable` với `details.reason == "overloaded"` (adapter Gemini gán cho HTTP 5xx), **và** cả ba điều kiện sau đều đúng:
  - câu hỏi còn lượt (tối đa **1** lần mỗi câu);
  - cả run còn lượt (tối đa **5** lần mỗi run);
  - deadline của câu còn hơn 30 s chờ cộng 20 s làm việc.
- Chờ **30 s** rồi gọi lại đúng lời gọi đó (sinh câu trả lời hoặc đếm token). Lần thứ hai lỗi nữa thì run dừng như cũ.
- **Không thử lại:** hết quota (429, `reason: quota`), bị từ chối (4xx), lỗi mạng, timeout, lỗi ledger, output không hợp lệ, và lỗi không có `reason`.

**Trần request:**

| | Trước K-134 | Bản 07/12 (lỗi) | Từ 29/12 |
|---|---|---|---|
| Mỗi câu (sinh câu trả lời / đếm token) | 2 / 7 | 3 / 8 | 2 / 7 |
| Lô thử lại dùng chung | không có | không có | 5 / 5 |
| Cả run test2 (39 câu) | 78 / 273 | 83 / 278 | 83 / 278 |

- Lần thử lại lấy từ một lô riêng dùng chung cả run, nên các lô cộng lại đúng bằng trần cả run và ledger tự chặn khi hết 5 lượt.
- Chính sách thử lại nằm **trong plan**, nên `plan_sha256` đổi: mọi file approval cũ hết hiệu lực.
- Số request dự kiến không đổi (khoảng 312 mỗi mode test2, khoảng 26 phút); trần chỉ là giới hạn trên.
- `plan` test2 từ 29/12: dense `05b8543c…`, hybrid `de32721c…`. Hash bản 07/12 (`11a0661f…`, `ee5e3c43…`) hết hiệu lực.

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

## Lỗi trần request (sửa 29/12/2026)

- **Phát hiện:** lần chạy dense được duyệt ngày 29/12 dừng khi tạo ledger với `Batch allocations exceed total cap`. Chưa có lời gọi Gemini nào.
- **Vì sao test bỏ sót:** test chạy thật chỉ dùng 4 câu. Với 4 câu, 4 × 3 = 12 không vượt 13, nên đạt. Lỗi chỉ lộ khi có từ 6 câu.
- **Test mới:** `test_full_size_plan_grant_is_accepted_by_the_ledger` tạo ledger với đủ số câu của test2 và dev2, cho cả dense và hybrid. Test hỏng 4/4 trước khi sửa và đạt sau khi sửa.
- **Chạy thử đủ kích thước:** 39 câu với E5 thật và Gemini giả, có một lần quá tải: hoàn tất, 273 lần đếm token và 40 lần sinh, dọn sạch.
- **Kiểm chứng:** eval 538/538 đạt (418 không dùng DB, 120 trên PostgreSQL và Qdrant thật). Ruff sạch.
