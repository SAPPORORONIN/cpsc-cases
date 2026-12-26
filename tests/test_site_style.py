"""D-26 visual upgrade: color contrast of the stylesheet tokens, and the content-equality check (site_diff.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import site_diff  # noqa: E402
import site_style  # noqa: E402


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _lum(h):
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in _rgb(h)]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, wa):
    """CSS color-mix(in srgb, a wa, b) for opaque colors."""
    ra, rb = _rgb(a), _rgb(b)
    return "#" + "".join(f"{round((x * wa + y * (1 - wa)) * 255):02x}" for x, y in zip(ra, rb))


# (foreground token, background token, minimum ratio): text 4.5:1 (WCAG AA), chart marks and focus ring 3:1
PAIRS = [
    ("text", "bg", 4.5), ("text", "surface", 4.5), ("text", "surface2", 4.5), ("text2", "surface", 4.5),
    ("text2", "surface2", 4.5), ("text2", "bg", 4.5), ("text3", "surface", 4.5), ("link", "surface", 4.5),
    ("link", "bg", 4.5), ("link", "surface2", 4.5), ("hitext", "hi", 4.5), ("tagtext", "tag", 4.5),
    ("noticetext", "notice", 4.5), ("infertext", "infer", 4.5), ("cell0", "surface", 4.5), ("ev", "surface", 4.5),
    ("focus", "surface", 3), ("focus", "bg", 3), ("s1", "surface", 3),
    # a table row under the mouse pointer
    ("text", "hover", 4.5), ("text2", "hover", 4.5), ("link", "hover", 4.5), ("cell0", "hover", 4.5),
]


class StyleTests(unittest.TestCase):
    def test_contrast(self):
        for mode, t in site_style.TOKENS.items():
            for fg, bg, need in PAIRS:
                with self.subTest(mode=mode, fg=fg, bg=bg):
                    self.assertGreaterEqual(contrast(t[fg], t[bg]), need)
            for bg in ("brand", "brand2", "badge"):
                with self.subTest(mode=mode, fg="white", bg=bg):
                    self.assertGreaterEqual(contrast("#ffffff", t[bg]), 4.5)
            with self.subTest(mode=mode, fg="hover token is hi over surface"):
                self.assertLessEqual(contrast(t["hover"], mix(t["hi"], t["surface"], 0.45)), 1.02)
            with self.subTest(mode=mode, fg="infer muted"):
                self.assertGreaterEqual(contrast(mix(t["infertext"], t["infer"], 0.78), t["infer"]), 4.5)

    def test_no_external_requests(self):
        css = site_style.CSS
        for bad in ("http://", "https://", "@import", "url("):
            self.assertNotIn(bad, css)


class SiteDiffTests(unittest.TestCase):
    PAGE = ('<html><head><title>T</title><style>p{color:red}</style></head><body><main>'
            '<div class="fact"><h2>事实区</h2><p class="muted">一 <a href="x.html">二</a></p></div>'
            '<div class="infer"><h2>推断</h2><p>三</p></div>'
            '<table><tr><th>年</th></tr><tr><td class="num">5</td></tr></table>'
            '<svg role="img" aria-label="图"><rect x="1" y="2" height="30" fill="#000"><title>提示</title></rect>'
            '<text fill="#000">3</text></svg><span style="opacity:.8">副</span><script>var a=1;</script></main></body></html>')

    def run_pair(self, a, b):
        with tempfile.TemporaryDirectory() as tmp:
            pa, pb = Path(tmp, "a"), Path(tmp, "b")
            pa.mkdir(), pb.mkdir()
            (pa / "p.html").write_text(a, encoding="utf-8")
            (pb / "p.html").write_text(b, encoding="utf-8")
            return site_diff.compare(pa, pb)[1]

    def test_visual_only_changes_are_equal(self):
        b = (self.PAGE.replace("p{color:red}", "p{color:blue;margin:0}h2::before{content:\"\"}")
             .replace("<table><tr><th>年</th></tr>", '<div class="tbl"><table><thead><tr><th scope="col">年</th></tr></thead><tbody>')
             .replace("</td></tr></table>", "</td></tr></tbody></table></div>")
             .replace('<span style', '<span class="sub" style').replace('<text fill="#000">', '<text fill="#000" class="t1">')
             .replace("<head><title>", '<head><meta name="color-scheme" content="light dark"><title>'))
        self.assertEqual(self.run_pair(self.PAGE, b), 0)

    def test_content_changes_are_caught(self):
        moved = self.PAGE.replace("<p>三</p></div>", "</div>").replace("</a></p></div>", "</a></p><p>三</p></div>")
        for name, new in (
                ("text", self.PAGE.replace("二", "贰")),
                ("link", self.PAGE.replace("x.html", "y.html")),
                ("aria", self.PAGE.replace('aria-label="图"', 'aria-label="表"')),
                ("svg title", self.PAGE.replace("提示", "提醒")),
                ("svg coordinate", self.PAGE.replace('height="30"', 'height="31"')),
                ("script", self.PAGE.replace("var a=1;", "var a=2;")),
                ("page title", self.PAGE.replace("<title>T", "<title>U")),
                ("text moved from inference to fact area", moved),
                ("fact class changed", self.PAGE.replace('class="fact"', 'class="infer"')),
                ("class removed", self.PAGE.replace(' class="muted"', "")),
                ("unknown class added", self.PAGE.replace('<p>三', '<p class="hide">三')),
                ("inline style", self.PAGE.replace("opacity:.8", "display:none")),
                ("hidden attribute", self.PAGE.replace("<p>三", "<p hidden>三")),
                ("stylesheet text", self.PAGE.replace("p{color:red}", 'p::after{content:"新"}')),
                ("stylesheet hides", self.PAGE.replace("p{color:red}", ".infer{display:none}")),
                ("other wrapper", self.PAGE.replace("<table>", '<div class="x"><table>').replace("</table>", "</table></div>"))):
            with self.subTest(change=name):
                self.assertEqual(self.run_pair(self.PAGE, new), 1)

    def test_data_files_must_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            pa, pb = Path(tmp, "a"), Path(tmp, "b")
            pa.mkdir(), pb.mkdir()
            (pa / "d.json").write_text("[1]", encoding="utf-8")
            (pb / "d.json").write_text("[2]", encoding="utf-8")
            self.assertEqual(site_diff.compare(pa, pb)[1], 1)


if __name__ == "__main__":
    unittest.main()
