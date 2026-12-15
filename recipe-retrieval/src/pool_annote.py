#!/usr/bin/env python3
"""
pool_annote.py - build the judging pool for the recipe-retrieval queries
and pre-grade every pooled recipe with the rubric, so you verify ~20 recipes per
query instead of reading thousands.

How the pool is built (standard depth-k pooling from two different rankers):
  * rubric run : recipes ranked by the grading rules themselves (query
                 ingredients used, extras beyond staples, stated time, equipment)
  * bm25 run   : plain BM25 over title + ingredients + directions with the raw
                 query text - the baseline your system will be compared against.
                 It also surfaces hard negatives ("no oven" -> oven recipes).
  Pool = union of the top-k of both runs, near-duplicates collapsed. Judging
  both runs' top-k keeps the qrels fair for evaluating either kind of system.

Every pooled recipe gets a PRE-grade with the rule that decided it, plus colour-
coded evidence. You confirm or override it in the `final_grade` column; the
`qrels` command then writes TREC qrels (duplicates inherit the grade) and reports
how often the pre-grade agreed with you.

Two query sets (section 2), picked with --set: `pilot` (the 10 final pilot queries,
the default) and `eval` (the evaluation queries, ids from 101).

Usage (from the repository root)
  python src/pool_annote.py feasibility --set eval --data data/chunks/ [--csv stats/feasibility_eval.csv]
  python src/pool_annote.py pool --set eval --data data/chunks/ --depth 10 [--alt 101a,105b]
  python src/pool_annote.py guidelines --set eval            # -> guidelines/eval_guidelines.md
  python src/pool_annote.py export-queries --set eval        # -> queries/eval_queries.json
  python src/pool_annote.py topup --set eval --data data/chunks/ --runs runs/bm25_eval.txt --judged qrels/eval_qrels.txt
  python src/pool_annote.py qrels --sheet pools/eval_pool.csv --out qrels/eval_qrels.txt

Needs time_euip.py in the same folder. Stdlib only.
"""
from __future__ import annotations

import argparse
import csv
import glob
import heapq
import html
import io
import json
import math
import os
import re
import sys
import time
from dataclasses import dataclass

from time_euip import (CANONICAL_EQUIPMENT, PARQUET_COLS, as_list, canonical_record, infer_equipment, infer_time,
                       resolve_parquet_columns)

csv.field_size_limit(sys.maxsize)
_WORD = re.compile(r"[a-z]+")
_PAREN = re.compile(r"\([^)]*\)")


# =============================================================================
# 1. Query ingredient concepts
#    Order of tests: exclude -> match (unless match_block) -> variant -> generic.
#    exclude : a different product that merely contains the word (-> extra)
#    variant : same food in another form/cut (counts as ONE soft violation)
#    generic : unspecified form that the user's item satisfies (match + note)
# =============================================================================
@dataclass(frozen=True)
class Concept:
    name: str
    anchors: tuple                    # cheap substrings for candidate filtering
    match: re.Pattern
    exclude: re.Pattern | None = None
    match_block: re.Pattern | None = None
    variant: re.Pattern | None = None
    generic: re.Pattern | None = None
    generic_block: re.Pattern | None = None
    generic_note: str = ""
    precooked_ok: bool = False        # "leftover rice": a pre-cooked ingredient is expected


def _c(name, anchors, match, exclude=None, block=None, variant=None, generic=None,
       generic_block=None, generic_note="", precooked_ok=False) -> Concept:
    rx = lambda p: re.compile(p) if p else None
    return Concept(name, tuple(anchors), rx(match), rx(exclude), rx(block), rx(variant),
                   rx(generic), rx(generic_block), generic_note, precooked_ok)


_CHICKEN_EXCL = (r"chicken\s+(?:broth|stock|bouillon|soup|base|gravy|seasoning|flavou?r(?:ed)?|fat|consomm[eé]|noodle)"
                 r"|cream\s+of\s+chicken|chicken[\s-]+flavou?red|shake\s*.?n\s*bake|\b(?:turkey|duck|pork|beef|lamb)\b")
_RICE_EXCL = (r"rice\s+(?:vinegar|wine|noodles?|sticks?|paper|flour|cakes?|crackers?|krispies|cereal|milk|syrup|bran)"
              r"|rice-a-roni|wild\s+rice|cauliflower\s+rice|\bmirin\b")
_POTATO = dict(
    anchors=("potato", "hash brown", "tater", "russet", "yukon", "spud", "fries"),
    match=r"\bpotato(?:es)?\b|\b(?:russet|yukon)\b|\bspuds?\b",
    exclude=r"sweet\s+potato|\byams?\b|potato\s+(?:chips?|starch|soup|bread|rolls?)|cream\s+of\s+potato",
    block=r"instant|flakes|\bbuds\b|pearls|hash\s*browns?|tater|fries",
    variant=r"hash\s*browns?|tater\s+tots?|instant\s+(?:mashed\s+)?potato|potato\s+(?:flakes|buds|pearls)|fries")
_PARMESAN = dict(anchors=("parmesan", "parmigiano", "reggiano"),
                 match=r"\bparmesan\b|\bparmigiano\b|\breggiano\b")
_SPINACH = dict(anchors=("spinach",), match=r"\bspinach\b",
                exclude=r"spinach\s+(?:dip|tortillas?|wraps?|pasta|noodles|fettuccine)")
_EGGS = dict(anchors=("egg",), match=r"\beggs?\b|\begg\s+(?:whites?|yolks?)\b",
             exclude=r"egg\s*(?:noodles?|rolls?|nog|plant|bread)|eggplant|eggnog|easter\s+egg|chocolate\s+eggs?",
             block=r"egg\s+substitute|egg\s*beaters|egg\s+replacer",
             variant=r"egg\s+substitute|egg\s*beaters|egg\s+replacer")
_BLACK_BEANS = dict(anchors=("black bean", "frijoles"), match=r"\bblack[\s-]+beans?\b|\bfrijoles\s+negros\b",
                    exclude=r"black\s+bean\s+(?:sauce|soup|paste|garlic)|fermented\s+black|black[\s-]+eyed")

CONCEPTS: dict[str, Concept] = {c.name: c for c in [
    _c("chickpeas", ("chickpea", "chick pea", "garbanzo", "garbonzo", "ceci"),
       r"\bchick[\s-]*peas?\b|\bgarb[ao]nzos?\b|\bceci\b", exclude=r"chickpea\s+flour|\bbesan\b|hummus"),
    _c("canned tomatoes", ("tomato", "rotel", "ro tel", "passata"),
       r"(?:diced|crushed|stewed|canned|petite|fire[\s-]roasted|whole\s+peeled|san\s+marzano)\s+tomato|\bro-?tel\b",
       exclude=r"tomato\s+(?:paste|sauce|soup|juice|ketchup|powder|bouillon)|ketchup|catsup|sun[\s-]*dried|tomatillo|"
               r"spaghetti\s+sauce|marinara|\bv-?8\b|green\s+tomato",
       variant=r"(?:cherry|grape|roma|heirloom|beefsteak|vine[\s-]ripe(?:ned)?|fresh)\s+tomato|passata|tomato\s+pur[eé]e",
       generic=r"\btomato(?:es)?\b", generic_note="canned or fresh is not recorded in the ingredient names"),
    _c("spinach", **_SPINACH),
    _c("ground beef", ("ground beef", "hamburg", "ground chuck", "ground round", "ground sirloin", "minced beef",
                       "ground meat", "lean ground", "beef"),
       r"\bground\s+(?:beef|chuck|round|sirloin)\b|\bhamburg(?:er)?\b|\bminced\s+beef\b|\blean\s+ground\b",
       exclude=r"hamburger\s+(?:buns?|rolls?|helper|pickles?|dill)",
       generic=r"\bground\s+meat\b|\bbeef\b",
       generic_block=r"broth|stock|bouillon|consomm|gravy|soup|roast|stew|steak|brisket|ribs?\b|jerky|corned|chipped|"
                     r"dried|tips|cubes|tenderloin|flank|short|campbell|\bbase\b|franks?|hot\s+dogs?|bologna|salami",
       generic_note="form not recorded; check it is ground"),
    _c("potatoes", **_POTATO),
    _c("cheddar cheese", ("cheddar", "cheese"),
       r"\bcheddar\b",
       exclude=r"cheese\s+(?:soup|sauce|whiz|spread|dip|ball|crackers)|cheddar\s+cheese\s+soup|cheez|\bnacho\b",
       generic=r"\bcheese\b",
       generic_block=r"mozzarella|parmesan|swiss|feta|cream\s+cheese|cottage|ricotta|provolone|\bblue\b|\bbleu\b|goat|"
                     r"gouda|brie|romano|asiago|velveeta|pepper\s+jack|monterey|\bjack\b|havarti|muenster|gruy[eè]re|"
                     r"fontina|mascarpone|queso|american|colby|parmigiano|pecorino|processed",
       generic_note="cheese unspecified"),
    _c("eggs", **_EGGS),
    _c("feta", ("feta",), r"\bfeta\b"),
    _c("chicken thighs", ("chicken", "thigh", "fryer", "leg quarter"),
       r"\bthighs?\b|leg\s+quarters?", exclude=_CHICKEN_EXCL,
       variant=r"\bbreasts?\b|\btenders?\b|tenderloins?|\bwings?\b|drumsticks?|cutlets?",
       generic=r"\bchicken\b|\bfryer\b", generic_note="cut unspecified"),
    _c("rice", ("rice",), r"\brice\b", exclude=_RICE_EXCL),
    _c("broccoli", ("broccoli",), r"\bbroccoli\b",
       exclude=r"broccoli\s+(?:cheese\s+)?soup|broccoli\s+slaw|broccoli\s+ra(?:b|a)|broccolini"),
    _c("spaghetti", ("spaghetti", "linguin", "angel hair", "capellini", "vermicelli", "fettuc", "bucatini", "pasta",
                     "noodle"),
       r"\bspaghetti(?:ni)?\b", exclude=r"spaghetti\s+(?:sauce|squash|seasoning)|spaghettios|pasta\s+sauce|noodle\s+soup|ramen",
       variant=r"\b(?:linguine|linguini|angel\s+hair|capellini|vermicelli|fettuccine|fettucine|bucatini|pasta|noodles)\b"),
    _c("garlic", ("garlic",), r"\bgarlic\b",
       exclude=r"garlic\s+(?:bread|butter|toast|croutons?|seasoning|pepper|herb|chives)",
       block=r"garlic\s+(?:powder|granules|salt|flakes)|granulated\s+garlic|dried\s+(?:minced\s+)?garlic",
       variant=r"garlic\s+(?:powder|granules|salt|flakes)|granulated\s+garlic|dried\s+(?:minced\s+)?garlic"),
    _c("lemon", ("lemon", "realemon"), r"\blemons?\b|\brealemon\b",
       exclude=r"lemon\s+(?:pepper|extract|curd|cake|jell-?o|gelatin|pudding|yogurt|soda|flavou?red|instant|oil|thyme|balm|verbena|basil)|"
               r"lemonade|lemongrass|lemon[\s-]+lime"),
    _c("parmesan", **_PARMESAN),
    _c("chicken breast", ("chicken", "breast", "tender", "cutlet"),
       r"\bbreasts?\b|breast\s+halves|tenderloins?|\btenders?\b|cutlets?", exclude=_CHICKEN_EXCL,
       variant=r"\bthighs?\b|drumsticks?|\bwings?\b|leg\s+quarters?|\blegs?\b",
       generic=r"\bchicken\b|\bfryer\b", generic_note="cut unspecified"),
    _c("salsa", ("salsa", "picante"), r"\bsalsa\b|\bpicante\b", exclude=r"salsa\s+con\s+queso|salsa\s+mix"),
    _c("black beans", **_BLACK_BEANS),
    _c("oats", ("oat",), r"\boats\b|\boatmeal\b|\brolled\s+oats?\b",
       exclude=r"oat\s+(?:flour|bran|milk|cereal|groats)|oatmeal\s+cookies?|cheerios|granola"),
    _c("bananas", ("banana",), r"\bbananas?\b",
       exclude=r"banana\s+(?:peppers?|pudding|extract|chips|liqueur|cream|flavou?red|squash)"),
    _c("peanut butter", ("peanut butter", "pb2"), r"\bpeanut[\s-]+butter\b",
       exclude=r"peanut[\s-]+butter\s+(?:chips|morsels|cups?|candies|candy|cookies?)|reese",
       block=r"powdered|\bpb2\b", variant=r"powdered\s+peanut\s+butter|\bpb2\b"),
    _c("leftover rice", ("rice",), r"\brice\b", exclude=_RICE_EXCL, precooked_ok=True),
    _c("ground turkey", ("turkey",), r"\bground[\s-]+turkey\b|\bturkey\s+(?:burger|mince)\b|\bminced\s+turkey\b",
       generic=r"\bturkey\b",
       generic_block=r"breast|sausage|bacon|gravy|\bham\b|pepperoni|kielbasa|\blegs?\b|wings?|thighs?|drumsticks?|"
                     r"deli|smoked|stock|broth|stuffing|carcass|whole\s+turkey|turkey\s+meat\s+cooked",
       generic_note="form not recorded; check it is ground"),
    _c("sweet potato", ("sweet potato", "yam"), r"\bsweet\s+potato(?:es)?\b|\byams?\b",
       block=r"candied\s+yams|yams\s+in\s+syrup|fries|chips", variant=r"candied\s+yams|yams\s+in\s+syrup|fries"),
    _c("frozen peas", ("pea", "pois"), r"\bpeas\b|\bpetit[s]?\s+pois\b",
       exclude=r"chick[\s-]*peas?|black[\s-]*eyed|snow\s+peas?|sugar\s+snap|snap\s+peas?|split\s+peas?|field\s+peas?|"
               r"pigeon\s+peas?|crowder|pea\s+pods?|pea\s+shoots?|wasabi\s+peas?"),
    _c("shrimp", ("shrimp", "prawn"), r"\bshrimps?\b|\bprawns?\b",
       exclude=r"shrimp\s+(?:paste|sauce|boil|bouillon|stock|chips|seasoning)|dried\s+shrimp|cocktail\s+sauce"),
    _c("zucchini", ("zucchini", "courgette"), r"\bzucchinis?\b|\bcourgettes?\b", exclude=r"zucchini\s+(?:bread|relish)"),
    _c("corn", ("corn", "niblet"), r"\bcorn\b|\bniblets\b",
       exclude=r"corn\s*(?:starch|syrup|oil|meal|flour|tortillas?|chips|flakes|bread|muffin|dogs?|husks?)|cornstarch|"
               r"cornmeal|cornflakes|popcorn|candy\s+corn|corned",
       block=r"cream(?:ed|[\s-]+style)", variant=r"cream(?:ed|[\s-]+style)\s+corn"),
    _c("green onions", ("green onion", "scallion", "spring onion"), r"\bgreen\s+onions?\b|\bscallions?\b|\bspring\s+onions?\b"),
    _c("green beans", ("green bean", "string bean", "snap bean", "haricot"),
       r"\bgreen\s+beans?\b|\bstring\s+beans?\b|\bsnap\s+beans?\b|\bharicots?\s+verts?\b"),
    _c("bacon", ("bacon",), r"\bbacon\b", exclude=r"bacon\s+(?:bits|grease|drippings|fat|salt)"),
    _c("salmon", ("salmon",), r"\bsalmon\b", exclude=r"smoked\s+salmon|\blox\b|salmon\s+roe",
       block=r"canned|\bcan\b|pouch", variant=r"canned\s+salmon|salmon"),
    _c("asparagus", ("asparagus",), r"\basparagus\b"),
    # ---- added for the evaluation queries
    _c("mushrooms", ("mushroom", "portobello", "portabell", "cremini", "crimini", "shiitake", "champignon"),
       r"\bmushrooms?\b|\bportob?ellos?\b|\bportabell[ao]s?\b|\bcr[ie]mini\b|\bshiitakes?\b|\bchampignons?\b",
       exclude=r"cream\s+of\s+mushroom|golden\s+mushroom|mushroom\s+(?:soup|gravy|sauce|broth|stock|bouillon|powder|"
               r"seasoning)",
       block=r"\bdried\b|porcini", variant=r"dried\s+(?:\w+\s+)?mushrooms?|dried\s+shiitakes?|porcini"),
    _c("carrots", ("carrot",), r"\bcarrots?\b", exclude=r"carrot\s+(?:cake|juice|tops?|greens)"),
    _c("avocado", ("avocado", "guacamole"), r"\bavocados?\b",
       exclude=r"avocado\s+(?:oil|mayo|mayonnaise|ranch|dressing)", variant=r"\bguacamole\b"),
    _c("sausage", ("sausage", "kielbasa", "bratwurst", "brats", "chorizo", "andouille"),
       r"\bsausages?\b|\bkielbasa\b|\bbratwursts?\b|\bbrats\b|\bchorizo\b|\bandouille\b",
       exclude=r"vienna\s+sausages?|sausage\s+(?:gravy\s+mix|seasoning|casings?)"),
    _c("pork chops", ("pork", "chop"), r"\bchops?\b",
       exclude=r"lamb\s+chops?|veal\s+chops?|chop\s+suey|pork\s+(?:and|n|'n)\s+beans|pork\s+rinds?|salt\s+pork",
       variant=r"pork\s+(?:tenderloin|loin|roast|shoulder|butt|steaks?|cutlets?|ribs?)|\bspare\s*ribs?\b",
       generic=r"\bpork\b",
       generic_block=r"ground|sausage|bacon|\bham\b|lard|\bfat\b|gravy|broth|stock|bouillon|seasoning|pulled|"
                     r"chitterlings|hocks?|feet|belly|jowl",
       generic_note="cut not recorded; check it is chops"),
    _c("apples", ("apple", "granny smith", "gala", "fuji", "honeycrisp", "mcintosh", "braeburn", "delicious"),
       r"\bapples?\b|\bgranny\s+smiths?\b|\bgala\b|\bfuji\b|\bhoneycrisp\b|\bmcintosh\b|\bbraeburn\b|"
       r"\b(?:golden|red)\s+delicious\b",
       exclude=r"apple\s*(?:juice|cider|sauce|butter|jelly|jacks|vinegar|brandy|schnapps|pectin|pie\s+spice)|"
               r"applesauce|crab\s*apples?|pineapple|apple\s+(?:jack|wood)",
       block=r"\bdried\b|pie\s+filling|\bchips\b|\brings\b",
       variant=r"dried\s+apples?|apple\s+(?:chips|rings)|apple\s+pie\s+filling"),
    _c("tortillas", ("tortilla",), r"\btortillas?\b", exclude=r"tortilla\s+(?:chips?|strips|soup)"),
    _c("yogurt", ("yogurt", "yoghurt", "yogourt"), r"\byogh?urts?\b|\byogourt\b",
       exclude=r"frozen\s+yogh?urt|yogh?urt[\s-]+(?:covered|coated|chips|raisins|pretzels)"),
]}

# =============================================================================
# 2. Queries. Two sets, picked with --set:
#      pilot  the 10 pilot queries: final, judged (pools/annote.csv) and excluded from
#             evaluation. How they were revised: queries/pilot_revisions.md.
#      eval   the evaluation queries (contract item B2): ids from 101, 6-8 per type.
#    time_hard_max defaults to 1.25 x time_limit. min_used: how many query ingredients
#    must appear before a shortfall counts as a soft violation (default: all of them).
#    Every ingredient in `concepts` needs a rule set in CONCEPTS (section 1), and every
#    appliance in require/exclude must be one the equipment extractor knows.
# =============================================================================
T_ING, T_TIME = "Ingredients only", "Ingredients and time"
T_REQ, T_EXC = "Ingredients and equipment (required)", "Ingredients and equipment (excluded)"
T_ALL = "Ingredients, time and equipment"
QUERY_TYPES = (T_ING, T_TIME, T_REQ, T_EXC, T_ALL)

PILOT_QUERIES = [
    dict(qid="1", type=T_ING, text="chickpeas, canned tomatoes, spinach",
         concepts=["chickpeas", "canned tomatoes", "spinach"],
         narrative="The user has a can of chickpeas, a can of diced tomatoes and a bag of spinach and wants a meal "
                   "that needs as little shopping as possible. Any cuisine or dish type is fine. Pantry staples are "
                   "assumed to be on hand; any other ingredient counts as an extra."),
    dict(qid="2", type=T_ING, text="ground beef, potatoes, cheddar cheese, green beans",
         concepts=["ground beef", "potatoes", "cheddar cheese", "green beans"],
         narrative="The user wants a filling dish that uses ground beef, potatoes, a block of cheddar and green "
                   "beans. Canned soups and seasoning packets count as extras."),
    dict(qid="3", type=T_TIME, text="eggs, spinach, feta, 20 minutes",
         concepts=["eggs", "spinach", "feta"], time_limit=20,
         narrative="The user wants a quick breakfast from eggs, spinach and feta, ready within 20 minutes. Any "
                   "appliance is fine."),
    dict(qid="4", type=T_TIME, text="chicken thighs, rice, broccoli, 40 minutes",
         concepts=["chicken thighs", "rice", "broccoli"], time_limit=40,
         narrative="The user wants a weeknight dinner from chicken thighs, uncooked rice and broccoli, on the table "
                   "within 40 minutes including cooking the rice. Marinating time counts toward the limit."),
    dict(qid="5", type=T_TIME, text="salmon, lemon, 20 minutes",
         concepts=["salmon", "lemon"], time_limit=20,
         narrative="The user has salmon fillets and a lemon and wants dinner within 20 minutes. Any appliance is "
                   "fine. Fresh herbs count as extras."),
    dict(qid="6", type=T_REQ, text="chicken breast, salsa, black beans, corn, slow cooker",
         concepts=["chicken breast", "salsa", "black beans", "corn"], require=["slow cooker"],
         narrative="The user wants to start dinner in the slow cooker before leaving for the day. The recipe must "
                   "use the slow cooker; also using another appliance is acceptable. There is no time limit. "
                   "Seasoning packets count as extras."),
    dict(qid="7", type=T_EXC, text="oats, bananas, peanut butter, no oven",
         concepts=["oats", "bananas", "peanut butter"], exclude=["oven"],
         narrative="The user has no working oven and wants a snack from oats, ripe bananas and peanut butter. "
                   "Stovetop, microwave, blender and refrigerator steps are fine."),
    dict(qid="8", type=T_REQ, text="zucchini, parmesan, grill",
         concepts=["zucchini", "parmesan"], require=["grill"],
         narrative="The user wants a zucchini side dish with parmesan cooked on the grill; an outdoor grill or a "
                   "grill pan both count. Recipes written for the oven do not count, even if they could be adapted."),
    dict(qid="9", type=T_ALL, text="leftover rice, eggs, green onions, 20 minutes, no oven",
         concepts=["leftover rice", "eggs", "green onions"], time_limit=20, exclude=["oven"],
         narrative="The user has leftover cooked rice, eggs and green onions and wants dinner within 20 minutes "
                   "without the oven. Recipes that start from uncooked rice count that cooking time."),
    dict(qid="10", type=T_ALL, text="shrimp, garlic, lemon, 30 minutes, grill",
         concepts=["shrimp", "garlic", "lemon"], time_limit=30, require=["grill"],
         narrative="The user wants grilled shrimp with garlic and lemon for dinner, ready within 30 minutes "
                   "including any marinating. The recipe must cook on a grill; an outdoor grill or a grill pan both "
                   "count."),
]

# Evaluation queries (B2): one dict per query in the pilot format, for example
#   dict(qid="101", type=T_TIME, text="mushrooms, rice, 30 minutes",
#        concepts=["mushrooms", "rice"], time_limit=30,
#        narrative="The user has mushrooms and rice and wants dinner within 30 minutes. ..."),
#   dict(qid="102", type=T_EXC, text="ground turkey, sweet potato, no oven",
#        concepts=["ground turkey", "sweet potato"], exclude=["oven"], narrative="..."),
# then check how many relevant recipes each has:
#   python src/pool_annote.py feasibility --set eval --data data/chunks/
# Final evaluation set: 28 queries, 7 per type, chosen in two feasibility rounds. Ids are not
# contiguous because slots that missed the target were dropped (queries/eval_revisions.md).
EVAL_QUERIES: list = [
    dict(qid="101", type=T_ING, text="mushrooms, spinach, eggs",
         concepts=["mushrooms", "spinach", "eggs"],
         narrative="The user has fresh mushrooms, a bag of spinach and eggs and wants a meal that needs no other "
                   "shopping. Fresh or canned mushrooms both count. Any dish type is fine."),
    dict(qid="103", type=T_ING, text="chicken thighs, potatoes, carrots",
         concepts=["chicken thighs", "potatoes", "carrots"],
         narrative="The user has chicken thighs, potatoes and carrots and wants a hearty dinner that uses all three. "
                   "Canned soups count as extras."),
    dict(qid="104", type=T_ING, text="sausage, potatoes, green beans",
         concepts=["sausage", "potatoes", "green beans"],
         narrative="The user has sausage, potatoes and green beans and wants a one-dish dinner that uses all three. "
                   "Any kind of sausage counts."),
    dict(qid="106", type=T_ING, text="bacon, potatoes, eggs, cheddar cheese",
         concepts=["bacon", "potatoes", "eggs", "cheddar cheese"],
         narrative="The user has bacon, potatoes, eggs and a block of cheddar and wants a breakfast or brunch dish "
                   "that uses all four."),
    dict(qid="107", type=T_ING, text="sweet potato, black beans",
         concepts=["sweet potato", "black beans"],
         narrative="The user has a sweet potato and a can of black beans and wants a vegetarian meal that uses both. "
                   "Tortillas, avocado and fresh herbs count as extras."),
    dict(qid="108", type=T_ING, text="pork chops, apples",
         concepts=["pork chops", "apples"],
         narrative="The user has pork chops and a few apples and wants a dinner that pairs them. Applesauce and "
                   "apple juice are not apples and count as extras."),
    dict(qid="110", type=T_ING, text="zucchini, carrots, eggs",
         concepts=["zucchini", "carrots", "eggs"],
         narrative="The user has zucchini, carrots and eggs and wants a dish that uses all three, savoury or baked. "
                   "Flour, sugar and other pantry staples are assumed to be on hand."),
    dict(qid="111", type=T_TIME, text="eggs, bacon, cheddar cheese, 15 minutes",
         concepts=["eggs", "bacon", "cheddar cheese"], time_limit=15,
         narrative="The user wants a quick breakfast from eggs, bacon and cheddar, ready within 15 minutes including "
                   "cooking the bacon."),
    dict(qid="112", type=T_TIME, text="shrimp, garlic, 15 minutes",
         concepts=["shrimp", "garlic"], time_limit=15,
         narrative="The user wants a fast dinner from shrimp and garlic, ready within 15 minutes. Pasta or rice "
                   "served alongside counts as an extra."),
    dict(qid="114", type=T_TIME, text="chicken breast, rice, 30 minutes",
         concepts=["chicken breast", "rice"], time_limit=30,
         narrative="The user wants a dinner from chicken breast and uncooked rice, ready within 30 minutes including "
                   "cooking the rice."),
    dict(qid="115", type=T_TIME, text="mushrooms, green onions, eggs, 10 minutes",
         concepts=["mushrooms", "green onions", "eggs"], time_limit=10,
         narrative="The user wants a very quick meal from mushrooms, green onions and eggs, such as an omelet or "
                   "scramble, ready within 10 minutes."),
    dict(qid="116", type=T_TIME, text="sausage, potatoes, 30 minutes",
         concepts=["sausage", "potatoes"], time_limit=30,
         narrative="The user wants dinner from sausage and potatoes, ready within 30 minutes. Any kind of sausage "
                   "counts; cooking the potatoes counts toward the limit."),
    dict(qid="117", type=T_TIME, text="yogurt, bananas, 10 minutes",
         concepts=["yogurt", "bananas"], time_limit=10,
         narrative="The user wants a snack or breakfast from yogurt and bananas, ready within 10 minutes. Smoothies "
                   "and parfaits are fine; granola and other fruit count as extras."),
    dict(qid="120", type=T_TIME, text="chicken thighs, potatoes, carrots, 60 minutes",
         concepts=["chicken thighs", "potatoes", "carrots"], time_limit=60,
         narrative="The user wants a dinner from chicken thighs, potatoes and carrots, ready within 60 minutes. Any "
                   "appliance is fine; canned soups count as extras."),
    dict(qid="121", type=T_REQ, text="chicken thighs, potatoes, carrots, slow cooker",
         concepts=["chicken thighs", "potatoes", "carrots"], require=["slow cooker"],
         narrative="The user wants to start dinner in the slow cooker before work. The recipe must use the slow "
                   "cooker and all three ingredients; there is no time limit. Canned soups count as extras."),
    dict(qid="123", type=T_REQ, text="pork chops, apples, slow cooker",
         concepts=["pork chops", "apples"], require=["slow cooker"],
         narrative="The user wants pork chops cooked with apples in the slow cooker. The recipe must use the slow "
                   "cooker; there is no time limit."),
    dict(qid="124", type=T_REQ, text="salmon, lemon, grill",
         concepts=["salmon", "lemon"], require=["grill"],
         narrative="The user wants grilled salmon with lemon; an outdoor grill or a grill pan both count. Recipes "
                   "written for the oven do not count."),
    dict(qid="126", type=T_REQ, text="eggs, cheddar cheese, microwave",
         concepts=["eggs", "cheddar cheese"], require=["microwave"],
         narrative="The user only has a microwave at work and wants an egg dish with cheddar. The recipe must use "
                   "the microwave."),
    dict(qid="128", type=T_REQ, text="chickpeas, garlic, lemon, food processor",
         concepts=["chickpeas", "garlic", "lemon"], require=["food processor"],
         narrative="The user wants a dip or spread such as hummus from chickpeas, garlic and lemon. The recipe must "
                   "use a food processor; recipes that offer a blender as an alternative count. Tahini counts as an "
                   "extra."),
    dict(qid="129", type=T_EXC, text="chicken breast, broccoli, no oven",
         concepts=["chicken breast", "broccoli"], exclude=["oven"],
         narrative="The user has no working oven and wants a dinner from chicken breast and broccoli. Stovetop, "
                   "microwave and slow cooker are fine."),
    dict(qid="130", type=T_EXC, text="potatoes, bacon, cheddar cheese, no stovetop",
         concepts=["potatoes", "bacon", "cheddar cheese"], exclude=["stovetop"],
         narrative="The user's stovetop is broken and they want a dish from potatoes, bacon and cheddar. The oven, "
                   "microwave and slow cooker are fine; cooking the bacon in a skillet does not count."),
    dict(qid="131", type=T_ALL, text="eggs, cheddar cheese, 5 minutes, microwave",
         concepts=["eggs", "cheddar cheese"], time_limit=5, require=["microwave"],
         narrative="The user wants a microwave egg dish with cheddar, ready within 5 minutes. The recipe must use "
                   "the microwave."),
    dict(qid="132", type=T_ALL, text="salmon, lemon, 30 minutes, grill",
         concepts=["salmon", "lemon"], time_limit=30, require=["grill"],
         narrative="The user wants grilled salmon with lemon, ready within 30 minutes including any marinating. An "
                   "outdoor grill or a grill pan both count."),
    dict(qid="133", type=T_ALL, text="potatoes, bacon, cheddar cheese, 60 minutes, no stovetop",
         concepts=["potatoes", "bacon", "cheddar cheese"], time_limit=60, exclude=["stovetop"],
         narrative="The user's stovetop is broken and they want a dish from potatoes, bacon and cheddar, ready "
                   "within 60 minutes. The oven and microwave are fine; cooking the bacon in a skillet does not "
                   "count."),
    dict(qid="134", type=T_ALL, text="chicken breast, broccoli, rice, 30 minutes, no oven",
         concepts=["chicken breast", "broccoli", "rice"], time_limit=30, exclude=["oven"],
         narrative="The user wants a stir-fry or skillet dinner from chicken breast, broccoli and uncooked rice, "
                   "ready within 30 minutes including cooking the rice, without the oven."),
    dict(qid="135", type=T_ALL, text="apples, oats, 10 minutes, microwave",
         concepts=["apples", "oats"], time_limit=10, require=["microwave"],
         narrative="The user wants a quick breakfast from apples and oats made in the microwave, ready within 10 "
                   "minutes."),
    dict(qid="139", type=T_ALL, text="sausage, potatoes, 45 minutes, oven",
         concepts=["sausage", "potatoes"], time_limit=45, require=["oven"],
         narrative="The user wants a sheet-pan or baked dinner from sausage and potatoes, ready within 45 minutes. "
                   "The recipe must use the oven."),
    dict(qid="140", type=T_ALL, text="bananas, yogurt, 5 minutes, blender",
         concepts=["bananas", "yogurt"], time_limit=5, require=["blender"],
         narrative="The user wants a smoothie from bananas and yogurt, ready within 5 minutes. The recipe must use a "
                   "blender; milk and ice are pantry staples."),
]

def _q(qid, qtype, text, concepts, narrative, **kw):
    """Shorthand for writing candidates: _q("101", T_TIME, "...", [...], "...", time_limit=30)."""
    return dict(qid=qid, type=qtype, text=text, concepts=concepts, narrative=narrative, **kw)


# Candidate replacements while a set is being designed: {qid: {label: query}}.
# `feasibility` measures every candidate; `--alt 101a,105b` swaps candidates in (same
# qid). Both sets are settled: their candidates and feasibility counts are recorded in
# queries/pilot_revisions.md and queries/eval_revisions.md.
EVAL_ALTERNATES: dict = {}

PILOT_ALTERNATES: dict = {}
QUERY_SETS = {"pilot": (PILOT_QUERIES, PILOT_ALTERNATES), "eval": (EVAL_QUERIES, EVAL_ALTERNATES)}
QUERIES = PILOT_QUERIES          # default for code that imports this module


def check_query_set(qset: str) -> None:
    """Stop with a clear message if a query set is empty or inconsistent."""
    if qset not in QUERY_SETS:
        raise SystemExit(f"unknown query set {qset!r}; choose from {', '.join(QUERY_SETS)}")
    queries, alternates = QUERY_SETS[qset]
    if not queries:
        raise SystemExit(f"the {qset} set has no queries yet: add them to {qset.upper()}_QUERIES "
                         f"in pool_annote.py (section 2)")
    problems, seen = [], set()
    other_ids = {q["qid"] for name, (qs, _) in QUERY_SETS.items() if name != qset for q in qs}
    every = [(q, "") for q in queries] + [(c, f" (candidate {lab})") for opts in alternates.values()
                                          for lab, c in opts.items()]
    for q, where in every:
        tag = f"Q{q.get('qid')}{where}"
        if not str(q.get("qid", "")).isdigit():
            problems.append(f"{tag}: qid must be a number")
        if not where:
            if q["qid"] in seen:
                problems.append(f"{tag}: qid used twice")
            seen.add(q["qid"])
        if q.get("qid") in other_ids:
            problems.append(f"{tag}: qid is already used in another query set")
        if q.get("type") not in QUERY_TYPES:
            problems.append(f"{tag}: type must be T_ING, T_TIME, T_REQ, T_EXC or T_ALL")
        missing = [c for c in q.get("concepts", []) if c not in CONCEPTS]
        if missing:
            problems.append(f"{tag}: no rule set in CONCEPTS for {', '.join(missing)} (add one in section 1)")
        unknown = [e for e in list(q.get("require", [])) + list(q.get("exclude", [])) if e not in CANONICAL_EQUIPMENT]
        if unknown:
            problems.append(f"{tag}: unknown appliance {', '.join(unknown)} (use the extractor's names, e.g. "
                            f"oven, stovetop, grill, slow cooker, microwave)")
        if not q.get("narrative"):
            problems.append(f"{tag}: narrative missing")
    for qid, opts in alternates.items():
        for lab, c in opts.items():
            if c.get("qid") != qid:
                problems.append(f"candidate {lab}: its qid {c.get('qid')} differs from its slot {qid}")
            if qid not in seen:
                problems.append(f"candidate {lab}: there is no query {qid} in the {qset} set")
    if problems:
        raise SystemExit(f"problems in the {qset} query set:\n  " + "\n  ".join(problems))


def active_queries(alt: str = "", qset: str = "pilot") -> list:
    """The queries of a set, with chosen candidates swapped in, e.g. alt="101a,105b"."""
    check_query_set(qset)
    queries, alternates = QUERY_SETS[qset]
    labels = {lab: cand for opts in alternates.values() for lab, cand in opts.items()}
    use = [x.strip() for x in alt.split(",") if x.strip()]
    unknown = [x for x in use if x not in labels]
    if unknown:
        avail = ", ".join(labels) or f"none - the {qset} queries are final"
        raise SystemExit(f"unknown candidate(s) {unknown}; available: {avail}")
    chosen = {labels[x]["qid"]: labels[x] for x in use}
    if len(chosen) != len(use):
        raise SystemExit("choose at most one candidate per query")
    return [chosen.get(q["qid"], q) for q in queries]

# =============================================================================
# 3. Line-level staple helper. Used only to parse full ingredient lines for the
#    audit script and display - NOT for grading. Grading uses STAPLES in 3b below.
# =============================================================================
STAPLE_HEADS = {"salt": "salt", "pepper": "black pepper", "peppercorns": "black pepper", "water": "water",
                "ice": "water", "oil": "cooking oil", "spray": "cooking spray", "butter": "butter",
                "margarine": "butter", "oleo": "butter"}
_HEAD_GROUP = {"salt": "salt", "pepper": "pepper", "peppercorns": "pepper", "water": "water", "ice": "water",
               "oil": "oil", "spray": "spray", "butter": "butter", "margarine": "butter", "oleo": "butter"}
_STAPLE_MODS = {
    "salt": {"kosher", "sea", "table", "coarse", "fine", "iodized"},
    "pepper": {"black", "cracked", "coarsely", "coarse", "finely"},
    "water": {"cold", "hot", "warm", "boiling", "lukewarm", "tap", "filtered", "cool", "cubes", "cube", "crushed"},
    "oil": {"olive", "vegetable", "canola", "corn", "peanut", "sunflower", "safflower", "grapeseed", "avocado",
            "salad", "cooking", "light", "neutral", "virgin", "pure"},
    "spray": {"cooking", "nonstick", "non", "stick", "vegetable", "oil", "pam", "olive", "canola"},
    "butter": {"unsalted", "salted", "sweet", "softened", "melted", "cold", "room", "temperature", "stick", "real"},
}
_FILLERS = frozenset("""and or to taste as needed for the a an of plus more additional extra divided about
    approximately approx if desired optional greasing grease frying pan dish few grinds grind little some use
    your good quality fresh freshly ground""".split())
_UNITS = frozenset("""c cup cups tbsp tbs tbsps tablespoon tablespoons t tsp tsps teaspoon teaspoons oz ounce ounces
    lb lbs pound pounds g gram grams kg ml l liter liters litre qt quart quarts pt pint pints gal gallon can cans
    pkg pkgs package packages box boxes jar jars bottle bottles bag bags envelope envelopes container containers
    carton cartons sticks dash dashes pinch pinches slice slices piece pieces sq square squares x large small
    medium lg sm med""".split())
_SECTION_WORDS = frozenset("topping filling sauce crust glaze frosting dressing marinade batter dough base garnish "
                           "for the".split())
_PACKED_SPLIT = re.compile(r",\s+(?=\d)")
# words RecipeNLG's ingredient-name list sometimes contains that are not foods ("lengthwise", "green")
_NAME_NOISE = frozenset("""lengthwise crosswise diagonal diagonally thin thinly thick sliced chopped diced minced cubed
    cubes cube pieces piece inch inches halves halved half strips wedges rings chunks shredded grated crushed
    packed peeled drained rinsed divided optional garnish taste all purpose whole fresh dried frozen ground
    green red yellow white black orange purple brown golden dark light large small medium big mini""".split())
LONG_LINE = 160
_PEPPER_VEG = re.compile(r"\b(?:chopped|diced|sliced|seeded|minced|cut|strips|rings|halved|cored)\b")
_OPTIONAL = re.compile(r"\boptional\b|\bif\s+desired\b|\bif\s+you\s+like\b")
_PRECOOKED = re.compile(r"(?<!un)\bcooked\b|\bleftover\b|\bday[\s-]old\b")

SIGNIFICANT_MIN = 8   # an unstated step with a default >= 8 min makes total time unverifiable
_NUMWORD = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine"}


# =============================================================================
# 3b. PANTRY STAPLES (used for grading). An ingredient name counts as a staple
#     when it matches an entry exactly, after removing size, preparation, fat,
#     salt and temperature words ("2 large eggs" -> egg, "extra-virgin olive oil"
#     -> olive oil, "low-sodium chicken broth" -> chicken broth). "A or B" is a
#     staple if either is; "A and B" only if both are. Everything not listed is an
#     extra: fresh herbs, other produce, meat and fish, cheese, cream, sour cream,
#     yogurt, canned soups, seasoning packets and mixes, bottled sauces, and less
#     common spices (curry powder, garam masala, turmeric, coriander, ...).
# =============================================================================
STAPLES = {
    "Water": ["water", "ice", "ice cubes", "ice water"],
    "Salt and pepper": ["salt", "pepper", "black pepper", "ground black pepper", "ground pepper", "peppercorns",
                        "seasoned salt", "seasoning salt"],
    "Fats and oils": ["butter", "margarine", "oleo", "shortening", "vegetable shortening", "oil", "vegetable oil",
                      "canola oil", "olive oil", "corn oil", "peanut oil", "sunflower oil", "safflower oil",
                      "cooking oil", "salad oil", "cooking spray"],
    "Baking basics": ["flour", "all-purpose flour", "sugar", "white sugar", "brown sugar", "powdered sugar",
                      "confectioners sugar", "icing sugar", "baking soda", "baking powder", "cornstarch", "corn starch",
                      "vanilla", "vanilla extract"],
    "Milk and eggs": ["milk", "egg", "eggs", "egg whites", "egg yolks"],
    "Onion and garlic": ["onion", "yellow onion", "white onion", "red onion", "sweet onion", "spanish onion",
                         "vidalia onion", "garlic", "garlic cloves", "cloves garlic", "fresh garlic"],
    "Dried herbs and spices": ["garlic powder", "garlic salt", "onion powder", "dried minced onion", "paprika",
                               "chili powder", "cumin", "ground cumin", "cinnamon", "ground cinnamon", "nutmeg",
                               "ground nutmeg", "ground ginger", "ground cloves", "allspice", "ground allspice",
                               "cayenne", "cayenne pepper", "ground red pepper", "red pepper flakes",
                               "crushed red pepper", "crushed red pepper flakes", "dry mustard", "ground mustard",
                               "oregano", "dried oregano", "oregano leaves", "thyme", "dried thyme", "thyme leaves",
                               "dried basil", "dried parsley", "parsley flakes", "dried rosemary", "bay leaf",
                               "bay leaves", "italian seasoning", "dried dill", "dill weed"],
    "Condiments": ["ketchup", "catsup", "mustard", "yellow mustard", "prepared mustard", "dijon mustard",
                   "mayonnaise", "mayo", "soy sauce", "worcestershire sauce", "hot sauce", "hot pepper sauce",
                   "vinegar", "white vinegar", "cider vinegar", "apple cider vinegar", "distilled white vinegar",
                   "honey"],
    "Broth and bouillon": ["broth", "stock", "chicken broth", "beef broth", "vegetable broth", "chicken stock",
                           "beef stock", "vegetable stock", "bouillon", "chicken bouillon", "beef bouillon",
                           "bouillon cubes", "chicken bouillon cubes", "beef bouillon cubes",
                           "chicken bouillon granules", "beef bouillon granules"],
}
# descriptors removed before matching a name against STAPLES
_STAPLE_STRIP = frozenset("""large small medium extra jumbo big chopped minced diced sliced grated beaten softened
    melted cold warm hot boiling lukewarm room temperature tap unsalted salted low sodium reduced fat free nonfat
    lowfat skim whole light dark pure real virgin kosher sea table iodized coarse coarsely fine finely cracked freshly
    granulated packed sifted unbleached organic plain nonstick non stick sticks hard boiled hardboiled of the a to
    taste for frying greasing pan as needed divided additional more""".split())


def _sg(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("oes"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


_STAPLE_INDEX = {" ".join(_sg(w) for w in _WORD.findall(n.lower())): cat
                 for cat, names in STAPLES.items() for n in names}


def staple_category(name: str):
    """Staple group for an ingredient name, or None if it counts as an extra."""
    words = _WORD.findall(name.lower())
    if not words:
        return None
    for ws in (words, [w for w in words if w not in _STAPLE_STRIP]):
        key = " ".join(_sg(w) for w in ws)
        if key in _STAPLE_INDEX:
            return _STAPLE_INDEX[key]
    if re.search(r"\s+or\s+", name):                         # "butter or margarine": either is fine
        cats = [staple_category(x) for x in re.split(r"\s+or\s+", name)]
        if any(cats):
            return next(c for c in cats if c)
    parts = [x for x in re.split(r"\s+and\s+|\s*&\s*|\s*,\s*", name) if x.strip()]
    if len(parts) > 1:                                         # "salt and pepper": both must be staples
        cats = [staple_category(x) for x in parts]
        if all(cats):
            return cats[0]
    return None


# =============================================================================
# 4. Ingredient-line analysis
# =============================================================================
@dataclass
class Line:
    text: str            # original
    low: str
    name: str            # display name (NER item if found, else cleaned text)
    tokens: list
    optional: bool
    staple: list | None  # staple names if the whole line is staples


def _staple_of(tokens: list, low: str):
    core = [t for t in tokens if t not in _FILLERS]
    heads = {t for t in core if t in STAPLE_HEADS}
    if not core or not heads:
        return None
    allowed = set(heads)
    for h in heads:
        allowed |= _STAPLE_MODS[_HEAD_GROUP[h]]
    if not all(t in allowed for t in core):
        return None
    if heads & {"pepper", "peppercorns"} and _PEPPER_VEG.search(low):
        return None                                           # "1 pepper, diced" is a vegetable
    return sorted({STAPLE_HEADS[h] for h in heads})


def parse_lines(measurements, ner) -> list[Line]:
    raw = []
    for s in as_list(measurements):
        if not s or not s.strip():
            continue
        # a long line holding several "..., 2 cups X, 1 tsp Y" items is split into its items
        if len(s) > 150 and len(_PACKED_SPLIT.findall(s)) >= 2:
            raw.extend(x for x in _PACKED_SPLIT.split(s) if x.strip())
        else:
            raw.append(s)
    merged: list[str] = []
    for s in raw:
        # re-join a line RecipeNLG split inside "(...)": only when THIS piece closes the
        # parenthesis ("4 squash (about" + "1 1/4 pounds), halved"). An unclosed "(" in
        # the source must never swallow the lines after it.
        if merged and merged[-1].count("(") > merged[-1].count(")") and s.count(")") > s.count("("):
            merged[-1] += ", " + s
        else:
            merged.append(s)
    ner_items = sorted({n.lower().strip() for n in as_list(ner) if len(n.strip()) > 2}, key=len, reverse=True)
    out = []
    for s in merged:
        low = s.lower().strip()
        if low.endswith(":"):
            continue
        tokens = [w for w in _WORD.findall(_PAREN.sub(" ", low).split(",")[0]) if w not in _UNITS]
        if not tokens or (set(tokens) <= _SECTION_WORDS and not re.search(r"\d", low)):
            continue
        name = next((n for n in ner_items if n in low), " ".join(tokens))
        out.append(Line(s, low, name, tokens, bool(_OPTIONAL.search(low)), _staple_of(tokens, low)))
    return out


_NAME_ALIASES = {"all-purpose": "all-purpose flour", "all purpose": "all-purpose flour"}   # RecipeNLG NER quirk


def parse_names(ner) -> list[str]:
    """The ingredient-name list, lower-cased and de-duplicated, without non-food noise ("lengthwise")."""
    out, seen = [], set()
    for n in as_list(ner):
        name = " ".join(str(n).split()).lower()
        name = _NAME_ALIASES.get(name, name)
        toks = _WORD.findall(name)
        if len(name) < 3 or not toks or all(t in _NAME_NOISE or t in _FILLERS or t in _UNITS for t in toks):
            continue
        key = " ".join(sorted(toks))
        if key not in seen:
            seen.add(key)
            out.append(name)
    return out


def match_concept(c: Concept, low: str):
    if c.exclude and c.exclude.search(low):
        return None
    if c.match.search(low) and not (c.match_block and c.match_block.search(low)):
        return "match", ""
    if c.variant and c.variant.search(low):
        return "variant", ""
    if c.generic and c.generic.search(low) and not (c.generic_block and c.generic_block.search(low)):
        return "match", c.generic_note
    return None


# =============================================================================
# 5. Rubric pre-grade
# =============================================================================
def _count_phrase(n: int, word: str, items) -> str:
    shown = ", ".join(items[:8]) + (f", +{len(items) - 8} more" if len(items) > 8 else "")
    return f"{_NUMWORD.get(n, str(n))} {word}{'s' if n != 1 else ''} ({shown})"


def _fmt_min(lo: float, hi: float) -> str:
    f = lambda x: f"{x:g}" if x < 100 else f"{x:.0f}"
    return f"{f(hi)} min" if abs(hi - lo) < 1e-9 else f"{f(lo)}-{f(hi)} min"


def analyze(rec: dict, q: dict, cache: dict, prune=None, tiebreak=(0.0, 0), display: bool = True):
    """
    Judge ingredients from the ingredient-name column only, check time/equipment from the
    directions only, and assign a pre-grade.
    prune(best_grade, best_rest): time/equipment checks can only add violations, so if the
    caller says the ingredient-only (optimistic) result can't make the cut, return None.
    """
    # Ingredient judgments use ONLY the ingredient-name column (your `ingredients`,
    # RecipeNLG's NER). Full ingredient lines and directions are never used for them.
    if "names" not in cache:
        cache["names"] = parse_names(rec.get("NER"))
    names = cache["names"]
    concepts = [CONCEPTS[n] for n in q["concepts"]]
    tags, used, variants, extras, staples = [], {}, {}, [], set()
    for name in names:
        tag = None
        for c in concepts:
            r = match_concept(c, name)
            if r:
                kind, note = r
                if kind == "variant" and staple_category(name):
                    kind, note = "match", "a pantry staple stands in"   # garlic powder for garlic: no shopping
                if kind == "match":
                    used.setdefault(c.name, name + (f" ({note})" if note else ""))
                    tag = ("query", c.name)
                elif c.name not in used:
                    variants.setdefault(c.name, name)
                    tag = ("variant", c.name)
                else:
                    tag = ("query", c.name)
                break
        if tag is None:
            if staple_category(name):
                staples.add(name); tag = ("staple", "")
            else:
                extras.append(name); tag = ("extra", "")
        tags.append(tag)
    variants = {k: v for k, v in variants.items() if k not in used}

    hard, soft, notes = [], [], []
    viol = []          # human-readable: (severity, what, detail)
    n_q = len(concepts)
    n_used = len(used) + len(variants)
    min_used = q.get("min_used", n_q)
    if n_used == 0:
        hard.append("Uses none of the query ingredients")
        viol.append(("hard", "None of the query ingredients used", f"uses none of: {', '.join(q['concepts'])}"))
    shortfall = max(0, min_used - n_used)
    missing = [c.name for c in concepts if c.name not in used and c.name not in variants]
    if shortfall and n_used:
        counted = missing[:shortfall]                   # each missing ingredient is its own soft violation
        soft.extend(["__missing__"] * len(counted))
        for m in counted:
            viol.append(("soft", "Missing query ingredient", f"{m} is not in the ingredient list"))
        if len(missing) > shortfall:
            notes.append(f"Allowed to skip: {', '.join(missing[shortfall:])}")
    elif missing and n_used:
        notes.append(f"Uses {n_used} of {n_q} (allowed: missing {', '.join(missing)})")
    for cname, got in variants.items():
        soft.append(f"Substitution: {got} for {cname}")
        viol.append(("soft", "Different form of a query ingredient", f"{got} instead of {cname}"))
    extra_names = extras
    if extra_names:
        soft.extend(["__extra__"] * len(extra_names))
        for x in extra_names:
            viol.append(("soft", "Extra ingredient", f"{x} is neither a query ingredient nor a pantry staple"))
    if not names:
        notes.append("Ingredient-name list is empty")
    for cname, got in used.items():
        if "(" in got:
            notes.append(f"Check {cname}: {got}")
    if prune is not None:
        g_opt = 0 if hard else (2 if not soft else 1 if len(soft) == 1 else 0)
        if prune(g_opt, (-len(soft), -len(missing), -len(extra_names), 0) + tuple(tiebreak)):
            return None

    # ---- time
    t_summary, stated_ev, unstated_ev = "", [], []
    if q.get("time_limit"):
        if "time" not in cache:
            cache["time"] = infer_time(rec.get("directions"), None, details=True)   # directions only
        ev = cache["time"]["events"]
        stated_ev = [e for e in ev if e["type"] == "stated"]
        unstated_ev = [e for e in ev if e["type"] == "estimated" and e["minutes"] >= SIGNIFICANT_MIN]
        # a query ingredient NAMED as cooked/leftover ("cooked rice") when the query wants it cooked in time
        for name, tag in zip(names, tags):
            if tag[0] == "query" and not CONCEPTS[tag[1]].precooked_ok and _PRECOOKED.search(name):
                unstated_ev.append({"type": "estimated", "minutes": 15, "verb": "precooked ingredient",
                                    "source": "ingredients", "text": name})
        lo = sum(e["lo"] for e in stated_ev)
        hi = sum(e["hi"] for e in stated_ev)
        limit = q["time_limit"]
        hard_max = q.get("time_hard_max", limit * 1.25)
        t_summary = f"Stated durations total {_fmt_min(lo, hi)}"
        if hi > hard_max:
            hard.append(f"{t_summary}, more than 25% over the {limit} min limit")
            viol.append(("hard", "Time far over the limit",
                         f"stated durations add up to {_fmt_min(lo, hi)}; the limit is {limit} min and anything "
                         f"over {hard_max:g} min is too long"))
        elif hi > limit:
            soft.append(f"{t_summary} (within 25% over)")
            viol.append(("soft", "Time over the limit",
                         f"stated durations add up to {_fmt_min(lo, hi)}, over the {limit} min limit but within 25%"))
        if lo != hi and ((lo <= limit) != (hi <= limit) or (lo <= hard_max) != (hi <= hard_max)):
            notes.append(f"Borderline: graded on the upper end of {_fmt_min(lo, hi)}")
        if unstated_ev:
            what = "; ".join(f"{e['verb']}: “{e['text'][:70]}”" for e in unstated_ev[:2])
            soft.append(f"Time unverifiable ({what})")
            steps = "; ".join(f"“{e['text'][:90]}”" for e in unstated_ev[:3])
            viol.append(("soft", "Total time can't be verified",
                         f"{'this step gives' if len(unstated_ev) == 1 else 'these steps give'} no duration: {steps}"))
        if "pressure cooker" in q.get("require", []) and stated_ev and not re.search(
                r"come\s+to\s+pressure|build|reach(?:es)?\s+pressure|preheat", " ".join(e["text"] for e in stated_ev)):
            notes.append("Pressure build-up time not stated (not counted)")

    # ---- equipment
    if "eq" not in cache and (display or q.get("require") or q.get("exclude")):
        cache["eq"] = infer_equipment(rec.get("directions"), None, evidence=True)   # directions only
    eq = cache.get("eq")
    have = set(eq["appliances"]) | set(eq["tools"]) if eq else set()
    opt = set(eq["optional"]) if eq else set()
    for r in q.get("require", []):
        if r in opt and r not in have:
            notes.append(f"{r} only offered as an alternative")
        elif r not in have:
            hard.append(f"Required {r} missing")
            viol.append(("hard", "Required equipment not used", f"the recipe does not use a {r}"))
    for x in q.get("exclude", []):
        if x in have:
            hard.append(f"Uses the excluded {x} (“{eq['evidence'].get(x, '')[:80]}”)")
            viol.append(("hard", "Excluded equipment used", f"uses the {x}: “{eq['evidence'].get(x, '')[:110]}”"))
        elif x in opt:
            notes.append(f"{x} offered as an alternative")

    # ---- grade + judgment text in the style of the guidelines
    n_soft = len(soft)
    grade = 0 if hard else (2 if n_soft == 0 else 1 if n_soft == 1 else 0)
    parts = list(hard)
    soft_txt = [s for s in soft if s not in ("__extra__", "__missing__")]
    if soft.count("__missing__"):
        soft_txt.insert(0, f"Missing {', '.join(missing[:soft.count('__missing__')])}")
    if extra_names:
        soft_txt.insert(0, _count_phrase(len(extra_names), "extra", extra_names))
    parts += soft_txt
    if not hard and n_soft == 0:
        parts = [("Uses both" if n_q == 2 else f"Uses all {_NUMWORD.get(n_q, n_q).lower()}")
                 if not missing else f"Uses {n_used} of {n_q}",
                 "nothing beyond staples"]
        if t_summary:
            parts.append(t_summary)
        for r in q.get("require", []):
            parts.append(f"uses {r}")
    elif not hard and n_soft >= 2 and len(soft_txt) > 1:
        parts.append(f"{n_soft} soft violations")
    if t_summary and not any(p.startswith("Stated durations") for p in parts) and "time" in cache:
        parts.append(t_summary)
    return {
        "grade": grade, "judgment": "; ".join(parts), "notes": " | ".join(notes),
        "used": used, "variants": variants, "missing": missing, "extras": extra_names,
        "optional": [], "staples": sorted(staples), "tags": tags, "names": names,
        "n_soft": n_soft, "n_extras": len(extra_names), "hard": bool(hard),
        "stated": stated_ev, "unstated": unstated_ev, "eq": eq,
        "unverifiable": bool(unstated_ev), "violations": viol,
    }


# =============================================================================
# 6. Streaming BM25 baseline (two passes; memory independent of corpus size)
# =============================================================================
_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = frozenset("no and with a an the of in for or".split())
K1, B = 0.9, 0.4


def _variants(t: str) -> frozenset:
    if t.isdigit():
        return frozenset({t})
    if t.endswith("ies"):
        base = t[:-3] + "y"
    elif t.endswith("oes"):
        base = t[:-2]
    elif t.endswith("es") and t[:-2].endswith(("sh", "ch", "x")):
        base = t[:-2]
    elif t.endswith("s") and not t.endswith("ss") and len(t) > 3:
        base = t[:-1]
    else:
        base = t
    v = {t, base, base + "s"}
    if base.endswith(("o", "sh", "ch", "x")):
        v.add(base + "es")
    if base.endswith("y"):
        v.add(base[:-1] + "ies")
    return frozenset(v)


def _doc_text(rec: dict) -> str:
    if not isinstance(rec.get("ingredients", ""), str):        # Parquet list columns
        return " ".join([str(rec.get("title", ""))] + as_list(rec.get("ingredients"))
                        + as_list(rec.get("directions"))).lower()
    return f"{rec.get('title', '')} {rec.get('ingredients', '')} {rec.get('directions', '')}".lower()


class BM25:
    def __init__(self, queries):
        self.qgroups = {q["qid"]: [_variants(t) for t in _TOKEN.findall(q["text"].lower()) if t not in _STOP]
                        for q in queries}
        self.groups = sorted({g for gs in self.qgroups.values() for g in gs}, key=sorted)
        self.gid = {g: i for i, g in enumerate(self.groups)}
        self.v2g: dict[str, list[int]] = {}
        for g, i in self.gid.items():
            for v in g:
                self.v2g.setdefault(v, []).append(i)
        self.vocab = frozenset(self.v2g)
        self.df = [0] * len(self.groups)
        self.n = 0
        self.total_len = 0

    def observe(self, rec):                                   # pass 1
        toks = _TOKEN.findall(_doc_text(rec))
        self.n += 1
        self.total_len += len(toks)
        touched = {i for v in self.vocab.intersection(toks) for i in self.v2g[v]}
        for i in touched:
            self.df[i] += 1

    def finalize(self):
        self.avgdl = self.total_len / max(self.n, 1)
        self.idf = [math.log(1 + (self.n - d + 0.5) / (d + 0.5)) for d in self.df]

    def scores(self, rec) -> dict:                            # pass 2
        toks = _TOKEN.findall(_doc_text(rec))
        present = self.vocab.intersection(toks)
        if not present:
            return {}
        tf = [0] * len(self.groups)
        for v in present:
            c = toks.count(v)
            for i in self.v2g[v]:
                tf[i] += c
        norm = K1 * (1 - B + B * len(toks) / self.avgdl)
        out = {}
        for qid, gs in self.qgroups.items():
            s = 0.0
            for g in gs:
                f = tf[self.gid[g]]
                if f:
                    s += self.idf[self.gid[g]] * f * (K1 + 1) / (f + norm)
            if s:
                out[qid] = s
        return out


# =============================================================================
# 7. Pool construction
# =============================================================================
def iter_records(data_path: str, limit: int | None = None):
    """
    Yield (row_number, record) from a RecipeNLG CSV, or from Parquet chunks given
    as a folder or a glob ("chunks/*.parquet"). All chunks are read as ONE corpus,
    so BM25 statistics and the top-k are global, not per chunk.
    """
    if data_path.endswith(".csv"):
        with open(data_path, newline="", encoding="utf-8") as f:
            for i, rec in enumerate(csv.DictReader(f)):
                if limit is not None and i >= limit:
                    return
                yield i, canonical_record(rec)
        return
    import pyarrow.parquet as pq                               # pip install pyarrow
    pattern = os.path.join(data_path, "*.parquet") if os.path.isdir(data_path) else data_path
    files = sorted(glob.glob(pattern), key=lambda s: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)])
    if not files:
        raise SystemExit(f"no Parquet files match {pattern}")
    i = 0
    for path in files:
        pf = pq.ParquetFile(path)
        colmap = resolve_parquet_columns(pf.schema_arrow.names, path)
        for batch in pf.iter_batches(batch_size=10_000, columns=list(colmap)):
            for rec in batch.to_pylist():
                if limit is not None and i >= limit:
                    return
                yield i, canonical_record({colmap[k]: v for k, v in rec.items()})
                i += 1


def _doc_id(rec: dict, i: int) -> str:
    for k in ("id", "", "Unnamed: 0", "__index_level_0__"):
        v = rec.get(k)
        if v not in (None, ""):
            return str(v).strip()
    return str(i)


def _signature(rec: dict) -> tuple:
    title = " ".join(_WORD.findall(str(rec.get("title", "")).lower()))
    return title, tuple(sorted(n.lower().strip() for n in as_list(rec.get("NER"))))


def _keep(rec: dict) -> dict:
    return {k: rec.get(k, "") for k in ("title", "ingredients", "directions", "link", "NER", "source")}


def _push(heap, size, key, payload, counter):
    item = (key, counter, payload)
    if len(heap) < size:
        heapq.heappush(heap, item)
    elif key > heap[0][0]:
        heapq.heapreplace(heap, item)


def build_pool(data_path: str, depth: int, limit: int | None, log=print, rubric_depth: int | None = None,
               queries: list | None = None, min_grade2: int = 3, min_grade1: int = 3):
    """
    Rubric run: best candidates kept per draft grade; its top-k reserves min_grade2
    grade-2 and min_grade1 grade-1 slots (when the corpus has them), then fills the
    rest in grade order. BM25 run: plain top-k (depth 0 turns it off).
    """
    queries = queries or QUERIES
    rdepth = rubric_depth or depth
    need = {q["qid"]: max(1, q.get("min_used", len(q["concepts"])) - 1) for q in queries}
    anchors = {q["qid"]: [CONCEPTS[c].anchors for c in q["concepts"]] for q in queries}
    bm25 = BM25(queries)

    def rows():
        return iter_records(data_path, limit)

    t0 = time.perf_counter()
    for i, rec in rows():
        bm25.observe(rec)
        if (i + 1) % 250_000 == 0:
            log(f"  pass 1: {i + 1:,} rows ({time.perf_counter() - t0:.0f}s)")
    bm25.finalize()
    log(f"pass 1 done: {bm25.n:,} recipes, avg length {bm25.avgdl:.0f} tokens ({time.perf_counter() - t0:.0f}s)")

    cap = max(rdepth, min_grade2 + min_grade1) * 3                 # headroom for near-duplicates
    rub_heaps = {q["qid"]: {2: [], 1: [], 0: []} for q in queries}
    bm_heaps = {q["qid"]: [] for q in queries}
    counter = 0
    t1 = time.perf_counter()
    for i, rec in rows():
        did = _doc_id(rec, i)
        did_key = -int(did) if did.isdigit() else 0
        sc = bm25.scores(rec)
        ing_low = " ".join(as_list(rec.get("NER"))).lower().replace("-", " ")   # ingredient names; hyphen = space
        cache: dict = {}
        for q in queries:
            qid = q["qid"]
            s = sc.get(qid, 0.0)
            counter += 1
            if s and depth > 0:
                h = bm_heaps[qid]
                if len(h) < depth * 3 or (s, did_key) > h[0][0]:
                    _push(h, depth * 3, (s, did_key), (did, _keep(rec)), counter)
            hits = sum(any(a in ing_low for a in group) for group in anchors[qid])
            if hits < need[qid]:
                continue
            hs = rub_heaps[qid]

            def prune(g_opt, rest, hs=hs):     # skip only if no grade it could still reach has room for it
                return all(len(hs[g]) >= cap and rest <= hs[g][0][0][1:] for g in range(g_opt + 1))

            a = analyze(rec, q, cache, prune=prune, tiebreak=(s, did_key), display=False)
            if a is None:
                continue
            key = (a["grade"], -a["n_soft"], -len(a["missing"]), -a["n_extras"], -int(a["unverifiable"]), s, did_key)
            _push(hs[a["grade"]], cap, key, (did, _keep(rec)), counter)
        if (i + 1) % 250_000 == 0:
            log(f"  pass 2: {i + 1:,} rows ({time.perf_counter() - t1:.0f}s)")
    log(f"pass 2 done ({time.perf_counter() - t1:.0f}s)")

    pool = []
    for q in queries:
        qid = q["qid"]
        entries: dict[tuple, dict] = {}
        order = []
        # rubric run: de-duplicate, reserve the grade quotas, fill the rest in grade order
        ranked, by_sig = [], {}
        for key, _, (did, rec) in sorted((it for g in (2, 1, 0) for it in rub_heaps[qid][g]), reverse=True):
            sig = _signature(rec)
            if sig in by_sig:
                if did != by_sig[sig]["did"]:
                    by_sig[sig]["dups"].append(did)
                continue
            by_sig[sig] = {"key": key, "did": did, "rec": rec, "dups": []}
            ranked.append(by_sig[sig])
        chosen = []
        for g, m in ((2, min_grade2), (1, min_grade1)):
            chosen += [x for x in ranked if x["key"][0] == g][:m]
        for x in ranked:
            if len(chosen) >= rdepth:
                break
            if x not in chosen:
                chosen.append(x)
        chosen.sort(key=lambda x: x["key"], reverse=True)
        for rank, x in enumerate(chosen, 1):
            sig = _signature(x["rec"])
            entries[sig] = {"doc_id": x["did"], "rec": x["rec"], "runs": {"rubric": rank}, "dups": list(x["dups"])}
            order.append(sig)
        for run, heap in (("bm25", bm_heaps[qid]),):
            run_depth = depth
            rank = 0
            for _, _, (did, rec) in sorted(heap, reverse=True):
                sig = _signature(rec)
                if sig in entries:
                    e = entries[sig]
                    if did != e["doc_id"] and did not in e["dups"]:
                        e["dups"].append(did)
                    if run not in e["runs"] and rank < run_depth:
                        rank += 1
                        e["runs"][run] = rank
                    continue
                if rank >= run_depth:
                    continue
                rank += 1
                entries[sig] = {"doc_id": did, "rec": rec, "runs": {run: rank}, "dups": []}
                order.append(sig)
        for sig in order:
            e = entries[sig]
            e["analysis"] = analyze(e["rec"], q, {})
            e["q"] = q
            pool.append(e)
    return pool


def read_run_file(path: str, depth: int) -> dict:
    """{qid: [recipe ids]}: the top `depth` per query, ordered as trec_eval does (score down, id down)."""
    by_q: dict = {}
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 5:
                by_q.setdefault(parts[0], []).append((parts[2], float(parts[4])))
    out = {}
    for qid, rows in by_q.items():
        rows.sort(key=lambda x: x[0], reverse=True)
        rows.sort(key=lambda x: -x[1])
        out[qid] = [d for d, _ in rows[:depth]]
    return out


def read_judged(paths) -> dict:
    """{qid: {recipe id: grade}} from one or more qrels files."""
    judged: dict = {}
    for path in paths:
        with open(path) as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 4:
                    judged.setdefault(parts[0], {})[parts[2]] = int(parts[3])
    return judged


def build_topup(data_path: str, queries: list, run_paths: list, judged_paths: list, depth: int = 10, log=print):
    """
    Judging sheet entries for the recipes in run files' top `depth` that have no judgment
    yet. A new recipe that is a near-duplicate (same title and ingredient names) of a
    judged one comes pre-filled with that grade and a note, for you to confirm.
    """
    qmap = {q["qid"]: q for q in queries}
    judged = read_judged(judged_paths)
    wanted: dict = {}                                  # qid -> {recipe id: {run name: rank}}
    for path in run_paths:
        name = os.path.splitext(os.path.basename(path))[0]
        for qid, docs in read_run_file(path, depth).items():
            if qid not in qmap:
                log(f"  {name}: query {qid} is not in this query set; skipped")
                continue
            for rank, did in enumerate(docs, 1):
                if did not in judged.get(qid, {}):
                    wanted.setdefault(qid, {}).setdefault(did, {})[name] = rank
    if not wanted:
        return [], []
    need = {d for docs in wanted.values() for d in docs} | {d for qid in wanted for d in judged.get(qid, {})}
    recs, t0 = {}, time.perf_counter()
    for i, rec in iter_records(data_path):
        did = _doc_id(rec, i)
        if did in need:
            recs[did] = _keep(rec)
            if len(recs) == len(need):
                break                                  # everything found: no need to read further
    log(f"  read {len(recs):,} of {len(need):,} needed recipes ({time.perf_counter() - t0:.0f}s)")
    missing = sorted(d for docs in wanted.values() for d in docs if d not in recs)
    pool = []
    for qid in sorted(wanted, key=int):
        q = qmap[qid]
        judged_sig = {}
        for did, grade in judged.get(qid, {}).items():
            if did in recs:
                judged_sig.setdefault(_signature(recs[did]), (did, grade))
        by_sig: dict = {}
        for did, runs in sorted(wanted[qid].items(), key=lambda kv: min(kv[1].values())):
            if did not in recs:
                continue
            sig = _signature(recs[did])
            if sig in by_sig:                          # duplicate among the new recipes
                e = by_sig[sig]
                e["dups"].append(did)
                for run, rank in runs.items():
                    e["runs"][run] = min(rank, e["runs"].get(run, rank))
                continue
            e = {"doc_id": did, "rec": recs[did], "runs": dict(runs), "dups": []}
            if sig in judged_sig:
                jd, grade = judged_sig[sig]
                e["final_grade"], e["note"] = grade, f"near-duplicate of judged recipe {jd} (grade {grade})"
            by_sig[sig] = e
        for e in by_sig.values():
            e["analysis"] = analyze(e["rec"], q, {})
            e["q"] = q
            pool.append(e)
    return pool, missing


def _refuse_overwrite(paths, force: bool) -> None:
    taken = [p for p in paths if os.path.exists(p)]
    if taken and not force:
        raise SystemExit(f"{', '.join(taken)} already exist(s); choose another --out, or add --force to replace")


# =============================================================================
# 8. Outputs: annotation sheet (CSV) + review page (HTML)
# =============================================================================
SHEET_COLS = ["qid", "query", "doc_id", "title", "runs", "pre_grade", "pre_judgment", "notes",
              "query_ingredients_used", "missing", "extras", "staples", "stated_time", "unstated_steps",
              "appliances", "tools", "link", "duplicate_ids", "final_grade", "annotator_notes"]


def _link(rec):
    l = str(rec.get("link", "")).strip()
    return l if not l or l.startswith("http") else "http://" + l


def write_sheet(pool, path, final: bool = False):
    rows = []
    for e in pool:
        a, q, rec = e["analysis"], e["q"], e["rec"]
        rows.append({
            "qid": q["qid"], "query": q["text"], "doc_id": e["doc_id"], "title": rec.get("title", ""),
            "runs": " | ".join(f"{k}#{v}" for k, v in e["runs"].items()),
            "pre_grade": a["grade"], "pre_judgment": a["judgment"], "notes": a["notes"],
            "query_ingredients_used": "; ".join(f"{k}: {v}" for k, v in a["used"].items()),
            "missing": ", ".join(a["missing"]), "extras": ", ".join(a["extras"]),
            "staples": ", ".join(a["staples"]),
            "stated_time": "; ".join(f"{_fmt_min(x['lo'], x['hi'])} ({x['phrase']})" for x in a["stated"]),
            "unstated_steps": "; ".join(f"{x['verb']}: {x['text'][:80]}" for x in a["unstated"]),
            "appliances": ", ".join(a["eq"]["appliances"]), "tools": ", ".join(a["eq"]["tools"]),
            "link": _link(rec), "duplicate_ids": " ".join(e["dups"]),
            "final_grade": e.get("final_grade", a["grade"] if final else ""), "annotator_notes": e.get("note", ""),
            "_best": min(e["runs"].values()),
        })
    rows.sort(key=lambda r: (int(r["qid"]), -r["pre_grade"], r.pop("_best")))
    with open(path, "w", newline="", encoding="utf-8-sig") as f:   # -sig so Excel shows UTF-8 correctly
        w = csv.DictWriter(f, fieldnames=SHEET_COLS)
        w.writeheader()
        w.writerows(rows)


_CSS = """
:root{--bg:#fafaf8;--card:#fff;--fg:#1d1d1b;--mute:#6b6b66;--line:#e4e2dc;--q:#d8f0dc;--st:#ecebe7;--ex:#fadcd9;
--opt:#fbf0c9;--var:#fde2c4;--g2:#2e7d32;--g1:#b26a00;--g0:#c62828;--hl:#fff3b0}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--card:#20201e;--fg:#ecebe6;--mute:#a09f98;--line:#34332f;
--q:#1f3d25;--st:#2c2c29;--ex:#4a2523;--opt:#4a4020;--var:#4d3418;--hl:#4d4520}}
body{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:24px}
main{max-width:980px;margin:auto}h2{margin:40px 0 4px}.narr{color:var(--mute);margin:0 0 6px}
.cons{font-size:13px;color:var(--mute);margin-bottom:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:12px 0}
.head{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}.title{font-weight:600;font-size:16px}
.meta{font-size:12px;color:var(--mute)}.badge{font-weight:700;border-radius:6px;padding:1px 8px;color:#fff}
.g2{background:var(--g2)}.g1{background:var(--g1)}.g0{background:var(--g0)}
.judg{margin:6px 0}.notes{font-size:13px;color:var(--mute)}
.ings{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0;padding:0;list-style:none}
.ings li{border-radius:6px;padding:2px 8px;font-size:13px}.query{background:var(--q)}.staple{background:var(--st)}
.extra{background:var(--ex)}.optional{background:var(--opt)}.variant{background:var(--var)}
.tag{font-size:11px;color:var(--mute);margin-left:4px}ol{margin:6px 0 6px 20px;padding:0}ol li{margin:2px 0}
.time,.eq{font-size:13px;margin-top:6px}mark{background:var(--hl);color:inherit}
.legend span{display:inline-block;border-radius:6px;padding:1px 8px;margin-right:6px;font-size:12px}
.qhead{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 16px;margin:6px 0 4px}
.qhead div{margin:3px 0}
.scroll{overflow-x:auto}.toc{border-collapse:collapse;width:100%;font-size:14px}
.toc th,.toc td{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
.toc th{color:var(--mute);font-weight:600}a{color:inherit}
.rules{margin:4px 0 10px 20px;padding:0}.rules li{margin:2px 0}
.cardmeta{margin:6px 0 2px}.cardmeta div{margin:1px 0}.cardmeta a{word-break:break-all}
.viol{margin:4px 0 6px 20px;padding:0}.viol li{margin:3px 0}.viol li.hard b{color:var(--g0)}
.sev{color:var(--mute);font-size:12px}.ok{color:var(--g2);margin:4px 0}
.note{border-left:4px solid var(--g1);background:var(--card);padding:8px 14px;margin:12px 0;border-radius:6px}
code{font-size:12px;word-break:break-all}
"""


def _cap(s: str) -> str:
    return s[0].upper() + s[1:]


def _run_label(name: str) -> str:
    return {"rubric": "rubric ranking", "bm25": "BM25"}.get(name, f"run {name}")


def write_html(pool, path, depth, final: bool = False, intro: str | None = None):
    gword = "Grade" if final else "Draft grade"
    out = [f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, "
           f"initial-scale=1'><title>Relevance judgments</title><style>{_CSS}</style></head><body><main>",
           "<h1>Relevance judgments</h1>",
           f"<p class='narr'>{html.escape(intro)}</p>" if intro else
           f"<p class='narr'>For each query: the union of the top {depth} recipes from the rubric ranking and the top "
           f"{depth} from BM25, with near-duplicate recipes merged.</p>"]
    if not final:
        out.append("<p class='narr'>These are draft grades; confirm or override each in <code>final_grade</code> "
                   "in the CSV.</p>")
    # rubric
    out.append("<h2>Grading rubric</h2><div class='qhead'><div><b>Grades</b></div><ul class='rules'>")
    out += [f"<li><b>{g}</b>: {html.escape(d)}</li>" for g, d in RUBRIC_GRADES]
    out.append("</ul><div><b>Soft violations</b> (each counts once)</div><ul class='rules'>")
    out += [f"<li>{html.escape(_cap(x))}</li>" for x in RUBRIC_SOFT]
    out.append("</ul><div><b>Hard violations</b> (any one gives grade 0)</div><ul class='rules'>")
    out += [f"<li>{html.escape(_cap(x))}</li>" for x in RUBRIC_HARD]
    out.append("</ul><div><b>Sources</b></div><ul class='rules'>")
    out += [f"<li>{html.escape(x)}</li>" for x in RUBRIC_SOURCES]
    out.append("</ul></div>")
    # staples
    out.append("<h2>Pantry staples</h2><div class='qhead'><div>Assumed to be on hand and never counted as extras. "
               "Size, preparation and fat/salt words are ignored (\u201clarge eggs\u201d, \u201cextra-virgin olive "
               "oil\u201d, \u201clow-sodium broth\u201d).</div><ul class='rules'>")
    out += [f"<li><b>{html.escape(cat)}</b>: {html.escape(', '.join(items))}</li>" for cat, items in STAPLES.items()]
    out.append("</ul><div>Everything else is an extra: fresh herbs, other fresh produce, meat and fish, cheese, cream, "
               "sour cream, yogurt, canned soups, seasoning packets and mixes, bottled sauces, and less common spices "
               "(curry powder, garam masala, turmeric, coriander).</div></div>")
    out.append("<div class='note'><b>Note:</b> Ingredients are matched with hand-written rules, one set per query "
               "ingredient. There are no embeddings or fuzzy matching. These rules exist only for the ingredients in "
               "our queries and candidates. A new query ingredient needs its own rule set before it can be graded."
               "</div>")
    out.append("<p class='legend'>Ingredient colours on each recipe: <span class='query'>query ingredient</span>"
               "<span class='variant'>different form</span><span class='extra'>extra</span>"
               "<span class='staple'>staple</span></p>")
    by_q: dict[str, list] = {}
    for e in pool:
        by_q.setdefault(e["q"]["qid"], []).append(e)

    def parts(q):
        """What the query asks for, split by the components that define its type."""
        rows = [("Ingredients", ", ".join(q["concepts"]))]
        if q.get("min_used"):
            rows[0] = ("Ingredients", f"{', '.join(q['concepts'])} (at least {q['min_used']} of {len(q['concepts'])})")
        if q.get("time_limit"):
            rows.append(("Time", f"within {q['time_limit']} min; over "
                                 f"{q.get('time_hard_max', q['time_limit'] * 1.25):g} min is too long"))
        eq = [f"must use {r}" for r in q.get("require", [])] + [f"must not use {x}" for x in q.get("exclude", [])]
        if eq:
            rows.append(("Equipment", "; ".join(eq)))
        return rows

    # overview: every query with its type
    out.append(f"<h2>Queries</h2><div class='scroll'><table class='toc'><thead><tr><th>Query</th><th>Type</th>"
               f"<th>Query text</th><th>Recipes</th><th>{gword}s 2 / 1 / 0</th></tr></thead><tbody>")
    for qid in sorted(by_q, key=int):
        q, g = by_q[qid][0]["q"], [e["analysis"]["grade"] for e in by_q[qid]]
        out.append(f"<tr><td><a href='#q{qid}'>Q{qid}</a></td><td>{html.escape(q['type'])}</td>"
                   f"<td>{html.escape(q['text'])}</td><td>{len(g)}</td>"
                   f"<td>{g.count(2)} / {g.count(1)} / {g.count(0)}</td></tr>")
    out.append("</tbody></table></div>")

    for qid in sorted(by_q, key=int):
        q = by_q[qid][0]["q"]
        spec = "".join(f"<div><b>{html.escape(k)}:</b> {html.escape(v)}</div>" for k, v in parts(q))
        out.append(f"<h2 id='q{qid}'>Q{qid} · {html.escape(q['type'])}</h2>"
                   f"<div class='qhead'><div><b>Query:</b> {html.escape(q['text'])}</div>"
                   f"<div><b>Narrative:</b> {html.escape(q['narrative'])}</div>{spec}</div>")
        for e in sorted(by_q[qid], key=lambda e: (-e["analysis"]["grade"], min(e["runs"].values()))):
            a, rec = e["analysis"], e["rec"]
            link = _link(rec)
            runs = ", ".join(f"{_run_label(k)} #{v}" for k, v in e["runs"].items())
            meta = [f"<div><b>Recipe Row ID:</b> {html.escape(e['doc_id'])}</div>",
                    f"<div><b>Ranking used:</b> {html.escape(runs)}</div>"]
            if link:
                shown = link if len(link) <= 80 else link[:77] + "..."
                meta.append(f"<div><b>Recipe source link:</b> <a href='{html.escape(link)}' target='_blank' "
                            f"rel='noopener'>{html.escape(shown)}</a></div>")
            if e["dups"]:
                meta.append(f"<div><b>Duplicate Recipe Row IDs:</b> {html.escape(', '.join(e['dups']))}</div>")
            v = a["violations"]
            n_soft = sum(1 for s, _, _ in v if s == "soft")
            if not v:
                summary = f"{gword} 2 \u2014 no violations"
            elif any(s == "hard" for s, _, _ in v):
                summary = f"{gword} 0 \u2014 hard violation"
            else:
                summary = f"{gword} {a['grade']} \u2014 {_NUMWORD.get(n_soft, str(n_soft)).lower()} soft violation" \
                          + ("s" if n_soft != 1 else "")
            out.append(f"<div class='card' id='q{qid}-{html.escape(e['doc_id'])}'><div class='head'>"
                       f"<span class='badge g{a['grade']}'>{a['grade']}</span>"
                       f"<span class='title'>{html.escape(str(rec.get('title', '')))}</span></div>"
                       f"<div class='meta cardmeta'>{''.join(meta)}</div>"
                       f"<div class='judg'><b>{html.escape(summary)}</b></div>")
            if v:
                out.append("<div><b>Violations</b></div><ul class='viol'>")
                for sev, what, detail in v:
                    out.append(f"<li class='{sev}'><b>{html.escape(what)}</b> <span class='sev'>({sev})</span>: "
                               f"{html.escape(detail)}</li>")
                out.append("</ul>")
            else:
                met = ["uses every query ingredient", "nothing beyond pantry staples"]
                if e["q"].get("time_limit"):
                    met.append(f"stated time within {e['q']['time_limit']} min")
                met += [f"uses the {r}" for r in e["q"].get("require", [])]
                met += [f"no {x}" for x in e["q"].get("exclude", [])]
                out.append(f"<div class='ok'>{html.escape(_cap(', '.join(met)))}.</div>")
            if a["notes"]:
                out.append(f"<div class='notes'><b>Notes:</b> {html.escape(a['notes'])}</div>")
            out.append("<ul class='ings'>")
            for name, (kind, cname) in zip(a["names"], a["tags"]):
                tag = f"<span class='tag'>{html.escape(cname)}</span>" if cname else ""
                out.append(f"<li class='{kind}'>{html.escape(name)}{tag}</li>")
            out.append("</ul>")
            full = as_list(rec.get("ingredients"))
            if full:
                out.append("<div class='meta'><b>Full ingredient lines (for reading only, not graded):</b> "
                           + html.escape(" · ".join(full)) + "</div>")
            out.append("<ol>")
            for step in as_list(rec.get("directions")):
                out.append(f"<li>{html.escape(step)}</li>")
            out.append("</ol>")
            if e["q"].get("time_limit"):
                st = ", ".join(f"<mark>{html.escape(_fmt_min(x['lo'], x['hi']))}</mark> "
                               f"<span class='meta'>“{html.escape(x['phrase'])}”</span>" for x in a["stated"]) or "none"
                out.append(f"<div class='time'><b>Stated durations:</b> {st}</div>")
                if a["unstated"]:
                    us = "; ".join(f"{html.escape(x['verb'])} — “{html.escape(x['text'][:110])}”" for x in a["unstated"])
                    out.append(f"<div class='time'><b>Steps with no stated duration:</b> {us}</div>")
            eq = a["eq"]
            focus = set(e["q"].get("require", [])) | set(e["q"].get("exclude", []))
            items = []
            for n in eq["appliances"] + eq["tools"]:
                s = html.escape(n)
                if n in focus:
                    s = f"<mark>{s}</mark> <span class='meta'>“{html.escape(eq['evidence'].get(n, '')[:100])}”</span>"
                items.append(s)
            opt = f" · optional: {html.escape(', '.join(eq['optional']))}" if eq["optional"] else ""
            out.append(f"<div class='eq'><b>Equipment:</b> {', '.join(items) or 'none detected'}{opt}</div></div>")
    out.append("</main></body></html>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


# =============================================================================
# 9. Completed sheet -> TREC qrels (+ pre-grade agreement)
# =============================================================================
def read_sheet(path: str) -> list:
    """
    Rows of a judging sheet saved as CSV. Tolerates what spreadsheet apps add on export: a
    title line above the header (Numbers writes the sheet name), a byte-order mark, and ';' or
    tab separators.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        text = f.read()
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines[:10]) if "qid" in l and "doc_id" in l), 0)
    body = "".join(lines[start:])
    try:                                       # spreadsheet apps in some regions save with ';' or tabs
        delimiter = csv.Sniffer().sniff(body[:8192], delimiters=",;\t").delimiter
    except csv.Error:
        delimiter = ","
    # only the separator is sniffed: the sniffer can guess quoting wrongly, and every spreadsheet
    # app writes standard CSV quoting (a quote inside a cell is doubled)
    return list(csv.DictReader(io.StringIO(body, newline=""), dialect=csv.excel, delimiter=delimiter))


def write_qrels(sheet_path, out_path, log=print, accept_pregrades: bool = False):
    """Completed annotation sheet -> TREC qrels; duplicates inherit the grade.
    accept_pregrades: a row with an empty final_grade takes its (manually verified) pre_grade."""
    if not sheet_path.lower().endswith(".csv"):
        raise SystemExit(f"{sheet_path} is not a .csv file. Save the sheet as CSV (Excel: File > Save As > "
                         "CSV UTF-8; Numbers: File > Export To > CSV) and point --sheet at that file.")
    rows = read_sheet(sheet_path)
    cols = list(rows[0].keys()) if rows else []
    missing = [c for c in ("qid", "doc_id", "pre_grade", "final_grade") if c not in cols]
    if missing:
        raise SystemExit(f"{sheet_path} has no column(s) {missing}. Columns found: {cols}\n"
                         "Keep the header row exactly as the pool command wrote it.")

    n = blank = agree = accepted = 0
    conf = [[0] * 3 for _ in range(3)]
    lines = []
    for r in rows:
        g = (r.get("final_grade") or "").strip()
        if g == "" and accept_pregrades:
            g = str(int(float(r["pre_grade"])))
            accepted += 1
            for did in [r["doc_id"]] + (r.get("duplicate_ids") or "").split():
                lines.append(f"{r['qid']} 0 {did} {g}")
            continue
        if g == "":
            blank += 1
            continue
        if re.fullmatch(r"[012](?:\.0+)?", g):        # spreadsheets sometimes save 2 as "2.0"
            g = g[0]
        else:
            raise SystemExit(f"Q{r['qid']} doc {r['doc_id']}: final_grade must be 0, 1 or 2 (got {g!r})")
        for did in [r["doc_id"]] + (r.get("duplicate_ids") or "").split():
            lines.append(f"{r['qid']} 0 {did} {g}")
        n += 1
        pg = int(float(r["pre_grade"]))
        agree += pg == int(g)
        conf[pg][int(g)] += 1

    if n == 0 and accepted == 0:
        raise SystemExit(
            f"No grades found: all {blank} rows of {sheet_path} have an empty final_grade, so nothing was written.\n"
            "Enter 0, 1 or 2 in the final_grade column for each recipe (read them in the matching .html page),\n"
            "save the file as CSV under the same name, then run this command again.\n"
            "To accept every draft grade instead: rerun the pool or topup command that made the sheet with\n"
            "--final-grades --force (fills final_grade in the sheet), or add --accept-pregrades here.")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    log(f"wrote {len(lines)} qrels lines ({n + accepted} recipes + duplicates) to {out_path}")
    if accepted:
        log(f"  {accepted} grades accepted from pre_grade (you verified them), {n} entered in final_grade")
    if blank:
        log(f"WARNING: {blank} rows have no final_grade yet and were skipped")
    if n:
        log(f"pre-grade agreed with the grades you entered on {agree}/{n} = {agree / n:.0%}")
        log("confusion (rows = pre-grade, cols = final):  0    1    2")
        for i in range(3):
            log(f"                                       {i}  " + "  ".join(f"{c:3d}" for c in conf[i]))


# =============================================================================
# 10. Feasibility: how many recipes each query (and backup) would rate relevant
# =============================================================================
MIN_GRADE2, MIN_GRADE1, LARGE = 3, 3, 200


def feasibility(data_path: str, limit: int | None = None, log=print, qset: str = "pilot", csv_path: str | None = None,
                qids: set | None = None, candidates_only: bool = False):
    """One pass over the corpus; counts draft grades for every query of a set and every candidate
    (or only some slots with `qids`, and only the candidates with `candidates_only`)."""
    from collections import Counter
    check_query_set(qset)
    queries, alternates = QUERY_SETS[qset]
    cands = ([] if candidates_only else [(q["qid"], "main", q) for q in queries]) + \
            [(k, lab, v) for k, opts in alternates.items() for lab, v in opts.items()]
    if qids:
        cands = [c for c in cands if c[0] in qids]
    if not cands:
        raise SystemExit("nothing to measure: no queries or candidates match --qids / --candidates-only")
    need = {id(q): max(1, q.get("min_used", len(q["concepts"])) - 1) for _, _, q in cands}
    anchors = {id(q): [CONCEPTS[c].anchors for c in q["concepts"]] for _, _, q in cands}
    counts = {id(q): Counter() for _, _, q in cands}
    t0 = time.perf_counter()
    n = 0
    for i, rec in iter_records(data_path, limit):
        n += 1
        names_low = " ".join(as_list(rec.get("NER"))).lower().replace("-", " ")
        cache: dict = {}
        for _, _, q in cands:
            if sum(any(a in names_low for a in g) for g in anchors[id(q)]) < need[id(q)]:
                continue
            counts[id(q)][analyze(rec, q, cache, display=False)["grade"]] += 1
        if n % 250_000 == 0:
            log(f"  {n:,} recipes ({time.perf_counter() - t0:.0f}s)")
    log(f"\nscanned {n:,} recipes in {time.perf_counter() - t0:.0f}s; target: at least {MIN_GRADE2} grade-2 and "
        f"{MIN_GRADE1} grade-1 recipes; 'large' = over {LARGE} relevant (judgments will be very incomplete)\n")
    log(f"{'qid':>4} {'option':6} {'grade 2':>8} {'grade 1':>8} {'relevant':>9}  {'verdict':<22} query")
    table = []
    for qid, lab, q in sorted(cands, key=lambda c: (int(c[0]), c[1] != "main", c[1])):
        c = counts[id(q)]
        rel = c[2] + c[1]
        short = [f"grade {g}" for g, m in ((2, MIN_GRADE2), (1, MIN_GRADE1)) if c[g] < m]
        verdict = ("few " + " & ".join(short)) if short else ("ok, large" if rel > LARGE else "ok")
        log(f"{qid:>4} {lab:6} {c[2]:>8,} {c[1]:>8,} {rel:>9,}  {verdict:<22} {q['text']}")
        table.append([qid, lab, q["type"], c[2], c[1], rel, verdict, q["text"]])
    if csv_path:
        os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["qid", "option", "type", "grade_2", "grade_1", "relevant", "verdict", "query"])
            w.writerows(table)
        log(f"\nwrote {csv_path}")
    if alternates:
        log(f"\nUse candidates with:  python src/pool_annote.py pool --set {qset} ... --alt <label,label>   "
            f"(one per query)")


# =============================================================================
# Rubric text shared by the review page and the guidelines files (single source of truth)
# =============================================================================
RUBRIC_GRADES = [
    ("2", "uses every query ingredient, nothing beyond pantry staples, and meets every time and equipment constraint"),
    ("1", "exactly one soft violation"),
    ("0", "two or more soft violations, or any hard violation"),
]
RUBRIC_SOFT = [
    "each extra ingredient beyond the pantry staples",
    "each query ingredient that is missing",
    "each query ingredient used in a different form (fresh tomatoes for canned, linguine for spaghetti); a pantry "
    "staple standing in, such as garlic powder for garlic, is not a violation",
    "stated time over the limit by up to 25%",
    "total time can't be verified because a substantial step gives no duration, such as \u201ccook rice per package "
    "directions\u201d (counts once)",
]
RUBRIC_HARD = [
    "stated time more than 25% over the limit",
    "a required appliance is not used",
    "an excluded appliance is used",
    "none of the query ingredients are used",
]
RUBRIC_SOURCES = [
    "Ingredients are judged from the recipe's ingredient-name list only.",
    "Time and equipment are judged from the directions only.",
    "Time is the sum of the durations the directions state, including marinating and resting; for a range such as "
    "35\u201340 minutes the higher number is used.",
    "Items marked optional count as extras, because the ingredient-name list does not record that they are optional.",
]


# =============================================================================
# 11. Judging guidelines generated from the same lists the grader uses
# =============================================================================
def write_guidelines(path: str, queries: list):
    out = ["# Relevance judging guidelines", "", "## Grades", ""]
    out += [f"- **{g}**: {d}." for g, d in RUBRIC_GRADES]
    out += ["", "**Soft violations** (each counts once):", ""] + [f"- {x[0].upper() + x[1:]}." for x in RUBRIC_SOFT]
    out += ["", "**Hard violations** (any one gives grade 0):", ""] + [f"- {x[0].upper() + x[1:]}." for x in RUBRIC_HARD]
    out += ["", "**Sources**:", ""] + [f"- {x}" for x in RUBRIC_SOURCES] + [""]
    out += [           "## Pantry staples", "",
           "Assumed to be on hand; never counted as extras. Size, preparation and fat/salt descriptors are ignored "
           "(\"large eggs\", \"extra-virgin olive oil\", \"low-sodium broth\").", ""]
    for cat, items in STAPLES.items():
        out.append(f"- **{cat}**: {', '.join(items)}")
    out += ["", "Everything else is an extra, including fresh herbs, other fresh produce, meat and fish, cheese, "
            "cream, sour cream, yogurt, canned soups, seasoning packets and mixes, bottled sauces (salsa, pasta "
            "sauce, BBQ sauce), and less common spices (curry powder, garam masala, turmeric, coriander).", "",
            "## Queries", ""]
    for q in queries:
        cons = []
        if q.get("time_limit"):
            hard = q.get("time_hard_max", q["time_limit"] * 1.25)
            cons.append(f"time limit {q['time_limit']} min (over {hard:g} min is a hard violation)")
        cons += [f"must use: {r}" for r in q.get("require", [])] + [f"must not use: {x}" for x in q.get("exclude", [])]
        out += [f"### Q{q['qid']} · {q['type']}", "", f"**Query:** {q['text']}", "",
                f"**Narrative:** {q['narrative']}", ""]
        if cons:
            out += [f"**Constraints:** {'; '.join(cons)}", ""]
        out += ["| Recipe | Judgment | Grade |", "| --- | --- | --- |",
                "| [ID] (add after judging) | | 2 |", "| [ID] | | 1 |", "| [ID] | | 0 |", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


# =============================================================================
def write_queries_json(path: str, queries: list) -> None:
    """The queries as JSON for build_index / run_bm25 / evaluate (no Python needed to read them)."""
    out = []
    for q in queries:
        limit = q.get("time_limit")
        out.append({
            "qid": q["qid"], "type": q["type"], "text": q["text"], "ingredients": list(q["concepts"]),
            "time_limit": limit, "time_hard_max": q.get("time_hard_max", limit * 1.25 if limit else None),
            "require": list(q.get("require", [])), "exclude": list(q.get("exclude", [])),
            "min_used": q.get("min_used"), "narrative": q["narrative"],
        })
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pool", help="build the pool, annotation sheet and review page")
    p.add_argument("--data", required=True,
                   help="RecipeNLG CSV, or a folder / glob of Parquet chunks with columns "
                        + ", ".join(PARQUET_COLS) + " (needs pyarrow)")
    p.add_argument("--set", default="pilot", choices=["pilot", "eval"], help="query set (default pilot)")
    p.add_argument("--out", default=None, help="output prefix -> <out>.csv and <out>.html (default pools/<set>_pool)")
    p.add_argument("--depth", type=int, default=10, help="top-k taken from each run (default 10)")
    p.add_argument("--rubric-depth", type=int, default=None,
                   help="top-k from the rubric run if different from --depth (e.g. 20 when its top 10 are all relevant)")
    p.add_argument("--limit", type=int, default=None, help="only read the first N rows (for a quick test)")
    p.add_argument("--alt", default="", help="swap in candidate queries, e.g. 101a,105b (one per query)")
    p.add_argument("--min-grade2", type=int, default=3, help="grade-2 slots reserved in the rubric run (default 3)")
    p.add_argument("--min-grade1", type=int, default=3, help="grade-1 slots reserved in the rubric run (default 3)")
    p.add_argument("--force", action="store_true", help="replace existing output files")
    p.add_argument("--final-grades", action="store_true",
                   help="the grades are verified: show them as final and fill final_grade in the CSV")
    fz = sub.add_parser("feasibility", help="count how many recipes each query and candidate would rate relevant")
    fz.add_argument("--data", required=True)
    fz.add_argument("--set", default="pilot", choices=["pilot", "eval"], help="query set (default pilot)")
    fz.add_argument("--csv", default=None, help="also write the counts to this CSV, e.g. stats/feasibility_pilot.csv")
    fz.add_argument("--qids", default="", help="only these slots, e.g. 112,113,131")
    fz.add_argument("--candidates-only", action="store_true", help="measure only the candidates, not the main queries")
    fz.add_argument("--limit", type=int, default=None)
    gd = sub.add_parser("guidelines", help="write the judging guidelines (staples + queries) as Markdown")
    gd.add_argument("--set", default="pilot", choices=["pilot", "eval"], help="query set (default pilot)")
    gd.add_argument("--out", default=None, help="default guidelines/<set>_guidelines.md")
    gd.add_argument("--alt", default="", help="use candidate queries, e.g. 101a,105b")
    ex = sub.add_parser("export-queries", help="write the queries as JSON for the index, run and evaluation scripts")
    ex.add_argument("--set", default="pilot", choices=["pilot", "eval"], help="query set (default pilot)")
    ex.add_argument("--out", default=None, help="default queries/<set>_queries.json")
    ex.add_argument("--alt", default="", help="use candidate queries, e.g. 101a,105b")
    tp = sub.add_parser("topup", help="judging sheet for unjudged recipes in run files' top-k (adds to a pool)")
    tp.add_argument("--data", required=True)
    tp.add_argument("--set", default="pilot", choices=["pilot", "eval"], help="query set (default pilot)")
    tp.add_argument("--runs", required=True, nargs="+", help="TREC run files whose top-k must be judged")
    tp.add_argument("--judged", nargs="*", default=[], help="every qrels file already made for this set")
    tp.add_argument("--depth", type=int, default=10, help="top-k of each run (default 10)")
    tp.add_argument("--out", default=None, help="output prefix (default pools/<set>_topup)")
    tp.add_argument("--alt", default="", help="use candidate queries, e.g. 101a,105b")
    tp.add_argument("--force", action="store_true", help="replace existing output files")
    tp.add_argument("--final-grades", action="store_true",
                    help="the draft grades are accepted: fill final_grade in the CSV and show them as final")
    r = sub.add_parser("qrels", help="convert the completed sheet into TREC qrels")
    r.add_argument("--sheet", required=True)
    r.add_argument("--out", default="qrels.txt")
    r.add_argument("--force", action="store_true", help="replace an existing qrels file")
    r.add_argument("--accept-pregrades", action="store_true",
                   help="use pre_grade for rows whose final_grade is empty (only if you verified them)")
    args = ap.parse_args(argv)
    if args.cmd in ("pool", "topup", "guidelines", "export-queries") and args.out is None:
        args.out = {"pool": f"pools/{args.set}_pool", "topup": f"pools/{args.set}_topup",
                    "guidelines": f"guidelines/{args.set}_guidelines.md",
                    "export-queries": f"queries/{args.set}_queries.json"}[args.cmd]
    if args.cmd == "topup":
        _refuse_overwrite([args.out + ".csv", args.out + ".html"], args.force)
        queries = active_queries(args.alt, args.set)
        print(f"top-up: unjudged recipes in the top {args.depth} of {', '.join(args.runs)}")
        pool, missing = build_topup(args.data, queries, args.runs, args.judged, args.depth)
        if missing:
            print(f"  WARNING: {len(missing)} run recipe(s) not found in {args.data}: {', '.join(missing[:10])}")
        if not pool:
            print("nothing new to judge: every recipe in those top lists already has a judgment")
            return
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        names = ", ".join(os.path.splitext(os.path.basename(r))[0] for r in args.runs)
        intro = (f"Recipes in the top {args.depth} of {names} that had no judgment yet, with near-duplicate recipes "
                 f"merged. Rows marked as near-duplicates of a judged recipe come with that grade filled in.")
        write_sheet(pool, args.out + ".csv", final=args.final_grades)
        write_html(pool, args.out + ".html", args.depth, final=args.final_grades, intro=intro)
        per_q: dict = {}
        for e in pool:
            per_q.setdefault(e["q"]["qid"], []).append(e)
        print(f"\n{len(pool)} recipes to judge -> {args.out}.csv (grades) and {args.out}.html (reading)")
        for qid in sorted(per_q, key=int):
            es = per_q[qid]
            pre = sum("final_grade" in e for e in es)
            g = [e["analysis"]["grade"] for e in es]
            print(f"  Q{qid:>3}: {len(es):2d} new   draft grades 2/1/0 = {g.count(2)}/{g.count(1)}/{g.count(0)}"
                  + (f"   ({pre} near-duplicate(s) of judged recipes, grade filled in)" if pre else ""))
        step = "Next" if args.final_grades else "When every final_grade is filled"
        qrels_out = f"qrels/{os.path.basename(args.out)}_qrels.txt"           # named after the sheet: one file per round
        print(f"\n{step}:  python src/pool_annote.py qrels --sheet {args.out}.csv --out {qrels_out}")
        return
    if args.cmd == "pool":
        _refuse_overwrite([args.out + ".csv", args.out + ".html"], args.force)
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        pool = build_pool(args.data, args.depth, args.limit, rubric_depth=args.rubric_depth,
                          queries=active_queries(args.alt, args.set), min_grade2=args.min_grade2,
                          min_grade1=args.min_grade1)
        write_sheet(pool, args.out + ".csv", final=args.final_grades)
        write_html(pool, args.out + ".html", args.depth, final=args.final_grades)
        per_q = {}
        for e in pool:
            per_q.setdefault(e["q"]["qid"], []).append(e["analysis"]["grade"])
        print(f"\npool: {len(pool)} recipes to judge -> {args.out}.csv (grades) and {args.out}.html (reading)")
        rub = {}
        for e in pool:
            if "rubric" in e["runs"]:
                rub.setdefault(e["q"]["qid"], []).append(e["analysis"]["grade"])
        for qid in sorted(per_q, key=int):
            g, r = per_q[qid], rub.get(qid, [])
            short = [f"only {r.count(gr)} grade {gr}" for gr, m in ((2, args.min_grade2), (1, args.min_grade1))
                     if r.count(gr) < m]
            flag = "ok" if not short else "corpus has " + " and ".join(short)
            word = "grades" if args.final_grades else "pre-grades"
            print(f"  Q{qid:>2}: {len(g):3d} recipes  {word} 2/1/0 = {g.count(2)}/{g.count(1)}/{g.count(0)}"
                  f"   rubric top {len(r)}: {r.count(2)}/{r.count(1)}/{r.count(0)} ({flag})")
    elif args.cmd == "feasibility":
        feasibility(args.data, args.limit, qset=args.set, csv_path=args.csv,
                    qids={x.strip() for x in args.qids.split(",") if x.strip()} or None,
                    candidates_only=args.candidates_only)
    elif args.cmd == "export-queries":
        write_queries_json(args.out, active_queries(args.alt, args.set))
        print(f"wrote {args.out}")
    elif args.cmd == "guidelines":
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        write_guidelines(args.out, active_queries(args.alt, args.set))
        print(f"wrote {args.out}")
    else:
        _refuse_overwrite([args.out], args.force)
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        write_qrels(args.sheet, args.out, accept_pregrades=args.accept_pregrades)


if __name__ == "__main__":
    main()