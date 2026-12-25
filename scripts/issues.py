"""Open or update GitHub issues for the scheduled update, without duplicates (docs/architecture.md 3.6.3).

  python3 scripts/issues.py --quarantine build/quarantine.json   # one issue per triggered condition
  python3 scripts/issues.py --pending build/quarantine.json      # the single long-lived "pending classification" issue

Dedupe rules:
  - pending classification: exactly one open issue, label `pending-classification`. New unclassified recalls
    are added as a comment listing their recall numbers; a recall number already in the issue body or any
    comment is never listed again.
  - quarantine: one open issue per condition, label `quarantine:<id>` (e.g. quarantine:Q2). While it is open,
    a new trigger of the same condition only adds a comment; it never opens a second issue.
Needs GITHUB_TOKEN and GITHUB_REPOSITORY (owner/name) in the environment. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

PENDING_LABEL = "pending-classification"
RECALL_NO = re.compile(r"\b\d{2}-\d{3}\b")


class GitHub:
    def __init__(self, repo, token, api="https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api

    def _req(self, method, path, body=None):
        req = urllib.request.Request(self.api + path, method=method,
                                     data=None if body is None else json.dumps(body).encode("utf-8"),
                                     headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                                              "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "cpsc-cases-workflow"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        return json.loads(data) if data else None

    def open_issues(self, label):
        return self._req("GET", f"/repos/{self.repo}/issues?state=open&per_page=100&labels={urllib.parse.quote(label)}") or []

    def comments(self, number):
        out, page = [], 1
        while True:
            batch = self._req("GET", f"/repos/{self.repo}/issues/{number}/comments?per_page=100&page={page}") or []
            out += batch
            if len(batch) < 100:
                return out
            page += 1

    def create(self, title, body, labels):
        return self._req("POST", f"/repos/{self.repo}/issues", {"title": title, "body": body, "labels": labels})

    def comment(self, number, body):
        return self._req("POST", f"/repos/{self.repo}/issues/{number}/comments", {"body": body})


def pending(gh, recalls, run_url=""):
    """Add new unclassified recall numbers to the one pending-classification issue. Returns what was done."""
    if not recalls:
        return {"action": "none"}
    issues = [i for i in gh.open_issues(PENDING_LABEL) if "pull_request" not in i]
    if issues:
        issue = sorted(issues, key=lambda i: i["number"])[0]
        seen = set(RECALL_NO.findall(issue.get("body") or ""))
        for c in gh.comments(issue["number"]):
            seen |= set(RECALL_NO.findall(c.get("body") or ""))
        new = sorted(set(recalls) - seen)
        if not new:
            return {"action": "none", "issue": issue["number"]}
        gh.comment(issue["number"], "新的待归类召回（规则没有归出机理）：\n" + "\n".join(f"- {n}" for n in new) + (f"\n\n运行记录：{run_url}" if run_url else ""))
        return {"action": "comment", "issue": issue["number"], "added": new}
    body = ("定时更新里规则归不出失效机理的召回，逐条人工归类后写进 rules/classify_overrides.json，走分批流程。\n\n"
            + "\n".join(f"- {n}" for n in sorted(set(recalls))) + (f"\n\n运行记录：{run_url}" if run_url else ""))
    made = gh.create("待归类召回", body, [PENDING_LABEL])
    return {"action": "create", "issue": made.get("number") if made else None, "added": sorted(set(recalls))}


def quarantine(gh, result, run_url=""):
    done = []
    for cond in result.get("conditions", []):
        label = f"quarantine:{cond['id']}"
        text = (f"条件 {cond['id']}（{cond['name']}）：{cond['detail']}\n"
                + ("涉及召回：" + "、".join(cond.get("recalls", [])) + "\n" if cond.get("recalls") else "")
                + "本次不提交、不部署，等人工确认（architecture 3.6.3）。" + (f"\n运行记录：{run_url}" if run_url else ""))
        issues = [i for i in gh.open_issues(label) if "pull_request" not in i]
        if issues:
            n = sorted(issues, key=lambda i: i["number"])[0]["number"]
            gh.comment(n, text)
            done.append({"condition": cond["id"], "action": "comment", "issue": n})
        else:
            made = gh.create(f"定时更新已隔离：{cond['id']} {cond['name']}", text, [label, "quarantine"])
            done.append({"condition": cond["id"], "action": "create", "issue": made.get("number") if made else None})
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quarantine", help="quarantine.json from scripts/quarantine.py")
    ap.add_argument("--pending", help="quarantine.json; its new_unclassified list feeds the pending issue")
    a = ap.parse_args(argv)
    gh = GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
    run_url = ""
    if os.environ.get("GITHUB_RUN_ID"):
        run_url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    if a.quarantine:
        print(json.dumps(quarantine(gh, json.load(open(a.quarantine, encoding="utf-8")), run_url), ensure_ascii=False))
    if a.pending:
        print(json.dumps(pending(gh, json.load(open(a.pending, encoding="utf-8")).get("new_unclassified", []), run_url), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
