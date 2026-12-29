# Bảng truy vết: nhu cầu → use case → story → test

Phiên bản 1.0 · Mã FR, UC, AT-R lấy từ [spec](../../SME_Knowledge_Copilot_RAG_Specification.md)

## Nhu cầu

| Mã | Nhu cầu | Giả định liên quan ([PRD](prd.md#giả-định-và-câu-hỏi-mở)) |
|---|---|---|
| N1 | Tìm đúng quy định mà không phải đoán file | A1 |
| N2 | Đủ chắc để áp dụng, không phải hỏi lại | A2, A3 |
| N3 | Biết khi nào phải dừng và hỏi người khác | A4 |
| N4 | Giữ kho tài liệu đúng và mới, ít công sức | A1 |
| N5 | Hỏi mà không lo người khác biết, không lộ tài liệu ra ngoài phạm vi | A6 |
| N6 | Biết thay đổi có làm chất lượng tốt lên không | Không có |

## Truy vết

| Nhu cầu | Use case | Story | Yêu cầu | Nghiệm thu | Test đại diện |
|---|---|---|---|---|---|
| N4 | UC-01 | [US-01](user-stories.md) | FR-01, 02, 29 | AT-R01, 04, 05, 09 | `test_upload_queues_one_atomic_revision_job`, `test_file_validation`, `test_duplicate_renamed_and_cross_workspace`, `test_member_and_anonymous_cannot_upload` |
| N4 | UC-01 | US-02 | FR-03–06, 30, 31 | AT-R01–03, 06–08 | `test_complete_generation_has_exact_sql_vector_and_source_mapping`, `test_publish_rollback_never_marks_staging_ready_then_retries`, `test_parser_errors_are_real_terminal_job_states`, `test_kill_restart_after_partial_upsert_then_orphan_cleanup`, `test_retry_api_is_admin_scoped_and_idempotent` |
| N1, N2 | UC-02 | US-03 | FR-10, 11, 16, 17 | AT-R11, 13 | `test_grounded_trusted_citations_and_unchanged_replay`, `test_repair_once_then_success_and_citation_from_final_context_only`, `test_invalid_second_response_is_technical_and_provider_error_not_repaired` |
| N3 | UC-02 | US-04 | FR-18 | AT-R12, 20 | `test_no_sources_abstains_without_provider_and_replays`, `test_partial_conflict_and_model_abstention_has_no_free_form_claims` |
| N2 | UC-03 | US-05 | FR-20 | AT-R02, 16, 18, 23 | `test_pdf_bytes_and_docx_extracted_text_source`, `test_docx_table_header_and_order_have_provenance`, `test_delete_ready_hides_source_then_cleans_all_layers_and_reupload` |
| N4 | UC-04 | US-06 | FR-07, 32 | AT-R16–18 | `test_production_search_keeps_only_unrelated_active_source_before_cleanup`, `test_delete_during_generation_fails_without_resurrecting_trace_or_answer`, `test_cleanup_failure_stays_hidden_exhausts_and_concurrent_admin_retry` |
| N5 | UC-02 | US-07 | FR-19, 29 | AT-R09, 19 | `test_session_owner_including_admin_and_runs`, `test_session_changes_are_owner_only_including_admin`, `test_delete_is_refused_while_a_query_is_running` |
| N1, N5 | UC-02 | US-08 | FR-11 | AT-R09 | `test_folder_scope_intersection_and_move_between_queries`, `test_empty_or_nonready_folder_abstains_without_inference` |
| N3 | UC-02 | US-09 | FR-05, 26 | AT-R15 | `test_provider_failure_reason_reaches_client_and_replay`, `test_technical_failure_is_not_empty_success`, `test_hung_provider_call_times_out_at_the_call_bound` |
| N6 | UC-05, UC-06 | US-10 | FR-12, 13, 23–25 | AT-R10, 21, 22; một phần AT-R25 | `test_compare_lists_improved_and_regressed_questions`, `test_compare_refuses_different_dataset_or_split`, `test_technical_failure_scores_zero_not_dropped` |
| N2, N5 | UC-02 | US-11 | FR-16, NFR-04, NFR-12 | AT-R14 | `test_adversarial_document_remains_inert_data`, `test_plaintext_source_is_literal_and_inactive_chunk_unavailable` |

Yêu cầu phi chức năng được truy vết riêng ở [nfr.md](nfr.md). Test nằm trong `backend/tests/` và `eval/tests/`. Kết quả nghiệm thu AT-R01–23: [report](../final-acceptance-20261112.md).

## Chỗ còn hở

| Yêu cầu | Tình trạng |
|---|---|
| FR-08, 09 (cập nhật, phiên bản tài liệu) | Chưa có story; [roadmap 09](../roadmap/09-document-versioning.md) |
| FR-14 (reranker) | Chưa làm; task tùy chọn của [roadmap 02](../roadmap/02-hybrid-search-reranker.md) |
| FR-21 (hỏi nối tiếp) | Chưa làm; [roadmap 06](../roadmap/06-follow-up-questions.md) |
| FR-15, 22, 27, 28 | Ưu tiên P1, chưa có story |
| Scenario "Cần nhiều tài liệu" (US-03) | Chất lượng thật chỉ được người chấm trên bộ câu hỏi, test tự động chỉ kiểm cơ chế trích dẫn |
| Nhu cầu N1–N5 | Là giả định, chưa kiểm chứng với người dùng; cách kiểm chứng ở [kế hoạch](interview-plan.md) |
