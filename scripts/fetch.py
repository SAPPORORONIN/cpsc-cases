"""Fetch CPSC recalls from the official Recalls API and update the raw store.

Usage:
  python3 scripts/fetch.py --mode full          # all years, year by year
  python3 scripts/fetch.py --mode incremental   # LastPublishDate in the last N days
  python3 scripts/fetch.py --mode full --from-dir DIR   # use saved year files instead of the network

What it writes (docs/architecture.md 3.2):
  data/raw/changes/YYYY-MM.jsonl.gz  new and changed records in scope (RecallDate >= 2020-01-01),
                                     plus "missing" events after a full fetch
  data/raw/fetch-log.jsonl           one line per run (counts used by the drop check)
  data/raw/snapshots.json            manifest of monthly full snapshots
  build/snapshots/*.json.gz          the monthly full snapshot itself (not in git; goes to a Release)

Before anything is written, the response is checked: every item must be an
object with an integer RecallID, and a full fetch must not have fewer than 99%
of the records of the previous full fetch (docs/architecture.md 3.6.3). When the drop
check stops a run (exit code 3), build/drop.json keeps the counts so that the workflow's
quarantine step can open the Q1 issue; nothing else is written.
"""
from __future__ import annotations

import argparse
import json
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

USER_AGENT = "cpsc-cases-fetcher/1.0 (open-source recall dashboard)"
DROP_RATIO = 0.99  # initial threshold, docs/architecture.md 3.6.3


class FetchError(RuntimeError):
    pass


def get_json(params: dict, retries: int = 3, timeout: int = 180):
    url = C.API + "?" + urllib.parse.urlencode({"format": "json", **params})
    ctx = ssl.create_default_context()
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                body = resp.read()
            data = json.loads(body.decode("utf-8"))
            if not isinstance(data, list):
                raise FetchError(f"expected a JSON list from {url}, got {type(data).__name__}")
            return url, data
        except (OSError, ValueError, FetchError) as exc:  # URLError is an OSError
            last = exc
            time.sleep(5 * attempt)
    raise FetchError(f"failed after {retries} tries: {url}: {last}")


def year_segments(first_year: int, last_year: int):
    for y in range(first_year, last_year + 1):
        yield y, {"RecallDateStart": f"{y}-01-01", "RecallDateEnd": f"{y}-12-31"}


def fetch_full(pause: float, from_dir: Path | None, verify_unfiltered: bool = False):
    """Return (records, segments). Segments record URL and count per year."""
    this_year = datetime.now(timezone.utc).year
    records, segments = [], []
    for y, params in year_segments(C.FIRST_YEAR, this_year):
        if from_dir is not None:
            path = from_dir / f"{y}.json"
            if not path.exists():
                segments.append({"year": y, "source": str(path.name), "count": 0, "note": "file absent"})
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            url = f"file:{path.name}"
        else:
            url, data = get_json(params)
            cache = C.BUILD / "cache"
            cache.mkdir(parents=True, exist_ok=True)
            (cache / f"{y}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            time.sleep(pause)
        segments.append({"year": y, "source": url, "count": len(data)})
        records.extend(data)
    if verify_unfiltered and from_dir is None:
        # One query with no date filter. Records that no year segment
        # returned (for example an empty or odd RecallDate) are added and listed.
        url, data = get_json({}, timeout=600)
        (C.BUILD / "cache" / "unfiltered.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        got = {r.get("RecallID") for r in records if isinstance(r, dict)}
        extra = [r for r in data if isinstance(r, dict) and r.get("RecallID") not in got]
        segments.append({"year": "unfiltered-check", "source": url, "count": len(data),
                         "not_in_year_segments": sorted(r.get("RecallID") for r in extra)})
        records.extend(extra)
    return records, segments


def fetch_incremental(days: int):
    start = (datetime.now(timezone.utc).date() - timedelta(days=days)).isoformat()
    url, data = get_json({"LastPublishDateStart": start})
    return data, [{"window_start": start, "source": url, "count": len(data)}]


def validate_items(records):
    problems = []
    for i, r in enumerate(records):
        if not isinstance(r, dict):
            problems.append(f"item {i} is not an object")
        elif not isinstance(r.get("RecallID"), int):
            problems.append(f"item {i} has no integer RecallID")
    return problems


def dedupe(records):
    """Year segments can overlap at the edges; keep one copy per RecallID.

    If two copies differ, keep the later one in fetch order and report it.
    """
    seen, conflicts = {}, []
    for r in records:
        rid = r["RecallID"]
        if rid in seen and C.record_hash(seen[rid]) != C.record_hash(r):
            conflicts.append(rid)
        seen[rid] = r
    return seen, conflicts


def last_full_total():
    for row in reversed(C.read_jsonl(C.FETCH_LOG)):
        if row.get("mode") == "full":
            return row.get("total_records")
    return None


def update_store(by_id: dict, mode: str, fetched_at: str):
    """Append added/changed (and, for full fetches, missing) events. Returns counts."""
    state = C.replay_changes()
    events = []
    added = changed = missing = 0
    for rid in sorted(by_id):
        rec = by_id[rid]
        if not C.in_scope(rec):
            continue
        h = C.record_hash(rec)
        prev = state.get(rid)
        if prev is None:
            kind = "added"
            added += 1
        elif prev["sha256"] != h:
            kind = "changed"
            changed += 1
        else:
            continue
        events.append({"event": kind, "RecallID": rid, "sha256": h, "record": rec})
    if mode == "full":
        for rid in sorted(state):
            rec = by_id.get(rid)
            if rec is None or not C.in_scope(rec):
                events.append({"event": "missing", "RecallID": rid})
                missing += 1
    if events:
        month = fetched_at[:7]
        path = C.CHANGES / f"{month}.jsonl.gz"
        existing = [row for _, row in C.read_gzip_jsonl(path)] if path.exists() else []
        for seq, ev in enumerate(events):
            ev["fetched_at"] = fetched_at
            ev["seq"] = seq
        C.write_gzip_jsonl(path, existing + events)
    return added, changed, missing


def write_snapshot(records: list, fetched_at: str):
    """Write the monthly full snapshot (first full fetch of each month)."""
    manifest = json.loads(C.SNAPSHOTS.read_text(encoding="utf-8")) if C.SNAPSHOTS.exists() else {"snapshots": []}
    month = fetched_at[:7]
    if any(s["month"] == month for s in manifest["snapshots"]):
        return None
    name = f"cpsc-recalls-full-{fetched_at[:10]}.jsonl.gz"
    path = C.BUILD / "snapshots" / name
    C.write_gzip_jsonl(path, sorted(records, key=lambda r: r["RecallID"]))
    entry = {
        "month": month,
        "file": name,
        "fetched_at": fetched_at,
        "records": len(records),
        "bytes": path.stat().st_size,
        "sha256": C.file_sha256(path),
        "release_tag": f"snapshot-{month}",
        "uploaded": False,
    }
    manifest["snapshots"].append(entry)
    C.SNAPSHOTS.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["full", "incremental"], required=True)
    ap.add_argument("--days", type=int, default=14, help="incremental window in days (default 14)")
    ap.add_argument("--pause", type=float, default=2.0, help="seconds between requests (default 2)")
    ap.add_argument("--from-dir", type=Path, help="read YEAR.json files instead of calling the API")
    ap.add_argument("--verify-unfiltered", action="store_true",
                    help="full mode: also run one query with no date filter and add records the year segments missed")
    ap.add_argument("--force", action="store_true", help="write even if the drop check fails (manual use only)")
    args = ap.parse_args(argv)

    fetched_at = C.now_utc()
    if args.mode == "full":
        records, segments = fetch_full(args.pause, args.from_dir, args.verify_unfiltered)
    else:
        records, segments = fetch_incremental(args.days)

    problems = validate_items(records)
    if problems:
        print("STRUCTURE FAIL:", *problems[:20], sep="\n  ")
        return 2
    by_id, conflicts = dedupe(records)

    if args.mode == "full":
        prev = last_full_total()
        if prev and len(by_id) < DROP_RATIO * prev and not args.force:
            print(f"DROP CHECK FAIL: {len(by_id)} records now, {prev} at the last full fetch "
                  f"(below {DROP_RATIO:.0%}). Nothing written.")
            # Leave the counts for the quarantine step (condition Q1), which opens the issue.
            C.BUILD.mkdir(parents=True, exist_ok=True)
            (C.BUILD / "drop.json").write_text(json.dumps(
                {"fetched_at": fetched_at, "total_records": len(by_id), "previous_full_total": prev,
                 "drop_ratio": DROP_RATIO}) + "\n", encoding="utf-8")
            return 3

    added, changed, missing = update_store(by_id, args.mode, fetched_at)
    snap = write_snapshot(list(by_id.values()), fetched_at) if args.mode == "full" else None
    log = {
        "fetched_at": fetched_at,
        "mode": args.mode,
        "source": "network" if args.from_dir is None else "files",
        "segments": segments,
        "items_returned": len(records),
        "total_records": len(by_id),
        "in_scope_records": sum(1 for r in by_id.values() if C.in_scope(r)),
        "segment_conflicts": conflicts,
        "added": added,
        "changed": changed,
        "missing": missing,
        "snapshot": snap["file"] if snap else None,
    }
    with open(C.FETCH_LOG, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(C.canonical(log) + "\n")
    print(json.dumps({k: v for k, v in log.items() if k != "segments"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
