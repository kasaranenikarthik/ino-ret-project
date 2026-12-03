## Data quality (ingredient lists)

### Malformed ingredient data

Ingredient judgments use the ingredient names only, so problems in the full lines affect display, not grades; recipes with no usable names cannot be graded.

| Check | What it means | Recipes | Share |
|---|---|---|---|
| section_header | a line is a section header such as 'Topping:' | 27,941 | 1.3% |
| unbalanced_paren | an ingredient line has unbalanced parentheses | 5,599 | 0.3% |
| long_after_parse | a line is still over 160 chars after parsing (grader may misread it) | 5,329 | 0.2% |
| no_letters | a line has no letters (quantity or punctuation only) | 3,630 | 0.2% |
| html_artifacts | HTML entities or escape sequences in the text | 3,097 | 0.1% |
| ner_sparse | ingredient-name list has under half as many items as ingredient lines | 2,194 | 0.1% |
| rejoined | lines were re-joined because RecipeNLG split them inside (...) | 827 | 0.0% |
| no_names | no usable ingredient names (these recipes cannot be graded) | 719 | 0.0% |
| packed_line | one line holds several ingredients (split by the grader) | 289 | 0.0% |
| any check | recipes with at least one problem | 44,062 | 2.0% |

*File: `data_quality.csv`*
