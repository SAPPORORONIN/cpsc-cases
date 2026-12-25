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
            with self.subTest(mode=mode, fg="infer muted"):
                self.assertGreaterEqual(contrast(mix(t["infertext"], t["infer"], 0.78), t["infer"]), 4.5)

    def test_no_external_requests(self):
        css = site_style.CSS
        for bad in ("http://", "https://", "@import", "url("):
            self.assertNotIn(bad, css)


class SiteDiffTests(unittest.TestCase):
    PAGE = ('<html><head><title>T</title><style>p{color:red}</style></head><body><p class="a">一 <a href="x.html">二</a></p>'
            '<svg role="img" aria-label="图"><text fill="#000">3</text><title>提示</title></svg><script>var a=1;</script></body></html>')

    def run_pair(self, a, b):
        with tempfile.TemporaryDirectory() as tmp:
            pa, pb = Path(tmp, "a"), Path(tmp, "b")
            pa.mkdir(), pb.mkdir()
            (pa / "p.html").write_text(a, encoding="utf-8")
            (pb / "p.html").write_text(b, encoding="utf-8")
            return site_diff.compare(pa, pb)[1]

    def test_style_only_change_is_equal(self):
        b = (self.PAGE.replace("p{color:red}", "p{color:blue;margin:0}").replace('class="a"', 'class="b" style="x"')
             .replace("<p ", '<div class="w"><p ').replace("</p>", "</p></div>").replace('fill="#000"', 'class="t1"'))
        self.assertEqual(self.run_pair(self.PAGE, b), 0)

    def test_content_changes_are_caught(self):
        for old, new in (("二", "贰"), ("x.html", "y.html"), ('aria-label="图"', 'aria-label="表"'), ("提示", "提醒"),
                         ("var a=1;", "var a=2;"), ("<title>T", "<title>U")):
            with self.subTest(change=new):
                self.assertEqual(self.run_pair(self.PAGE, self.PAGE.replace(old, new)), 1)


if __name__ == "__main__":
    unittest.main()
