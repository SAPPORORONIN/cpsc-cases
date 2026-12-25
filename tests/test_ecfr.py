"""Tests for the eCFR source register (D-23): every regulation id needs an eCFR-verified source row.

    python3 -m unittest discover -s tests

Offline only; `python3 scripts/ecfr.py verify` refetches the official text and needs the network.
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import cards  # noqa: E402
import classify  # noqa: E402
import ecfr  # noqa: E402

VOCAB = classify.load_vocab()


def run(reg=None, rows=None, regs=None):
    return ecfr.problems(reg or ecfr.load(), rows or ecfr.source_rows(), regs or VOCAB["regulations"])


class Register(unittest.TestCase):
    def test_repo_register_passes_with_nothing_pending(self):
        bad, warn = run()
        self.assertEqual(bad, [])
        self.assertEqual(warn, [])

    def test_lead_content_uses_the_us_code(self):
        self.assertEqual(VOCAB["regulations"]["cpsia-lead-content"]["usc"], ["US-1278a"])
        regs = copy.deepcopy(VOCAB["regulations"])
        regs["cpsia-lead-content"]["usc"] = []
        bad, _ = run(regs=regs)
        self.assertTrue(any("cpsia-lead-content: no eCFR-verified source" in b for b in bad))
        reg = copy.deepcopy(ecfr.load())
        reg["pending"]["cpsia-lead-content"] = {"why": "x"}
        _, warn = run(reg=reg, regs=regs)
        self.assertTrue(any("cpsia-lead-content" in w for w in warn))

    def test_us_code_and_fr_rows_checked(self):
        reg = copy.deepcopy(ecfr.load())
        reg["usc"][0]["quotes"][0]["text"] += " (invented)"
        bad, _ = run(reg=reg)
        self.assertTrue(any("US-1278a: quote" in b for b in bad))
        reg = copy.deepcopy(ecfr.load())
        reg["fr"][0]["url"] = "https://example.org/x"
        bad, _ = run(reg=reg)
        self.assertTrue(any("FR-2026-12695: url / api_url" in b for b in bad))
        rows = dict(ecfr.source_rows())
        rows["US-1278a"] = rows["US-1278a"].replace("| A-法规 |", "| A-指引 |")
        bad, _ = run(rows=rows)
        self.assertTrue(any("US-1278a: sources.md grade must be A-法规" in b for b in bad))

    def test_unspecified_flammability_label_has_no_source(self):
        e = VOCAB["regulations"]["federal-flammability-unspecified"]
        self.assertIsNone(e["source"])
        regs = copy.deepcopy(VOCAB["regulations"])
        regs["federal-flammability-unspecified"]["ecfr"] = ["EC-1610"]
        bad, _ = run(regs=regs)
        self.assertTrue(any("has official-text sources but no source" in b for b in bad))

    def test_every_cfr_regulation_has_its_parts(self):
        reg = ecfr.load()
        parts = {e["id"]: e["part"] for e in reg["entries"]}
        for rid, e in VOCAB["regulations"].items():
            if e.get("source") and rid.startswith("16cfr"):
                have = {parts[x] for x in e["ecfr"]}
                for p in rid.replace("16cfr", "").split("-"):
                    self.assertIn(p, have, rid)

    def test_missing_ecfr_field_fails(self):
        regs = copy.deepcopy(VOCAB["regulations"])
        regs["16cfr1610"]["ecfr"] = []
        bad, _ = run(regs=regs)
        self.assertTrue(any("16cfr1610: no eCFR-verified source" in b for b in bad))

    def test_unknown_ec_id_fails(self):
        regs = copy.deepcopy(VOCAB["regulations"])
        regs["16cfr1610"]["ecfr"] = ["EC-9999"]
        bad, _ = run(regs=regs)
        self.assertTrue(any("EC-9999 is not in sources/ecfr.json" in b for b in bad))

    def test_two_part_id_needs_both_parts(self):
        regs = copy.deepcopy(VOCAB["regulations"])
        regs["16cfr1615-1616"]["ecfr"] = ["EC-1615"]
        bad, _ = run(regs=regs)
        self.assertTrue(any("part 1616 has no eCFR source" in b for b in bad))

    def test_quote_must_be_in_the_row(self):
        reg = copy.deepcopy(ecfr.load())
        reg["entries"][0]["quotes"][0]["text"] += " (not in the official text)"
        bad, _ = run(reg=reg)
        self.assertTrue(any("not in the sources.md row word for word" in b for b in bad))

    def test_row_needs_link_api_and_hash(self):
        rows = dict(ecfr.source_rows())
        rows["EC-1610"] = rows["EC-1610"].replace("https://www.ecfr.gov/current/", "https://example.org/")
        bad, _ = run(rows=rows)
        self.assertTrue(any("EC-1610: sources.md row lacks the ecfr.gov link" in b for b in bad))
        reg = copy.deepcopy(ecfr.load())
        reg["entries"][0]["sha256"] = "x"
        bad, _ = run(reg=reg)
        self.assertTrue(any("no SHA-256" in b for b in bad))

    def test_api_url_must_match_part_and_date(self):
        reg = copy.deepcopy(ecfr.load())
        reg["entries"][0]["api_url"] = reg["entries"][0]["api_url"].replace("part=1610", "part=1611")
        bad, _ = run(reg=reg)
        self.assertTrue(any("api_url part/date differ" in b or "lacks the API address" in b for b in bad))

    def test_pending_must_explain_and_exist(self):
        reg = copy.deepcopy(ecfr.load())
        reg["pending"]["16cfr1610"] = {"why": "x"}
        bad, _ = run(reg=reg)
        self.assertTrue(any("listed as pending but has eCFR sources" in b for b in bad))

    def test_no_source_ids_carry_no_ecfr(self):
        regs = copy.deepcopy(VOCAB["regulations"])
        regs["none"]["ecfr"] = ["EC-1610"]
        bad, _ = run(regs=regs)
        self.assertTrue(any("regulation none: has official-text sources but no source" in b for b in bad))

    def test_quotes_are_verbatim_text_not_markup(self):
        for e in ecfr.load()["entries"]:
            for q in e["quotes"]:
                self.assertNotIn("<", q["text"])
                self.assertEqual(q["text"], ecfr.norm(q["text"]))


class CardsMayCiteEcfr(unittest.TestCase):
    def test_card_quotes_must_be_verified_excerpts(self):
        rows = [json.loads(x) for x in (REPO / "data" / "recalls" / "classified.jsonl").read_text(encoding="utf-8").splitlines()]
        cs = cards.load()
        self.assertEqual([b for b in cards.problems(cs, rows, VOCAB) if "verified excerpt" in b], [])
        c = copy.deepcopy(next(x for x in cs if any(it["src"] == "EC-1610" for it in x["facts"])))
        it = next(i for i in c["facts"] if i["src"] == "EC-1610")
        it["quote"] = "Class 1, Normal Flammability"  # official text, in neither the verified excerpts nor the row
        bad = cards.problems([c] + [x for x in cs if x["id"] != c["id"]], rows, VOCAB)
        self.assertTrue(any("not a verified excerpt of EC-1610" in b for b in bad))

    def test_ecfr_links_are_official(self):
        self.assertTrue(cards.OFFICIAL_URL.match("https://www.ecfr.gov/current/title-16/chapter-II/subchapter-C/part-1501"))
        self.assertTrue(cards.OFFICIAL_URL.match("https://www.cpsc.gov/Business--Manufacturing/x"))
        self.assertTrue(cards.OFFICIAL_URL.match("https://uscode.house.gov/us/usc/t15/s1278a/"))
        self.assertTrue(cards.OFFICIAL_URL.match("https://www.federalregister.gov/documents/2026/06/24/2026-12695/x"))
        self.assertFalse(cards.OFFICIAL_URL.match("https://example.org/x"))


class WitchHat(unittest.TestCase):
    """D-24: 24-299 carries the unspecified federal flammability label, not 16 CFR 1610 (eCFR §1610.1(c)(1))."""
    def test_24_299(self):
        import json
        rows = [json.loads(x) for x in (REPO / "data" / "recalls" / "classified.jsonl").read_text(encoding="utf-8").splitlines()]
        r = next(x for x in rows if x["recall_number"] == "24-299")
        self.assertEqual([x["id"] for x in r["regulations"]], ["federal-flammability-unspecified"])
        self.assertEqual([m["id"] for m in r["mechanisms"]], ["flam-federal-unspecified"])
        self.assertEqual(VOCAB["mechanisms"]["flam-federal-unspecified"]["family"], "fam-flam")
        self.assertEqual(sum(1 for x in rows for y in x["regulations"] if y["id"] == "16cfr1610"), 6)


if __name__ == "__main__":
    unittest.main()
