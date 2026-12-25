"""Gold set regression (docs/architecture.md 3.6.1).

  python3 scripts/gold.py      # exit 1 if any gold record is not reproduced exactly

golden/gold-1b.jsonl: about 120 hand-checked records (positive / negative / boundary) with the expected
scope decision and, for in-scope records, category, subcategory and the three label dimensions.
A rule change must reproduce every record; differences go into the review report.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import classify  # noqa: E402
import scope  # noqa: E402

GOLD = C.ROOT / "golden" / "gold-1b.jsonl"


def compare(gold_rows=None, scope_rows=None, classified=None):
    gold_rows = C.read_jsonl(GOLD) if gold_rows is None else gold_rows
    scope_rows = scope.build() if scope_rows is None else scope_rows
    classified = classify.build(scope_rows=scope_rows) if classified is None else classified
    s_by = {r["recall_number"]: r for r in scope_rows}
    c_by = {r["recall_number"]: r for r in classified}
    diffs = []
    for g in gold_rows:
        n, exp = g["recall_number"], g["expected"]
        s = s_by.get(n)
        if s is None:
            diffs.append((n, "record missing"))
            continue
        if s["in_scope"] != exp["in_scope"]:
            diffs.append((n, f"in_scope {s['in_scope']} != {exp['in_scope']}"))
            continue
        if not exp["in_scope"]:
            continue
        c = c_by[n]
        got = {"category": c["category"], "subcategory": c["subcategory"],
               "mechanisms": sorted(m["id"] for m in c["mechanisms"]),
               "hazards": sorted(h["id"] for h in c["hazards"]),
               "regulations": sorted(x["id"] for x in c["regulations"])}
        for k, v in got.items():
            if v != exp[k]:
                diffs.append((n, f"{k}: got {v}, expected {exp[k]}"))
    return diffs


def summary(gold_rows=None):
    gold_rows = C.read_jsonl(GOLD) if gold_rows is None else gold_rows
    kinds = {}
    for g in gold_rows:
        kinds[g["kind"]] = kinds.get(g["kind"], 0) + 1
    return kinds


def main():
    diffs = compare()
    k = summary()
    print(f"gold set: {sum(k.values())} records {k}; differences: {len(diffs)}")
    for n, d in diffs:
        print(f"  {n}: {d}")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
