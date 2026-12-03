## Relevance judgments (eval)

### Judged recipes per query

| Query | Query text | Judged | Grade 2 | Grade 1 | Grade 0 | Duplicates (same grade) |
|---|---|---|---|---|---|---|
| 101 | mushrooms, spinach, eggs | 17 | 7 | 4 | 6 | 0 |
| 103 | chicken thighs, potatoes, carrots | 19 | 7 | 5 | 7 | 0 |
| 104 | sausage, potatoes, green beans | 13 | 7 | 4 | 2 | 0 |
| 106 | bacon, potatoes, eggs, cheddar cheese | 19 | 8 | 6 | 5 | 1 |
| 107 | sweet potato, black beans | 20 | 3 | 7 | 10 | 0 |
| 108 | pork chops, apples | 20 | 7 | 4 | 9 | 0 |
| 110 | zucchini, carrots, eggs | 19 | 7 | 3 | 9 | 0 |
| 111 | eggs, bacon, cheddar cheese, 15 minutes | 20 | 7 | 3 | 10 | 0 |
| 112 | shrimp, garlic, 15 minutes | 22 | 7 | 3 | 12 | 0 |
| 114 | chicken breast, rice, 30 minutes | 20 | 7 | 3 | 10 | 0 |
| 115 | mushrooms, green onions, eggs, 10 minutes | 21 | 6 | 4 | 11 | 0 |
| 116 | sausage, potatoes, 30 minutes | 21 | 7 | 3 | 11 | 0 |
| 117 | yogurt, bananas, 10 minutes | 21 | 7 | 5 | 9 | 0 |
| 120 | chicken thighs, potatoes, carrots, 60 minutes | 21 | 7 | 3 | 11 | 0 |
| 121 | chicken thighs, potatoes, carrots, slow cooker | 20 | 5 | 5 | 10 | 0 |
| 123 | pork chops, apples, slow cooker | 28 | 5 | 6 | 17 | 1 |
| 124 | salmon, lemon, grill | 24 | 7 | 3 | 14 | 0 |
| 126 | eggs, cheddar cheese, microwave | 19 | 7 | 3 | 9 | 1 |
| 128 | chickpeas, garlic, lemon, food processor | 20 | 7 | 3 | 10 | 0 |
| 129 | chicken breast, broccoli, no oven | 22 | 7 | 3 | 12 | 0 |
| 130 | potatoes, bacon, cheddar cheese, no stovetop | 20 | 7 | 3 | 10 | 4 |
| 131 | eggs, cheddar cheese, 5 minutes, microwave | 21 | 6 | 4 | 11 | 1 |
| 132 | salmon, lemon, 30 minutes, grill | 21 | 7 | 3 | 11 | 2 |
| 133 | potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | 20 | 7 | 3 | 10 | 4 |
| 134 | chicken breast, broccoli, rice, 30 minutes, no oven | 21 | 7 | 3 | 11 | 0 |
| 135 | apples, oats, 10 minutes, microwave | 18 | 7 | 4 | 7 | 0 |
| 139 | sausage, potatoes, 45 minutes, oven | 20 | 7 | 3 | 10 | 0 |
| 140 | bananas, yogurt, 5 minutes, blender | 21 | 7 | 5 | 9 | 0 |
| all |  | 568 | 187 | 108 | 273 | 14 |

*File: `judgments_eval.csv`*

### Judging rounds

| Sheet | Judged | Grade 2 | Grade 1 | Grade 0 |
|---|---|---|---|---|
| eval_pool.csv | 533 | 187 | 106 | 240 |
| eval_topup.csv | 35 | 0 | 2 | 33 |

*File: `judging_rounds_eval.csv`*

### Grades by the ranking that found the recipe

| Found by | Judged | Grade 2 | Grade 1 | Grade 0 |
|---|---|---|---|---|
| rubric ranking only | 253 | 172 | 81 | 0 |
| BM25 (pool) only | 253 | 1 | 12 | 240 |
| rubric ranking and BM25 (pool) | 27 | 14 | 13 | 0 |
| added from bm25_eval | 35 | 0 | 2 | 33 |

*File: `judgments_by_source_eval.csv`*
