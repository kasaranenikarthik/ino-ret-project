# How the evaluation queries were chosen

Target, as for the pilot: at least 3 grade-2 and 3 grade-1 recipes in the corpus, preferably no more than about 200 relevant recipes. Counts are draft grades over all 2,231,142 recipes (`stats/feasibility_eval.csv`, `stats/feasibility_eval_round2.csv`).

Round 1 measured 40 candidates, 10 per type, in 503 seconds; 20 passed. Round 2 measured 23 replacement candidates for the 18 slots that missed, in 524 seconds; 17 passed. The final set takes 7 queries per type (28, within the contract's 24-32), choosing for variety of ingredients and appliances and for fewer relevant recipes, and avoiding near-copies of other queries. Ids are not contiguous because slots that missed were dropped.

## Final evaluation queries

| Query | Type | Text | Grade 2 | Grade 1 | Relevant | From |
|---|---|---|---|---|---|---|
| Q101 | Ingredients only | mushrooms, spinach, eggs | 9 | 245 | 254 | round 1 |
| Q103 | Ingredients only | chicken thighs, potatoes, carrots | 46 | 644 | 690 | round 1 |
| Q104 | Ingredients only | sausage, potatoes, green beans | 29 | 254 | 283 | round 1 |
| Q106 | Ingredients only | bacon, potatoes, eggs, cheddar cheese | 85 | 891 | 976 | round 1 |
| Q107 | Ingredients only | sweet potato, black beans | 3 | 2,156 | 2,159 | round 2 (107a) |
| Q108 | Ingredients only | pork chops, apples | 96 | 5,585 | 5,681 | round 1 |
| Q110 | Ingredients only | zucchini, carrots, eggs | 12 | 948 | 960 | round 1 |
| Q111 | Ingredients and time | eggs, bacon, cheddar cheese, 15 minutes | 28 | 326 | 354 | round 1 |
| Q112 | Ingredients and time | shrimp, garlic, 15 minutes | 48 | 1,175 | 1,223 | round 2 (112b) |
| Q114 | Ingredients and time | chicken breast, rice, 30 minutes | 42 | 1,212 | 1,254 | round 2 (114b) |
| Q115 | Ingredients and time | mushrooms, green onions, eggs, 10 minutes | 6 | 51 | 57 | round 1 |
| Q116 | Ingredients and time | sausage, potatoes, 30 minutes | 22 | 1,518 | 1,540 | round 1 |
| Q117 | Ingredients and time | yogurt, bananas, 10 minutes | 82 | 990 | 1,072 | round 1 |
| Q120 | Ingredients and time | chicken thighs, potatoes, carrots, 60 minutes | 10 | 180 | 190 | round 2 (120b) |
| Q121 | Ingredients and equipment | chicken thighs, potatoes, carrots, slow cooker | 5 | 53 | 58 | round 1 |
| Q123 | Ingredients and equipment | pork chops, apples, slow cooker | 5 | 185 | 190 | round 1 |
| Q124 | Ingredients and equipment | salmon, lemon, grill | 46 | 419 | 465 | round 1 |
| Q126 | Ingredients and equipment | eggs, cheddar cheese, microwave | 26 | 641 | 667 | round 1 |
| Q128 | Ingredients and equipment | chickpeas, garlic, lemon, food processor | 43 | 376 | 419 | round 1 |
| Q129 | Ingredients and equipment | chicken breast, broccoli, no oven | 67 | 2,557 | 2,624 | round 2 (129b) |
| Q130 | Ingredients and equipment | potatoes, bacon, cheddar cheese, no stovetop | 97 | 903 | 1,000 | round 1 |
| Q131 | Ingredients, time and equipment | eggs, cheddar cheese, 5 minutes, microwave | 6 | 120 | 126 | round 2 (131b) |
| Q132 | Ingredients, time and equipment | salmon, lemon, 30 minutes, grill | 10 | 96 | 106 | round 2 (132a) |
| Q133 | Ingredients, time and equipment | potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | 52 | 455 | 507 | round 2 (133a) |
| Q134 | Ingredients, time and equipment | chicken breast, broccoli, rice, 30 minutes, no oven | 7 | 98 | 105 | round 1 |
| Q135 | Ingredients, time and equipment | apples, oats, 10 minutes, microwave | 11 | 103 | 114 | round 1 |
| Q139 | Ingredients, time and equipment | sausage, potatoes, 45 minutes, oven | 7 | 857 | 864 | round 2 (139a) |
| Q140 | Ingredients, time and equipment | bananas, yogurt, 5 minutes, blender | 61 | 513 | 574 | round 1 |

**Constraint ladders.** Several queries share ingredients and add constraints, so the effect of each constraint can be compared with the ingredients held fixed: Q103 (no constraint), Q120 (60 minutes) and Q121 (slow cooker); Q124 (grill) and Q132 (30 minutes, grill); Q126 (microwave) and Q131 (5 minutes, microwave); Q130 (no stovetop) and Q133 (60 minutes, no stovetop).

**Incomplete judgments.** 20 of the 28 queries have more than 200 relevant recipes, because a recipe that misses one query ingredient or adds one extra is grade 1, and many recipes do. Judging about 20 per query covers only part of them, as with the pilot's Q5.

## Round 1

| Slot | Text | Grade 2 | Grade 1 | Relevant | Verdict | Outcome |
|---|---|---|---|---|---|---|
| 101 | mushrooms, spinach, eggs | 9 | 245 | 254 | ok, large | **kept** |
| 102 | ground turkey, black beans, corn, salsa | 1 | 20 | 21 | few grade 2 | missed; dropped |
| 103 | chicken thighs, potatoes, carrots | 46 | 644 | 690 | ok, large | **kept** |
| 104 | sausage, potatoes, green beans | 29 | 254 | 283 | ok, large | **kept** |
| 105 | shrimp, avocado, corn | 1 | 10 | 11 | few grade 2 | missed; dropped |
| 106 | bacon, potatoes, eggs, cheddar cheese | 85 | 891 | 976 | ok, large | **kept** |
| 107 | sweet potato, black beans, avocado | 0 | 5 | 5 | few grade 2 | missed; replaced by 107a |
| 108 | pork chops, apples | 96 | 5,585 | 5,681 | ok, large | **kept** |
| 109 | salmon, asparagus, lemon | 1 | 288 | 289 | few grade 2 | missed; dropped |
| 110 | zucchini, carrots, eggs | 12 | 948 | 960 | ok, large | **kept** |
| 111 | eggs, bacon, cheddar cheese, 15 minutes | 28 | 326 | 354 | ok, large | **kept** |
| 112 | shrimp, garlic, spinach, 15 minutes | 2 | 95 | 97 | few grade 2 | missed; replaced by 112b |
| 113 | ground beef, tortillas, cheddar cheese, 20 minutes | 1 | 88 | 89 | few grade 2 | missed; dropped |
| 114 | chicken breast, zucchini, rice, 30 minutes | 1 | 56 | 57 | few grade 2 | missed; replaced by 114b |
| 115 | mushrooms, green onions, eggs, 10 minutes | 6 | 51 | 57 | ok | **kept** |
| 116 | sausage, potatoes, 30 minutes | 22 | 1,518 | 1,540 | ok, large | **kept** |
| 117 | yogurt, bananas, 10 minutes | 82 | 990 | 1,072 | ok, large | **kept** |
| 118 | salmon, asparagus, 25 minutes | 1 | 238 | 239 | few grade 2 | missed; dropped |
| 119 | ground turkey, sweet potato, 45 minutes | 0 | 1,050 | 1,050 | few grade 2 | missed; dropped |
| 120 | chickpeas, spinach, feta, 15 minutes | 0 | 4 | 4 | few grade 2 | missed; replaced by 120b |
| 121 | chicken thighs, potatoes, carrots, slow cooker | 5 | 53 | 58 | ok | **kept** |
| 122 | ground beef, black beans, salsa, slow cooker | 0 | 10 | 10 | few grade 2 | missed; dropped |
| 123 | pork chops, apples, slow cooker | 5 | 185 | 190 | ok | **kept** |
| 124 | salmon, lemon, grill | 46 | 419 | 465 | ok, large | **kept** |
| 125 | corn, zucchini, grill | 0 | 158 | 158 | few grade 2 | missed; dropped |
| 126 | eggs, cheddar cheese, microwave | 26 | 641 | 667 | ok, large | **kept** |
| 127 | bananas, spinach, peanut butter, blender | 1 | 49 | 50 | few grade 2 | missed; dropped |
| 128 | chickpeas, garlic, lemon, food processor | 43 | 376 | 419 | ok, large | **kept** |
| 129 | sweet potato, black beans, no oven | 0 | 930 | 930 | few grade 2 | missed; replaced by 129b |
| 130 | potatoes, bacon, cheddar cheese, no stovetop | 97 | 903 | 1,000 | ok, large | **kept** |
| 131 | eggs, spinach, 5 minutes, microwave | 2 | 64 | 66 | few grade 2 | missed; replaced by 131b |
| 132 | shrimp, zucchini, 20 minutes, grill | 0 | 21 | 21 | few grade 2 | missed; replaced by 132a |
| 133 | salmon, asparagus, 30 minutes, no stovetop | 0 | 152 | 152 | few grade 2 | missed; replaced by 133a |
| 134 | chicken breast, broccoli, rice, 30 minutes, no oven | 7 | 98 | 105 | ok | **kept** |
| 135 | apples, oats, 10 minutes, microwave | 11 | 103 | 114 | ok | **kept** |
| 136 | ground turkey, zucchini, 30 minutes, no oven | 0 | 186 | 186 | few grade 2 | missed; dropped |
| 137 | corn, black beans, avocado, 15 minutes, no oven | 0 | 4 | 4 | few grade 2 | missed; dropped |
| 138 | chicken thighs, potatoes, 60 minutes, no stovetop | 12 | 1,970 | 1,982 | ok, large | passed; reserve |
| 139 | sausage, potatoes, green beans, 45 minutes, oven | 1 | 11 | 12 | few grade 2 | missed; replaced by 139a |
| 140 | bananas, yogurt, 5 minutes, blender | 61 | 513 | 574 | ok, large | **kept** |

Misses came from tight time limits and from combinations whose recipes usually add an ingredient (salmon with asparagus, anything with avocado).

## Round 2

| Slot | Option | Text | Grade 2 | Grade 1 | Relevant | Verdict | Outcome |
|---|---|---|---|---|---|---|---|
| 102 | 102a | ground turkey, black beans, salsa | 1 | 24 | 25 | few grade 2 | missed |
| 107 | 107a | sweet potato, black beans | 3 | 2,156 | 2,159 | ok, large | **chosen** |
| 112 | 112a | shrimp, garlic, spinach, 25 minutes | 2 | 101 | 103 | few grade 2 | missed |
| 112 | 112b | shrimp, garlic, 15 minutes | 48 | 1,175 | 1,223 | ok, large | **chosen** |
| 113 | 113a | ground beef, tortillas, cheddar cheese, 30 minutes | 2 | 110 | 112 | few grade 2 | missed |
| 114 | 114a | chicken breast, zucchini, rice, 45 minutes | 1 | 79 | 80 | few grade 2 | missed |
| 114 | 114b | chicken breast, rice, 30 minutes | 42 | 1,212 | 1,254 | ok, large | **chosen** |
| 118 | 118a | eggs, cheddar cheese, 10 minutes | 103 | 5,328 | 5,431 | ok, large | passed; reserve |
| 119 | 119a | ground turkey, sweet potato, 60 minutes | 0 | 1,169 | 1,169 | few grade 2 | missed |
| 120 | 120a | bacon, potatoes, eggs, 30 minutes | 14 | 629 | 643 | ok, large | passed; reserve |
| 120 | 120b | chicken thighs, potatoes, carrots, 60 minutes | 10 | 180 | 190 | ok | **chosen** |
| 122 | 122a | ground beef, potatoes, slow cooker | 3 | 135 | 138 | ok | passed; reserve |
| 125 | 125a | chicken thighs, lemon, grill | 125 | 873 | 998 | ok, large | passed; reserve |
| 127 | 127a | bananas, peanut butter, blender | 45 | 381 | 426 | ok, large | passed; reserve |
| 129 | 129a | ground beef, potatoes, no oven | 132 | 4,730 | 4,862 | ok, large | passed; reserve |
| 129 | 129b | chicken breast, broccoli, no oven | 67 | 2,557 | 2,624 | ok, large | **chosen** |
| 131 | 131a | eggs, spinach, 10 minutes, microwave | 2 | 80 | 82 | few grade 2 | missed |
| 131 | 131b | eggs, cheddar cheese, 5 minutes, microwave | 6 | 120 | 126 | ok | **chosen** |
| 132 | 132a | salmon, lemon, 30 minutes, grill | 10 | 96 | 106 | ok | **chosen** |
| 133 | 133a | potatoes, bacon, cheddar cheese, 60 minutes, no stovetop | 52 | 455 | 507 | ok, large | **chosen** |
| 136 | 136a | sausage, potatoes, 30 minutes, no oven | 19 | 1,024 | 1,043 | ok, large | passed; reserve |
| 137 | 137a | chicken thighs, potatoes, carrots, 60 minutes, oven | 5 | 59 | 64 | ok | passed; reserve |
| 139 | 139a | sausage, potatoes, 45 minutes, oven | 7 | 857 | 864 | ok, large | **chosen** |

## Reserves

These passed but were not chosen. To go above 28 queries, add one back to `EVAL_QUERIES` (with its own id) before pooling: 138 (chicken thighs, potatoes, 60 minutes, no stovetop), 118a (eggs, cheddar cheese, 10 minutes), 120a (bacon, potatoes, eggs, 30 minutes), 122a (ground beef, potatoes, slow cooker), 125a (chicken thighs, lemon, grill), 127a (bananas, peanut butter, blender), 129a (ground beef, potatoes, no oven), 136a (sausage, potatoes, 30 minutes, no oven), 137a (chicken thighs, potatoes, carrots, 60 minutes, oven).

## Ingredients left out

Tofu (961 recipes), lentils (2,370) and kale (3,259) were not used: too rare in RecipeNLG once constraints are added.
