# 02-T1 lexical spike — so sánh cấu hình

## Recall@5 theo slice (mẫu số = số câu có đáp án)

| Slice | n | dense | lexical_a | lexical_b | hybrid_a | hybrid_b |
|---|---:|---:|---:|---:|---:|---:|
| overall | 22 | 0.841 | 0.735 | 0.932 | 0.773 | 0.909 |
| conflict | 3 | 0.833 | 0.833 | 1.000 | 0.833 | 1.000 |
| follow_up | 5 | 1.000 | 0.800 | 0.800 | 0.800 | 1.000 |
| identifier | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| multi_doc | 4 | 0.750 | 0.500 | 0.875 | 0.625 | 0.750 |
| no_diacritics | 6 | 0.667 | 0.833 | 1.000 | 0.833 | 0.833 |
| table | 2 | 1.000 | 0.833 | 1.000 | 1.000 | 1.000 |
| text | 1 | 1.000 | 0.000 | 1.000 | 0.000 | 1.000 |

## Tổng (overall)

| Config | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| dense | 0.561 | 0.841 | 0.811 | 0.785 | 0.909 | 59.2 | 100.8 |
| lexical_a | 0.561 | 0.735 | 0.759 | 0.714 | 0.818 | 24.7 | 66.2 |
| lexical_b | 0.674 | 0.932 | 0.902 | 0.887 | 0.955 | 7.4 | 9.7 |
| hybrid_a | 0.606 | 0.773 | 0.803 | 0.759 | 0.864 | 93.8 | 155.7 |
| hybrid_b | 0.606 | 0.909 | 0.852 | 0.841 | 0.955 | 67.3 | 110.1 |

## Câu thay đổi so với dense (theo Recall@5, hòa thì MRR@5)

- **lexical_a**: tốt lên 3: v2q015 (table), v2q055 (no_diacritics), v2q069 (follow_up); kém đi 6: v2q008 (text), v2q016 (table), v2q029 (multi_doc), v2q032 (multi_doc), v2q049 (no_diacritics), v2q071 (follow_up)
- **lexical_b**: tốt lên 6: v2q015 (table), v2q029 (multi_doc), v2q034 (conflict), v2q049 (no_diacritics), v2q054 (no_diacritics), v2q055 (no_diacritics); kém đi 2: v2q069 (follow_up), v2q071 (follow_up)
- **hybrid_a**: tốt lên 3: v2q049 (no_diacritics), v2q055 (no_diacritics), v2q069 (follow_up); kém đi 4: v2q008 (text), v2q029 (multi_doc), v2q032 (multi_doc), v2q071 (follow_up)
- **hybrid_b**: tốt lên 4: v2q015 (table), v2q034 (conflict), v2q049 (no_diacritics), v2q055 (no_diacritics); kém đi 1: v2q071 (follow_up)

## Chỉ mục

```json
{
  "chunks": 177,
  "option_a": {
    "build_seconds": 0.444,
    "index_bytes": 3416064,
    "postings": 86522
  },
  "option_b": {
    "build_seconds": 0.602,
    "vocabulary": 24327,
    "postings": 86522,
    "points": 177
  }
}
```
