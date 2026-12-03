# Regression lexical_spike_20261203T080737Z_63d1eb4b/lexical_b

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `lexical_b` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 62.4 s · total 71.3 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.674 | 0.932 | 0.902 | 0.887 | 0.955 | 7.4 | 9.7 |
| conflict | 3 | 3 | 0.500 | 1.000 | 1.000 | 0.923 | 1 | 6.7 | 6.7 |
| follow_up | 5 | 5 | 0.600 | 0.800 | 0.667 | 0.745 | 0.800 | 6.8 | 12.9 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 6.7 | 6.7 |
| multi_doc | 4 | 4 | 0.375 | 0.875 | 0.875 | 0.787 | 1 | 8.8 | 9.7 |
| no_diacritics | 6 | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 7.8 | 8.6 |
| table | 2 | 2 | 0.417 | 1.000 | 1.000 | 0.939 | 1 | 8.5 | 9.7 |
| text | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 8.2 | 8.2 |
| unanswerable | 3 | 0 | — | — | — | — | — | 7.0 | 7.2 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
