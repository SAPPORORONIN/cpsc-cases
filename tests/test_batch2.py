"""Tests for batch 2: prevention stage map, event markers, trend series and the inference-page checks.

    python3 -m unittest discover -s tests

Records built here are SYNTHETIC; they are not CPSC recalls.
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import cards  # noqa: E402
import classify  # noqa: E402
import common as C  # noqa: E402
import prevention  # noqa: E402
import trends  # noqa: E402

VOCAB = classify.load_vocab()


def row(n, year, cat="apparel", fams=("fam-flam",), regs=("16cfr1610",), fy=None, companies=("Acme Widgets, of Somewhere, Calif.",)):
    return {"recall_id": n, "recall_number": f"{year % 100:02d}-{n:03d}", "calendar_year": year, "fiscal_year": fy or year,
            "category": cat, "display_row": "row-apparel-other",
            "mechanisms": [{"id": "x", "family": f} for f in fams], "regulations": [{"id": r} for r in regs],
            "companies": list(companies)}


class PreventionMap(unittest.TestCase):
    def test_repo_map_passes(self):
        self.assertEqual(prevention.problems(prevention.load(), VOCAB), [])

    def test_missing_mechanism_fails(self):
        d = copy.deepcopy(prevention.load())
        d["map"] = d["map"][1:]
        self.assertTrue(any("without a prevention stage" in b for b in prevention.problems(d, VOCAB)))

    def test_unknown_stage_percentage_and_not_inferred_fail(self):
        d = copy.deepcopy(prevention.load())
        d["map"][0]["stages"] = [{"stage": "no-such-stage", "why": "x"}]
        d["map"][1]["stages"][0]["why"] = "能拦住 80% 的问题"
        d["inferred"] = False
        bad = prevention.problems(d, VOCAB)
        self.assertTrue(any("unknown stage" in b for b in bad))
        self.assertTrue(any("percentage" in b for b in bad))
        self.assertTrue(any("inferred" in b for b in bad))


class CompanyNames(unittest.TestCase):
    def test_names_and_suffix(self):
        names = prevention.company_names([{"companies": ["Goumi Inc., of Hawaii", "K-Apparel, of Buena Park, Calif."]}])
        self.assertIn("Goumi Inc.", names)
        self.assertIn("Goumi", names)
        self.assertIn("K-Apparel", names)
        self.assertEqual(prevention.names_in("设计阶段确认 goumi 的扣件", names), ["Goumi"])
        self.assertEqual(prevention.names_in("Goumination", names), [])

    def test_visible_text_skips_script(self):
        self.assertNotIn("Acme", prevention.visible_text("<p>推断</p><script>var a='Acme'</script>"))


class Events(unittest.TestCase):
    def test_repo_events_pass(self):
        self.assertEqual(trends.event_problems(trends.load_events(), VOCAB), [])

    def test_unregistered_source_or_wrong_quote_fails(self):
        ev = copy.deepcopy(trends.load_events()[0])
        bad1 = dict(ev, source="SR-99")
        bad2 = dict(ev, quote="The ban is effective November 13, 2022")
        bad3 = dict(ev, date="2022/11/12", families=["fam-nope"])
        out = trends.event_problems([bad1, bad2, bad3], VOCAB)
        self.assertTrue(any("not registered" in b for b in out))
        self.assertTrue(any("word for word" in b for b in out))
        self.assertTrue(any("YYYY-MM-DD" in b for b in out))
        self.assertTrue(any("unknown mechanism family" in b for b in out))

    def test_event_fiscal_year(self):
        self.assertEqual(trends.event_year({"date": "2022-11-12"}, "fiscal"), 2023)
        self.assertEqual(trends.event_year({"date": "2022-11-12"}, "calendar"), 2022)


class Trends(unittest.TestCase):
    def rows(self):
        out = []
        n = 0
        for y, k in ((2020, 2), (2021, 3), (2022, 1), (2023, 4)):
            for _ in range(k):
                n += 1
                out.append(row(n, y, regs=("none",) if n % 2 else ("16cfr1610",)))
        out.append(row(99, 2023, cat="home_textile", fams=("fam-flam", "fam-elec"), regs=("industry-standard",)))
        return out

    def test_rolling_and_split(self):
        rows = self.rows()
        tr = trends.compute(rows, VOCAB, "2023-06-30T00:00:00Z")
        t = tr["all:calendar"]
        self.assertEqual(t["category_rolling"]["apparel"], {"2022": 6, "2023": 8})
        self.assertEqual(t["family_year"]["fam-elec"]["2023"], 1)
        self.assertEqual(t["partial_years"], [2023])
        self.assertEqual(tr["mandatory:calendar"]["n"] + tr["defect:calendar"]["n"], len(rows))
        self.assertEqual(trends.check_trends(tr, rows), [])

    def test_industry_standard_and_none_are_defect(self):
        self.assertFalse(trends.is_mandatory({"regulations": [{"id": "none"}, {"id": "industry-standard"}]}))
        self.assertTrue(trends.is_mandatory({"regulations": [{"id": "none"}, {"id": "16cfr1120"}]}))

    def test_fiscal_2020_partial_and_out_of_windows(self):
        rows = self.rows()
        tr = trends.compute(rows, VOCAB, "2023-12-01T00:00:00Z")
        t = tr["all:fiscal"]
        self.assertIn(2020, t["partial_years"])
        self.assertNotIn("2022", t["category_rolling"]["apparel"])  # window 2020-2022 starts in the partial year

    def test_tampered_rolling_is_caught(self):
        rows = self.rows()
        tr = trends.compute(rows, VOCAB, "")
        tr["all:calendar"]["category_rolling"]["apparel"]["2023"] += 1
        self.assertTrue(trends.check_trends(tr, rows))


REAL_ROWS = C.read_jsonl(classify.OUT)


class InjuryFlags(unittest.TestCase):
    def test_negative_sentence_is_not_an_injury(self):
        t = "The firm has received three incidents of the snaps detaching. No incidents of children putting snaps in their mouths or injuries have been reported."
        self.assertFalse(classify.injury_flags(t)["injury_reported"])

    def test_counted_injuries_and_minor_injuries(self):
        self.assertTrue(classify.injury_flags("The firm has received 16 reports, including one report of scratches.")["injury_reported"])
        self.assertTrue(classify.injury_flags("One report of a pinched lip.")["injury_reported"])
        self.assertTrue(classify.injury_flags("No incidents were reported until 2 injuries have been reported.")["injury_reported"])

    def test_death(self):
        f = classify.injury_flags("Two children died due to asphyxia.")
        self.assertTrue(f["death_reported"] and f["injury_reported"])


class HazardEvent(unittest.TestCase):
    def test_event_without_injury(self):
        f = classify.injury_flags("The firm has received 40 reports of the hearts detaching, including one report of a child choking")
        self.assertFalse(f["injury_reported"])
        self.assertTrue(f["hazard_event_reported"])
        self.assertIn("choking", f["hazard_event_quote"])

    def test_negative_and_mouthing_are_not_events(self):
        for t in ("No reports of choking have been received.", "No incidents or injuries have been reported.",
                  "Skip has received 12 reports of children putting the parts in their mouths. No injuries have been reported."):
            self.assertFalse(classify.injury_flags(t)["hazard_event_reported"], t)

    def test_injury_implies_event_with_quote(self):
        f = classify.injury_flags("The firm has received 27 reports, including one report of a laceration.")
        self.assertTrue(f["hazard_event_reported"])
        self.assertIn("laceration", f["hazard_event_quote"])

    def test_counted_fire_is_an_event(self):
        self.assertTrue(classify.injury_flags("No injuries, but 2 reports of the blanket catching fire.")["hazard_event_reported"])


class RegulationBasis(unittest.TestCase):
    """D-22: regulation labels rest on text that cites a rule, never on a substance keyword."""
    def rules(self):
        return classify.load_rules()

    def regs(self, hazard):
        out = []
        for r in self.rules()["regulations"]:
            m = r["_re"].search(hazard)
            if m and classify.regulation_cited(hazard, m):
                out.append(r["label"])
        return out

    def test_substance_only_gives_no_label(self):
        self.assertEqual(self.regs("The coin purses contain higher phthalate concentration levels. Phthalates can be harmful."), [])
        self.assertEqual(self.regs("Paint on the zipper pull contains levels of lead that exceed the maximums allowed."), [])

    def test_cited_rule_gives_label(self):
        self.assertEqual(self.regs("The jackets contain phthalates that exceed the federal phthalate content standard."), ["16cfr1307"])
        self.assertEqual(self.regs("Paint contains levels of lead that exceed the federal lead paint ban."), ["16cfr1303"])

    def test_every_repo_label_cites_a_rule(self):
        import check
        res = check.Result()
        check.check_regulation_basis(res, REAL_ROWS)
        self.assertEqual(res.fails, [])

    def test_fixed_records(self):
        regs = {r["recall_number"]: [x["id"] for x in r["regulations"]] for r in REAL_ROWS}
        self.assertEqual(regs["27-028"], ["none"])
        self.assertEqual(regs["22-044"], ["none"])
        self.assertEqual(regs["26-300"], ["cpsia-lead-content"])


class InferenceWording(unittest.TestCase):
    def test_latin_words(self):
        self.assertEqual(prevention.latin_words("按 16 CFR 1615 和 ASTM F963 送检"), [])
        self.assertEqual(prevention.latin_words("Pillowfort 的拉链"), ["Pillowfort"])

    def test_mouthing_not_event_and_injury_clause_quote(self):
        f = classify.injury_flags("Hallmark has received four reports of the rings breaking, including one report of a child placing broken parts in their mouth and one report of a pinched lip.")
        self.assertTrue(f["hazard_event_reported"])
        self.assertEqual(f["hazard_event_quote"], "…one report of a pinched lip.")
        self.assertFalse(classify.injury_flags("Twelve reports of children putting the raindrops in their mouths.")["hazard_event_reported"])


class WatchList(unittest.TestCase):
    def test_repo_watch_list(self):
        w = {(x["row"], x["family"]): x for x in cards.watch_list(REAL_ROWS)}
        self.assertIn(("row-textile-toy", "fam-foreign"), w)
        self.assertTrue(any("26-456" in y for y in w[("row-textile-toy", "fam-foreign")]["why"]))
        for key in w:
            self.assertFalse(cards.meets_threshold(cards.cells(REAL_ROWS)[key]))


def card(**kw):
    c = {"id": "rc-test", "file": "rc-test.md", "row": "row-apparel-other", "family": "fam-cord", "tier": "brief",
         "facts": [{"src": "SR-06", "quote": "hood and neck drawstrings on children's upper outerwear", "text": "2T 到 12 码"}],
         "notes": [], "causes": [], "parse_problems": []}
    c.update(kw)
    return c


class Cards(unittest.TestCase):
    def test_repo_cards_pass(self):
        cs = cards.load()
        self.assertEqual(cards.problems(cs, REAL_ROWS, VOCAB), [])
        self.assertEqual(cards.recompute_problems(cs, REAL_ROWS, VOCAB), [])

    def test_missing_card_for_qualifying_cell(self):
        cs = [c for c in cards.load() if c["id"] != "rc-apparel-cord"]
        self.assertEqual(cards.problems(cs, REAL_ROWS, VOCAB), [])  # a warning, not a failure (daily updates)
        self.assertIn(("missing", ("row-apparel-other", "fam-cord"), 9), cards.threshold_warnings(cs, REAL_ROWS))

    def test_card_below_threshold_and_wrong_tier(self):
        cs = cards.load() + [card(id="rc-toy-chem", file="rc-toy-chem.md", row="row-textile-toy", family="fam-chem")]
        self.assertIn(("below", ("row-textile-toy", "fam-chem"), 4), cards.threshold_warnings(cs, REAL_ROWS))
        cs = [dict(c, tier="brief", causes=[]) if c["id"] == "rc-toy-att" else c for c in cards.load()]
        self.assertTrue(any("D-20 says 'full'" in b for b in cards.problems(cs, REAL_ROWS, VOCAB)))

    def test_fact_items(self):
        base = [c for c in cards.load() if c["id"] != "rc-apparel-cord"]
        bad = cards.problems(base + [card(id="rc-apparel-cord", file="rc-apparel-cord.md", facts=[
            {"src": "SR-06", "quote": "drawstrings are fine", "text": "x"},
            {"src": "SR-06", "quote": "hood and neck drawstrings on children's upper outerwear", "text": "长度 99 英寸"},
            {"src": "SR-99", "quote": "x", "text": "x"}], notes=["共 9 条"])], REAL_ROWS, VOCAB)
        self.assertTrue(any("word for word" in b for b in bad))
        self.assertTrue(any("number 99" in b for b in bad))
        self.assertTrue(any("not registered" in b for b in bad))
        self.assertTrue(any("note contains a number" in b for b in bad))

    def test_company_in_causes(self):
        names = prevention.company_names(REAL_ROWS)
        who = next(n for n in names if len(n) > 5)
        cs = [dict(c, causes=c["causes"] + [f"{who} 的按扣有问题"]) if c["id"] == "rc-apparel-att" else c for c in cards.load()]
        self.assertTrue(any("names companies" in b for b in cards.problems(cs, REAL_ROWS, VOCAB)))

    def test_typical_rule(self):
        cell = [r for r in REAL_ROWS if r["display_row"] == "row-home-textile" and "fam-design" in [m["family"] for m in r["mechanisms"]]]
        top = cards.pick_typical(cell, 5)
        self.assertTrue(top[0]["attributes"]["death_reported"])
        self.assertEqual(len(top), 5)


if __name__ == "__main__":
    unittest.main()
