"""Official-text source register for the regulation ids (D-23, D-24).

Besides eCFR (16 CFR parts, EC-xxxx rows) it holds the one statute the dashboard labels, 15 U.S.C. 1278a, from the
Office of the Law Revision Counsel (uscode.house.gov, US-xxxx rows), and Federal Register notices that bear on a
limit (FR-xxxx-xxxxx rows, read from the federalregister.gov API).

sources/ecfr.json lists, for every eCFR source row (EC-xxxx in sources.md): the human-readable ecfr.gov link, the
API address the text was fetched from (eCFR versioner, point-in-time XML), the eCFR "up to date as of" date, the
latest amendment date of that part on or before it, the SHA-256 of the fetched XML and verbatim quotes.

  python3 scripts/ecfr.py verify [--cache DIR]   # network: refetch every part, compare SHA-256, find every quote
                                                 # in the fetched text (whitespace collapsed). Run by hand.
Offline (used by scripts/check.py): problems() checks the register against sources.md and vocab/regulations.json.
The fetched XML is not committed; it is public, and verify refetches it from the recorded API address.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

REGISTER = C.ROOT / "sources" / "ecfr.json"
SOURCES = C.ROOT / "sources.md"
HUMAN_URL = re.compile(r"^https://www\.ecfr\.gov/current/title-16/chapter-II/subchapter-[A-Z]/part-\d{4}(/section-\d{4}\.\d+)?$")
API_URL = re.compile(r"^https://www\.ecfr\.gov/api/versioner/v1/full/(\d{4}-\d{2}-\d{2})/title-16\.xml\?part=(\d{4})(&section=\d{4}\.\d+)?$")
EC_ID = re.compile(r"^EC-\d{4}$")
US_ID = re.compile(r"^US-\d+[a-z]*$")
US_URL = re.compile(r"^https://uscode\.house\.gov/us/usc/t\d+/s\d+[a-z]*/$")
FR_ID = re.compile(r"^FR-\d{4}-\d{5}$")
FR_API = re.compile(r"^https://www\.federalregister\.gov/api/v1/documents/(\d{4}-\d{5})\.json\?\S+$")
FR_URL = re.compile(r"^https://www\.federalregister\.gov/documents/\d{4}/\d{2}/\d{2}/(\d{4}-\d{5})/\S+$")
SHA = re.compile(r"^[0-9a-f]{64}$")


def load():
    return json.loads(REGISTER.read_text(encoding="utf-8"))


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def xml_text(raw: bytes) -> str:
    return norm("".join(ET.fromstring(raw).itertext()))


def source_rows():
    out = {}
    for ln in SOURCES.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| (\S+) \|", ln)
        if m:
            out[m.group(1)] = ln
    return out


def html_text(raw: bytes) -> str:
    import html
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw.decode("utf-8"), flags=re.S)
    return norm(html.unescape(re.sub(r"<[^>]+>", " ", s)))


def fr_text(raw: bytes) -> str:
    d = json.loads(raw)
    return norm(" ".join(str(d.get(k) or "") for k in ("title", "abstract", "citation", "publication_date")))


def other_problems(reg, rows):
    """US Code and Federal Register rows: link, fetch record, hash, quotes in the sources.md row."""
    bad = []
    seen = set()
    for kind, idre, grade in (("usc", US_ID, "A-法规"), ("fr", FR_ID, "A-公告")):
        for e in reg.get(kind, []):
            eid = e.get("id", "")
            if eid in seen:
                bad.append(f"{eid}: duplicate id")
            seen.add(eid)
            if not idre.match(eid):
                bad.append(f"{eid}: bad id for a {kind} row")
            if kind == "usc":
                if not US_URL.match(e.get("url", "")):
                    bad.append(f"{eid}: url is not a uscode.house.gov section page")
                if not e.get("current_through"):
                    bad.append(f"{eid}: no 'current through' statement")
                fetched = e.get("url", "")
            else:
                m, u = FR_API.match(e.get("api_url", "")), FR_URL.match(e.get("url", ""))
                if not m or not u or m.group(1) != u.group(1) or f"FR-{m.group(1)}" != eid:
                    bad.append(f"{eid}: url / api_url are not the federalregister.gov pages of this document")
                fetched = e.get("api_url", "")
            if not SHA.match(e.get("sha256", "")):
                bad.append(f"{eid}: no SHA-256 of the fetched text")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e.get("fetched_on", "")):
                bad.append(f"{eid}: fetched_on missing")
            if not e.get("quotes"):
                bad.append(f"{eid}: no quote")
            row = rows.get(eid)
            if row is None:
                bad.append(f"{eid}: not registered in sources.md")
                continue
            for need, what in ((e.get("url", ""), "link"), (fetched, "fetch address"), (e.get("sha256", "")[:12], "SHA-256")):
                if need not in row:
                    bad.append(f"{eid}: sources.md row lacks the {what}")
            if f"| {grade} |" not in row:
                bad.append(f"{eid}: sources.md grade must be {grade}")
            for q in e.get("quotes", []):
                if q["text"] not in row:
                    bad.append(f"{eid}: quote {q['where']} not in the sources.md row word for word")
    for sid in rows:
        if (sid.startswith("US-") or sid.startswith("FR-")) and sid not in seen:
            bad.append(f"{sid}: in sources.md but not in sources/ecfr.json")
    return bad, {e["id"] for e in reg.get("usc", [])}


def problems(reg, rows, regulations):
    """Empty list = pass. `rows`: {source id: sources.md line}; `regulations`: vocab/regulations.json entries by id.
    Returns (failures, warnings)."""
    bad, warn = [], []
    entries = {e["id"]: e for e in reg.get("entries", [])}
    if len(entries) != len(reg.get("entries", [])):
        bad.append("duplicate EC id in sources/ecfr.json")
    for eid, e in entries.items():
        if not EC_ID.match(eid):
            bad.append(f"{eid}: id must look like EC-1234")
        m = API_URL.match(e.get("api_url", ""))
        if not m:
            bad.append(f"{eid}: api_url is not an eCFR versioner full-text address")
        elif m.group(2) != e.get("part") or m.group(1) != e.get("as_of"):
            bad.append(f"{eid}: api_url part/date differ from part {e.get('part')} / as_of {e.get('as_of')}")
        if not HUMAN_URL.match(e.get("url", "")) or f"part-{e.get('part')}" not in e.get("url", ""):
            bad.append(f"{eid}: url is not the ecfr.gov page of part {e.get('part')}")
        if not SHA.match(e.get("sha256", "")):
            bad.append(f"{eid}: no SHA-256 of the fetched text")
        for k in ("as_of", "latest_amended_on", "fetched_on"):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e.get(k, "")):
                bad.append(f"{eid}: {k} missing or not YYYY-MM-DD")
        if e.get("latest_amended_on", "") > e.get("as_of", ""):
            bad.append(f"{eid}: latest_amended_on is after as_of")
        if not e.get("quotes"):
            bad.append(f"{eid}: no quote")
        row = rows.get(eid)
        if row is None:
            bad.append(f"{eid}: not registered in sources.md")
            continue
        if e.get("url", "") not in row:
            bad.append(f"{eid}: sources.md row lacks the ecfr.gov link")
        if e.get("api_url", "") not in row:
            bad.append(f"{eid}: sources.md row lacks the API address it was fetched from")
        if e.get("sha256", "")[:12] not in row:
            bad.append(f"{eid}: sources.md row lacks the SHA-256")
        if "| A-法规 |" not in row:
            bad.append(f"{eid}: sources.md grade must be A-法规")
        for q in e.get("quotes", []):
            if q["text"] not in row:
                bad.append(f"{eid}: quote {q['where']} not in the sources.md row word for word")
    for sid in rows:
        if sid.startswith("EC-") and sid not in entries:
            bad.append(f"{sid}: in sources.md but not in sources/ecfr.json")
    obad, usc_ids = other_problems(reg, rows)
    bad += obad
    pending = reg.get("pending", {})
    for rid, e in regulations.items():
        if e.get("source") is None:  # "none", "industry-standard", "federal-flammability-unspecified": no single rule
            if e.get("ecfr") or e.get("usc"):
                bad.append(f"regulation {rid}: has official-text sources but no source")
            continue
        for x in e.get("usc") or []:
            if x not in usc_ids:
                bad.append(f"regulation {rid}: {x} is not in sources/ecfr.json usc")
        if e.get("usc") and not e.get("ecfr"):
            if rid in pending:
                bad.append(f"regulation {rid}: listed as pending but has a US Code source")
            continue
        ec = e.get("ecfr") or []
        if not ec:
            if rid in pending:
                warn.append(f"regulation {rid}: official text not verified yet - {pending[rid]['why']}")
            else:
                bad.append(f"regulation {rid}: no eCFR-verified source (vocab ecfr field), and not listed as pending")
            continue
        if rid in pending:
            bad.append(f"regulation {rid}: listed as pending but has eCFR sources")
        for x in ec:
            if x not in entries:
                bad.append(f"regulation {rid}: {x} is not in sources/ecfr.json")
        parts = re.findall(r"(?<!\d)(1\d{3})(?!\d)", rid)
        for p in parts:
            if not any(entries.get(x, {}).get("part") == p for x in ec):
                bad.append(f"regulation {rid}: part {p} has no eCFR source of its own")
    for rid in pending:
        if rid not in regulations:
            bad.append(f"pending {rid}: not a regulation id")
    return bad, warn


def fetch(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip", "User-Agent": "cpsc-cases-check"})
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw
        except Exception as exc:  # noqa: BLE001  (eCFR answers 503 "queue full" under load)
            last = exc
            time.sleep(6 * (i + 1))
    raise RuntimeError(f"{url}: {last}")


def verify(cache=None):
    reg = load()
    out = []
    todo = [(e, e["api_url"], xml_text) for e in reg["entries"]]
    todo += [(e, e["url"], html_text) for e in reg.get("usc", [])]
    todo += [(e, e["api_url"], fr_text) for e in reg.get("fr", [])]
    for e, url, totext in todo:
        raw = fetch(url)
        if cache:
            Path(cache).mkdir(parents=True, exist_ok=True)
            (Path(cache) / f"{e['id']}.xml").write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        text = totext(raw)
        miss = [q["where"] for q in e["quotes"] if norm(q["text"]) not in text]
        same = sha == e["sha256"]
        out.append((e["id"], same, miss))
        print(f"{e['id']}: sha256 {'same' if same else 'CHANGED ' + sha}; quotes {'all found' if not miss else 'MISSING ' + ', '.join(miss)}")
        time.sleep(2)
    return 0 if all(not m for _, _, m in out) else 1


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["verify"])
    ap.add_argument("--cache")
    a = ap.parse_args(argv)
    return verify(a.cache)


if __name__ == "__main__":
    sys.exit(main())
