#!/usr/bin/env python3
"""
report_stats.py - statistics for the final report, written to stats/.

Each section runs only when its input exists:
  corpus       data/chunks/              recipes, sources, text lengths, empty fields, repeated titles
  fields       data/fields/              ingredients per recipe, time coverage, time limits, appliances, tools
  ingredients  data/fields/              canonical-ingredient frequency bands, most common ingredients
  quality      results/audit_flags.csv   malformed data by type (from audit_ingredients.py --flags)
  judgments    pools/annote.csv          grades per query and by ranking source (the pilot judging sheet)

Writes one CSV per table to stats/ and saves each section in stats/sections/. stats/summary.md
(paste-ready for the report) and stats/key_numbers.json are rebuilt from every saved section,
plus stats/eval_summary.md from evaluate.py, so running only some sections keeps the rest.
With --charts it also draws PNG charts to stats/charts/ (needs matplotlib).

Usage
  python src/report_stats.py                                  # all sections, default paths
  python src/report_stats.py --sections fields ingredients    # only some sections
  python src/report_stats.py --charts --pool pools/annote.csv pools/pilot_topup.csv          # pool plus a top-up
  python src/report_stats.py --sections judgments --pool pools/eval_pool.csv --pool-label eval
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import date

from pool_annote import read_sheet, staple_category
from time_euip import as_list, canonical_record, resolve_parquet_columns

SECTIONS = ("corpus", "fields", "ingredients", "quality", "judgments")
TIME_BUCKETS = ((15, "15 min or less"), (30, "16-30 min"), (60, "31-60 min"), (120, "61-120 min"))
TIME_LIMITS = (10, 15, 20, 30, 45, 60, 90, 120)
FREQ_BANDS = (("1 recipe", 1, 1), ("2-10", 2, 10), ("11-100", 11, 100), ("101-1,000", 101, 1000),
              ("1,001-10,000", 1001, 10_000), ("10,001-100,000", 10_001, 100_000), ("over 100,000", 100_001, 10 ** 12))


# ------------------------------------------------------------------ helpers
def pct(k, n) -> str:
    return f"{100 * k / n:.1f}%" if n else ""


def hist_stats(h: Counter) -> dict:
    """mean / median / p90 / p99 / max of an integer histogram {value: count}."""
    n = sum(h.values())
    if not n:
        return {"mean": "", "median": "", "p90": "", "p99": "", "max": ""}
    items = sorted(h.items())
    total = sum(v * k for v, k in items)

    def q(p):
        target, run = p * n, 0
        for v, k in items:
            run += k
            if run >= target:
                return v
        return items[-1][0]
    return {"mean": round(total / n, 1), "median": q(0.5), "p90": q(0.9), "p99": q(0.99), "max": items[-1][0]}


def parquet_files(path: str) -> list[str]:
    pattern = os.path.join(path, "*.parquet") if os.path.isdir(path) else path
    natural = lambda s: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]
    return sorted(glob.glob(pattern), key=natural)


class Report:
    """
    Collects tables per section and writes each table's CSV as it goes. Every section's
    markdown and key numbers are saved in <out>/sections/, and summary.md is rebuilt from
    all saved sections, so running only some sections never drops the others.
    """

    def __init__(self, out: str):
        self.out, self.parts, self.keys, self.inputs = out, {}, {}, {}
        self.current, self.tables_written = None, 0
        os.makedirs(out, exist_ok=True)

    def begin(self, section: str, source: str):
        self.current = section
        self.parts.setdefault(section, [])
        self.keys.setdefault(section, {})
        self.inputs[section] = source

    @property
    def key(self) -> dict:
        return self.keys.setdefault(self.current, {})

    def table(self, name: str, title: str, header: list, rows: list, note: str = ""):
        with open(os.path.join(self.out, name + ".csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        self.parts.setdefault(self.current, []).append((title, note, header, rows, name))
        self.tables_written += 1

    def heading(self, text: str):
        self.parts.setdefault(self.current, []).append((text, None, None, None, None))

    @staticmethod
    def _render(parts) -> list:
        lines = []
        fmt = lambda v: f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v)
        for title, note, header, rows, name in parts:
            if header is None:
                lines += [f"## {title}", ""]
                continue
            lines += [f"### {title}", ""] + ([note, ""] if note else [])
            lines += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
            lines += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]
            lines += ["", f"*File: `{name}.csv`*", ""]
        return lines

    def write_summary(self) -> list:
        """Save this run's sections, then rebuild summary.md and key_numbers.json from all saved ones."""
        sdir = os.path.join(self.out, "sections")
        os.makedirs(sdir, exist_ok=True)
        for s, parts in self.parts.items():
            if not any(h is not None for _, _, h, _, _ in parts):
                continue                                   # nothing but a heading: keep the saved version
            with open(os.path.join(sdir, s + ".md"), "w", encoding="utf-8") as f:
                f.write("\n".join(self._render(parts)))
            with open(os.path.join(sdir, s + ".json"), "w") as f:
                json.dump({"generated": date.today().isoformat(), "input": self.inputs.get(s, ""),
                           "key": self.keys.get(s, {})}, f, indent=2)
        meta = {}
        for s in self.saved_sections(sdir):
            meta[s] = json.load(open(os.path.join(sdir, s + ".json")))
        order = list(meta)
        keys = {k: v for s in order for k, v in meta[s]["key"].items()}
        eval_csv = os.path.join(self.out, "eval_summary.csv")
        if os.path.exists(eval_csv):                       # headline scores from the latest evaluate.py run
            with open(eval_csv, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    extra = ""
                    if (r.get("violations@10 (constrained queries)") or "").strip():
                        extra += f", {float(r['violations@10 (constrained queries)']):.0%} of constrained top 10s break a constraint"
                    if (r.get("queries with < 10 results") or "").strip():
                        extra += f", {r['queries with < 10 results']} queries with fewer than 10 results"
                    keys[f"Evaluation, {r['run']}"] = (
                        f"nDCG@10 {float(r['nDCG@10']):.3f}, P@10 {float(r['P@10 (grade 1+)']):.2f} (grade 1+) / "
                        f"{float(r['P@10 (grade 2)']):.2f} (grade 2), {float(r['judged@10']):.0%} judged, {r['queries']} queries"
                        + extra)
        lines = ["# Statistics for the final report", "",
                 "Rebuilt by `src/report_stats.py` from the sections saved in `stats/sections/` "
                 "(and `stats/eval_summary.md` from `evaluate.py`).", ""]
        if keys:
            lines += ["## Key numbers", ""] + [f"- {k}: {v}" for k, v in keys.items()] + [""]
        for s in order:
            lines += [open(os.path.join(sdir, s + ".md"), encoding="utf-8").read(), ""]
        eval_md = os.path.join(self.out, "eval_summary.md")
        if os.path.exists(eval_md):
            lines += [open(eval_md, encoding="utf-8").read(), ""]
        lines += ["## Where these numbers come from", "", "| Section | Generated | Input |", "|---|---|---|"]
        lines += [f"| {s} | {meta[s]['generated']} | `{meta[s]['input']}` |" for s in order] + [""]
        with open(os.path.join(self.out, "summary.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        with open(os.path.join(self.out, "key_numbers.json"), "w") as f:
            json.dump(keys, f, indent=2)
        return order + (["evaluation"] if os.path.exists(eval_md) else [])

    @staticmethod
    def saved_sections(sdir: str) -> list:
        """Saved sections in report order: corpus, fields, ingredients, quality, then one judgments
        section per label (pilot first). An old unlabelled "judgments" section counts as the pilot's."""
        have = {f[:-5] for f in os.listdir(sdir) if f.endswith(".json") and os.path.exists(os.path.join(sdir, f[:-5] + ".md"))}
        fixed = [s for s in ("corpus", "fields", "ingredients", "quality") if s in have]
        judged = sorted((s for s in have if s.startswith("judgments_")), key=lambda s: (s != "judgments_pilot", s))
        legacy = ["judgments"] if "judgments" in have and "judgments_pilot" not in have else []
        return fixed + legacy + judged


# ------------------------------------------------------------------ corpus
def corpus_section(rep: Report, chunks: str, log=print) -> int:
    import pyarrow.parquet as pq
    files = parquet_files(chunks)
    n = 0
    sources, titles = Counter(), Counter()
    h = {k: Counter() for k in ("steps", "words", "lines", "names")}
    empty = Counter()
    t0 = time.perf_counter()
    for path in files:
        pf = pq.ParquetFile(path)
        colmap = resolve_parquet_columns(pf.schema_arrow.names, path)
        for batch in pf.iter_batches(batch_size=20_000, columns=list(colmap)):
            for raw in batch.to_pylist():
                rec = canonical_record({colmap[k]: v for k, v in raw.items()})
                n += 1
                steps, lines, names = as_list(rec.get("directions")), as_list(rec.get("ingredients")), as_list(rec.get("NER"))
                h["steps"][len(steps)] += 1
                h["words"][sum(len(str(s).split()) for s in steps)] += 1
                h["lines"][len(lines)] += 1
                h["names"][len(names)] += 1
                empty["directions"] += not steps
                empty["ingredient lines"] += not lines
                empty["ingredient names"] += not names
                sources[str(rec.get("source") or "unknown")] += 1
                titles[" ".join(str(rec.get("title") or "").lower().split())] += 1
        log(f"  corpus: {os.path.basename(path)} ({n:,} recipes, {time.perf_counter() - t0:.0f}s)")
    rep.heading("Corpus")
    shared = sum(k for t, k in titles.items() if k > 1)
    rep.table("corpus_overview", "Corpus overview", ["Measure", "Value"], [
        ["Recipes", n], ["Parquet chunks", len(files)],
        ["Distinct titles (case-insensitive)", len(titles)],
        ["Recipes whose title is shared with another recipe", f"{shared:,} ({pct(shared, n)})"],
        ["Recipes with empty directions", f"{empty['directions']:,} ({pct(empty['directions'], n)})"],
        ["Recipes with no ingredient lines", f"{empty['ingredient lines']:,} ({pct(empty['ingredient lines'], n)})"],
        ["Recipes with an empty ingredient-name list (raw)", f"{empty['ingredient names']:,} ({pct(empty['ingredient names'], n)})"],
    ])
    rep.table("corpus_sources", "Recipes by source", ["Source", "Recipes", "Share"],
              [[s, k, pct(k, n)] for s, k in sources.most_common()])
    label = {"steps": "Direction steps per recipe", "words": "Words in directions per recipe",
             "lines": "Ingredient lines per recipe", "names": "Ingredient names per recipe (raw)"}
    rows = []
    for k, title in label.items():
        s = hist_stats(h[k])
        rows.append([title, s["mean"], s["median"], s["p90"], s["p99"], s["max"]])
    rep.table("text_lengths", "Recipe lengths", ["Measure", "Mean", "Median", "90th pct", "99th pct", "Max"], rows)
    rep.table("repeated_titles", "Most repeated titles", ["Title", "Recipes"],
              [[t, k] for t, k in titles.most_common(15)])
    rep.key["Recipes"] = f"{n:,}"
    rep.key["Median direction steps / words per recipe"] = f"{hist_stats(h['steps'])['median']} / {hist_stats(h['words'])['median']}"
    return n


# ------------------------------------------------------------------ fields + ingredients
FIELD_COLS = ["canonical_ingredients", "non_staple_ingredients", "stated_min_high", "n_stated_times",
              "time_unverifiable", "estimated_total_min", "appliances", "tools", "optional_equipment"]


def scan_fields(fields: str, log=print) -> dict:
    import pyarrow.parquet as pq
    d = {"n": 0, "ing": Counter(), "n_ing": Counter(), "n_nonstaple": Counter(), "unverifiable": 0,
         "no_timed": 0, "stated_hi": Counter(), "estimated": Counter(), "appl": Counter(), "tools": Counter(),
         "optional": Counter(), "no_appliance": 0}
    t0 = time.perf_counter()
    for path in parquet_files(fields):
        pf = pq.ParquetFile(path)
        for batch in pf.iter_batches(batch_size=50_000, columns=FIELD_COLS):
            for r in batch.to_pylist():
                d["n"] += 1
                ing = r["canonical_ingredients"] or []
                d["ing"].update(ing)
                d["n_ing"][len(ing)] += 1
                d["n_nonstaple"][len(r["non_staple_ingredients"] or [])] += 1
                if r["time_unverifiable"]:
                    d["unverifiable"] += 1
                elif r["n_stated_times"]:
                    d["stated_hi"][round(float(r["stated_min_high"]), 2)] += 1     # exact, as the grader compares
                else:
                    d["no_timed"] += 1
                d["estimated"][int(round(r["estimated_total_min"]))] += 1
                appl = r["appliances"] or []
                d["appl"].update(appl)
                d["no_appliance"] += not appl
                d["tools"].update(r["tools"] or [])
                d["optional"].update(r["optional_equipment"] or [])
        log(f"  fields: {os.path.basename(path)} ({d['n']:,} recipes, {time.perf_counter() - t0:.0f}s)")
    return d


def fields_section(rep: Report, d: dict):
    n = d["n"]
    rep.heading("Offline fields: ingredients, time and equipment")
    rows = []
    for title, h in (("Canonical ingredients per recipe", d["n_ing"]), ("Non-staple ingredients per recipe", d["n_nonstaple"]),
                     ("Estimated total minutes (full estimate)", d["estimated"])):
        s = hist_stats(h)
        rows.append([title, s["mean"], s["median"], s["p90"], s["p99"], s["max"]])
    rep.table("fields_lengths", "Ingredients and estimated time per recipe",
              ["Measure", "Mean", "Median", "90th pct", "99th pct", "Max"], rows,
              note="The estimated-time mean is pulled up by recipes that rest for days or months (liqueurs, cured "
                   "or aged foods); the median is the better summary.")
    rep.table("ingredients_per_recipe", "Recipes by number of non-staple ingredients",
              ["Non-staple ingredients", "Recipes", "Share"],
              [[str(k), d["n_nonstaple"].get(k, 0), pct(d["n_nonstaple"].get(k, 0), n)] for k in range(0, 10)]
              + [["10 or more", sum(v for k, v in d["n_nonstaple"].items() if k >= 10),
                  pct(sum(v for k, v in d["n_nonstaple"].items() if k >= 10), n)]],
              note="A grade-2 recipe for a query with k ingredients has exactly k non-staple ingredients.")
    stated = sum(d["stated_hi"].values())
    rep.table("time_coverage", "Time coverage (directions only, as in the rubric)", ["Recipes", "Count", "Share"], [
        ["Total time unverifiable (a step of 8+ min has no stated duration)", d["unverifiable"], pct(d["unverifiable"], n)],
        ["Verifiable, with stated durations", stated, pct(stated, n)],
        ["Verifiable, no timed steps (counted as 0 minutes)", d["no_timed"], pct(d["no_timed"], n)],
    ])
    rows, lo = [], 0
    for cap, label in TIME_BUCKETS:
        k = sum(v for m, v in d["stated_hi"].items() if lo < m <= cap or (lo == 0 and m == 0))
        rows.append([label, k, pct(k, n)])
        lo = cap
    k = sum(v for m, v in d["stated_hi"].items() if m > 120)
    rows.append(["over 120 min", k, pct(k, n)])
    rep.table("time_buckets", "Verifiable recipes by stated total time", ["Stated total", "Recipes", "Share of corpus"], rows)
    rows = []
    for limit in TIME_LIMITS:
        meets = d["no_timed"] + sum(v for m, v in d["stated_hi"].items() if m <= limit)
        near = d["no_timed"] + sum(v for m, v in d["stated_hi"].items() if m <= limit * 1.25)
        rows.append([f"{limit} min", meets, pct(meets, n), near, pct(near, n)])
    rep.table("time_limits", "Recipes that can meet a time limit",
              ["Limit", "Meets it (verifiable)", "Share", "Meets it or within 25% over", "Share within 25%"], rows,
              note=f"These are the only recipes that can reach grade 2 (first columns) or grade 1 (within 25%) "
                   f"on a time query, before ingredients are considered. Each count includes the "
                   f"{d['no_timed']:,} recipes with no timed steps.")
    rows = [[a, k, pct(k, n)] for a, k in d["appl"].most_common()] + [["(no appliance found)", d["no_appliance"], pct(d["no_appliance"], n)]]
    rep.table("appliances", "Appliances found in the directions", ["Appliance", "Recipes", "Share"], rows)
    rep.table("tools", "Most common tools found in the directions", ["Tool", "Recipes", "Share"],
              [[t, k, pct(k, n)] for t, k in d["tools"].most_common(25)])
    rep.table("optional_equipment", "Equipment offered only as an alternative", ["Item", "Recipes", "Share"],
              [[t, k, pct(k, n)] for t, k in d["optional"].most_common(15)])
    rep.key["Recipes with total time unverifiable"] = pct(d["unverifiable"], n)
    rep.key["Recipes that can meet a 30-minute limit"] = pct(d["no_timed"] + sum(v for m, v in d["stated_hi"].items() if m <= 30), n)
    rep.key["Oven / stovetop / grill / slow cooker"] = " / ".join(pct(d["appl"].get(a, 0), n) for a in ("oven", "stovetop", "grill", "slow cooker"))


def ingredients_section(rep: Report, d: dict):
    n, ing = d["n"], d["ing"]
    ranked = ing.most_common()
    mentions = sum(ing.values())
    staple_mentions = sum(k for name, k in ranked if staple_category(name))
    rep.heading("Ingredients (canonical names)")
    rep.table("ingredient_overview", "Ingredient vocabulary", ["Measure", "Value"], [
        ["Distinct canonical ingredients", len(ranked)],
        ["Recipes with no usable canonical ingredient", f"{d['n_ing'].get(0, 0):,} ({pct(d['n_ing'].get(0, 0), n)})"],
        ["Ingredient mentions (recipe, ingredient pairs)", mentions],
        ["Mentions that are pantry staples", f"{staple_mentions:,} ({pct(staple_mentions, mentions)})"],
        ["Ingredients used by 10 recipes or fewer", f"{sum(1 for _, k in ranked if k <= 10):,} ({pct(sum(1 for _, k in ranked if k <= 10), len(ranked))})"],
        ["Ingredients used by over 1,000 recipes", sum(1 for _, k in ranked if k > 1000)],
    ])
    rows = []
    for label, lo, hi in FREQ_BANDS:
        names = [k for _, k in ranked if lo <= k <= hi]
        rows.append([label, len(names), pct(len(names), len(ranked)), sum(names), pct(sum(names), mentions)])
    rep.table("ingredient_bands", "Ingredients by recipe frequency",
              ["Recipes using it", "Ingredients", "Share of vocabulary", "Mentions", "Share of mentions"], rows)
    rep.table("top_ingredients", "Most common ingredients", ["Rank", "Ingredient", "Recipes", "Share", "Staple"],
              [[i, name, k, pct(k, n), "yes" if staple_category(name) else ""] for i, (name, k) in enumerate(ranked[:40], 1)])
    non_staple = [(name, k) for name, k in ranked if not staple_category(name)]
    rep.table("top_non_staple_ingredients", "Most common non-staple ingredients", ["Rank", "Ingredient", "Recipes", "Share"],
              [[i, name, k, pct(k, n)] for i, (name, k) in enumerate(non_staple[:40], 1)])
    marks = sorted({r for r in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10_000, 20_000, 50_000, 100_000) if r <= len(ranked)}
                   | {len(ranked)})
    rep.table("ingredient_rank_frequency", "Recipe frequency by rank", ["Rank", "Ingredient", "Recipes"],
              [[r, ranked[r - 1][0], ranked[r - 1][1]] for r in marks],
              note="A long tail: a few ingredients appear everywhere, most appear in a handful of recipes.")
    rep.key["Distinct canonical ingredients"] = f"{len(ranked):,}"
    rep.key["Ingredient mentions that are staples"] = pct(staple_mentions, mentions)


# ------------------------------------------------------------------ quality
def quality_section(rep: Report, flags: str, n_total: int | None):
    from audit_ingredients import CHECKS
    by_check, recipes = Counter(), set()
    with open(flags, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            by_check[row["check"]] += 1
            recipes.add(row["id"])
    n = n_total or 0
    if n and len(recipes) > n:
        print(f"  quality: {len(recipes):,} flagged recipes but only {n:,} in the corpus - the flags come from a "
              f"different dataset; shares left blank")
        n = 0
    rep.heading("Data quality (ingredient lists)")
    rows = [[c, CHECKS.get(c, ""), k, pct(k, n)] for c, k in by_check.most_common()]
    rows.append(["any check", "recipes with at least one problem", len(recipes), pct(len(recipes), n)])
    rep.table("data_quality", "Malformed ingredient data", ["Check", "What it means", "Recipes", "Share"], rows,
              note="Ingredient judgments use the ingredient names only, so problems in the full lines affect display, "
                   "not grades; recipes with no usable names cannot be graded.")
    rep.key["Recipes with malformed ingredient data"] = f"{len(recipes):,}" + (f" ({pct(len(recipes), n)})" if n else "")


# ------------------------------------------------------------------ judgments
def _sources(runs: str) -> str:
    """Which rankings found a recipe, from the sheet's runs column ("rubric#3 | bm25#5", "bm25_pilot#2")."""
    names = {part.split("#")[0].strip() for part in runs.split("|") if part.strip()}
    pretty = {"rubric": "rubric ranking", "bm25": "BM25 (pool)"}
    if not names:
        return "unknown"
    if names <= {"rubric", "bm25"}:
        return " and ".join(pretty[n] for n in sorted(names, key=["rubric", "bm25"].index)) + ("" if len(names) > 1 else " only")
    return "added from " + ", ".join(sorted(n for n in names if n not in pretty))


def judgments_section(rep: Report, pools: list, label: str):
    name = re.sub(r"\W+", "_", label.strip()) or "judgments"
    per_q, by_src, queries, dups, rounds = {}, Counter(), {}, Counter(), []
    for pool in pools:
        rows = read_sheet(pool)
        if not rows or "final_grade" not in rows[0]:
            print(f"  judgments: {pool} has no final_grade column; skipped")
            continue
        graded = Counter()
        ungraded = 0
        for r in rows:
            g = str(r.get("final_grade", "")).strip()
            if g not in ("0", "1", "2"):
                ungraded += 1
                continue
            q = r["qid"]
            queries.setdefault(q, r.get("query", ""))
            per_q.setdefault(q, Counter())[g] += 1
            graded[g] += 1
            by_src[(_sources(r.get("runs", "")), g)] += 1
            dups[q] += len([x for x in re.split(r"[\s,;]+", r.get("duplicate_ids", "")) if x])
        if ungraded:
            print(f"  judgments: {ungraded} row(s) in {pool} have no final_grade yet and are not counted")
        rounds.append([os.path.basename(pool), sum(graded.values()), graded["2"], graded["1"], graded["0"]])
    if not per_q:
        return None
    rep.heading(f"Relevance judgments ({name})")
    table, tot = [], Counter()
    for q in sorted(per_q, key=lambda x: int(x) if x.isdigit() else x):
        c = per_q[q]
        judged = sum(c.values())
        tot.update(c)
        tot["dups"] += dups[q]
        table.append([q, queries[q], judged, c["2"], c["1"], c["0"], dups[q]])
    table.append(["all", "", sum(tot[g] for g in "210"), tot["2"], tot["1"], tot["0"], tot["dups"]])
    rep.table(f"judgments_{name}", "Judged recipes per query",
              ["Query", "Query text", "Judged", "Grade 2", "Grade 1", "Grade 0", "Duplicates (same grade)"], table)
    if len(rounds) > 1:
        rep.table(f"judging_rounds_{name}", "Judging rounds", ["Sheet", "Judged", "Grade 2", "Grade 1", "Grade 0"], rounds)
    order = ["rubric ranking only", "BM25 (pool) only", "rubric ranking and BM25 (pool)"]
    srcs = [s for s in order if any(by_src[(s, g)] for g in "210")] + sorted({s for s, _ in by_src if s not in order})
    rep.table(f"judgments_by_source_{name}", "Grades by the ranking that found the recipe",
              ["Found by", "Judged", "Grade 2", "Grade 1", "Grade 0"],
              [[s, sum(by_src[(s, g)] for g in "210"), by_src[(s, "2")], by_src[(s, "1")], by_src[(s, "0")]] for s in srcs])
    judged = sum(tot[g] for g in "210")
    rep.key[f"Judged recipes ({name})"] = f"{judged:,}: {tot['2']} grade 2, {tot['1']} grade 1, {tot['0']} grade 0"
    return per_q


# ------------------------------------------------------------------ charts
def charts(out: str, d: dict | None, per_q: dict | None, log=print, label: str = "pilot"):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.ticker import MaxNLocator
    except ImportError:
        log("  charts skipped: matplotlib is not installed (pip install matplotlib)")
        return
    cdir = os.path.join(out, "charts")
    os.makedirs(cdir, exist_ok=True)
    made = []
    if d:
        freqs = [k for _, k in d["ing"].most_common()]
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.loglog(range(1, len(freqs) + 1), freqs, linewidth=1.5)
        ax.set_xlabel("Ingredient rank")
        ax.set_ylabel("Recipes using it")
        ax.set_title("Ingredient frequency by rank")
        ax.grid(True, which="major", alpha=0.3)
        fig.tight_layout(); fig.savefig(os.path.join(cdir, "ingredient_rank_frequency.png"), dpi=200); plt.close(fig)
        made.append("ingredient_rank_frequency.png")

        lo, labels, vals = 0, [], []
        for cap, bucket_label in TIME_BUCKETS:
            labels.append("up to 15 min" if cap == 15 else bucket_label); vals.append(sum(v for m, v in d["stated_hi"].items() if lo < m <= cap or (lo == 0 and m == 0))); lo = cap
        labels.append("over 120 min"); vals.append(sum(v for m, v in d["stated_hi"].items() if m > 120))
        labels = ["no timed steps"] + labels + ["unverifiable"]
        vals = [d["no_timed"]] + vals + [d["unverifiable"]]
        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        colors = ["C0"] * (len(vals) - 1) + ["0.6"]                   # unverifiable in grey: not a duration
        bars = ax.bar(labels, [v / 1000 for v in vals], color=colors)
        ax.bar_label(bars, labels=[f"{100 * v / d['n']:.0f}%" for v in vals], padding=2, fontsize=8)
        ax.set_ylim(0, max(vals) / 1000 * 1.1)
        ax.set_ylabel("Recipes (thousands)")
        ax.set_title("Stated total time (directions only)")
        plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        fig.tight_layout(); fig.savefig(os.path.join(cdir, "time_coverage.png"), dpi=200); plt.close(fig)
        made.append("time_coverage.png")

        top = d["appl"].most_common(12)
        fig, ax = plt.subplots(figsize=(6, 4.5))
        bars = ax.barh([a for a, _ in top][::-1], [100 * k / d["n"] for _, k in top][::-1])
        ax.bar_label(bars, labels=[f"{100 * k / d['n']:.1f}%" for _, k in top][::-1], padding=3, fontsize=8)
        ax.set_xlim(0, max(100 * k / d["n"] for _, k in top) * 1.15)
        ax.set_xlabel("Share of recipes (%)")
        ax.set_title("Appliances found in the directions")
        fig.tight_layout(); fig.savefig(os.path.join(cdir, "appliances.png"), dpi=200); plt.close(fig)
        made.append("appliances.png")
    if per_q:
        qs = sorted(per_q, key=lambda x: int(x) if x.isdigit() else x)
        fig, ax = plt.subplots(figsize=(max(7, 0.3 * len(qs) + 2.5), 4.2))   # wider when there are many queries
        bottom = [0] * len(qs)
        for g, grade_label in (("2", "grade 2"), ("1", "grade 1"), ("0", "grade 0")):
            vals = [per_q[q][g] for q in qs]
            ax.bar([f"Q{q}" for q in qs], vals, bottom=bottom, label=grade_label)
            bottom = [b + v for b, v in zip(bottom, vals)]
        ax.set_ylabel("Judged recipes")
        ax.set_title("Grades per query")
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        if len(qs) > 12:
            plt.setp(ax.get_xticklabels(), rotation=90, fontsize=8)
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
        name = f"judgments_per_query_{re.sub(r'\W+', '_', label.strip()) or 'judgments'}.png"
        fig.tight_layout(); fig.savefig(os.path.join(cdir, name), dpi=200); plt.close(fig)
        made.append(name)
    log(f"  charts: {', '.join(made)} -> {cdir}")


def saved_recipe_count(out: str):
    """The corpus size saved by an earlier corpus section, for partial runs (e.g. --sections quality)."""
    path = os.path.join(out, "sections", "corpus.json")
    if os.path.exists(path):
        value = str(json.load(open(path)).get("key", {}).get("Recipes", "")).replace(",", "")
        if value.isdigit():
            return int(value)
    return None


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chunks", default="data/chunks/", help="Parquet chunks (default data/chunks/)")
    ap.add_argument("--fields", default="data/fields/", help="fields from build_fields.py (default data/fields/)")
    ap.add_argument("--audit", default="results/audit_flags.csv", help="flags CSV from audit_ingredients.py --flags")
    ap.add_argument("--pool", nargs="+", default=["pools/annote.csv"],
                    help="judging sheets with final_grade: the pool plus any top-ups (default pools/annote.csv)")
    ap.add_argument("--pool-label", default="pilot", help="name for the judgments in titles and file names (default pilot)")
    ap.add_argument("--out", default="stats/", help="output folder (default stats/)")
    ap.add_argument("--sections", nargs="+", choices=SECTIONS, default=list(SECTIONS), help="sections to compute (default all)")
    ap.add_argument("--charts", action="store_true", help="also draw PNG charts (needs matplotlib)")
    a = ap.parse_args(argv)

    rep, n_total, d, per_q = Report(a.out), None, None, None
    want = set(a.sections)
    if "corpus" in want:
        if parquet_files(a.chunks):
            rep.begin("corpus", a.chunks)
            n_total = corpus_section(rep, a.chunks)
        else:
            print(f"corpus: no Parquet files in {a.chunks}; skipped")
    if want & {"fields", "ingredients"}:
        if parquet_files(a.fields):
            d = scan_fields(a.fields)
            n_total = n_total or d["n"]
            if "fields" in want:
                rep.begin("fields", a.fields)
                fields_section(rep, d)
            if "ingredients" in want:
                rep.begin("ingredients", a.fields)
                ingredients_section(rep, d)
        else:
            print(f"fields/ingredients: no Parquet files in {a.fields}; run build_fields.py first; skipped")
    if "quality" in want:
        if os.path.exists(a.audit):
            rep.begin("quality", a.audit)
            quality_section(rep, a.audit, n_total or saved_recipe_count(a.out))
        else:
            print(f"quality: {a.audit} not found (run audit_ingredients.py --flags {a.audit}); skipped")
    if "judgments" in want:
        found = [p for p in a.pool if os.path.exists(p)]
        for p in a.pool:
            if p not in found:
                print(f"judgments: {p} not found; skipped")
        if found:
            rep.begin("judgments_" + (re.sub(r"\W+", "_", a.pool_label.strip()) or "judgments"), ", ".join(found))
            per_q = judgments_section(rep, found, a.pool_label)
    if not rep.tables_written:
        sys.exit("nothing to report: no inputs found")
    covered = rep.write_summary()
    if a.charts:
        charts(a.out, d, per_q, label=a.pool_label)
    print(f"\nwrote {rep.tables_written} table{'s' if rep.tables_written != 1 else ''} to {a.out}; summary.md and key_numbers.json now cover: "
          f"{', '.join(covered)}")


if __name__ == "__main__":
    main()
