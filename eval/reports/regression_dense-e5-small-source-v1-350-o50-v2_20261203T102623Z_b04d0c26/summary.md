# Regression regression_dense-e5-small-source-v1-350-o50-v2_20261203T102623Z_b04d0c26

- Dataset `eval\snapshots\reviewed-v2` · split `test2` · config `dense-e5-small-source-v1-350-o50-v2` · embedder `real-e5`
- LLM calls: 0 · status: completed
- Excluded from score: 4 (pending_ocr)
- Ingest 46.5 s · total 56.0 s

| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 39 | 34 | 0.583 | 0.897 | 0.843 | 0.840 | 0.941 | 110.7 | 167.1 |
| conflict | 5 | 5 | 0.300 | 0.800 | 0.800 | 0.789 | 1 | 120.3 | 182.2 |
| follow_up | 3 | 3 | 0.667 | 1.000 | 0.833 | 0.877 | 1 | 111.0 | 112.5 |
| identifier | 7 | 7 | 0.929 | 1.000 | 1.000 | 1.000 | 1 | 100.9 | 110.1 |
| multi_doc | 4 | 4 | 0.458 | 0.875 | 1.000 | 0.829 | 1 | 112.2 | 116.6 |
| no_diacritics | 2 | 2 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 117.2 | 123.6 |
| table | 6 | 6 | 0.333 | 1.000 | 0.694 | 0.801 | 1 | 108.4 | 129.2 |
| text | 7 | 7 | 0.857 | 1.000 | 1.000 | 0.982 | 1 | 111.9 | 167.1 |
| unanswerable | 5 | 0 | — | — | — | — | — | 103.2 | 113.8 |

Câu không trả lời được có kết quả trả về: 5/5 (chưa có ngưỡng score, nên mọi truy vấn đều có hit).
Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).
