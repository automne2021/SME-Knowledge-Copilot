# Regression regression_hybrid-e5-bm25-rrf60-c20-v2_20261203T102245Z_a9ab15f2

- Dataset `eval\snapshots\reviewed-v2` · split `dev2` · config `hybrid-e5-bm25-rrf60-c20-v2` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 51.7 s · total 60.1 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 25 | 22 | 0.606 | 0.909 | 0.852 | 0.841 | 0.955 | 120.4 | 160.2 |
| conflict | 3 | 3 | 0.500 | 1.000 | 1.000 | 0.909 | 1 | 112.6 | 124.8 |
| follow_up | 5 | 5 | 0.600 | 1.000 | 0.750 | 0.858 | 1 | 112.7 | 133.2 |
| identifier | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 184.1 | 184.1 |
| multi_doc | 4 | 4 | 0.375 | 0.750 | 0.875 | 0.710 | 1 | 116.4 | 133.1 |
| no_diacritics | 6 | 6 | 0.833 | 0.833 | 0.833 | 0.833 | 0.833 | 117.4 | 131.0 |
| table | 2 | 2 | 0.167 | 1.000 | 0.750 | 0.825 | 1 | 142.5 | 143.5 |
| text | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1 | 160.2 | 160.2 |
| unanswerable | 3 | 0 | — | — | — | — | — | 104.4 | 121.1 |

Câu không trả lời được có kết quả trả về: 3/3 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
