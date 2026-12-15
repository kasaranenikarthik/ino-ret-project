why do we need BM25 in the mix: the ingredients list some times has hash browns as browns so we need BM25 in the mix to handle such outliers. skinless chicken thighs was skinless in the ingredient list but BM25 caught this receipe for chicken thighs query

skinless, boneless chicken breast halves is skinless in ingredient list but BM25 catches it

it counted lemon thyme and lemon balm as lemons. It's fixed, and it affected only two evaluation recipes, both grade 0 either way.

why did we build eval pool?

To have relevance judgments for the evaluation queries. Without judgments there's nothing to score a system against.

Why a pool, not the whole corpus: nDCG@10 and P@10 need to know the grade of each recipe in a system's top 10. Judging all 2.2 million recipes for 28 queries is impossible. So, as in TREC, you judge a manageable set of recipes per query that's likely to contain:

the relevant recipes, so that nDCG has a correct ideal ranking to compare against;
the recipes systems will actually show, so their top 10s are judged.

Each of the two rankings in the pool covers one of those:

The rubric ranking finds the relevant recipes. It draws on your grading rules over the whole corpus, with quotas guaranteeing at least 3 grade-2 and 3 grade-1 recipes per query when they exist. Without it, a query might have no known grade-2 recipes, and nDCG would be meaningless.
The BM25 ranking covers what a keyword system shows, including its mistakes: recipes that match the words but break a constraint, which turned out to be 95% grade 0. It's also independent of your rules, so the judgments aren't built only from what the rules favour.

Why depth 10: both metrics only look at the top 10, so judging deeper would add work without changing any score.

What it's used for from here: it's the shared judgment set for every system you evaluate. BM25 needed only 35 extra judgments. BM25 with filtering, the planner and constraint-aware ranking will mostly retrieve recipes already in the pool, with a small top-up for the rest.

The pilot had its own pool, but it served a different purpose: settling the guidelines. Your contract excludes the pilot queries from evaluation, so the 28 evaluation queries needed their own judged pool.