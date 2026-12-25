"""Counts for the dashboard, following the counting rules in docs/architecture.md section 4.

All numbers are recall counts (distinct RecallID), not incidence or risk rates.
  - category / subcategory / display row: one per recall; sums equal the total
  - mechanism, mechanism family, hazard, regulation: any-label counting; sums are >= the total
  - Units: summed only at total and category level; recalls without parseable US units are counted
    separately and never estimated
  - matrix: rows = display rows (D-16: children's sleepwear is its own row), columns = mechanism families;
    the row's recall count is shown at the row end, never a row sum
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

ROW_ORDER = ["row-child-sleepwear", "row-apparel-other", "row-textile-toy", "row-home-textile"]
CAT_ORDER = ["apparel", "textile_toy", "home_textile"]


def families_of(r):
    return sorted({m["family"] for m in r["mechanisms"] if m["family"]})


def compute(rows, vocab):
    fam_ids = [e["id"] for e in vocab["mechanisms"].values() if e["level"] == "family"]
    total = len(rows)
    years = sorted({r["calendar_year"] for r in rows})
    by_cat = Counter(r["category"] for r in rows)
    by_sub = Counter(f'{r["category"]}:{r["subcategory"]}' for r in rows)
    by_row = Counter(r["display_row"] for r in rows)
    year_cat = defaultdict(Counter)
    fy_cat = defaultdict(Counter)
    for r in rows:
        year_cat[r["calendar_year"]][r["category"]] += 1
        if r.get("fiscal_year"):
            fy_cat[r["fiscal_year"]][r["category"]] += 1
    rolling = {}
    for y in years:
        win = [y - 2, y - 1, y]
        if all(w in year_cat for w in win):
            rolling[y] = {c: sum(year_cat[w][c] for w in win) for c in CAT_ORDER}
            rolling[y]["total"] = sum(rolling[y][c] for c in CAT_ORDER)
    mech = Counter(m["id"] for r in rows for m in r["mechanisms"] if m["id"] != "unclassified")
    fam = Counter(f for r in rows for f in families_of(r))
    hazards = Counter(h["id"] for r in rows for h in r["hazards"])
    regs = Counter(x["id"] for r in rows for x in r["regulations"])
    matrix = {row: {f: 0 for f in fam_ids} for row in ROW_ORDER}
    for r in rows:
        for f in families_of(r):
            matrix[r["display_row"]][f] += 1
    units = {c: {"sum": 0, "disclosed": 0, "undisclosed": 0} for c in CAT_ORDER}
    for r in rows:
        u = r["attributes"]["units_us"]
        if u is None:
            units[r["category"]]["undisclosed"] += 1
        else:
            units[r["category"]]["sum"] += u
            units[r["category"]]["disclosed"] += 1
    unclassified = [r["recall_number"] for r in rows if any(m["id"] == "unclassified" for m in r["mechanisms"])]
    return {
        "total": total,
        "years": years,
        "by_category": {c: by_cat.get(c, 0) for c in CAT_ORDER},
        "by_subcategory": dict(sorted(by_sub.items())),
        "by_display_row": {k: by_row.get(k, 0) for k in ROW_ORDER},
        "year_category": {str(y): {c: year_cat[y].get(c, 0) for c in CAT_ORDER} for y in years},
        "fiscal_year_category": {str(y): {c: fy_cat[y].get(c, 0) for c in CAT_ORDER} for y in sorted(fy_cat)},
        "rolling_3yr": {str(y): v for y, v in rolling.items()},
        "mechanisms": dict(mech.most_common()),
        "families": {f: fam.get(f, 0) for f in fam_ids},
        "hazards": dict(hazards.most_common()),
        "regulations": dict(regs.most_common()),
        "matrix": matrix,
        "units": units,
        "units_total": {"sum": sum(v["sum"] for v in units.values()),
                        "disclosed": sum(v["disclosed"] for v in units.values()),
                        "undisclosed": sum(v["undisclosed"] for v in units.values())},
        "cross_scope": [r["recall_number"] for r in rows if r["cross_scope"]],
        "unclassified": unclassified,
        "deaths_reported": [r["recall_number"] for r in rows if r["attributes"]["death_reported"]],
        "injury_reported": sum(1 for r in rows if r["attributes"]["injury_reported"]),
    }


def check_counting(st, rows):
    """Return a list of violations of the section 4 relations (empty = pass)."""
    bad = []
    n = st["total"]
    if n != len({r["recall_id"] for r in rows}):
        bad.append("total is not the number of distinct RecallID")
    if sum(st["by_category"].values()) != n:
        bad.append("category counts do not add up to the total")
    if sum(st["by_subcategory"].values()) != n:
        bad.append("subcategory counts do not add up to the total")
    if sum(st["by_display_row"].values()) != n:
        bad.append("display rows do not add up to the total")
    if sum(sum(v.values()) for v in st["year_category"].values()) != n:
        bad.append("years do not add up to the total")
    classified = n - len(st["unclassified"])
    if sum(st["families"].values()) < classified:
        bad.append("mechanism family counts are below the number of classified recalls")
    if sum(st["regulations"].values()) < n:
        bad.append("regulation counts are below the total ('none' must be counted)")
    for row, cells in st["matrix"].items():
        rc = st["by_display_row"][row]
        if any(v > rc for v in cells.values()):
            bad.append(f"matrix row {row}: a cell is larger than the row's recall count")
        if rc and sum(cells.values()) < rc - sum(1 for r in rows if r["display_row"] == row and r["recall_number"] in st["unclassified"]):
            bad.append(f"matrix row {row}: cells add up to less than the row's recall count")
    ut = st["units_total"]
    if ut["disclosed"] + ut["undisclosed"] != n:
        bad.append("Units disclosed + undisclosed is not the total")
    if ut["sum"] != sum(r["attributes"]["units_us"] or 0 for r in rows):
        bad.append("category Units do not add up to the disclosed Units")
    for r in rows:
        if r["category"] not in CAT_ORDER:
            bad.append(f"{r['recall_number']}: category {r['category']!r} is not one of the three")
    return bad
