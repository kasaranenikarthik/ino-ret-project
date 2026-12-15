## Relevance judgments (eval)

### Judged recipes per query

| Query | Query text | Judged | Grade 2 | Grade 1 | Grade 0 | Duplicates (same grade) |
|---|---|---|---|---|---|---|
| 101 | mushrooms, spinach, eggs | 21 | 7 | 7 | 7 | 0 |
| 103 | chicken thighs, potatoes, carrots | 25 | 7 | 11 | 7 | 0 |
| 104 | sausage, potatoes, green beans | 16 | 10 | 4 | 2 | 0 |
| 106 | bacon, potatoes, eggs, cheddar cheese | 22 | 11 | 6 | 5 | 1 |
| 107 | sweet potato, black beans | 21 | 3 | 7 | 11 | 0 |
| 108 | pork chops, apples | 24 | 9 | 6 | 9 | 0 |
| 110 | zucchini, carrots, eggs | 25 | 7 | 9 | 9 | 0 |
| 111 | eggs, bacon, cheddar cheese, 15 minutes | 35 | 7 | 11 | 17 | 0 |
| 112 | shrimp, garlic, 15 minutes | 35 | 7 | 9 | 19 | 0 |
| 114 | chicken breast, rice, 30 minutes | 35 | 7 | 6 | 22 | 0 |
| 115 | mushrooms, green onions, eggs, 10 minutes | 36 | 6 | 4 | 26 | 0 |
| 116 | sausage, potatoes, 30 minutes | 34 | 7 | 7 | 20 | 0 |
| 117 | yogurt, bananas, 10 minutes | 26 | 7 | 6 | 13 | 0 |
| 120 | chicken thighs, potatoes, carrots, 60 minutes | 31 | 7 | 6 | 18 | 1 |
| 121 | chicken thighs, potatoes, carrots, slow cooker | 24 | 5 | 5 | 14 | 0 |
| 123 | pork chops, apples, slow cooker | 33 | 5 | 6 | 22 | 1 |
| 124 | salmon, lemon, grill | 29 | 9 | 5 | 15 | 0 |
| 126 | eggs, cheddar cheese, microwave | 23 | 7 | 7 | 9 | 1 |
| 128 | chickpeas, garlic, lemon, food processor | 23 | 7 | 6 | 10 | 0 |
| 129 | chicken breast, broccoli, no oven | 30 | 7 | 6 | 17 | 0 |
| 130 | potatoes, bacon, cheddar cheese, no stovetop | 32 | 7 | 5 | 20 | 4 |
| 131 | eggs, cheddar cheese, 5 minutes, microwave | 37 | 6 | 7 | 24 | 1 |
| 132 | salmon, lemon, 30 minutes, grill | 34 | 7 | 7 | 20 | 2 |
| 133 | potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | 31 | 7 | 5 | 19 | 5 |
| 134 | chicken breast, broccoli, rice, 30 minutes, no oven | 37 | 7 | 8 | 22 | 0 |
| 135 | apples, oats, 10 minutes, microwave | 25 | 8 | 4 | 13 | 0 |
| 139 | sausage, potatoes, 45 minutes, oven | 33 | 7 | 5 | 21 | 0 |
| 140 | bananas, yogurt, 5 minutes, blender | 26 | 9 | 7 | 10 | 0 |
| all |  | 803 | 200 | 182 | 421 | 16 |

*File: `judgments_eval.csv`*

### Judging rounds

| Sheet | Judged | Grade 2 | Grade 1 | Grade 0 |
|---|---|---|---|---|
| eval_pool.csv | 533 | 187 | 106 | 240 |
| eval_topup.csv | 35 | 0 | 2 | 33 |
| eval_topup_filter.csv | 95 | 0 | 7 | 88 |
| eval_topup_planner.csv | 15 | 0 | 2 | 13 |
| eval_topup_ranked.csv | 125 | 13 | 65 | 47 |

*File: `judging_rounds_eval.csv`*

### Grades by the ranking that found the recipe

| Found by | Judged | Grade 2 | Grade 1 | Grade 0 |
|---|---|---|---|---|
| rubric ranking only | 253 | 172 | 81 | 0 |
| BM25 (pool) only | 253 | 1 | 12 | 240 |
| rubric ranking and BM25 (pool) | 27 | 14 | 13 | 0 |
| added from bm25_eval | 35 | 0 | 2 | 33 |
| added from bm25_filter_eval | 95 | 0 | 7 | 88 |
| added from planner_eval | 15 | 0 | 2 | 13 |
| added from ranked_eval | 125 | 13 | 65 | 47 |

*File: `judgments_by_source_eval.csv`*
