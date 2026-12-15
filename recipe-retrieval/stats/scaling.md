## Scaling check

Indexes over the first 10%, 50% and 100% of the corpus (recipes in id order); latency per query over the evaluation queries, after a warm-up run.

| Corpus | Recipes | Build time | Index size | Distinct terms |
|---|---|---|---|---|
| 10% | 223,114 | 8 s | 0.10 GB | 19,500 |
| 50% | 1,115,571 | 18 s | 0.59 GB | 67,532 |
| 100% | 2,231,142 | 45 s | 1.65 GB | 171,509 |

| System | Median at 10% | Median at 50% | Median at 100% | 95th pct at 100% |
|---|---|---|---|---|
| BM25 | 28 ms | 140 ms | 315 ms | 470 ms |
| BM25 with filtering | 30 ms | 146 ms | 346 ms | 480 ms |
| Filter-aware planner | 29 ms | 129 ms | 308 ms | 481 ms |
| Constraint-aware ranking | 40 ms | 155 ms | 368 ms | 704 ms |
