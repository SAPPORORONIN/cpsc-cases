"""Stylesheet for the static dashboard (D-26: visual only, no content change).

Inlined into every page by build_site.py, so the site makes no extra request: system font stack, no web fonts,
no front-end library, no CDN. Light and dark follow the reader's system setting (prefers-color-scheme).
Chart colors are the first three categorical slots of the reference palette, light and dark steps
(validated for adjacent pairs on #ffffff and #191919); charts.py gives each SVG mark a class that maps here.
Text and link colors meet WCAG AA (4.5:1) on their surfaces; see tests/test_site_style.py.
"""

TOKENS = {
    "light": {
        "bg": "#f4f5f7", "surface": "#ffffff", "surface2": "#f7f8fa", "border": "#e3e6eb", "border2": "#cfd4dc",
        "text": "#16191f", "text2": "#555d6b", "text3": "#5f6774", "link": "#1a56b8", "brand": "#1f3a5f",
        "brand2": "#2b5286", "hi": "#e6eef9", "hitext": "#123a73", "tag": "#eef1f6", "tagtext": "#2d3a4f",
        "notice": "#fff7e5", "noticeline": "#e2a72e", "noticetext": "#4a3608",
        "infer": "#f5f2fd", "inferline": "#cbbef3", "infertext": "#2d2250", "badge": "#5b3fd6",
        "focus": "#2f6fe0", "s1": "#257de0", "s2": "#f47230", "s3": "#00b894", "grid": "#e8eaee", "ev": "#4a4f58",
        "cell0": "#687080", "hover": "#f3f7fc",
    },
    "dark": {
        "bg": "#101216", "surface": "#191b20", "surface2": "#1f2228", "border": "#2b2f37", "border2": "#3a3f49",
        "text": "#eceef2", "text2": "#a4abb7", "text3": "#9aa1ad", "link": "#8ab4ff", "brand": "#132238",
        "brand2": "#1c3352", "hi": "#1d2f4b", "hitext": "#cfe0ff", "tag": "#262a32", "tagtext": "#d3d8e1",
        "notice": "#2a2312", "noticeline": "#b98a26", "noticetext": "#f1e2bd",
        "infer": "#211c33", "inferline": "#4a3f73", "infertext": "#e4ddfa", "badge": "#6a4ce2",
        "focus": "#8ab4ff", "s1": "#338ced", "s2": "#e76624", "s3": "#00a888", "grid": "#2c3038", "ev": "#b5bac3",
        "cell0": "#8b919b", "hover": "#1b2331",
    },
}


def _vars(mode):
    return ";".join(f"--{k}:{v}" for k, v in TOKENS[mode].items())


CSS = (
    ":root{" + _vars("light") + ";color-scheme:light}"
    "@media (prefers-color-scheme:dark){:root{" + _vars("dark") + ";color-scheme:dark}}"
    """
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Noto Sans CJK SC","Source Han Sans SC","Microsoft YaHei",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--link);text-decoration:underline;text-decoration-color:var(--link);text-decoration-color:color-mix(in srgb,var(--link) 35%,transparent);text-underline-offset:2px}
a:hover{text-decoration-color:currentColor}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px;border-radius:3px}
strong{font-weight:650}
html{scroll-padding-top:64px}

header{background:linear-gradient(120deg,var(--brand),var(--brand2));color:#fff;padding:18px max(20px,calc((100% - 1180px)/2 + 24px)) 16px;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px}
header a{color:#fff;text-decoration:none;white-space:nowrap;font-weight:750;font-size:19px;letter-spacing:.06em;display:inline-flex;align-items:center;gap:10px}
header a::before{content:"";width:12px;height:12px;border-radius:3px;background:linear-gradient(135deg,#7fb2ff,#f9a06a);box-shadow:0 0 0 3px rgba(255,255,255,.14)}
header a:focus-visible{outline-color:#fff}
header .sub{color:rgba(255,255,255,.82);font-size:14px}

nav{position:sticky;top:0;z-index:10;background:var(--surface);background:color-mix(in srgb,var(--surface) 88%,transparent);-webkit-backdrop-filter:saturate(1.4) blur(10px);backdrop-filter:saturate(1.4) blur(10px);border-bottom:1px solid var(--border);padding:8px max(14px,calc((100% - 1180px)/2 + 18px));display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;white-space:nowrap}
nav::-webkit-scrollbar{display:none}
nav a{color:var(--text2);text-decoration:none;padding:6px 12px;border-radius:999px;font-size:14px;font-weight:500;flex:none}
nav a:hover{color:var(--text);background:var(--surface2)}
nav a.on{color:var(--hitext);background:var(--hi);font-weight:650}

main{max-width:1180px;margin:0 auto;padding:22px 24px 56px}
h1{font-size:28px;line-height:1.3;letter-spacing:-.01em;margin:6px 0 16px;font-weight:750}
h2{font-size:19px;line-height:1.4;margin:36px 0 10px;font-weight:700;display:flex;align-items:center;gap:10px}
h2::before{content:"";width:4px;height:1.05em;border-radius:2px;background:var(--brand2);flex:none}
h3{font-size:16px;margin:24px 0 8px;font-weight:650}
p{margin:10px 0}
ul{padding-left:1.3em;margin:8px 0 14px}li{margin:4px 0}li::marker{color:var(--text3)}
.muted{color:var(--text2);font-size:13.5px}

.notice{background:var(--notice);color:var(--noticetext);border:1px solid var(--noticeline);border:1px solid color-mix(in srgb,var(--noticeline) 45%,transparent);border-left:4px solid var(--noticeline);padding:10px 16px;border-radius:10px;font-size:14px;margin:0 0 8px}
.notice strong{color:inherit}

.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:12px;margin:16px 0 8px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:14px 18px 12px;box-shadow:0 1px 2px rgba(16,24,40,.04)}
.card:first-child{background:linear-gradient(135deg,var(--brand),var(--brand2));border-color:transparent}
.card:first-child .n,.card:first-child .l{color:#fff}
.card .n{font-size:30px;line-height:1.15;font-weight:750;color:var(--text);font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.card .l{font-size:13px;color:var(--text2);margin-top:4px}

.tbl{overflow-x:auto;margin:10px 0 20px;background:var(--surface);border:1px solid var(--border);border-radius:12px;box-shadow:0 1px 2px rgba(16,24,40,.04)}
table{border-collapse:collapse;font-size:14px;width:100%;font-variant-numeric:tabular-nums}
.tbl table{margin:0}
th,td{padding:8px 12px;min-width:3.6em;text-align:left;vertical-align:top;border-bottom:1px solid var(--border)}
tbody tr:last-child td{border-bottom:0}
th{background:var(--surface2);color:var(--text2);font-weight:600;font-size:13px;word-break:keep-all;line-height:1.45}
tbody tr:hover td{background:var(--hover)}
td.num,th.num{text-align:right}
.tag{display:inline-block;background:var(--tag);color:var(--tagtext);border-radius:999px;padding:0 8px;margin:1px 3px 1px 0;font-size:12px;line-height:1.7;text-decoration:none}
a.tag{white-space:nowrap;background:var(--surface);color:var(--link);border:1px solid var(--border2);border:1px solid color-mix(in srgb,var(--link) 40%,transparent);font-weight:650;margin-left:4px;line-height:1.55}
a.tag:hover{background:var(--link);color:var(--surface)}
.cell0{color:var(--cell0)}
.cell0,.cellhi,td > span[class=""]{white-space:nowrap}
.cellhi{display:inline-block;background:var(--hi);color:var(--hitext);font-weight:700;border-radius:999px;padding:0 8px}
.cellhi a:not(.tag){color:inherit}
td:has(> .cellhi){background:var(--hi)}td:has(> .cellhi) .cellhi{background:none;padding:0}
tbody tr:hover td:has(> .cellhi){background:var(--hi)}

details{margin-top:4px}
details summary{cursor:pointer;color:var(--link);font-size:13px;width:max-content}
details[open] summary{margin-bottom:4px}
details ul{background:var(--surface2);border-radius:8px;padding:8px 12px 8px 28px;margin:4px 0}

.filters{display:flex;flex-wrap:wrap;align-items:center;gap:8px 8px;background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:12px 14px;margin:14px 0;font-size:14px;color:var(--text2)}
.filters select{font:inherit;font-size:14px;color:var(--text);background-color:var(--surface2);border:1px solid var(--border2);border-radius:8px;padding:5px 30px 5px 10px;margin:0 10px 0 0;-webkit-appearance:none;appearance:none;background-image:linear-gradient(45deg,transparent 50%,var(--text2) 50%),linear-gradient(135deg,var(--text2) 50%,transparent 50%);background-position:calc(100% - 15px) 52%,calc(100% - 10px) 52%;background-size:5px 5px;background-repeat:no-repeat;cursor:pointer;max-width:100%}
.filters select:hover{border-color:var(--text3)}
#count{margin-left:auto;font-weight:600;color:var(--text)}
#list td:nth-child(1),#list td:nth-child(2){white-space:nowrap}
#list td:nth-child(3){min-width:240px}

.chart{max-width:600px;background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:14px 16px 10px;margin:10px 0 6px;box-shadow:0 1px 2px rgba(16,24,40,.04)}
.chart svg{display:block;margin-top:6px}
.legend{display:flex;flex-wrap:wrap;gap:4px 0;font-size:13px;color:var(--text2)}
.legend .sw{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.minis{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:10px 0 6px}
.minis svg{width:100%;height:auto;display:block;background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:4px 6px 2px}
svg .s0{fill:var(--s1)}svg .s1{fill:var(--s2)}svg .s2{fill:var(--s3)}
.legend .sw.s0{background:var(--s1)!important}.legend .sw.s1{background:var(--s2)!important}.legend .sw.s2{background:var(--s3)!important}
svg .t1{fill:var(--text)}svg .t2{fill:var(--text2)}svg .ev{fill:var(--ev)}
svg line.grid{stroke:var(--grid)}svg line.ev{stroke:var(--ev);fill:none}svg .hatch{stroke:var(--surface)}

.fact{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:6px 22px 14px;margin-top:8px;box-shadow:0 1px 2px rgba(16,24,40,.04)}
.infer{background:var(--infer);color:var(--infertext);border:1px dashed var(--inferline);border-radius:16px;padding:6px 22px 14px;margin-top:22px}
.infer h2::before{background:var(--badge)}
.infer .muted{color:var(--infertext);color:color-mix(in srgb,var(--infertext) 78%,var(--infer))}
.fact > h2:first-child,.infer > h2:first-child{margin-top:16px}
.badge{display:inline-block;background:var(--badge);color:#fff;border-radius:999px;padding:1px 10px;font-size:12px;font-weight:600;margin-left:2px;letter-spacing:.04em}
.panel > p.muted:first-child{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:8px 14px}

footer{font-size:12.5px;color:var(--text2);margin-top:44px;padding-top:16px;border-top:1px solid var(--border)}

@media (max-width:720px){
body{font-size:14.5px}
header{padding:14px 16px 12px}header a{font-size:17px}header .sub{font-size:13px}
html{scroll-padding-top:0}
nav{position:static;flex-wrap:wrap;overflow-x:visible;white-space:normal;padding:8px 10px;gap:4px}
nav a{padding:5px 10px;font-size:13.5px}
main{padding:16px 14px 44px}
h1{font-size:23px}h2{font-size:17px;margin-top:30px}
.cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.card:first-child{grid-column:1/-1}
.card .n{font-size:25px}
.fact,.infer{padding:4px 14px 12px;border-radius:14px}
th,td{padding:7px 10px}
.filters select{margin-right:4px}
#count{margin-left:0;width:100%}
}
@media (forced-colors:active){.card:first-child .n,.card:first-child .l{color:CanvasText}.badge{border:1px solid}}
@media print{:root{__LIGHT__;color-scheme:light}nav{position:static;flex-wrap:wrap;border:0}header{background:none;color:#000;padding:0 0 8px}header a,header .sub{color:#000}header a::before{display:none}.tbl,.chart,.fact,.card{box-shadow:none}.tbl{overflow:visible;border-color:#999}th,td{border-bottom-color:#bbb}.card:first-child{background:none;border:1px solid #999}.card:first-child .n,.card:first-child .l{color:#000}.badge{background:none;color:#000;border:1px solid #000}.infer{background:none;color:#000;border-color:#777}a{color:#000}tr,li,.chart,.card{break-inside:avoid}}
"""
).replace("__LIGHT__", _vars("light"))
