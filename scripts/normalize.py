"""Build the normalized records (RecallDate >= 2020-01-01) from the raw change log.

Output: data/recalls/recalls.jsonl, one recall per line, sorted by RecallID.

Normalization only unifies formats; it never rewrites the official text
(docs/architecture.md 3.2):
  - dates -> YYYY-MM-DD (the API returns YYYY-MM-DDT00:00:00)
  - URL   -> https://www.cpsc.gov/... : http -> https, cpsc.gov -> www.cpsc.gov,
             obvious scheme typos (hhttps://, https:/), spaces percent-encoded,
             utm_* tracking parameters removed;
             the raw value is kept in url_raw and each change is listed in url_fixes
  - recall number -> also shown as NN-NNN, the way recall notices write it
  - strings are stripped of leading/trailing whitespace; empty strings become null
No filtering, classification or Units parsing happens here (that is batch 1b).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

URL_YEAR_RE = re.compile(r"^https://www\.cpsc\.gov/Recalls/(\d{4})/")


def s(value):
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    value = value.strip()
    return value or None


def norm_url(raw):
    """Unify the link format. Returns (url, fixes) where fixes lists what changed."""
    raw = s(raw)
    if raw is None:
        return None, []
    url, fixes = raw, []
    for pattern, repl, label in [
        (r"^hhttps://", "https://", "scheme-typo"),
        (r"^https:/(?!/)", "https://", "scheme-typo"),
        (r"^http://", "https://", "http"),
        (r"^https://cpsc\.gov/", "https://www.cpsc.gov/", "no-www"),
    ]:
        new = re.sub(pattern, repl, url)
        if new != url:
            fixes.append(label)
            url = new
    if " " in url:
        url = url.replace(" ", "%20")
        fixes.append("space-encoded")
    if "?" in url:
        base, query = url.split("?", 1)
        params = [q for q in query.split("&") if q and not q.lower().startswith("utm_")]
        if len(params) != len([q for q in query.split("&") if q]):
            fixes.append("utm-query")
        url = base + ("?" + "&".join(params) if params else "")
    return url, fixes


def number_display(num):
    num = s(num)
    if num and re.fullmatch(r"\d{5}", num):
        return f"{num[:2]}-{num[2:]}"
    return num


def items(record, key, fields):
    out = []
    for it in record.get(key) or []:
        if not isinstance(it, dict):
            continue
        row = {dst: s(it.get(src)) for dst, src in fields.items()}
        if any(v is not None for v in row.values()):
            out.append(row)
    return out


def normalize(rid: int, entry: dict) -> dict:
    r = entry["record"]
    recall_date = C.api_date(r.get("RecallDate"))
    url, url_fixes = norm_url(r.get("URL"))
    m = URL_YEAR_RE.match(url or "")
    number = s(r.get("RecallNumber"))
    company = {"name": "Name", "company_id": "CompanyID"}
    return {
        "recall_id": rid,
        "recall_number": number,
        "recall_number_display": number_display(number),
        "recall_number_prefix": number[:2] if number and re.fullmatch(r"\d{5}", number) else None,
        "recall_date": recall_date,
        "calendar_year": int(recall_date[:4]) if recall_date else None,
        "last_publish_date": C.api_date(r.get("LastPublishDate")),
        "title": s(r.get("Title")),
        "url": url,
        "url_raw": s(r.get("URL")),
        "url_fixes": url_fixes,
        "url_year": int(m.group(1)) if m else None,
        "description": s(r.get("Description")),
        "consumer_contact": s(r.get("ConsumerContact")),
        "sold_at_label": s(r.get("SoldAtLabel")),
        "products": items(r, "Products", {
            "name": "Name", "description": "Description", "model": "Model",
            "type": "Type", "category_id": "CategoryID", "number_of_units": "NumberOfUnits"}),
        "hazards": items(r, "Hazards", {"name": "Name", "hazard_type": "HazardType", "hazard_type_id": "HazardTypeID"}),
        "remedies": items(r, "Remedies", {"name": "Name"}),
        "remedy_options": items(r, "RemedyOptions", {"option": "Option"}),
        "injuries": items(r, "Injuries", {"name": "Name"}),
        "manufacturers": items(r, "Manufacturers", company),
        "importers": items(r, "Importers", company),
        "distributors": items(r, "Distributors", company),
        "retailers": items(r, "Retailers", company),
        "manufacturer_countries": [x["country"] for x in items(r, "ManufacturerCountries", {"country": "Country"})],
        "image_count": len(r.get("Images") or []),
        "upc_count": len(r.get("ProductUPCs") or []),
        "inconjunction_urls": [x["url"] for x in items(r, "Inconjunctions", {"url": "URL"})],
        "raw_sha256": entry["sha256"],
        "first_seen": entry["first_seen"],
        "last_changed": entry["last_changed"],
    }


def build(state=None):
    state = C.replay_changes() if state is None else state
    return [normalize(rid, state[rid]) for rid in sorted(state) if C.in_scope(state[rid]["record"])]


def main():
    rows = build()
    C.write_jsonl(C.RECALLS, rows)
    print(f"normalized records: {len(rows)} -> {C.RECALLS.relative_to(C.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
