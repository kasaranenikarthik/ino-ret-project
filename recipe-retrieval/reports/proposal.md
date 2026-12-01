# Project proposal

## 1. Team

Name: Geeta Venkata Siva Karthik Kasaraneni (working solo)

NUID: 002449197

## Project

### 2. Retrieval task

I will work on pantry-constrained recipe retrieval, an ad-hoc task where the query lists the ingredients a person has on hand plus hard constraints on cooking time and equipment (for example, “dinner using rice, eggs, and spinach in 20 minutes, no oven”). The goal is to rank recipes that satisfy every constraint while requiring as few additional non-staple ingredients as possible. Many recipes can satisfy a query, so relevance is graded and there is no single correct answer. My hypothesis is that general-purpose ranking models score topical similarity without checking whether each stated constraint holds, especially when constraints appear only in the recipe text. The corpus is RecipeNLG, which has over two million recipes with ingredient lists and directions but no cooking-time field, so time constraints must be derived from the directions text.

### 3. Queries and results to annotate

I will write 32 evaluation queries, eight in each of four types: ingredients only, ingredients plus a time limit, ingredients plus an equipment requirement or exclusion, and all three combined. Queries will vary ingredient count (two to five), time limits, and equipment sets, and I will also write five pilot queries to refine the guidelines. The results to annotate are individual recipes, judged from the recipe card on a three-point scale. 

Hard violations (a prohibited appliance used or a required one missing, stated total time over the limit by more than 25%, or no query ingredient used) give grade 0. Soft violations each count once: each extra non-staple ingredient, a time overrun of 25% or less, and a time that cannot be verified because a key step has no stated duration. No violations gives grade 2, exactly one soft violation and no hard violation gives grade 1, and two or more soft violations give grade 0. Pantry staples such as salt and cooking oil are exempt.

Candidate sets pool the top 10 results from BM25, a dense retriever, BM25 with post-filtering, and my system, for an estimated 650 to 800 judgments stored in TREC qrels format. For reliability, I will re-judge a random 15% at least two weeks later and report weighted kappa, add an independent second annotator on a subset if one is available, and compare against an LLM judge as an exploratory check.

### 4. System component to implement

I will implement constraint-aware document and query processing, together with a filter-aware query planner. Offline, I will canonicalize each recipe’s ingredients and extract an estimated cooking time and the equipment used from the directions text. At query time, a rule-based parser turns the query into an ingredient set, a time limit, and equipment constraints. These feed an index of ingredient posting lists with time and equipment filters. A planner chooses between filtering before scoring and scoring before filtering, based on estimated filter selectivity. I will compare this system against the baselines on nDCG@10 and on the share of top-10 results that violate constraints. I will also measure latency and index size as the corpus grows from 100K to the full 2.2M recipes.