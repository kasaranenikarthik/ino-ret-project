#!/usr/bin/env python3
"""
scaling.py - scaling check (contract item A-3): indexing time and query latency on 10%, 50%
and 100% of the corpus.

For each fraction, an index is built over the first part of the corpus (recipes in id order)
with build_index.py, recording build time, file size and distinct terms; then each system
answers the queries on that index, once to warm up and once timed, and the median, 95th
percentile and maximum latency per query are recorded. The full-corpus index you already have
is reused for 100% (its build time is the one recorded when it was built) unless
--rebuild-full is given. Smaller indexes are deleted afterwards unless --keep is given.

Writes stats/scaling.csv (one row per fraction and system) and stats/scaling.md.

Usage
  python src/scaling.py --queries queries/eval_queries.json
  python src/scaling.py --queries queries/eval_queries.json --fractions 0.1 0.5 1.0 --systems bm25 planner
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import statistics
import sys
import time

SYSTEMS = {"bm25": {}, "filter": {"use_filter": True}, "planner": {"use_planner": True}, "ranked": {"use_rank": True}}
NAMES = {"bm25": "BM25", "filter": "BM25 with filtering", "planner": "Filter-aware planner", "ranked": "Constraint-aware ranking"}


def corpus_size(chunks: str) -> int:
    import duckdb
    pattern = os.path.join(chunks, "*.parquet") if os.path.isdir(chunks) else chunks
    return duckdb.connect().execute(f"SELECT count(*) FROM read_parquet('{pattern}')").fetchone()[0]


def index_info(db: str) -> dict:
    import duckdb
    con = duckdb.connect(db, read_only=True)
    info = dict(con.execute("SELECT key, value FROM index_info").fetchall())
    con.close()
    return info


def build_index(chunks, fields, db, limit, log):
    from build_index import build
    t0 = time.perf_counter()
    build(chunks, fields, db, limit, log=log)
    return time.perf_counter() - t0


def time_queries(db, queries, system, log):
    from run_bm25 import run
    quiet = lambda *a, **k: None
    run(db, queries, 100, 0.9, 0.4, log=quiet, **SYSTEMS[system])            # warm-up
    _, latency, _ = run(db, queries, 100, 0.9, 0.4, log=quiet, **SYSTEMS[system])
    ms = sorted(v * 1000 for v in latency.values())
    p95 = statistics.quantiles(ms, n=20)[-1] if len(ms) >= 2 else ms[0]
    return {"median_ms": statistics.median(ms), "p95_ms": p95, "max_ms": ms[-1]}


def remove_index(db):
    for f in glob.glob(db + "*"):
        os.remove(f)


def measure(fractions, systems, queries, chunks, fields, full_db, out_dir, rebuild_full=False, keep=False, log=print):
    n_total = corpus_size(chunks)
    rows = []
    for frac in fractions:
        limit = None if frac >= 1 else max(1, round(n_total * frac))
        reuse = frac >= 1 and not rebuild_full and os.path.exists(full_db)
        db = full_db if reuse else os.path.join(out_dir, f"recipes_{round(frac * 100)}pct.duckdb")
        if reuse:
            log(f"{frac:.0%}: reusing {full_db}")
        else:
            os.makedirs(out_dir, exist_ok=True)
            log(f"{frac:.0%}: building an index over {limit or n_total:,} recipes ...")
            build_index(chunks, fields, db, limit, log=lambda *a, **k: None)
        info = index_info(db)
        base = {"fraction": frac, "recipes": int(info["recipes"]), "build_seconds": float(info["build_seconds"]),
                "size_gb": round(os.path.getsize(db) / 1e9, 3), "distinct_terms": int(info["distinct_terms"])}
        log(f"     {base['recipes']:,} recipes, built in {base['build_seconds']:.0f}s, {base['size_gb']:.2f} GB, "
            f"{base['distinct_terms']:,} terms")
        for system in systems:
            t = time_queries(db, queries, system, log)
            rows.append({**base, "system": system, **{k: round(v, 1) for k, v in t.items()}})
            log(f"     {NAMES[system]:<26} median {t['median_ms']:6.0f} ms, 95th pct {t['p95_ms']:6.0f} ms, max {t['max_ms']:6.0f} ms")
        if not reuse and not keep:
            remove_index(db)
    return rows


def write_outputs(rows, csv_path, md_path):
    os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    fracs = sorted({r["fraction"] for r in rows})
    systems = list(dict.fromkeys(r["system"] for r in rows))
    first = {fr: next(r for r in rows if r["fraction"] == fr) for fr in fracs}
    lines = ["## Scaling check", "",
             "Indexes over the first 10%, 50% and 100% of the corpus (recipes in id order); latency per query over "
             "the evaluation queries, after a warm-up run.", "",
             "| Corpus | Recipes | Build time | Index size | Distinct terms |", "|---|---|---|---|---|"]
    lines += [f"| {fr:.0%} | {first[fr]['recipes']:,} | {first[fr]['build_seconds']:.0f} s | {first[fr]['size_gb']:.2f} GB | "
              f"{first[fr]['distinct_terms']:,} |" for fr in fracs]
    lines += ["", "| System | " + " | ".join(f"Median at {fr:.0%}" for fr in fracs) + " | 95th pct at 100% |",
              "|---|" + "---|" * (len(fracs) + 1)]
    for s in systems:
        cells = [next((f"{r['median_ms']:.0f} ms" for r in rows if r["system"] == s and r["fraction"] == fr), "-") for fr in fracs]
        p95 = next((f"{r['p95_ms']:.0f} ms" for r in rows if r["system"] == s and r["fraction"] == fracs[-1]), "-")
        lines.append(f"| {NAMES.get(s, s)} | " + " | ".join(cells) + f" | {p95} |")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--queries", required=True, help="queries JSON")
    ap.add_argument("--chunks", default="data/chunks/")
    ap.add_argument("--fields", default="data/fields/")
    ap.add_argument("--full-db", default="data/index/recipes.duckdb", help="the full-corpus index, reused for 100%%")
    ap.add_argument("--fractions", type=float, nargs="+", default=[0.1, 0.5, 1.0])
    ap.add_argument("--systems", nargs="+", choices=list(SYSTEMS), default=list(SYSTEMS))
    ap.add_argument("--work-dir", default="data/index/scaling/", help="where the smaller indexes are built")
    ap.add_argument("--rebuild-full", action="store_true", help="rebuild the 100%% index too, to time it now")
    ap.add_argument("--keep", action="store_true", help="keep the smaller indexes")
    ap.add_argument("--csv", default="stats/scaling.csv")
    ap.add_argument("--md", default="stats/scaling.md")
    a = ap.parse_args(argv)
    queries = json.load(open(a.queries, encoding="utf-8"))
    t0 = time.perf_counter()
    rows = measure(sorted(a.fractions), a.systems, queries, a.chunks, a.fields, a.full_db, a.work_dir,
                   rebuild_full=a.rebuild_full, keep=a.keep)
    write_outputs(rows, a.csv, a.md)
    print(f"\nwrote {a.csv} and {a.md} ({time.perf_counter() - t0:.0f}s in total)")


if __name__ == "__main__":
    main()
