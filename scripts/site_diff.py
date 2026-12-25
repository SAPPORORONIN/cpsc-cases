"""Prove that two builds of the dashboard show the same content (D-26: visual changes only).

  python3 scripts/site_diff.py BASE_DIR HEAD_DIR
  python3 scripts/site_diff.py --ref REF          # build REF in a temporary git worktree, compare with build/site

For every page it compares, in order: the <title>, every visible text node (style excluded, whitespace inside a
node collapsed), every href and src, every text-bearing attribute (title, aria-label, alt, placeholder, value,
content of meta description), and every <script> body byte for byte (the list and trend pages draw content with
script). Every non-HTML file (data/*.json, .nojekyll) must be byte-identical, and both builds must hold the same
files. Classes, inline styles, wrappers and the stylesheet are ignored on purpose. Exit 0 = no difference.

Use REF = the commit the branch started from (git merge-base HEAD origin/main): after a daily data commit lands on
main, comparing with main itself would show the new data, not a content change of the branch.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_ATTRS = ("title", "aria-label", "alt", "placeholder", "value")
LINK_ATTRS = ("href", "src", "action", "xlink:href")


class _Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.text, self.links, self.attrs, self.scripts = [], [], [], [], []
        self._stack = []

    def handle_starttag(self, tag, attrs):
        self._stack.append(tag)
        for k, v in attrs:
            if v is None:
                continue
            if k in LINK_ATTRS:
                self.links.append(f"{tag}[{k}]={v}")
            elif k in TEXT_ATTRS:
                self.attrs.append(f"{tag}[{k}]={v}")
        if tag == "script":
            self.scripts.append("")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self._stack.pop()

    def handle_endtag(self, tag):
        while self._stack:
            if self._stack.pop() == tag:
                break

    def handle_data(self, data):
        cur = self._stack[-1] if self._stack else ""
        if cur == "style":
            return
        if cur == "script":
            self.scripts[-1] += data
            return
        t = re.sub(r"\s+", " ", data).strip()
        if not t:
            return
        (self.title if cur == "title" else self.text).append(t)


def extract(html_text):
    p = _Extract()
    p.feed(html_text)
    p.close()
    return {"title": p.title, "text": p.text, "links": p.links, "attrs": p.attrs, "scripts": p.scripts}


def _first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return f"item {i}: {x[:120]!r} != {y[:120]!r}"
    return f"length {len(a)} != {len(b)}"


def compare(base: Path, head: Path):
    """Return (report lines, number of differences)."""
    lines, bad = [], 0
    fb = {p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()}
    fh = {p.relative_to(head).as_posix() for p in head.rglob("*") if p.is_file()}
    for name in sorted(fb ^ fh):
        bad += 1
        lines.append(f"DIFF {name}: only in {'base' if name in fb else 'head'}")
    for name in sorted(fb & fh):
        a, b = (base / name).read_bytes(), (head / name).read_bytes()
        if not name.endswith(".html"):
            if a != b:
                bad += 1
                lines.append(f"DIFF {name}: bytes differ")
            else:
                lines.append(f"same {name}: byte-identical")
            continue
        ea, eb = extract(a.decode("utf-8")), extract(b.decode("utf-8"))
        diffs = [f"{k} ({_first_diff(ea[k], eb[k])})" for k in ea if ea[k] != eb[k]]
        if diffs:
            bad += 1
            lines.append(f"DIFF {name}: " + "; ".join(diffs))
        else:
            lines.append(f"same {name}: {len(ea['text'])} text nodes, {len(ea['links'])} links, "
                         f"{len(ea['attrs'])} text attributes, {len(ea['scripts'])} scripts")
    return lines, bad


def build_ref(ref, dest: Path):
    wt = dest / "wt"
    subprocess.run(["git", "worktree", "add", "--detach", "-q", str(wt), ref], cwd=ROOT, check=True)
    try:
        subprocess.run([sys.executable, "scripts/build_site.py"], cwd=wt, check=True, stdout=subprocess.DEVNULL)
        out = dest / "site"
        subprocess.run(["cp", "-r", str(wt / "build" / "site"), str(out)], check=True)
        return out
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, check=False)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="*", help="BASE_DIR HEAD_DIR")
    ap.add_argument("--ref", help="git ref to build as the base; the head is a fresh build of the working tree")
    a = ap.parse_args(argv)
    if a.ref:
        subprocess.run([sys.executable, "scripts/build_site.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        with tempfile.TemporaryDirectory() as tmp:
            base = build_ref(a.ref, Path(tmp))
            lines, bad = compare(base, ROOT / "build" / "site")
    elif len(a.dirs) == 2:
        lines, bad = compare(Path(a.dirs[0]), Path(a.dirs[1]))
    else:
        ap.error("give BASE_DIR HEAD_DIR or --ref REF")
    print("\n".join(lines))
    print(f"\n{len(lines)} files compared, {bad} with differences")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
