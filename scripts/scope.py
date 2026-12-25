"""Batch 1b scope filter: decide which normalized recalls are in scope and in which category.

  python3 scripts/scope.py          # writes data/recalls/scope.jsonl

Rules: rules/filter.json (frozen version). Manual decisions: rules/overrides.json.
One output line per normalized recall (all 2020+ records, in or out), sorted by RecallID:
  in_scope, category, subcategory, decided_by (rule / override), rule ids, the evidence
  snippet copied from the official text, exclusion hits, and whether the title alone hit.
Counting rule (docs/architecture.md section 4): one recall = one category.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

RULES = C.ROOT / "rules" / "filter.json"
OVERRIDES = C.ROOT / "rules" / "overrides.json"
OUT = C.DATA / "recalls" / "scope.jsonl"
GROUP_ORDER = ["apparel", "textile_toy", "home_textile"]
SLEEPWEAR_REG = re.compile(r"standards? for children['’]s sleepwear|children['’]s sleepwear flammability", re.I)
SENT_RE = re.compile(r"(?<=[a-z0-9\)\"”’'])\.\s+(?=[A-Z\"“])")


def load_rules(path=RULES):
    d = json.loads(path.read_text(encoding="utf-8"))
    d["_inc"] = [(r, re.compile(r["re"], re.I)) for r in d["include"]]
    d["_exc"] = [(r, re.compile(r["re"], re.I)) for r in d["exclude"]]
    d["_child"] = re.compile(d["child_hint"], re.I)
    d["_adult"] = re.compile(d["adult_hint"], re.I)
    return d


def load_overrides(path=OVERRIDES):
    if not path.exists():
        return {}
    d = json.loads(path.read_text(encoding="utf-8"))
    return {o["recall_number"]: o for o in d["overrides"]}


def first_sentences(text, n=2):
    if not text:
        return ""
    parts = SENT_RE.split(text.strip())
    return ". ".join(parts[:n])


def slug(url):
    if not url:
        return ""
    return url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")


def fields(rec):
    """Ordered (name, text) pairs. Primary fields first, title last (secondary)."""
    return [
        ("product_name", " | ".join(p.get("name") or "" for p in rec.get("products") or [])),
        ("description", first_sentences(rec.get("description"))),
        ("url", slug(rec.get("url"))),
        ("title", rec.get("title") or ""),
    ]


def snippet(text, m, width=60):
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("…" if a else "") + text[a:b] + ("…" if b < len(text) else "")


def include_hits(rules, text, field=None):
    out = []
    for r, rx in rules["_inc"]:
        if field == "description" and r.get("desc") is False:
            continue
        m = rx.search(text)
        if m:
            out.append({"rule": r["id"], "group": r["group"], "sub": r["sub"], "match": m.group(0), "quote": snippet(text, m)})
    return out


def exclude_hits(rules, text):
    out = []
    for r, rx in rules["_exc"]:
        m = rx.search(text)
        if m:
            out.append({"rule": r["id"], "match": m.group(0), "quote": snippet(text, m)})
    return out


def pick(hits):
    """Category priority apparel > textile_toy > home_textile; inside a group, the rule order in filter.json."""
    for g in GROUP_ORDER:
        for h in hits:
            if h["group"] == g:
                return h
    return None


def age_split(rec, rules, sub):
    """children's vs adult garments (docs/architecture.md 3.3: age is a product attribute)."""
    pn = " ".join(p.get("name") or "" for p in rec.get("products") or [])
    if rules["_adult"].search(pn):
        return "adult_apparel"
    text = " ".join([pn, rec.get("description") or ""] + [h.get("name") or "" for h in rec.get("hazards") or []])
    if rules["_child"].search(text):
        return "child_sleepwear" if sub == "sleepwear" else "child_daywear"
    return "adult_apparel"


def decide(rec, rules, overrides):
    f = dict(fields(rec))
    primary = [k for k, _ in fields(rec) if k != "title"]
    hits, used = [], None
    for k in primary:
        hits = include_hits(rules, f[k], k)
        if hits:
            used = k
            break
    title_hits = include_hits(rules, f["title"])
    exc = exclude_hits(rules, f["product_name"])
    if used and used != "product_name":
        exc += [e for e in exclude_hits(rules, f[used]) if e["rule"] not in {x["rule"] for x in exc}]
    row = {
        "recall_id": rec["recall_id"],
        "recall_number": rec["recall_number_display"],
        "recall_date": rec["recall_date"],
        "title_only_hit": bool(title_hits) and not hits,
        "include_field": used,
        "include_hits": hits,
        "exclude_hits": exc,
    }
    chosen = pick(hits)
    if chosen and not exc:
        row.update(in_scope=True, category=chosen["group"], subcategory=chosen["sub"], decided_by="rule",
                   rule=chosen["rule"], evidence={"field": used, "quote": chosen["quote"]})
    else:
        row.update(in_scope=False, category=None, subcategory=None, decided_by="rule",
                   rule=(exc[0]["rule"] if chosen and exc else None),
                   evidence=({"field": "product_name" if exc[0] in exclude_hits(rules, f["product_name"]) else used,
                              "quote": exc[0]["quote"]} if chosen and exc else None))
    if row["in_scope"] and row["subcategory"] in ("sleepwear", "daywear"):
        row["subcategory"] = age_split(rec, rules, row["subcategory"])
    if row["in_scope"] and row["category"] == "apparel" and row["subcategory"] != "child_sleepwear":
        # Regulatory scope decides cross-type garments (plan 2.1 item 4): a garment recalled under the
        # children's sleepwear standard is children's sleepwear (e.g. loungewear dresses).
        hz = " ".join(h.get("name") or "" for h in rec.get("hazards") or [])
        m = SLEEPWEAR_REG.search(hz)
        if m:
            row["subcategory"] = "child_sleepwear"
            row["subcategory_note"] = {"rule": "SUB-SLEEPWEAR-REG", "quote": snippet(hz, m)}
    ov = overrides.get(rec["recall_number_display"])
    if ov:
        row.update(in_scope=ov["decision"] == "include", category=ov.get("category"), subcategory=ov.get("subcategory"),
                   decided_by="override", rule=ov["id"], override_reason=ov["reason"],
                   evidence={"field": ov.get("evidence_field", "description"), "quote": ov.get("evidence")} if ov.get("evidence") else row.get("evidence"))
        if ov.get("cross_scope"):
            row["cross_scope"] = True
        if ov.get("url_correct"):
            row["url_override"] = ov["url_correct"]
    return row


def build(records=None, rules=None, overrides=None):
    records = C.read_jsonl(C.RECALLS) if records is None else records
    rules = load_rules() if rules is None else rules
    overrides = load_overrides() if overrides is None else overrides
    return [decide(r, rules, overrides) for r in records]


def main():
    rows = build()
    C.write_jsonl(OUT, rows)
    n = sum(r["in_scope"] for r in rows)
    print(f"scope: {n} in scope of {len(rows)} -> {OUT.relative_to(C.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
