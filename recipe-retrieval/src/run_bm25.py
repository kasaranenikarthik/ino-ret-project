#!/usr/bin/env python3
"""
run_bm25.py - BM25 baseline run (contract item B5): top recipes per query as a TREC run file.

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
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time


def run(db: str, queries: list, depth: int, k1: float, b: float, log=print):
    import duckdb
    con = duckdb.connect(db, read_only=True)
    con.execute("LOAD fts")
    # the query text goes in as a quoted literal: some DuckDB versions don't bind parameters inside the FTS macro
    sql = """
        SELECT id, score FROM (
            SELECT id, fts_main_recipes.match_bm25(id, '{text}', k := {k1}, b := {b}) AS score FROM recipes
        ) WHERE score IS NOT NULL
        ORDER BY score DESC, CAST(id AS VARCHAR) DESC
        LIMIT {depth}"""
    results, latency = {}, {}
    for q in queries:
        t0 = time.perf_counter()
        rows = con.execute(sql.format(text=q["text"].replace("'", "''"), k1=float(k1), b=float(b),
                                      depth=int(depth))).fetchall()
        latency[q["qid"]] = time.perf_counter() - t0
        results[q["qid"]] = [(str(rid), float(score)) for rid, score in rows]
        log(f"  Q{q['qid']:>3}: {len(rows):>4} recipes in {latency[q['qid']] * 1000:7.0f} ms   {q['text']}")
    con.close()
    return results, latency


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
    a = ap.parse_args(argv)

    if not os.path.exists(a.db):
        sys.exit(f"{a.db} not found - run build_index.py first")
    queries = json.load(open(a.queries, encoding="utf-8"))
    print(f"BM25 (k1={a.k1}, b={a.b}) over {a.db}, {len(queries)} queries, top {a.depth}")
    results, latency = run(a.db, queries, a.depth, a.k1, a.b)
    write_run(a.out, results, a.tag)
    ms = [v * 1000 for v in latency.values()]
    print(f"wrote {a.out}; latency per query: median {statistics.median(ms):.0f} ms, max {max(ms):.0f} ms")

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
