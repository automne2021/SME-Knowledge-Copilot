# Regression lexical_spike_20261203T080737Z_63d1eb4b/lexical_a

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `lexical_a` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 62.4 s · total 71.3 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.561 | 0.735 | 0.759 | 0.714 | 0.818 | 24.7 | 66.2 |
| conflict | 3 | 3 | 0.500 | 0.833 | 1.000 | 0.830 | 1 | 31.8 | 35.5 |
| follow_up | 5 | 5 | 0.800 | 0.800 | 0.800 | 0.845 | 0.800 | 23.2 | 24.7 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 25.8 | 25.8 |
| multi_doc | 4 | 4 | 0.375 | 0.500 | 0.750 | 0.537 | 0.750 | 60.5 | 116.7 |
| no_diacritics | 6 | 6 | 0.667 | 0.833 | 0.700 | 0.731 | 0.833 | 20.2 | 31.9 |
| table | 2 | 2 | 0.167 | 0.833 | 0.750 | 0.729 | 1 | 38.0 | 54.9 |
| text | 1 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 28.6 | 28.6 |
| unanswerable | 3 | 0 | — | — | — | — | — | 20.7 | 22.2 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
