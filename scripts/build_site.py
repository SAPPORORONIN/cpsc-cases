"""Build the static dashboard (batch 1b pages) into build/site/.

  python3 scripts/build_site.py

Pages (docs/architecture.md 3.7, R-02, D-16): overview, years (calendar and fiscal year, three-year rolling
totals), mechanisms (family x display-row matrix with children's sleepwear as its own row; mechanism,
hazard and regulation counts), recall list (filters; every recall links to its CPSC notice and shows the
quoted text behind each label), method and data quality (scope, counting rules, rules, overrides, excluded
lists, gold set, audit, quarantine thresholds, pending classification, data issues, sources).
Every page carries the fixed notice that these are recall counts, not risk rates. Standard library only.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit  # noqa: E402
import classify  # noqa: E402
import common as C  # noqa: E402
import gold  # noqa: E402
import quarantine  # noqa: E402
import scope  # noqa: E402
import stats  # noqa: E402
import trends  # noqa: E402
import cards as cardmod  # noqa: E402
import charts  # noqa: E402
import prevention  # noqa: E402

OUT = C.BUILD / "site"
REPO_URL = "https://github.com/SAPPORORONIN/cpsc-cases"
NOTICE = ("这里的数字是<strong>召回次数</strong>，不是发生率或风险率：没有销量做分母；召回数量会受执法重点、集中查处和企业报告行为影响，"
          "年份之间的变化不能直接读成风险变化。")
MULTI = "一条召回可计入多个机理，各机理相加大于召回总数。"
NAV = [("index.html", "总览"), ("years.html", "趋势"), ("mechanisms.html", "按机理"), ("prevention.html", "预防环节（推断）"), ("cards.html", "风险卡"), ("list.html", "召回列表"), ("method.html", "口径与数据质量")]
YEAR_HEAD = {"calendar": "年份", "fiscal": "财年"}
CSS = """
body{font-family:-apple-system,"PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;margin:0;color:#1d1d1f;background:#fafafa;line-height:1.55}
header{background:#1f3a5f;color:#fff;padding:14px 24px}header a{color:#fff;text-decoration:none;font-weight:600;font-size:20px}
nav{background:#fff;border-bottom:1px solid #ddd;padding:8px 24px}nav a{margin-right:18px;color:#1f3a5f;text-decoration:none}nav a.on{font-weight:700;border-bottom:2px solid #1f3a5f}
main{max-width:1180px;margin:0 auto;padding:18px 24px 48px}
.notice{background:#fff8e6;border:1px solid #f0d58a;padding:10px 14px;border-radius:6px;font-size:14px;margin-bottom:18px}
.cards{display:flex;gap:12px;flex-wrap:wrap}.card{background:#fff;border:1px solid #e3e3e3;border-radius:8px;padding:12px 16px;min-width:150px}
.card .n{font-size:28px;font-weight:700;color:#1f3a5f}.card .l{font-size:13px;color:#555}
table{border-collapse:collapse;background:#fff;margin:8px 0 18px;font-size:14px}th,td{border:1px solid #e1e1e1;padding:5px 9px;text-align:left;vertical-align:top}
th{background:#f1f4f8}td.num,th.num{text-align:right}.muted{color:#666;font-size:13px}.tag{display:inline-block;background:#eef2f7;border-radius:4px;padding:0 6px;margin:1px 2px;font-size:12px}
.cell0{color:#bbb}.cellhi{background:#e4ecf7;font-weight:600}details summary{cursor:pointer;color:#1f3a5f}.filters select{margin:0 10px 8px 0}
.minis{display:flex;flex-wrap:wrap;gap:6px 14px}.chart{margin:6px 0 4px}.fact{background:#fff;border:1px solid #e3e3e3;border-radius:8px;padding:6px 16px 10px}.infer{background:#f3f0fa;border:1px solid #d6cdee;border-radius:8px;padding:6px 16px 10px;margin-top:18px}.infer h2,.infer h3{border-color:#d6cdee}.badge{display:inline-block;background:#6a4ce2;color:#fff;border-radius:4px;padding:0 7px;font-size:12px;margin-left:6px;vertical-align:middle}
h2{margin-top:28px;border-bottom:1px solid #ddd;padding-bottom:4px}footer{font-size:12px;color:#777;margin-top:30px}
"""


def e(x):
    return html.escape("" if x is None else str(x))


def page(name, title, body, as_of):
    nav = "".join(f'<a href="{h}" class="{"on" if h == name else ""}">{t}</a>' for h, t in NAV)
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · CPSC CASES</title><style>{CSS}</style></head><body>
<header><a href="index.html">CPSC CASES</a> <span style="opacity:.8">美国 CPSC 纺织相关消费品召回看板</span></header><nav>{nav}</nav><main>
<div class="notice">{NOTICE}</div><h1>{e(title)}</h1>{body}
<footer>数据：CPSC 官方召回接口，截至 {e(as_of)}（UTC 取数时间）。每条召回都链接到 cpsc.gov 公告原文。源码和来源登记：<a href="{REPO_URL}">{REPO_URL}</a></footer>
</main></body></html>"""


def zh(vocab, kind, i):
    if i == "unclassified":
        return "待归类"
    return vocab[kind].get(i, {}).get("zh", i)


SRC_KIND = {"EC-": "eCFR 法规正文", "US-": "美国法典正文", "FR-": "联邦公报公告"}


def sources_urls():
    """{source id: first https link in its sources.md row}"""
    out = {}
    for ln in (C.ROOT / "sources.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| (\S+) \|", ln)
        u = re.search(r"https://[^\s|）)]+", ln)
        if m and u:
            out[m.group(1)] = u.group(0)
    return out


def table(headers, rows, num_cols=()):
    h = "".join(f'<th class="{"num" if i in num_cols else ""}">{x}</th>' for i, x in enumerate(headers))
    b = "".join("<tr>" + "".join(f'<td class="{"num" if i in num_cols else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


def fmt(n):
    return f"{n:,}"


def build():
    vocab = classify.load_vocab()
    scope_rows = C.read_jsonl(scope.OUT)
    rows = C.read_jsonl(classify.OUT)
    st = stats.compute(rows, vocab)
    bad = stats.check_counting(st, rows)
    if bad:
        raise SystemExit("counting check failed: " + "; ".join(bad))
    fetch_log = C.read_jsonl(C.FETCH_LOG)
    as_of = fetch_log[-1]["fetched_at"] if fetch_log else ""
    cat_zh = {c: zh(vocab, "categories", c) for c in stats.CAT_ORDER}
    fam_ids = list(st["families"].keys())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "data").mkdir(exist_ok=True)
    pages = {}

    # ---------- overview
    latest = sorted(rows, key=lambda r: (r["recall_date"], r["recall_id"]), reverse=True)[:10]
    top_mech = list(st["mechanisms"].items())[:5]
    u = st["units_total"]
    body = f"""<p>2020-01-01 起，CPSC 召回里的<strong>纺织相关消费品</strong>（服装、纺织玩具、家纺），按召回次数统计。</p>
<div class="cards"><div class="card"><div class="n">{st['total']}</div><div class="l">召回总数（不同 RecallID）</div></div>
{''.join(f'<div class="card"><div class="n">{st["by_category"][c]}</div><div class="l">{cat_zh[c]}</div></div>' for c in stats.CAT_ORDER)}
<div class="card"><div class="n">{fmt(u['sum'])}</div><div class="l">已披露的美国召回数量（Units）合计</div></div></div>
<p class="muted">未披露或解析不了美国 Units 的召回 {u['undisclosed']} 条，未计入 Units 合计（不估算）。跨类召回（含范围外产品）{len(st['cross_scope'])} 条，Units 不拆分，整数计入。</p>
<h2>召回次数最多的 5 个失效机理</h2><p class="muted">{MULTI}</p>
{table(['失效机理', '机理族', '召回次数'], [[e(zh(vocab, 'mechanisms', m)), e(zh(vocab, 'mechanisms', vocab['mechanisms'][m]['family'])), n] for m, n in top_mech], (2,))}
<h2>最近 10 条召回</h2>
{table(['召回日期', '编号', '类目', '标题'], [[r['recall_date'], r['recall_number'], cat_zh[r['category']], f'<a href="{e(r["url"])}">{e(r["title"])}</a>'] for r in latest])}"""
    pages["index.html"] = ("总览", body)

    # ---------- years (batch 2: trend charts, basis and year switches, event markers)
    tr = trends.compute(rows, vocab, as_of)
    events = trends.load_events()
    src_url = sources_urls()

    def ecfr_links(rid):
        ent = vocab["regulations"].get(rid, {})
        if ent.get("source") is None:
            return "—"
        names = {"EC-1500": "16 CFR 1500.18", "US-1278a": "15 U.S.C. § 1278a"}
        refs = (ent.get("ecfr") or []) + (ent.get("usc") or [])
        if not refs:
            return "待核"
        return "、".join(f'<a href="{e(src_url.get(x, ""))}">{e(names.get(x, x.replace("EC-", "16 CFR ")))}</a>' for x in refs)

    cat_names = [cat_zh[c] for c in stats.CAT_ORDER]
    panels = []
    for kind in trends.YEAR_KINDS:
        for basis in trends.BASES:
            key = f"{basis}:{kind}"
            t = tr[key]
            uid = key.replace(":", "-")
            roll_years = [int(y) for y in t["category_rolling"][stats.CAT_ORDER[0]]]
            part = [y for y in t["partial_years"] if y in roll_years]
            ev_marks = [(trends.event_year(ev, kind), ev["id"], ev["label_zh"]) for ev in events]
            chart = charts.stacked_bars(uid, roll_years, [t["category_rolling"][c] for c in stats.CAT_ORDER], cat_names,
                                        partial=part, events=ev_marks, title=f"三年滚动合计（{trends.YEAR_ZH[kind]}，{trends.BASIS_ZH[basis]}）")
            yr_rows = []
            for y in t["years"]:
                vals = [t["category_year"][c][str(y)] for c in stats.CAT_ORDER]
                roll = sum(t["category_rolling"][c].get(str(y), 0) for c in stats.CAT_ORDER) if str(y) in t["category_rolling"][stats.CAT_ORDER[0]] else "—"
                yr_rows.append([f"{y}{'*' if y in t['partial_years'] else ''}"] + vals + [sum(vals), roll])
            minis = []
            for f in fam_ids:
                fev = [(trends.event_year(ev, kind), ev["id"], ev["label_zh"]) for ev in events if f in ev.get("families", [])]
                minis.append(charts.mini_bars(f"{uid}-{f}", roll_years, t["family_rolling"][f], zh(vocab, "mechanisms", f), partial=part, events=fev))
            fam_rows = [[e(zh(vocab, "mechanisms", f))] + [t["family_year"][f][str(y)] for y in t["years"]] for f in fam_ids]
            part_note = "、".join(f"{y}" for y in t["partial_years"])
            panels.append(f"""<div class="panel" data-basis="{basis}" data-kind="{kind}" style="display:{'block' if key == 'all:calendar' else 'none'}">
<p class="muted">当前：{trends.YEAR_ZH[kind]}，{trends.BASIS_ZH[basis]}，共 {t['n']} 条。带 * 的年份数据不完整（{part_note or '无'}）；图上用斜纹标出含不完整年份的三年窗口。</p>
<h2>类目：三年滚动合计</h2><p class="muted">每根柱是截至该年的连续三年合计；类目互斥，堆叠后等于该窗口的召回总数。</p>{chart}
<h3>逐年召回次数</h3>{table([YEAR_HEAD[kind]] + cat_names + ['合计', '三年滚动合计'], yr_rows, (1, 2, 3, 4, 5))}
<h2>机理族：三年滚动合计</h2><p class="muted">{MULTI}所以机理族分开画、不堆叠。<strong>各小图纵轴刻度不同</strong>，只用来看各自的走向，不要横向比高低；横向比较看下面的表。</p>
<div class="minis">{''.join(minis)}</div>
<h3>机理族逐年召回次数</h3>{table(['机理族'] + [f"{y}{'*' if y in t['partial_years'] else ''}" for y in t['years']], fam_rows, tuple(range(1, len(t['years']) + 1)))}
</div>""")
    ev_rows = [[ev["id"], ev["date"], e(ev["label_zh"]), f'<a href="{e(src_url.get(ev["source"], ""))}">{e(ev["source"])}</a>：“{e(ev["quote"])}”',
                "、".join(e(zh(vocab, "categories", r)) for r in ev.get("rows", [])) + " / " + "、".join(e(zh(vocab, "mechanisms", f)) for f in ev.get("families", []))]
               for ev in events]
    body = f"""<p>趋势图用<strong>三年滚动合计</strong>（R-02，D-15），逐年数字在每张图下面的表里。</p>
<div class="filters">口径 <select id="t-basis">{''.join(f'<option value="{b}">{trends.BASIS_ZH[b]}</option>' for b in trends.BASES)}</select>
年份 <select id="t-kind">{''.join(f'<option value="{k}">{trends.YEAR_ZH[k]}</option>' for k in trends.YEAR_KINDS)}</select></div>
<p class="muted">“原文写明违反强制标准 / 原文未写明（缺陷召回）”按召回原文分（D-20）：原文引用了强制标准（法规维度里有“原文未写明法规”和“行业标准（非强制）”以外的标签）算“原文写明违反强制标准”，其余算“原文未写明（缺陷召回）”。
这只说明原文怎么写，不判断有没有适用的强制标准（例如儿童风帽拉绳召回 21-114、22-202 原文没引用 16 CFR 1120，按这个口径算“原文未写明”）。
财年按召回编号前两位（1a 核对过与“10 月 1 日起算”一致）；数据从 2020-01-01 起，所以 2020 财年只有 1–9 月，不进三年窗口。</p>
{''.join(panels)}
<h2>执法 / 政策事件标注</h2><p class="muted">只标在来源登记里有官方出处、登记原句写明日期的事件（rules/events.json）；图上虚线落在事件日期所在的年份。事件和召回数量之间的关系没有经过检验，标注只帮助对照时间。</p>
{table(['编号', '日期', '事件', '官方出处（登记原句）', '相关的矩阵行 / 机理族'], ev_rows)}
<script>
(function(){{const b=document.getElementById('t-basis'),k=document.getElementById('t-kind');
function show(){{document.querySelectorAll('.panel').forEach(p=>{{p.style.display=(p.dataset.basis==b.value&&p.dataset.kind==k.value)?'block':'none';}});}}
b.onchange=show;k.onchange=show;}})();
</script><noscript>切换口径需要 JavaScript；不开 JavaScript 时只显示“全部召回、日历年”。</noscript>"""
    pages["years.html"] = ("趋势", body)

    # ---------- mechanisms
    card_cells = {(c["row"], c["family"]): c["id"] for c in cardmod.load()}
    row_zh = {r: zh(vocab, "categories", r) for r in stats.ROW_ORDER}
    mx = []
    for r in stats.ROW_ORDER:
        cells = []
        for f in fam_ids:
            n = st["matrix"][r][f]
            cls = "cell0" if n == 0 else ("cellhi" if n >= 5 else "")
            link = f'<a href="list.html?row={r}&amp;family={f}">{n}</a>' if n else "0"
            if (r, f) in card_cells:
                link += f' <a class="tag" href="card-{card_cells[(r, f)]}.html">卡</a>'
            cells.append(f'<span class="{cls}">{link}</span>')
        mx.append([e(row_zh[r])] + cells + [st["by_display_row"][r]])
    fam_short = [e(zh(vocab, "mechanisms", f)) for f in fam_ids]
    mech_rows = [[e(zh(vocab, "mechanisms", m)), e(zh(vocab, "mechanisms", vocab["mechanisms"][m]["family"])),
                  "否" if not vocab["mechanisms"][m]["textile_material"] else "是", f'<a href="list.html?mechanism={m}">{n}</a>']
                 for m, n in st["mechanisms"].items()]
    body = f"""<p class="muted">{MULTI} 行按召回的主品类（儿童睡衣单独一行，D-16），列按机理族；格子是召回次数，点数字进召回列表。
行尾是该行的召回数，不是格子之和。底色较深的格子 ≥5 条；带“卡”的格子达到写卡门槛（≥5 条，或报告死亡或报告伤害，D-19），点“卡”看风险卡。</p>
<h2>矩阵：类目族 × 机理族</h2>{table(['行（类目族）'] + fam_short + ['该行召回数'], mx, tuple(range(1, len(fam_ids) + 2)))}
<h2>失效机理（机理级明细）</h2><p class="muted">{MULTI}“纺织材料机理”为“否”的是电热、电池、硬质部件等非纺织材料机理（方案 2.1 第 2 条），按决定 D-05 也计入。</p>
{table(['失效机理', '机理族', '纺织材料机理', '召回次数'], mech_rows, (3,))}
<h2>危害后果</h2><p class="muted">一条召回可有多个危害后果，相加大于召回总数。</p>
{table(['危害后果', '召回次数'], [[e(zh(vocab, 'hazards', h)), n] for h, n in st['hazards'].items()], (1,))}
<h2>法规 / 标准</h2><p class="muted">只按召回危害原文写到的法规说法归类；原文没写法规的记为“原文未写明法规”，这不等于没有适用的强制标准（例如儿童风帽拉绳召回 21-114、22-202 原文没引用 16 CFR 1120）。一条召回可有多个，相加大于召回总数。</p>
{table(['法规 / 标准', '法规正文', '召回次数'], [[e(zh(vocab, 'regulations', x)), ecfr_links(x), f'<a href="list.html?regulation={x}">{n}</a>'] for x, n in st['regulations'].items()], (2,))}
<p class="muted">“法规正文”链接各法规的现行条文：16 CFR 各部分链接 eCFR（2026-12-25 按截至 2026-12-22 的版本核对，D-23）；总铅含量是法典条文，链接美国法典（D-24）。“联邦燃烧性要求（原文未写具体标准）”不对应某一部法规，没有链接。</p>"""
    pages["mechanisms.html"] = ("按机理", body)

    # ---------- prevention stages (batch 2: qualitative grouping, all inference)
    pmap = prevention.load()
    groups = prevention.by_stage(pmap, vocab)
    sect = []
    for sid, ms in groups.items():
        items = []
        for mid, why in sorted(ms, key=lambda x: -st["mechanisms"].get(x[0], 0)):
            n = st["mechanisms"].get(mid, 0)
            cnt = f'<a href="list.html?mechanism={mid}">召回 {n} 条</a>' if n else '<span class="muted">2020 年起没有召回</span>'
            items.append(f'<li><strong>{e(zh(vocab, "mechanisms", mid))}</strong>（{cnt}）：{e(why)}</li>')
        sect.append(f'<h3>{e(zh(vocab, "prevention_stages", sid))}</h3><ul>{"".join(items) or "<li class=muted>没有对应的机理</li>"}</ul>')
    body = f"""<div class="infer"><h2>推断<span class="badge">推断</span></h2>
<p>整页是按失效机理归纳的一般性推断，不是对任何一家公司召回原因的说明，也不来自召回原文。只做定性归组：每个预防环节下列出相关的失效机理；
括号里的召回条数是事实层的召回次数（点进去是召回列表），不表示这个环节能拦住多少，也不给比例。一个机理可以出现在几个环节下。</p>
<p class="muted">对应表：rules/prevention_map.json（版本 {e(pmap['version'])}，{'定稿' if pmap['status'] == 'final' else '草稿'}）。预防环节固定 8 个（方案 3.4）。</p>
{''.join(sect)}</div>"""
    pages["prevention.html"] = ("预防环节（推断）", body)

    # ---------- risk cards (batch 3: facts generated from data; inference kept apart and marked)
    pmap_by_mech = {m["mechanism"]: m for m in pmap["map"]}
    card_list = cardmod.load()
    srcrows = cardmod.source_rows()
    rec_by_no = {r["recall_number"]: r for r in rows}
    card_data = []
    idx_rows = []
    for c in card_list:
        f = cardmod.facts(c, rows, vocab, as_of)
        card_data.append(f)
        title = f"{zh(vocab, 'categories', c['row'])} × {zh(vocab, 'mechanisms', c['family'])}"
        tier_zh = "完整版" if c["tier"] == "full" else "简版"
        idx_rows.append([f'<a href="card-{c["id"]}.html">{e(title)}</a>', tier_zh, f'<a href="list.html?row={c["row"]}&amp;family={c["family"]}">{f["n"]}</a>',
                         "、".join(f["threshold"]), len(f["deaths"]), len(f["injuries"]), len(f["events"])])
        yrs = f["years"]
        yhead = [f"{y}{'*' if y in f['partial_years'] else ''}" for y in yrs]
        def rec_line(n, with_injury=False):
            r = rec_by_no[n]
            a = r["attributes"]
            units = fmt(a["units_us"]) if a["units_us"] is not None else "未披露"
            flags = "、".join(x for x, k in (("报告死亡", "death_reported"), ("报告伤害", "injury_reported"), ("原文报告危害事件发生", "hazard_event_reported")) if a.get(k)) or "都没有"
            inj = (f'<div class="muted">{flags}。伤害说明原文：“{e(r["injuries_text"])}”</div>') if with_injury else ""
            return (f'<li>{r["recall_date"]} · {r["recall_number"]} · <a href="{e(r["url"])}">{e(r["title"])}</a>'
                    f'<div class="muted">公司：{e("；".join(r["companies"])) or "接口记录没有公司名"}　美国 Units：{units}　产品：{e(r["product_name"])}</div>{inj}</li>')
        parts = [f"""<div class="fact"><h2>事实区</h2>
<p>2020-01-01 起，矩阵行“{e(zh(vocab, 'categories', c['row']))}”共 {f['row_n']} 条召回，其中 <strong>{f['n']}</strong> 条计入机理族“{e(zh(vocab, 'mechanisms', c['family']))}”
（<a href="list.html?row={c['row']}&amp;family={c['family']}">召回列表</a>）。达到门槛的依据：{e('、'.join(f['threshold']))}（门槛是“≥5 条，或报告死亡或报告伤害”，满足一项即可，D-19）。数字是召回次数，不是风险率。</p>
<h3>逐年召回次数</h3>{table(['年份'] + yhead, [['本格召回'] + [f['per_year'][str(y)] for y in yrs], ['三年滚动合计'] + [f['rolling'].get(str(y), '—') for y in yrs]], tuple(range(1, len(yrs) + 1)))}
<p class="muted">带 * 的年份数据不完整（截至取数日）。三年滚动合计是截至该年的连续三年合计。</p>"""]
        if c["tier"] == "full":
            parts.append(f"""<h3>机理明细</h3><p class="muted">一条召回可计入本族下的多个机理。</p>
{table(['失效机理', '召回次数'], [[e(zh(vocab, 'mechanisms', m)), f'<a href="list.html?mechanism={m}">{n}</a>'] for m, n in f['mechanisms'].items()], (1,))}
<h3>品类分布</h3>{table(['主品类', '召回次数'], [[e(zh(vocab, 'categories', k)), n] for k, n in f['subcategories'].items()], (1,))}
<h3>危害后果</h3><p class="muted">一条召回可有多个危害后果。</p>{table(['危害后果', '召回次数'], [[e(zh(vocab, 'hazards', k)), n] for k, n in f['hazards'].items()], (1,))}""")
        else:
            parts.append("<h3>机理明细</h3><p>" + "；".join(f'{e(zh(vocab, "mechanisms", m))} {n} 条' for m, n in f["mechanisms"].items()) + '。<span class="muted">一条召回可计入多个机理。</span></p>')
        parts.append(f"""<h3>召回原文引用的法规</h3><p class="muted">只按召回危害原文写到的法规归类；“原文未写明法规”不等于没有适用的强制标准。一条召回可有多个。</p>
{table(['法规 / 标准', '召回次数'], [[e(zh(vocab, 'regulations', k)), n] for k, n in f['regulations'].items()], (1,))}""")
        if c["tier"] == "full":
            head = (f"<h3>伤害、死亡和危害事件报告</h3><p class=\"muted\">报告死亡 {len(f['deaths'])} 条；报告伤害 {len(f['injuries'])} 条（含报告死亡的）；"
                    f"原文报告危害事件发生 {len(f['events'])} 条（含报告伤害的，也含只写了孩子窒息、吞下部件、着火等而没写受伤的；不进写卡门槛，D-21）。都按召回公告的伤害说明判定，原文照录。</p>")
            if f["events"]:
                parts.append(head + "<ul>" + "".join(rec_line(n, True) for n in f["events"]) + "</ul>")
            else:
                parts.append(head + "<p>本格召回的伤害说明都没有报告死亡、伤害或危害事件发生。</p>")
        else:
            parts.append(f"<p>报告死亡 {len(f['deaths'])} 条；报告伤害 {len(f['injuries'])} 条（含报告死亡的）；原文报告危害事件发生 {len(f['events'])} 条（含报告伤害的，不进门槛，D-21）。按召回公告的伤害说明判定。</p>")
        parts.append(f"""<h3>典型召回（{len(f['typical'])} 条）</h3><p class="muted">按固定规则选：先报告死亡的，再报告伤害的，再按已披露的美国 Units 从大到小，再按日期从近到远。每条链接 CPSC 公告原文。</p>
<ul>{''.join(rec_line(n) for n in f['typical'])}</ul>""")
        items = "".join(f'<li>{e(it["text"])}<div class="muted">出处 <a href="{e(cardmod.source_url(srcrows.get(it["src"])))}">{e(it["src"])}</a>（{SRC_KIND.get(it["src"][:3], "CPSC 官方页面")}）原句：“{e(it["quote"])}”</div></li>' for it in c["facts"])
        notes = "".join(f'<p class="muted">{e(n)}</p>' for n in c["notes"])
        parts.append(f"<h3>法规和测试方法</h3><ul>{items}</ul>{notes}<p class=\"muted\">完整来源登记见 <a href=\"{REPO_URL}/blob/main/sources.md\">sources.md</a>。</p></div>")
        stage_items = []
        for mid in f["mechanisms"]:
            pm = pmap_by_mech.get(mid)
            if pm:
                stage_items.append(f'<li><strong>{e(zh(vocab, "mechanisms", mid))}</strong><ul>' + "".join(f'<li>{e(zh(vocab, "prevention_stages", x["stage"]))}：{e(x["why"])}</li>' for x in pm["stages"]) + "</ul></li>")
        causes = ("<h3>常见根因</h3><ul>" + "".join(f"<li>{e(x)}</li>" for x in c["causes"]) + "</ul>") if c["causes"] else ""
        parts.append(f"""<div class="infer"><h2>推断<span class="badge">推断</span></h2><p>{cardmod.INFER_LEAD}不来自召回原文。</p>
<h3>该在哪个预防环节拦住</h3><p class="muted">取自预防环节对应表（rules/prevention_map.json），只列本格出现过的机理。</p><ul>{''.join(stage_items)}</ul>{causes}</div>""")
        pages[f"card-{c['id']}.html"] = (f"风险卡：{title}（{tier_zh}）", "".join(parts))
    body = f"""<p>每张风险卡对应矩阵里的一个格子（类目族 × 机理族，儿童睡衣单独一行）。写卡门槛（D-19）：格子 ≥{cardmod.MIN_RECALLS} 条召回，或其中有召回报告死亡或报告伤害；
低于门槛的机理只进召回列表。分档（D-20）：完整版写统计和逐年数字、机理明细、品类分布、危害后果、召回原文引用的法规、伤害和死亡报告原文、典型召回 5 条、法规和测试方法、预防环节和常见根因推断；简版写统计和逐年数字、机理明细、召回原文引用的法规、伤害和死亡条数、典型召回 3 条、法规和测试方法、预防环节推断。</p>
<p>每张卡上半部是事实区（数字由分类结果自动生成，每条召回链接 CPSC 公告，每条法规附 CPSC 官方页面原句）；下半部是推断区，单独底色，标“推断”，不出现公司名。</p>
{table(['风险卡', '档次', '召回次数', '达到门槛的依据', '报告死亡', '报告伤害', '原文报告危害事件发生'], sorted(idx_rows, key=lambda x: (x[1] != '完整版', -int(re.sub(r'<[^>]+>', '', str(x[2]))))), (2, 4, 5, 6))}
<p class="muted">三个标记都按召回公告的伤害说明判定。“原文报告危害事件发生”指原文写了危害真的发生过（如孩子窒息、吞下部件、被卡住、产品着火），不论有没有受伤；孩子把部件放进嘴里不算（D-22）；它和伤害、死亡并列展示，<strong>不进写卡门槛</strong>（D-21）。</p>
<h2>接近门槛观察清单</h2><p class="muted">未达门槛、但条数差 1 条（D-22），或有召回原文报告危害事件发生（D-21）的格子。只观察，不写卡。</p>
{table(['格子', '召回次数', '列入原因'], [[f'<a href="list.html?row={w["row"]}&amp;family={w["family"]}">{e(zh(vocab, "categories", w["row"]))} × {e(zh(vocab, "mechanisms", w["family"]))}</a>', w['n'], e('；'.join(w['why']))] for w in cardmod.watch_list(rows)], (1,)) if cardmod.watch_list(rows) else '<p>目前没有。</p>'}
{('<p><strong>达到门槛、还没写卡的格子：</strong>' + '；'.join(f"{e(zh(vocab, 'categories', k[0]))} × {e(zh(vocab, 'mechanisms', k[1]))}（{n} 条）" for kind, k, n in cardmod.threshold_warnings(card_list, rows) if kind == 'missing') + '。下一批补写。</p>') if any(w[0] == 'missing' for w in cardmod.threshold_warnings(card_list, rows)) else ''}
{('<p><strong>已低于门槛的卡：</strong>' + '；'.join(f"{e(zh(vocab, 'categories', k[0]))} × {e(zh(vocab, 'mechanisms', k[1]))}（{n} 条）" for kind, k, n in cardmod.threshold_warnings(card_list, rows) if kind == 'below') + '。下一批复核。</p>') if any(w[0] == 'below' for w in cardmod.threshold_warnings(card_list, rows)) else ''}
<p class="muted">历史参照（2010–2019 年同类召回，单独计数、不进主矩阵）方案里留了位置，这一批没有做。</p>"""
    pages["cards.html"] = ("风险卡", body)
    (OUT / "data" / "cards.json").write_text(json.dumps(card_data, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------- list (data + JS filters)
    lite = []
    for r in rows:
        lite.append({k: r[k] for k in ("recall_number", "recall_date", "calendar_year", "title", "url", "product_name", "companies",
                                         "manufacturer_countries", "category", "subcategory", "display_row", "cross_scope", "category_evidence",
                                         "category_decided_by", "hazard_text", "injuries_text")}
                    | {"mechanisms": [{"id": m["id"], "family": m["family"], "quote": m["quote"], "source": m["source"]} for m in r["mechanisms"]],
                       "hazards": [h["id"] for h in r["hazards"]],
                       "regulations": [{"id": x["id"], "quote": x["quote"], "source": x["source"]} for x in r["regulations"]],
                       "units_us": r["attributes"]["units_us"], "units_raw": r["attributes"]["units_raw"],
                       "flags": [x for x, k in (("报告死亡", "death_reported"), ("报告伤害", "injury_reported"), ("原文报告危害事件发生", "hazard_event_reported")) if r["attributes"].get(k)]})
    labels = {k: {i: v.get("zh", i) for i, v in vocab[k].items()} for k in ("categories", "mechanisms", "hazards", "regulations")}
    labels["mechanisms"]["unclassified"] = "待归类"
    (OUT / "data" / "recalls.json").write_text(json.dumps({"recalls": lite, "labels": labels}, ensure_ascii=False), encoding="utf-8")
    body = """<p class="muted">每条召回链接到 CPSC 官方公告。点“依据”看每个标签摘自召回原文的那句话；“人工覆盖”表示规则判不准、在覆盖表里人工判定的。
一条召回可计入多个机理。</p>
<div class="filters">类目 <select id="f-cat"></select> 矩阵行 <select id="f-row"></select> 机理族 <select id="f-family"></select>
机理 <select id="f-mech"></select> 法规 <select id="f-reg"></select> 年份 <select id="f-year"></select> <span id="count" class="muted"></span></div>
<table id="list"><thead><tr><th>召回日期</th><th>编号</th><th>标题 / 产品</th><th>类目</th><th>失效机理</th><th>法规</th><th class="num">美国 Units</th><th>公司 / 产地</th></tr></thead><tbody></tbody></table>
<script>
(async function(){
const d=await (await fetch('data/recalls.json')).json();const L=d.labels;const R=d.recalls;
const esc=s=>(s==null?'':String(s)).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const q=new URLSearchParams(location.search);
function opts(id,pairs,key){const s=document.getElementById(id);s.innerHTML='<option value="">全部</option>'+pairs.map(([v,t])=>`<option value="${esc(v)}">${esc(t)}</option>`).join('');if(q.get(key))s.value=q.get(key);s.onchange=draw;}
const uniq=a=>[...new Set(a)];
opts('f-cat',[['apparel',L.categories.apparel],['textile_toy',L.categories.textile_toy],['home_textile',L.categories.home_textile]],'category');
opts('f-row',['row-child-sleepwear','row-apparel-other','row-textile-toy','row-home-textile'].map(r=>[r,L.categories[r]]),'row');
opts('f-family',uniq(R.flatMap(r=>r.mechanisms.map(m=>m.family)).filter(Boolean)).sort().map(f=>[f,L.mechanisms[f]]),'family');
opts('f-mech',uniq(R.flatMap(r=>r.mechanisms.map(m=>m.id))).sort().map(m=>[m,L.mechanisms[m]||m]),'mechanism');
opts('f-reg',uniq(R.flatMap(r=>r.regulations.map(x=>x.id))).sort().map(x=>[x,L.regulations[x]||x]),'regulation');
opts('f-year',uniq(R.map(r=>r.calendar_year)).sort().map(y=>[y,y]),'year');
function draw(){const v=id=>document.getElementById(id).value;
const rows=R.filter(r=>(!v('f-cat')||r.category==v('f-cat'))&&(!v('f-row')||r.display_row==v('f-row'))&&(!v('f-family')||r.mechanisms.some(m=>m.family==v('f-family')))
&&(!v('f-mech')||r.mechanisms.some(m=>m.id==v('f-mech')))&&(!v('f-reg')||r.regulations.some(x=>x.id==v('f-reg')))&&(!v('f-year')||String(r.calendar_year)==v('f-year')))
.sort((a,b)=>a.recall_date<b.recall_date?1:-1);
document.getElementById('count').textContent=rows.length+' 条';
document.querySelector('#list tbody').innerHTML=rows.map(r=>{
const mech=r.mechanisms.map(m=>`<span class="tag">${esc(L.mechanisms[m.id]||m.id)}</span>${m.source=='override'?'<span class="muted">（人工覆盖）</span>':''}`).join('');
const reg=r.regulations.map(x=>`<span class="tag">${esc(L.regulations[x.id]||x.id)}</span>`).join('');
const ev=r.mechanisms.filter(m=>m.quote).map(m=>`<li>${esc(L.mechanisms[m.id])}：“${esc(m.quote)}”</li>`).join('')+r.regulations.filter(x=>x.quote).map(x=>`<li>${esc(L.regulations[x.id])}：“${esc(x.quote)}”</li>`).join('')
+(r.category_evidence&&r.category_evidence.quote?(r.category_evidence.field=='url'?`<li>类目（规则，依据是公告链接里的文字，不是正文原句）：${esc(r.category_evidence.quote)}</li>`:`<li>类目（${r.category_decided_by=='override'?'人工覆盖':'规则'}）：“${esc(r.category_evidence.quote)}”</li>`):'');
return `<tr><td>${r.recall_date}</td><td>${r.recall_number}</td><td><a href="${esc(r.url)}">${esc(r.title)}</a><div class="muted">${esc(r.product_name)}</div>
<details><summary>依据</summary><ul>${ev}</ul><div class="muted">伤害报告：${esc(r.injuries_text)}</div><div class="muted">标记：${esc(r.flags.join('、')||'没有报告死亡、伤害或危害事件发生')}</div></details></td>
<td>${esc(L.categories[r.category])}<div class="muted">${esc(L.categories[r.subcategory])}${r.cross_scope?'；含范围外产品，Units 未拆分':''}</div></td>
<td>${mech}</td><td>${reg}</td><td class="num">${r.units_us==null?'<span class="muted">未披露</span>':r.units_us.toLocaleString()}</td>
<td>${esc(r.companies.join('；'))}<div class="muted">${esc(r.manufacturer_countries.join('、'))}</div></td></tr>`}).join('');}
draw();})();
</script><noscript>召回列表需要浏览器开启 JavaScript；原始数据在 data/recalls.json。</noscript>"""
    pages["list.html"] = ("召回列表", body)

    # ---------- method
    filt = json.loads(scope.RULES.read_text(encoding="utf-8"))
    ovs = json.loads(scope.OVERRIDES.read_text(encoding="utf-8"))["overrides"]
    covs = json.loads(classify.OVERRIDES.read_text(encoding="utf-8"))["overrides"]
    window = [s for s in scope_rows if not s["in_scope"] and s["decided_by"] == "rule"
              and any(x["rule"] == "EX-WINDOW-1" for x in s["exclude_hits"])]
    recs = {r["recall_id"]: r for r in C.read_jsonl(C.RECALLS)}
    window_ov = [s["recall_number"] for s in scope_rows if not s["in_scope"] and s["decided_by"] == "override"
                 and any(x["rule"] == "EX-WINDOW-1" for x in s["exclude_hits"])]
    n_cord = sum(1 for s in window if re.search(r"\bcords?\b", " ".join(h.get("name") or "" for h in recs[s["recall_id"]].get("hazards") or []), re.I))
    exc_count = {}
    for s in scope_rows:
        if not s["in_scope"] and s["exclude_hits"]:
            exc_count[s["exclude_hits"][0]["rule"]] = exc_count.get(s["exclude_hits"][0]["rule"], 0) + 1
    exc_reason = {x["id"]: x["reason"] for x in filt["exclude"]}
    cross_note = {"24-737": ("角色扮演服装套装（服装·儿童日装）", "史莱姆蛋"), "25-473": ("附带的床围（家纺·婴儿床品）", "婴儿躺椅"),
                  "26-561": ("毛绒熊（纺织玩具·毛绒）", "娃娃推车套装里的塑料件")}
    cross = [{"recall_number": r["recall_number"], "in": cross_note.get(r["recall_number"], ("", ""))[0],
              "out": cross_note.get(r["recall_number"], ("", ""))[1] or "见覆盖表理由", "units": r["attributes"]["units_us"]}
             for r in rows if r["cross_scope"]]
    gk = gold.summary()
    gd = gold.compare(scope_rows=scope_rows, classified=rows)
    aud = [audit.summarize(json.loads(p.read_text(encoding="utf-8")), scope_rows) for p in sorted(audit.AUDIT_DIR.glob("*.json"))]
    dist = json.loads((C.REPORTS / "distribution-1a.json").read_text(encoding="utf-8"))
    t = quarantine.THRESHOLDS
    body = f"""<h2>收录口径：纺织相关消费品</h2>
<p>2020-01-01 起（决定 D-01）。服装（含帽、袜、手套、围嘴、包、服装套装里的首饰配件，以及婴儿软背带和背巾）、纺织玩具（毛绒玩具、布娃娃、布书和布艺早教玩具、儿童游戏帐篷）、
家纺（床品、毯、婴儿床品、地毯和布艺窗帘、睡袋、宠物床、电热家纺、隔热手套和微波碗垫等其他家纺）。排除鞋类、婴儿躺椅和婴儿窝、卷帘和百叶窗饰、床垫本体、家具。
决定出处：D-04、D-05、D-08、D-17（<a href="{REPO_URL}/blob/main/docs/decisions.md">决策日志</a>）。电热、电池等非纺织材料机理也计入总数（D-05）。</p>
<h2>已排除：卷帘和百叶窗饰（D-17）</h2>
<p>共 <strong>{len(window)}</strong> 条，按决定 D-17 不收。其中 <strong>{n_cord}</strong> 条的危害原文写到了拉绳（cord）。
排除规则 EX-WINDOW-1 在产品名里命中 {len(window) + len(window_ov)} 条，多出的 {len(window_ov)} 条（{', '.join(window_ov) or '无'}）是百叶窗外置电池包，按人工覆盖 OV-014 作电子配件排除，不计入这里。</p>
{table(['召回日期', '编号', '产品'], [[recs[s['recall_id']]['recall_date'], s['recall_number'], e(' | '.join(p.get('name') or '' for p in recs[s['recall_id']]['products']))] for s in window])}
<h2>其他排除规则命中条数</h2><p class="muted">产品名里命中排除词的未收录记录，按第一条命中的排除规则计（多数本来就不含纺织词）。</p>
{table(['规则', '理由', '条数'], [[k, e(exc_reason.get(k, '')), n] for k, n in sorted(exc_count.items())], (2,))}
<h2>计数口径（方案第 4 节）</h2><ul>
<li>召回总数按不同的 RecallID 计；每条召回只进一个类目（服装 &gt; 纺织玩具 &gt; 家纺，人工覆盖表可改并写理由），三类相加等于总数。</li>
<li>失效机理、危害后果、法规按“任一标签”计数，相加大于总数；这些视图只显示召回次数，不显示 Units。</li>
<li>矩阵行按主品类（儿童睡衣单独一行，D-16），列按机理族；行尾显示该行召回数，不显示行合计。</li>
<li>Units 只在总数和类目层面加总；解析不了美国数量的记“未披露”，不估算。跨类召回不拆分 Units，并在列表里标出。</li>
<li>年份默认日历年；财年按召回编号前两位。</li></ul>
<h3>跨类召回（同一召回里有范围外产品，{len(cross)} 条）</h3><p class="muted">按范围内产品归类；Units 是 CPSC 给的整条召回合计，不拆分、不估算。</p>
{table(['编号', '范围内按什么归', '范围外的部分', '美国 Units（整条）'], [[c['recall_number'], e(c['in']), e(c['out']), fmt(c['units']) if c['units'] is not None else '未披露'] for c in cross], (3,))}
<h2>筛选规则（{e(filt['version'])}，冻结于 {e(filt['frozen'])}）</h2>
<p>先看产品名；产品名没有命中时看描述前两句；再看链接；标题只作辅助，标题单独命中不收录，只进复看清单（R-02，findings-1a 第 1 条）。
收录规则 {len(filt['include'])} 组，排除规则 {len(filt['exclude'])} 组，规则原文见 <a href="{REPO_URL}/blob/main/rules/filter.json">rules/filter.json</a>。
仅标题命中、待复看的：{', '.join(s['recall_number'] for s in scope_rows if s['title_only_hit']) or '无'}。</p>
<h2>人工覆盖表（收录与类目，{len(ovs)} 条）</h2>
{table(['编号', '召回', '判定', '理由'], [[o['id'], o['recall_number'], '收' if o['decision'] == 'include' else '不收', e(o['reason'])] for o in ovs])}
<h2>人工覆盖表（分类标签，{len(covs)} 条）</h2>
{table(['编号', '召回', '理由'], [[o['id'], o['recall_number'], e(o['reason'])] for o in covs])}
<h2>金标准集</h2><p>{sum(gk.values())} 条：正例 {gk.get('positive', 0)}、负例 {gk.get('negative', 0)}、边界例 {gk.get('boundary', 0)}。
当前规则复现结果：{'全部复现' if not gd else f'{len(gd)} 处不一致'}。每条写了判定理由和依据原文（<a href="{REPO_URL}/blob/main/golden/gold-1b.jsonl">golden/gold-1b.jsonl</a>）。</p>
<h2>漏检审计</h2>
{table(['日期', '抽样时未收录', '现在未收录', '随机层样本', '随机层漏收', '风险层样本', '风险层漏收（已补）', '漏检率估计'], [[a['date'], a['out_of_scope_records'], a.get('out_of_scope_records_now', '—'), a['random']['n'], len(a['random']['missed']), a['risk']['n'], (str(len(a['risk']['missed'])) + ('：' + '、'.join(a['risk']['missed']) if a['risk']['missed'] else '')), (f"上限约 {a['estimate']['upper_95_rule_of_three']:.1%}（95%，3/n）" if a['estimate']['upper_95_rule_of_three'] is not None else f"{a['estimate']['rate']:.1%}")] for a in aud], (1, 2, 3, 4, 5))}
<p class="muted">风险层的 3 条是抽样后按 D-17（婴儿背带、背巾）和 D-18（The FORT 儿童游戏帐篷）改判为应收的，都已收录。随机层 200 条没有一条后来被收录。</p>
<p class="muted">风险层从含 fabric、cotton、polyester、textile、sewn、stuffed、fleece、knit 的未收录记录里抽，只用来找规则缺口，不用来估算比例。漏检率估计超过 {audit.MAX_RATE:.0%} 时，下一批先修筛选规则。</p>
<h2>自动更新的隔离条件（初始值）</h2><ul>
<li>全量记录数少于上次的 {t['drop_ratio']:.0%}（全量取数这一步就停下，什么都不写，也开 Q1 issue）</li><li>单次新增 2020 年起的记录超过 {t['new_records']} 条（变更日志只存 2020 年起的记录，D-14），或本项目范围内新增超过 {t['new_scope']} 条</li>
<li>任一类目占比变化超过 {t['share_pp']} 个百分点</li><li>已发布记录的类目或机理标签发生变化</li>
<li>新增范围内记录里待归类的超过 {t['unclassified_ratio']:.0%}，且至少 {t['unclassified_min']} 条</li></ul>
<p class="muted">任一触发：不提交、不部署，按条件各开一个 issue（同一条件未解决前只追加评论）。人看过 issue 以后，手动运行工作流并填 accept（如 Q4），只对这一次放行这一条件。</p>
<p class="muted">阈值校准（3.6.3）：按 1a 全量数据核对后维持初始值。2020 年起每年约 220–580 条全接口召回（2026 年 576 条，约每周 11 条），本项目范围每年 11–48 条，初始阈值不会被正常的每周增量触发。</p>
<h2>待归类</h2><p>{', '.join(st['unclassified']) or '目前没有待归类的召回。'}</p>
<h2>数据问题（警告，不阻止上线）</h2>
{table(['问题', '条数（2020 年起全接口）'], [[e(k), v] for k, v in dist.get('data_issue_counts', {}).items()], (1,))}
<h2>来源</h2><p>召回数据：CPSC 召回接口（SR-04）。法规出处：cpsc.gov 企业指引页（SR-05 至 SR-16）、eCFR 法规正文（EC-xxxx，D-23）、美国法典和联邦公报（US-1278a、FR-2026-12695，D-24）。完整来源登记见 <a href="{REPO_URL}/blob/main/sources.md">sources.md</a>。</p>"""
    pages["method.html"] = ("口径与数据质量", body)

    for name, (title, b) in pages.items():
        (OUT / name).write_text(page(name, title, b, as_of), encoding="utf-8")
    (OUT / "data" / "stats.json").write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    return pages, st


def main():
    pages, st = build()
    print(f"site: {len(pages)} pages -> {OUT.relative_to(C.ROOT)}; total {st['total']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
