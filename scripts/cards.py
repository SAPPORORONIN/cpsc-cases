"""Risk cards (docs/architecture.md 3.4; R-02, D-15, D-19, D-20).

A card is one matrix cell (display row x mechanism family). Cards live in cards/<id>.md and hold only two
hand-written parts: "## 法规和测试方法" (facts, every item quotes a registered official source: CPSC guidance or eCFR) and, on full
cards, "## 常见根因" (inference). Everything else on a card - counts, years, breakdowns, injury and death
reports, typical recalls - is computed here from data/recalls/classified.jsonl.

Threshold (D-19): a cell gets a card when it has >= 5 recalls, or any of its recalls reports a death or an
injury (attributes.death_reported / injury_reported). Every cell that meets it should have a card, and no other.
A daily data update can move a cell across the threshold; that is reported as a warning (threshold_warnings) and
listed on the cards page, not a failure, because daily updates change data only and cards are written in a
batch (docs/architecture.md 3.8).
Tiers (D-20): FULL_CELLS are full cards; every other card is brief.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import prevention  # noqa: E402
import stats  # noqa: E402
import trends  # noqa: E402

CARDS = C.ROOT / "cards"
SOURCES = C.ROOT / "sources.md"
MIN_RECALLS = 5
FULL_CELLS = {  # D-20, JAX 2026-12-25 03:57Z
    ("row-child-sleepwear", "fam-flam"),
    ("row-home-textile", "fam-design"),
    ("row-textile-toy", "fam-att"),
    ("row-apparel-other", "fam-att"),
    ("row-home-textile", "fam-elec"),
}
TYPICAL_N = {"full": 5, "brief": 3}
INFER_LEAD = "以下是按机理归纳的一般性推断，不是对任何一家公司召回原因的说明。"
ITEM_RE = re.compile(r"^- \{(?P<src>[A-Z]+-\d+[a-z]*(?:-\d+)?)\} “(?P<quote>[^”]+)” (?P<text>.+)$")
OFFICIAL_URL = re.compile(r"^https://(?:www\.cpsc\.gov|www\.ecfr\.gov|uscode\.house\.gov|www\.federalregister\.gov)/\S+$")  # CPSC guidance, eCFR, US Code, Federal Register (D-23, D-24)


# ---------------------------------------------------------------- card files
def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: no front matter")
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
    sections, cur = {}, None
    for line in m.group(2).splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            sections[cur] = []
        elif cur and line.strip():
            sections[cur].append(line.rstrip())
    facts, notes, bad = [], [], []
    for line in sections.get("法规和测试方法", []):
        if line.startswith("> "):
            notes.append(line[2:])
            continue
        mm = ITEM_RE.match(line)
        if mm:
            facts.append(mm.groupdict())
        else:
            bad.append(f"unparsed fact line: {line[:60]}")
    causes = [x[2:] for x in sections.get("常见根因", []) if x.startswith("- ")]
    return {"id": meta.get("id"), "row": meta.get("row"), "family": meta.get("family"), "tier": meta.get("tier"),
            "file": path.name, "facts": facts, "notes": notes, "causes": causes, "parse_problems": bad}


def load():
    return [parse(p) for p in sorted(CARDS.glob("rc-*.md"))]


def source_rows():
    out = {}
    for ln in SOURCES.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| (\S+) \|", ln)
        if m:
            out[m.group(1)] = ln
    return out


def source_url(row):
    m = re.search(r"https://[^\s|）)]+", row or "")
    return m.group(0) if m else ""


def verified_excerpts():
    """{EC-/US-/FR- id: all verified quotes of that source in sources/ecfr.json, joined} (D-23, D-24). A card quote
    from these sources must be part of one of them, so a card cannot cite text that scripts/ecfr.py verify does not
    re-check against the official original."""
    import json
    path = C.ROOT / "sources" / "ecfr.json"
    if not path.exists():
        return {}
    reg = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for e in reg.get("entries", []) + reg.get("usc", []) + reg.get("fr", []):
        out[e["id"]] = "\n".join(q["text"] for q in e.get("quotes", []))
    return out


# ---------------------------------------------------------------- cells and facts
def cells(rows):
    out = {}
    for r in rows:
        for f in stats.families_of(r):
            out.setdefault((r["display_row"], f), []).append(r)
    return out


def meets_threshold(cell_rows):
    reasons = []
    if len(cell_rows) >= MIN_RECALLS:
        reasons.append(f"≥{MIN_RECALLS} 条")
    if any(r["attributes"]["death_reported"] for r in cell_rows):
        reasons.append("有召回报告死亡")
    if any(r["attributes"]["injury_reported"] for r in cell_rows):
        reasons.append("有召回报告伤害")
    return reasons


def pick_typical(cell_rows, n):
    """Mechanical rule (no judgement): recalls reporting a death first, then an injury, then the largest disclosed
    US Units, then the most recent; ties by recall number."""
    def key(r):
        a = r["attributes"]
        return (0 if a["death_reported"] else 1, 0 if a["injury_reported"] else 1,
                -(a["units_us"] if a["units_us"] is not None else -1), -int(r["recall_date"].replace("-", "")), r["recall_number"])
    return sorted(cell_rows, key=key)[:n]


def facts(card, rows, vocab, as_of=""):
    cell_rows = sorted((r for r in rows if r["display_row"] == card["row"] and card["family"] in stats.families_of(r)),
                       key=lambda r: (r["recall_date"], r["recall_id"]))
    years = sorted({r["calendar_year"] for r in rows})
    per_year = Counter(r["calendar_year"] for r in cell_rows)
    part = trends.partial_years("calendar", years, as_of)
    first_full = years[0] if years else 0
    roll = trends.rolling(per_year, years, first_full) if years else {}
    fam = card["family"]
    return {
        "id": card["id"], "row": card["row"], "family": fam, "tier": card["tier"],
        "n": len(cell_rows),
        "row_n": sum(1 for r in rows if r["display_row"] == card["row"]),
        "threshold": meets_threshold(cell_rows),
        "years": years, "partial_years": part,
        "per_year": {str(y): per_year.get(y, 0) for y in years},
        "rolling": {str(y): v for y, v in roll.items()},
        "mechanisms": dict(Counter(m["id"] for r in cell_rows for m in r["mechanisms"] if m["family"] == fam).most_common()),
        "subcategories": dict(Counter(r["subcategory"] for r in cell_rows).most_common()),
        "hazards": dict(Counter(h["id"] for r in cell_rows for h in r["hazards"]).most_common()),
        "regulations": dict(Counter(x["id"] for r in cell_rows for x in r["regulations"]).most_common()),
        "deaths": [r["recall_number"] for r in cell_rows if r["attributes"]["death_reported"]],
        "injuries": [r["recall_number"] for r in cell_rows if r["attributes"]["injury_reported"]],
        "events": [r["recall_number"] for r in cell_rows if r["attributes"].get("hazard_event_reported")],
        "typical": [r["recall_number"] for r in pick_typical(cell_rows, TYPICAL_N.get(card["tier"], 3))],
        "recalls": [r["recall_number"] for r in cell_rows],
    }


# ---------------------------------------------------------------- checks
def problems(cards, rows, vocab):
    """Empty list = pass. Threshold both ways, tiers per D-20, fact items quote registered cpsc.gov / ecfr.gov sources
    verbatim and add no number the source row lacks, notes have no numbers, full cards have causes."""
    bad = []
    srcs = source_rows()
    verified = verified_excerpts()
    ids = [c["id"] for c in cards]
    if len(set(ids)) != len(ids):
        bad.append("duplicate card id")
    by_cell = {}
    for c in cards:
        bad += [f"{c['file']}: {p}" for p in c["parse_problems"]]
        if c["id"] != c["file"][:-3]:
            bad.append(f"{c['file']}: id {c['id']} does not match the file name")
        if vocab["categories"].get(c["row"], {}).get("level") != "display_row":
            bad.append(f"{c['id']}: unknown display row {c['row']}")
        if vocab["mechanisms"].get(c["family"], {}).get("level") != "family":
            bad.append(f"{c['id']}: unknown mechanism family {c['family']}")
        key = (c["row"], c["family"])
        if key in by_cell:
            bad.append(f"{c['id']}: second card for the same cell as {by_cell[key]}")
        by_cell[key] = c["id"]
        want = "full" if key in FULL_CELLS else "brief"
        if c["tier"] != want:
            bad.append(f"{c['id']}: tier {c['tier']!r}, D-20 says {want!r}")
        if c["tier"] == "full" and not c["causes"]:
            bad.append(f"{c['id']}: full card without 常见根因")
        if c["tier"] == "brief" and c["causes"]:
            bad.append(f"{c['id']}: brief card has 常见根因 (brief cards carry prevention-stage inference only)")
        if not c["facts"] and not c["notes"]:
            bad.append(f"{c['id']}: no 法规和测试方法 item or note")
        for it in c["facts"]:
            row = srcs.get(it["src"])
            if row is None:
                bad.append(f"{c['id']}: source {it['src']} is not registered in sources.md")
                continue
            if not OFFICIAL_URL.match(source_url(row)):
                bad.append(f"{c['id']}: source {it['src']} has no official (cpsc.gov, ecfr.gov, uscode.house.gov, federalregister.gov) link")
            if it["quote"] not in row:
                bad.append(f"{c['id']}: quote not found word for word in the {it['src']} row: {it['quote'][:50]}")
            if it["src"][:3] in ("EC-", "US-", "FR-") and it["quote"] not in verified.get(it["src"], ""):
                bad.append(f"{c['id']}: quote is not a verified excerpt of {it['src']} in sources/ecfr.json: {it['quote'][:50]}")
            row_text = re.sub(r"`[^`]*`|https?://\S+", " ", row)  # hashes and links are not text
            for num in re.findall(r"\d+", it["text"]):
                if not re.search(r"(?<!\d)" + num + r"(?!\d)", row_text):
                    bad.append(f"{c['id']}: number {num} in the explanation is not in the {it['src']} row")
        for note in c["notes"]:
            if re.search(r"\d", note):
                bad.append(f"{c['id']}: a note contains a number (numbers come from data or a quoted source)")
    names = prevention.company_names(rows)
    for c in cards:
        hits = prevention.names_in(" ".join(c["causes"]), names)
        if hits:
            bad.append(f"{c['id']}: 常见根因 names companies {hits[:5]}")
        if re.search(r"[%％]", " ".join(c["causes"])):
            bad.append(f"{c['id']}: 常见根因 has a percentage")
    return bad


def threshold_warnings(cards, rows):
    """Cells that meet the threshold without a card, and cards whose cell fell below it (warnings)."""
    out = []
    by_cell = {(c["row"], c["family"]): c["id"] for c in cards}
    allcells = cells(rows)
    for key, cr in sorted(allcells.items()):
        if meets_threshold(cr) and key not in by_cell:
            out.append(("missing", key, len(cr)))
    for key, cid in sorted(by_cell.items()):
        if not meets_threshold(allcells.get(key, [])):
            out.append(("below", key, len(allcells.get(key, []))))
    return out


def watch_list(rows):
    """Near-threshold watch list (D-21): cells below the threshold that have threshold - 1 recalls, or a recall
    whose text reports that the hazard event happened (attributes.hazard_event_reported). Not cards; shown on the
    cards page so the next batch can look at them."""
    out = []
    for key, cr in sorted(cells(rows).items()):
        if meets_threshold(cr):
            continue
        why = []
        if len(cr) == MIN_RECALLS - 1:
            why.append(f"{len(cr)} 条，差 1 条到门槛")
        ev = [r["recall_number"] for r in cr if r["attributes"].get("hazard_event_reported")]
        if ev:
            why.append("原文报告危害事件发生：" + "、".join(ev))
        if why:
            out.append({"row": key[0], "family": key[1], "n": len(cr), "why": why})
    return out


def recompute_problems(cards, rows, vocab, as_of=""):
    """Independent recount of the generated card numbers straight from the records (no shared helpers)."""
    bad = []
    for c in cards:
        f = facts(c, rows, vocab, as_of)
        mine = [r for r in rows if r["display_row"] == c["row"] and any(m["family"] == c["family"] for m in r["mechanisms"])]
        nums = {r["recall_number"] for r in mine}
        if f["n"] != len(mine) or set(f["recalls"]) != nums:
            bad.append(f"{c['id']}: recall count/list differs from a recount")
        for y, v in f["per_year"].items():
            if v != sum(1 for r in mine if str(r["calendar_year"]) == y):
                bad.append(f"{c['id']}: year {y} count differs")
        for y, v in f["rolling"].items():
            if v != sum(f["per_year"].get(str(int(y) - k), 0) for k in range(3)):
                bad.append(f"{c['id']}: rolling {y} is not the sum of three years")
        if sum(f["subcategories"].values()) != f["n"]:
            bad.append(f"{c['id']}: subcategories do not add up to the cell count")
        for mid, v in f["mechanisms"].items():
            if v != sum(1 for r in mine for m in r["mechanisms"] if m["id"] == mid):
                bad.append(f"{c['id']}: mechanism {mid} count differs")
        if set(f["deaths"]) != {r["recall_number"] for r in mine if r["attributes"]["death_reported"]}:
            bad.append(f"{c['id']}: death list differs")
        if set(f["injuries"]) != {r["recall_number"] for r in mine if r["attributes"]["injury_reported"]}:
            bad.append(f"{c['id']}: injury list differs")
        if set(f["events"]) != {r["recall_number"] for r in mine if r["attributes"].get("hazard_event_reported")}:
            bad.append(f"{c['id']}: hazard-event list differs")
        if not set(f["typical"]) <= nums:
            bad.append(f"{c['id']}: a typical recall is not in the cell")
        url = {r["recall_number"]: r["url"] for r in mine}
        for n in set(f["typical"]) | set(f["injuries"]) | set(f["events"]):
            if not re.match(r"^https://www\.cpsc\.gov/Recalls/\d{4}/\S+$", url.get(n, "")):
                bad.append(f"{c['id']}: recall {n} has no CPSC notice link")
        if f["row_n"] != sum(1 for r in rows if r["display_row"] == c["row"]):
            bad.append(f"{c['id']}: row count differs")
    return bad
