"""Prove that two builds of the dashboard show the same content (D-26: visual changes only).

  python3 scripts/site_diff.py BASE_DIR HEAD_DIR
  python3 scripts/site_diff.py --ref REF          # build REF in a temporary git worktree, compare with build/site

Every page is parsed into its element tree and the two trees are compared node by node, so a text that moves
from one block to another (say from the inference area into the fact area) is a difference even if the reading
order stays the same. Per element it compares the tag, every attribute (links, aria, ids, SVG coordinates and
sizes, hidden, open, colspan, inline style) and every text node (whitespace inside a node collapsed); <script>
bodies byte for byte. Only these visual changes are allowed:

- class: every class the base had must stay; a class may be added only if it is in STYLE_CLASSES
  (so class="fact" and class="infer" can neither change nor disappear);
- wrappers in WRAPPERS (the table scroll box, thead, tbody) are unwrapped before comparing;
- attributes in ADDED_ATTRS may be added (th scope); elements in ADDED_ELEMENTS may be added (meta color-scheme);
- the stylesheet itself is not compared, but its `content:` values must be empty strings and it must not hide
  anything (display:none, visibility:hidden, opacity:0, font-size:0) except the selectors in HIDE_ALLOWED.

Every non-HTML file (data/*.json, .nojekyll) must be byte-identical, and both builds must hold the same files.
Exit 0 = no difference.

Use REF = the commit the branch started from, or after rebasing onto a main that got a daily data commit, the new
main itself (the data is then the same on both sides).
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
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
STYLE_CLASSES = {"sub", "legend", "sw", "s0", "s1", "s2", "t1", "t2", "grid", "ev", "hatch", "hatchbg", "tbl"}
WRAPPERS = {("div", "tbl"), ("thead", None), ("tbody", None)}
ADDED_ATTRS = {("th", "scope")}
ADDED_ELEMENTS = {("meta", "name", "color-scheme")}
HIDE_ALLOWED = {"nav::-webkit-scrollbar", "header a::before"}


class Node:
    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag, attrs):
        self.tag, self.attrs, self.children = tag, attrs, []


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {})
        self.stack = [self.root]
        self.styles = []

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: ("" if v is None else v) for k, v in attrs})
        self.stack[-1].children.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, {k: ("" if v is None else v) for k, v in attrs}))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        cur = self.stack[-1]
        if cur.tag == "style":
            self.styles.append(data)
            return
        if cur.tag == "script":
            cur.children.append(("script", data))
            return
        t = re.sub(r"\s+", " ", data).strip()
        if t:
            cur.children.append(("text", t))


def parse(html_text):
    p = _Tree()
    p.feed(html_text)
    p.close()
    return p.root, "".join(p.styles)


def _classes(n):
    return n.attrs.get("class", "").split()


def _is_wrapper(n):
    if not isinstance(n, Node):
        return False
    for tag, cls in WRAPPERS:
        if n.tag == tag and (cls is None and not n.attrs or cls is not None and _classes(n) == [cls] and len(n.attrs) == 1):
            return True
    return False


def _is_added_element(n):
    return isinstance(n, Node) and any(n.tag == t and n.attrs.get(k) == v for t, k, v in ADDED_ELEMENTS)


def _kids(n, head):
    out = []
    for c in n.children:
        if _is_wrapper(c):
            out += _kids(c, head)
        elif head and _is_added_element(c):
            continue
        elif not (isinstance(c, Node) and c.tag == "style"):
            out.append(c)
    return out


def _label(n):
    if not isinstance(n, Node):
        return f"{n[0]} {n[1][:60]!r}"
    c = n.attrs.get("class")
    return n.tag + (f'.{".".join(c.split())}' if c else "")


def tree_diff(a, b, path="", out=None, limit=5):
    """Differences between base node a and head node b (a list of strings, at most `limit`)."""
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if not isinstance(a, Node) or not isinstance(b, Node):
        if a != b:
            out.append(f"{path}: {_label(a) if a is not None else 'nothing'} -> {_label(b) if b is not None else 'nothing'}")
        return out
    here = f"{path}/{_label(a)}"
    if a.tag != b.tag:
        out.append(f"{here}: tag {a.tag} -> {b.tag}")
        return out
    ca, cb = _classes(a), _classes(b)
    lost = [c for c in ca if c not in cb]
    new = [c for c in cb if c not in ca and c not in STYLE_CLASSES]
    if lost or new:
        out.append(f"{here}: class {ca} -> {cb}")
    for k in sorted(set(a.attrs) | set(b.attrs)):
        if k == "class":
            continue
        if k not in a.attrs and (b.tag, k) in ADDED_ATTRS:
            continue
        if a.attrs.get(k) != b.attrs.get(k):
            out.append(f"{here}: [{k}] {a.attrs.get(k)!r} -> {b.attrs.get(k)!r}")
    ka, kb = _kids(a, False), _kids(b, True)
    for i in range(max(len(ka), len(kb))):
        tree_diff(ka[i] if i < len(ka) else None, kb[i] if i < len(kb) else None, here, out, limit)
    return out


def stylesheet_problems(css):
    bad = []
    for m in re.finditer(r"content\s*:\s*([^;}]*)", css):
        if m.group(1).strip() not in ('""', "''", "none", "normal"):
            bad.append(f"stylesheet writes text with content: {m.group(1).strip()[:60]}")
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel, body = m.group(1).strip(), m.group(2)
        if re.search(r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?![.\d])|font-size\s*:\s*0(?![.\d])", body) \
                and sel not in HIDE_ALLOWED:
            bad.append(f"stylesheet hides {sel[:60]}")
    return bad


def counts(root):
    t = l = s = 0
    stack = [root]
    while stack:
        n = stack.pop()
        if isinstance(n, Node):
            l += sum(1 for k in ("href", "src") if k in n.attrs)
            stack += n.children
        elif n[0] == "text":
            t += 1
        else:
            s += 1
    return t, l, s


def compare(base: Path, head: Path):
    """Return (report lines, number of files with differences)."""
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
        (ta, _), (tb, css) = parse(a.decode("utf-8")), parse(b.decode("utf-8"))
        diffs = tree_diff(ta, tb) + stylesheet_problems(css)
        if diffs:
            bad += 1
            lines.append(f"DIFF {name}: " + "; ".join(diffs))
        else:
            t, l, s = counts(ta)
            lines.append(f"same {name}: element tree equal ({t} text nodes, {l} links, {s} scripts)")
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
