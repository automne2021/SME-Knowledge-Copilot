# Regression regression_hybrid-e5-bm25-rrf60-c10-v2_20261203T102721Z_c3effb7d

- Dataset `eval\snapshots\reviewed-v2` · split `test2` · config `hybrid-e5-bm25-rrf60-c10-v2` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 48.3 s · total 60.5 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 39 | 34 | 0.510 | 0.975 | 0.810 | 0.858 | 1 | 199.4 | 236.6 |
| conflict | 5 | 5 | 0.200 | 0.933 | 0.700 | 0.805 | 1 | 198.7 | 213.1 |
| follow_up | 3 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 161.4 | 201.2 |
| identifier | 7 | 7 | 0.929 | 1.000 | 1.000 | 1.000 | 1 | 199.4 | 206.5 |
| multi_doc | 4 | 4 | 0.333 | 0.875 | 0.875 | 0.785 | 1 | 200.7 | 208.7 |
| no_diacritics | 2 | 2 | 0.000 | 1.000 | 0.350 | 0.509 | 1 | 204.4 | 236.6 |
| table | 6 | 6 | 0.083 | 1.000 | 0.556 | 0.729 | 1 | 207.7 | 229.4 |
| text | 7 | 7 | 0.714 | 1.000 | 0.929 | 0.947 | 1 | 198.7 | 255.7 |
| unanswerable | 5 | 0 | — | — | — | — | — | 193.8 | 210.5 |

Câu không trả lời được có kết quả trả về: 5/5 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
