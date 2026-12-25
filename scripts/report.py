"""Batch 1a distribution report over the full data.

Inputs : data/recalls/recalls.jsonl, data/raw/fetch-log.jsonl, data/raw/changes/
Outputs: reports/distribution-1a.md  (Chinese, for people)
         reports/distribution-1a.json (the same numbers, for batch 1b scripts)

Everything here is counted from the API records themselves. The report does
not filter or classify; keyword hits are only a description of the data that
batch 1b uses to calibrate and freeze its vocabulary. Output is deterministic:
running it twice on the same data gives identical files (checked by check.py).
"""
from __future__ import annotations

import json
import re
import urllib.parse
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

KEYWORDS = C.ROOT / "config" / "keywords-1a.json"
OUT_MD = C.REPORTS / "distribution-1a.md"
OUT_JSON = C.REPORTS / "distribution-1a.json"

EXPECTED_TOP = {"RecallID", "RecallNumber", "RecallDate", "Description", "URL", "Title", "ConsumerContact",
                "LastPublishDate", "Products", "Inconjunctions", "Images", "Injuries", "Manufacturers",
                "Retailers", "Importers", "Distributors", "SoldAtLabel", "ManufacturerCountries",
                "ProductUPCs", "Hazards", "Remedies", "RemedyOptions"}
WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
STOP = {"the", "and", "for", "due", "with", "from", "risk", "recalls", "recall", "recalled", "hazard", "hazards",
        "serious", "injury", "death", "violate", "violates", "violation", "mandatory", "standard", "federal",
        "sold", "exclusively", "at", "of", "to", "or", "in", "on", "by", "a", "an", "its", "their", "posing",
        "inc", "llc", "ltd", "co", "com", "amazon"}


def fy_two_digits(d: str) -> str:
    """US federal fiscal year (starts 1 October), last two digits. Used only to test an inference."""
    y, m = int(d[:4]), int(d[5:7])
    return f"{(y + 1) % 100:02d}" if m >= 10 else f"{y % 100:02d}"


def kw_regex(kw: str) -> re.Pattern:
    parts = [re.escape(p) for p in kw.split()]
    body = r"[\s-]+".join(parts)
    return re.compile(r"(?<![A-Za-z])" + body + r"(?:e?s)?(?![A-Za-z])", re.I)


def mc(counter, k=None):
    """Counter.most_common with ties broken by key, so output does not depend on hash order."""
    items = sorted(counter.items(), key=lambda x: (-x[1], str(x[0])))
    return items if k is None else items[:k]


def pct(n, d):
    return "—" if not d else f"{100 * n / d:.1f}%"


def tokens(text):
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower().replace("’", "").replace("'", ""))
            if len(t) > 2 and t not in STOP}


def subject_overlap(r):
    """Share of title words before "Due to" that also appear in the link slug before "Due-to".

    Returns None when either side has no words.
    """
    slug = urllib.parse.unquote((r["url"] or "").split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]).replace("-", " ")
    t_subj = re.split(r"\bDue\W{0,2}to\b", r["title"] or "", maxsplit=1, flags=re.I)[0]
    u_subj = re.split(r"\bDue\W{0,2}to\b", slug, maxsplit=1, flags=re.I)[0]
    tt, st = tokens(t_subj), tokens(u_subj)
    return len(tt & st) / len(tt) if tt and st else None


def due_to_phrase(title):
    m = re.search(r"\bDue to (.+)$", title or "", re.I)
    if not m:
        return None
    phrase = re.sub(r"\s*\(Recall Alert\)\s*", " ", m.group(1), flags=re.I)
    phrase = re.split(r";|\s+-\s+|,?\s+(?:Violat|Fail|Sold\b|Recall Alert)", phrase, maxsplit=1)[0]
    return re.sub(r"\s+", " ", phrase).strip(" .,;")


HAZARD_WORDS_RE = re.compile(r"((?:[A-Z][\w’'-]*\s+){0,3}?(?:and\s+[A-Z][\w’'-]*\s+)?)Hazards?\b")


NOT_HAZARD_WORDS = {"standard", "standards", "regulation", "regulations", "requirement", "requirements"}


def hazard_terms(phrase):
    """'Risk of Serious Injury or Death from Fire and Burn Hazards' -> ['fire', 'burn'].

    Takes the words joined by and/or right before "Hazard(s)" and counts each
    word on its own, so "fire and burn" and "burn and fire" add to the same two terms.
    """
    out = []
    for m in re.finditer(r"((?:[A-Za-z’'-]+,?\s+(?:and|or)\s+)*[A-Za-z’'-]+)\s+Hazards?\b", phrase or ""):
        for word in re.split(r",?\s+(?:and|or)\s+", m.group(1)):
            word = word.strip(" ,").lower()
            if word and word not in NOT_HAZARD_WORDS:
                out.append(word)
    return out


VIOLATION_RE = re.compile(
    r"\b(Violat\w*|Fail\w*\s+to\s+(?:Meet|Comply\s+with)|Do(?:es)?\s+Not\s+(?:Meet|Comply\s+with)|Noncomplian\w*|Not\s+Compliant)\s+(.+?)(?:;|$|\s+Due\s+to\b|\s+Sold\b)",
    re.I)


def violation_phrases(text):
    out = []
    for m in VIOLATION_RE.finditer(text or ""):
        out.append(re.sub(r"\s+", " ", f"{m.group(1)} {m.group(2)}").strip(" .,;"))
    return out


UNITS_PATTERNS = [
    ("About N", re.compile(r"^about\s+[\d,]+$", re.I)),
    ("N", re.compile(r"^[\d,]+$")),
    ("About N（括号补充，如加拿大/墨西哥另售）", re.compile(r"^about\s+[\d,]+\s*\(.*\)$", re.I | re.S)),
    ("N（括号补充）", re.compile(r"^[\d,]+\s*\(.*\)$", re.S)),
]


def units_kind(v):
    if v is None:
        return "空"
    for name, rx in UNITS_PATTERNS:
        if rx.match(v.strip()):
            return name
    return "其他写法"


def latest_full_log():
    for row in reversed(C.read_jsonl(C.FETCH_LOG)):
        if row.get("mode") == "full":
            return row
    return None


def build_report():
    rows = C.read_jsonl(C.RECALLS)
    kwcfg = json.loads(KEYWORDS.read_text(encoding="utf-8"))
    log = latest_full_log()
    state = C.replay_changes()
    raw_in_scope = [state[k]["record"] for k in sorted(state) if C.in_scope(state[k]["record"])]
    J = {}  # machine-readable mirror
    md = []
    w = md.append
    years = sorted({r["calendar_year"] for r in rows})
    n = len(rows)

    # ---------------------------------------------------------------- header
    w("# 第 1a 批全量分布报告")
    w("")
    w("> 由 `scripts/report.py` 从 CPSC 官方召回接口的原始返回自动生成，不手改。所有数字都是**召回记录条数**，不是发生率；1a 不做筛选和归类，关键词命中只用来描述数据、给 1b 校准词表。")
    w("")
    w("## 1. 概况")
    w("")
    fetched = log["fetched_at"] if log else "—"
    w(f"- 最近一次全量取数：{fetched}（UTC），来源 `{C.API}`，按 `RecallDateStart`/`RecallDateEnd` 逐年分段拉取")
    if log:
        w(f"- 全接口记录数（全部年份，按 RecallID 去重）：**{log['total_records']}**；接口返回条目 {log['items_returned']}；分段重叠且内容不同的记录 {len(log.get('segment_conflicts') or [])} 条")
        unf = [s for s in log["segments"] if s.get("year") == "unfiltered-check"]
        if unf:
            w(f"- 不带日期条件的整表查询返回 {unf[0]['count']} 条；逐年分段没拉到、靠整表补上的 {len(unf[0].get('not_in_year_segments') or [])} 条")
    dates = sorted(r["recall_date"] for r in rows)
    w(f"- 2020-01-01 起的记录（本项目范围，未筛类目）：**{n}** 条，召回日期从 {dates[0] if dates else '—'} 到 {dates[-1] if dates else '—'}")
    J["fetched_at"] = fetched
    J["total_records_all_years"] = log["total_records"] if log else None
    J["records_2020_plus"] = n
    w("")

    # ---------------------------------------------------------------- all years
    w("## 2. 全接口各年记录数（全部年份，按分段查询的召回日期年份）")
    w("")
    if log:
        seg = [s for s in log["segments"] if isinstance(s.get("year"), int)]
        J["all_years_by_segment"] = {str(s["year"]): s["count"] for s in seg}
        decades = defaultdict(int)
        for s in seg:
            decades[s["year"] // 10 * 10] += s["count"]
        w("| 年代 | 条数 |")
        w("|---|---|")
        for d in sorted(decades):
            w(f"| {d}s | {decades[d]} |")
        w("")
        w("2015 年起逐年：" + "，".join(f"{s['year']} 年 {s['count']}" for s in seg if s["year"] >= 2015))
    w("")

    # ---------------------------------------------------------------- 2020+ by year
    w("## 3. 2020 年起：年份、编号前缀、链接年份")
    w("")
    by_year = Counter(r["calendar_year"] for r in rows)
    by_prefix = Counter(r["recall_number_prefix"] for r in rows)
    J["by_calendar_year"] = {str(k): v for k, v in sorted(by_year.items())}
    J["by_number_prefix"] = {str(k): v for k, v in sorted(by_prefix.items(), key=lambda x: str(x[0]))}
    w("| 日历年 | 条数 |")
    w("|---|---|")
    for y in years:
        w(f"| {y} | {by_year[y]} |")
    w("")
    w("召回编号前两位（推断为财年）：" + "，".join(f"{k}：{v}" for k, v in sorted(by_prefix.items(), key=lambda x: str(x[0]))))
    w("")
    fy_ok = sum(1 for r in rows if r["recall_number_prefix"] and r["recall_number_prefix"] == fy_two_digits(r["recall_date"]))
    fy_has = sum(1 for r in rows if r["recall_number_prefix"])
    url_ok = sum(1 for r in rows if r["url_year"] and r["url_year"] % 100 == int(fy_two_digits(r["recall_date"])))
    url_has = sum(1 for r in rows if r["url_year"])
    w(f"- **财年推断核对**：按“10 月 1 日起算下一财年”从召回日期算出的财年后两位，和召回编号前两位一致的 {fy_ok}/{fy_has}（{pct(fy_ok, fy_has)}）；和链接里 `/Recalls/YYYY/` 的年份一致的 {url_ok}/{url_has}（{pct(url_ok, url_has)}）。不一致的列在第 12 节。")
    J["fiscal_year_check"] = {"prefix_match": fy_ok, "prefix_total": fy_has, "url_match": url_ok, "url_total": url_has}
    wd = Counter(date.fromisoformat(r["recall_date"]).weekday() for r in rows)
    w("- 召回日期星期分布：" + "，".join(f"{WEEKDAYS[i]} {wd[i]}" for i in range(7)))
    J["weekday"] = {WEEKDAYS[i]: wd[i] for i in range(7)}
    w("")

    # ---------------------------------------------------------------- completeness
    w("## 4. 字段完整度（2020 年起，按年，有值的记录占比）")
    w("")
    checks = [
        ("Title", lambda r: bool(r["title"])),
        ("Description", lambda r: bool(r["description"])),
        ("URL", lambda r: bool(r["url"])),
        ("ConsumerContact", lambda r: bool(r["consumer_contact"])),
        ("LastPublishDate", lambda r: bool(r["last_publish_date"])),
        ("SoldAtLabel", lambda r: bool(r["sold_at_label"])),
        ("Products ≥1", lambda r: bool(r["products"])),
        ("Products.Name", lambda r: any(p["name"] for p in r["products"])),
        ("Products.Type", lambda r: any(p["type"] for p in r["products"])),
        ("Products.CategoryID", lambda r: any(p["category_id"] for p in r["products"])),
        ("Products.NumberOfUnits", lambda r: any(p["number_of_units"] for p in r["products"])),
        ("Hazards.Name", lambda r: any(h["name"] for h in r["hazards"])),
        ("Hazards.HazardType", lambda r: any(h["hazard_type"] for h in r["hazards"])),
        ("Remedies", lambda r: bool(r["remedies"])),
        ("RemedyOptions", lambda r: bool(r["remedy_options"])),
        ("Injuries", lambda r: bool(r["injuries"])),
        ("Manufacturers", lambda r: bool(r["manufacturers"])),
        ("Importers", lambda r: bool(r["importers"])),
        ("Distributors", lambda r: bool(r["distributors"])),
        ("Retailers", lambda r: bool(r["retailers"])),
        ("ManufacturerCountries", lambda r: bool(r["manufacturer_countries"])),
    ]
    w("| 字段 | " + " | ".join(str(y) for y in years) + " | 合计 |")
    w("|---|" + "---|" * (len(years) + 1))
    J["completeness"] = {}
    for name, fn in checks:
        cells, jrow = [], {}
        for y in years:
            yr = [r for r in rows if r["calendar_year"] == y]
            k = sum(1 for r in yr if fn(r))
            cells.append(pct(k, len(yr)))
            jrow[str(y)] = [k, len(yr)]
        tot = sum(1 for r in rows if fn(r))
        jrow["all"] = [tot, n]
        J["completeness"][name] = jrow
        w(f"| {name} | " + " | ".join(cells) + f" | {pct(tot, n)} |")
    w("")

    # ---------------------------------------------------------------- Type / CategoryID
    w("## 5. 产品类别字段（Products.Type / CategoryID）")
    w("")
    J["product_type_by_year"] = {}
    for y in years:
        yr = [r for r in rows if r["calendar_year"] == y]
        c = Counter((p["type"], p["category_id"]) for r in yr for p in r["products"] if p["type"] or p["category_id"])
        J["product_type_by_year"][str(y)] = {f"{t}|{cid}": v for (t, cid), v in sorted(c.items(), key=lambda x: (-x[1], str(x[0])))}
        if c:
            top = "；".join(f"{t}（{cid}）{v}" for (t, cid), v in sorted(c.items(), key=lambda x: (-x[1], str(x[0])))[:12])
            w(f"- **{y}**（有类别的产品行 {sum(c.values())}）：{top}")
        else:
            w(f"- **{y}**：没有类别值")
    w("")
    watch = kwcfg["category_type_values_to_watch"]
    wc = Counter(p["type"] for r in rows for p in r["products"] if p["type"] in watch)
    w("方案里列为辅助口径的类别值在 2020 年起出现的产品行数：" + ("，".join(f"{k} {wc[k]}" for k in watch if wc[k]) or "都没有出现"))
    first_cat = sorted(r["recall_date"] for r in rows if any(p["category_id"] for p in r["products"]))
    if first_cat:
        w(f"；2020 年起最早带类别的召回日期 {first_cat[0]}。")
    w("")

    # ---------------------------------------------------------------- hazards in titles
    w("## 6. 标题里的危害说法（“Due to … Hazard”）")
    w("")
    phrases = Counter()
    terms = Counter()
    no_due = 0
    for r in rows:
        p = due_to_phrase(r["title"])
        if p is None:
            no_due += 1
            continue
        phrases[p.lower()] += 1
        for t in sorted(set(hazard_terms(p))):
            terms[t] += 1
    alerts = sum(1 for r in rows if re.search(r"\(Recall Alert\)", r["title"] or "", re.I))
    w(f"- 标题含 “Due to” 的 {n - no_due}/{n}（{pct(n - no_due, n)}）；标题带 “(Recall Alert)” 的 {alerts} 条（统计短语时去掉了这个标记）。")
    J["title_recall_alert"] = alerts
    w("- “Hazard(s)” 前面的危害词（一条标题可含多个，按记录计）：")
    w("")
    w("| 危害词 | 条数 |")
    w("|---|---|")
    for t, v in mc(terms, 40):
        w(f"| {t} | {v} |")
    w("")
    w(f"- 完整 “Due to …” 短语共 {len(phrases)} 种，前 30：")
    w("")
    for p, v in mc(phrases, 30):
        w(f"  - {v} × {p}")
    J["title_hazard_terms"] = dict(mc(terms))
    J["title_due_to_phrases_top100"] = dict(mc(phrases, 100))
    J["title_without_due_to"] = no_due
    w("")

    # ---------------------------------------------------------------- violations
    w("## 7. 法规说法（“Violate …”等）")
    w("")
    vt = Counter()
    vh = Counter()
    t_has = h_has = 0
    for r in rows:
        tv = violation_phrases(r["title"])
        if tv:
            t_has += 1
        for v in sorted(set(x.lower() for x in tv)):
            vt[v] += 1
        hv = []
        for text in [h["name"] for h in r["hazards"]] + [r["description"]]:
            hv += violation_phrases(text)
        if hv:
            h_has += 1
        for v in sorted(set(x.lower() for x in hv)):
            vh[v] += 1
    w(f"- 标题里有违规说法的 {t_has}/{n}（{pct(t_has, n)}）；危害描述或产品描述里有的 {h_has}/{n}（{pct(h_has, n)}）。")
    w("- 标题里的违规说法，前 30：")
    w("")
    for p, v in mc(vt, 30):
        w(f"  - {v} × {p}")
    w("")
    w("- 危害描述 / 描述里的违规说法，前 20（原文句子较长，截到分号前）：")
    w("")
    for p, v in mc(vh, 20):
        w(f"  - {v} × {p[:160]}")
    J["title_violations"] = dict(mc(vt))
    J["text_violations_top100"] = dict(mc(vh, 100))
    w("")

    # ---------------------------------------------------------------- keywords
    w("## 8. 类目关键词命中分布（只是描述，不是筛选）")
    w("")
    fields = {
        "title": lambda r: r["title"] or "",
        "product_names": lambda r: " | ".join(p["name"] or "" for p in r["products"]),
        "product_descriptions": lambda r: " | ".join(p["description"] or "" for p in r["products"]),
        "description": lambda r: r["description"] or "",
    }
    w("关键词取自 `docs/plan.md` 2.2–2.4 和 `docs/architecture.md` 3.6.2（见 `config/keywords-1a.json`），在标题、产品名、产品描述、召回描述四处做整词、不分大小写、可带复数的匹配。“任一处”是四处任一命中；“标题或产品名”更接近 1b 会用的强信号。")
    w("")
    group_hits = {}
    J["keywords"] = {}
    for g, kws in kwcfg["groups"].items():
        w(f"### {g}")
        w("")
        w("| 关键词 | 标题 | 产品名 | 产品描述 | 召回描述 | 标题或产品名 | 任一处 |")
        w("|---|---|---|---|---|---|---|")
        any_ids, strong_ids = set(), set()
        J["keywords"][g] = {}
        for kw in kws:
            rx = kw_regex(kw)
            per = {f: {r["recall_id"] for r in rows if rx.search(fn(r))} for f, fn in fields.items()}
            strong = per["title"] | per["product_names"]
            anyh = set().union(*per.values())
            any_ids |= anyh
            strong_ids |= strong
            J["keywords"][g][kw] = {f: len(v) for f, v in per.items()} | {"strong": len(strong), "any": len(anyh)}
            if anyh:
                w(f"| {kw} | {len(per['title'])} | {len(per['product_names'])} | {len(per['product_descriptions'])} | {len(per['description'])} | {len(strong)} | {len(anyh)} |")
        ctx_lines = []
        for kw in kws:
            if J["keywords"][g][kw]["strong"] >= 5:
                rx = re.compile(kw_regex(kw).pattern + r"[\s-]+([A-Za-z’'-]+)", re.I)
                ctx = Counter()
                for r in rows:
                    text = (r["title"] or "") + " | " + " | ".join(p["name"] or "" for p in r["products"])
                    for word in sorted({m.group(1).lower() for m in rx.finditer(text)}):
                        ctx[word] += 1
                if ctx:
                    ctx_lines.append(f"{kw} → " + "、".join(f"{kw} {x} {c}" for x, c in mc(ctx, 4)))
                    J.setdefault("keyword_next_word", {})[kw] = dict(mc(ctx, 10))
        w(f"| **本组合计（记录去重）** | | | | | **{len(strong_ids)}** | **{len(any_ids)}** |")
        zero = [kw for kw in kws if J["keywords"][g][kw]["any"] == 0]
        if zero:
            w("")
            w("2020 年起一次都没命中：" + "、".join(zero))
        if ctx_lines:
            w("")
            w("命中 5 条以上的关键词，后面紧跟的词（标题或产品名，按记录计，用来找误收）：")
            w("")
            for line in ctx_lines:
                w(f"- {line}")
        J.setdefault("keyword_strong_ids", {})[g] = sorted(strong_ids)
        group_hits[g] = (strong_ids, any_ids)
        w("")
    w("### 组间重叠（标题或产品名命中，记录去重）")
    w("")
    gs = ["apparel", "textile_toy", "home_textile"]
    for i, a in enumerate(gs):
        for b in gs[i + 1:]:
            w(f"- {a} ∩ {b}：{len(group_hits[a][0] & group_hits[b][0])}")
    core = group_hits["apparel"][0] | group_hits["textile_toy"][0] | group_hits["home_textile"][0]
    w(f"- 三组任一命中（标题或产品名）：{len(core)}；其中同时命中排除边界词的：{len(core & group_hits['excluded_edge'][0])}")
    J["keyword_overlaps"] = {f"{a}&{b}": len(group_hits[a][0] & group_hits[b][0]) for i, a in enumerate(gs) for b in gs[i + 1:]}
    J["keyword_core_strong"] = len(core)
    w("")
    w("三组任一命中（标题或产品名）按年：" + "，".join(
        f"{y} 年 {sum(1 for r in rows if r['calendar_year'] == y and r['recall_id'] in core)}" for y in years))
    w("")

    # ---------------------------------------------------------------- units, remedies, countries
    w("## 9. 数量（NumberOfUnits）、处置方式、产地、伤害报告")
    w("")
    uk = Counter(units_kind(p["number_of_units"]) for r in rows for p in r["products"])
    w("- NumberOfUnits 写法（按产品行）：" + "，".join(f"{k} {v}" for k, v in mc(uk)))
    other = Counter(p["number_of_units"] for r in rows for p in r["products"] if units_kind(p["number_of_units"]) == "其他写法")
    if other:
        w("- “其他写法”举例（前 12，原文）：")
        for v, c in mc(other, 12):
            w(f"  - {c} × {v[:120]!r}")
    multi = sum(1 for r in rows if len(r["products"]) > 1)
    if multi:
        w(f"- 一条召回有多个产品行的 {multi}/{n}（{pct(multi, n)}），这些召回的 Units 要按召回汇总，1b 处理。")
    else:
        w(f"- 一条召回有多个产品行的 0/{n}：每条召回只有一个产品行，Units 就是这一行的 NumberOfUnits，不用汇总。")
    J["units_kinds"] = dict(uk)
    J["multi_product_records"] = multi
    ro = Counter(o["option"] for r in rows for o in r["remedy_options"])
    w("- RemedyOptions：" + "，".join(f"{k} {v}" for k, v in mc(ro)))
    co = Counter(c for r in rows for c in sorted(set(r["manufacturer_countries"])))
    w("- 产地（ManufacturerCountries，按记录，前 15）：" + "，".join(f"{k} {v}" for k, v in mc(co, 15)))
    J["remedy_options"] = dict(ro)
    J["manufacturer_countries"] = dict(mc(co))
    inj = sum(1 for r in rows if r["injuries"])
    w(f"- Injuries 有文字的 {inj}/{n}（{pct(inj, n)}）；这一栏是叙述句（如“has received N reports …”），不是结构化计数，1b 若要统计伤害/死亡需另写解析规则。")
    w("")

    # ---------------------------------------------------------------- lag
    w("## 10. LastPublishDate 和召回日期的关系")
    w("")
    lag = Counter()
    neg = []
    for r in rows:
        if r["last_publish_date"]:
            d = (date.fromisoformat(r["last_publish_date"]) - date.fromisoformat(r["recall_date"])).days
            if d < 0:
                neg.append(r)
            lag["同一天" if d == 0 else "早于召回日期" if d < 0 else "1–30 天后" if d <= 30 else "31–365 天后" if d <= 365 else "一年以后"] += 1
    w("- " + "，".join(f"{k} {v}" for k, v in mc(lag)))
    w("- 增量拉取按 `LastPublishDateStart` 取最近 14 天；LastPublishDate 晚于召回日期的记录说明 CPSC 会事后改公告，所以每周还要全量重拉。")
    J["last_publish_lag"] = dict(lag)
    w("")

    # ---------------------------------------------------------------- raw keys
    w("## 11. 原始字段名核对")
    w("")
    top = Counter(k for rec in raw_in_scope for k in rec)
    unknown = sorted(set(top) - EXPECTED_TOP)
    missing_keys = sorted(k for k in EXPECTED_TOP if top[k] < len(raw_in_scope))
    sub = defaultdict(Counter)
    for rec in raw_in_scope:
        for k, v in rec.items():
            if isinstance(v, list):
                for it in v:
                    if isinstance(it, dict):
                        sub[k].update(it.keys())
    w(f"- 2020 年起原始记录 {len(raw_in_scope)} 条的顶层字段：" + "、".join(f"{k}" for k in sorted(top)))
    w(f"- 方案以外的新字段：{('、'.join(unknown)) or '无'}；有记录缺少的预期字段：{('、'.join(missing_keys)) or '无'}")
    w("- 集合子字段：" + "；".join(f"{k}: {'/'.join(sorted(v))}" for k, v in sorted(sub.items())))
    J["raw_top_keys"] = dict(sorted(top.items()))
    J["raw_sub_keys"] = {k: dict(sorted(v.items())) for k, v in sorted(sub.items())}
    w("")

    # ---------------------------------------------------------------- data issues
    w("## 12. 数据问题清单（警告，不阻止上线；1b 归类以描述、危害和链接为准）")
    w("")
    issues = []

    def add(kind, r, detail):
        issues.append({"kind": kind, "recall_id": r["recall_id"], "recall_number": r["recall_number_display"],
                       "recall_date": r["recall_date"], "url": r["url"], "detail": detail})

    for r in rows:
        overlap = subject_overlap(r)
        if overlap is not None and overlap < 0.34:
            add("标题与链接不符（“Due to”前的部分词重合 < 34%）", r, f"重合 {overlap:.0%}；标题：{r['title']}")
        if r["recall_number_prefix"] and r["recall_number_prefix"] != fy_two_digits(r["recall_date"]):
            add("编号前缀与日期推算财年不符", r, f"编号前缀 {r['recall_number_prefix']}，按日期推算 {fy_two_digits(r['recall_date'])}")
        if r["url_year"] and r["url_year"] % 100 != int(fy_two_digits(r["recall_date"])):
            add("链接年份与日期推算财年不符", r, f"链接年份 {r['url_year']}，按日期推算财年 20{fy_two_digits(r['recall_date'])}")
        if not re.match(r"^https://www\.cpsc\.gov/Recalls/", r["url"] or ""):
            add("链接不是 cpsc.gov 召回公告地址", r, f"原始链接：{r['url_raw']}")
        if "scheme-typo" in r["url_fixes"]:
            add("链接开头写错（已修正）", r, f"原始链接：{r['url_raw']}")
        elif r["url_fixes"]:
            add("链接写法不统一（已统一）", r, f"{'、'.join(r['url_fixes'])}；原始链接：{r['url_raw']}")
        if not r["recall_number"] or not re.fullmatch(r"\d{5}", r["recall_number"]):
            add("召回编号不是 5 位数字", r, f"编号：{r['recall_number']!r}")
        if r["last_publish_date"] and r["last_publish_date"] < r["recall_date"]:
            add("LastPublishDate 早于召回日期", r, f"{r['last_publish_date']} < {r['recall_date']}")
        if not r["products"]:
            add("没有产品行", r, "")
        if not any(h["name"] for h in r["hazards"]):
            add("没有危害描述", r, "")
        if not r["title"]:
            add("没有标题", r, "")
        for o in r["remedy_options"]:
            if o["option"] and len(o["option"]) > 40:
                add("RemedyOptions 里是长句而不是选项", r, o["option"][:120])
    numbers = Counter(r["recall_number"] for r in rows if r["recall_number"])
    for r in rows:
        if r["recall_number"] and numbers[r["recall_number"]] > 1:
            add("召回编号重复", r, f"编号 {r['recall_number']} 出现 {numbers[r['recall_number']]} 次")
    by_url = defaultdict(list)
    for r in rows:
        if r["url"]:
            by_url[r["url"]].append(r)
    for url, group in sorted(by_url.items()):
        if len(group) < 2:
            continue
        scores = {g["recall_id"]: subject_overlap(g) or 0.0 for g in group}
        best = max(scores.values())
        for r in group:
            add("链接重复", r, f"同一链接出现 {len(group)} 次")
            if scores[r["recall_id"]] < best:
                add("链接指向另一条召回（按标题和链接的主体词判断）", r,
                    f"标题：{r['title']}；链接的主体词和同链接的另一条召回更吻合")
    if log and log.get("segment_conflicts"):
        for rid in log["segment_conflicts"]:
            issues.append({"kind": "分段重叠且内容不同", "recall_id": rid, "recall_number": None, "recall_date": None, "url": None, "detail": ""})
    issues.sort(key=lambda x: (x["kind"], x["recall_date"] or "", x["recall_id"]))
    kinds = Counter(i["kind"] for i in issues)
    w("| 问题 | 条数 |")
    w("|---|---|")
    for k, v in sorted(kinds.items()):
        w(f"| {k} | {v} |")
    w("")
    for k in sorted(kinds):
        w(f"### {k}")
        w("")
        for i in [x for x in issues if x["kind"] == k][:40]:
            link = f"[{i['recall_number'] or i['recall_id']}]({i['url']})" if i["url"] else str(i["recall_id"])
            w(f"- {link} {i['recall_date'] or ''} RecallID {i['recall_id']}：{i['detail'][:200]}")
        if kinds[k] > 40:
            w(f"- ……其余 {kinds[k] - 40} 条见 `reports/distribution-1a.json` 的 `data_issues`")
        w("")
    J["data_issues"] = issues
    J["data_issue_counts"] = dict(sorted(kinds.items()))
    return "\n".join(md).rstrip() + "\n", J


def main():
    text, data = build_report()
    C.REPORTS.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text(text, encoding="utf-8")
    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {OUT_MD.relative_to(C.ROOT)} and {OUT_JSON.relative_to(C.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
