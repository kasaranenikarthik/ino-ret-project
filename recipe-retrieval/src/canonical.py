"""
canonical.py - one spelling per ingredient.

Used for recipe-frequency counts (ingredient_stats.py) and for the canonical
ingredient sets stored per recipe (build_fields.py, contract items B3/B4).

A canonical name is the cleaned ingredient name (pool_annote.parse_names: lower-
cased, non-food words dropped, duplicates removed), then:
  * accents removed and apostrophes dropped: "crème fraîche" -> "creme fraiche",
    "Hershey's" -> "hersheys" -> "hershey"
  * words that never change what the ingredient is removed - size, freshness,
    temperature, quality, fat/salt level and preparation: "2 large fresh eggs" -> "egg",
    "extra virgin olive oil" -> "olive oil", "unsalted butter" -> "butter",
    "boiling water" -> "water", "low-fat sour cream" -> "sour cream"
  * every word singular: "tomatoes" -> "tomato", "chilies" -> "chili", "cookies" -> "cookie"
  * spelling variants of one word unified: "chile", "chilli" -> "chili"
  * fragments, single letters and bare units dropped: "dr", "t sugar" -> "sugar", "can"
  * brand punctuation kept together: "Jell-O" -> "jello", "M&M's" -> "mms"

Words that DO change the ingredient are kept: dried, frozen, canned, ground, cooked,
smoked, crushed, sweet, hot, dark, colours ("red pepper" is not "pepper").
No synonyms beyond spelling: "garbanzo bean" and "chickpea" stay separate.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

_WORD = re.compile(r"[a-z]+")
_APOSTROPHE = re.compile(r"['’‘`´ʼ]")
_INVISIBLE = re.compile("[\u00ad\u200b\u200c\u200d\ufeff]")      # soft hyphen, zero-width characters
# brand names whose punctuation would split them into one-letter pieces
_BRANDS = ((re.compile(r"\bjell[\s-]*o\b"), "jello"), (re.compile(r"\bm\s*&\s*m(?:'?s)?\b"), "mms"))
# multi-word qualifiers, removed before splitting into words
_PHRASES = re.compile(r"\b(?:(?:low|reduced|non)[\s-]?fat|fat[\s-]?free|(?:low|reduced)[\s-]sodium|sodium[\s-]free"
                      r"|sugar[\s-]free|no[\s-]salt[\s-]added|room[\s-]temperature|if[\s-]desired|to[\s-]taste)\b")

DESCRIPTORS = frozenset("""
    large small medium extra jumbo big mini
    fresh freshly ripe organic lean boneless skinless sharp mild virgin light lite nonfat lowfat
    unsalted salted boiling cold warm lukewarm
    chopped diced minced sliced cubed halved quartered peeled pitted seeded cored trimmed
    beaten softened melted grated shredded crumbled drained rinsed washed thawed shelled deveined
    thinly finely coarsely roughly packed divided optional desired
""".split())

_IRREGULAR = {"leaves": "leaf", "halves": "half", "loaves": "loaf", "knives": "knife",
              "molasses": "molasses", "grits": "grits", "oats": "oats", "greens": "greens",
              "chilies": "chili", "chillies": "chilli",
              "gras": "gras", "texas": "texas", "christmas": "christmas", "bitters": "bitters", "schnapps": "schnapps"}
_IE_PLURALS = frozenset("cookies brownies veggies pierogies hoagies smoothies krispies goodies calories".split())
_CHE_PLURALS = frozenset("brioches quiches ganaches fraiches peches leches creches".split())
_KEEP_S = ("ss", "us", "is")          # asparagus, couscous, hummus, swiss

# one word, several spellings
_WORD_SPELLING = {"chile": "chili", "chilli": "chili", "chilie": "chili", "chilly": "chili", "yoghurt": "yogurt"}
# whole names the dataset writes in several ways
_SPELLING = {"chick pea": "chickpea", "garbonzo bean": "garbanzo bean", "scallion onion": "scallion",
             "clove garlic": "garlic", "garlic clove": "garlic", "hot water": "water", "ice water": "water"}
# joining words left at either end of a cut-off name ("jalapeno juice from")
_CONNECTORS = frozenset("and or of from for with plus to a an the in into".split())
# descriptor words kept when the next word makes them part of the name ("cold cuts", "cold brew")
_DESCRIPTOR_KEPT_BEFORE = {"cold": ("cut", "brew")}
# a bare unit or container is not an ingredient
_UNITS = frozenset("""can cup package pkg ounce oz lb pound tsp tbsp teaspoon tablespoon pint quart gallon
                      liter litre gram jar bottle box bag container envelope carton piece slice stick dash pinch inch""".split())


def singular(word: str) -> str:
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    if len(word) <= 3 or word.endswith(_KEEP_S):
        return word
    if word in _IE_PLURALS or word in _CHE_PLURALS:
        return word[:-1]                          # cookies -> cookie, brioches -> brioche
    if word.endswith("ies"):
        return word[:-1] if len(word) <= 4 else word[:-3] + "y"     # pies -> pie, cherries -> cherry
    if word.endswith("oes"):
        return word[:-1] if len(word) <= 5 else word[:-2]           # joes -> joe, tomatoes -> tomato
    if word.endswith(("ches", "shes", "xes", "zes", "sses")):
        return word[:-2]                          # peaches -> peach
    if word.endswith("s"):
        return word[:-1]                          # eggs -> egg, olives -> olive
    return word


def _plain(text: str) -> str:
    """Lower-case, accents removed, apostrophes dropped, multi-word qualifiers removed."""
    s = unicodedata.normalize("NFKD", _INVISIBLE.sub("", text.lower()))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    for pattern, name in _BRANDS:
        s = pattern.sub(name, s)
    return _PHRASES.sub(" ", _APOSTROPHE.sub("", s))


@lru_cache(maxsize=500_000)
def canonical_name(name: str) -> str:
    """Canonical spelling of one cleaned ingredient name ("" if nothing usable is left)."""
    tokens = _WORD.findall(_plain(name))
    words = []
    for i, w in enumerate(tokens):
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        if len(w) == 1:
            continue                              # "t sugar" (t = teaspoon), "'s angel", "shake 'n bake"
        if w in DESCRIPTORS and not nxt.startswith(_DESCRIPTOR_KEPT_BEFORE.get(w, ("\0",))):
            continue
        s = singular(w)
        words.append(_WORD_SPELLING.get(s, s))
    while words and words[0] in _CONNECTORS:
        words.pop(0)
    while words and words[-1] in _CONNECTORS:
        words.pop()
    joined = _SPELLING.get(" ".join(words), " ".join(words))
    if len(joined.replace(" ", "")) < 3 or joined in _UNITS:
        return ""
    return joined


def canonical_set(names) -> list[str]:
    """Sorted, de-duplicated canonical names for one recipe's cleaned ingredient names."""
    return sorted({c for c in (canonical_name(n) for n in names) if c})
