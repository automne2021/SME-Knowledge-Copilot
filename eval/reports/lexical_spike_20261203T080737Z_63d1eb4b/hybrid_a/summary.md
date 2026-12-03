# Regression lexical_spike_20261203T080737Z_63d1eb4b/hybrid_a

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `hybrid_a` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 62.4 s · total 71.3 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.606 | 0.773 | 0.803 | 0.759 | 0.864 | 93.8 | 155.7 |
| conflict | 3 | 3 | 0.500 | 0.833 | 1.000 | 0.830 | 1 | 89.0 | 93.8 |
| follow_up | 5 | 5 | 0.800 | 0.800 | 0.800 | 0.845 | 0.800 | 80.3 | 114.7 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 83.8 | 83.8 |
| multi_doc | 4 | 4 | 0.375 | 0.625 | 0.833 | 0.613 | 1 | 121.2 | 180.8 |
| no_diacritics | 6 | 6 | 0.833 | 0.833 | 0.833 | 0.833 | 0.833 | 96.4 | 133.4 |
| table | 2 | 2 | 0.167 | 1.000 | 0.667 | 0.769 | 1 | 117.0 | 155.7 |
| text | 1 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 97.0 | 97.0 |
| unanswerable | 3 | 0 | — | — | — | — | — | 110.4 | 121.5 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
