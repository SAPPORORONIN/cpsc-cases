"""Trend series for the years page (docs/architecture.md 3.7 item 3; R-02, D-15).

Charts show three-year rolling totals; the per-year numbers go in tables. Categories are exclusive and may
be stacked; mechanism families are any-label counts and are drawn as separate small charts, never stacked.

Two switches:
  basis  - labels per D-20: "原文写明违反强制标准 / 原文未写明（缺陷召回）".
           "all", "mandatory" (the recall text cites a mandatory standard: any regulation label other than
           "industry-standard" and "none"), "defect" (everything else). The split follows what the CPSC
           recall text cites; it does not judge whether a mandatory standard applied.
  year   - "calendar" (RecallDate) or "fiscal" (recall number prefix, checked in 1a).

Event markers come from rules/events.json; every event must have a registered official source whose row in
sources.md contains the event's quote word for word.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import stats  # noqa: E402

EVENTS = C.ROOT / "rules" / "events.json"
SOURCES = C.ROOT / "sources.md"
NON_MANDATORY = {"industry-standard", "none"}
BASES = ("all", "mandatory", "defect")
YEAR_KINDS = ("calendar", "fiscal")
BASIS_ZH = {"all": "全部召回", "mandatory": "原文写明违反强制标准", "defect": "原文未写明（缺陷召回）"}  # wording per D-20
YEAR_ZH = {"calendar": "日历年", "fiscal": "财年"}


def is_mandatory(r):
    return any(x["id"] not in NON_MANDATORY for x in r["regulations"])


def basis_rows(rows, basis):
    if basis == "all":
        return list(rows)
    want = basis == "mandatory"
    return [r for r in rows if is_mandatory(r) == want]


def year_of(r, kind):
    return r["calendar_year"] if kind == "calendar" else r["fiscal_year"]


def fiscal_year_of_date(day):
    y, m = int(day[:4]), int(day[5:7])
    return y + 1 if m >= 10 else y


def rolling(per_year, years, first_full):
    """{year: sum of year-2..year} for years whose whole window starts at or after first_full (the first year
    the data covers completely)."""
    out = {}
    for y in years:
        win = (y - 2, y - 1, y)
        if win[0] >= first_full:
            out[y] = sum(per_year.get(w, 0) for w in win)
    return out


def partial_years(kind, years, as_of):
    """Years the data does not cover completely. Data starts 2020-01-01 (D-01): fiscal year 2020 began on
    2019-10-01, so it is partial. The year that contains the fetch date is partial unless the fetch is on
    its last day."""
    out = []
    if kind == "fiscal" and years and years[0] == int(C.SCOPE_START[:4]):
        out.append(years[0])
    if as_of and years:
        day = as_of[:10]
        cur = int(day[:4]) if kind == "calendar" else fiscal_year_of_date(day)
        last_day = f"{cur}-12-31" if kind == "calendar" else f"{cur}-09-30"
        if cur == years[-1] and day < last_day:
            out.append(cur)
    return out


def compute(rows, vocab, as_of=""):
    fam_ids = [e["id"] for e in vocab["mechanisms"].values() if e["level"] == "family"]
    out = {}
    for kind in YEAR_KINDS:
        years_all = sorted({year_of(r, kind) for r in rows})
        part = partial_years(kind, years_all, as_of)
        first_full = years_all[0] + 1 if years_all and years_all[0] in part else (years_all[0] if years_all else 0)
        for basis in BASES:
            sub = basis_rows(rows, basis)
            cat = defaultdict(Counter)
            fam = defaultdict(Counter)
            for r in sub:
                y = year_of(r, kind)
                cat[r["category"]][y] += 1
                for f in stats.families_of(r):
                    fam[f][y] += 1
            out[f"{basis}:{kind}"] = {
                "years": years_all,
                "partial_years": part,
                "n": len(sub),
                "category_year": {c: {str(y): cat[c].get(y, 0) for y in years_all} for c in stats.CAT_ORDER},
                "category_rolling": {c: {str(y): v for y, v in rolling(cat[c], years_all, first_full).items()} for c in stats.CAT_ORDER},
                "family_year": {f: {str(y): fam[f].get(y, 0) for y in years_all} for f in fam_ids},
                "family_rolling": {f: {str(y): v for y, v in rolling(fam[f], years_all, first_full).items()} for f in fam_ids},
            }
    return out


def load_events():
    return json.loads(EVENTS.read_text(encoding="utf-8"))["events"]


def event_year(ev, kind):
    return int(ev["date"][:4]) if kind == "calendar" else fiscal_year_of_date(ev["date"])


def event_problems(events, vocab):
    """Return a list of problems (empty = pass): each event needs id, ISO date, a registered https source whose
    sources.md row contains the quote verbatim, and known display rows / families."""
    bad = []
    text = SOURCES.read_text(encoding="utf-8")
    ids = [e.get("id") for e in events]
    if len(set(ids)) != len(ids):
        bad.append("duplicate event id")
    cats = vocab["categories"]
    mechs = vocab["mechanisms"]
    for ev in events:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", ev.get("date", "")):
            bad.append(f"{ev.get('id')}: date is not YYYY-MM-DD")
        if not ev.get("label_zh"):
            bad.append(f"{ev.get('id')}: no label")
        row = next((ln for ln in text.splitlines() if ln.startswith(f"| {ev.get('source')} ")), None)
        if row is None or "https://" not in row:
            bad.append(f"{ev.get('id')}: source {ev.get('source')} is not registered with an https link")
        elif not ev.get("quote") or ev["quote"] not in row:
            bad.append(f"{ev.get('id')}: quote is not found word for word in the {ev.get('source')} row")
        for r in ev.get("rows", []):
            if cats.get(r, {}).get("level") != "display_row":
                bad.append(f"{ev.get('id')}: unknown display row {r}")
        for f in ev.get("families", []):
            if mechs.get(f, {}).get("level") != "family":
                bad.append(f"{ev.get('id')}: unknown mechanism family {f}")
    return bad


def check_trends(tr, rows):
    """Recompute relations: per basis/kind, category years add up to the subset size; mandatory + defect = all;
    each rolling value is the sum of its three years."""
    bad = []
    for key, t in tr.items():
        s = sum(sum(v.values()) for v in t["category_year"].values())
        if s != t["n"]:
            bad.append(f"{key}: category years add up to {s}, not {t['n']}")
        for group in ("category", "family"):
            for k, roll in t[f"{group}_rolling"].items():
                per = t[f"{group}_year"][k]
                for y, v in roll.items():
                    y = int(y)
                    if v != sum(per.get(str(w), 0) for w in (y - 2, y - 1, y)):
                        bad.append(f"{key}: {group} {k} rolling {y} is not the sum of its three years")
    for kind in YEAR_KINDS:
        if tr[f"mandatory:{kind}"]["n"] + tr[f"defect:{kind}"]["n"] != tr[f"all:{kind}"]["n"] or tr[f"all:{kind}"]["n"] != len(rows):
            bad.append(f"{kind}: mandatory + defect is not the total")
    return bad
