"""Static SVG charts for the dashboard (standard library only).

Colors: the first three categorical slots of the reference palette (validated all-pairs in light mode);
light and dark steps through the page stylesheet (site_style.py, D-26): each mark carries a class (s0-s2, t1, t2,
grid, ev, hatch) and the stylesheet sets its color; the attribute colors stay as the fallback. Identity is never color alone: stacked charts have a legend
and the per-year numbers sit in a table under each chart. Each bar carries a <title> tooltip.
Bars whose window ends in a partial year are drawn with a hatch and named in the caption.
"""
from __future__ import annotations

import html

SERIES = ["#257de0", "#f47230", "#00b894"]
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
EVENT = "#444444"


def _e(x):
    return html.escape(str(x))


def _nice_max(v):
    if v <= 5:
        return 5
    for step in (5, 10, 20, 25, 50, 100, 200, 250, 500):
        if v <= step * 5:
            return -(-v // step) * step
    return v


def _defs(uid):
    return (f'<defs><pattern id="hatch-{uid}" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">'
            f'<rect class="hatchbg" width="6" height="6" fill="#ffffff" fill-opacity="0.0"/><line class="hatch" x1="0" y1="0" x2="0" y2="6" stroke="#ffffff" stroke-width="2.2"/></pattern></defs>')


def stacked_bars(uid, years, series, names, partial=(), events=(), title="", height=230, width=560):
    """series: list of {year(str): value}, same order as names. events: list of (year, id, label)."""
    pad_l, pad_r, pad_t, pad_b = 36, 10, 22, 26
    pw, ph = width - pad_l - pad_r, height - pad_t - pad_b
    totals = {y: sum(s.get(str(y), 0) for s in series) for y in years}
    ymax = _nice_max(max(totals.values() or [0]))
    n = max(len(years), 1)
    slot = pw / n
    bw = min(46, slot * 0.6)
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{_e(title)}" xmlns="http://www.w3.org/2000/svg">',
           _defs(uid)]
    for k in range(0, 6):
        v = ymax * k / 5
        y = pad_t + ph - ph * k / 5
        out.append(f'<line class="grid" x1="{pad_l}" x2="{width - pad_r}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(f'<text x="{pad_l - 6}" y="{y + 4:.1f}" font-size="11" fill="{TEXT2}" class="t2" text-anchor="end">{int(v)}</text>')
    for i, yr in enumerate(years):
        x = pad_l + slot * i + (slot - bw) / 2
        base = pad_t + ph
        for j, s in enumerate(series):
            v = s.get(str(yr), 0)
            if not v:
                continue
            h = ph * v / ymax
            top = base - h
            out.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(h - 2, 0.5):.1f}" fill="{SERIES[j % len(SERIES)]}" class="s{j % len(SERIES)}">'
                       f'<title>{_e(yr)} {_e(names[j])}：{v}</title></rect>')
            if yr in partial:
                out.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(h - 2, 0.5):.1f}" fill="url(#hatch-{uid})" class="hatchbg"/>')
            base = top
        out.append(f'<text x="{x + bw / 2:.1f}" y="{base - 5:.1f}" font-size="11" fill="{TEXT}" class="t1" text-anchor="middle">{totals[yr]}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{pad_t + ph + 16:.1f}" font-size="11" fill="{TEXT2}" class="t2" text-anchor="middle">{_e(yr)}{"*" if yr in partial else ""}</text>')
    out += _events(events, years, pad_l, slot, pad_t, ph, bw)
    out.append("</svg>")
    legend = "".join(f'<span style="margin-right:14px;font-size:13px"><span class="sw s{j}" style="display:inline-block;width:10px;height:10px;background:{SERIES[j]};border-radius:2px;margin-right:4px"></span>{_e(nm)}</span>'
                     for j, nm in enumerate(names))
    return f'<div class="chart"><div class="legend">{legend}</div>{"".join(out)}</div>'


def _events(events, years, pad_l, slot, pad_t, ph, bw):
    """Dashed marker in the gap just left of the bar of the year the event falls in."""
    out = []
    for yr, eid, label in events:
        if yr not in years:
            continue
        i = years.index(yr)
        x = pad_l + slot * i + (slot - bw) / 2 - 5
        out.append(f'<line class="ev" x1="{x:.1f}" x2="{x:.1f}" y1="{pad_t - 4}" y2="{pad_t + ph}" stroke="{EVENT}" stroke-width="1.2" stroke-dasharray="3 3">'
                   f'<title>{_e(eid)}：{_e(label)}</title></line>')
        out.append(f'<text x="{x + 2:.1f}" y="{pad_t - 7}" font-size="10" fill="{EVENT}" class="ev">{_e(eid)}</text>')
    return out


def mini_bars(uid, years, values, title, partial=(), events=(), height=130, width=250):
    """One series, its own y scale (the caller says so on the page)."""
    pad_l, pad_r, pad_t, pad_b = 26, 6, 38, 22
    pw, ph = width - pad_l - pad_r, height - pad_t - pad_b
    vmax = _nice_max(max([values.get(str(y), 0) for y in years] or [0]))
    n = max(len(years), 1)
    slot = pw / n
    bw = min(26, slot * 0.6)
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" role="img" aria-label="{_e(title)}" xmlns="http://www.w3.org/2000/svg">', _defs(uid),
           f'<text x="4" y="14" font-size="12" font-weight="600" fill="{TEXT}" class="t1">{_e(title)}</text>',
           f'<line class="grid" x1="{pad_l}" x2="{width - pad_r}" y1="{pad_t + ph}" y2="{pad_t + ph}" stroke="{GRID}"/>',
           f'<text x="{pad_l - 4}" y="{pad_t + 4}" font-size="10" fill="{TEXT2}" class="t2" text-anchor="end">{vmax}</text>',
           f'<line class="grid" x1="{pad_l}" x2="{width - pad_r}" y1="{pad_t}" y2="{pad_t}" stroke="{GRID}" stroke-dasharray="2 3"/>']
    for i, yr in enumerate(years):
        v = values.get(str(yr), 0)
        x = pad_l + slot * i + (slot - bw) / 2
        h = ph * v / vmax if vmax else 0
        if v:
            out.append(f'<rect x="{x:.1f}" y="{pad_t + ph - h:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{SERIES[0]}" class="s0" rx="2"><title>{_e(yr)}：{v}</title></rect>')
            if yr in partial:
                out.append(f'<rect x="{x:.1f}" y="{pad_t + ph - h:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="url(#hatch-{uid})" class="hatchbg"/>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{pad_t + ph - h - 3:.1f}" font-size="10" fill="{TEXT}" class="t1" text-anchor="middle">{v}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{pad_t + ph + 13:.1f}" font-size="10" fill="{TEXT2}" class="t2" text-anchor="middle">{str(yr)[2:]}{"*" if yr in partial else ""}</text>')
    out += _events(events, years, pad_l, slot, pad_t, ph, bw)
    out.append("</svg>")
    return "".join(out)
