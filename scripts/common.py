"""Shared helpers for the cpsc-cases data layer (batch 1a).

Standard library only. Paths are relative to the repository root.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
CHANGES = RAW / "changes"
FETCH_LOG = RAW / "fetch-log.jsonl"
SNAPSHOTS = RAW / "snapshots.json"
RECALLS = DATA / "recalls" / "recalls.jsonl"
REPORTS = ROOT / "reports"
BUILD = ROOT / "build"  # not committed (see .gitignore)

API = "https://www.saferproducts.gov/RestWebServices/Recall"
# Scope of the git change log and of the normalized records (decision D-01).
SCOPE_START = "2020-01-01"
# First year the API returns (observed: recall 73003, 1973-06-08).
FIRST_YEAR = 1973

DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(T\d{2}:\d{2}:\d{2}(\.\d+)?)?$")


def canonical(obj) -> str:
    """Stable JSON text used for hashing and byte-identical output."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def record_hash(record: dict) -> str:
    return sha256_text(canonical(record))


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def api_date(value) -> str | None:
    """Return YYYY-MM-DD for an API date string, or None if it does not parse."""
    if not isinstance(value, str):
        return None
    m = DATE_RE.match(value.strip())
    if not m:
        return None
    try:
        date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"


def write_gzip_jsonl(path: Path, rows) -> None:
    """Write rows as gzip JSONL with mtime=0 so identical content gives identical bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0, compresslevel=9) as gz:
        for row in rows:
            gz.write((canonical(row) + "\n").encode("utf-8"))
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(buf.getvalue())
    os.replace(tmp, path)


def read_gzip_jsonl(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if line:
                yield n, json.loads(line)


def read_jsonl(path: Path):
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def write_jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(canonical(row) + "\n")
    os.replace(tmp, path)


def change_files() -> list[Path]:
    return sorted(CHANGES.glob("*.jsonl.gz"))


def replay_changes(files=None) -> dict[int, dict]:
    """Rebuild the current raw state from the change log.

    Returns {RecallID: {"record", "sha256", "first_seen", "last_changed"}}.
    A "missing" event removes the record from the current state; it stays
    in the log for audit.
    """
    state: dict[int, dict] = {}
    # Month files sort by name; inside a file, events are in the order they were
    # appended. That order is the history (two runs can share a fetch second).
    events = (ev for path in (files if files is not None else change_files()) for _, ev in read_gzip_jsonl(path))
    for ev in events:
        rid = ev["RecallID"]
        if ev["event"] in ("added", "changed"):
            prev = state.get(rid)
            state[rid] = {
                "record": ev["record"],
                "sha256": ev["sha256"],
                "first_seen": prev["first_seen"] if prev else ev["fetched_at"],
                "last_changed": ev["fetched_at"],
            }
        elif ev["event"] == "missing":
            state.pop(rid, None)
    return state


def in_scope(record: dict) -> bool:
    d = api_date(record.get("RecallDate"))
    return d is not None and d >= SCOPE_START
