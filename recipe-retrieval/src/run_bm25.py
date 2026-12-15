#!/usr/bin/env python3
"""
run_bm25.py - BM25 runs as TREC run files: the baseline (contract item B5) and, with --filter,
BM25 with filtering (contract item B+2).

Scores every query's `text` against the DuckDB index from build_index.py with k1 = 0.9 and
b = 0.4 (the pilot baseline's settings). Like any keyword ranker it treats the whole query as
words: "no oven" scores "oven", and "20 minutes" scores "20" and "minutes".

Run file lines (TREC format):  qid Q0 recipe_id rank score tag
Ties are broken by recipe id in descending order, the way trec_eval breaks them.

Usage
  python src/run_bm25.py --queries queries/pilot_queries.json --out runs/bm25_pilot.txt
  python src/run_bm25.py --queries queries/pilot_queries.json --out runs/bm25_pilot.txt --compare-sheet pools/annote.csv

--compare-sheet reports, per query, how many of the index's top 10 the pilot's streaming
BM25 also put in its top 10 (from the judging sheet's `runs` column).

BM25 with filtering (--filter): the query text is parsed (query_parser.py) into a time limit
and required or excluded appliances; BM25's top --candidates (default 100) are then checked
against the recipes' stored fields (the index's `fields` table) with the grader's hard rules
(constraints.py), and only recipes with no hard violation are kept, in BM25 order. Strict
constraints can leave fewer than 10 recipes; that is reported, not padded.

  python src/run_bm25.py --queries queries/eval_queries.json --out runs/bm25_filter_eval.txt --filter --tag bm25_filter

The filter-aware planner (--planner, planner.py) chooses per query between filtering first and
ranking first, and grows the candidate set until 10 recipes pass (contract item A-):

  python src/run_bm25.py --queries queries/eval_queries.json --out runs/planner_eval.txt --planner --tag planner \
      --stats-csv stats/planner_eval.csv

Constraint-aware ranking (--rank, ranking.py) asks the planner for a pool of up to 100 recipes
that meet the hard constraints and reorders it by fit: missing query ingredients, extra
non-staple ingredients and time within 25% over the limit, fewest first (contract item A-1):

  python src/run_bm25.py --queries queries/eval_queries.json --out runs/ranked_eval.txt --rank --tag ranked \
      --stats-csv stats/ranked_eval.csv

--stats-csv works for all four systems: strategy, estimated pass rate, candidates examined,
results, removals and latency per query.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import statistics
import sys
import time

from constraints import FIELD_COLUMNS, hard_violations, violation_kind
from query_parser import parse_query


def fetch_fields(con, ids: list) -> dict:
    """{recipe id (str): stored fields} for the given ids, from the index's fields table."""
    if not ids:
        return {}
    cols = ", ".join(FIELD_COLUMNS)
    rows = con.execute(f"SELECT id, {cols} FROM fields WHERE id IN ({', '.join(str(int(i)) for i in ids)})").fetchall()
    return {str(r[0]): dict(zip(FIELD_COLUMNS, r[1:])) for r in rows}


def filter_candidates(cands: list, fields: dict, parsed: dict) -> tuple:
    """Keep candidates (in order) with no hard violation of the parsed constraints; count removals by kind."""
    kept, removed = [], {"time": 0, "require": 0, "exclude": 0, "no fields": 0}
    for rid, score in cands:
        row = fields.get(rid)
        if row is None:
            removed["no fields"] += 1
            continue
        why = hard_violations(row, parsed.get("time_limit"), None, parsed.get("require"), parsed.get("exclude"))
        if why:
            for kind in {violation_kind(w) for w in why}:
                removed[kind] += 1
            continue
        kept.append((rid, score))
    return kept, removed


def run(db: str, queries: list, depth: int, k1: float, b: float, log=print, use_filter: bool = False,
        candidates: int = 100, use_planner: bool = False, rare: float = 0.05, max_candidates: int = 2000,
        use_rank: bool = False, pool: int = 100):
    import duckdb
    import planner as PL
    import ranking as RK
    use_planner = use_planner or use_rank                  # constraint-aware ranking reranks the planner's pool
    con = duckdb.connect(db, read_only=True)
    con.execute("LOAD fts")
    if (use_filter or use_planner) and not con.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = 'fields'").fetchone()[0]:
        sys.exit(f"{db} has no fields table: rebuild it with build_index.py after build_fields.py")
    stats = PL.load_or_build_stats(con, db, log) if use_planner else None   # once, outside the timed queries
    results, latency, info = {}, {}, {}
    for q in queries:
        parsed = parse_query(q["text"])
        bm25, bm25_filtered, fields = PL.duckdb_ops(con, q["text"], parsed, k1, b,
                                                    extra_columns=RK.FIT_COLUMNS if use_rank else ())
        t0 = time.perf_counter()
        if use_rank:
            cands, i = PL.plan_and_run(parsed, stats, bm25, bm25_filtered, fields, depth=pool, rare=rare,
                                       max_candidates=max_candidates, target=pool)
            rows, fits = RK.rerank(cands, fields([r for r, _ in cands]), parsed)
            rows = rows[:depth]
            removed = i["removed"]
            i = dict(i, strategy="ranked: " + i["strategy"],
                     top10_no_problems=sum(f["problems"] == 0 for f in fits[:10]))
        elif use_planner:
            rows, i = PL.plan_and_run(parsed, stats, bm25, bm25_filtered, fields, depth=depth, rare=rare,
                                      max_candidates=max_candidates)
            removed = i["removed"]
        elif use_filter:
            cands = bm25(candidates)
            rows, removed = filter_candidates(cands, fields([r for r, _ in cands]), parsed)
            rows = rows[:depth]
            i = {"strategy": f"rank-first (top {candidates})", "est_pass_rate": None, "examined": len(cands)}
        else:
            rows = bm25(depth)
            removed = {"time": 0, "require": 0, "exclude": 0, "no fields": 0}
            i = {"strategy": "bm25", "est_pass_rate": None, "examined": len(rows)}
        latency[q["qid"]] = time.perf_counter() - t0
        results[q["qid"]] = rows
        info[q["qid"]] = {**i, "kept": len(rows), **removed, "parsed": parsed}
        i, pq = info[q["qid"]], parsed
        if use_filter or use_planner:
            cons = ", ".join(x for x in ([f"<= {pq['time_limit']} min"] if pq["time_limit"] else []) +
                             [f"needs {r}" for r in pq["require"]] + [f"no {x}" for x in pq["exclude"]]) or "none"
            est = "" if i["est_pass_rate"] is None else f", est. pass {i['est_pass_rate']:.1%}"
            log(f"  Q{q['qid']:>3}: {len(rows):>3} recipes, examined {i['examined']:>7,} ({i['strategy']}{est}) "
                f"in {latency[q['qid']] * 1000:5.0f} ms   constraints: {cons}")
        else:
            log(f"  Q{q['qid']:>3}: {len(rows):>4} recipes in {latency[q['qid']] * 1000:7.0f} ms   {q['text']}")
    con.close()
    return results, latency, info


def write_run(path: str, results: dict, tag: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        for qid, rows in results.items():
            for rank, (rid, score) in enumerate(rows, 1):
                f.write(f"{qid} Q0 {rid} {rank} {score:.6f} {tag}\n")


def pilot_top10(sheet: str) -> dict:
    """{qid: set of recipe ids} that the pilot's streaming BM25 put in its top 10 (with duplicates)."""
    from pool_annote import read_sheet          # tolerates spreadsheet title lines and separators
    out = {}
    for r in read_sheet(sheet):
        if re.search(r"bm25#\d+", r.get("runs", "")):
            ids = {r["doc_id"]} | {x for x in re.split(r"[\s,;]+", r.get("duplicate_ids", "")) if x}
            out.setdefault(r["qid"], set()).update(ids)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default="data/index/recipes.duckdb", help="index from build_index.py")
    ap.add_argument("--queries", required=True, help="queries JSON (pool_annote.py export-queries)")
    ap.add_argument("--out", required=True, help="run file to write, e.g. runs/bm25_pilot.txt")
    ap.add_argument("--depth", type=int, default=100, help="recipes per query (default 100)")
    ap.add_argument("--k1", type=float, default=0.9)
    ap.add_argument("--b", type=float, default=0.4)
    ap.add_argument("--tag", default="bm25", help="run name in the last column (default bm25)")
    ap.add_argument("--compare-sheet", default=None, help="judging sheet whose BM25 picks to compare with")
    ap.add_argument("--filter", action="store_true", help="BM25 with filtering on the parsed time and equipment constraints")
    ap.add_argument("--candidates", type=int, default=100, help="with --filter: BM25 recipes checked per query (default 100)")
    ap.add_argument("--planner", action="store_true", help="the filter-aware planner (planner.py)")
    ap.add_argument("--rare", type=float, default=0.05, help="with --planner: filter first below this estimated pass rate")
    ap.add_argument("--max-candidates", type=int, default=2000, help="with --planner: rank-first budget (default 2000)")
    ap.add_argument("--rank", action="store_true", help="constraint-aware ranking (ranking.py) of the planner's pool")
    ap.add_argument("--pool", type=int, default=100, help="with --rank: recipes meeting the constraints to rerank (default 100)")
    ap.add_argument("--stats-csv", default=None, help="write per-query strategy, candidates examined, removals and latency")
    a = ap.parse_args(argv)

    if not os.path.exists(a.db):
        sys.exit(f"{a.db} not found - run build_index.py first")
    queries = json.load(open(a.queries, encoding="utf-8"))
    if sum([a.filter, a.planner, a.rank]) > 1:
        sys.exit("choose one of --filter, --planner and --rank")
    what = ("constraint-aware ranking of the planner's pool" if a.rank else "filter-aware planner" if a.planner
            else f"BM25 top {a.candidates} filtered on parsed constraints" if a.filter else f"BM25 top {a.depth}")
    print(f"{what} (k1={a.k1}, b={a.b}) over {a.db}, {len(queries)} queries")
    results, latency, info = run(a.db, queries, a.depth, a.k1, a.b, use_filter=a.filter, candidates=a.candidates,
                                 use_planner=a.planner, rare=a.rare, max_candidates=a.max_candidates,
                                 use_rank=a.rank, pool=a.pool)
    write_run(a.out, results, a.tag)
    ms = [v * 1000 for v in latency.values()]
    print(f"wrote {a.out}; latency per query: median {statistics.median(ms):.0f} ms, max {max(ms):.0f} ms")
    ex = [i["examined"] for i in info.values()]
    print(f"candidates examined per query: median {statistics.median(ex):,.0f}, max {max(ex):,}")
    if a.filter or a.planner or a.rank:
        short = [q for q, rows in results.items() if len(rows) < 10]
        print(f"queries left with fewer than 10 recipes: {len(short)}" + (f" ({', '.join('Q' + q for q in short)})" if short else ""))
    if a.rank:
        clean = [i["top10_no_problems"] for i in info.values()]
        print(f"top-10 recipes with no soft problem (by the stored fields): {sum(clean)} of "
              f"{sum(min(i['kept'], 10) for i in info.values())}")
    if a.planner or a.rank:
        from collections import Counter
        print("strategies: " + ", ".join(f"{s} {k}" for s, k in Counter(i["strategy"] for i in info.values()).most_common()))
    if a.stats_csv:
        os.makedirs(os.path.dirname(a.stats_csv) or ".", exist_ok=True)
        with open(a.stats_csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["qid", "query", "strategy", "est_pass_rate", "candidates_examined", "results", "removed_time",
                        "removed_missing_appliance", "removed_excluded_appliance", "removed_no_fields", "latency_ms"])
            for q in queries:
                i = info[q["qid"]]
                w.writerow([q["qid"], q["text"], i["strategy"], "" if i["est_pass_rate"] is None else f"{i['est_pass_rate']:.4f}",
                            i["examined"], i["kept"], i["time"], i["require"], i["exclude"], i["no fields"],
                            round(latency[q["qid"]] * 1000)])
        print(f"wrote {a.stats_csv}")

    if a.compare_sheet:
        pilot = pilot_top10(a.compare_sheet)
        print(f"\noverlap with the pilot's streaming BM25 top 10 ({a.compare_sheet}):")
        shared = []
        for q in queries:
            top = {rid for rid, _ in results.get(q["qid"], [])[:10]}
            if q["qid"] in pilot:
                k = len(top & pilot[q["qid"]])
                shared.append(k)
                print(f"  Q{q['qid']:>3}: {k}/10")
        if shared:
            print(f"  mean {sum(shared) / len(shared):.1f}/10 - differences come from Porter stemming versus the "
                  f"pilot's plural merging")


if __name__ == "__main__":
    main()
