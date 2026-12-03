# Regression lexical_spike_20261203T080737Z_63d1eb4b/dense

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `dense` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 62.4 s · total 71.3 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.561 | 0.841 | 0.811 | 0.785 | 0.909 | 59.2 | 100.8 |
| conflict | 3 | 3 | 0.500 | 0.833 | 1.000 | 0.844 | 1 | 57.2 | 58.2 |
| follow_up | 5 | 5 | 0.800 | 1.000 | 0.900 | 0.971 | 1 | 55.7 | 89.9 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 58.0 | 58.0 |
| multi_doc | 4 | 4 | 0.375 | 0.750 | 0.875 | 0.675 | 1 | 62.4 | 65.8 |
| no_diacritics | 6 | 6 | 0.500 | 0.667 | 0.583 | 0.605 | 0.667 | 75.7 | 101.5 |
| table | 2 | 2 | 0.167 | 1.000 | 0.667 | 0.772 | 1 | 79.0 | 100.8 |
| text | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 68.4 | 68.4 |
| unanswerable | 3 | 0 | — | — | — | — | — | 90.4 | 99.3 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
