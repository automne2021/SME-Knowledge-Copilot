# Regression regression_dense-e5-small-source-v1-350-o50-v2_20261203T045656Z_94e3d5c5

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `dense-e5-small-source-v1-350-o50-v2` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 62.5 s · total 70.1 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.561 | 0.841 | 0.811 | 0.785 | 0.909 | 98.1 | 156.0 |
| conflict | 3 | 3 | 0.500 | 0.833 | 1.000 | 0.844 | 1 | 110.4 | 118.1 |
| follow_up | 5 | 5 | 0.800 | 1.000 | 0.900 | 0.971 | 1 | 101.7 | 166.4 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 90.6 | 90.6 |
| multi_doc | 4 | 4 | 0.375 | 0.750 | 0.875 | 0.675 | 1 | 111.3 | 131.2 |
| no_diacritics | 6 | 6 | 0.500 | 0.667 | 0.583 | 0.605 | 0.667 | 95.9 | 99.4 |
| table | 2 | 2 | 0.167 | 1.000 | 0.667 | 0.772 | 1 | 107.5 | 140.6 |
| text | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 77.0 | 77.0 |
| unanswerable | 3 | 0 | — | — | — | — | — | 100.2 | 156.0 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
