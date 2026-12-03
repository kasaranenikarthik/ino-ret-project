## Relevance judgments (pilot)

### Judged recipes per query

| Query | Query text | Judged | Grade 2 | Grade 1 | Grade 0 | Duplicates (same grade) |
|---|---|---|---|---|---|---|
| 1 | chickpeas, canned tomatoes, spinach | 28 | 5 | 5 | 18 | 0 |
| 2 | ground beef, potatoes, cheddar cheese, green beans | 17 | 7 | 5 | 5 | 0 |
| 3 | eggs, spinach, feta, 20 minutes | 20 | 4 | 6 | 10 | 1 |
| 4 | chicken thighs, rice, broccoli, 40 minutes | 21 | 5 | 5 | 11 | 0 |
| 5 | salmon, lemon, 20 minutes | 21 | 7 | 4 | 10 | 0 |
| 6 | chicken breast, salsa, black beans, corn, slow cooker | 17 | 7 | 3 | 7 | 0 |
| 7 | oats, bananas, peanut butter, no oven | 22 | 7 | 3 | 12 | 0 |
| 8 | zucchini, parmesan, grill | 16 | 7 | 3 | 6 | 0 |
| 9 | leftover rice, eggs, green onions, 20 minutes, no oven | 20 | 7 | 3 | 10 | 0 |
| 10 | shrimp, garlic, lemon, 30 minutes, grill | 23 | 7 | 3 | 13 | 0 |
| all |  | 205 | 63 | 40 | 102 | 1 |

*File: `judgments_pilot.csv`*

### Judging rounds

| Sheet | Judged | Grade 2 | Grade 1 | Grade 0 |
|---|---|---|---|---|
| annote.csv | 184 | 63 | 40 | 81 |
| pilot_topup.csv | 21 | 0 | 0 | 21 |

*File: `judging_rounds_pilot.csv`*

### Grades by the ranking that found the recipe

| Found by | Judged | Grade 2 | Grade 1 | Grade 0 |
|---|---|---|---|---|
| rubric ranking only | 84 | 56 | 28 | 0 |
| BM25 (pool) only | 84 | 0 | 3 | 81 |
| rubric ranking and BM25 (pool) | 16 | 7 | 9 | 0 |
| added from bm25_pilot | 21 | 0 | 0 | 21 |

*File: `judgments_by_source_pilot.csv`*
