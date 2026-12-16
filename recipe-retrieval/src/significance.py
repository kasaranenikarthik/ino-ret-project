#!/usr/bin/env python3
"""
significance.py - which differences between the systems are real? Paired tests on per-query scores.

Every system is scored on the same 28 queries, so each comparison is paired by query. For
every pair of runs and each metric (nDCG@10, P@10 grade 1+, P@10 grade 2):

  difference      mean of (second run - first run) over the queries
  95% CI          bootstrap over queries (10,000 resamples), percentile interval
  wins/ties/losses  queries where the second run scores higher / the same / lower
  p               two-sided paired randomization test: each query's difference keeps its size
                  but gets a random sign, and p is the share of sign patterns whose mean is at
                  least as far from 0 as the observed one (Smucker, Allan and Carterette, 2007).
                  With 16 queries or fewer every pattern is enumerated (exact); otherwise
                  --trials random patterns are drawn.
  p (Holm)        Holm-Bonferroni correction over the pairs of one metric, so that testing six
                  pairs does not inflate the chance of a false "significant"

Per query type (7 queries each) the consecutive systems in --runs order are compared with the
exact test over all 2^7 = 128 sign patterns. With 7 queries the smallest possible two-sided p
is 2/128 = 0.016, so only a difference that goes the same way on all 7 queries can reach 0.05.

Writes to --out (default stats/):
  significance.csv   one row per comparison (overall pairs, then per-type consecutive pairs)
  significance.md    the same as tables, ready for the report

Usage
  python src/significance.py \\
      --qrels qrels/eval_qrels.txt qrels/eval_topup_qrels.txt qrels/eval_topup_filter_qrels.txt \\
              qrels/eval_topup_planner_qrels.txt qrels/eval_topup_ranked_qrels.txt \\
      --runs runs/bm25_eval.txt runs/bm25_filter_eval.txt runs/planner_eval.txt runs/ranked_eval.txt \\
      --queries queries/eval_queries.json
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import os
import random
from collections import defaultdict

from evaluate import evaluate, query_type, read_qrels, read_run, _qkey

METRICS = ("nDCG@10", "P@10 (grade 1+)", "P@10 (grade 2)")
ALPHA = 0.05
EXACT_UP_TO = 16          # enumerate all 2^n sign patterns up to this many queries


# ----------------------------------------------------------------------------- the tests

def randomization_p(diffs: list, trials: int, rng: random.Random) -> float:
    """Two-sided paired randomization (sign-flip) test of mean(diffs) = 0."""
    n = len(diffs)
    if n == 0:
        return 1.0
    observed = abs(sum(diffs))
    tolerance = 1e-12 * max(1.0, observed)          # floating-point ties count as "as extreme"

    def flipped_sum(bits: int) -> float:
        return sum(-d if bits >> i & 1 else d for i, d in enumerate(diffs))

    if n <= EXACT_UP_TO:
        patterns = 1 << n
        extreme = sum(abs(flipped_sum(bits)) >= observed - tolerance for bits in range(patterns))
        return extreme / patterns
    # Monte Carlo: the observed pattern is counted as one of the draws (Phipson and Smyth, 2010),
    # so p is never 0
    extreme = sum(abs(flipped_sum(rng.getrandbits(n))) >= observed - tolerance for _ in range(trials))
    return (extreme + 1) / (trials + 1)


def bootstrap_ci(diffs: list, resamples: int, rng: random.Random, level: float = 0.95) -> tuple:
    """Percentile bootstrap interval for mean(diffs), resampling queries."""
    n = len(diffs)
    means = sorted(sum(rng.choice(diffs) for _ in range(n)) / n for _ in range(resamples))
    lo = means[int((1 - level) / 2 * resamples)]
    hi = means[min(resamples - 1, int((1 + level) / 2 * resamples))]
    return lo, hi


def holm(pvalues: list) -> list:
    """Holm-Bonferroni adjusted p-values, in the input order."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adjusted, running_max = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        running_max = max(running_max, (m - rank) * pvalues[i])
        adjusted[i] = min(1.0, running_max)
    return adjusted


# ----------------------------------------------------------------------------- comparisons

def compare(scores: dict, a: str, b: str, qids: list, metric: str, trials: int, resamples: int,
            rng: random.Random) -> dict:
    """Run b against run a on the given queries for one metric."""
    diffs = [scores[b][q][metric] - scores[a][q][metric] for q in qids]
    n = len(diffs)
    lo, hi = bootstrap_ci(diffs, resamples, rng) if n > EXACT_UP_TO else (None, None)
    return {
        "metric": metric, "first": a, "second": b, "queries": n,
        "mean_first": sum(scores[a][q][metric] for q in qids) / n,
        "mean_second": sum(scores[b][q][metric] for q in qids) / n,
        "difference": sum(diffs) / n, "ci_low": lo, "ci_high": hi,
        "wins": sum(d > 1e-12 for d in diffs), "ties": sum(abs(d) <= 1e-12 for d in diffs),
        "losses": sum(d < -1e-12 for d in diffs),
        "p": randomization_p(diffs, trials, rng),
        "test": "exact" if n <= EXACT_UP_TO else f"{trials:,} random sign patterns",
    }


def run_all(scores: dict, names: list, types: dict, trials: int, resamples: int, seed: int) -> tuple:
    rng = random.Random(seed)
    qids = sorted(next(iter(scores.values())), key=_qkey)
    overall = []
    for metric in METRICS:
        rows = [compare(scores, a, b, qids, metric, trials, resamples, rng)
                for a, b in itertools.combinations(names, 2)]
        for row, p in zip(rows, holm([r["p"] for r in rows])):
            row["p_holm"] = p
        overall += rows
    per_type = []
    by_type = defaultdict(list)
    for q in qids:
        if q in types:
            by_type[query_type(types[q])].append(q)
    for t, tq in by_type.items():                  # types in query-id order: ingredients only first
        for a, b in zip(names, names[1:]):
            row = compare(scores, a, b, tq, "nDCG@10", trials, resamples, rng)
            row["type"] = t
            per_type.append(row)
    return overall, per_type


# ----------------------------------------------------------------------------- output

def _fmt_p(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def write_outputs(overall: list, per_type: list, out: str, labels: dict) -> None:
    os.makedirs(out, exist_ok=True)
    cols = ["scope", "metric", "first", "second", "queries", "mean_first", "mean_second", "difference",
            "ci_low", "ci_high", "wins", "ties", "losses", "p", "p_holm", "test"]
    with open(os.path.join(out, "significance.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in overall + per_type:
            scope = r.get("type", "all queries")
            w.writerow([scope] + [("" if r.get(c) is None else f"{r[c]:.4f}" if isinstance(r.get(c), float)
                                   else r.get(c, "")) for c in cols[1:]])

    def name(run):
        return labels.get(run, run)

    md = ["## Significance of the differences between systems", "",
          f"Paired two-sided randomization tests over the {overall[0]['queries']} evaluation queries; "
          "difference = second system minus first; 95% bootstrap confidence interval over queries; "
          "wins / ties / losses count queries. p (Holm) corrects for the number of pairs per metric. "
          f"Significant means p (Holm) < {ALPHA}.", ""]
    for metric in METRICS:
        md += [f"### {metric}", "",
               "| First | Second | Means | Difference | 95% CI | Wins / ties / losses | p | p (Holm) | Significant |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in (r for r in overall if r["metric"] == metric):
            md.append(f"| {name(r['first'])} | {name(r['second'])} | {r['mean_first']:.3f} → {r['mean_second']:.3f} | "
                      f"{r['difference']:+.3f} | [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | "
                      f"{r['wins']} / {r['ties']} / {r['losses']} | {_fmt_p(r['p'])} | {_fmt_p(r['p_holm'])} | "
                      f"{'yes' if r['p_holm'] < ALPHA else 'no'} |")
        md.append("")
    md += ["### nDCG@10 by query type, each system against the one before it", "",
           "Exact test over all 128 sign patterns of 7 queries (smallest possible p: 0.016). Not corrected "
           "for the number of tests; read it as a guide to where each gain comes from.", "",
           "| Query type | First | Second | Means | Difference | Wins / ties / losses | p |",
           "|---|---|---|---|---|---|---|"]
    for r in per_type:
        md.append(f"| {r['type']} | {name(r['first'])} | {name(r['second'])} | {r['mean_first']:.3f} → "
                  f"{r['mean_second']:.3f} | {r['difference']:+.3f} | {r['wins']} / {r['ties']} / {r['losses']} | "
                  f"{_fmt_p(r['p'])} |")
    with open(os.path.join(out, "significance.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


def print_summary(overall: list, labels: dict) -> None:
    print(f"\n{'nDCG@10':<52}{'diff':>8}  {'95% CI':>17}  {'W/T/L':>8}  {'p':>7}  {'p Holm':>7}")
    for r in (r for r in overall if r["metric"] == "nDCG@10"):
        pair = f"{labels.get(r['first'], r['first'])} -> {labels.get(r['second'], r['second'])}"
        print(f"{pair:<52}{r['difference']:+8.3f}  [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]  "
              f"{r['wins']:>2}/{r['ties']}/{r['losses']:<2}  {_fmt_p(r['p']):>7}  {_fmt_p(r['p_holm']):>7}"
              f"{'  *' if r['p_holm'] < ALPHA else ''}")
    print(f"(* significant: p (Holm) < {ALPHA})")


# ----------------------------------------------------------------------------- main

RUN_LABELS = {"bm25_eval": "BM25", "bm25_filter_eval": "BM25 with filtering",
              "planner_eval": "Filter-aware planner", "ranked_eval": "Constraint-aware ranking"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qrels", required=True, nargs="+", help="qrels files (the pool plus every top-up)")
    ap.add_argument("--runs", required=True, nargs="+", help="TREC run files, in the order the systems were built")
    ap.add_argument("--queries", default=None, help="queries JSON, for the per-type comparisons")
    ap.add_argument("--trials", type=int, default=100_000, help="random sign patterns per test (default 100,000)")
    ap.add_argument("--resamples", type=int, default=10_000, help="bootstrap resamples (default 10,000)")
    ap.add_argument("--seed", type=int, default=6200, help="random seed, so reruns give the same p-values")
    ap.add_argument("--out", default="stats/", help="output folder (default stats/)")
    a = ap.parse_args(argv)

    qrels = read_qrels(a.qrels)
    names = [os.path.splitext(os.path.basename(p))[0] for p in a.runs]
    if len(set(names)) != len(names):
        raise SystemExit(f"two runs share a file name: {names}")
    scores = {n: evaluate(qrels, read_run(p)) for n, p in zip(names, a.runs)}
    types = {}
    if a.queries:
        with open(a.queries, encoding="utf-8") as f:
            types = {str(q["qid"]): q.get("type", "") for q in json.load(f)}
    print(f"{len(qrels)} queries, {sum(len(d) for d in qrels.values())} judgments, {len(names)} runs; "
          f"{a.trials:,} sign patterns per test")
    overall, per_type = run_all(scores, names, types, a.trials, a.resamples, a.seed)
    print_summary(overall, RUN_LABELS)
    write_outputs(overall, per_type, a.out, RUN_LABELS)
    print(f"\nwrote {os.path.join(a.out, 'significance.csv')} and {os.path.join(a.out, 'significance.md')}")


if __name__ == "__main__":
    main()
