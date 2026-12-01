# How the pilot queries were revised

Each pilot query needed at least 3 grade-2 and 3 grade-1 recipes in the corpus, so the judged set has relevant recipes to find, and ideally no more than about 200 relevant recipes, so that judging about 20 per query covers a reasonable share. The counts below are draft grades over all 2,231,142 recipes from the feasibility runs used to choose the queries. A fresh run (`python src/pool_annote.py feasibility --set pilot --data data/chunks/ --csv stats/feasibility_pilot.csv`) may differ slightly, because the grader has had small fixes since.

## Final pilot queries

| Query | Type | Text | Grade 2 | Grade 1 | Relevant |
|---|---|---|---|---|---|
| Q1 | Ingredients only | chickpeas, canned tomatoes, spinach | 5 | 38 | 43 |
| Q2 | Ingredients only | ground beef, potatoes, cheddar cheese, green beans | 12 | 214 | 226 |
| Q3 | Ingredients and time | eggs, spinach, feta, 20 minutes | 4 | 32 | 36 |
| Q4 | Ingredients and time | chicken thighs, rice, broccoli, 40 minutes | 5 | 203 | 208 |
| Q5 | Ingredients and time | salmon, lemon, 20 minutes | 73 | 2,534 | 2,607 |
| Q6 | Ingredients and equipment (required) | chicken breast, salsa, black beans, corn, slow cooker | 10 | 26 | 36 |
| Q7 | Ingredients and equipment (excluded) | oats, bananas, peanut butter, no oven | 15 | 332 | 347 |
| Q8 | Ingredients and equipment (required) | zucchini, parmesan, grill | 8 | 65 | 73 |
| Q9 | Ingredients, time and equipment | leftover rice, eggs, green onions, 20 minutes, no oven | 13 | 119 | 132 |
| Q10 | Ingredients, time and equipment | shrimp, garlic, lemon, 30 minutes, grill | 9 | 38 | 47 |

Q1, Q4, Q7, Q8 and Q10 needed no change after the feasibility run. Q5 (2,607 relevant) and, to a lesser extent, Q7 (347), Q2 (226) and Q4 (208) have more than about 200 relevant recipes, so their judgments are less complete.

## Revised queries

### Q2

**First version:** ground beef, potatoes, cheddar cheese. Far too many relevant recipes (1,652) to judge 20 per query; a fourth ingredient narrows the set.

| Option | Query | Grade 2 | Grade 1 | Relevant |
|---|---|---|---|---|
| first | ground beef, potatoes, cheddar cheese | 85 | 1,567 | 1,652 |
| 2a | ground beef, potatoes, cheddar cheese, corn | 24 | 260 | 284 |
| **2b (chosen)** | ground beef, potatoes, cheddar cheese, green beans | 12 | 214 | 226 |
| 2c | ground beef, potatoes, cheddar cheese, bacon | 3 | 368 | 371 |

**Chosen:** 2b. 2b has the fewest relevant recipes among the options with at least 3 grade-2 recipes.

### Q3

**First version:** eggs, spinach, feta, 15 minutes. Only 2 grade-2 recipes in the corpus.

| Option | Query | Grade 2 | Grade 1 | Relevant |
|---|---|---|---|---|
| first | eggs, spinach, feta, 15 minutes | 2 | 29 | 31 |
| **3a (chosen)** | eggs, spinach, feta, 20 minutes | 4 | 32 | 36 |
| 3b | eggs, spinach, 15 minutes | 12 | 5,497 | 5,509 |

**Chosen:** 3a. 3a keeps all three ingredients and relaxes the limit to 20 minutes; 3b has 5,509 relevant recipes, far too many.

### Q5

**First version:** spaghetti, garlic, lemon, parmesan, 20 minutes. No grade-2 recipes: pasta recipes rarely state the boiling time (“cook according to package directions”), so the total time can’t be verified.

| Option | Query | Grade 2 | Grade 1 | Relevant |
|---|---|---|---|---|
| first | spaghetti, garlic, lemon, parmesan, 20 minutes | 0 | 55 | 55 |
| 5a | spaghetti, garlic, parmesan, 25 minutes | 0 | 100 | 100 |
| **5b (chosen)** | salmon, lemon, 20 minutes | 73 | 2,534 | 2,607 |
| 5c | salmon, lemon, asparagus, 30 minutes | 1 | 142 | 143 |

**Chosen:** 5b. 5b is the only option with enough grade-2 recipes; with 2,607 relevant recipes its judgments are very incomplete.

### Q6

**First version:** chicken breast, salsa, black beans, slow cooker. Only 2 grade-2 recipes in the corpus.

| Option | Query | Grade 2 | Grade 1 | Relevant |
|---|---|---|---|---|
| first | chicken breast, salsa, black beans, slow cooker | 2 | 39 | 41 |
| 6a | chicken breast, salsa, slow cooker | 19 | 170 | 189 |
| **6b (chosen)** | chicken breast, salsa, black beans, corn, slow cooker | 10 | 26 | 36 |

**Chosen:** 6b. 6b adds corn: enough grade-2 recipes and only 36 relevant, so the judged recipes cover a larger share of them than 6a's 189 would allow.

### Q9

**First version:** leftover rice, eggs, frozen peas, 20 minutes, no oven. Only 2 grade-2 recipes in the corpus.

| Option | Query | Grade 2 | Grade 1 | Relevant |
|---|---|---|---|---|
| first | leftover rice, eggs, frozen peas, 20 minutes, no oven | 2 | 73 | 75 |
| 9a | leftover rice, eggs, frozen peas, green onions, 20 minutes, no oven | 3 | 31 | 34 |
| **9b (chosen)** | leftover rice, eggs, green onions, 20 minutes, no oven | 13 | 119 | 132 |

**Chosen:** 9b. Fried rice usually adds green onions; 9b swaps them in for the peas. 9a, which adds them, still has only 3 grade-2.

## Ingredient rules kept for later

The rule sets for asparagus, bacon, frozen peas, ground turkey, spaghetti and sweet potato are not used by the final pilot queries. They stay in `CONCEPTS` in `pool_annote.py`, ready for evaluation queries.
