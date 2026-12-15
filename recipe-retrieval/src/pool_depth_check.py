#!/usr/bin/env python3
"""
pool_depth_check.py - does a deeper candidate pool help constraint-aware ranking?

Constraint-aware ranking reorders a pool of recipes that meet the hard constraints. If a
query's best recipes are not in the pool, no reordering can reach them. This script compares
two runs of the same system with different pool sizes, using only existing judgments:

  for each query: how many of its known grade-2 recipes each pool contains and how many reach
  the top 10, how many top-10 recipes each run has graded 2 / 1 / 0, and how many of the
  deeper run's top-10 recipes are still unjudged (a top-up would be needed to score them).

How to read it:
  known grade-2 recipes missing from the small pool but present in the large one, and rising
  into its top 10       -> the pool was the limit; a deeper pool helps
  known grade-2 recipes already in the small pool but not in its top 10
                        -> the pool was not the limit; the fit estimate ranks them too low

Write each run with --depth equal to its pool, so the run file holds the whole pool:

  python src/run_bm25.py --queries queries/eval_queries.json --out runs/ranked500_eval.txt \\
      --rank --pool 500 --depth 500 --tag ranked500
  python src/pool_depth_check.py --qrels qrels/eval_*qrels.txt \\
      --small runs/ranked_eval.txt --large runs/ranked500_eval.txt --qids 121 123 133
"""
from __future__ import annotations

import argparse
from collections import defaultdict

K = 10


def read_qrels(paths: list) -> dict:
    """{qid: {recipe id: grade}} from TREC qrels files."""
    grades = defaultdict(dict)
    for path in paths:
        with open(path) as f:
            for line in f:
                parts = line.split()
                if len(parts) == 4:
                    qid, _, doc, grade = parts
                    grades[qid][doc] = int(grade)
    return grades


def read_run(path: str) -> dict:
    """{qid: [recipe ids in rank order]} from a TREC run file."""
    ranked = defaultdict(list)
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 6:
                ranked[parts[0]].append((int(parts[3]), parts[2]))
    return {qid: [doc for _, doc in sorted(rows)] for qid, rows in ranked.items()}


def top10_grades(top: list, judged: dict) -> str:
    counts = [sum(judged.get(d) == g for d in top) for g in (2, 1, 0)]
    unjudged = sum(d not in judged for d in top)
    return f"{counts[0]}/{counts[1]}/{counts[2]}" + (f" +{unjudged} unjudged" if unjudged else "")


def compare(grades: dict, small: dict, large: dict, qids: list) -> list:
    rows = []
    for qid in qids:
        judged = grades.get(qid, {})
        best = {d for d, g in judged.items() if g == 2}
        s, l = small.get(qid, []), large.get(qid, [])
        rows.append({
            "qid": qid, "known_grade2": len(best),
            "small_pool": len(s), "large_pool": len(l),
            "grade2_in_small_pool": len(best & set(s)), "grade2_in_small_top10": len(best & set(s[:K])),
            "grade2_in_large_pool": len(best & set(l)), "grade2_in_large_top10": len(best & set(l[:K])),
            "small_top10": top10_grades(s[:K], judged), "large_top10": top10_grades(l[:K], judged),
            "top10_shared": len(set(s[:K]) & set(l[:K])),
        })
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qrels", nargs="+", required=True, help="all qrels files for the query set")
    ap.add_argument("--small", required=True, help="run file with the smaller pool (written with --depth = pool)")
    ap.add_argument("--large", required=True, help="run file with the larger pool (written with --depth = pool)")
    ap.add_argument("--qids", nargs="*", default=None, help="queries to show (default: all in both runs)")
    a = ap.parse_args(argv)

    grades, small, large = read_qrels(a.qrels), read_run(a.small), read_run(a.large)
    qids = a.qids or sorted(set(small) & set(large), key=lambda q: int(q) if q.isdigit() else q)
    rows = compare(grades, small, large, qids)

    print(f"{'qid':>4}  {'known':>5}  {'pool sizes':>10}  {'grade-2 in pool':>15}  {'grade-2 in top 10':>17}  "
          f"{'small top 10 (2/1/0)':<22}  {'large top 10 (2/1/0)':<24}  shared")
    for r in rows:
        print(f"{r['qid']:>4}  {r['known_grade2']:>5}  {r['small_pool']:>4} / {r['large_pool']:<4}  "
              f"{r['grade2_in_small_pool']:>6} / {r['grade2_in_large_pool']:<6}  "
              f"{r['grade2_in_small_top10']:>7} / {r['grade2_in_large_top10']:<7}  "
              f"{r['small_top10']:<22}  {r['large_top10']:<24}  {r['top10_shared']}/10")
    missing = sum(r["known_grade2"] - r["grade2_in_small_pool"] for r in rows)
    recovered = sum(r["grade2_in_large_pool"] - r["grade2_in_small_pool"] for r in rows)
    unreached = sum(r["grade2_in_small_pool"] - r["grade2_in_small_top10"] for r in rows)
    print(f"\nknown grade-2 recipes outside the small pool: {missing}; of them, inside the large pool: {recovered}")
    print(f"known grade-2 recipes inside the small pool but outside its top 10: {unreached}")


if __name__ == "__main__":
    main()
