"""Monthly full snapshot and its GitHub Release asset (decision D-14, docs/architecture.md 3.2 and 3.6).

  python3 scripts/snapshot_release.py verify            # every manifest entry: uploaded=true and the Release asset's sha256 matches
  python3 scripts/snapshot_release.py mark FILE         # after the workflow uploaded FILE: download it back, compare sha256, set uploaded=true

A snapshot that is not uploaded, or whose Release asset differs from the manifest, is a failure (D-14).
Network: downloads https://github.com/<repo>/releases/download/<tag>/<file> (public repository).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

REPO = os.environ.get("GITHUB_REPOSITORY", "SAPPORORONIN/cpsc-cases")


def asset_sha256(tag, name, repo=REPO):
    url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers={"User-Agent": "cpsc-cases-workflow"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        for chunk in iter(lambda: resp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(fetch=asset_sha256):
    man = json.loads(C.SNAPSHOTS.read_text(encoding="utf-8"))
    problems = []
    for s in man["snapshots"]:
        if not s.get("uploaded"):
            problems.append(f"{s['file']}: not uploaded to Release {s['release_tag']}")
            continue
        try:
            got = fetch(s["release_tag"], s["file"])
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{s['file']}: cannot download from Release {s['release_tag']}: {exc}")
            continue
        if got != s["sha256"]:
            problems.append(f"{s['file']}: Release asset sha256 {got} != manifest {s['sha256']}")
    return problems


def mark(name, fetch=asset_sha256):
    man = json.loads(C.SNAPSHOTS.read_text(encoding="utf-8"))
    for s in man["snapshots"]:
        if s["file"] == name:
            got = fetch(s["release_tag"], s["file"])
            if got != s["sha256"]:
                raise SystemExit(f"{name}: uploaded asset sha256 {got} != manifest {s['sha256']}; not marking")
            s["uploaded"] = True
            C.SNAPSHOTS.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return s
    raise SystemExit(f"{name} is not in the manifest")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    m = sub.add_parser("mark")
    m.add_argument("file")
    a = ap.parse_args(argv)
    if a.cmd == "verify":
        problems = verify()
        for p in problems:
            print("FAIL", p)
        print("snapshots verified" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    print(json.dumps(mark(a.file), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
