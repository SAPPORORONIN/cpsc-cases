"""Auto-commit quarantine (docs/architecture.md 3.6.3). Any condition triggered = do not commit, do not deploy,
open or update an issue and wait for a person.

  python3 scripts/quarantine.py --prev build/prev/classified.jsonl --out build/quarantine.json

Conditions (initial thresholds; calibrated values are shown on the method page):
  Q1 count-drop        latest full fetch has fewer than 99% of the records of the previous full fetch
  Q2 too-many-new      this run added more than 60 records dated 2020 or later (the change log only stores
                       those, D-14), or more than 10 in-scope recalls
  Q3 distribution      a category's share of in-scope recalls moved by more than 2 percentage points
  Q4 label-changed     a recall that was already published changed category or mechanism labels
                       (daily runs never change rules, so this can only come from CPSC editing the text)
  Q5 unclassified      more than 30% of the new in-scope recalls have no mechanism, and at least 2
Exit code: 0 = clear, 2 = quarantined. The result JSON lists each triggered condition and the recall numbers.

Q1 also fires from build/drop.json, which scripts/fetch.py writes when its own drop check stopped the run
(exit code 3); the workflow then runs only this step with --drop-only.

Release after a person has looked (README "隔离以后怎么放行"): run the workflow by hand with accept=Q4 (or
several, e.g. Q2,Q4). The named conditions are skipped for that one run only and listed as "accepted" in the
result; any other condition still quarantines. accept=Q1 also makes the full fetch write despite the drop.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

THRESHOLDS = {"drop_ratio": 0.99, "new_records": 60, "new_scope": 10, "share_pp": 2.0, "unclassified_ratio": 0.30, "unclassified_min": 2}
CATS = ["apparel", "textile_toy", "home_textile"]


def labels(r):
    return {"category": r["category"], "mechanisms": sorted(m["id"] for m in r["mechanisms"])}


def shares(rows):
    n = len(rows)
    return {c: (100.0 * sum(1 for r in rows if r["category"] == c) / n if n else 0.0) for c in CATS}


def drop_condition(drop):
    return {"id": "Q1", "name": "count-drop",
            "detail": f"{drop['total_records']} < {drop['drop_ratio']:.0%} of {drop['previous_full_total']} (full fetch stopped, nothing written)"}


def evaluate(prev_rows, new_rows, fetch_log, t=THRESHOLDS, accept=(), drop=None):
    out = []
    if drop:
        out.append(drop_condition(drop))
    full = [r for r in fetch_log if r.get("mode") == "full"]
    if len(full) >= 2 and full[-1]["total_records"] < t["drop_ratio"] * full[-2]["total_records"]:
        out.append({"id": "Q1", "name": "count-drop", "detail": f"{full[-1]['total_records']} < {t['drop_ratio']:.0%} of {full[-2]['total_records']}"})
    last = fetch_log[-1] if fetch_log else {}
    prev_by = {r["recall_id"]: r for r in prev_rows}
    new_scope = [r for r in new_rows if r["recall_id"] not in prev_by]
    if last.get("added", 0) > t["new_records"] or len(new_scope) > t["new_scope"]:
        out.append({"id": "Q2", "name": "too-many-new",
                    "detail": f"new records from 2020 on {last.get('added', 0)} (limit {t["new_records"]}), in scope {len(new_scope)} (limit {t['new_scope']})",
                    "recalls": [r["recall_number"] for r in new_scope]})
    if prev_rows:
        a, b = shares(prev_rows), shares(new_rows)
        moved = {c: round(b[c] - a[c], 2) for c in CATS if abs(b[c] - a[c]) > t["share_pp"]}
        if moved:
            out.append({"id": "Q3", "name": "distribution", "detail": f"share moved (percentage points): {moved}"})
    changed = [r["recall_number"] for r in new_rows if r["recall_id"] in prev_by and labels(r) != labels(prev_by[r["recall_id"]])]
    gone = [r["recall_number"] for r in prev_rows if r["recall_id"] not in {x["recall_id"] for x in new_rows}]
    if changed or gone:
        out.append({"id": "Q4", "name": "label-changed", "detail": f"{len(changed)} changed, {len(gone)} left the scope",
                    "recalls": changed + gone})
    unc = [r["recall_number"] for r in new_scope if any(m["id"] == "unclassified" for m in r["mechanisms"])]
    if new_scope and len(unc) >= t["unclassified_min"] and len(unc) / len(new_scope) > t["unclassified_ratio"]:
        out.append({"id": "Q5", "name": "unclassified", "detail": f"{len(unc)} of {len(new_scope)} new in-scope recalls unclassified", "recalls": unc})
    accepted = [c for c in out if c["id"] in set(accept)]
    out = [c for c in out if c["id"] not in set(accept)]
    return {"quarantined": bool(out), "conditions": out, "accepted": accepted,
            "new_in_scope": [r["recall_number"] for r in new_scope], "new_unclassified": unc, "thresholds": t}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prev", type=Path, default=C.BUILD / "prev" / "classified.jsonl", help="classified.jsonl as published before this run")
    ap.add_argument("--new", type=Path, default=C.DATA / "recalls" / "classified.jsonl")
    ap.add_argument("--out", type=Path, default=C.BUILD / "quarantine.json")
    ap.add_argument("--accept", default="", help="comma-separated conditions a person has checked, e.g. Q4")
    ap.add_argument("--drop-only", action="store_true", help="the fetch stopped on the drop check: report Q1 from build/drop.json")
    a = ap.parse_args(argv)
    accept = [x.strip().upper() for x in a.accept.split(",") if x.strip()]
    drop_path = C.BUILD / "drop.json"
    drop = json.loads(drop_path.read_text(encoding="utf-8")) if drop_path.exists() else None
    if a.drop_only:
        if drop is None:
            raise SystemExit("--drop-only but build/drop.json is missing")
        res = evaluate([], [], [], accept=accept, drop=drop)
    else:
        res = evaluate(C.read_jsonl(a.prev), C.read_jsonl(a.new), C.read_jsonl(C.FETCH_LOG), accept=accept)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"quarantined": res["quarantined"], "conditions": [c["id"] for c in res["conditions"]],
                      "accepted": [c["id"] for c in res["accepted"]],
                      "new_in_scope": res["new_in_scope"]}, ensure_ascii=False))
    return 2 if res["quarantined"] else 0


if __name__ == "__main__":
    sys.exit(main())
