What are we doing: implement constraint-aware document and query processing
What type of queries we can expect: 
    - ingredients only, 
    - ingredients plus a time limit, 
    - ingredients plus an equipment requirement or exclusion 
    - ingredients plus time limit plus an equipment requirement or exclusion

Limits on query variations: 
    - Queries will vary ingredient count (two to five)
    - Time limit
    - Equipment set

Fixed staple list: 

Receipe processing:
    - Extract ingredients (NER column in the dataset is simply the ingredients list and the column ingredients is ingredients with measurements)
    - Extract cooking time 
    - Extract equipment list

Receipe query results:
    - Reach result relevance will be scored on a 3-point scale
    - Top 10 results will be displayed

Queries kept from pool: 2b,3a,5b,6b,9b