#!/usr/bin/env python3
"""
build_fields.py - offline fields for every recipe (contract items B3 and B4).

For each recipe in the Parquet chunks, writes one row with:
  id                      Recipe Row ID
  canonical_ingredients   canonical ingredient set from the ingredient-name column
  non_staple_ingredients  the same set without pantry staples
  n_ingredients           size of the canonical set
  stated_min_low/high     sum of the durations the directions state (low and high end of ranges)
  n_stated_times          how many durations the directions state (0 = no stated time)
  time_unverifiable       a substantial step (default of 8+ minutes) has no stated duration
  unverifiable_steps      how many such steps
  estimated_total_min     the extractor's full estimate: stated durations plus default
                          lengths for unstated steps and a per-step prep allowance
  appliances, tools       equipment found in the directions
  optional_equipment      equipment offered only as an alternative ("or a skillet")

Time and equipment come from the directions only, exactly as in the judging rubric, so
the system's filters and the relevance judgments use the same evidence. One rubric rule
depends on the query (a query ingredient named as already cooked, like "cooked rice") and
is applied at query time, not stored here.

One output file per input chunk, written in parallel. Finished chunks are skipped, so an
interrupted run can simply be restarted. Each chunk also gets a small .summary.json, and
the final summary (merged from all of them) is written to results/fields_summary.json.

Usage
  python src/build_fields.py --data data/chunks/ --out data/fields/ --workers 4
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
from collections import Counter

from canonical import canonical_set
from pool_annote import SIGNIFICANT_MIN, parse_names, staple_category
from time_euip import PARQUET_COLS, canonical_record, infer_equipment, infer_time, resolve_parquet_columns

TIME_BUCKETS = ((15, "<=15"), (30, "<=30"), (60, "<=60"), (120, "<=120"))


def recipe_fields(rec: dict) -> dict:
    """All offline fields for one recipe (record already in internal column names)."""
    canon = canonical_set(parse_names(rec.get("NER")))
    t = infer_time(rec.get("directions"), None, details=True)          # directions only
    stated = [e for e in t["events"] if e["type"] == "stated"]
    unverifiable = [e for e in t["events"] if e["type"] == "estimated" and e["minutes"] >= SIGNIFICANT_MIN]
    eq = infer_equipment(rec.get("directions"), None)                  # directions only
    return {
        "id": rec.get("id"),
        "canonical_ingredients": canon,
        "non_staple_ingredients": [c for c in canon if not staple_category(c)],
        "n_ingredients": len(canon),
        "stated_min_low": float(round(sum(e["lo"] for e in stated), 2)),
        "stated_min_high": float(round(sum(e["hi"] for e in stated), 2)),
        "n_stated_times": len(stated),
        "time_unverifiable": bool(unverifiable),
        "unverifiable_steps": len(unverifiable),
        "estimated_total_min": float(t["total_min"]),
        "appliances": list(eq["appliances"]),
        "tools": list(eq["tools"]),
        "optional_equipment": list(eq["optional"]),
    }


def _schema(pa, id_type):
    s, f, i, b, lst = pa.string(), pa.float64(), pa.int64(), pa.bool_(), pa.list_(pa.string())
    return pa.schema([
        ("id", id_type), ("canonical_ingredients", lst), ("non_staple_ingredients", lst), ("n_ingredients", i),
        ("stated_min_low", f), ("stated_min_high", f), ("n_stated_times", i), ("time_unverifiable", b),
        ("unverifiable_steps", i), ("estimated_total_min", f),
        ("appliances", lst), ("tools", lst), ("optional_equipment", lst),
    ])


def _new_counts() -> dict:
    return {"recipes": 0, "no_ingredient_names": 0, "with_stated_time": 0, "time_unverifiable": 0,
            "verifiable_time_buckets": Counter(), "appliances": Counter(), "ingredients_per_recipe": Counter()}


def _count(c: dict, row: dict) -> None:
    c["recipes"] += 1
    c["no_ingredient_names"] += row["n_ingredients"] == 0
    c["ingredients_per_recipe"][min(row["n_ingredients"], 20)] += 1
    if row["n_stated_times"]:
        c["with_stated_time"] += 1
    if row["time_unverifiable"]:
        c["time_unverifiable"] += 1
    elif row["n_stated_times"]:
        hi = row["stated_min_high"]
        c["verifiable_time_buckets"][next((lab for cap, lab in TIME_BUCKETS if hi <= cap), ">120")] += 1
    else:
        c["verifiable_time_buckets"]["no timed steps"] += 1      # e.g. salads, drinks: counts as 0 minutes
    c["appliances"].update(row["appliances"])


def process_chunk(job: tuple[str, str]) -> tuple[str, int, float]:
    """Read one chunk, compute fields for every recipe, write <out>/<same name> plus a summary."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    src, dst = job
    t0 = time.perf_counter()
    pf = pq.ParquetFile(src)
    colmap = resolve_parquet_columns(pf.schema_arrow.names, src)
    id_col = next(a for a, e in colmap.items() if e == "id")
    rows, counts = [], _new_counts()
    for batch in pf.iter_batches(batch_size=10_000, columns=list(colmap)):
        for raw in batch.to_pylist():
            row = recipe_fields(canonical_record({colmap[k]: v for k, v in raw.items()}))
            rows.append(row)
            _count(counts, row)
    table = pa.Table.from_pylist(rows, schema=_schema(pa, pf.schema_arrow.field(id_col).type))
    tmp = dst + ".tmp"
    pq.write_table(table, tmp)
    os.replace(tmp, dst)                     # atomic: an interrupted run never leaves a half-written chunk
    with open(dst + ".summary.json", "w") as f:
        json.dump(counts, f)
    return os.path.basename(src), len(rows), time.perf_counter() - t0


def _natural(s: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def merge_summaries(out_dir: str) -> dict:
    total = _new_counts()
    for path in sorted(glob.glob(os.path.join(out_dir, "*.parquet.summary.json")), key=_natural):
        c = json.load(open(path))
        for k, v in c.items():
            if isinstance(v, dict):
                total[k].update({(int(kk) if kk.lstrip("-").isdigit() else kk): vv for kk, vv in v.items()})
            else:
                total[k] += v
    return total


def report(total: dict, path: str, log=print) -> None:
    n = max(total["recipes"], 1)
    pct = lambda k: 100 * k / n
    log(f"\n{total['recipes']:,} recipes with fields")
    log(f"  no usable ingredient names : {total['no_ingredient_names']:>10,} ({pct(total['no_ingredient_names']):.1f}%)")
    log(f"  at least one stated time   : {total['with_stated_time']:>10,} ({pct(total['with_stated_time']):.1f}%)")
    log(f"  total time unverifiable    : {total['time_unverifiable']:>10,} ({pct(total['time_unverifiable']):.1f}%)")
    vb = total["verifiable_time_buckets"]
    log(f"  no timed steps (0 minutes) : {vb.get('no timed steps', 0):>10,} ({pct(vb.get('no timed steps', 0)):.1f}%)")
    log("  verifiable stated time     : " + ", ".join(
        f"{lab} min {vb.get(lab, 0):,}" for lab in [b for _, b in TIME_BUCKETS] + [">120"]))
    log("  most common appliances     : " + ", ".join(
        f"{a} {k:,} ({pct(k):.1f}%)" for a, k in total["appliances"].most_common(10)))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    out = {k: (dict(v) if isinstance(v, Counter) else v) for k, v in total.items()}
    out["ingredients_per_recipe"] = {str(k): v for k, v in sorted(total["ingredients_per_recipe"].items())}
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    log(f"summary written to {path}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data/chunks/", help="folder or glob of Parquet chunks (default data/chunks/)")
    ap.add_argument("--out", default="data/fields/", help="output folder (default data/fields/)")
    ap.add_argument("--workers", type=int, default=1, help="chunks processed in parallel (default 1)")
    ap.add_argument("--summary", default="results/fields_summary.json", help="where to write the merged summary")
    a = ap.parse_args(argv)

    pattern = os.path.join(a.data, "*.parquet") if os.path.isdir(a.data) else a.data
    files = sorted(glob.glob(pattern), key=_natural)
    if not files:
        sys.exit(f"no Parquet files match {pattern}")
    if any(os.path.abspath(os.path.dirname(f)) == os.path.abspath(a.out) for f in files):
        sys.exit("--out must be a different folder from the input chunks")
    os.makedirs(a.out, exist_ok=True)
    jobs = [(f, os.path.join(a.out, os.path.basename(f))) for f in files]
    todo = [j for j in jobs if not os.path.exists(j[1])]
    print(f"{len(files)} chunks: {len(files) - len(todo)} already done, {len(todo)} to process with {a.workers} worker(s)")

    t0, done = time.perf_counter(), 0
    if a.workers <= 1:
        results, pool = map(process_chunk, todo), None
    else:
        from multiprocessing import Pool
        pool = Pool(a.workers)
        results = pool.imap_unordered(process_chunk, todo)
    try:
        for name, n, secs in results:
            done += n
            print(f"  {name}: {n:,} recipes in {secs:.0f}s")
    finally:
        if pool:
            pool.close()
            pool.join()
    print(f"processed {done:,} recipes in {time.perf_counter() - t0:.0f}s -> {a.out}")

    total = merge_summaries(a.out)
    expected = len(files)
    have = len(glob.glob(os.path.join(a.out, "*.parquet.summary.json")))
    if have != expected:
        print(f"WARNING: summaries for {have} of {expected} chunks; rerun to finish the rest")
    report(total, a.summary)


if __name__ == "__main__":
    main()
