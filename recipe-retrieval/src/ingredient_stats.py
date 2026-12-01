#!/usr/bin/env python3
"""
ingredient_stats.py - how many recipes use each ingredient, and which ones are rare.

Reads the ingredient-name column (`ingredients` in the Parquet chunks) of every
recipe, turns each name into its canonical spelling (canonical.py), and counts in
how many recipes each canonical ingredient appears: its recipe frequency.

Writes
  <out>_frequency.csv   every ingredient: ingredient, recipes, share_pct, rank,
                        staple, raw_spellings (most common original spellings)
  <out>_rare.csv        ingredients used by at most --rare-max recipes, with up to
                        three example Recipe Row IDs each
and prints a summary.

Usage
  python src/ingredient_stats.py --data data/chunks/ --out results/ingredients
  python src/ingredient_stats.py --data data/chunks/ --out results/ingredients --rare-max 5
  python src/ingredient_stats.py --data data/chunks/ --out results/ingredients --limit 200000   # quick test

Use it when writing evaluation queries: an ingredient in very few recipes makes a
query with almost nothing relevant; one in hundreds of thousands makes too much.
"""
from __future__ import annotations

import argparse
import csv
import os
import time
from collections import Counter, defaultdict

from canonical import canonical_name
from pool_annote import _doc_id, iter_records, parse_names, staple_category

EXAMPLES_PER_INGREDIENT = 3
SPELLINGS_SHOWN = 3


def count_ingredients(data: str, limit: int | None = None, log=print):
    """One pass over the corpus -> (recipe count, frequency Counter, spellings, example IDs)."""
    freq: Counter = Counter()                 # canonical -> number of recipes using it
    spellings: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, list] = defaultdict(list)
    n = no_names = 0
    t0 = time.perf_counter()
    for i, rec in iter_records(data, limit):
        n += 1
        names = parse_names(rec.get("NER"))   # the `ingredients` column, cleaned
        if not names:
            no_names += 1
            continue
        rid = _doc_id(rec, i)
        seen = set()
        for raw in names:
            c = canonical_name(raw)
            if not c:
                continue
            spellings[c][raw] += 1
            if c in seen:
                continue                      # count each ingredient once per recipe
            seen.add(c)
            freq[c] += 1
            if len(examples[c]) < EXAMPLES_PER_INGREDIENT:
                examples[c].append(rid)
        if n % 250_000 == 0:
            log(f"  {n:,} recipes ({time.perf_counter() - t0:.0f}s)")
    log(f"scanned {n:,} recipes in {time.perf_counter() - t0:.0f}s "
        f"({no_names:,} had no usable ingredient names)")
    return n, freq, spellings, examples


def write_outputs(out: str, n: int, freq: Counter, spellings, examples, rare_max: int):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    ranked = freq.most_common()
    with open(out + "_frequency.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ingredient", "recipes", "share_pct", "rank", "staple", "raw_spellings"])
        for rank, (ing, k) in enumerate(ranked, 1):
            raw = "; ".join(s for s, _ in spellings[ing].most_common(SPELLINGS_SHOWN))
            w.writerow([ing, k, f"{100 * k / max(n, 1):.4f}", rank, "yes" if staple_category(ing) else "", raw])
    rare = [(ing, k) for ing, k in ranked if k <= rare_max]
    with open(out + "_rare.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ingredient", "recipes", "example_recipe_row_ids", "raw_spellings"])
        for ing, k in sorted(rare, key=lambda x: (x[1], x[0])):
            raw = "; ".join(s for s, _ in spellings[ing].most_common(SPELLINGS_SHOWN))
            w.writerow([ing, k, " ".join(examples[ing]), raw])
    return ranked, rare


def summarize(n: int, ranked: list, rare: list, rare_max: int, log=print):
    distinct = len(ranked)
    band = lambda lo, hi: sum(1 for _, k in ranked if lo <= k <= hi)
    log(f"\n{distinct:,} distinct canonical ingredients across {n:,} recipes\n")
    log("recipes using it      ingredients")
    for label, lo, hi in [("1 (used once)", 1, 1), ("2-5", 2, 5), ("6-100", 6, 100), ("101-1,000", 101, 1000),
                          ("1,001-10,000", 1001, 10_000), ("10,001-100,000", 10_001, 100_000),
                          ("over 100,000", 100_001, 10 ** 12)]:
        log(f"  {label:<18} {band(lo, hi):>12,}")
    log(f"\nrare (used by at most {rare_max} recipe{'s' if rare_max != 1 else ''}): {len(rare):,} ingredients "
        f"({100 * len(rare) / max(distinct, 1):.1f}% of distinct ingredients)")
    log("\nmost common:")
    for ing, k in ranked[:20]:
        log(f"  {ing:<28} {k:>9,} recipe{'s' if k != 1 else ' '} ({100 * k / max(n, 1):.1f}%)"
            + ("  [staple]" if staple_category(ing) else ""))
    shown = [x for x in rare if x[1] > 1][:10] or rare[:10]
    if shown:
        log(f"\nexamples of rare ingredients (all in the _rare.csv file):")
        for ing, k in shown:
            log(f"  {ing:<28} {k:>3} recipe{'s' if k != 1 else ''}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="Parquet chunk folder/glob, or a RecipeNLG CSV")
    ap.add_argument("--out", default="results/ingredients", help="output prefix (default results/ingredients)")
    ap.add_argument("--rare-max", type=int, default=10, help="'rare' = used by at most this many recipes (default 10)")
    ap.add_argument("--limit", type=int, default=None, help="only read the first N recipes")
    a = ap.parse_args(argv)
    n, freq, spellings, examples = count_ingredients(a.data, a.limit)
    ranked, rare = write_outputs(a.out, n, freq, spellings, examples, a.rare_max)
    summarize(n, ranked, rare, a.rare_max)
    print(f"\nwrote {a.out}_frequency.csv ({len(ranked):,} rows) and {a.out}_rare.csv ({len(rare):,} rows)")


if __name__ == "__main__":
    main()
