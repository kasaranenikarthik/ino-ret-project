## Evaluation

Judgments: `qrels/eval_qrels.txt`, `qrels/eval_topup_qrels.txt`. Unjudged recipes count as grade 0.

| Run | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 |
|---|---|---|---|---|---|
| bm25_eval | 28 | 0.101 | 0.14 | 0.05 | 100% |

### By query type

| Run | Query type | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) |
|---|---|---|---|---|---|
| bm25_eval | Ingredients only | 7 | 0.274 | 0.39 | 0.16 |
| bm25_eval | Ingredients and time | 7 | 0.028 | 0.04 | 0.01 |
| bm25_eval | Ingredients and equipment | 7 | 0.071 | 0.07 | 0.04 |
| bm25_eval | Ingredients, time and equipment | 7 | 0.029 | 0.07 | 0.00 |

### bm25_eval: per query

| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 |
|---|---|---|---|---|---|
| 101. mushrooms, spinach, eggs | Ingredients only | 0.335 | 0.50 | 0.10 | 100% |
| 103. chicken thighs, potatoes, carrots | Ingredients only | 0.166 | 0.30 | 0.10 | 100% |
| 104. sausage, potatoes, green beans | Ingredients only | 0.612 | 0.80 | 0.40 | 100% |
| 106. bacon, potatoes, eggs, cheddar cheese | Ingredients only | 0.416 | 0.50 | 0.30 | 100% |
| 107. sweet potato, black beans | Ingredients only | 0.116 | 0.10 | 0.10 | 100% |
| 108. pork chops, apples | Ingredients only | 0.148 | 0.20 | 0.10 | 100% |
| 110. zucchini, carrots, eggs | Ingredients only | 0.127 | 0.30 | 0.00 | 100% |
| 111. eggs, bacon, cheddar cheese, 15 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% |
| 112. shrimp, garlic, 15 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% |
| 114. chicken breast, rice, 30 minutes | Ingredients and time | 0.074 | 0.10 | 0.10 | 100% |
| 115. mushrooms, green onions, eggs, 10 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% |
| 116. sausage, potatoes, 30 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% |
| 117. yogurt, bananas, 10 minutes | Ingredients and time | 0.121 | 0.20 | 0.00 | 100% |
| 120. chicken thighs, potatoes, carrots, 60 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% |
| 121. chicken thighs, potatoes, carrots, slow cooker | Ingredients and equipment (required) | 0.052 | 0.10 | 0.00 | 100% |
| 123. pork chops, apples, slow cooker | Ingredients and equipment (required) | 0.000 | 0.00 | 0.00 | 100% |
| 124. salmon, lemon, grill | Ingredients and equipment (required) | 0.081 | 0.10 | 0.10 | 100% |
| 126. eggs, cheddar cheese, microwave | Ingredients and equipment (required) | 0.314 | 0.20 | 0.20 | 100% |
| 128. chickpeas, garlic, lemon, food processor | Ingredients and equipment (required) | 0.053 | 0.10 | 0.00 | 100% |
| 129. chicken breast, broccoli, no oven | Ingredients and equipment (excluded) | 0.000 | 0.00 | 0.00 | 100% |
| 130. potatoes, bacon, cheddar cheese, no stovetop | Ingredients and equipment (excluded) | 0.000 | 0.00 | 0.00 | 100% |
| 131. eggs, cheddar cheese, 5 minutes, microwave | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% |
| 132. salmon, lemon, 30 minutes, grill | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% |
| 133. potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% |
| 134. chicken breast, broccoli, rice, 30 minutes, no oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% |
| 135. apples, oats, 10 minutes, microwave | Ingredients, time and equipment | 0.123 | 0.30 | 0.00 | 100% |
| 139. sausage, potatoes, 45 minutes, oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% |
| 140. bananas, yogurt, 5 minutes, blender | Ingredients, time and equipment | 0.080 | 0.20 | 0.00 | 100% |
| **Mean** | | **0.101** | **0.14** | **0.05** | 100% |
