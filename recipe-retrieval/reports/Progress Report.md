# Progress Report: Pantry-Constrained Recipe Retrieval

## Retrieval Task

I am working on pantry-constrained recipe retrieval, an ad-hoc task where the query lists the ingredients a person has on hand plus hard constraints on cooking time and equipment (for example, “dinner using rice, eggs, and spinach in 20 minutes, no oven”). The goal is to rank recipes that satisfy every constraint while requiring as few additional non-staple ingredients as possible.

Many recipes can satisfy a query, so relevance is graded and there is no single correct answer. My hypothesis is that general-purpose ranking models score topical similarity without checking whether each stated constraint holds, especially when constraints appear only in the recipe text. The corpus is RecipeNLG, which has over two million recipes with ingredient lists and directions but no cooking-time field, so time constraints must be derived from the directions text.

## System Implementation Progress

### Recipe document processing (offline processing)

I have split the 2,231,142 recipes into 23 Parquet chunks and created a rule-based extractor that derives time and equipment used for each recipe.

### Data cleaning:
I cleaned up the ingredients list of duplicates and names under 3 characters. Replaced hypen in a name with a space. Expanded "all-purpose" as "all-purpose flour". Replaces fractions symbol with actual fraction (1/2 or 3/4 etc). Abbreviations like “tsp.”, “c.” and “lb.” lose their full stop so they don’t end a sentence.

After the text clean-up, the directions are lower-cased and split into words. Punctuation is dropped.

### Receipe Time extraction:

Each verb (like bake, roast, boil, freeze, whisk etc) are grouped into one of three groups: Cooking, Resting, and hands-on. Each verb has a default time. Hands-on group has no default time. Neighbouring words are checked to confirm the verb action. Then we scan for a time duration to replace the default time for each verb. Overall, time is added up for a total recipe time duration (prep time included).


### Equipment extraction:
A vocabulary of about 60 items, each with synonyms (example):

    Appliances: oven, stovetop, microwave, grill, refrigerator, freezer, mixer, food processor, blender, slow cooker, pressure cooker, air fryer and others.
    Stovetop pans: pot, skillet, saucepan.
    Bakeware: baking dish, bundt pan, loaf pan, baking sheet and others.
    Mixing vessels: bowl, zip-top bag, cocktail shaker.
    Tools: whisk, knife, grater, colander and others.

Synonyms map to one name. Words are looked up in a phrase tree and a pattern matcher for sizes like 13x9-inch pan. Negatives would remove the equipment from the list and alternatives like (or, optional) are marked as optional.

Equipment is inferred from verbs as well. All the equipment for the recipe is detected with pre-defined rules, grouped based on usage, and stored. Matching cost doesn't grow with vocabulary.


### Query processing (online)
Just for relevance judgements, I built a query processor that expects the query as a list of ingredients followed by optional time duration followed by optional include/exclude equipment. Each ingredient is passed through a hand-written ruleset to match an ingredient in its canonical form. A staples list is a pre-defined list. Staples are matched but not graded in ingredient matching.

The final system will have a query parser, an index of ingredient posting lists with time and equipment filters, and a filter-aware planner.

### How a results pool for Relevance Judgements was secured
I created a quick filter to fetch recipes from the corpus based on matching query ingredients only. The grading rubric is used to grade and the top 30 per grade and per query are pooled. In parallel, I fetched recipes using BM25 score (k1 = 0.9, b = 0.4) (over title, ingredients and directions) over the corpus. The top 30 results are pooled.

Overall top 10 (at least 3 grade-2 and 3 grade-1) recipes based on rubric ranking are shown for final relevance grading by the annotator.


## Barriers identified

The main barriers are corpus coverage, incomplete judgments for broad queries, and the limits of one annotator with rule-based tooling. Corpus coverage shaped the queries. RecipeNLG has almost no air-fryer or pressure-cooker recipes, so my first queries for those appliances had at most a handful of relevant recipes, and the pressure-cooker query had none. I replaced them with grill queries. Pasta queries also failed: most pasta recipes say “cook according to package directions”, which the rubric treats as unverifiable time, so none reached grade 2. That said, ingredients and equipment from the query should be generalized.


## Grade contract


### B: Judged test set and BM25 baseline
1. Annotation guidelines finalized after judging the ten pilot queries, with a closed staples list, equipment vocabulary and time-estimation rules. Pilot queries are excluded from evaluation.
2. 24 to 32 evaluation queries with narratives, six to eight of each type.
3. Offline processing of the full RecipeNLG corpus: canonical ingredient sets plus rule-based time and equipment extraction for every recipe.
4. Process all 2,231,142 recipes offline: canonical ingredient sets, stated time and equipment fields, stored in Parquet.
5. Build a BM25 index over all 2,231,142 recipes and produce a TREC run file with the top 100 recipes for each evaluation query.
6. Write an evaluation script that reports nDCG@10 and P@10 (at grade 1 and above, and at grade 2) per query and averaged, using trec_eval or ir_measures.
7. GitHub repository with code, queries, narratives, guidelines, qrels and run files.
8. Submit the final report: the task description section (task, queries, relevant results, result organization, metrics, implementation and analysis) plus all queries, narratives and judged results.


### B+: Query processing and BM25 with filtering
1. Implement a rule-based query parser that outputs an ingredient set, time limit and equipment constraints for every query.
2. Implement BM25 with filtering: BM25’s top 100 filtered by the parsed hard constraints, using the offline time and equipment fields.
3. Evaluate it against BM25 on nDCG@10 and P@10, and report constraint violations in the top 10 and the number of queries left with fewer than 10 results.


### A-: Implement filter-aware planner
1. Implement the planner: It decides between scoring before filtering (common constraints) or filtering before scoring (example: rare constraints).
2. Evaluate it against BM25 with filtering on the same metrics, plus the number of queries that return a full top 10.
3. Measure latency per query and candidates examined for BM25, BM25 with filtering and the planner on the full corpus.


### A: Constraint-aware ranking and full comparison
1. Add constraint-aware ranking: score valid recipes by ingredient fit (query ingredients used, extras beyond the closed staples list) and by time within 25% of the limit, as score adjustments rather than filters.
2. Compare all four systems overall and per query type on nDCG@10 and P@10.
3. Run a scaling check: indexing time and query latency on 10%, 50% and 100% of the corpus.