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
