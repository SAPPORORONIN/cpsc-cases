"""All checks (batch 1a + 1b). Exit code 0 = pass, 1 = at least one check failed.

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
  integrations   integrations/us-reg-monitor.json is the only file in integrations/ (D-25), names
                 its target repository, and is valid; if it is not empty, every left-hand id
                 must exist in vocab/ (there is no vocab/ in 1a). The other repository is never read
  sources        sources.md registers SR-01 to SR-04 with official links, and R-01
Batch 1b adds (docs/architecture.md 3.6, section 4):
  decisions      docs/decisions.md is the only decision log: D-xx and R-xx numbers unique and contiguous;
                 architecture.md section 8 holds no copy and names the current range (R-02)
  vocab          vocabulary files parse; ids unique; every published id still exists (deprecated ids keep
                 replaced_by pointing to a live id)
  references     every category, mechanism, hazard and regulation id used in scope/classified is in vocab/;
                 every regulation's source id is registered in sources.md with an https link
  rules          filter and classification rules parse; override entries are unique and carry reason + quote
  gold           the gold set is reproduced exactly (scripts/gold.py)
  counting       the section 4 relations hold (category sums = total; any-label views >= total; Units)
  audit          every missed-recall audit item is judged; the random-layer estimate is under the limit
  snapshots      every manifest entry has uploaded=true (D-14; the Release hash itself is checked by
                 scripts/snapshot_release.py verify, which needs the network)
Batch 2 adds (docs/architecture.md 3.6, 3.7 items 3 and 5):
  prevention     rules/prevention_map.json: marked inferred; every live mechanism maps to >= 1 known stage
                 with a reason; no percentages
  events         rules/events.json: every event has a registered https source whose sources.md row holds the
                 event's quote word for word; known rows and families
  trends         trend series recomputed: category years = subset size; rolling = sum of its three years;
                 mandatory + defect = all
  pages          the built prevention page says "推断", has no percentage and names no company from the records
  regulation-basis  every regulation label quotes text that cites a rule (standard, ban, regulation, requirement,
                 law, Act, violate, mandatory, substantial product hazard), never a bare substance keyword (D-22)
D-23 adds:
  ecfr           every regulation id with a source has official-text source rows: eCFR (vocab ecfr field -> EC-xxxx)
                 or, for a statute, the US Code (vocab usc field -> US-xxxx; D-24); each in sources.md and
                 sources/ecfr.json with link, fetch address, version, SHA-256 and verbatim quotes found in the row;
                 an id without one must be listed as pending (warning, with the reason)
Batch 3 adds (docs/architecture.md 3.4; D-19, D-20):
  cards          at most one card per cell; tiers per D-20; a cell meeting the threshold (>= 5 recalls, or a death or
                 injury reported) without a card, or a card whose cell fell below it, is a WARNING (daily data
                 updates can cross the threshold; cards are written in a batch); every fact item quotes a registered cpsc.gov or
                 ecfr.gov source word for word and adds no number the source row lacks; notes carry no numbers
  card-facts     every generated card number (count, years, rolling, mechanisms, subcategories, death and injury
                 lists, typical recalls) is recounted straight from the records; listed recalls link to cpsc.gov
  card-pages     each built card has the fact area before the inference area; the inference area says 推断,
                 opens with the fixed sentence, has no percentage and names no company from the records
Data problems found by the report are warnings, not failures.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import audit  # noqa: E402
import classify  # noqa: E402
import gold  # noqa: E402
import normalize  # noqa: E402
import report  # noqa: E402
import scope  # noqa: E402
import stats  # noqa: E402
import prevention  # noqa: E402
import trends  # noqa: E402
import cards  # noqa: E402
import ecfr  # noqa: E402

DROP_RATIO = 0.99
URL_RE = re.compile(r"^https://www\.cpsc\.gov/Recalls/\d{4}/\S+$")
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
INTEGRATION = C.ROOT / "integrations" / "us-reg-monitor.json"
INTEGRATION_TARGET = "SAPPORORONIN/us-reg-monitor"  # D-25 (replaces the D-09 target)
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
            res.fail("snapshots", f"{s.get('file')} is not uploaded to Release {s.get('release_tag')} (D-14)")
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
    others = sorted(p.name for p in INTEGRATION.parent.iterdir() if p.name != INTEGRATION.name) \
        if INTEGRATION.parent.is_dir() else []
    if others:
        res.fail("integrations", f"integrations/ may only hold {INTEGRATION.name} (D-25); also found {others}")
    try:
        data = json.loads(INTEGRATION.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        res.fail("integrations", f"{INTEGRATION.name} missing or not JSON: {exc}")
        return
    if data.get("target") != INTEGRATION_TARGET:
        res.fail("integrations", f"{INTEGRATION.name}: 'target' must be {INTEGRATION_TARGET!r} (D-25)")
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
    for sid in ("SR-01", "SR-02", "SR-03", "SR-04", "SR-05", "SR-06", "SR-07", "SR-08", "SR-09", "SR-10", "SR-11", "SR-12",
                "SR-13", "SR-14", "SR-15", "SR-16"):
        row = next((ln for ln in text.splitlines() if ln.startswith(f"| {sid} ")), None)
        if row is None:
            res.fail("sources", f"{sid} is not registered")
        elif "https://" not in row:
            res.fail("sources", f"{sid} has no official https link")
    for rid in ("R-01", "R-02"):
        if not any(ln.startswith(f"| {rid} ") for ln in text.splitlines()):
            res.fail("sources", f"{rid} is not registered")
    res.ok("sources", "SR-01 to SR-16, R-01, R-02")


DECISIONS = C.ROOT / "docs" / "decisions.md"
ARCH = C.ROOT / "docs" / "architecture.md"
ROW_ID = re.compile(r"^\| ([DR])-(\d{2}) \|")


def decision_numbers(text):
    out = {"D": [], "R": []}
    for ln in text.splitlines():
        m = ROW_ID.match(ln)
        if m:
            out[m.group(1)].append(int(m.group(2)))
    return out


def numbering_problems(nums):
    bad = []
    for kind, seq in nums.items():
        if not seq:
            bad.append(f"no {kind}-xx entries")
            continue
        dup = sorted({n for n in seq if seq.count(n) > 1})
        if dup:
            bad.append(f"{kind} numbers repeated: {', '.join(f'{kind}-{n:02d}' for n in dup)}")
        missing = sorted(set(range(1, max(seq) + 1)) - set(seq))
        if missing:
            bad.append(f"{kind} numbers missing: {', '.join(f'{kind}-{n:02d}' for n in missing)}")
    return bad


def check_decisions(res):
    nums = decision_numbers(DECISIONS.read_text(encoding="utf-8"))
    for p in numbering_problems(nums):
        res.fail("decisions", p)
    arch = ARCH.read_text(encoding="utf-8")
    sec8 = arch[arch.find("## 8."):] if "## 8." in arch else ""
    if decision_numbers(sec8)["D"] or decision_numbers(sec8)["R"]:
        res.fail("decisions", "architecture.md section 8 still holds a copy of the decision table (R-02: link only)")
    if nums["D"] and f"D-{max(nums['D']):02d}" not in sec8:
        res.fail("decisions", f"architecture.md section 8 does not name the current range up to D-{max(nums['D']):02d}")
    if nums["R"] and f"R-{max(nums['R']):02d}" not in sec8:
        res.fail("decisions", f"architecture.md section 8 does not name the current range up to R-{max(nums['R']):02d}")
    res.ok("decisions", f"D-01..D-{max(nums['D'] or [0]):02d}, R-01..R-{max(nums['R'] or [0]):02d}")


def check_vocab(res):
    vocab = {}
    for path in sorted((C.ROOT / "vocab").glob("*.json")):
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
        except Exception as exc:  # noqa: BLE001
            res.fail("vocab", f"{path.name}: {exc}")
            continue
        ids = [e.get("id") for e in entries]
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            res.fail("vocab", f"{path.name}: duplicate ids {dup}")
        vocab[path.stem] = {e["id"]: e for e in entries}
    pub = json.loads((C.ROOT / "vocab" / "published" / "ids.json").read_text(encoding="utf-8"))["published"]
    for name, ids in pub.items():
        live = vocab.get(name, {})
        for i in ids:
            if i not in live:
                res.fail("vocab", f"{name}: published id {i!r} was deleted or renamed (mark it deprecated instead)")
            elif live[i].get("status") == "deprecated" and live[i].get("replaced_by") not in live:
                res.fail("vocab", f"{name}: deprecated id {i!r} must point to a live replaced_by id")
    res.ok("vocab", f"{sum(len(v) for v in vocab.values())} ids in {len(vocab)} files; published ids intact")
    return vocab


def check_rules(res):
    for path in ("rules/filter.json", "rules/classify.json"):
        try:
            d = json.loads((C.ROOT / path).read_text(encoding="utf-8"))
            for key in ("include", "exclude", "mechanisms", "hazards", "regulations"):
                for r in d.get(key, []):
                    re.compile(r["re"])
        except Exception as exc:  # noqa: BLE001
            res.fail("rules", f"{path}: {exc}")
    for path in ("rules/overrides.json", "rules/classify_overrides.json"):
        d = json.loads((C.ROOT / path).read_text(encoding="utf-8"))["overrides"]
        nums = [o["recall_number"] for o in d]
        ids = [o["id"] for o in d]
        if len(set(nums)) != len(nums) or len(set(ids)) != len(ids):
            res.fail("rules", f"{path}: duplicate recall number or id")
        for o in d:
            if not o.get("reason"):
                res.fail("rules", f"{path} {o['id']}: no reason")
            if path.endswith("/overrides.json") and not o.get("evidence"):
                res.fail("rules", f"{path} {o['id']}: no quoted evidence")
            for items in o.get("add", {}).values():
                for it in items:
                    if not it.get("quote"):
                        res.fail("rules", f"{path} {o['id']}: added label {it['id']} has no quote")
    res.ok("rules", "filter, classification and both override files")


def check_references(res, vocab, scope_rows, rows):
    cats = vocab.get("categories", {})
    for s in scope_rows:
        if s["in_scope"] and (s["category"] not in cats or s["subcategory"] not in cats):
            res.fail("references", f"{s['recall_number']}: category {s['category']}/{s['subcategory']} not in vocab")
    for r in rows:
        if r["display_row"] not in cats:
            res.fail("references", f"{r['recall_number']}: display row {r['display_row']} not in vocab")
        for m in r["mechanisms"]:
            if m["id"] != "unclassified" and m["id"] not in vocab["mechanisms"]:
                res.fail("references", f"{r['recall_number']}: mechanism {m['id']} not in vocab")
        for h in r["hazards"]:
            if h["id"] not in vocab["hazards"]:
                res.fail("references", f"{r['recall_number']}: hazard {h['id']} not in vocab")
        for x in r["regulations"]:
            if x["id"] not in vocab["regulations"]:
                res.fail("references", f"{r['recall_number']}: regulation {x['id']} not in vocab")
        for m in r["mechanisms"] + r["hazards"] + r["regulations"]:
            if m["id"] not in ("unclassified", "none") and not m.get("quote"):
                res.fail("references", f"{r['recall_number']}: label {m['id']} has no quoted official text")
    text = SOURCES.read_text(encoding="utf-8")
    for rid, e in vocab["regulations"].items():
        src = e.get("source")
        if src is None:
            continue
        row = next((ln for ln in text.splitlines() if ln.startswith(f"| {src} ")), None)
        if row is None or "https://" not in row:
            res.fail("references", f"regulation {rid}: source {src} is not registered with an https link")
    res.ok("references", "all ids in vocab/; every label quotes the official text; regulation sources registered")


def check_reproducible_1b(res, scope_rows, rows):
    for path, built in ((scope.OUT, scope_rows), (classify.OUT, rows)):
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        if current != "".join(C.canonical(r) + "\n" for r in built):
            res.fail("reproducible", f"{path.relative_to(C.ROOT)} differs from a rebuild (run scripts/scope.py and scripts/classify.py)")
    res.ok("reproducible", "scope and classification")


def check_gold(res, scope_rows, rows):
    diffs = gold.compare(scope_rows=scope_rows, classified=rows)
    for n, d in diffs:
        res.fail("gold", f"{n}: {d}")
    if not diffs:
        res.ok("gold", f"{len(C.read_jsonl(gold.GOLD))} records reproduced")


def check_counting(res, rows, vocab):
    st = stats.compute(rows, vocab)
    for b in stats.check_counting(st, rows):
        res.fail("counting", b)
    res.ok("counting", f"total {st['total']} = categories {sum(st['by_category'].values())}")
    return st


def check_audit(res):
    files = sorted(audit.AUDIT_DIR.glob("*.json"))
    if not files:
        res.fail("audit", "no missed-recall audit in audit/")
        return
    scope_rows = C.read_jsonl(scope.OUT)
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        for b in audit.consistency(data, scope_rows):
            res.fail("audit", f"{path.name}: {b}")
        s = audit.summarize(data, scope_rows)
        for layer in ("random", "risk"):
            if s[layer]["judged"] != s[layer]["n"]:
                res.fail("audit", f"{path.name}: {s[layer]['n'] - s[layer]['judged']} {layer} items not judged")
        if s["estimate"]["over_limit"]:
            res.fail("audit", f"{path.name}: miss rate {s['estimate']['rate']:.1%} is over {audit.MAX_RATE:.0%}; fix the filter rules first")
    res.ok("audit", f"{len(files)} audit file(s)")


def check_regulation_basis(res, rows):
    """D-22: every regulation label (rule or override) quotes recall text that cites a rule, not a substance or
    mechanism keyword alone."""
    n = 0
    for r in rows:
        for x in r["regulations"]:
            if x["id"] == "none":
                continue
            n += 1
            q = (x.get("quote") or "").strip("…")
            pos = (r.get("hazard_text") or "").find(q) if q else -1
            basis = (classify.sentence_at(r["hazard_text"], pos) + " " + classify.sentence_at(r["hazard_text"], pos + len(q) - 1)) if pos >= 0 else q
            if not classify.REG_WORD.search(basis):
                res.fail("regulation-basis", f"{r['recall_number']}: {x['id']} quote cites no rule: {(x.get('quote') or '')[:60]}")
    res.ok("regulation-basis", f"{n} regulation labels each quote text that cites a rule")


def check_ecfr(res, vocab):
    """D-23: every regulation id is backed by the official eCFR text (or listed as pending with the reason)."""
    try:
        reg = ecfr.load()
    except Exception as exc:  # noqa: BLE001
        res.fail("ecfr", f"sources/ecfr.json does not parse: {exc}")
        return
    bad, warn = ecfr.problems(reg, ecfr.source_rows(), vocab["regulations"])
    for b in bad:
        res.fail("ecfr", b)
    for w in warn:
        res.warn("ecfr", w)
    n = sum(1 for e in vocab["regulations"].values() if e.get("ecfr"))
    nu = sum(1 for e in vocab["regulations"].values() if e.get("usc") and not e.get("ecfr"))
    res.ok("ecfr", f"{len(reg['entries'])} eCFR rows, {len(reg.get('usc', []))} US Code, {len(reg.get('fr', []))} Federal Register; "
                   f"{n} regulation ids verified against eCFR, {nu} against the US Code, {len(warn)} pending")


def check_batch2(res, rows, vocab):
    for b in prevention.problems(prevention.load(), vocab):
        res.fail("prevention", b)
    res.ok("prevention", f"{len(prevention.load()['map'])} mechanisms mapped (inference)")
    for b in trends.event_problems(trends.load_events(), vocab):
        res.fail("events", b)
    res.ok("events", f"{len(trends.load_events())} event(s), each with a registered official source")
    fl = C.read_jsonl(C.FETCH_LOG)
    tr = trends.compute(rows, vocab, fl[-1]["fetched_at"] if fl else "")
    for b in trends.check_trends(tr, rows):
        res.fail("trends", b)
    res.ok("trends", f"{len(tr)} series recomputed")
    import build_site
    pages, _ = build_site.build()
    names = prevention.company_names(rows)
    page_html = (build_site.OUT / "prevention.html").read_text(encoding="utf-8")
    text = prevention.visible_text(page_html.split("<main>", 1)[1])
    if "推断" not in text:
        res.fail("pages", "prevention page does not say 推断")
    if re.search(r"\d\s*[%％]", text):
        res.fail("pages", "prevention page shows a percentage")
    hits = prevention.names_in(text, names)
    if hits:
        res.fail("pages", f"prevention page names companies: {hits[:5]}")
    lat = prevention.latin_words(text.split("对应表：rules/prevention_map.json")[-1].split("数据：CPSC 官方召回接口")[0])
    if lat:
        res.fail("pages", f"prevention page has Latin-script words (possible brand names): {lat[:5]}")
    res.ok("pages", f"{len(pages)} pages built; prevention page marked 推断, no %, no company names")
    cs = cards.load()
    for b in cards.problems(cs, rows, vocab):
        res.fail("cards", b)
    for kind, key, n in cards.threshold_warnings(cs, rows):
        res.warn("cards", (f"cell {key[0]} x {key[1]} meets the threshold ({n} recalls) but has no card yet" if kind == "missing"
                           else f"card for {key[0]} x {key[1]} is below the threshold now ({n} recalls)"))
    res.ok("cards", f"{len(cs)} cards: {sum(c['tier'] == 'full' for c in cs)} full, {sum(c['tier'] == 'brief' for c in cs)} brief")
    for b in cards.recompute_problems(cs, rows, vocab, fl[-1]["fetched_at"] if fl else ""):
        res.fail("card-facts", b)
    res.ok("card-facts", "card numbers recounted from the records")
    for c in cs:
        path = build_site.OUT / f"card-{c['id']}.html"
        if not path.exists():
            res.fail("card-pages", f"{c['id']}: page not built")
            continue
        main = path.read_text(encoding="utf-8").split("<main>", 1)[1]
        fi, ii = main.find('<div class="fact">'), main.find('<div class="infer">')
        if fi < 0 or ii < 0 or fi > ii:
            res.fail("card-pages", f"{c['id']}: fact area must come before a separate inference area")
            continue
        infer = prevention.visible_text(main[ii:].split("</main>")[0])
        if "推断" not in infer or cards.INFER_LEAD not in infer:
            res.fail("card-pages", f"{c['id']}: inference area lacks 推断 or the fixed opening sentence")
        if re.search(r"\d\s*[%％]", infer):
            res.fail("card-pages", f"{c['id']}: inference area shows a percentage")
        body = infer.split("数据：CPSC 官方召回接口")[0]
        hits = prevention.names_in(body, names)
        if hits:
            res.fail("card-pages", f"{c['id']}: inference area names companies {hits[:5]}")
        lat = prevention.latin_words(body.replace("rules/prevention_map.json", ""))
        if lat:
            res.fail("card-pages", f"{c['id']}: inference area has Latin-script words (possible brand names): {lat[:5]}")
    res.ok("card-pages", f"{len(cs)} card pages: fact area first, inference area marked and free of company names")


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-layer-only", action="store_true",
                    help="run only the batch 1a data-layer checks (used by the synthetic end-to-end tests)")
    a = ap.parse_args(argv)
    res = Result()
    check_raw_log(res)
    rows = check_fetch_log(res)
    check_count_drop(res, rows)
    check_structure(res, C.read_jsonl(C.RECALLS))
    check_reproducible(res)
    check_snapshots(res)
    check_integrations(res)
    check_sources(res)
    if a.data_layer_only:
        return finish(res)
    check_decisions(res)
    vocab = check_vocab(res)
    check_rules(res)
    try:
        scope_rows = scope.build()
        rows = classify.build(scope_rows=scope_rows)
    except Exception as exc:  # noqa: BLE001  (e.g. a rule or override names an id that is not in vocab/)
        res.fail("vocab", f"rebuilding scope/classification failed: {type(exc).__name__}: {exc}")
        check_audit(res)
        return finish(res)
    check_references(res, vocab, scope_rows, rows)
    check_reproducible_1b(res, scope_rows, rows)
    check_gold(res, scope_rows, rows)
    check_counting(res, rows, vocab)
    check_audit(res)
    check_regulation_basis(res, rows)
    check_ecfr(res, vocab)
    check_batch2(res, rows, vocab)
    return finish(res)


def finish(res):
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
