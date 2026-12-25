"""All batch 1a checks. Exit code 0 = pass, 1 = at least one check failed.

  python3 scripts/check.py

Checks (docs/architecture.md 3.6, the parts that exist in batch 1a):
  raw-log        change log parses; every event has a valid type, an integer RecallID,
                 a fetch time; the stored sha256 matches the record; only in-scope records
  fetch-log      each run line has the required fields
  count-drop     the latest full fetch has at least 99% of the records of the previous one
                 (all years and in-scope separately)
  structure      normalized records: required fields, YYYY-MM-DD dates, cpsc.gov recall
                 links, unique RecallID, RecallDate >= 2020-01-01, sorted by RecallID
  reproducible   normalized records and the distribution report are byte-identical to a
                 fresh rebuild from the raw change log
  snapshots      snapshot manifest fields; sha256 matches if the file is in build/
  integrations   integrations/textile-quality-cases.json is valid; if it is not empty,
                 every left-hand id must exist in vocab/ (there is no vocab/ in 1a)
  sources        sources.md registers SR-01 to SR-04 with official links, and R-01
Data problems found by the report are warnings, not failures.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import normalize  # noqa: E402
import report  # noqa: E402

DROP_RATIO = 0.99
URL_RE = re.compile(r"^https://www\.cpsc\.gov/Recalls/\d{4}/\S+$")
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
INTEGRATION = C.ROOT / "integrations" / "textile-quality-cases.json"
SOURCES = C.ROOT / "sources.md"


class Result:
    def __init__(self):
        self.fails, self.warns, self.passed = [], [], []

    def fail(self, check, msg):
        self.fails.append(f"[{check}] {msg}")

    def warn(self, check, msg):
        self.warns.append(f"[{check}] {msg}")

    def ok(self, check, msg=""):
        self.passed.append(f"[{check}] {msg}".rstrip())


def check_raw_log(res):
    files = C.change_files()
    if not files:
        res.fail("raw-log", "no change log files in data/raw/changes/")
        return
    seen = set()
    n = 0
    last_ts = ""
    for path in files:
        if not re.fullmatch(r"\d{4}-\d{2}\.jsonl\.gz", path.name):
            res.fail("raw-log", f"unexpected file name {path.name}")
        try:
            rows = list(C.read_gzip_jsonl(path))
        except Exception as exc:  # noqa: BLE001
            res.fail("raw-log", f"{path.name} does not parse: {exc}")
            continue
        for line, ev in rows:
            n += 1
            where = f"{path.name}:{line}"
            if ev.get("event") not in ("added", "changed", "missing"):
                res.fail("raw-log", f"{where} bad event {ev.get('event')!r}")
                continue
            if not isinstance(ev.get("RecallID"), int):
                res.fail("raw-log", f"{where} RecallID is not an integer")
                continue
            if not TS_RE.match(ev.get("fetched_at", "")):
                res.fail("raw-log", f"{where} bad fetched_at")
            if ev.get("fetched_at", "") < last_ts:
                res.fail("raw-log", f"{where} fetched_at goes backwards (events must be in append order)")
            last_ts = max(last_ts, ev.get("fetched_at", ""))
            if not ev["fetched_at"].startswith(path.name[:7]):
                res.fail("raw-log", f"{where} fetched_at is not in the file's month")
            if ev["event"] == "missing":
                seen.discard(ev["RecallID"])
                continue
            rec = ev.get("record")
            if not isinstance(rec, dict) or rec.get("RecallID") != ev["RecallID"]:
                res.fail("raw-log", f"{where} record missing or RecallID differs")
                continue
            if C.record_hash(rec) != ev.get("sha256"):
                res.fail("raw-log", f"{where} sha256 does not match the record")
            if not C.in_scope(rec):
                res.fail("raw-log", f"{where} record is outside the scope (RecallDate before {C.SCOPE_START})")
            if ev["event"] == "added" and ev["RecallID"] in seen:
                res.fail("raw-log", f"{where} RecallID {ev['RecallID']} added twice")
            seen.add(ev["RecallID"])
    res.ok("raw-log", f"{len(files)} file(s), {n} events")


def check_fetch_log(res):
    rows = C.read_jsonl(C.FETCH_LOG)
    if not rows:
        res.fail("fetch-log", "data/raw/fetch-log.jsonl is empty")
        return rows
    need = {"fetched_at", "mode", "segments", "total_records", "in_scope_records", "added", "changed", "missing"}
    for i, row in enumerate(rows, 1):
        miss = need - set(row)
        if miss:
            res.fail("fetch-log", f"line {i} lacks {sorted(miss)}")
    res.ok("fetch-log", f"{len(rows)} run(s)")
    return rows


def check_count_drop(res, rows):
    full = [r for r in rows if r.get("mode") == "full"]
    if len(full) < 2:
        res.ok("count-drop", f"only {len(full)} full fetch so far; nothing to compare")
        return
    prev, last = full[-2], full[-1]
    for key in ("total_records", "in_scope_records"):
        if last[key] < DROP_RATIO * prev[key]:
            res.fail("count-drop", f"{key}: {last[key]} now vs {prev[key]} before (below {DROP_RATIO:.0%})")
    res.ok("count-drop", f"{prev['total_records']} -> {last['total_records']} records")


def check_structure(res, rows):
    ids = set()
    prev = -1
    for r in rows:
        rid = r.get("recall_id")
        tag = f"RecallID {rid}"
        for key in ("recall_id", "recall_number", "recall_date", "title", "url"):
            if r.get(key) in (None, ""):
                res.fail("structure", f"{tag}: {key} is empty")
        if rid in ids:
            res.fail("structure", f"{tag}: duplicate RecallID")
        ids.add(rid)
        if isinstance(rid, int):
            if rid <= prev:
                res.fail("structure", f"{tag}: not sorted by RecallID")
            prev = rid
        for key in ("recall_date", "last_publish_date"):
            if r.get(key) is not None and not DAY_RE.match(r[key]):
                res.fail("structure", f"{tag}: {key} is not YYYY-MM-DD")
        if r.get("recall_date") and r["recall_date"] < C.SCOPE_START:
            res.fail("structure", f"{tag}: RecallDate {r['recall_date']} is before {C.SCOPE_START}")
        if r.get("url") and not URL_RE.match(r["url"]):
            res.fail("structure", f"{tag}: link is not a cpsc.gov recall notice: {r['url']}")
    res.ok("structure", f"{len(rows)} normalized records")


def check_reproducible(res):
    rebuilt = "".join(C.canonical(r) + "\n" for r in normalize.build())
    current = C.RECALLS.read_text(encoding="utf-8") if C.RECALLS.exists() else ""
    if rebuilt != current:
        res.fail("reproducible", "data/recalls/recalls.jsonl differs from a rebuild (run scripts/normalize.py)")
    else:
        res.ok("reproducible", "normalized records")
    text, data = report.build_report()
    md = report.OUT_MD.read_text(encoding="utf-8") if report.OUT_MD.exists() else ""
    js = report.OUT_JSON.read_text(encoding="utf-8") if report.OUT_JSON.exists() else ""
    if text != md or json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n" != js:
        res.fail("reproducible", "reports/distribution-1a.* differ from a rebuild (run scripts/report.py)")
    else:
        res.ok("reproducible", "distribution report")
    for kind, count in data.get("data_issue_counts", {}).items():
        res.warn("data-issues", f"{kind}: {count}")


def check_snapshots(res):
    if not C.SNAPSHOTS.exists():
        res.fail("snapshots", "data/raw/snapshots.json is missing")
        return
    man = json.loads(C.SNAPSHOTS.read_text(encoding="utf-8"))
    months = set()
    for s in man.get("snapshots", []):
        for key in ("month", "file", "fetched_at", "records", "bytes", "sha256", "release_tag", "uploaded"):
            if key not in s:
                res.fail("snapshots", f"{s.get('file')}: lacks {key}")
        if s.get("month") in months:
            res.fail("snapshots", f"two snapshots for {s.get('month')}")
        months.add(s.get("month"))
        local = C.BUILD / "snapshots" / s.get("file", "")
        if local.is_file() and C.file_sha256(local) != s.get("sha256"):
            res.fail("snapshots", f"{s['file']}: sha256 differs from the manifest")
        if not s.get("uploaded"):
            res.warn("snapshots", f"{s.get('file')} is not uploaded to Release {s.get('release_tag')} yet")
    res.ok("snapshots", f"{len(months)} monthly snapshot(s) in the manifest")


def vocab_ids():
    ids = set()
    vocab = C.ROOT / "vocab"
    if vocab.is_dir():
        for path in vocab.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            for entry in data.get("entries", []):
                ids.add(entry.get("id"))
    return ids


def check_integrations(res):
    try:
        data = json.loads(INTEGRATION.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        res.fail("integrations", f"{INTEGRATION.name} missing or not JSON: {exc}")
        return
    maps = data.get("mappings")
    if not isinstance(maps, list):
        res.fail("integrations", "'mappings' must be a list")
        return
    known = vocab_ids()
    for m in maps:
        left = m.get("cpsc_cases_id") if isinstance(m, dict) else None
        if left not in known:
            res.fail("integrations", f"left-hand id {left!r} is not in vocab/")
    res.ok("integrations", f"{len(maps)} mapping(s); external ids are not checked")


def check_sources(res):
    if not SOURCES.exists():
        res.fail("sources", "sources.md is missing")
        return
    text = SOURCES.read_text(encoding="utf-8")
    for sid in ("SR-01", "SR-02", "SR-03", "SR-04"):
        row = next((ln for ln in text.splitlines() if ln.startswith(f"| {sid} ")), None)
        if row is None:
            res.fail("sources", f"{sid} is not registered")
        elif "https://" not in row:
            res.fail("sources", f"{sid} has no official https link")
    if not any(ln.startswith("| R-01 ") for ln in text.splitlines()):
        res.fail("sources", "R-01 is not registered")
    res.ok("sources", "SR-01 to SR-04 and R-01")


def main():
    res = Result()
    check_raw_log(res)
    rows = check_fetch_log(res)
    check_count_drop(res, rows)
    check_structure(res, C.read_jsonl(C.RECALLS))
    check_reproducible(res)
    check_snapshots(res)
    check_integrations(res)
    check_sources(res)
    for line in res.passed:
        print("PASS", line)
    for line in res.warns:
        print("WARN", line)
    for line in res.fails:
        print("FAIL", line)
    print(f"\n{len(res.passed)} passed, {len(res.warns)} warnings, {len(res.fails)} failed")
    return 1 if res.fails else 0


if __name__ == "__main__":
    sys.exit(main())
