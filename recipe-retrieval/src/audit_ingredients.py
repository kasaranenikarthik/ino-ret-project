#!/usr/bin/env python3
"""
audit_ingredients.py - scan every recipe's ingredient list for malformed data
that can fool the pre-grader, BEFORE you start annotating.

For each problem it reports how many recipes are affected, a few example ids
with the offending text, and (optionally) writes every flagged recipe to a CSV.

Usage
  python audit_ingredients.py --data chunks/
  python audit_ingredients.py --data chunks/ --flags audit_flags.csv
  python audit_ingredients.py --data chunks/ --limit 200000     # quick partial scan

Needs pool_annote.py and time_euip.py in the same folder.
"""
import argparse
import csv
import re
import time
from collections import defaultdict

try:
    import pool_annote as _pool
    from pool_annote import LONG_LINE, _PACKED_SPLIT, _doc_id, iter_records, parse_lines, parse_names
    from time_euip import as_list, resolve_parquet_columns  # noqa: F401  (newest time_euip)
except ImportError as e:
    raise SystemExit(
        f"{e}\n\nThe pool_annote.py / time_euip.py next to this script are older versions "
        f"(found: {getattr(_pool, '__file__', 'pool_annote.py') if '_pool' in globals() else 'pool_annote.py'}).\n"
        "Download the latest pool_annote.py and time_euip.py and replace both files.")

_ARTIFACT = re.compile(r"&amp;|&quot;|&#\d+;|<br|<\w+>|\\u00|\\n|\ufffd")

CHECKS = {
    "unparsed_list":    "list field is not a valid list (stored as raw text)",
    "no_names":         "no usable ingredient names (these recipes cannot be graded)",
    "no_ingredients":   "empty full-ingredient-line list (display only)",
    "no_directions":    "empty directions",
    "unbalanced_paren": "an ingredient line has unbalanced parentheses",
    "packed_line":      "one line holds several ingredients (split by the grader)",
    "long_after_parse": f"a line is still over {LONG_LINE} chars after parsing (grader may misread it)",
    "rejoined":         "lines were re-joined because RecipeNLG split them inside (...)",
    "section_header":   "a line is a section header such as 'Topping:'",
    "no_letters":       "a line has no letters (quantity or punctuation only)",
    "html_artifacts":   "HTML entities or escape sequences in the text",
    "ner_sparse":       "ingredient-name list has under half as many items as ingredient lines",
}


def _unparsed(raw) -> bool:
    if not isinstance(raw, str):
        return False
    s = raw.strip()
    vals = as_list(s)
    return s.startswith("[") and len(vals) == 1 and vals[0].startswith("[")


def audit(data, limit=None, examples=4, flags_path=None):
    counts = defaultdict(int)
    shown = defaultdict(list)
    lines_per_recipe = []
    n = 0
    t0 = time.perf_counter()
    flag_f = open(flags_path, "w", newline="", encoding="utf-8") if flags_path else None
    flag_w = csv.writer(flag_f) if flag_f else None
    if flag_w:
        flag_w.writerow(["id", "title", "check", "text"])

    for i, rec in iter_records(data, limit):
        n += 1
        rid = _doc_id(rec, i)
        raw_ing, raw_dir = rec.get("ingredients"), rec.get("directions")
        ing, ner = as_list(raw_ing), as_list(rec.get("NER"))
        hits = {}
        if _unparsed(raw_ing) or _unparsed(raw_dir) or _unparsed(rec.get("NER")):
            hits["unparsed_list"] = str(raw_ing)[:120]
        if not parse_names(rec.get("NER")):
            hits["no_names"] = str(rec.get("NER"))[:120]
        if not ing:
            hits["no_ingredients"] = ""
        if not as_list(raw_dir):
            hits["no_directions"] = ""
        for s in ing:
            if s.count("(") != s.count(")") and "unbalanced_paren" not in hits:
                hits["unbalanced_paren"] = s
            if len(s) > 150 and len(_PACKED_SPLIT.findall(s)) >= 2 and "packed_line" not in hits:
                hits["packed_line"] = s
            if s.strip().endswith(":") and "section_header" not in hits:
                hits["section_header"] = s
            if s.strip() and not re.search(r"[A-Za-z]", s) and "no_letters" not in hits:
                hits["no_letters"] = s
            if _ARTIFACT.search(s) and "html_artifacts" not in hits:
                hits["html_artifacts"] = s
        parsed = parse_lines(raw_ing, rec.get("NER"))
        lines_per_recipe.append(len(parsed))
        long = [ln.text for ln in parsed if len(ln.text) > LONG_LINE]
        if long:
            hits["long_after_parse"] = long[0]
        pieces = set()
        for s in ing:                     # the lines as the grader sees them before re-joining
            pieces.update(_PACKED_SPLIT.split(s) if len(s) > 150 and len(_PACKED_SPLIT.findall(s)) >= 2 else [s])
        rej = [ln.text for ln in parsed if ln.text not in pieces]
        if rej:
            hits["rejoined"] = rej[0]
        if ing and len(ner) * 2 < len(ing):
            hits["ner_sparse"] = f"{len(ner)} names for {len(ing)} lines"

        for check, text in hits.items():
            counts[check] += 1
            if len(shown[check]) < examples:
                shown[check].append((rid, rec.get("title", ""), text))
            if flag_w:
                flag_w.writerow([rid, rec.get("title", ""), check, text[:300]])
        if n % 250_000 == 0:
            print(f"  scanned {n:,} recipes ({time.perf_counter() - t0:.0f}s)")

    if flag_f:
        flag_f.close()
    lines_per_recipe.sort()
    pct = lambda q: lines_per_recipe[min(len(lines_per_recipe) - 1, int(q * len(lines_per_recipe)))]
    print(f"\nScanned {n:,} recipes in {time.perf_counter() - t0:.0f}s")
    if lines_per_recipe:
        print(f"ingredient lines per recipe: median {pct(0.5)}, 99th percentile {pct(0.99)}, max {lines_per_recipe[-1]}")
    print()
    for check, desc in CHECKS.items():
        c = counts.get(check, 0)
        print(f"{c:>9,}  ({c / max(n, 1):6.2%})  {desc}")
        for rid, title, text in shown.get(check, []):
            snippet = (text[:110] + "...") if len(text) > 110 else text
            print(f"             id {rid}: {title[:40]!r}  {snippet}")
    if flags_path:
        print(f"\nevery flagged recipe written to {flags_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="RecipeNLG CSV or a folder / glob of Parquet chunks")
    ap.add_argument("--limit", type=int, default=None, help="only scan the first N recipes")
    ap.add_argument("--flags", default=None, help="optional CSV listing every flagged recipe")
    ap.add_argument("--examples", type=int, default=4, help="examples shown per check (default 4)")
    a = ap.parse_args()
    audit(a.data, a.limit, a.examples, a.flags)
