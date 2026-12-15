"""
planner.py - filter-aware query planner (contract item A-1).

For each query the planner picks the cheaper way to get 10 recipes that meet the parsed
constraints, using statistics about how many recipes pass each constraint:

  no constraints     plain BM25: nothing to plan
  rare constraints   FILTER FIRST: select the recipes that pass from the fields table, then rank
                     only those with BM25. Complete, and cheap when few recipes pass.
                     (estimated pass rate below --rare, default 5% of recipes)
  common ones        RANK FIRST: check BM25's ranking in batches of 100 until 10 recipes pass,
                     up to --max-candidates (default 2,000). If that budget runs out first,
                     fall back to filter first.

Pass rates come from corpus statistics computed once from the fields table and cached next to
the index (<db>.planner_stats.json): how many recipes use (or offer) each appliance, and the
distribution of stated minutes. Constraints are assumed independent when combined.

Rank first catches what corpus statistics miss: "no oven" passes about half of all recipes
but only a few of BM25's top 100, because the query word "oven" pulls oven recipes up.

The decision logic (plan_and_run) takes the database operations as functions, so it can be
tested without a database; the SQL helpers below supply them for DuckDB.
"""
from __future__ import annotations

import json
import os
import time

from constraints import FIELD_COLUMNS, hard_violations, violation_kind

RARE = 0.05
BATCH = 100
MAX_CANDIDATES = 2000
TARGET = 10


# ------------------------------------------------------------------ statistics
def build_stats(con) -> dict:
    """Corpus statistics from the fields table: recipes, appliance counts, stated-minute histogram."""
    n = con.execute("SELECT count(*) FROM fields").fetchone()[0]
    uses = dict(con.execute(
        "SELECT a, count(*) FROM (SELECT unnest(list_distinct(list_concat(appliances, tools))) AS a FROM fields) "
        "GROUP BY a").fetchall())
    offered = dict(con.execute(
        "SELECT a, count(*) FROM (SELECT unnest(list_distinct(list_concat(list_concat(appliances, tools), "
        "optional_equipment))) AS a FROM fields) GROUP BY a").fetchall())
    hist = con.execute("SELECT ceil(stated_min_high * 4) / 4 AS m, count(*) FROM fields GROUP BY m").fetchall()
    return {"recipes": int(n), "uses": {k: int(v) for k, v in uses.items()},
            "used_or_offered": {k: int(v) for k, v in offered.items()},
            "stated_minutes": {f"{float(m):g}": int(c) for m, c in hist if m is not None}}


def load_or_build_stats(con, db_path: str, log=print) -> dict:
    path = db_path + ".planner_stats.json"
    if os.path.exists(path):
        return json.load(open(path))
    t0 = time.perf_counter()
    stats = build_stats(con)
    try:
        with open(path, "w") as f:
            json.dump(stats, f)
        log(f"planner statistics computed in {time.perf_counter() - t0:.1f}s and cached in {path}")
    except OSError:
        log(f"planner statistics computed in {time.perf_counter() - t0:.1f}s (could not cache them)")
    return stats


def has_constraints(parsed: dict) -> bool:
    return bool(parsed.get("time_limit") or parsed.get("require") or parsed.get("exclude"))


def time_cap(parsed: dict):
    return float(parsed["time_limit"]) * 1.25 if parsed.get("time_limit") else None


def estimate_pass_rate(stats: dict, parsed: dict):
    """Estimated share of all recipes meeting the parsed hard constraints (None if there are none)."""
    if not has_constraints(parsed):
        return None
    n = max(stats["recipes"], 1)
    p = 1.0
    cap = time_cap(parsed)
    if cap is not None:
        p *= sum(c for m, c in stats["stated_minutes"].items() if float(m) <= cap) / n
    for r in parsed.get("require") or []:
        p *= stats["used_or_offered"].get(r, 0) / n
    for x in parsed.get("exclude") or []:
        p *= 1 - stats["uses"].get(x, 0) / n
    return p


# ------------------------------------------------------------------ SQL helpers (DuckDB)
def sql_condition(parsed: dict) -> str:
    """The parsed hard constraints as a WHERE condition on the fields table (constraints.py's rules)."""
    q = lambda s: "'" + str(s).replace("'", "''") + "'"
    parts = []
    cap = time_cap(parsed)
    if cap is not None:
        parts.append(f"stated_min_high <= {cap}")
    for r in parsed.get("require") or []:
        parts.append(f"(list_contains(appliances, {q(r)}) OR list_contains(tools, {q(r)}) "
                     f"OR list_contains(optional_equipment, {q(r)}))")
    for x in parsed.get("exclude") or []:
        parts.append(f"NOT (list_contains(appliances, {q(x)}) OR list_contains(tools, {q(x)}))")
    return " AND ".join(parts) or "TRUE"


def duckdb_ops(con, text: str, parsed: dict, k1: float, b: float, extra_columns: tuple = ()):
    """The three database operations plan_and_run needs, for one query (fields can fetch extra columns)."""
    lit = text.replace("'", "''")
    bm25_sql = ("SELECT id, score FROM (SELECT id, fts_main_recipes.match_bm25(id, '{lit}', k := {k1}, b := {b}) "
                "AS score FROM recipes {where}) WHERE score IS NOT NULL "
                "ORDER BY score DESC, CAST(id AS VARCHAR) DESC LIMIT {limit}")

    def bm25(limit: int) -> list:
        rows = con.execute(bm25_sql.format(lit=lit, k1=float(k1), b=float(b), where="", limit=int(limit))).fetchall()
        return [(str(r), float(s)) for r, s in rows]

    def bm25_filtered(limit: int) -> tuple:
        cond = sql_condition(parsed)
        n_pass = con.execute(f"SELECT count(*) FROM fields WHERE {cond}").fetchone()[0]
        where = f"WHERE id IN (SELECT id FROM fields WHERE {cond})"
        rows = con.execute(bm25_sql.format(lit=lit, k1=float(k1), b=float(b), where=where, limit=int(limit))).fetchall()
        return [(str(r), float(s)) for r, s in rows], int(n_pass)

    def fields(ids: list) -> dict:
        if not ids:
            return {}
        cols = list(dict.fromkeys(FIELD_COLUMNS + extra_columns))
        rows = con.execute(f"SELECT id, {', '.join(cols)} FROM fields "
                           f"WHERE id IN ({', '.join(str(int(i)) for i in ids)})").fetchall()
        return {str(r[0]): dict(zip(cols, r[1:])) for r in rows}

    return bm25, bm25_filtered, fields


# ------------------------------------------------------------------ the decision
def check(cands: list, fields: dict, parsed: dict) -> tuple:
    """Candidates (in order) with no hard violation; removals counted by kind."""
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


def plan_and_run(parsed: dict, stats: dict, bm25, bm25_filtered, fields, depth: int = 100, rare: float = RARE,
                 batch: int = BATCH, max_candidates: int = MAX_CANDIDATES, target: int = TARGET) -> tuple:
    """Ranked recipes meeting the parsed constraints, and what the planner did. Rank first stops
    once `target` recipes pass (10 fills a screen; constraint-aware ranking asks for a pool of 100)."""
    est = estimate_pass_rate(stats, parsed)
    info = {"strategy": "bm25", "est_pass_rate": est, "examined": 0, "batches": 0,
            "removed": {"time": 0, "require": 0, "exclude": 0, "no fields": 0}}
    if est is None:                                         # nothing to plan
        rows = bm25(depth)
        info.update(examined=len(rows))
        return rows, info

    def filter_first(note=""):
        rows, n_pass = bm25_filtered(depth)
        kept, removed = check(rows, fields([r for r, _ in rows]), parsed)   # same rules, checked once more
        info["examined"] += n_pass
        for k, v in removed.items():
            info["removed"][k] += v
        info["strategy"] = note + "filter-first"
        return kept[:depth]

    if est < rare:
        return filter_first(), info

    ranking = bm25(max_candidates)                          # one ranking, checked in batches
    kept, checked = [], 0
    info["strategy"] = "rank-first"
    while checked < len(ranking) and len(kept) < target:
        chunk = ranking[checked:checked + batch]
        k, removed = check(chunk, fields([r for r, _ in chunk]), parsed)
        kept += k
        checked += len(chunk)
        info["batches"] += 1
        for key, v in removed.items():
            info["removed"][key] += v
    info["examined"] = checked
    if len(kept) < min(target, TARGET) and len(ranking) >= max_candidates:  # budget spent, too few: fall back
        return filter_first("rank-first, then "), info
    return kept[:depth], info
