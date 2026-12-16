## Significance of the differences between systems

Paired two-sided randomization tests over the 28 evaluation queries; difference = second system minus first; 95% bootstrap confidence interval over queries; wins / ties / losses count queries. p (Holm) corrects for the number of pairs per metric. Significant means p (Holm) < 0.05.

### nDCG@10

| First | Second | Means | Difference | 95% CI | Wins / ties / losses | p | p (Holm) | Significant |
|---|---|---|---|---|---|---|---|---|
| BM25 | BM25 with filtering | 0.097 → 0.147 | +0.051 | [+0.022, +0.084] | 10 / 18 / 0 | 0.002 | 0.004 | yes |
| BM25 | Filter-aware planner | 0.097 → 0.157 | +0.061 | [+0.028, +0.099] | 11 / 17 / 0 | < 0.001 | 0.003 | yes |
| BM25 | Constraint-aware ranking | 0.097 → 0.686 | +0.590 | [+0.528, +0.652] | 28 / 0 / 0 | < 0.001 | < 0.001 | yes |
| BM25 with filtering | Filter-aware planner | 0.147 → 0.157 | +0.010 | [+0.000, +0.027] | 2 / 26 / 0 | 0.498 | 0.498 | no |
| BM25 with filtering | Constraint-aware ranking | 0.147 → 0.686 | +0.539 | [+0.480, +0.597] | 28 / 0 / 0 | < 0.001 | < 0.001 | yes |
| Filter-aware planner | Constraint-aware ranking | 0.157 → 0.686 | +0.529 | [+0.472, +0.586] | 28 / 0 / 0 | < 0.001 | < 0.001 | yes |

### P@10 (grade 1+)

| First | Second | Means | Difference | 95% CI | Wins / ties / losses | p | p (Holm) | Significant |
|---|---|---|---|---|---|---|---|---|
| BM25 | BM25 with filtering | 0.143 → 0.196 | +0.054 | [+0.025, +0.086] | 10 / 18 / 0 | 0.002 | 0.004 | yes |
| BM25 | Filter-aware planner | 0.143 → 0.214 | +0.071 | [+0.032, +0.118] | 11 / 17 / 0 | 0.001 | 0.004 | yes |
| BM25 | Constraint-aware ranking | 0.143 → 0.754 | +0.611 | [+0.521, +0.696] | 28 / 0 / 0 | < 0.001 | < 0.001 | yes |
| BM25 with filtering | Filter-aware planner | 0.196 → 0.214 | +0.018 | [+0.000, +0.050] | 2 / 26 / 0 | 0.500 | 0.500 | no |
| BM25 with filtering | Constraint-aware ranking | 0.196 → 0.754 | +0.557 | [+0.471, +0.643] | 28 / 0 / 0 | < 0.001 | < 0.001 | yes |
| Filter-aware planner | Constraint-aware ranking | 0.214 → 0.754 | +0.539 | [+0.461, +0.621] | 28 / 0 / 0 | < 0.001 | < 0.001 | yes |

### P@10 (grade 2)

| First | Second | Means | Difference | 95% CI | Wins / ties / losses | p | p (Holm) | Significant |
|---|---|---|---|---|---|---|---|---|
| BM25 | BM25 with filtering | 0.054 → 0.075 | +0.021 | [+0.004, +0.043] | 4 / 24 / 0 | 0.125 | 0.251 | no |
| BM25 | Filter-aware planner | 0.054 → 0.079 | +0.025 | [+0.007, +0.046] | 5 / 23 / 0 | 0.062 | 0.187 | no |
| BM25 | Constraint-aware ranking | 0.054 → 0.346 | +0.293 | [+0.204, +0.389] | 25 / 3 / 0 | < 0.001 | < 0.001 | yes |
| BM25 with filtering | Filter-aware planner | 0.075 → 0.079 | +0.004 | [+0.000, +0.011] | 1 / 27 / 0 | 1.000 | 1.000 | no |
| BM25 with filtering | Constraint-aware ranking | 0.075 → 0.346 | +0.271 | [+0.189, +0.364] | 25 / 3 / 0 | < 0.001 | < 0.001 | yes |
| Filter-aware planner | Constraint-aware ranking | 0.079 → 0.346 | +0.268 | [+0.186, +0.357] | 24 / 4 / 0 | < 0.001 | < 0.001 | yes |

### nDCG@10 by query type, each system against the one before it

Exact test over all 128 sign patterns of 7 queries (smallest possible p: 0.016). Not corrected for the number of tests; read it as a guide to where each gain comes from.

| Query type | First | Second | Means | Difference | Wins / ties / losses | p |
|---|---|---|---|---|---|---|
| Ingredients only | BM25 | BM25 with filtering | 0.260 → 0.260 | +0.000 | 0 / 7 / 0 | 1.000 |
| Ingredients only | BM25 with filtering | Filter-aware planner | 0.260 → 0.260 | +0.000 | 0 / 7 / 0 | 1.000 |
| Ingredients only | Filter-aware planner | Constraint-aware ranking | 0.260 → 0.851 | +0.591 | 7 / 0 / 0 | 0.016 |
| Ingredients and time | BM25 | BM25 with filtering | 0.028 → 0.130 | +0.103 | 5 / 2 / 0 | 0.062 |
| Ingredients and time | BM25 with filtering | Filter-aware planner | 0.130 → 0.130 | +0.000 | 0 / 7 / 0 | 1.000 |
| Ingredients and time | Filter-aware planner | Constraint-aware ranking | 0.130 → 0.582 | +0.451 | 7 / 0 / 0 | 0.016 |
| Ingredients and equipment | BM25 | BM25 with filtering | 0.071 → 0.122 | +0.051 | 2 / 5 / 0 | 0.500 |
| Ingredients and equipment | BM25 with filtering | Filter-aware planner | 0.122 → 0.150 | +0.028 | 1 / 6 / 0 | 1.000 |
| Ingredients and equipment | Filter-aware planner | Constraint-aware ranking | 0.150 → 0.677 | +0.527 | 7 / 0 / 0 | 0.016 |
| Ingredients, time and equipment | BM25 | BM25 with filtering | 0.028 → 0.077 | +0.049 | 3 / 4 / 0 | 0.250 |
| Ingredients, time and equipment | BM25 with filtering | Filter-aware planner | 0.077 → 0.088 | +0.012 | 1 / 6 / 0 | 1.000 |
| Ingredients, time and equipment | Filter-aware planner | Constraint-aware ranking | 0.088 → 0.634 | +0.546 | 7 / 0 / 0 | 0.016 |
