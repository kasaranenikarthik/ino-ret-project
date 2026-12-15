## Reusability of the judgments: leave one system out

803 judged recipes. A recipe counts as found by a ranking if it was in that ranking's top 10 or a judging sheet lists the ranking for it; near-duplicates merged by a sheet count once.

### Who found the judged recipes

| Ranking | Judged recipes it found | Found by it alone | of which grade 1 | of which grade 2 |
|---|---|---|---|---|
| Rubric ranking (pool only) | 280 | 157 | 53 | 104 |
| BM25 | 318 | 156 | 1 | 0 |
| BM25 with filtering | 260 | 0 | 0 | 0 |
| Filter-aware planner | 278 | 13 | 0 | 0 |
| Constraint-aware ranking | 276 | 125 | 65 | 13 |

### Each system scored without the recipes only it found

nDCG@10 with every judgment, then with the judgments only this system found removed (they count as grade 0, as for a new, unjudged system), then also without those only the rubric ranking found. Rank is the system's place by nDCG@10 among the four, the others keeping every judgment. A score can rise slightly: removing judged good recipes also lowers the ideal ranking that nDCG is divided by. P@10 for every column is in reusability.csv.

| System | All judgments | Without its own finds | Also without rubric-only finds | Rank: all → own → also rubric | Judgments removed (relevant) |
|---|---|---|---|---|---|
| BM25 | 0.097 | 0.097 (+0.000) | 0.115 (+0.019) | 4 → 4 → 4 | 156 (1); 324 (169) |
| BM25 with filtering | 0.147 | 0.147 (+0.000) | 0.187 (+0.039) | 3 → 3 → 2 | 0 (0); 168 (168) |
| Filter-aware planner | 0.157 | 0.157 (+0.000) | 0.199 (+0.042) | 2 → 2 → 2 | 13 (0); 181 (168) |
| Constraint-aware ranking | 0.686 | 0.556 (-0.130) | 0.649 (-0.038) | 1 → 1 → 1 | 126 (79); 378 (331) |
