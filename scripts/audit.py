"""Missed-recall audit (docs/architecture.md 3.6.2).

  python3 scripts/audit.py sample --date 2026-12-25   # draw the two samples from out-of-scope records
  python3 scripts/audit.py report                     # recompute the result from the judged audit files

Two layers, both drawn from records that the scope filter did NOT include:
  random layer: simple random sample of 200 out-of-scope records
  risk layer:   random sample of 100 out-of-scope records whose title, product name, description or
                hazard text contains a broad textile word (fabric, cotton, polyester, textile, sewn,
                stuffed, fleece, knit); used to find rule gaps, not to estimate a rate
The draw is reproducible: random.Random(seed) over the sorted RecallIDs; the seed is the audit date.
Each sampled record is judged by a person ("should_include": true/false, with a reason) in
audit/<date>.json. The miss rate is estimated from the random layer only; with zero misses the
upper bound is the rule of three (3 / n, about 95% confidence).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

AUDIT_DIR = C.ROOT / "audit"
SCOPE = C.DATA / "recalls" / "scope.jsonl"
BROAD = re.compile(r"\b(fabric|cotton|polyester|textile|sewn|stuffed|fleece|knit\w*)\b", re.I)
RANDOM_N, RISK_N = 200, 100
MAX_RATE = 0.02  # initial threshold, docs/architecture.md 3.6.2


def text_of(rec):
    return " ".join([rec.get("title") or "", " ".join(p.get("name") or "" for p in rec.get("products") or []),
                     rec.get("description") or "", " ".join(h.get("name") or "" for h in rec.get("hazards") or [])])


def draw(date: str):
    recs = {r["recall_id"]: r for r in C.read_jsonl(C.RECALLS)}
    scope = C.read_jsonl(SCOPE)
    out_ids = sorted(r["recall_id"] for r in scope if not r["in_scope"])
    rng = random.Random(date)
    rand = sorted(rng.sample(out_ids, RANDOM_N))
    risk_pool = sorted(i for i in out_ids if i not in set(rand) and BROAD.search(text_of(recs[i])))
    risk = sorted(rng.sample(risk_pool, min(RISK_N, len(risk_pool))))
    return recs, out_ids, rand, risk_pool, risk


def cmd_sample(date: str):
    path = AUDIT_DIR / f"{date}.json"
    if path.exists():
        print(f"{path.name} exists; not overwriting")
        return 1
    recs, out_ids, rand, risk_pool, risk = draw(date)

    def item(i, layer):
        r = recs[i]
        return {"layer": layer, "recall_id": i, "recall_number": r["recall_number_display"],
                "product_name": " | ".join(p.get("name") or "" for p in r.get("products") or []),
                "should_include": None, "reason": None}
    data = {"date": date, "seed": date, "out_of_scope_records": len(out_ids), "risk_pool": len(risk_pool),
            "random_n": len(rand), "risk_n": len(risk),
            "items": [item(i, "random") for i in rand] + [item(i, "risk") for i in risk]}
    AUDIT_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(C.ROOT)}: {len(rand)} random, {len(risk)} risk (pool {len(risk_pool)})")
    return 0


def consistency(data, scope_rows):
    """Problems where a judgement disagrees with the current scope: an item judged 'not in scope' must still be
    out of scope; an item judged 'should be in scope' must be in scope now (the gap was fixed)."""
    in_scope = {r["recall_number"] for r in scope_rows if r["in_scope"]}
    bad = []
    for x in data["items"]:
        if x["should_include"] is False and x["recall_number"] in in_scope:
            bad.append(f"{x['recall_number']} ({x['layer']}) is judged not in scope but is in scope now; re-judge it")
        if x["should_include"] is True and x["recall_number"] not in in_scope:
            bad.append(f"{x['recall_number']} ({x['layer']}) is judged a miss but is still not in scope; fix the filter first")
    return bad


def summarize(data, scope_rows=None):
    out = {"date": data["date"], "out_of_scope_records": data["out_of_scope_records"], "risk_pool": data["risk_pool"]}
    if scope_rows is not None:
        out["out_of_scope_records_now"] = sum(1 for r in scope_rows if not r["in_scope"])
    for layer in ("random", "risk"):
        items = [x for x in data["items"] if x["layer"] == layer]
        missed = [x for x in items if x["should_include"] is True]
        out[layer] = {"n": len(items), "judged": sum(x["should_include"] is not None for x in items),
                      "missed": [x["recall_number"] for x in missed]}
    n = out["random"]["n"]
    k = len(out["random"]["missed"])
    out["estimate"] = {"rate": k / n if n else None, "upper_95_rule_of_three": (3 / n) if n and k == 0 else None,
                       "max_rate": MAX_RATE,
                       "over_limit": (k / n > MAX_RATE) if n else None}
    return out


def cmd_report():
    scope_rows = C.read_jsonl(SCOPE)
    for path in sorted(AUDIT_DIR.glob("*.json")):
        s = summarize(json.loads(path.read_text(encoding="utf-8")), scope_rows)
        print(json.dumps(s, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--date", required=True)
    sub.add_parser("report")
    a = ap.parse_args(argv)
    return cmd_sample(a.date) if a.cmd == "sample" else cmd_report()


if __name__ == "__main__":
    sys.exit(main())
