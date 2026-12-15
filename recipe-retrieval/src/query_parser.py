#!/usr/bin/env python3
"""
query_parser.py - rule-based query parser.

Turns query text into the constraints a system can act on:

  "chicken breast, broccoli, rice, 30 minutes, no oven"
    ingredients  ["broccoli", "chicken breast", "rice"]   canonical names (canonical.py)
    time_limit   30                                       minutes, or None
    require      []                                       appliances the recipe must use
    exclude      ["oven"]                                 appliances it must not use

The text is split into parts at commas, semicolons, "and", "&" and "plus". In each part:
  time       "30 minutes", "20 min", "1 hour", "1.5 hours", "an hour", "half an hour",
             "20-minute", "under 25 mins", "ready in 15 minutes"
  exclusion  "no oven", "without a stove", "not in the microwave", "no-stovetop"
  equipment  an appliance name, with or without "in a / on the / using a": "slow cooker",
             "on the grill", "using a blender"
  ingredient whatever is left, with filler such as "I have", "using", "dinner with" removed
Appliance names are the equipment extractor's (time_euip), keeping the nouns only: its verbs
("chill", "grilled", "refrigerated") would misread ingredients like "refrigerated biscuits".

Usage
  python src/query_parser.py "rice, eggs and spinach in 20 minutes, no oven"
  python src/query_parser.py --check queries/pilot_queries.json queries/eval_queries.json --csv stats/parser_accuracy.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys

from canonical import canonical_name
from time_euip import _EQUIP

# ------------------------------------------------------------------ appliance vocabulary
_VERB_PHRASES = {"slow cook", "pressure cook", "air fry", "refrigerate", "chill", "freeze", "high pressure",
                 "natural release", "quick release"}


def _appliance_phrases() -> dict:
    phrases = {}
    for name, (kind, _slot, syns) in _EQUIP.items():
        if kind != "appliance":
            continue
        for s in syns:
            s = s.lower()
            if s in _VERB_PHRASES or any(w.endswith(("ed", "ing")) for w in s.split()):
                continue
            phrases[s] = name
    phrases.update({"hob": "stovetop", "microwave oven": "microwave", "cooktop": "stovetop"})
    return phrases


APPLIANCES = _appliance_phrases()
_APPL_ALT = "|".join(re.escape(p) for p in sorted(APPLIANCES, key=len, reverse=True))   # longest first

# ------------------------------------------------------------------ patterns
_WORD_NUM = {"five": 5, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "forty five": 45,
             "fifty": 50, "sixty": 60, "ninety": 90}
_NUM = r"(?P<num>\d+(?:\.\d+)?|half an?|an?|" + "|".join(sorted(_WORD_NUM, key=len, reverse=True)) + r")"
_TIME = re.compile(r"(?:\b(?:ready|done|cooked)\s+)?(?:\b(?:in|under|within|less than|at most|max(?:imum)?|"
                   r"up to|no more than)\s+)?" + r"\b" + _NUM +
                   r"\s*(?:-\s*)?(?P<unit>hours?|hrs?|minutes?|mins?)\b")
_EXCLUDE = re.compile(r"\b(?:no|without|w/o|not\s+(?:in|on|using|with)?|avoid(?:ing)?)\s+(?:an?\s+|the\s+|my\s+)?"
                      r"(?P<appl>" + _APPL_ALT + r")\b")
_REQUIRE = re.compile(r"(?:\b(?:in|on|using|with|use|via)\s+)?(?:\b(?:an?|the|my)\s+)?\b(?P<appl>" + _APPL_ALT + r")\b")
_FILLER = re.compile(r"^(?:(?:i\s+have|i've\s+got|i\s+got|got|have|i\s+want(?:\s+to)?|wants?(?:\s+to)?|"
                     r"(?:i\s+)?would\s+like(?:\s+to)?|(?:i\s+)?need(?:\s+to)?|to|using|use|with|from|make|making|cook|cooking|"
                     r"something|recipes?|a\s+meal|meal|dinner|lunch|breakfast|brunch|snack|quick|easy|some|"
                     r"only|just|and|or|plus|in|on|for)\b\s*)+")
_SPLIT = re.compile(r"\s*(?:,|;|\band\b|&|\bplus\b)\s*")


def _minutes(num: str, unit: str) -> float:
    num = num.strip()
    if num in _WORD_NUM:
        n = _WORD_NUM[num]
    elif num.startswith("half"):
        n = 0.5
    elif num in ("a", "an"):
        n = 1
    else:
        n = float(num)
    return n * 60 if unit.startswith(("hour", "hr")) else n


def parse_query(text: str) -> dict:
    """Ingredients, time limit and equipment constraints from query text."""
    s = re.sub(r"[-‐–—/]", " ", text.lower().replace("w/o", "without"))     # "no-oven", "crock-pot"
    s = re.sub(r"\s+", " ", s).strip()
    out = {"ingredients": [], "time_limit": None, "require": [], "exclude": []}
    for part in _SPLIT.split(s):
        part = part.strip(" .!?")
        if not part:
            continue
        for m in list(_TIME.finditer(part)):
            mins = _minutes(m.group("num"), m.group("unit"))
            out["time_limit"] = mins if out["time_limit"] is None else min(out["time_limit"], mins)
        part = _TIME.sub(" ", part)
        for m in _EXCLUDE.finditer(part):
            name = APPLIANCES[m.group("appl")]
            if name not in out["exclude"]:
                out["exclude"].append(name)
        part = _EXCLUDE.sub(" ", part)
        for m in _REQUIRE.finditer(part):
            name = APPLIANCES[m.group("appl")]
            if name not in out["require"] and name not in out["exclude"]:
                out["require"].append(name)
        part = _REQUIRE.sub(" ", part)
        part = _FILLER.sub("", re.sub(r"\s+", " ", part).strip())
        name = canonical_name(part) if part else ""
        if name and name not in out["ingredients"]:
            out["ingredients"].append(name)
    if out["time_limit"] is not None and float(out["time_limit"]).is_integer():
        out["time_limit"] = int(out["time_limit"])
    out["ingredients"].sort()
    return out


# ------------------------------------------------------------------ checks
PARAPHRASES = [   # free-text phrasings the fixed-format queries never use
    ("rice, eggs and spinach in 20 minutes, no oven", (["egg", "rice", "spinach"], 20, [], ["oven"])),
    ("dinner with chicken thighs and potatoes in the crock-pot", (["chicken thigh", "potato"], None, ["slow cooker"], [])),
    ("I have salmon and lemon, want to use the grill, under 30 mins", (["lemon", "salmon"], 30, ["grill"], [])),
    ("shrimp & garlic, ready in 15 min", (["garlic", "shrimp"], 15, [], [])),
    ("ground beef, potatoes; without a stove", (["ground beef", "potato"], None, [], ["stovetop"])),
    ("bananas plus yogurt using a blender, 5 minutes", (["banana", "yogurt"], 5, ["blender"], [])),
    ("pork chops, apples, slow cooker", (["apple", "pork chop"], None, ["slow cooker"], [])),
    ("chicken breast, rice, half an hour", (["chicken breast", "rice"], 30, [], [])),
    ("sausage and potatoes, 1 hour, oven", (["potato", "sausage"], 60, ["oven"], [])),
    ("eggs, cheddar cheese, not in the microwave", (["cheddar cheese", "egg"], None, [], ["microwave"])),
    ("frozen peas, refrigerated biscuits, 20-minute", (["frozen pea", "refrigerated biscuit"], 20, [], [])),
    ("oats, peanut butter, no-oven", (["oats", "peanut butter"], None, [], ["oven"])),
]


def gold_of(q: dict) -> dict:
    """The structured version of a query in queries/*.json, in the parser's terms."""
    return {"ingredients": sorted({canonical_name(c) for c in q["ingredients"]}),
            "time_limit": q.get("time_limit"), "require": sorted(q.get("require") or []),
            "exclude": sorted(q.get("exclude") or [])}


def compare(parsed: dict, gold: dict) -> dict:
    tl = lambda v: None if v is None else float(v)
    return {"ingredients": parsed["ingredients"] == gold["ingredients"],
            "time_limit": tl(parsed["time_limit"]) == tl(gold["time_limit"]),
            "equipment": sorted(parsed["require"]) == gold["require"] and sorted(parsed["exclude"]) == gold["exclude"]}


def run_paraphrases(log=print) -> int:
    ok = 0
    for text, (ing, tl, req, exc) in PARAPHRASES:
        p = parse_query(text)
        good = (p["ingredients"], p["time_limit"], sorted(p["require"]), sorted(p["exclude"])) == (sorted(ing), tl, sorted(req), sorted(exc))
        ok += good
        if not good:
            log(f"  paraphrase MISS: {text!r} -> {p}")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?", help="a query to parse")
    ap.add_argument("--check", nargs="+", help="queries JSON files to check the parser against")
    ap.add_argument("--csv", default=None, help="with --check: write per-query results here")
    a = ap.parse_args(argv)
    if a.text:
        print(json.dumps(parse_query(a.text), indent=2))
    if not a.check:
        if not a.text:
            ap.print_help()
        return
    rows, fields = [], ("ingredients", "time_limit", "equipment")
    for path in a.check:
        for q in json.load(open(path, encoding="utf-8")):
            p, g = parse_query(q["text"]), gold_of(q)
            ok = compare(p, g)
            rows.append({"file": os.path.basename(path), "qid": q["qid"], "text": q["text"], **{f"{k}_ok": v for k, v in ok.items()},
                         "parsed": json.dumps(p), "gold": json.dumps(g)})
            if not all(ok.values()):
                print(f"  MISS Q{q['qid']}: {q['text']!r}\n       parsed {p}\n       gold   {g}")
    n = len(rows)
    print(f"\nparser vs structured queries: {sum(all(r[f + '_ok'] for f in fields) for r in rows)}/{n} fully correct")
    for f in fields:
        print(f"  {f:<12} {sum(r[f + '_ok'] for r in rows)}/{n}")
    k = run_paraphrases()
    print(f"free-text paraphrases: {k}/{len(PARAPHRASES)} parsed as intended")
    if a.csv:
        os.makedirs(os.path.dirname(a.csv) or ".", exist_ok=True)
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"wrote {a.csv}")


if __name__ == "__main__":
    main()
