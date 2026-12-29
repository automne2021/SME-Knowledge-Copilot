# Yêu cầu phi chức năng và rủi ro AI

Phiên bản 1.0 · Mã NFR lấy từ [spec](../../SME_Knowledge_Copilot_RAG_Specification.md) mục 13

## 1. Yêu cầu phi chức năng

**Đạt**: có test hoặc số đo. **Một phần**: có cơ chế nhưng còn chỗ chưa kiểm chứng, nêu ở cột cuối.

| Mã | Yêu cầu, nói theo người dùng | Bằng chứng | Tình trạng | Còn thiếu |
|---|---|---|---|---|
| NFR-01 Đúng đắn | Tài liệu xử lý dở hoặc đã xóa không bao giờ được dùng để trả lời | `test_publish_rollback_never_marks_staging_ready_then_retries`, `test_delete_race_after_vector_query_revalidates_sql` · AT-R07, 08, 16 | Đạt | |
| NFR-02 Tin cậy | Bộ xử lý chết thì việc được làm lại, không sinh dữ liệu trùng | `test_kill_restart_after_partial_upsert_then_orphan_cleanup` · AT-R06, 19 | Đạt | |
| NFR-03 Tách biệt | Không ai thấy tài liệu của workspace khác | `test_documents_are_workspace_scoped_and_deleted_checked_after_scope`, `test_client_cannot_inject_identity_or_role` · AT-R09 | Đạt | Mới demo một workspace |
| NFR-04 Bảo mật file | File giả loại, quá lớn hoặc có đường dẫn lạ bị chặn; nội dung file không được chạy | `test_file_validation`, `test_archive_limits_checked_before_xml`, `test_unsafe_storage_path_fails_closed_without_touching_outside_file` · AT-R04, 14 | Đạt | Chưa quét virus |
| NFR-05 Trích dẫn đúng | Trích dẫn luôn trỏ về đoạn đã thật sự đưa cho AI | `test_grounded_trusted_citations_and_unchanged_replay` · 36/36 trích dẫn đúng khi người chấm | Đạt | |
| NFR-06 Theo dõi được | Tra được một yêu cầu hỏng ở bước nào mà không lộ nội dung | `test_unhandled_error_keeps_request_id_without_leaking_exception`, `test_file_failure_is_retried_and_logs_keep_no_source_text` | Một phần | Chưa có dashboard hay cảnh báo ([roadmap 12](../roadmap/12-observability.md)) |
| NFR-07 Lặp lại được | Chạy lại phép đo biết chắc dùng model, cấu hình, dữ liệu nào | Khóa revision model, hash cấu hình và bộ câu hỏi; `test_snapshot_tampering_is_detected` · AT-R22 | Đạt | Google có thể đổi model phía sau cùng một tên |
| NFR-08 Dễ dùng | Người dùng luôn biết hệ thống đang làm gì, trống hay lỗi | Test giao diện cho từng trạng thái · AT-R23 | Một phần | Chưa có người dùng thử |
| NFR-09 Cài được | Người khác cài và chạy theo README | [Cài sạch từ bản clone](../fresh-setup-20261112.md) | Một phần | Mới kiểm chứng trên Windows ([roadmap 11](../roadmap/11-deploy-linux-docker.md)) |
| NFR-10 Tốc độ | Biết thời gian chờ thường gặp, đo chứ không đoán | Trả lời: p50 39 giây, p95 45 giây; tìm kiếm: p50 111 ms, p95 167 ms | Một phần | Số 39 giây gồm thời gian giãn nhịp cho gói miễn phí. Chưa đo khi nhiều người dùng cùng lúc |
| NFR-11 Tài nguyên | Chạy được trên laptop, thiếu bộ nhớ thì báo lỗi rõ | E5 chạy CPU, mỗi lô 4 đoạn; có mã lỗi riêng khi thiếu bộ nhớ | Một phần | Chưa đo mức dùng RAM |
| NFR-12 Riêng tư | Không gửi dữ liệu mật ra ngoài khi chưa được phép | Chỉ dùng tài liệu giả lập; khóa và file riêng không đưa vào Git | Một phần | Đoạn trích được gửi tới Gemini, xem R4 |

Nguồn số đo: [README](../../README.md), [đo hybrid](../hybrid-eval-20261203.md).

## 2. Rủi ro riêng của AI

| Mã | Rủi ro | Hậu quả | Cách giảm | Bằng chứng | Còn lại |
|---|---|---|---|---|---|
| R1 | **Bịa đặt**: AI trả lời điều tài liệu không nói | Nhân viên làm sai quy định | Chỉ trả lời từ đoạn được cấp; thiếu căn cứ thì từ chối (US-04) | Từ chối đúng 4/4 câu không có đáp án; 34/34 ý được tài liệu hỗ trợ | Bộ đo nhỏ, dữ liệu giả lập |
| R2 | **Tin quá mức**: thấy có trích dẫn là tin | Áp dụng một ý mà nguồn không thật sự nói | Mở đúng đoạn nguồn (US-05); nhãn "AI-generated"; không hiện điểm tin cậy | Trích dẫn đúng mã chưa chứng minh ý đúng nghĩa, nên có người chấm riêng | Chưa quan sát người dùng thật có mở nguồn không (A3) |
| R3 | **Prompt injection**: chỉ dẫn cài trong tài liệu | AI bị dẫn sai hoặc lộ thông tin | Tài liệu chỉ là dữ liệu; AI không có công cụ, không truy cập mạng; giao diện hiện chữ thường (US-11) | AT-R14: 2/2 tình huống tấn công với model thật cho kết quả đúng | Hai tình huống không chứng minh miễn nhiễm |
| R4 | **Lộ dữ liệu ra ngoài**: đoạn trích gửi tới Gemini | Lộ thông tin công ty | Chỉ gửi câu hỏi và các đoạn được chọn, không gửi tên file hay cả kho | Đọc được trong mã nguồn phần dựng yêu cầu | Trước khi dùng tài liệu thật phải xem điều khoản của gói đang dùng, hoặc chạy model tại chỗ ([roadmap 10](../roadmap/10-llm-provider-local.md)) |
| R5 | **Từ chối nhầm**: có đáp án mà không tìm ra | Người dùng mất niềm tin, quay lại hỏi người | Đo riêng tỉ lệ từ chối nhầm; tìm kiếm hybrid cho câu không dấu | 0/25 trên bộ M1. Tìm kiếm mặc định còn yếu với câu gõ không dấu | Hybrid chưa bật mặc định |
| R6 | **Phụ thuộc nhà cung cấp**: hết hạn mức, quá tải, đổi model | Không trả lời được, hoặc chất lượng đổi mà không biết | Báo lỗi kèm lý do (US-09); chạy lại bộ câu hỏi khi đổi model | Một câu held-out gặp lỗi 503 và vẫn bị tính là không đạt | Chỉ có một nhà cung cấp |
