"""
ranking.py - constraint-aware ranking (contract item A-1).

Hard constraints stay filters (the planner gathers recipes that meet them); the soft ones
become score adjustments. For each candidate the stored fields (build_fields.py) give:

  missing   query ingredients the recipe does not use
  extras    non-staple ingredients the recipe adds (staples come from the closed list)
  time      1 if the stated time is over the limit by up to 25%, or cannot be verified

and candidates are ordered by the number of these soft problems, fewest first, with BM25
breaking ties. The score written to the run file keeps that order: 1000 - 10 x problems,
plus BM25 scaled into the gap between two problem counts.

Ingredient matching is general: canonical names (canonical.py), not the grader's
hand-written rules for each query ingredient. A recipe ingredient r counts for a query
ingredient q when
  * r == q;
  * r is more specific ("creamy peanut butter" for "peanut butter"), unless an added word
    makes a different product ("sweet potato" is not "potato", "egg noodle" is not "egg");
    for citrus, "juice", "zest", "peel" and "rind" do not make a different product;
  * r is less specific and not a pantry staple ("cheese" for "cheddar cheese", but the
    staple "onion" does not count for "green onion").
"""
from __future__ import annotations

PRODUCT_WORDS = frozenset("""
    sweet cream soup powder juice sauce paste extract flavored flavoured mix chip chips broth stock oil seed
    flour cake bread butter syrup jam jelly dressing spread noodle roll wrapper substitute white yolk
    pie cracker crumb cereal bar candy liqueur soda vinegar salsa seasoning gravy bouillon
""".split())
CITRUS = frozenset("lemon lime orange grapefruit".split())
CITRUS_PARTS = frozenset("juice zest peel rind".split())
FIT_COLUMNS = ("canonical_ingredients", "non_staple_ingredients", "stated_min_high", "time_unverifiable")


def matches(q: str, r: str, r_is_staple: bool) -> bool:
    """Does recipe ingredient r count as query ingredient q? (both canonical names)"""
    if q == r:
        return True
    qs, rs = set(q.split()), set(r.split())
    if not qs or not rs:
        return False
    if qs < rs:                                             # recipe name more specific
        added = rs - qs
        if qs & CITRUS:
            added -= CITRUS_PARTS
        return not (added & PRODUCT_WORDS)
    if rs < qs:                                             # recipe name less specific
        return not r_is_staple
    return False


def fit(row: dict, parsed: dict) -> dict:
    """Soft problems of one recipe for the parsed query."""
    ingredients = list(row.get("canonical_ingredients") or [])
    non_staple = set(row.get("non_staple_ingredients") or [])
    used = set()
    missing = []
    for q in parsed.get("ingredients") or []:
        hits = [r for r in ingredients if matches(q, r, r not in non_staple)]
        if hits:
            used.update(hits)
        else:
            missing.append(q)
    extras = sorted(non_staple - used)
    time_soft = 0
    limit = parsed.get("time_limit")
    if limit:
        if row.get("time_unverifiable") or float(row.get("stated_min_high") or 0) > float(limit):
            time_soft = 1                                   # over by up to 25% (more is filtered) or unverifiable
    return {"missing": missing, "extras": extras, "time": time_soft,
            "problems": len(missing) + len(extras) + time_soft}


def rerank(cands: list, fields: dict, parsed: dict) -> tuple:
    """Reorder candidates ``[(recipe id, bm25)]`` and return the run scores and fits.

    ``fit(row, parsed)`` counts each soft problem as one:
      * one for each query ingredient missing from the recipe;
      * one for each non-staple ingredient added by the recipe; and
      * one if the stated time exceeds the limit or cannot be verified.

    For a candidate with ``P`` soft problems and raw BM25 score ``b``, the
    displayed/re-ranking score is:

        score = 1000 - 10 * soft_problems + 9.99 * normalized_BM25

    ``top_bm25`` is the largest raw BM25 score in this candidate set (or 1.0
    when that set is empty, though rerank returns immediately then).  The BM25
    term therefore ranges from 0 to 9.99, while each additional soft problem
    deducts 10 points.  Thus fewer soft problems always wins, and BM25 breaks
    ties within an equal-problem count.  Candidates missing stored fields receive
    ``P = 99``.  Scores are rounded to six decimals; exact ties are broken by
    ascending recipe id.
    For example:
        0 problems, lowest BM25: 1000.00
        1 problem, highest BM25: about 999.99
        2 problems, highest BM25: about 989.99
    """
    if not cands:
        return [], []
    top = max(s for _, s in cands) or 1.0
    scored = []
    for rid, bm in cands:
        row = fields.get(rid)
        f = fit(row, parsed) if row is not None else {"missing": [], "extras": [], "time": 0, "problems": 99}
        score = 1000.0 - 10.0 * f["problems"] + 9.99 * max(bm, 0.0) / top
        scored.append((rid, round(score, 6), f))
    scored.sort(key=lambda x: (-x[1], x[0]))
    return [(rid, s) for rid, s, _ in scored], [f for _, _, f in scored]
