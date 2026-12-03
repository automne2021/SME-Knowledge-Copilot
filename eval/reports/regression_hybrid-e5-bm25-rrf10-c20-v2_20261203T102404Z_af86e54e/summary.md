# Regression regression_hybrid-e5-bm25-rrf10-c20-v2_20261203T102404Z_af86e54e

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `hybrid-e5-bm25-rrf10-c20-v2` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 49.3 s · total 57.4 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.606 | 0.909 | 0.848 | 0.838 | 0.955 | 120.3 | 169.8 |
| conflict | 3 | 3 | 0.500 | 1.000 | 1.000 | 0.909 | 1 | 130.6 | 138.5 |
| follow_up | 5 | 5 | 0.600 | 1.000 | 0.733 | 0.845 | 1 | 117.0 | 136.8 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 169.8 | 169.8 |
| multi_doc | 4 | 4 | 0.375 | 0.750 | 0.875 | 0.710 | 1 | 129.7 | 177.3 |
| no_diacritics | 6 | 6 | 0.833 | 0.833 | 0.833 | 0.833 | 0.833 | 118.2 | 123.0 |
| table | 2 | 2 | 0.167 | 1.000 | 0.750 | 0.825 | 1 | 106.7 | 132.1 |
| text | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 147.8 | 147.8 |
| unanswerable | 3 | 0 | — | — | — | — | — | 116.5 | 120.6 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
