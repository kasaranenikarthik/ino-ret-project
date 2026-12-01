"""
recipe_infer.py - rule-based inference of EQUIPMENT and TIME from recipe text.

Built for 100K+ recipes (RecipeNLG-style rows: directions, ingredient
measurement strings, NER ingredient names). Stdlib only (Parquet chunks need pyarrow); returns plain dicts.

Complexity
----------
* Text is tokenized ONCE per function ([a-z]+ words with offsets).
* Verbs: O(1) dict lookup per token.
* Equipment: token trie (longest match), O(tokens x longest phrase) and
  independent of vocabulary size - add 500 synonyms and per-recipe cost
  stays flat. (A big regex alternation is O(text x number of patterns).)
* A handful of small regexes (durations, "bring to a boil", dimensions like
  "13 x 9-inch dish") run only on sentences that pass a cheap substring check.
=> O(len(text)) per recipe, O(total characters) for the corpus. Functions are
pure, so process_records() fans out across CPU cores with multiprocessing.

No LLM in the hot path: assess_quality() flags rows the rules can't be trusted
on (mostly truncated directions); only that subset, if anything, should go to
an LLM as an offline batch job (build_llm_prompt keeps the same vocabulary).
"""
from __future__ import annotations

import ast
import csv
import glob
import json
import os
import re
import sys
import time
from bisect import bisect_left
from typing import Iterable, Iterator

# =============================================================================
# Text helpers
# =============================================================================
_TRANSLATE = str.maketrans({
    "½": " 1/2", "¼": " 1/4", "¾": " 3/4", "⅓": " 1/3", "⅔": " 2/3", "⅛": " 1/8",
    "º": "°", "–": "-", "—": "-", "’": "'", "é": "e", "è": "e",
})
_ABBR = re.compile(r"\b(c|tsp|tbsp|tbs|oz|lb|lbs|pkg|pkgs|approx|min|mins|hr|hrs|qt|pt|doz|sq|gal)\.")
_SENT_SEP = re.compile(r"(?<=[.!?;])\s+|\n+")
_WORD = re.compile(r"[a-z]+")


def as_list(field) -> list[str]:
    """Accept a list, a JSON/Python-literal list string (as stored in the CSV), or plain text."""
    if field is None:
        return []
    if hasattr(field, "tolist") and not isinstance(field, str):   # numpy array from pandas/Parquet
        field = field.tolist()
    if isinstance(field, (list, tuple)):
        return [str(x) for x in field]
    s = str(field).strip()
    if s.startswith("["):
        try:
            return [str(x) for x in json.loads(s)]
        except ValueError:
            try:
                return [str(x) for x in ast.literal_eval(s)]
            except (ValueError, SyntaxError):
                pass
    return [s] if s else []


# Fixed schema of the Parquet chunks. Note the renames vs. the original RecipeNLG CSV:
#   ingredients_measurements = full ingredient lines   (RecipeNLG "ingredients")
#   ingredients              = ingredient names only   (RecipeNLG "NER")
PARQUET_COLS = ["id", "title", "ingredients_measurements", "directions", "link", "source", "ingredients"]


def resolve_parquet_columns(names, path: str = "") -> dict:
    """
    Match a file's actual column names to PARQUET_COLS, ignoring case, surrounding
    spaces and a byte-order mark. Returns {actual_name: expected_name}; on a real
    mismatch, stops and prints the columns the file DOES have.
    """
    norm = {}
    for n in names:
        norm.setdefault(str(n).replace("\ufeff", "").strip().lower(), n)
    colmap, missing = {}, []
    for c in PARQUET_COLS:
        if c in norm:
            colmap[norm[c]] = c
        else:
            missing.append(c)
    if missing:
        raise SystemExit(f"{path}: missing columns {missing}\n"
                         f"  columns found in the file: {list(names)}\n"
                         f"  columns expected:          {PARQUET_COLS}")
    return colmap


def canonical_record(rec: dict) -> dict:
    """Map a Parquet-schema row onto the names used internally (RecipeNLG's originals)."""
    if "ingredients_measurements" not in rec:
        return rec                                   # already RecipeNLG CSV naming
    out = {k: v for k, v in rec.items() if k not in ("ingredients", "ingredients_measurements")}
    out["ingredients"] = rec.get("ingredients_measurements")
    out["NER"] = rec.get("ingredients")
    return out


def _normalize(steps: list[str]) -> str:
    # protect "1 c. flour" so it doesn't split into two sentences
    return _ABBR.sub(r"\1", "\n".join(steps).translate(_TRANSLATE).lower())


def _tokens(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(), m.start(), m.end()) for m in _WORD.finditer(text)]


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for m in _SENT_SEP.finditer(text):
        spans.append((start, m.start()))
        start = m.end()
    spans.append((start, len(text)))
    return [(s, e) for s, e in spans if e - s > 2]


def _forms(spec: str) -> list[str]:
    return spec.split()


# =============================================================================
# Verb lexicon (shared by time + equipment)
#   key: (category, default minutes when its sentence has no explicit time, word forms)
# =============================================================================
_VERBS: dict[str, tuple[str, float, str]] = {
    # heat / cooking (mostly hands-off)
    "bake": ("cook", 30, "bake bakes baked baking"),
    "roast": ("cook", 40, "roast roasts roasted roasting"),
    "broil": ("cook", 5, "broil broils broiled broiling"),
    "grill": ("cook", 12, "grill grills grilled grilling"),
    "simmer": ("cook", 15, "simmer simmers simmered simmering"),
    "boil": ("cook", 10, "boil boils boiled boiling"),
    "cook": ("cook", 10, "cook cooks cooked cooking"),
    "fry": ("cook", 8, "fry fried frying"),             # not "fries" (the food: "cook fries 12 minutes")
    "saute": ("cook", 5, "saute sautes sauteed sauteing"),
    "brown": ("cook", 8, "brown browns browned browning"),
    "toast": ("cook", 4, "toast toasts toasted toasting"),
    "microwave": ("cook", 3, "microwave microwaves microwaved microwaving"),
    "poach": ("cook", 8, "poach poaches poached poaching"),
    "steam": ("cook", 10, "steam steams steamed steaming"),
    "braise": ("cook", 90, "braise braises braised braising"),
    "heat": ("cook", 3, "heat heats heated heating"),
    "sear": ("cook", 4, "sear sears seared searing"),
    "melt": ("cook", 3, "melt melts melted melting"),
    "caramelize": ("cook", 15, "caramelize caramelizes caramelized caramelizing caramelise caramelised"),
    # passive / resting
    "refrigerate": ("rest", 60, "refrigerate refrigerates refrigerated refrigerating"),
    "chill": ("rest", 60, "chill chills chilling"),            # not "chilled" (adjective)
    "freeze": ("rest", 120, "freeze freezing"),                # not "freezes very well"
    "marinate": ("rest", 60, "marinate marinates marinated marinating"),
    "cool": ("rest", 30, "cool cools cooled cooling"),
    "rise": ("rest", 60, "rise rises risen rising"),
    "soak": ("rest", 30, "soak soaks soaked soaking"),
    "steep": ("rest", 5, "steep steeps steeped steeping"),
    "proof": ("rest", 60, "proof proofs proofed proofing"),
    "stand": ("rest", 10, "stand stands standing"),
    "sit": ("rest", 10, "sit sits sitting"),
    "rest": ("rest", 10, "rest rests rested resting"),
    "set": ("rest", 10, "set sets setting"),
    # hands-on (time comes from explicit mentions or the per-step baseline)
    "beat": ("active", 0, "beat beats beaten beating"),
    "mix": ("active", 0, "mix mixes mixed mixing"),
    "whisk": ("active", 0, "whisk whisks whisked whisking"),
    "knead": ("active", 0, "knead kneads kneaded kneading"),
    "stir": ("active", 0, "stir stirs stirred stirring stirr"),
    "shake": ("active", 0, "shake shakes shaken shaking"),
    "blend": ("active", 0, "blend blends blended blending"),
    "process": ("active", 0, "process processes processed processing"),
    "pulse": ("active", 0, "pulse pulses pulsed pulsing"),
    "whip": ("active", 0, "whip whips whipped whipping"),
    "fold": ("active", 0, "fold folds folded folding"),
}
_VERB_FORM = {f: k for k, (_, _, spec) in _VERBS.items() for f in _forms(spec)}
_VCAT = {k: v[0] for k, v in _VERBS.items()}
_VDEF = {k: v[1] for k, v in _VERBS.items()}
# A verb-looking word preceded / followed by these is a noun or adjective
# ("remove from heat", "until browned", "pre-heat", "baking soda", "set aside").
_PREV_BLOCK = frozenset("""no not never t without air pre from over off on onto the a an prepare preheat preheated low medium high
    when once until golden lightly is are turns turn still in into your hot cake pudding soup drink sweet""".split())
_NEXT_BLOCK = frozenset("""soda powder dish sheet pan mix spray paper rack grate marks
    of aside well chocolate cups mixer mitt mitts safe""".split())
# blocks that only apply to one verb ("brown sugar", "boiling water" - but "cook rice" is a step)
_NEXT_BLOCK_BY_VERB = {"brown": frozenset("sugar rice bread gravy butter".split()),
                       "boil": frozenset({"water"}), "set": frozenset({"aside"})}


def _verbs(toks) -> list[tuple[int, int, str]]:
    """Guarded verb hits as (start, end, verb_key), in text order."""
    out, n = [], len(toks)
    for i, (w, s, e) in enumerate(toks):
        key = _VERB_FORM.get(w)
        if key is None:
            continue
        nxt = toks[i + 1][0] if i + 1 < n else ""
        if (i and toks[i - 1][0] in _PREV_BLOCK) or nxt in _NEXT_BLOCK or nxt in _NEXT_BLOCK_BY_VERB.get(key, ()):
            continue
        out.append((s, e, key))
    return out


_KNIFE_VERBS = frozenset("chop dice mince slice cube julienne core halve quarter trim cut".split())
_GRATE_VERBS = frozenset("grate zest shred".split())

# =============================================================================
# TIME
# =============================================================================
_NUM = (r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?|a\s+few|a\s+couple(?:\s+of)?|half\s+an?|"
        r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|"
        r"thirty|forty[\s-]five|forty|sixty|ninety|several|few|couple(?:\s+of)?|an?")
_TIME_RE = re.compile(
    rf"\b(?P<a>{_NUM})(?:\s*(?:-|to|or)\s*(?P<b>{_NUM}))?"
    r"(?:[\s-]+(?:more|additional|extra|longer))?"
    r"[\s-]*(?P<unit>sec(?:ond)?s?|min(?:ute)?s?|h(?:ou)?rs?|days?)\b"
    r"(?P<half>\s+and\s+a\s+half)?"
    r"(?P<side>\s+(?:on\s+)?(?:each|per)\s+side)?"
    r"(?!\s+(?:time|layer|batch|coat|increments?|intervals?|ahead|in\s+advance))"
)
_UNIT_HINTS = ("min", "hour", "hr", "sec", "day")
_STORAGE_BEFORE = re.compile(r"(?:up\s+to|keeps?|stored?|lasts?|will\s+keep)\s*$")
_TO_A_BOIL = re.compile(r"\bto\s+a\s+(?:full\s+|rolling\s+|gentle\s+|low\s+)?(?:simmer|boil)\b")
_COOL_COMPLETELY = re.compile(r"\bcool(?:s|ed)?\s+(?:\w+\s+){0,3}?completely\b")
_SERVE_LATER = re.compile(r"until\s+(?:ready\s+to\s+serve|serving)")
_WORDNUM = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "forty five": 45,
    "forty-five": 45, "sixty": 60, "ninety": 90, "few": 3, "a few": 3, "several": 5,
    "couple": 2, "a couple": 2, "couple of": 2, "a couple of": 2, "half a": 0.5, "half an": 0.5,
}
_UNIT_MIN = {"s": 1 / 60, "m": 1.0, "h": 60.0, "d": 1440.0}

# Ingredient lines: hands-on prep ("1 onion, chopped") and implied cooking.
_PREP_MIN = {"chopped": 2, "diced": 2, "minced": 2, "sliced": 2, "cubed": 2, "julienned": 3,
             "cored": 1, "halved": 1, "quartered": 1, "trimmed": 1, "cut": 2, "peeled": 1,
             "pitted": 5, "deveined": 4, "grated": 3, "zested": 2, "crumbled": 1,
             "mashed": 2, "seeded": 2}
_PACKAGED = frozenset("can cans canned pkg pkgs package packages box jar bottle container bag carton envelope".split())
_KNIFE_MEAS = frozenset("chopped diced minced sliced cubed julienned cored halved quartered trimmed cut seeded deveined".split())
_GRATER_MEAS = frozenset("grated zested zest".split())


def _num(s: str) -> float:
    s = " ".join(s.split())
    if s in _WORDNUM:
        return float(_WORDNUM[s])
    total = 0.0
    for part in s.split(" "):
        if "/" in part:
            n, d = part.split("/", 1)
            total += float(n) / float(d) if float(d) else 0.0
        else:
            total += float(part)
    return total


def _measurement_info(line: str):
    """-> (packaged, words, prep_minutes, cook_minutes) for one ingredient line."""
    words = _WORD.findall(line.translate(_TRANSLATE).lower())
    wset = set(words)
    cook = 0.0
    for i, w in enumerate(words):
        if w == "cooked" and (i == 0 or words[i - 1] != "fully"):
            cook += 15                                  # "bacon, cooked and crumbled"
        elif w == "melted":
            cook += 2
    packaged = bool(wset & _PACKAGED)
    prep = 0.0
    if not packaged:                                    # canned/boxed items come prepped
        prep = sum(_PREP_MIN.get(w, 0) for w in words)
        for i in range(1, len(words)):
            if words[i] == "shredded" and words[i - 1] in ("finely", "freshly"):
                prep += 3
    return packaged, words, prep, cook


def _classify(verbs, lo: int, start: int, end: int) -> str:
    """Category of the action governing a time mention at [start, end)."""
    clause = [v for v in verbs if lo <= v[0] < start]
    if clause:
        cat = _VCAT[clause[-1][2]]
        # "continue simmering, stirring 3 minutes": the stirring is concurrent with cooking
        if cat == "active" and any(_VCAT[v[2]] == "cook" for v in clause[:-1]):
            return "cook"
        return cat
    after = [v for v in verbs if v[0] >= end]
    return _VCAT[after[0][2]] if after else "cook"


_NATURAL_RELEASE = re.compile(r"\bnatural(?:ly)?\s+releas|\breleas\w*\s+(?:\w+\s+){0,3}?naturally\b")


def infer_time(directions, measurements=None, details: bool = False) -> dict:
    """
    Estimate prep / cook / rest / total minutes for one recipe.

    Explicit durations ("35-40 minutes", "1 1/2 hours", "4 to 6 minutes on each
    side") are summed as ranges. Steps that cook or rest with no stated duration
    ("bake until brown", "cool") get a per-verb default and count as estimated.
    Hands-on prep = 1 min per instruction sentence + knife/grater work implied by
    the ingredient lines. Steps are summed serially, so total is an upper-ish
    bound (parallel work such as preheating or boiling pasta is not overlapped).

    details=True adds "events": every stated duration and every estimated
    (unstated) step with its sentence, so a grader can show its evidence.
    """
    text = _normalize(as_list(directions))
    events: list[dict] = []
    toks = _tokens(text)
    tstarts = [t[1] for t in toks]
    verbs = _verbs(toks)
    vstarts = [v[0] for v in verbs]
    acc = {"prep": [0.0, 0.0, 0.0], "cook": [0.0, 0.0, 0.0], "rest": [0.0, 0.0, 0.0]}  # point, lo, hi
    n_explicit = n_estimated = 0
    est_minutes = 0.0

    def add(cat, point, lo, hi):
        b = acc["prep" if cat == "active" else cat]
        b[0] += point; b[1] += lo; b[2] += hi

    for s, e in _sentence_spans(text):
        ti, tj = bisect_left(tstarts, s), bisect_left(tstarts, e)
        if ti == tj:
            continue                                     # e.g. a bare "1." step marker
        sverbs = verbs[bisect_left(vstarts, s):bisect_left(vstarts, e)]
        add("active", 1.0, 0.5, 1.5)                     # baseline per instruction
        tasks = 0
        for k in range(ti, tj):
            w = toks[k][0]
            if w in _KNIFE_VERBS and not (w == "cut" and k + 1 < tj and toks[k + 1][0] == "in"):
                tasks += 2
            elif w in _GRATE_VERBS:
                tasks += 3
        if tasks:
            add("active", tasks, tasks * 0.5, tasks * 1.5)

        seg = text[s:e]
        found, prev_end = False, s
        if any(h in seg for h in _UNIT_HINTS):
            for tm in _TIME_RE.finditer(text, s, e):
                if _STORAGE_BEFORE.search(text, max(s, tm.start() - 25), tm.start()):
                    continue                             # "keeps up to 3 days"
                mult = _UNIT_MIN[tm.group("unit")[0]] * (2 if tm.group("side") else 1)
                half = 0.5 if tm.group("half") else 0.0
                a = _num(tm.group("a")) + half
                b = _num(tm.group("b")) + half if tm.group("b") else a
                lo, hi = sorted((a * mult, b * mult))
                cat = _classify(sverbs, prev_end, tm.start(), tm.end())
                add(cat, (lo + hi) / 2, lo, hi)
                events.append({"type": "stated", "cat": cat, "lo": lo, "hi": hi,
                               "phrase": tm.group().strip(), "text": seg.strip()})
                n_explicit += 1
                found, prev_end = True, tm.end()
        if "overnight" in seg:
            add("rest", 480, 360, 720); n_explicit += 1; found = True
            events.append({"type": "stated", "cat": "rest", "lo": 360, "hi": 720,
                           "phrase": "overnight", "text": seg.strip()})
        if found:
            continue

        # ---- no explicit duration in this sentence: estimate from its verbs ----
        boil = _TO_A_BOIL.search(text, s, e) if "to a" in seg else None
        if boil:                                          # "bring to a boil"
            add("cook", 5, 2.5, 7.5); n_estimated += 1; est_minutes += 5
            events.append({"type": "estimated", "cat": "cook", "minutes": 5, "verb": "bring to a boil",
                           "source": "directions", "text": seg.strip()})
            sverbs = [v for v in sverbs if not (boil.start() <= v[0] < boil.end())]
        cook_d = max((_VDEF[k] for _, _, k in sverbs if _VCAT[k] == "cook"), default=0)
        rest_d = max((_VDEF[k] for _, _, k in sverbs if _VCAT[k] == "rest"), default=0)
        if rest_d and "completely" in seg and _COOL_COMPLETELY.search(seg):
            rest_d = max(rest_d, 60)
        if rest_d and _SERVE_LATER.search(seg):
            rest_d = 0                                    # "refrigerate until ready to serve"
        if _NATURAL_RELEASE.search(seg):                 # pressure cooker, length unstated
            rest_d = max(rest_d, 15)
        for cat, d in (("cook", cook_d), ("rest", rest_d)):
            if d:
                add(cat, d, d * 0.5, d * 1.5); n_estimated += 1; est_minutes += d
                verb = next((k for _, _, k in sverbs if _VCAT[k] == cat and _VDEF[k] == d),
                            "natural release" if cat == "rest" else cat)
                events.append({"type": "estimated", "cat": cat, "minutes": d, "verb": verb,
                               "source": "directions", "text": seg.strip()})

    for line in as_list(measurements):
        _, _, prep, cook = _measurement_info(line)
        if cook:
            add("cook", cook, cook * 0.5, cook * 1.6); n_estimated += 1; est_minutes += cook
            events.append({"type": "estimated", "cat": "cook", "minutes": cook,
                           "verb": "precooked ingredient" if cook >= 15 else "melted ingredient",
                           "source": "ingredients", "text": line.translate(_TRANSLATE).lower().strip()})
        if prep:
            add("active", prep, prep * 0.5, prep * 1.5)

    total = sum(v[0] for v in acc.values())
    r = lambda x: round(x, 1)
    out = {
        "prep_min": r(acc["prep"][0]),
        "cook_min": r(acc["cook"][0]),
        "rest_min": r(acc["rest"][0]),
        "total_min": r(total),
        "total_min_low": r(sum(v[1] for v in acc.values())),
        "total_min_high": r(sum(v[2] for v in acc.values())),
        "time_bucket": time_bucket(total),
        "n_explicit_times": n_explicit,
        "n_estimated_times": n_estimated,
        "estimated_share": r(est_minutes / total) if total else 0.0,
    }
    if details:
        out["events"] = events
    return out


def time_bucket(minutes: float) -> str:
    for cap, label in ((15, "<=15"), (30, "<=30"), (60, "<=60"), (120, "<=120")):
        if minutes <= cap:
            return label
    return ">120"


# =============================================================================
# EQUIPMENT vocabulary
#   canonical: (kind, slot, phrases)   kind: appliance | tool | serve | generic | ignore
#   slot drives fallbacks: an implied item ("saute" -> skillet) is only added
#   when nothing explicit already fills that slot (pot / saucepan / skillet).
#   Phrases are space-separated words; plurals of the last word are automatic.
# =============================================================================
_EQUIP: dict[str, tuple[str, str, list[str]]] = {
    "_ignore": ("ignore", "", ["salt shaker", "side dish", "main dish", "pot pie", "pot roast", "pot luck",
                               "pot sticker", "pot holder", "oven mitt", "freezes well", "freezes very well",
                               "glass measuring cup", "glass jar"]),
    # appliances
    "slow cooker": ("appliance", "", ["slow cooker", "crock pot", "crockpot", "slow cook", "slow cooking"]),
    "pressure cooker": ("appliance", "", ["pressure cooker", "instant pot", "instapot", "pressure cook", "pressure cooking",
                                               "high pressure", "natural release", "quick release"]),
    "air fryer": ("appliance", "", ["air fryer", "airfryer", "air fry", "air fried", "air frying"]),
    "deep fryer": ("appliance", "", ["deep fryer"]),
    "toaster": ("appliance", "", ["toaster", "toaster oven"]),
    "waffle iron": ("appliance", "", ["waffle iron", "waffle maker"]),
    "rice cooker": ("appliance", "", ["rice cooker"]),
    "oven": ("appliance", "oven", ["oven", "broiler"]),
    "stovetop": ("appliance", "", ["stove", "stovetop", "stove top", "burner"]),
    "microwave": ("appliance", "", ["microwave", "microwaved", "microwaving"]),
    "grill": ("appliance", "", ["grill", "grilled", "grilling", "grill rack", "grill grate", "grill pan",
                                "barbecue", "bbq"]),
    "refrigerator": ("appliance", "", ["refrigerate", "refrigerated", "refrigerating", "refrigerator",
                                       "fridge", "chill", "chilling"]),
    "freezer": ("appliance", "", ["freezer", "freeze", "freezing"]),
    "electric mixer": ("appliance", "beater", ["electric mixer", "hand mixer", "stand mixer", "mixer",
                                               "electric beater"]),
    "food processor": ("appliance", "processor", ["food processor"]),
    "blender": ("appliance", "processor", ["blender", "immersion blender", "stick blender"]),
    # stovetop vessels
    "pot": ("tool", "stove_vessel", ["pot", "dutch oven", "stock pot", "stockpot", "soup pot", "kettle",
                                     "cast iron pot", "iron pot"]),
    "skillet": ("tool", "stove_vessel", ["skillet", "cast iron skillet", "iron skillet", "frying pan",
                                         "fry pan", "saute pan", "griddle", "wok"]),
    "saucepan": ("tool", "stove_vessel", ["saucepan", "sauce pan", "double boiler"]),
    # bakeware (dimension phrases like "13 x 9-inch dish" handled by _DIM_RE)
    "baking dish": ("tool", "bakeware", ["baking dish", "baking pan", "casserole dish", "ovenproof dish",
                                         "oven proof dish", "gratin dish", "roasting pan", "cake pan",
                                         "square pan", "glass baking dish", "glass dish", "glass pan",
                                         "square baking dish"]),
    "bundt pan": ("tool", "bakeware", ["bundt", "bundt pan", "tube pan"]),
    "loaf pan": ("tool", "bakeware", ["loaf pan", "bread pan"]),
    "muffin tin": ("tool", "bakeware", ["muffin tin", "muffin pan", "muffin cup", "cupcake pan", "cupcake liner"]),
    "pie dish": ("tool", "bakeware", ["pie plate", "pie dish", "pie pan", "pie tin"]),
    "springform pan": ("tool", "bakeware", ["springform", "springform pan", "spring form pan"]),
    "pizza pan": ("tool", "bakeware", ["pizza pan", "pizza stone"]),
    "baking sheet": ("tool", "bakeware", ["baking sheet", "cookie sheet", "sheet pan", "jelly roll pan",
                                          "jellyroll pan"]),
    "ramekins": ("tool", "bakeware", ["ramekin"]),
    # mixing vessels
    "mixing bowl": ("tool", "mixing", ["bowl", "mixing bowl", "glass bowl"]),
    "zip-top bag": ("tool", "mixing", ["zip top", "zip top bag", "zip top plastic bag", "zip lock",
                                       "zip lock bag", "ziplock", "ziplock bag", "ziploc", "ziploc bag",
                                       "plastic bag", "resealable bag", "resealable plastic bag"]),
    "cocktail shaker": ("tool", "mixing", ["shaker", "cocktail shaker"]),
    # tools
    "whisk": ("tool", "beater", ["whisk", "whisked", "whisking", "wire whisk"]),
    "knife": ("tool", "", ["knife"]),
    "cutting board": ("tool", "", ["cutting board", "chopping board"]),
    "spatula": ("tool", "", ["spatula"]),
    "wooden spoon": ("tool", "", ["wooden spoon"]),
    "slotted spoon": ("tool", "", ["slotted spoon"]),
    "spoon": ("tool", "", ["spoon"]),
    "ladle": ("tool", "", ["ladle", "ladled", "ladling"]),
    "tongs": ("tool", "", ["tongs"]),
    "colander": ("tool", "", ["colander"]),
    "strainer": ("tool", "", ["strainer", "sieve", "fine mesh strainer", "cheesecloth"]),
    "grater": ("tool", "", ["grater", "box grater", "zester", "microplane"]),
    "vegetable peeler": ("tool", "", ["peeler", "vegetable peeler"]),
    "rolling pin": ("tool", "", ["rolling pin"]),
    "pastry blender": ("tool", "", ["pastry blender", "pastry cutter"]),
    "pastry bag": ("tool", "", ["pastry bag", "piping bag", "decorating bag"]),
    "pastry brush": ("tool", "", ["pastry brush", "brush", "brushed"]),
    "kitchen scissors": ("tool", "", ["scissors", "kitchen scissors", "shears", "kitchen shears"]),
    "thermometer": ("tool", "", ["thermometer", "candy thermometer", "meat thermometer",
                                 "instant read thermometer"]),
    "wire rack": ("tool", "", ["wire rack", "cooling rack"]),
    "parchment paper": ("tool", "", ["parchment", "parchment paper", "parchment lined"]),
    "aluminum foil": ("tool", "", ["foil", "aluminum foil", "tin foil"]),
    "plastic wrap": ("tool", "", ["plastic wrap", "cling film", "cling wrap"]),
    "skewers": ("tool", "", ["skewer"]),
    "mortar and pestle": ("tool", "", ["mortar", "mortar and pestle", "pestle"]),
    "meat mallet": ("tool", "", ["mallet", "meat mallet"]),
    # serveware (dropped unless include_serveware=True)
    "serving dish": ("serve", "", ["serving dish", "serving platter", "serving plate", "serving bowl",
                                   "serving tray", "platter", "shallow bowl", "soup bowl", "punch bowl", "plate"]),
    "glass": ("serve", "", ["glass", "collins glass", "highball glass", "rocks glass", "martini glass",
                            "cocktail glass", "wine glass", "coupe glass"]),
    # ambiguous; resolved after the scan
    "pan": ("generic", "", ["pan"]),
    "dish": ("generic", "", ["dish"]),
}
_KIND = {k: v[0] for k, v in _EQUIP.items()}
_SLOT = {k: v[1] for k, v in _EQUIP.items()}


def _plurals(w: str) -> list[str]:
    if w in ("knife",):
        return [w, "knives"]
    if w.endswith(("s", "sh", "ch", "x")):
        return [w, w + "es"] if not w.endswith("s") else [w]
    return [w, w + "s"]


def _build_trie() -> dict:
    trie: dict = {}
    for canon, (_, _, phrases) in _EQUIP.items():
        for ph in phrases:
            words = ph.split()
            for last in _plurals(words[-1]):
                node = trie
                for w in words[:-1] + [last]:
                    node = node.setdefault(w, {})
                node.setdefault("$", canon)        # "$" can't collide: tokens are [a-z]+
    return trie


_TRIE = _build_trie()
_DIM_RE = re.compile(r"\b\d+\s*(?:x|by)\s*\d+(?:\s*(?:x|by)\s*\d+)?(?:[\s-]*(?:inch(?:es)?|in|\"))?"
                     r"\s+(?:baking\s+|glass\s+|square\s+)?(?:dish|pan)(?:es|s)?\b")


def _equip_hits(text: str, toks) -> list[tuple[int, int, str]]:
    """Longest-match phrase lookup over tokens -> sorted (start, end, canonical)."""
    hits = [(m.start(), m.end(), "baking dish") for m in _DIM_RE.finditer(text)]
    dim_spans = [(a, b) for a, b, _ in hits]
    i, n = 0, len(toks)
    while i < n:
        node = _TRIE.get(toks[i][0])
        if node is None or (dim_spans and any(a <= toks[i][1] < b for a, b in dim_spans)):
            i += 1
            continue
        best, best_j, j = node.get("$"), i, i
        while j + 1 < n:
            gap = text[toks[j][2]:toks[j + 1][1]]
            if gap.strip(" -\t\n"):                 # punctuation breaks a phrase
                break
            node = node.get(toks[j + 1][0])
            if node is None:
                break
            j += 1
            if "$" in node:
                best, best_j = node["$"], j
        if best:
            hits.append((toks[i][1], toks[best_j][2], best))
            i = best_j + 1
        else:
            i += 1
    hits.sort()
    return hits


# =============================================================================
# EQUIPMENT inference
# =============================================================================
_NEGATION = re.compile(r"\b(?:do\s+not|don't|never|without|instead\s+of|no\s+need\s+(?:for|to\s+use))\b[^.;,]*$")
_OR_GAP = re.compile(r"\s*,?\s*or\s+(?:an?\s+|the\s+)?(?:[\w-]+\s+){0,3}$")
_PAREN = re.compile(r"\([^)]*\)")
_OPT_PAREN = re.compile(r"\(\s*(?:or|optional|if\s+desired)\b")
_SERVE_CTX = re.compile(r"\b(?:serve|serving|divide|garnish)\b[^.;]*$")
_SERVE_RECLASS = {"mixing bowl", "dish", "pan"}
# "Mix flour ... in large pan": the mixing happens in that vessel, no bowl needed.
_IN_VESSEL = re.compile(r"\b(?:in|into)\s+(?:an?\s+|the\s+)?(?:[\w-]+\s+){0,3}"
                        r"(?:pans?|pots?|saucepan|skillet|dish|bag|shaker|blender|processor|glass)\b")

_OVEN, _STOVE = [("oven", None)], [("stovetop", None)]
_BOWL, _KNIFE = [("mixing bowl", "mixing")], [("knife", None), ("cutting board", None)]
# verb -> implied equipment as (canonical, slot-that-must-be-empty or None)
_VERB_EQUIP = {
    "bake": _OVEN + [("baking dish", "bakeware")], "roast": _OVEN + [("baking dish", "bakeware")],
    "broil": _OVEN,
    "saute": _STOVE + [("skillet", "stove_vessel")], "fry": _STOVE + [("skillet", "stove_vessel")],
    "sear": _STOVE + [("skillet", "stove_vessel")], "brown": _STOVE + [("skillet", "stove_vessel")],
    "simmer": _STOVE + [("saucepan", "stove_vessel")], "boil": _STOVE + [("saucepan", "stove_vessel")],
    "poach": _STOVE + [("saucepan", "stove_vessel")], "braise": _STOVE + [("pot", "stove_vessel")],
    "mix": _BOWL, "whisk": _BOWL,
    "beat": [("whisk", "beater")],
    "process": [("food processor", "processor")], "pulse": [("food processor", "processor")],
}
# single words that imply equipment
_WORD_EQUIP = {**{w: _KNIFE for w in _KNIFE_VERBS},
               **{w: [("grater", None)] for w in _GRATE_VERBS},
               **{w: [("colander", None)] for w in ("drain", "drains", "draining")},
               **{w: [("strainer", None)] for w in ("strain", "strains", "straining")},
               **{w: _BOWL for w in ("combine", "combines", "combined", "combining",
                                     "toss", "tosses", "tossed", "tossing")},
               **{w: [("blender", "processor")] for w in ("puree", "pureed", "purees")}}
# phrase-level implications: (cheap substring prefilter, regex, outputs)
_PHRASE_EQUIP = [
    ("heat", re.compile(r"\bpre-?heat(?:ed|ing)?\b(?!\s+(?:the\s+|a\s+|your\s+)?(?:grill|skillet|pan|griddle|waffle|broiler|oil|barbecue|air[\s-]*fryer|toaster|smoker|"
                        r"slow\s+cooker|pressure\s+cooker|instant\s+pot|panini))"), _OVEN),
    ("heat", re.compile(r"\bover\s+(?:a\s+)?(?:very\s+)?(?:low|medium|high|moderate|medium[\s-]+(?:high|low))(?:\s+to\s+\w+)?\s+heat\b|"
                        r"\b(?:remove|take)\s+(?:\w+\s+)?from\s+(?:the\s+)?heat\b|\bturn\s+off\s+(?:the\s+)?heat\b"), _STOVE),
    ("to a", _TO_A_BOIL, _STOVE + [("saucepan", "stove_vessel")]),
    ("out", re.compile(r"\broll(?:ed)?\s+(?:it\s+|the\s+dough\s+)?out\b"), [("rolling pin", None)]),
    ("together", re.compile(r"\bstir\s+together\b"), _BOWL),
]
# "350°" implies an oven unless the recipe fries (then it is the oil temperature).
_TEMP_RE = re.compile(r"\b[2-5]\d{2}\s*(?:°|\*|degrees?\b)")
_FAR = 10 ** 9


_NO_TEMP_OVEN = frozenset({"air fryer", "toaster", "deep fryer", "grill", "waffle iron",
                           "slow cooker", "pressure cooker"})
_STOVE_ITEMS = frozenset({"stovetop", "skillet", "saucepan", "pot"})
_IN_POT_SAUTE = re.compile(r"\b(?:saute|brown|sear)\s+(?:function|setting|mode|button|program)")


def infer_equipment(directions, measurements=None, include_serveware: bool = False,
                    evidence: bool = False) -> dict:
    """
    Infer equipment for one recipe.

    1. Explicit mentions: token-trie lookup against a canonical vocabulary
       (longest match wins), honoring negation ("do not use an electric mixer")
       and alternatives ("saucepan or iron skillet", "(or the food processor)"),
       which go to `optional`.
    2. Implied by actions: bake -> oven (+ baking dish if no bakeware named),
       saute -> stovetop (+ skillet if no stovetop vessel named), mix -> bowl ...
    3. Implied by ingredient lines: "onion, chopped" -> knife + cutting board,
       "carrots, finely shredded" -> grater (skipped for canned/packaged items).
    """
    text = _normalize(as_list(directions))
    toks = _tokens(text)
    opt_spans = ([m.span() for m in _PAREN.finditer(text) if _OPT_PAREN.match(m.group())]
                 if "(" in text else [])

    required: dict[str, int] = {}
    optional: set[str] = set()
    excluded: set[str] = set()
    serve: set[str] = set()
    generic: set[str] = set()
    prev_end = -1
    for s, e, name in _equip_hits(text, toks):
        kind = _KIND[name]
        if kind == "ignore":
            continue
        if name in _SERVE_RECLASS and _SERVE_CTX.search(text, max(0, s - 80), s):
            serve.add("serving dish"); prev_end = e; continue
        if kind == "serve":
            serve.add(name); prev_end = e; continue
        if _NEGATION.search(text, max(0, s - 40), s):
            excluded.add(name); continue
        is_opt = any(a <= s < b for a, b in opt_spans) or (
            prev_end >= 0 and s - prev_end < 30 and _OR_GAP.match(text, prev_end, s) is not None)
        prev_end = e
        if kind == "generic":
            generic.add(name)
        elif is_opt:
            optional.add(name)
        else:
            required.setdefault(name, s)
    filled = {_SLOT[n] for n in list(required) + list(optional) if _SLOT[n]}

    # ---- implied equipment, applied in text order so the first fallback fills
    #      its slot (brown -> skillet, then simmer adds no saucepan)
    verbs = _verbs(toks)
    has_fry = any(k == "fry" for _, _, k in verbs)
    triggers = [(s, _VERB_EQUIP[k]) for s, _, k in verbs if k in _VERB_EQUIP]
    for i, (w, s, _) in enumerate(toks):
        outs = _WORD_EQUIP.get(w)
        if outs and not (w == "cut" and i + 1 < len(toks) and toks[i + 1][0] == "in"):
            triggers.append((s, outs))
    for hint, rx, outs in _PHRASE_EQUIP:
        if hint in text:
            triggers.extend((m.start(), outs) for m in rx.finditer(text))
    temp_ok = not (has_fry or (_NO_TEMP_OVEN & required.keys()) or (_NO_TEMP_OVEN & optional)
                   or "thermometer" in text or "ball stage" in text)
    if temp_ok and ("°" in text or "*" in text or "degree" in text):
        triggers.extend((m.start(), _OVEN + [("baking dish", "bakeware")]) for m in _TEMP_RE.finditer(text))

    in_pot = "pressure cooker" in required or bool(_IN_POT_SAUTE.search(text))
    for pos, outs in sorted(triggers, key=lambda t: t[0]):
        for name, slot in outs:
            if name in excluded or (slot and slot in filled) or (in_pot and name in _STOVE_ITEMS):
                continue
            if name == "mixing bowl":
                ends = [x for x in (text.find(".", pos), text.find(";", pos)) if x != -1]
                if _IN_VESSEL.search(text, pos, min(ends) if ends else len(text)):
                    continue
            required.setdefault(name, pos)
            if slot:
                filled.add(slot)

    # ---- implied by ingredient lines
    for line in as_list(measurements):
        packaged, words, _, _ = _measurement_info(line)
        if packaged:
            continue
        wset = set(words)
        if wset & _KNIFE_MEAS:
            required.setdefault("knife", _FAR); required.setdefault("cutting board", _FAR)
        if wset & _GRATER_MEAS or any(words[i] == "shredded" and words[i - 1] in ("finely", "freshly")
                                      for i in range(1, len(words))):
            required.setdefault("grater", _FAR)

    # ---- resolve generic "pan"/"dish"; stovetop vessels imply a stovetop
    if "pan" in generic and not ({"bakeware", "stove_vessel"} & filled):
        if "oven" in required or "stovetop" not in required:
            required.setdefault("baking dish", _FAR)
        else:
            required.setdefault("skillet" if has_fry else "saucepan", _FAR)
    if "dish" in generic and "bakeware" not in filled:
        required.setdefault("baking dish", _FAR)
    if any(_SLOT[n] == "stove_vessel" for n in required):
        required.setdefault("stovetop", _FAR)

    optional -= required.keys()
    out = {
        "appliances": sorted(n for n in required if _KIND[n] == "appliance"),
        "tools": sorted(n for n in required if _KIND[n] == "tool"),
        "optional": sorted(optional),
    }
    if include_serveware:
        out["serveware"] = sorted(serve)
    if evidence:
        ev = {}
        for n, pos in required.items():
            if pos >= _FAR:
                ev[n] = "implied by an ingredient line or another item"
            else:
                a = text.rfind(".", 0, pos) + 1
                b = text.find(".", pos)
                ev[n] = " ".join(text[a:b if b != -1 else len(text)].split())[:160]
        out["evidence"] = ev
    return out


# =============================================================================
# QUALITY / CONFIDENCE  (which rows to trust, which to send to review or an LLM)
# =============================================================================
_GENERIC_WORDS = frozenset("""fresh freshly ground dried dry large small medium whole white black green red
    yellow sweet hot cold light dark all purpose chopped sliced minced diced plain unsalted salted
    mix cubes flavour flavor leaves extract""".split())
_ALL_ING = re.compile(r"\ball\s+(?:of\s+the\s+)?(?:remaining\s+)?ingredients\b")
_FIRST_N = re.compile(r"\bfirst\s+(\d+|two|three|four|five|six)\s+ingredients\b")


def _stem(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("oes"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def assess_quality(ner, directions, time_info: dict | None = None) -> dict:
    """
    Ingredient coverage = share of NER ingredients the directions actually use.
    Low coverage is a strong signal of truncated/incomplete directions, which
    no extractor can fix (an LLM would just guess the missing steps).
      low    -> directions likely incomplete: exclude, review, or LLM-flag
      medium -> directions fine, but time is mostly default estimates
      high   -> trust as is
    """
    text = _normalize(as_list(directions))
    tokens = {_stem(t) for t in set(_WORD.findall(text))}
    items, seen = [], set()
    for ing in as_list(ner):
        toks = tuple(_stem(t) for t in _WORD.findall(ing.lower()) if len(t) >= 3 and t not in _GENERIC_WORDS)
        if toks and toks not in seen:
            seen.add(toks); items.append(toks)
    if not items or _ALL_ING.search(text):
        coverage, uncovered = 1.0, 0
    else:
        m = _FIRST_N.search(text)
        first_n = int(_num(m.group(1))) if m else 0
        hits = [i < first_n or any(t in tokens for t in toks) for i, toks in enumerate(items)]
        coverage, uncovered = sum(hits) / len(hits), hits.count(False)

    if coverage < 0.4 or (uncovered >= 3 and coverage < 0.7):
        level = "low"
    elif coverage < 0.8 or (time_info and time_info.get("estimated_share", 0) > 0.5):
        level = "medium"
    else:
        level = "high"
    return {"ingredient_coverage": round(coverage, 2), "uncovered_ingredients": uncovered,
            "confidence": level, "needs_review": level == "low"}


# =============================================================================
# Batch drivers
# =============================================================================
DEFAULT_COLS = ("directions", "ingredients", "NER")   # RecipeNLG names: directions, measurement strings, NER


def process_recipe(rec: dict, directions_col: str = "directions",
                   measurements_col: str = "ingredients", ner_col: str = "NER",
                   as_lists: bool = False) -> dict:
    """One row in, one flat dict out. Equipment fields are '|'-joined strings
    (CSV) or real lists (as_lists=True, for Parquet). The recipe id is passed
    through when present. Rows in the Parquet schema (PARQUET_COLS) are mapped
    automatically."""
    if (measurements_col, ner_col) == ("ingredients", "NER"):
        rec = canonical_record(rec)
    d, m = rec.get(directions_col), rec.get(measurements_col)
    t = infer_time(d, m)
    eq = infer_equipment(d, m)
    q = assess_quality(rec.get(ner_col), d, t)
    out = {}
    rid = rec.get("id", rec.get(""))
    if rid is not None:
        out["id"] = rid
    out["title"] = rec.get("title", "")
    out.update(t)
    out.update({k: (list(v) if as_lists else "|".join(v)) for k, v in eq.items()})
    out.update(q)
    return out


def _worker(args):
    rec, cols = args
    return process_recipe(rec, *cols)


def process_records(records: Iterable[dict], workers: int = 1, chunksize: int = 2000,
                    cols: tuple[str, str, str] = DEFAULT_COLS) -> Iterator[dict]:
    """Stream results in input order; workers>1 fans out across processes."""
    if workers <= 1:
        for rec in records:
            yield process_recipe(rec, *cols)
        return
    from multiprocessing import Pool
    with Pool(workers) as pool:
        yield from pool.imap(_worker, ((r, cols) for r in records), chunksize=chunksize)


# =============================================================================
# Optional: prompt for the low-confidence subset (offline batch job, any LLM)
# =============================================================================
CANONICAL_EQUIPMENT = sorted(k for k, v in _EQUIP.items() if v[0] in ("appliance", "tool"))


def build_llm_prompt(rec: dict, cols: tuple[str, str, str] = DEFAULT_COLS) -> str:
    """Forces the LLM into the SAME vocabulary/schema as the rules, so outputs merge cleanly."""
    return (
        "Infer the equipment and time needed for this recipe. Use ONLY these equipment names: "
        + ", ".join(CANONICAL_EQUIPMENT)
        + ". If the directions look incomplete, say so instead of inventing steps.\n"
        'Reply with JSON only: {"appliances": [], "tools": [], "prep_min": 0, "cook_min": 0, '
        '"rest_min": 0, "directions_incomplete": false}\n\n'
        f"Ingredients: {json.dumps(as_list(rec.get(cols[1])))}\n"
        f"Directions: {json.dumps(as_list(rec.get(cols[0])))}"
    )


# =============================================================================
# Parquet chunks: one output file per input chunk, chunks processed in parallel
# =============================================================================
def _natural_key(s: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def _output_schema(pa, id_type):
    f, s, lst, i = pa.float64(), pa.string(), pa.list_(pa.string()), pa.int64()
    return pa.schema([
        ("id", id_type), ("title", s), ("prep_min", f), ("cook_min", f), ("rest_min", f),
        ("total_min", f), ("total_min_low", f), ("total_min_high", f), ("time_bucket", s),
        ("n_explicit_times", i), ("n_estimated_times", i), ("estimated_share", f),
        ("appliances", lst), ("tools", lst), ("optional", lst),
        ("ingredient_coverage", f), ("uncovered_ingredients", i), ("confidence", s), ("needs_review", pa.bool_()),
    ])


def process_parquet_file(job: tuple[str, str]) -> tuple[str, int, float]:
    """Read one chunk, infer every row, write <out_dir>/<same file name>."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    src, dst = job
    t0 = time.perf_counter()
    colmap = resolve_parquet_columns(pq.read_schema(src).names, src)
    table = pq.read_table(src, columns=list(colmap))
    rows = [process_recipe({colmap[k]: v for k, v in r.items()}, as_lists=True) for r in table.to_pylist()]
    id_col = next(a for a, e in colmap.items() if e == "id")
    # explicit schema: every chunk gets identical column types, so the outputs
    # read back as one dataset even if a chunk has e.g. no "optional" items at all
    out = pa.Table.from_pylist(rows, schema=_output_schema(pa, table.schema.field(id_col).type))
    tmp = dst + ".tmp"
    pq.write_table(out, tmp)
    os.replace(tmp, dst)          # atomic: a crash never leaves a half-written chunk behind
    return os.path.basename(src), len(rows), time.perf_counter() - t0


def process_parquet_dir(src: str, dst_dir: str, workers: int = 1) -> None:
    pattern = os.path.join(src, "*.parquet") if os.path.isdir(src) else src
    files = sorted(glob.glob(pattern), key=_natural_key)
    if not files:
        raise SystemExit(f"no Parquet files match {pattern}")
    if any(os.path.abspath(os.path.dirname(f)) == os.path.abspath(dst_dir) for f in files):
        raise SystemExit("output folder must differ from the input folder")
    os.makedirs(dst_dir, exist_ok=True)
    jobs = [(f, os.path.join(dst_dir, os.path.basename(f))) for f in files]
    todo = [j for j in jobs if not os.path.exists(j[1])]      # resume: finished chunks are skipped
    print(f"{len(files)} chunks: {len(files) - len(todo)} already done, {len(todo)} to process "
          f"with {workers} worker(s)")
    t0, total = time.perf_counter(), 0
    if workers <= 1:
        results = map(process_parquet_file, todo)
        pool = None
    else:
        from multiprocessing import Pool
        pool = Pool(workers)
        results = pool.imap_unordered(process_parquet_file, todo)
    try:
        for name, n, secs in results:
            total += n
            print(f"  {name}: {n:,} recipes in {secs:.0f}s")
    finally:
        if pool:
            pool.close(); pool.join()
    print(f"done: {total:,} recipes in {time.perf_counter() - t0:.0f}s -> {dst_dir}")


# =============================================================================
# CLI
#   python recipe_infer.py in.csv out.csv [workers]
#   python recipe_infer.py chunks_dir/ out_dir/ [workers]     (Parquet, needs pyarrow)
# =============================================================================
def main(argv: list[str]) -> None:
    if len(argv) < 3:
        print("usage: python recipe_infer.py in.csv out.csv [workers]\n"
              "       python recipe_infer.py <parquet folder or glob> <out folder> [workers]", file=sys.stderr)
        sys.exit(1)
    src, dst = argv[1], argv[2]
    workers = int(argv[3]) if len(argv) > 3 else 1
    if not src.endswith(".csv"):
        process_parquet_dir(src, dst, workers)
        return
    csv.field_size_limit(sys.maxsize)
    with open(src, newline="", encoding="utf-8") as fin, open(dst, "w", newline="", encoding="utf-8") as fout:
        writer = None
        for row in process_records(csv.DictReader(fin), workers=workers):
            if writer is None:
                writer = csv.DictWriter(fout, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)


if __name__ == "__main__":
    main(sys.argv)
