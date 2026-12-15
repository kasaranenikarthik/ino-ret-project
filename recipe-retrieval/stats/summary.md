# Statistics for the final report

Rebuilt by `src/report_stats.py` from the sections saved in `stats/sections/` (and `stats/eval_summary.md` from `evaluate.py`).

## Key numbers

- Recipes: 2,231,142
- Median direction steps / words per recipe: 5 / 61
- Recipes with total time unverifiable: 54.8%
- Recipes that can meet a 30-minute limit: 25.6%
- Oven / stovetop / grill / slow cooker: 46.6% / 46.8% / 3.9% / 1.8%
- Distinct canonical ingredients: 159,762
- Ingredient mentions that are staples: 48.5%
- Judged recipes (pilot): 205: 63 grade 2, 40 grade 1, 102 grade 0
- Judged recipes (eval): 803: 200 grade 2, 182 grade 1, 421 grade 0
- Evaluation, bm25_eval: nDCG@10 0.097, P@10 0.14 (grade 1+) / 0.05 (grade 2), 100% judged, 28 queries, 60% of constrained top 10s break a constraint, 0 queries with fewer than 10 results
- Evaluation, bm25_filter_eval: nDCG@10 0.147, P@10 0.20 (grade 1+) / 0.07 (grade 2), 100% judged, 28 queries, 0% of constrained top 10s break a constraint, 4 queries with fewer than 10 results
- Evaluation, planner_eval: nDCG@10 0.157, P@10 0.21 (grade 1+) / 0.08 (grade 2), 100% judged, 28 queries, 0% of constrained top 10s break a constraint, 0 queries with fewer than 10 results
- Evaluation, ranked_eval: nDCG@10 0.686, P@10 0.75 (grade 1+) / 0.35 (grade 2), 100% judged, 28 queries, 0% of constrained top 10s break a constraint, 0 queries with fewer than 10 results

## Corpus

### Corpus overview

| Measure | Value |
|---|---|
| Recipes | 2,231,142 |
| Parquet chunks | 23 |
| Distinct titles (case-insensitive) | 1,273,459 |
| Recipes whose title is shared with another recipe | 1,123,497 (50.4%) |
| Recipes with empty directions | 0 (0.0%) |
| Recipes with no ingredient lines | 0 (0.0%) |
| Recipes with an empty ingredient-name list (raw) | 573 (0.0%) |

*File: `corpus_overview.csv`*

### Recipes by source

| Source | Recipes | Share |
|---|---|---|
| Gathered | 1,643,098 | 73.6% |
| Recipes1M | 588,044 | 26.4% |

*File: `corpus_sources.csv`*

### Recipe lengths

| Measure | Mean | Median | 90th pct | 99th pct | Max |
|---|---|---|---|---|---|
| Direction steps per recipe | 6.6 | 5 | 13 | 27 | 164 |
| Words in directions per recipe | 85.9 | 61 | 179 | 386 | 2,649 |
| Ingredient lines per recipe | 8.7 | 8 | 14 | 22 | 407 |
| Ingredient names per recipe (raw) | 8.5 | 8 | 13 | 21 | 402 |

*File: `text_lengths.csv`*

### Most repeated titles

| Title | Recipes |
|---|---|
| chicken casserole | 4,119 |
| broccoli casserole | 4,003 |
| squash casserole | 2,522 |
| cheese ball | 2,435 |
| zucchini bread | 2,343 |
| pecan pie | 2,303 |
| banana bread | 2,195 |
| meat loaf | 1,782 |
| pumpkin bread | 1,770 |
| corn casserole | 1,746 |
| cranberry salad | 1,727 |
| fruit salad | 1,725 |
| potato casserole | 1,685 |
| broccoli salad | 1,659 |
| baked beans | 1,586 |

*File: `repeated_titles.csv`*


## Offline fields: ingredients, time and equipment

### Ingredients and estimated time per recipe

The estimated-time mean is pulled up by recipes that rest for days or months (liqueurs, cured or aged foods); the median is the better summary.

| Measure | Mean | Median | 90th pct | 99th pct | Max |
|---|---|---|---|---|---|
| Canonical ingredients per recipe | 8.2 | 8 | 13 | 19 | 159 |
| Non-staple ingredients per recipe | 4.2 | 4 | 7 | 12 | 126 |
| Estimated total minutes (full estimate) | 183.9 | 59 | 303 | 1,870 | 528,517 |

*File: `fields_lengths.csv`*

### Recipes by number of non-staple ingredients

A grade-2 recipe for a query with k ingredients has exactly k non-staple ingredients.

| Non-staple ingredients | Recipes | Share |
|---|---|---|
| 0 | 43,915 | 2.0% |
| 1 | 187,949 | 8.4% |
| 2 | 330,558 | 14.8% |
| 3 | 414,427 | 18.6% |
| 4 | 389,939 | 17.5% |
| 5 | 305,897 | 13.7% |
| 6 | 212,533 | 9.5% |
| 7 | 137,270 | 6.2% |
| 8 | 84,696 | 3.8% |
| 9 | 50,832 | 2.3% |
| 10 or more | 73,126 | 3.3% |

*File: `ingredients_per_recipe.csv`*

### Time coverage (directions only, as in the rubric)

| Recipes | Count | Share |
|---|---|---|
| Total time unverifiable (a step of 8+ min has no stated duration) | 1,223,270 | 54.8% |
| Verifiable, with stated durations | 771,409 | 34.6% |
| Verifiable, no timed steps (counted as 0 minutes) | 236,463 | 10.6% |

*File: `time_coverage.csv`*

### Verifiable recipes by stated total time

| Stated total | Recipes | Share of corpus |
|---|---|---|
| 15 min or less | 175,040 | 7.8% |
| 16-30 min | 159,276 | 7.1% |
| 31-60 min | 211,813 | 9.5% |
| 61-120 min | 91,676 | 4.1% |
| over 120 min | 133,604 | 6.0% |

*File: `time_buckets.csv`*

### Recipes that can meet a time limit

These are the only recipes that can reach grade 2 (first columns) or grade 1 (within 25%) on a time query, before ingredients are considered. Each count includes the 236,463 recipes with no timed steps.

| Limit | Meets it (verifiable) | Share | Meets it or within 25% over | Share within 25% |
|---|---|---|---|---|
| 10 min | 348,483 | 15.6% | 369,955 | 16.6% |
| 15 min | 411,503 | 18.4% | 426,881 | 19.1% |
| 20 min | 465,566 | 20.9% | 506,196 | 22.7% |
| 30 min | 570,779 | 25.6% | 606,911 | 27.2% |
| 45 min | 681,531 | 30.5% | 717,701 | 32.2% |
| 60 min | 782,592 | 35.1% | 818,132 | 36.7% |
| 90 min | 842,917 | 37.8% | 856,791 | 38.4% |
| 120 min | 874,268 | 39.2% | 888,002 | 39.8% |

*File: `time_limits.csv`*

### Appliances found in the directions

| Appliance | Recipes | Share |
|---|---|---|
| stovetop | 1,043,162 | 46.8% |
| oven | 1,039,278 | 46.6% |
| refrigerator | 442,990 | 19.9% |
| blender | 106,265 | 4.8% |
| electric mixer | 99,759 | 4.5% |
| food processor | 98,538 | 4.4% |
| grill | 87,227 | 3.9% |
| freezer | 76,794 | 3.4% |
| microwave | 71,963 | 3.2% |
| slow cooker | 39,968 | 1.8% |
| pressure cooker | 4,222 | 0.2% |
| deep fryer | 3,205 | 0.1% |
| waffle iron | 2,999 | 0.1% |
| toaster | 2,597 | 0.1% |
| rice cooker | 1,500 | 0.1% |
| air fryer | 191 | 0.0% |
| (no appliance found) | 235,626 | 10.6% |

*File: `appliances.csv`*

### Most common tools found in the directions

| Tool | Recipes | Share |
|---|---|---|
| mixing bowl | 1,452,924 | 65.1% |
| baking dish | 768,829 | 34.5% |
| knife | 589,966 | 26.4% |
| cutting board | 561,034 | 25.1% |
| skillet | 510,879 | 22.9% |
| saucepan | 406,319 | 18.2% |
| whisk | 381,464 | 17.1% |
| colander | 324,856 | 14.6% |
| baking sheet | 217,034 | 9.7% |
| spoon | 197,409 | 8.8% |
| pot | 181,373 | 8.1% |
| aluminum foil | 104,904 | 4.7% |
| pastry brush | 90,059 | 4.0% |
| grater | 86,601 | 3.9% |
| wire rack | 79,520 | 3.6% |
| strainer | 73,016 | 3.3% |
| parchment paper | 55,588 | 2.5% |
| plastic wrap | 53,364 | 2.4% |
| rolling pin | 47,585 | 2.1% |
| spatula | 43,303 | 1.9% |
| loaf pan | 40,696 | 1.8% |
| muffin tin | 40,031 | 1.8% |
| pie dish | 36,283 | 1.6% |
| zip-top bag | 31,442 | 1.4% |
| bundt pan | 29,119 | 1.3% |

*File: `tools.csv`*

### Equipment offered only as an alternative

| Item | Recipes | Share |
|---|---|---|
| food processor | 13,897 | 0.6% |
| blender | 9,170 | 0.4% |
| baking dish | 6,316 | 0.3% |
| pot | 5,301 | 0.2% |
| skillet | 5,211 | 0.2% |
| saucepan | 3,588 | 0.2% |
| mixing bowl | 3,479 | 0.2% |
| freezer | 3,217 | 0.1% |
| microwave | 3,124 | 0.1% |
| spatula | 3,012 | 0.1% |
| baking sheet | 2,968 | 0.1% |
| electric mixer | 2,264 | 0.1% |
| aluminum foil | 2,058 | 0.1% |
| zip-top bag | 2,030 | 0.1% |
| parchment paper | 1,873 | 0.1% |

*File: `optional_equipment.csv`*


## Ingredients (canonical names)

### Ingredient vocabulary

| Measure | Value |
|---|---|
| Distinct canonical ingredients | 159,762 |
| Recipes with no usable canonical ingredient | 735 (0.0%) |
| Ingredient mentions (recipe, ingredient pairs) | 18,237,952 |
| Mentions that are pantry staples | 8,845,705 (48.5%) |
| Ingredients used by 10 recipes or fewer | 144,320 (90.3%) |
| Ingredients used by over 1,000 recipes | 1,059 |

*File: `ingredient_overview.csv`*

### Ingredients by recipe frequency

| Recipes using it | Ingredients | Share of vocabulary | Mentions | Share of mentions |
|---|---|---|---|---|
| 1 recipe | 100,249 | 62.7% | 100,249 | 0.5% |
| 2-10 | 44,071 | 27.6% | 161,262 | 0.9% |
| 11-100 | 11,427 | 7.2% | 354,917 | 1.9% |
| 101-1,000 | 2,956 | 1.9% | 913,379 | 5.0% |
| 1,001-10,000 | 815 | 0.5% | 2,502,519 | 13.7% |
| 10,001-100,000 | 217 | 0.1% | 6,594,146 | 36.2% |
| over 100,000 | 27 | 0.0% | 7,611,480 | 41.7% |

*File: `ingredient_bands.csv`*

### Most common ingredients

| Rank | Ingredient | Recipes | Share | Staple |
|---|---|---|---|---|
| 1 | salt | 959,856 | 43.0% | yes |
| 2 | sugar | 603,566 | 27.1% | yes |
| 3 | egg | 585,246 | 26.2% | yes |
| 4 | butter | 565,535 | 25.3% | yes |
| 5 | onion | 485,884 | 21.8% | yes |
| 6 | flour | 469,292 | 21.0% | yes |
| 7 | garlic | 417,381 | 18.7% | yes |
| 8 | water | 396,160 | 17.8% | yes |
| 9 | milk | 369,492 | 16.6% | yes |
| 10 | vanilla | 279,692 | 12.5% | yes |
| 11 | olive oil | 278,569 | 12.5% | yes |
| 12 | tomato | 202,530 | 9.1% |  |
| 13 | pepper | 200,697 | 9.0% | yes |
| 14 | brown sugar | 198,020 | 8.9% | yes |
| 15 | baking powder | 160,647 | 7.2% | yes |
| 16 | lemon juice | 153,214 | 6.9% |  |
| 17 | sour cream | 126,268 | 5.7% |  |
| 18 | cinnamon | 125,141 | 5.6% | yes |
| 19 | parsley | 122,955 | 5.5% |  |
| 20 | cream cheese | 122,541 | 5.5% |  |
| 21 | baking soda | 120,353 | 5.4% | yes |
| 22 | carrot | 118,621 | 5.3% |  |
| 23 | celery | 114,311 | 5.1% |  |
| 24 | margarine | 112,484 | 5.0% | yes |
| 25 | chicken | 111,981 | 5.0% |  |
| 26 | cheddar cheese | 110,591 | 5.0% |  |
| 27 | vegetable oil | 100,453 | 4.5% | yes |
| 28 | mayonnaise | 96,064 | 4.3% | yes |
| 29 | parmesan cheese | 92,889 | 4.2% |  |
| 30 | potato | 90,038 | 4.0% |  |
| 31 | oil | 89,346 | 4.0% | yes |
| 32 | pecan | 84,720 | 3.8% |  |
| 33 | green onion | 82,813 | 3.7% |  |
| 34 | ground beef | 80,560 | 3.6% |  |
| 35 | nut | 79,217 | 3.6% |  |
| 36 | ground black pepper | 78,492 | 3.5% | yes |
| 37 | mushroom | 76,937 | 3.4% |  |
| 38 | black pepper | 76,570 | 3.4% | yes |
| 39 | soy sauce | 76,475 | 3.4% | yes |
| 40 | pineapple | 76,324 | 3.4% |  |

*File: `top_ingredients.csv`*

### Most common non-staple ingredients

| Rank | Ingredient | Recipes | Share |
|---|---|---|---|
| 1 | tomato | 202,530 | 9.1% |
| 2 | lemon juice | 153,214 | 6.9% |
| 3 | sour cream | 126,268 | 5.7% |
| 4 | parsley | 122,955 | 5.5% |
| 5 | cream cheese | 122,541 | 5.5% |
| 6 | carrot | 118,621 | 5.3% |
| 7 | celery | 114,311 | 5.1% |
| 8 | chicken | 111,981 | 5.0% |
| 9 | cheddar cheese | 110,591 | 5.0% |
| 10 | parmesan cheese | 92,889 | 4.2% |
| 11 | potato | 90,038 | 4.0% |
| 12 | pecan | 84,720 | 3.8% |
| 13 | green onion | 82,813 | 3.7% |
| 14 | ground beef | 80,560 | 3.6% |
| 15 | nut | 79,217 | 3.6% |
| 16 | mushroom | 76,937 | 3.4% |
| 17 | pineapple | 76,324 | 3.4% |
| 18 | basil | 75,919 | 3.4% |
| 19 | green pepper | 72,985 | 3.3% |
| 20 | cheese | 72,871 | 3.3% |
| 21 | bacon | 71,952 | 3.2% |
| 22 | lemon | 68,186 | 3.1% |
| 23 | red pepper | 66,194 | 3.0% |
| 24 | cilantro | 62,188 | 2.8% |
| 25 | chicken breast | 60,866 | 2.7% |
| 26 | ginger | 60,053 | 2.7% |
| 27 | walnut | 52,411 | 2.3% |
| 28 | rice | 52,038 | 2.3% |
| 29 | apple | 50,352 | 2.3% |
| 30 | buttermilk | 49,703 | 2.2% |
| 31 | raisin | 47,514 | 2.1% |
| 32 | heavy cream | 47,310 | 2.1% |
| 33 | banana | 46,808 | 2.1% |
| 34 | cocoa | 43,682 | 2.0% |
| 35 | orange juice | 43,465 | 1.9% |
| 36 | soda | 43,251 | 1.9% |
| 37 | coconut | 42,942 | 1.9% |
| 38 | bread | 42,764 | 1.9% |
| 39 | tomato sauce | 42,650 | 1.9% |
| 40 | white wine | 41,989 | 1.9% |

*File: `top_non_staple_ingredients.csv`*

### Recipe frequency by rank

A long tail: a few ingredients appear everywhere, most appear in a handful of recipes.

| Rank | Ingredient | Recipes |
|---|---|---|
| 1 | salt | 959,856 |
| 2 | sugar | 603,566 |
| 5 | onion | 485,884 |
| 10 | vanilla | 279,692 |
| 20 | cream cheese | 122,541 |
| 50 | lemon | 68,186 |
| 100 | red bell pepper | 32,496 |
| 200 | cornmeal | 12,935 |
| 500 | instant vanilla pudding | 3,509 |
| 1,000 | ground veal | 1,116 |
| 2,000 | non hydrogenated margarine | 341 |
| 5,000 | thin slice onion | 69 |
| 10,000 | ataulfo mango | 22 |
| 20,000 | sweet potato starch | 7 |
| 50,000 | thin square wonton skin | 2 |
| 100,000 | tbsp duke mayo | 1 |
| 159,762 | white string cheese | 1 |

*File: `ingredient_rank_frequency.csv`*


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


## Where these numbers come from

| Section | Generated | Input |
|---|---|---|
| corpus | 2026-12-01 | `data/chunks/` |
| fields | 2026-12-01 | `data/fields/` |
| ingredients | 2026-12-01 | `data/fields/` |
| judgments | 2026-12-01 | `pools/annote.csv, pools/pilot_topup.csv` |
| judgments_eval | 2026-12-08 | `pools/eval_pool.csv, pools/eval_topup.csv, pools/eval_topup_filter.csv, pools/eval_topup_planner.csv, pools/eval_topup_ranked.csv` |
