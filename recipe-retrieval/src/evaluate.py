#!/usr/bin/env python3
"""
evaluate.py - nDCG@10 and P@10 for one or more TREC run files (contract item B6).

Metrics, with trec_eval's definitions:
  nDCG@10            gain = grade (0, 1, 2), discount log2(rank + 1), ideal ranking from all
                     judged recipes of the query
  P@10 (grade 1+)    share of the top 10 with grade 1 or 2 (divided by 10 even if fewer retrieved)
  P@10 (grade 2)     share of the top 10 with grade 2
  judged@10          share of the recipes returned in the top 10 that have a judgment (unjudged
                     recipes count as grade 0); a run returning fewer than 10 is not penalised
                     here, only in P@10, which always divides by 10 as trec_eval does
  results            how many recipes the run returned (queries with fewer than 10 are counted)
  violations@10      with --fields: share of the top 10 breaking a hard time or equipment
                     constraint (constraints.py, the grader's rules on the stored fields)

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
            "judged@10": sum(doc in judged for doc in top) / len(top) if top else 1.0,   # of the recipes returned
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


def load_fields(path: str, ids: set) -> dict:
    """{recipe id: stored time and equipment fields} for the given ids, from the index (.duckdb) or data/fields/."""
    from constraints import FIELD_COLUMNS
    ids = {i for i in ids if str(i).isdigit()}
    if not ids:
        return {}
    if path.endswith(".duckdb"):
        import duckdb
        con = duckdb.connect(path, read_only=True)
        rows = con.execute(f"SELECT id, {', '.join(FIELD_COLUMNS)} FROM fields WHERE id IN ({', '.join(sorted(ids))})").fetchall()
        con.close()
        return {str(r[0]): dict(zip(FIELD_COLUMNS, r[1:])) for r in rows}
    import glob
    import pyarrow.parquet as pq
    out = {}
    for f in sorted(glob.glob(os.path.join(path, "*.parquet"))):
        for batch in pq.ParquetFile(f).iter_batches(batch_size=200_000, columns=["id", *FIELD_COLUMNS]):
            for r in batch.to_pylist():
                if str(r["id"]) in ids:
                    out[str(r["id"])] = r
        if len(out) == len(ids):
            break
    return out


def violations_at_10(ranked: list, q: dict, fields: dict):
    """Share of the top 10 that breaks a hard time or equipment constraint (None if the query has none)."""
    from constraints import hard_violations
    if not (q.get("time_limit") or q.get("require") or q.get("exclude")):
        return None
    checked = [doc for doc, _ in ranked[:K] if doc in fields]
    if not checked:
        return None
    bad = sum(bool(hard_violations(fields[d], q.get("time_limit"), q.get("time_hard_max"), q.get("require"),
                                   q.get("exclude"))) for d in checked)
    return bad / len(checked)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qrels", required=True, nargs="+", help="TREC qrels files (qid 0 recipe_id grade), combined")
    ap.add_argument("--runs", required=True, nargs="+", help="one or more TREC run files")
    ap.add_argument("--queries", default=None, help="queries JSON, for query text, per-type means and constraints")
    ap.add_argument("--fields", default=None, help="data/index/recipes.duckdb or data/fields/: also report constraint "
                                                   "violations in the top 10 (needs --queries)")
    ap.add_argument("--out", default="stats/", help="output folder (default stats/)")
    ap.add_argument("--check", action="store_true", help="compare with ir_measures if it is installed")
    a = ap.parse_args(argv)

    qrels = read_qrels(a.qrels)
    if not qrels:
        sys.exit(f"no judgments in {', '.join(a.qrels)}")
    if a.fields and not a.queries:
        sys.exit("--fields needs --queries: the constraints come from the queries file")
    info = {q["qid"]: q for q in json.load(open(a.queries, encoding="utf-8"))} if a.queries else {}
    runs = {os.path.splitext(os.path.basename(p))[0]: (p, read_run(p)) for p in a.runs}
    fields = {}
    if a.fields:
        need = {doc for _, run in runs.values() for rows in run.values() for doc, _ in rows[:K]}
        fields = load_fields(a.fields, need)
        print(f"constraint check: fields found for {len(fields):,} of {len(need):,} top-10 recipes")
    os.makedirs(a.out, exist_ok=True)
    V = "violations@10"
    summary, by_type, md = [], [], []
    for name, (run_path, run) in runs.items():
        missing = [q for q in qrels if q not in run]
        extra = [q for q in run if q not in qrels]
        res = evaluate(qrels, run)
        qids = sorted(res, key=_qkey)
        rows = []
        for q in qids:
            r = dict(res[q], qid=q, type=info.get(q, {}).get("type", ""), query=info.get(q, {}).get("text", ""))
            r[V] = violations_at_10(run.get(q, []), info[q], fields) if a.fields and q in info else None
            rows.append(r)
        with open(os.path.join(a.out, f"eval_{name}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["qid", "type", "query", *METRICS, "retrieved", V])
            for r in rows:
                w.writerow([r["qid"], r["type"], r["query"], *(f"{r[m]:.4f}" for m in METRICS), r["retrieved"],
                            "" if r[V] is None else f"{r[V]:.4f}"])
        means = {m: mean(rows, m) for m in METRICS}
        short = sum(r["retrieved"] < K for r in rows)
        vrows = [r for r in rows if r[V] is not None]
        vmean = sum(r[V] for r in vrows) / len(vrows) if vrows else None
        summary.append([name, len(rows), *(f"{means[m]:.4f}" for m in METRICS), short,
                        "" if vmean is None else f"{vmean:.4f}"])
        print(f"\n{name}: {len(rows)} queries"
              + (f" ({len(missing)} missing from the run, scored 0)" if missing else "")
              + (f"; {len(extra)} run queries have no judgments and are ignored" if extra else ""))
        print(f"  {'qid':>4}  {'nDCG@10':>8}  {'P@10 1+':>8}  {'P@10 =2':>8}  {'judged':>7}  {'results':>7}"
              + (f"  {'viol@10':>7}" if a.fields else "") + "  query")
        for r in rows:
            vtxt = ("        -" if r[V] is None else f"  {r[V]:7.0%}") if a.fields else ""
            print(f"  {r['qid']:>4}  {r['nDCG@10']:8.3f}  {r['P@10 (grade 1+)']:8.2f}  {r['P@10 (grade 2)']:8.2f}  "
                  f"{r['judged@10']:7.0%}  {min(r['retrieved'], 999):>7}{vtxt}  {r['query'][:55]}")
        print(f"  {'mean':>4}  {means['nDCG@10']:8.3f}  {means['P@10 (grade 1+)']:8.2f}  {means['P@10 (grade 2)']:8.2f}  "
              f"{means['judged@10']:7.0%}")
        print(f"  queries with fewer than 10 results: {short}"
              + (f"; violations@10 over the {len(vrows)} constrained queries: {vmean:.0%}" if vmean is not None else ""))
        vcol = a.fields is not None
        md += [f"### {name}: per query", "",
               "| Query | Type | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 | Results |" + (" Violations@10 |" if vcol else ""),
               "|---|---|---|---|---|---|---|" + ("---|" if vcol else "")]
        md += [f"| {r['qid']}. {r['query']} | {r['type']} | {r['nDCG@10']:.3f} | {r['P@10 (grade 1+)']:.2f} | "
               f"{r['P@10 (grade 2)']:.2f} | {r['judged@10']:.0%} | {r['retrieved']} |"
               + ((" - |" if r[V] is None else f" {r[V]:.0%} |") if vcol else "") for r in rows]
        md += [f"| **Mean** | | **{means['nDCG@10']:.3f}** | **{means['P@10 (grade 1+)']:.2f}** | "
               f"**{means['P@10 (grade 2)']:.2f}** | {means['judged@10']:.0%} | |"
               + ((f" **{vmean:.0%}** |" if vmean is not None else " |") if vcol else ""), ""]
        if info:
            groups = defaultdict(list)
            for r in rows:
                groups[query_type(r["type"])].append(r)
            for t, g in groups.items():
                gv = [r[V] for r in g if r[V] is not None]
                by_type.append([name, t, len(g), *(f"{mean(g, m):.4f}" for m in METRICS),
                                sum(r["retrieved"] < K for r in g), "" if not gv else f"{sum(gv) / len(gv):.4f}"])
        if a.check:
            check_with_ir_measures(a.qrels, run_path, res)

    extra_cols = ["queries with < 10 results", "violations@10 (constrained queries)"]
    with open(os.path.join(a.out, "eval_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "queries", *METRICS, *extra_cols])
        w.writerows(summary)
    fmt_v = lambda s: f"{float(s):.0%}" if s != "" else "-"
    head = ["## Evaluation", "", f"Judgments: {', '.join(f'`{q}`' for q in a.qrels)}. Unjudged recipes count as grade 0."
            + (" Violations@10: share of the top 10 that breaks a hard time or equipment constraint of the query, "
               "checked on the stored fields with the grader's rules; averaged over queries that have such constraints."
               if a.fields else ""), "",
            "| Run | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Judged@10 | Queries < 10 results |"
            + (" Violations@10 |" if a.fields else ""), "|---|---|---|---|---|---|---|" + ("---|" if a.fields else "")]
    head += [f"| {r[0]} | {r[1]} | {float(r[2]):.3f} | {float(r[3]):.2f} | {float(r[4]):.2f} | {float(r[5]):.0%} | {r[6]} |"
             + (f" {fmt_v(r[7])} |" if a.fields else "") for r in summary] + [""]
    if by_type:
        with open(os.path.join(a.out, "eval_by_type.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["run", "type", "queries", *METRICS, *extra_cols])
            w.writerows(by_type)
        head += ["### By query type", "",
                 "| Run | Query type | Queries | nDCG@10 | P@10 (grade 1+) | P@10 (grade 2) | Queries < 10 results |"
                 + (" Violations@10 |" if a.fields else ""), "|---|---|---|---|---|---|---|" + ("---|" if a.fields else "")]
        head += [f"| {r[0]} | {r[1]} | {r[2]} | {float(r[3]):.3f} | {float(r[4]):.2f} | {float(r[5]):.2f} | {r[7]} |"
                 + (f" {fmt_v(r[8])} |" if a.fields else "") for r in by_type] + [""]
    with open(os.path.join(a.out, "eval_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(head + md))
    print(f"\nwrote eval_summary.csv, eval_summary.md" + (", eval_by_type.csv" if by_type else "")
          + f" and {len(a.runs)} per-query file(s) to {a.out}")


if __name__ == "__main__":
    main()
