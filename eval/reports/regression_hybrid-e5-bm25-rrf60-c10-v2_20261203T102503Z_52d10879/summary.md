# Regression regression_hybrid-e5-bm25-rrf60-c10-v2_20261203T102503Z_52d10879

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `hybrid-e5-bm25-rrf60-c10-v2` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 51.8 s · total 61.6 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.606 | 0.955 | 0.867 | 0.864 | 1 | 176.8 | 217.5 |
| conflict | 3 | 3 | 0.500 | 1.000 | 1.000 | 0.909 | 1 | 173.9 | 200.8 |
| follow_up | 5 | 5 | 0.600 | 1.000 | 0.767 | 0.871 | 1 | 201.5 | 205.0 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 215.1 | 215.1 |
| multi_doc | 4 | 4 | 0.375 | 0.750 | 0.875 | 0.710 | 1 | 159.7 | 229.0 |
| no_diacritics | 6 | 6 | 0.833 | 1.000 | 0.875 | 0.905 | 1 | 172.5 | 208.0 |
| table | 2 | 2 | 0.167 | 1.000 | 0.750 | 0.825 | 1 | 173.5 | 174.3 |
| text | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 217.5 | 217.5 |
| unanswerable | 3 | 0 | — | — | — | — | — | 176.6 | 202.7 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
