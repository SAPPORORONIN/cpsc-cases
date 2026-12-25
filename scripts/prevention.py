"""Mechanism -> prevention stage map (docs/architecture.md 3.4, 3.7 item 5). Inference, not recall text.

The map is qualitative: each stage lists the mechanisms that relate to it and, for each, the recall count and
a link to the recall list. No percentages, no "how many would be stopped".
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

MAP = C.ROOT / "rules" / "prevention_map.json"


def load():
    return json.loads(MAP.read_text(encoding="utf-8"))


def problems(d, vocab):
    """Empty list = pass: every live mechanism has exactly one entry with >= 1 known stage, each with a reason;
    no percentages; the map is marked inferred."""
    bad = []
    if d.get("inferred") is not True:
        bad.append("prevention map must be marked inferred: true")
    stages = set(vocab["prevention_stages"])
    mechs = {i for i, e in vocab["mechanisms"].items() if e["level"] == "mechanism" and e.get("status") != "deprecated"}
    seen = []
    for m in d["map"]:
        mid = m["mechanism"]
        seen.append(mid)
        if mid not in vocab["mechanisms"]:
            bad.append(f"{mid}: not a mechanism in vocab")
        sts = m.get("stages", [])
        if not sts:
            bad.append(f"{mid}: no stage")
        ids = [x.get("stage") for x in sts]
        if len(set(ids)) != len(ids):
            bad.append(f"{mid}: duplicate stage")
        for x in sts:
            if x.get("stage") not in stages:
                bad.append(f"{mid}: unknown stage {x.get('stage')}")
            if not x.get("why"):
                bad.append(f"{mid}: stage {x.get('stage')} has no reason")
            if re.search(r"[%％]", x.get("why", "")):
                bad.append(f"{mid}: reason contains a percentage")
    dup = sorted({x for x in seen if seen.count(x) > 1})
    if dup:
        bad.append(f"duplicate entries {dup}")
    missing = sorted(mechs - set(seen))
    if missing:
        bad.append(f"mechanisms without a prevention stage: {missing}")
    return bad


def by_stage(d, vocab):
    """{stage id: [(mechanism id, reason), ...]}"""
    out = {s: [] for s in vocab["prevention_stages"]}
    for m in d["map"]:
        for x in m["stages"]:
            out[x["stage"]].append((m["mechanism"], x["why"]))
    return out


def stages_of(d):
    return {m["mechanism"]: m for m in d["map"]}


SUFFIX_RE = re.compile(r"[,\s]+(inc|llc|l\.l\.c|co|corp|corporation|company|ltd|limited|us|usa)\.?$", re.I)


def company_names(rows):
    """Company names from the recall records, for the rule that inference text never names a company.
    Each record's company string is cut at its first comma ("K-Apparel, of Buena Park, Calif." -> "K-Apparel");
    a version without a legal suffix is added when it is at least 4 characters long."""
    out = set()
    for r in rows:
        for c in r.get("companies", []):
            name = c.split(",")[0].strip()
            if len(name) >= 3:
                out.add(name)
            core = name
            while True:
                new = SUFFIX_RE.sub("", core).strip()
                if new == core:
                    break
                core = new
            if len(core) >= 4:
                out.add(core)
    return sorted(out)


def names_in(text, names):
    """Company names found in text (case-insensitive, whole word)."""
    hits = []
    for n in names:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])", text, re.I):
            hits.append(n)
    return hits


def visible_text(page_html):
    import html as _h
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", page_html, flags=re.S | re.I)
    return _h.unescape(re.sub(r"<[^>]+>", " ", t))


LATIN_ALLOWED = {"CFR", "ASTM", "CPSC", "ANSI", "UL"}


def latin_words(text):
    """Latin-script words of 3+ letters other than standard abbreviations. The inference areas are written in
    Chinese and name no company or brand (D-22), so any such word is suspect (a brand such as a product line name
    is not in the companies field and would slip past the company-name check)."""
    return sorted({w for w in re.findall(r"[A-Za-z][A-Za-z&'’.-]{2,}", text) if w.strip(".-") not in LATIN_ALLOWED})
