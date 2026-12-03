# Regression lexical_spike_20261203T080737Z_63d1eb4b/hybrid_b

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `hybrid_b` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 62.4 s · total 71.3 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.606 | 0.909 | 0.852 | 0.841 | 0.955 | 67.3 | 110.1 |
| conflict | 3 | 3 | 0.500 | 1.000 | 1.000 | 0.909 | 1 | 63.8 | 65.0 |
| follow_up | 5 | 5 | 0.600 | 1.000 | 0.750 | 0.858 | 1 | 63.3 | 102.9 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 64.7 | 64.7 |
| multi_doc | 4 | 4 | 0.375 | 0.750 | 0.875 | 0.710 | 1 | 71.3 | 74.0 |
| no_diacritics | 6 | 6 | 0.833 | 0.833 | 0.833 | 0.833 | 0.833 | 83.9 | 110.1 |
| table | 2 | 2 | 0.167 | 1.000 | 0.750 | 0.825 | 1 | 87.5 | 110.5 |
| text | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 76.6 | 76.6 |
| unanswerable | 3 | 0 | — | — | — | — | — | 97.3 | 106.4 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
