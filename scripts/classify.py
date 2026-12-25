"""Batch 1b classification: four dimensions for every in-scope recall (docs/architecture.md 3.3).

  python3 scripts/classify.py        # writes data/recalls/classified.jsonl

Dimensions: category (from scope.jsonl), hazard outcome, failure mechanism, regulation.
Plus product attributes: age group, US units, injury and death reports, cross-scope flag.
Every label keeps: value, rule id, quoted official text, source type (rule / override).
Rules: rules/classify.json. Manual labels: rules/classify_overrides.json. Vocabulary: vocab/.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import scope  # noqa: E402

RULES = C.ROOT / "rules" / "classify.json"
OVERRIDES = C.ROOT / "rules" / "classify_overrides.json"
VOCAB = C.ROOT / "vocab"
OUT = C.DATA / "recalls" / "classified.jsonl"

NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
UNITS_ABOUT = re.compile(r"about\s+([\d][\d,]*(?:\.\d+)?)\s*(million|thousand)?", re.I)
UNITS_PLAIN = re.compile(r"^\s*([\d][\d,]*)\s*(?:units?)?\s*(?:\(|$)", re.I)
DEATH = re.compile(r"\b(died|deaths?|fatalit(?:y|ies)|fatal)\b", re.I)
NO_DEATH = re.compile(r"\bno (?:reports? of )?(?:deaths?|fatalit)", re.I)
INJURY = re.compile(r"\b(burns?|burned|injur(?:y|ies|ed)|blisters?|hospital\w*|shock injuries|died|asphyxia|lacerat\w+|scratch(?:es|ed)?|pinched)\b", re.I)
NO_INJURY_SENT = re.compile(r"\bno (?:incidents (?:or|and) )?injur", re.I)
# "No incidents of children putting snaps in their mouths or injuries have been reported." (22-709, 22-710):
# a sentence that opens with "No", has no digit or number word, and ends in "... have/has been reported" is a
# negative report as a whole (batch 2+3 fix).
NO_SENT_REPORTED = re.compile(r"^\s*no\b(?!.*\b(?:\d|one|two|three|four|five|six|seven|eight|nine|ten)\b).*\b(?:have|has) been reported\.?\s*$", re.I)


def load_vocab():
    out = {}
    for path in sorted(VOCAB.glob("*.json")):
        out[path.stem] = {e["id"]: e for e in json.loads(path.read_text(encoding="utf-8"))["entries"]}
    return out


def load_rules(path=RULES):
    d = json.loads(path.read_text(encoding="utf-8"))
    for key in ("mechanisms", "hazards", "regulations"):
        for r in d[key]:
            r["_re"] = re.compile(r["re"], re.I)
            for k in ("and", "not", "requires_hazard"):
                if k in r:
                    r["_" + k] = re.compile(r[k], re.I)
    return d


def load_overrides(path=OVERRIDES):
    if not path.exists():
        return {}
    return {o["recall_number"]: o for o in json.loads(path.read_text(encoding="utf-8"))["overrides"]}


def quote(text, m, width=70):
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("…" if a else "") + text[a:b] + ("…" if b < len(text) else "")


def parse_units(raw):
    """US units from Products.NumberOfUnits. Returns (int or None, how). Never estimates (architecture section 4)."""
    if not raw:
        return None, "missing"
    m = UNITS_ABOUT.search(raw)
    if m:
        n = float(m.group(1).replace(",", ""))
        mult = {"million": 1_000_000, "thousand": 1_000}.get((m.group(2) or "").lower(), 1)
        return int(round(n * mult)), "about"
    m = UNITS_PLAIN.match(raw)
    if m:
        return int(m.group(1).replace(",", "")), "plain"
    return None, "unparsed"


# Hazard event reported (D-21): the Injuries text says the hazard actually happened (a child choked or swallowed a
# part, someone was entrapped or strangled, a product caught fire), with or without an injury. A child putting a
# part in the mouth is NOT an event (D-22). Shown beside the
# injury and death flags; NOT part of the risk-card threshold. Injury or death reported implies an event.
EVENT = re.compile(r"\b(chok(?:ed|ing)|gagg(?:ed|ing)|swallow(?:ed|ing)|ingest(?:ed|ing|ion)|aspirat(?:ed|ion)|entrapped|"
                   r"entrapment|became trapped|strangl\w+|caught (?:on )?fire|catching fire|fires?|flames?|charring|burning|smok(?:e|ing)|sparking)\b", re.I)
HAS_NUMBER = re.compile(r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.I)


# D-22: a regulation label must rest on text that cites a rule (standard, ban, regulation, requirement, law, Act,
# "violate", "mandatory", "substantial product hazard"), never on a substance or mechanism keyword alone
# (27-028 "higher phthalate concentration levels" and 22-044 "lead that exceed the maximums allowed" cite none).
REG_WORD = re.compile(r"\b(standards?|bans?|banned|regulations?|rules?|requirements?|laws?|Act|violat\w*|mandatory|substantial product hazard)\b")


def sentence_at(text, pos):
    a = max(text.rfind(". ", 0, pos), text.rfind("? ", 0, pos), text.rfind("! ", 0, pos))
    b = min([i for i in (text.find(". ", pos), text.find("? ", pos), text.find("! ", pos)) if i >= 0] or [len(text)])
    return text[a + 2 if a >= 0 else 0:b + 1]


def regulation_cited(text, m):
    return bool(REG_WORD.search(sentence_at(text, m.start())))


def hazard_event(text):
    """Return (reported, quoted sentence or ""). A sentence counts when an event word appears and no "no"
    stands before it in a sentence without a number ("No reports of choking" does not count)."""
    for s in re.split(r"(?<=[.!?])\s+", text or ""):
        m = EVENT.search(s)
        if not m:
            continue
        if re.search(r"\bno\b", s[:m.start()], re.I) and not HAS_NUMBER.search(s):
            continue
        if NO_SENT_REPORTED.search(s):
            continue
        return True, s.strip()
    return False, ""


def injury_flags(text):
    text = text or ""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    death = any(DEATH.search(s) and not NO_DEATH.search(s) for s in sentences)
    injury = any(INJURY.search(s) and not NO_INJURY_SENT.search(s) and not NO_SENT_REPORTED.search(s) for s in sentences)
    event, quote_ = hazard_event(text)
    if not event and (injury or death):
        hit = next((s for s in sentences if (INJURY.search(s) or DEATH.search(s)) and not NO_INJURY_SENT.search(s) and not NO_SENT_REPORTED.search(s)), "")
        m = INJURY.search(hit) or DEATH.search(hit)
        # quote the clause that reports the injury, not a neighbouring clause (21-181: "a pinched lip", not the
        # child putting parts in the mouth, which is not an event, D-22)
        cut = max(hit.rfind(", ", 0, m.start()), hit.rfind(" and ", 0, m.start())) if m else -1
        clause = hit[cut + (2 if hit[cut:cut + 2] == ", " else 5):] if cut >= 0 else hit
        event, quote_ = True, (("…" if cut >= 0 else "") + clause.strip())
    return {"injury_reported": injury or death, "death_reported": death,
            "hazard_event_reported": event, "hazard_event_quote": quote_}


def classify(rec, scope_row, rules, vocab, overrides):
    hazard = " ".join(h.get("name") or "" for h in rec.get("hazards") or [])
    texts = {"hazard": hazard, "title": rec.get("title") or "", "description": rec.get("description") or ""}
    mechs, seen = [], set()
    for r in rules["mechanisms"]:
        t = texts[r["field"]]
        m = r["_re"].search(t)
        if not m:
            continue
        if "_and" in r and not r["_and"].search(t):
            continue
        if "_not" in r and r["_not"].search(t):
            continue
        if "_requires_hazard" in r and not r["_requires_hazard"].search(hazard):
            continue
        if any(x in seen for x in r.get("not_label", [])):
            continue
        if r["label"] in seen:
            continue
        seen.add(r["label"])
        if r["label"] not in vocab["mechanisms"]:
            raise ValueError(f"rule {r['id']} names mechanism {r['label']!r}, which is not in vocab/mechanisms.json")
        mechs.append({"id": r["label"], "family": vocab["mechanisms"][r["label"]]["family"], "rule": r["id"],
                      "source": "rule", "field": r["field"], "quote": quote(t, m)})
    hazards = []
    for r in rules["hazards"]:
        m = r["_re"].search(hazard)
        if m and r["label"] not in {h["id"] for h in hazards}:
            hazards.append({"id": r["label"], "rule": r["id"], "source": "rule", "quote": quote(hazard, m, 40)})
    regs = []
    for r in rules["regulations"]:
        m = r["_re"].search(hazard)
        if m and not regulation_cited(hazard, m):
            m = None  # D-22: a regulation label needs the recall text to cite a rule, not just name a substance
        if m and r["label"] not in {x["id"] for x in regs}:
            regs.append({"id": r["label"], "rule": r["id"], "source": "rule", "quote": quote(hazard, m, 40)})
    ov = overrides.get(rec["recall_number_display"])
    if ov:
        for dim, items in (("mechanisms", mechs), ("hazards", hazards), ("regulations", regs)):
            for add in ov.get("add", {}).get(dim, []):
                if add["id"] not in {x["id"] for x in items}:
                    item = {"id": add["id"], "rule": ov["id"], "source": "override", "quote": add["quote"], "reason": add["reason"]}
                    if dim == "mechanisms":
                        if add["id"] not in vocab["mechanisms"]:
                            raise ValueError(f"override {ov['id']} names mechanism {add['id']!r}, which is not in vocab/mechanisms.json")
                        item["family"] = vocab["mechanisms"][add["id"]]["family"]
                        item["field"] = add.get("field", "hazard")
                    items.append(item)
            drop = set(ov.get("remove", {}).get(dim, []))
            items[:] = [x for x in items if x["id"] not in drop]
    if not regs:
        regs.append({"id": "none", "rule": "R-NONE", "source": "rule", "quote": None})
    if not mechs:
        mechs.append({"id": "unclassified", "family": None, "rule": None, "source": "rule", "quote": None})

    products = rec.get("products") or []
    units_raw = products[0].get("number_of_units") if products else None
    units, units_how = parse_units(units_raw)
    if ov and ov.get("units_us") is not None:
        units, units_how = ov["units_us"], f"override {ov['id']}"
    injuries = " ".join(i.get("name") or "" for i in rec.get("injuries") or [])
    sub = scope_row["subcategory"]
    cat = scope_row["category"]
    row = "row-child-sleepwear" if sub == "child_sleepwear" else {
        "apparel": "row-apparel-other", "textile_toy": "row-textile-toy", "home_textile": "row-home-textile"}[cat]
    age = "adult" if sub == "adult_apparel" else ("child" if cat in ("apparel", "textile_toy") or sub == "infant_bedding" else "general")
    return {
        "recall_id": rec["recall_id"],
        "recall_number": rec["recall_number_display"],
        "recall_date": rec["recall_date"],
        "calendar_year": rec["calendar_year"],
        "fiscal_year": (2000 + int(rec["recall_number_prefix"])) if rec.get("recall_number_prefix") else None,
        "title": rec["title"],
        "url": scope_row.get("url_override") or rec["url"],
        "product_name": " | ".join(p.get("name") or "" for p in products),
        "companies": sorted({c["name"] for k in ("manufacturers", "importers", "distributors", "retailers")
                             for c in rec.get(k) or [] if c.get("name") and k != "retailers"}),
        "manufacturer_countries": rec.get("manufacturer_countries") or [],
        "category": cat,
        "subcategory": sub,
        "display_row": row,
        "category_evidence": scope_row.get("evidence"),
        "category_decided_by": scope_row["decided_by"],
        "cross_scope": bool(scope_row.get("cross_scope")),
        "mechanisms": mechs,
        "hazards": hazards,
        "regulations": regs,
        "attributes": {
            "age_group": age,
            "units_us": units,
            "units_raw": units_raw,
            "units_parse": units_how,
            "recall_alert": "(Recall Alert)" in (rec.get("title") or ""),
            "non_textile_mechanism": any(not vocab["mechanisms"].get(m["id"], {}).get("textile_material", True) for m in mechs),
            **injury_flags(injuries),
        },
        "injuries_text": injuries or None,
        "hazard_text": hazard or None,
    }


def build(records=None, scope_rows=None, rules=None, vocab=None, overrides=None):
    records = C.read_jsonl(C.RECALLS) if records is None else records
    scope_rows = C.read_jsonl(scope.OUT) if scope_rows is None else scope_rows
    rules = load_rules() if rules is None else rules
    vocab = load_vocab() if vocab is None else vocab
    overrides = load_overrides() if overrides is None else overrides
    by_id = {r["recall_id"]: r for r in records}
    out = []
    for s in scope_rows:
        if s["in_scope"]:
            out.append(classify(by_id[s["recall_id"]], s, rules, vocab, overrides))
    return out


def main():
    rows = build()
    C.write_jsonl(OUT, rows)
    unc = [r["recall_number"] for r in rows if r["mechanisms"][0]["id"] == "unclassified"]
    print(f"classified: {len(rows)} -> {OUT.relative_to(C.ROOT)}; unclassified mechanism: {len(unc)} {unc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
