"""
constraints.py - hard time and equipment constraints, checked on the offline fields.

The same rules as the grader (pool_annote.analyze), applied to a recipe's stored fields
(build_fields.py) instead of its text, so that filtering (run_bm25.py --filter), the
violation measure (evaluate.py --fields) and the relevance judgments agree:

  time       hard violation when the stated durations' upper end is over the hard cap
             (time_hard_max, default 1.25 x the limit). An unverifiable time is a soft
             problem for the grader, so it is not a hard violation here.
  require    hard violation when the appliance is neither used nor offered as an
             alternative ("or a slow cooker" only earns a note from the grader)
  exclude    hard violation when the appliance is used; offered only as an alternative
             is a note, not a violation
"""
from __future__ import annotations

FIELD_COLUMNS = ("stated_min_high", "appliances", "tools", "optional_equipment")


def hard_violations(row: dict, time_limit=None, time_hard_max=None, require=(), exclude=()) -> list:
    """Reasons a recipe breaks a hard constraint (empty list = it passes)."""
    out = []
    if time_limit:
        cap = float(time_hard_max) if time_hard_max is not None else float(time_limit) * 1.25
        stated = float(row.get("stated_min_high") or 0)
        if stated > cap:
            out.append(f"time {stated:g} min > {cap:g}")
    have = set(row.get("appliances") or []) | set(row.get("tools") or [])
    offered = set(row.get("optional_equipment") or [])
    for r in require or ():
        if r not in have and r not in offered:
            out.append(f"no {r}")
    for x in exclude or ():
        if x in have:
            out.append(f"uses {x}")
    return out


def violation_kind(reason: str) -> str:
    """'time', 'require' or 'exclude' for a reason from hard_violations."""
    return "time" if reason.startswith("time") else "require" if reason.startswith("no ") else "exclude"
