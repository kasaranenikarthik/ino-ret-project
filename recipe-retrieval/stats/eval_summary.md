## Evaluation

Judgments: `qrels/eval_qrels.txt`, `qrels/eval_topup_qrels.txt`, `qrels/eval_topup_filter_qrels.txt`, `qrels/eval_topup_planner_qrels.txt`, `qrels/eval_topup_ranked_qrels.txt`. Unjudged recipes count as grade 0. Violations@10: share of the top 10 that breaks a hard time or equipment constraint of the query, checked on the stored fields with the grader's rules; averaged over queries that have such constraints.

| Run | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 | Queries < 10 results | Violations@10 |
|---|---|---|---|---|---|---|---|
| bm25_eval | 28 | 0.097 | 0.14 | 0.05 | 100% | 0 | 60% |
| bm25_filter_eval | 28 | 0.147 | 0.20 | 0.07 | 100% | 4 | 0% |
| planner_eval | 28 | 0.157 | 0.21 | 0.08 | 100% | 0 | 0% |
| ranked_eval | 28 | 0.686 | 0.75 | 0.35 | 100% | 0 | 0% |

### By query type

| Run | Query type | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Queries < 10 results | Violations@10 |
|---|---|---|---|---|---|---|---|
| bm25_eval | Ingredients only | 7 | 0.260 | 0.39 | 0.16 | 0 | - |
| bm25_eval | Ingredients and time | 7 | 0.028 | 0.04 | 0.01 | 0 | 74% |
| bm25_eval | Ingredients and equipment | 7 | 0.071 | 0.07 | 0.04 | 0 | 29% |
| bm25_eval | Ingredients, time and equipment | 7 | 0.028 | 0.07 | 0.00 | 0 | 76% |
| bm25_filter_eval | Ingredients only | 7 | 0.260 | 0.39 | 0.16 | 0 | - |
| bm25_filter_eval | Ingredients and time | 7 | 0.131 | 0.14 | 0.06 | 1 | 0% |
| bm25_filter_eval | Ingredients and equipment | 7 | 0.122 | 0.13 | 0.07 | 1 | 0% |
| bm25_filter_eval | Ingredients, time and equipment | 7 | 0.077 | 0.13 | 0.01 | 2 | 0% |
| planner_eval | Ingredients only | 7 | 0.260 | 0.39 | 0.16 | 0 | - |
| planner_eval | Ingredients and time | 7 | 0.131 | 0.14 | 0.06 | 0 | 0% |
| planner_eval | Ingredients and equipment | 7 | 0.150 | 0.19 | 0.07 | 0 | 0% |
| planner_eval | Ingredients, time and equipment | 7 | 0.088 | 0.14 | 0.03 | 0 | 0% |
| ranked_eval | Ingredients only | 7 | 0.851 | 0.97 | 0.51 | 0 | - |
| ranked_eval | Ingredients and time | 7 | 0.582 | 0.64 | 0.19 | 0 | 0% |
| ranked_eval | Ingredients and equipment | 7 | 0.677 | 0.73 | 0.33 | 0 | 0% |
| ranked_eval | Ingredients, time and equipment | 7 | 0.634 | 0.67 | 0.36 | 0 | 0% |

### bm25_eval: per query

| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 | Results | Violations@10 |
|---|---|---|---|---|---|---|---|
| 101. mushrooms, spinach, eggs | Ingredients only | 0.335 | 0.50 | 0.10 | 100% | 100 | - |
| 103. chicken thighs, potatoes, carrots | Ingredients only | 0.166 | 0.30 | 0.10 | 100% | 100 | - |
| 104. sausage, potatoes, green beans | Ingredients only | 0.551 | 0.80 | 0.40 | 100% | 100 | - |
| 106. bacon, potatoes, eggs, cheddar cheese | Ingredients only | 0.389 | 0.50 | 0.30 | 100% | 100 | - |
| 107. sweet potato, black beans | Ingredients only | 0.116 | 0.10 | 0.10 | 100% | 100 | - |
| 108. pork chops, apples | Ingredients only | 0.137 | 0.20 | 0.10 | 100% | 100 | - |
| 110. zucchini, carrots, eggs | Ingredients only | 0.127 | 0.30 | 0.00 | 100% | 100 | - |
| 111. eggs, bacon, cheddar cheese, 15 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 100 | 80% |
| 112. shrimp, garlic, 15 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 100 | 80% |
| 114. chicken breast, rice, 30 minutes | Ingredients and time | 0.074 | 0.10 | 0.10 | 100% | 100 | 90% |
| 115. mushrooms, green onions, eggs, 10 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 100 | 100% |
| 116. sausage, potatoes, 30 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 100 | 80% |
| 117. yogurt, bananas, 10 minutes | Ingredients and time | 0.121 | 0.20 | 0.00 | 100% | 100 | 50% |
| 120. chicken thighs, potatoes, carrots, 60 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 100 | 40% |
| 121. chicken thighs, potatoes, carrots, slow cooker | Ingredients and equipment (required) | 0.052 | 0.10 | 0.00 | 100% | 100 | 0% |
| 123. pork chops, apples, slow cooker | Ingredients and equipment (required) | 0.000 | 0.00 | 0.00 | 100% | 100 | 0% |
| 124. salmon, lemon, grill | Ingredients and equipment (required) | 0.076 | 0.10 | 0.10 | 100% | 100 | 0% |
| 126. eggs, cheddar cheese, microwave | Ingredients and equipment (required) | 0.314 | 0.20 | 0.20 | 100% | 100 | 0% |
| 128. chickpeas, garlic, lemon, food processor | Ingredients and equipment (required) | 0.053 | 0.10 | 0.00 | 100% | 100 | 0% |
| 129. chicken breast, broccoli, no oven | Ingredients and equipment (excluded) | 0.000 | 0.00 | 0.00 | 100% | 100 | 100% |
| 130. potatoes, bacon, cheddar cheese, no stovetop | Ingredients and equipment (excluded) | 0.000 | 0.00 | 0.00 | 100% | 100 | 100% |
| 131. eggs, cheddar cheese, 5 minutes, microwave | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 100 | 100% |
| 132. salmon, lemon, 30 minutes, grill | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 100 | 80% |
| 133. potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 100 | 80% |
| 134. chicken breast, broccoli, rice, 30 minutes, no oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 100 | 100% |
| 135. apples, oats, 10 minutes, microwave | Ingredients, time and equipment | 0.118 | 0.30 | 0.00 | 100% | 100 | 70% |
| 139. sausage, potatoes, 45 minutes, oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 100 | 70% |
| 140. bananas, yogurt, 5 minutes, blender | Ingredients, time and equipment | 0.075 | 0.20 | 0.00 | 100% | 100 | 30% |
| **Mean** | | **0.097** | **0.14** | **0.05** | 100% | | **60%** |

### bm25_filter_eval: per query

| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 | Results | Violations@10 |
|---|---|---|---|---|---|---|---|
| 101. mushrooms, spinach, eggs | Ingredients only | 0.335 | 0.50 | 0.10 | 100% | 100 | - |
| 103. chicken thighs, potatoes, carrots | Ingredients only | 0.166 | 0.30 | 0.10 | 100% | 100 | - |
| 104. sausage, potatoes, green beans | Ingredients only | 0.551 | 0.80 | 0.40 | 100% | 100 | - |
| 106. bacon, potatoes, eggs, cheddar cheese | Ingredients only | 0.389 | 0.50 | 0.30 | 100% | 100 | - |
| 107. sweet potato, black beans | Ingredients only | 0.116 | 0.10 | 0.10 | 100% | 100 | - |
| 108. pork chops, apples | Ingredients only | 0.137 | 0.20 | 0.10 | 100% | 100 | - |
| 110. zucchini, carrots, eggs | Ingredients only | 0.127 | 0.30 | 0.00 | 100% | 100 | - |
| 111. eggs, bacon, cheddar cheese, 15 minutes | Ingredients and time | 0.061 | 0.10 | 0.00 | 100% | 19 | 0% |
| 112. shrimp, garlic, 15 minutes | Ingredients and time | 0.105 | 0.10 | 0.10 | 100% | 13 | 0% |
| 114. chicken breast, rice, 30 minutes | Ingredients and time | 0.297 | 0.20 | 0.10 | 100% | 31 | 0% |
| 115. mushrooms, green onions, eggs, 10 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 9 | 0% |
| 116. sausage, potatoes, 30 minutes | Ingredients and time | 0.098 | 0.20 | 0.00 | 100% | 29 | 0% |
| 117. yogurt, bananas, 10 minutes | Ingredients and time | 0.352 | 0.40 | 0.20 | 100% | 34 | 0% |
| 120. chicken thighs, potatoes, carrots, 60 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 59 | 0% |
| 121. chicken thighs, potatoes, carrots, slow cooker | Ingredients and equipment (required) | 0.052 | 0.10 | 0.00 | 100% | 100 | 0% |
| 123. pork chops, apples, slow cooker | Ingredients and equipment (required) | 0.000 | 0.00 | 0.00 | 100% | 100 | 0% |
| 124. salmon, lemon, grill | Ingredients and equipment (required) | 0.076 | 0.10 | 0.10 | 100% | 100 | 0% |
| 126. eggs, cheddar cheese, microwave | Ingredients and equipment (required) | 0.314 | 0.20 | 0.20 | 100% | 100 | 0% |
| 128. chickpeas, garlic, lemon, food processor | Ingredients and equipment (required) | 0.053 | 0.10 | 0.00 | 100% | 100 | 0% |
| 129. chicken breast, broccoli, no oven | Ingredients and equipment (excluded) | 0.122 | 0.10 | 0.00 | 100% | 1 | 0% |
| 130. potatoes, bacon, cheddar cheese, no stovetop | Ingredients and equipment (excluded) | 0.237 | 0.30 | 0.20 | 100% | 13 | 0% |
| 131. eggs, cheddar cheese, 5 minutes, microwave | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 8 | 0% |
| 132. salmon, lemon, 30 minutes, grill | Ingredients, time and equipment | 0.038 | 0.10 | 0.00 | 100% | 28 | 0% |
| 133. potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 22 | 0% |
| 134. chicken breast, broccoli, rice, 30 minutes, no oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 4 | 0% |
| 135. apples, oats, 10 minutes, microwave | Ingredients, time and equipment | 0.380 | 0.50 | 0.10 | 100% | 45 | 0% |
| 139. sausage, potatoes, 45 minutes, oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 43 | 0% |
| 140. bananas, yogurt, 5 minutes, blender | Ingredients, time and equipment | 0.120 | 0.30 | 0.00 | 100% | 71 | 0% |
| **Mean** | | **0.147** | **0.20** | **0.07** | 100% | | **0%** |

### planner_eval: per query

| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 | Results | Violations@10 |
|---|---|---|---|---|---|---|---|
| 101. mushrooms, spinach, eggs | Ingredients only | 0.335 | 0.50 | 0.10 | 100% | 100 | - |
| 103. chicken thighs, potatoes, carrots | Ingredients only | 0.166 | 0.30 | 0.10 | 100% | 100 | - |
| 104. sausage, potatoes, green beans | Ingredients only | 0.551 | 0.80 | 0.40 | 100% | 100 | - |
| 106. bacon, potatoes, eggs, cheddar cheese | Ingredients only | 0.389 | 0.50 | 0.30 | 100% | 100 | - |
| 107. sweet potato, black beans | Ingredients only | 0.116 | 0.10 | 0.10 | 100% | 100 | - |
| 108. pork chops, apples | Ingredients only | 0.137 | 0.20 | 0.10 | 100% | 100 | - |
| 110. zucchini, carrots, eggs | Ingredients only | 0.127 | 0.30 | 0.00 | 100% | 100 | - |
| 111. eggs, bacon, cheddar cheese, 15 minutes | Ingredients and time | 0.061 | 0.10 | 0.00 | 100% | 19 | 0% |
| 112. shrimp, garlic, 15 minutes | Ingredients and time | 0.105 | 0.10 | 0.10 | 100% | 13 | 0% |
| 114. chicken breast, rice, 30 minutes | Ingredients and time | 0.297 | 0.20 | 0.10 | 100% | 31 | 0% |
| 115. mushrooms, green onions, eggs, 10 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 17 | 0% |
| 116. sausage, potatoes, 30 minutes | Ingredients and time | 0.098 | 0.20 | 0.00 | 100% | 29 | 0% |
| 117. yogurt, bananas, 10 minutes | Ingredients and time | 0.352 | 0.40 | 0.20 | 100% | 34 | 0% |
| 120. chicken thighs, potatoes, carrots, 60 minutes | Ingredients and time | 0.000 | 0.00 | 0.00 | 100% | 59 | 0% |
| 121. chicken thighs, potatoes, carrots, slow cooker | Ingredients and equipment (required) | 0.052 | 0.10 | 0.00 | 100% | 100 | 0% |
| 123. pork chops, apples, slow cooker | Ingredients and equipment (required) | 0.000 | 0.00 | 0.00 | 100% | 100 | 0% |
| 124. salmon, lemon, grill | Ingredients and equipment (required) | 0.076 | 0.10 | 0.10 | 100% | 100 | 0% |
| 126. eggs, cheddar cheese, microwave | Ingredients and equipment (required) | 0.314 | 0.20 | 0.20 | 100% | 100 | 0% |
| 128. chickpeas, garlic, lemon, food processor | Ingredients and equipment (required) | 0.053 | 0.10 | 0.00 | 100% | 100 | 0% |
| 129. chicken breast, broccoli, no oven | Ingredients and equipment (excluded) | 0.319 | 0.50 | 0.00 | 100% | 11 | 0% |
| 130. potatoes, bacon, cheddar cheese, no stovetop | Ingredients and equipment (excluded) | 0.237 | 0.30 | 0.20 | 100% | 13 | 0% |
| 131. eggs, cheddar cheese, 5 minutes, microwave | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 100 | 0% |
| 132. salmon, lemon, 30 minutes, grill | Ingredients, time and equipment | 0.038 | 0.10 | 0.00 | 100% | 100 | 0% |
| 133. potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 22 | 0% |
| 134. chicken breast, broccoli, rice, 30 minutes, no oven | Ingredients, time and equipment | 0.081 | 0.10 | 0.10 | 100% | 10 | 0% |
| 135. apples, oats, 10 minutes, microwave | Ingredients, time and equipment | 0.380 | 0.50 | 0.10 | 100% | 100 | 0% |
| 139. sausage, potatoes, 45 minutes, oven | Ingredients, time and equipment | 0.000 | 0.00 | 0.00 | 100% | 43 | 0% |
| 140. bananas, yogurt, 5 minutes, blender | Ingredients, time and equipment | 0.120 | 0.30 | 0.00 | 100% | 100 | 0% |
| **Mean** | | **0.157** | **0.21** | **0.08** | 100% | | **0%** |

### ranked_eval: per query

| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 | Results | Violations@10 |
|---|---|---|---|---|---|---|---|
| 101. mushrooms, spinach, eggs | Ingredients only | 0.780 | 0.90 | 0.30 | 100% | 100 | - |
| 103. chicken thighs, potatoes, carrots | Ingredients only | 0.816 | 1.00 | 0.30 | 100% | 100 | - |
| 104. sausage, potatoes, green beans | Ingredients only | 1.000 | 1.00 | 1.00 | 100% | 100 | - |
| 106. bacon, potatoes, eggs, cheddar cheese | Ingredients only | 1.000 | 1.00 | 1.00 | 100% | 100 | - |
| 107. sweet potato, black beans | Ingredients only | 0.872 | 0.90 | 0.20 | 100% | 100 | - |
| 108. pork chops, apples | Ingredients only | 0.813 | 1.00 | 0.70 | 100% | 100 | - |
| 110. zucchini, carrots, eggs | Ingredients only | 0.678 | 1.00 | 0.10 | 100% | 100 | - |
| 111. eggs, bacon, cheddar cheese, 15 minutes | Ingredients and time | 0.478 | 0.90 | 0.00 | 100% | 100 | 0% |
| 112. shrimp, garlic, 15 minutes | Ingredients and time | 0.755 | 1.00 | 0.20 | 100% | 100 | 0% |
| 114. chicken breast, rice, 30 minutes | Ingredients and time | 0.435 | 0.40 | 0.10 | 100% | 100 | 0% |
| 115. mushrooms, green onions, eggs, 10 minutes | Ingredients and time | 0.479 | 0.30 | 0.20 | 100% | 100 | 0% |
| 116. sausage, potatoes, 30 minutes | Ingredients and time | 0.600 | 0.60 | 0.20 | 100% | 100 | 0% |
| 117. yogurt, bananas, 10 minutes | Ingredients and time | 0.842 | 0.80 | 0.50 | 100% | 100 | 0% |
| 120. chicken thighs, potatoes, carrots, 60 minutes | Ingredients and time | 0.483 | 0.50 | 0.10 | 100% | 100 | 0% |
| 121. chicken thighs, potatoes, carrots, slow cooker | Ingredients and equipment (required) | 0.342 | 0.40 | 0.00 | 100% | 100 | 0% |
| 123. pork chops, apples, slow cooker | Ingredients and equipment (required) | 0.302 | 0.20 | 0.10 | 100% | 100 | 0% |
| 124. salmon, lemon, grill | Ingredients and equipment (required) | 0.814 | 0.80 | 0.60 | 100% | 100 | 0% |
| 126. eggs, cheddar cheese, microwave | Ingredients and equipment (required) | 0.786 | 1.00 | 0.30 | 100% | 100 | 0% |
| 128. chickpeas, garlic, lemon, food processor | Ingredients and equipment (required) | 0.868 | 1.00 | 0.40 | 100% | 100 | 0% |
| 129. chicken breast, broccoli, no oven | Ingredients and equipment (excluded) | 0.868 | 1.00 | 0.40 | 100% | 100 | 0% |
| 130. potatoes, bacon, cheddar cheese, no stovetop | Ingredients and equipment (excluded) | 0.762 | 0.70 | 0.50 | 100% | 100 | 0% |
| 131. eggs, cheddar cheese, 5 minutes, microwave | Ingredients, time and equipment | 0.587 | 0.60 | 0.20 | 100% | 100 | 0% |
| 132. salmon, lemon, 30 minutes, grill | Ingredients, time and equipment | 0.638 | 0.70 | 0.30 | 100% | 100 | 0% |
| 133. potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | Ingredients, time and equipment | 0.344 | 0.30 | 0.10 | 100% | 100 | 0% |
| 134. chicken breast, broccoli, rice, 30 minutes, no oven | Ingredients, time and equipment | 0.565 | 0.80 | 0.10 | 100% | 100 | 0% |
| 135. apples, oats, 10 minutes, microwave | Ingredients, time and equipment | 0.952 | 0.90 | 0.80 | 100% | 100 | 0% |
| 139. sausage, potatoes, 45 minutes, oven | Ingredients, time and equipment | 0.435 | 0.40 | 0.10 | 100% | 100 | 0% |
| 140. bananas, yogurt, 5 minutes, blender | Ingredients, time and equipment | 0.919 | 1.00 | 0.90 | 100% | 100 | 0% |
| **Mean** | | **0.686** | **0.75** | **0.35** | 100% | | **0%** |
