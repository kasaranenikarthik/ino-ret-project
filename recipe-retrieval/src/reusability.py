#!/usr/bin/env python3
"""
reusability.py - could these judgments fairly score a system that did not help build them?
A leave-one-system-out test of the pooled judgments (Zobel, 1998).

Every judged recipe was judged because some ranking put it in a judging sheet:
  rubric        the rubric ranking that seeded the pool (the "runs" column of pools/eval_pool.csv)
  BM25 (pool)   the BM25 ranking that seeded the pool; counted as the BM25 baseline's own finds
  each run      the recipes in its top --depth (every evaluated run's top 10 was judged in full,
                by the pool or by its top-up round)

A recipe can be found by several of these. For each run R the test removes the judgments that
only R found, so they count as unjudged (grade 0), exactly as they would for a new system that
nobody judged, and scores R again. The other runs keep every judgment. If R's score and its place
among the systems hold, a future system like R can be scored fairly with these qrels.

A second, stricter column also removes the recipes found only by R or the rubric ranking. The
rubric ranking is not an evaluated system: it orders recipes by the grading rules, so it finds
the good recipes that BM25 misses. This column shows how much of each score rests on recipes
that only the rubric ranking surfaced, i.e. how reusable the collection would be had it been
pooled from the evaluated systems alone.

Near-duplicate recipes that a judging sheet merged (its duplicate_ids column) count as one recipe.

Writes to --out (default stats/):
  reusability.csv   one row per run: scores with all judgments, without its own finds, and
                    without its own and rubric-only finds
  reusability.md    who found the judged recipes, and the leave-one-out table

Usage
  python src/reusability.py \\
      --qrels qrels/eval_qrels.txt qrels/eval_topup_qrels.txt qrels/eval_topup_filter_qrels.txt \\
              qrels/eval_topup_planner_qrels.txt qrels/eval_topup_ranked_qrels.txt \\
      --runs runs/bm25_eval.txt runs/bm25_filter_eval.txt runs/planner_eval.txt runs/ranked_eval.txt \\
      --sheets pools/eval_pool.csv pools/eval_topup.csv pools/eval_topup_filter.csv \\
               pools/eval_topup_planner.csv pools/eval_topup_ranked.csv
"""
from __future__ import annotations

import argparse
import csv
import os
import re
from collections import defaultdict

from evaluate import evaluate, read_qrels, read_run
from pool_annote import read_sheet

RUBRIC = "rubric"
UNKNOWN = "(no sheet or run)"          # judged, but no sheet or run says why: always kept
RUN_LABELS = {"bm25_eval": "BM25", "bm25_filter_eval": "BM25 with filtering",
              "planner_eval": "Filter-aware planner", "ranked_eval": "Constraint-aware ranking",
              RUBRIC: "Rubric ranking (pool only)"}


# ----------------------------------------------------------------------------- who found what

class Finders:
    """Which rankings put each judged recipe in a judging sheet, with near-duplicates merged."""

    def __init__(self):
        self.alias = {}                                # (qid, doc) -> (qid, representative doc)
        self.found = defaultdict(set)                  # (qid, representative doc) -> finder names

    def key(self, qid: str, doc: str) -> tuple:
        return self.alias.get((qid, doc), (qid, doc))

    def add_sheet(self, path: str, pool_bm25_run: str) -> int:
        rows = read_sheet(path)
        for row in rows:
            qid, doc = str(row["qid"]).strip(), str(row["doc_id"]).strip()
            for dup in re.split(r"[\s,;|]+", row.get("duplicate_ids") or ""):
                if dup:
                    self.alias[(qid, dup)] = (qid, doc)
            for token in (row.get("runs") or "").split("|"):
                name = token.split("#")[0].strip()
                if name:
                    self.found[(qid, doc)].add(pool_bm25_run if name == "bm25" else name)
        return len(rows)

    def add_run(self, name: str, run: dict, depth: int) -> None:
        for qid, ranked in run.items():
            for doc, _ in ranked[:depth]:
                self.found[self.key(qid, doc)].add(name)

    def of(self, qid: str, doc: str) -> set:
        return self.found.get(self.key(qid, doc)) or {UNKNOWN}


def without(qrels: dict, finders: Finders, dropped: set) -> dict:
    """The qrels minus every judgment whose recipe only the dropped rankings found."""
    return {qid: {doc: g for doc, g in docs.items() if finders.of(qid, doc) - dropped}
            for qid, docs in qrels.items()}


# ----------------------------------------------------------------------------- the test

def mean_of(scores: dict, metric: str) -> float:
    return sum(s[metric] for s in scores.values()) / len(scores)


def rank_of(name: str, means: dict) -> int:
    """1 = best nDCG@10 among the runs."""
    return 1 + sum(v > means[name] + 1e-12 for k, v in means.items() if k != name)


def unique_finds(qrels: dict, finders: Finders, names: list) -> list:
    """Per finder: judged recipes it found, and those no other ranking found, by grade."""
    rows = []
    for name in names:
        found = [(q, d, g) for q, docs in qrels.items() for d, g in docs.items() if name in finders.of(q, d)]
        only = [(q, d, g) for q, d, g in found if finders.of(q, d) == {name}]
        rows.append({"finder": name, "found": len(found), "only": len(only),
                     "only_grade1": sum(g == 1 for *_, g in only), "only_grade2": sum(g == 2 for *_, g in only)})
    return rows


def leave_one_out(qrels: dict, runs: dict, finders: Finders) -> list:
    full = {n: evaluate(qrels, r) for n, r in runs.items()}
    full_means = {n: mean_of(s, "nDCG@10") for n, s in full.items()}
    rows = []
    for name, run in runs.items():
        row = {"run": name, "ndcg_all": full_means[name], "p10_all": mean_of(full[name], "P@10 (grade 1+)"),
               "rank_all": rank_of(name, full_means)}
        for tag, dropped in (("own", {name}), ("own_rubric", {name, RUBRIC})):
            reduced = without(qrels, finders, dropped)
            scores = evaluate(reduced, run)
            means = dict(full_means, **{name: mean_of(scores, "nDCG@10")})
            removed = [(q, d, g) for q, docs in qrels.items() for d, g in docs.items() if d not in reduced[q]]
            row.update({f"ndcg_{tag}": means[name], f"p10_{tag}": mean_of(scores, "P@10 (grade 1+)"),
                        f"rank_{tag}": rank_of(name, means), f"removed_{tag}": len(removed),
                        f"removed_relevant_{tag}": sum(g >= 1 for *_, g in removed)})
        rows.append(row)
    return rows


# ----------------------------------------------------------------------------- output

def label(name: str) -> str:
    return RUN_LABELS.get(name, name)


def write_outputs(finds: list, rows: list, out: str, n_judged: int, n_unknown: int) -> None:
    os.makedirs(out, exist_ok=True)
    cols = ["run", "ndcg_all", "ndcg_own", "ndcg_own_rubric", "p10_all", "p10_own", "p10_own_rubric",
            "rank_all", "rank_own", "rank_own_rubric", "removed_own", "removed_relevant_own",
            "removed_own_rubric", "removed_relevant_own_rubric"]
    with open(os.path.join(out, "reusability.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([f"{r[c]:.4f}" if isinstance(r[c], float) else r[c] for c in cols])

    md = ["## Reusability of the judgments: leave one system out", "",
          f"{n_judged} judged recipes. A recipe counts as found by a ranking if it was in that ranking's top 10 "
          "or a judging sheet lists the ranking for it; near-duplicates merged by a sheet count once."
          + (f" {n_unknown} judged recipes have no sheet or run that found them and are always kept." if n_unknown else ""),
          "", "### Who found the judged recipes", "",
          "| Ranking | Judged recipes it found | Found by it alone | of which grade 1 | of which grade 2 |",
          "|---|---|---|---|---|"]
    for r in finds:
        md.append(f"| {label(r['finder'])} | {r['found']} | {r['only']} | {r['only_grade1']} | {r['only_grade2']} |")
    md += ["", "### Each system scored without the recipes only it found", "",
           "nDCG@10 with every judgment, then with the judgments only this system found removed (they count as "
           "grade 0, as for a new, unjudged system), then also without those only the rubric ranking found. "
           "Rank is the system's place by nDCG@10 among the four, the others keeping every judgment. "
           "A score can rise slightly: removing judged good recipes also lowers the ideal ranking that "
           "nDCG is divided by. P@10 for every column is in reusability.csv.", "",
           "| System | All judgments | Without its own finds | Also without rubric-only finds | Rank: all → own → also rubric | Judgments removed (relevant) |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {label(r['run'])} | {r['ndcg_all']:.3f} | {r['ndcg_own']:.3f} ({r['ndcg_own'] - r['ndcg_all']:+.3f}) | "
                  f"{r['ndcg_own_rubric']:.3f} ({r['ndcg_own_rubric'] - r['ndcg_all']:+.3f}) | "
                  f"{r['rank_all']} → {r['rank_own']} → {r['rank_own_rubric']} | "
                  f"{r['removed_own']} ({r['removed_relevant_own']}); {r['removed_own_rubric']} ({r['removed_relevant_own_rubric']}) |")
    with open(os.path.join(out, "reusability.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


def print_summary(finds: list, rows: list) -> None:
    print(f"\n{'ranking':<30}{'found':>7}{'alone':>7}{'alone, g1':>11}{'alone, g2':>11}")
    for r in finds:
        print(f"{label(r['finder']):<30}{r['found']:>7}{r['only']:>7}{r['only_grade1']:>11}{r['only_grade2']:>11}")
    print(f"\n{'nDCG@10':<30}{'all':>8}{'-own':>8}{'-own-rubric':>13}   rank all/own/own+rubric")
    for r in rows:
        print(f"{label(r['run']):<30}{r['ndcg_all']:8.3f}{r['ndcg_own']:8.3f}{r['ndcg_own_rubric']:13.3f}   "
              f"{r['rank_all']} / {r['rank_own']} / {r['rank_own_rubric']}")


# ----------------------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qrels", required=True, nargs="+", help="qrels files (the pool plus every top-up)")
    ap.add_argument("--runs", required=True, nargs="+", help="the evaluated TREC run files")
    ap.add_argument("--sheets", required=True, nargs="+",
                    help="the judging sheets (pool and top-ups), for their runs and duplicate_ids columns")
    ap.add_argument("--pool-bm25-run", default="bm25_eval",
                    help="run that the pool's 'bm25' entries count for (default bm25_eval)")
    ap.add_argument("--depth", type=int, default=10, help="top-k of each run that was judged (default 10)")
    ap.add_argument("--out", default="stats/", help="output folder (default stats/)")
    a = ap.parse_args(argv)

    qrels = read_qrels(a.qrels)
    runs = {os.path.splitext(os.path.basename(p))[0]: read_run(p) for p in a.runs}
    if a.pool_bm25_run not in runs:
        raise SystemExit(f"--pool-bm25-run {a.pool_bm25_run} is not one of the runs: {list(runs)}")
    finders = Finders()
    for path in a.sheets:
        print(f"{path}: {finders.add_sheet(path, a.pool_bm25_run)} rows")
    for name, run in runs.items():
        finders.add_run(name, run, a.depth)

    # one entry per recipe: near-duplicates share a grade and are counted once
    judged = {finders.key(q, d) for q, docs in qrels.items() for d in docs}
    n_unknown = sum(finders.of(*k) == {UNKNOWN} for k in judged)
    unjudged_top = sum(doc not in qrels.get(q, {}) for run in runs.values() for q, ranked in run.items()
                       for doc, _ in ranked[:a.depth])
    print(f"{len(qrels)} queries, {len(judged)} judged recipes ({sum(len(d) for d in qrels.values())} qrels lines "
          f"with near-duplicates); {n_unknown} judged recipes found by no sheet or run")
    if unjudged_top:
        print(f"  note: {unjudged_top} top-{a.depth} entries across the runs are unjudged; they score 0 in every column")

    dedup = {q: {} for q in qrels}                     # count each merged recipe once for the finder table
    for q, docs in qrels.items():
        for d, g in docs.items():
            dedup[q].setdefault(finders.key(q, d)[1], g)
    finds = unique_finds(dedup, finders, [RUBRIC, *runs])
    rows = leave_one_out(qrels, runs, finders)
    print_summary(finds, rows)
    write_outputs(finds, rows, a.out, len(judged), n_unknown)
    print(f"\nwrote {os.path.join(a.out, 'reusability.csv')} and {os.path.join(a.out, 'reusability.md')}")


if __name__ == "__main__":
    main()
