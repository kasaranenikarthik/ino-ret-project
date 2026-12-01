## Evaluation

Judgments: `qrels/pilot_qrels.txt`, `qrels/pilot_topup_qrels.txt`. Unjudged recipes count as grade 0.

| Run | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 |
|---|---|---|---|---|---|
| bm25_pilot | 10 | 0.138 | 0.16 | 0.06 | 100% |

### By query type

| Run | Query type | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) |
|---|---|---|---|---|---|
| bm25_pilot | Ingredients only | 2 | 0.228 | 0.30 | 0.05 |
| bm25_pilot | Ingredients and time | 3 | 0.040 | 0.03 | 0.03 |
| bm25_pilot | Ingredients and equipment | 3 | 0.269 | 0.30 | 0.13 |
| bm25_pilot | Ingredients, time and equipment | 2 | 0.000 | 0.00 | 0.00 |

### bm25_pilot: per query

| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 |
|---|---|---|---|---|---|
| 1. chickpeas, canned tomatoes, spinach | Ingredients only | 0.000 | 0.00 | 0.00 | 100% |
| 2. ground beef, potatoes, cheddar cheese, green beans | Ingredients only | 0.456 | 0.60 | 0.10 | 100% |
| 3. eggs, spinach, feta, 20 minutes | Ingredients and time | 0.121 | 0.10 | 0.10 | 100% |
| 4. chicken thighs, rice, broccoli, 40 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% |
| 5. salmon, lemon, 20 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% |
| 6. chicken breast, salsa, black beans, corn, slow cooker | Ingredients and equipment (required) | 0.279 | 0.40 | 0.10 | 100% |
| 7. oats, bananas, peanut butter, no oven | Ingredients and equipment (excluded) | 0.000 | 0.00 | 0.00 | 100% |
| 8. zucchini, parmesan, grill | Ingredients and equipment (required) | 0.527 | 0.50 | 0.30 | 100% |
| 9. leftover rice, eggs, green onions, 20 minutes, no oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% |
| 10. shrimp, garlic, lemon, 30 minutes, grill | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% |
| **Mean** | | **0.138** | **0.16** | **0.06** | 100% |
