#!/usr/bin/env python3
"""
evaluate.py - nDCG@10 and P@10 for one or more TREC run files (contract item B6).

Metrics, with trec_eval's definitions:
  nDCG@10            gain = grade (0, 1, 2), discount log2(rank + 1), ideal ranking from all
                     judged recipes of the query
  P@10 (grade 1+)    share of the top 10 with grade 1 or 2 (divided by 10 even if fewer retrieved)
  P@10 (grade 2)     share of the top 10 with grade 2
  judged@10          share of the top 10 that has a judgment (unjudged recipes count as grade 0)

Every query in the qrels is evaluated; a query missing from a run scores 0 (trec_eval -c).
Ties in score are broken by recipe id in descending order, as trec_eval does.

Writes to --out (default stats/):
  eval_<run>.csv        per-query scores for each run
  eval_summary.csv      mean scores, one row per run
  eval_by_type.csv      mean scores per query type and run (needs --queries)
  eval_summary.md       the same tables, ready to paste into the report

Usage
  python src/evaluate.py --qrels qrels/pilot_qrels.txt qrels/pilot_topup_qrels.txt --runs runs/bm25_pilot.txt --queries queries/pilot_queries.json
  python src/evaluate.py --qrels qrels/eval_qrels.txt --runs runs/bm25_eval.txt runs/bm25_filter_eval.txt --queries queries/eval_queries.json
  add --check to compare every number with ir_measures (pip install ir-measures)
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from collections import defaultdict

K = 10
METRICS = ("nDCG@10", "P@10 (grade 1+)", "P@10 (grade 2)", "judged@10")


def read_qrels(paths) -> dict:
    """Judgments from one or more qrels files (e.g. a pool plus its top-ups), combined."""
    qrels, source = defaultdict(dict), {}
    for path in ([paths] if isinstance(paths, str) else paths):
        with open(path) as f:
            for line in f:
                parts = line.split()
                if len(parts) < 4:
                    continue
                qid, _, doc, grade = parts[:4]
                grade = int(grade)
                if doc in qrels[qid] and qrels[qid][doc] != grade and source.get((qid, doc)) != path:
                    print(f"  WARNING: Q{qid} recipe {doc} is grade {qrels[qid][doc]} in {source[(qid, doc)]} "
                          f"but {grade} in {path}; using {max(grade, qrels[qid][doc])}")
                qrels[qid][doc] = max(grade, qrels[qid].get(doc, 0))
                source.setdefault((qid, doc), path)
    return dict(qrels)


def read_run(path: str) -> dict:
    run = defaultdict(list)
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) < 5:
                continue
            run[parts[0]].append((parts[2], float(parts[4])))
    for qid, rows in run.items():
        rows.sort(key=lambda x: x[0], reverse=True)       # ties: recipe id descending (trec_eval)
        rows.sort(key=lambda x: -x[1])                     # then by score, stable
    return dict(run)


def score_query(judged: dict, ranked: list) -> dict:
    top = [doc for doc, _ in ranked[:K]]
    grades = [judged.get(doc, 0) for doc in top]
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(grades))
    ideal = sorted((g for g in judged.values() if g > 0), reverse=True)[:K]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return {"nDCG@10": dcg / idcg if idcg else 0.0,
            "P@10 (grade 1+)": sum(g >= 1 for g in grades) / K,
            "P@10 (grade 2)": sum(g >= 2 for g in grades) / K,
            "judged@10": sum(doc in judged for doc in top) / K,
            "retrieved": len(ranked)}


def evaluate(qrels: dict, run: dict) -> dict:
    return {qid: score_query(qrels[qid], run.get(qid, [])) for qid in qrels}


def query_type(t: str) -> str:
    """The four query types: "(required)" and "(excluded)" equipment queries form one group."""
    return re.sub(r"\s*\((?:required|excluded)\)\s*$", "", t or "") or "(unknown)"


def _qkey(q):
    return (0, int(q)) if str(q).isdigit() else (1, str(q))


def mean(rows: list, m: str) -> float:
    return sum(r[m] for r in rows) / len(rows) if rows else 0.0


def check_with_ir_measures(qrels_paths, run_path: str, ours: dict) -> None:
    try:
        import ir_measures
        from ir_measures import P, nDCG
    except ImportError:
        print("  --check skipped: ir_measures is not installed (pip install ir-measures)")
        return
    measures = {nDCG @ 10: "nDCG@10", P(rel=1) @ 10: "P@10 (grade 1+)", P(rel=2) @ 10: "P@10 (grade 2)"}
    worst = 0.0
    seen = set()
    combined = [ir_measures.Qrel(q, d, g) for q, docs in read_qrels(qrels_paths).items() for d, g in docs.items()]
    for m in ir_measures.iter_calc(list(measures), combined, ir_measures.read_trec_run(run_path)):
        seen.add(m.query_id)
        worst = max(worst, abs(m.value - ours[m.query_id][measures[m.measure]]))
    print(f"  ir_measures agrees to within {worst:.2e} on {len(seen)} queries"
          + ("" if worst < 1e-9 else "  <- CHECK: numbers differ"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qrels", required=True, nargs="+", help="TREC qrels files (qid 0 recipe_id grade), combined")
    ap.add_argument("--runs", required=True, nargs="+", help="one or more TREC run files")
    ap.add_argument("--queries", default=None, help="queries JSON, for query text and per-type means")
    ap.add_argument("--out", default="stats/", help="output folder (default stats/)")
    ap.add_argument("--check", action="store_true", help="compare with ir_measures if it is installed")
    a = ap.parse_args(argv)

    qrels = read_qrels(a.qrels)
    if not qrels:
        sys.exit(f"no judgments in {', '.join(a.qrels)}")
    info = {q["qid"]: q for q in json.load(open(a.queries, encoding="utf-8"))} if a.queries else {}
    os.makedirs(a.out, exist_ok=True)
    summary, by_type, md = [], [], []
    for run_path in a.runs:
        name = os.path.splitext(os.path.basename(run_path))[0]
        run = read_run(run_path)
        missing = [q for q in qrels if q not in run]
        extra = [q for q in run if q not in qrels]
        res = evaluate(qrels, run)
        qids = sorted(res, key=_qkey)
        rows = [dict(res[q], qid=q, type=info.get(q, {}).get("type", ""), query=info.get(q, {}).get("text", ""))
                for q in qids]
        with open(os.path.join(a.out, f"eval_{name}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["qid", "type", "query", *METRICS, "retrieved"])
            for r in rows:
                w.writerow([r["qid"], r["type"], r["query"], *(f"{r[m]:.4f}" for m in METRICS), r["retrieved"]])
        means = {m: mean(rows, m) for m in METRICS}
        summary.append([name, len(rows), *(f"{means[m]:.4f}" for m in METRICS)])
        print(f"\n{name}: {len(rows)} queries"
              + (f" ({len(missing)} missing from the run, scored 0)" if missing else "")
              + (f"; {len(extra)} run queries have no judgments and are ignored" if extra else ""))
        print(f"  {'qid':>4}  {'nDCG@10':>8}  {'P@10 1+':>8}  {'P@10 =2':>8}  {'judged':>7}  query")
        for r in rows:
            print(f"  {r['qid']:>4}  {r['nDCG@10']:8.3f}  {r['P@10 (grade 1+)']:8.2f}  {r['P@10 (grade 2)']:8.2f}  "
                  f"{r['judged@10']:7.0%}  {r['query'][:60]}")
        print(f"  {'mean':>4}  {means['nDCG@10']:8.3f}  {means['P@10 (grade 1+)']:8.2f}  {means['P@10 (grade 2)']:8.2f}  "
              f"{means['judged@10']:7.0%}")
        md += [f"### {name}: per query", "", "| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 |",
               "|---|---|---|---|---|---|"]
        md += [f"| {r['qid']}. {r['query']} | {r['type']} | {r['nDCG@10']:.3f} | {r['P@10 (grade 1+)']:.2f} | "
               f"{r['P@10 (grade 2)']:.2f} | {r['judged@10']:.0%} |" for r in rows]
        md += [f"| **Mean** | | **{means['nDCG@10']:.3f}** | **{means['P@10 (grade 1+)']:.2f}** | "
               f"**{means['P@10 (grade 2)']:.2f}** | {means['judged@10']:.0%} |", ""]
        if info:
            groups = defaultdict(list)
            for r in rows:
                groups[query_type(r["type"])].append(r)
            for t, g in groups.items():
                by_type.append([name, t, len(g), *(f"{mean(g, m):.4f}" for m in METRICS)])
        if a.check:
            check_with_ir_measures(a.qrels, run_path, res)

    with open(os.path.join(a.out, "eval_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "queries", *METRICS])
        w.writerows(summary)
    head = ["## Evaluation", "", f"Judgments: {', '.join(f'`{q}`' for q in a.qrels)}. Unjudged recipes count as grade 0.", "",
            "| Run | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 |", "|---|---|---|---|---|---|"]
    head += [f"| {r[0]} | {r[1]} | {float(r[2]):.3f} | {float(r[3]):.2f} | {float(r[4]):.2f} | {float(r[5]):.0%} |"
             for r in summary] + [""]
    if by_type:
        with open(os.path.join(a.out, "eval_by_type.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["run", "type", "queries", *METRICS])
            w.writerows(by_type)
        head += ["### By query type", "", "| Run | Query type | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) |",
                 "|---|---|---|---|---|---|"]
        head += [f"| {r[0]} | {r[1]} | {r[2]} | {float(r[3]):.3f} | {float(r[4]):.2f} | {float(r[5]):.2f} |"
                 for r in by_type] + [""]
    with open(os.path.join(a.out, "eval_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(head + md))
    print(f"\nwrote eval_summary.csv, eval_summary.md" + (", eval_by_type.csv" if by_type else "")
          + f" and {len(a.runs)} per-query file(s) to {a.out}")


if __name__ == "__main__":
    main()
