"""Tests for batch 1b: scope filter, classification, counting rules, quarantine, issue dedupe,
decision numbering, snapshot verification, gold set and site build.

    python3 -m unittest discover -s tests

Records built here are SYNTHETIC (shaped like normalized records); they are not CPSC recalls.
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import check  # noqa: E402
import classify  # noqa: E402
import gold  # noqa: E402
import issues  # noqa: E402
import quarantine  # noqa: E402
import scope  # noqa: E402
import snapshot_release  # noqa: E402
import stats  # noqa: E402


def rec(rid=1, number="99-001", product="Test product", title="SYNTHETIC title", desc="This recall involves a test product.",
        hazard="SYNTHETIC hazard", units="About 1,000", injuries="None reported", date="2024-05-02"):
    return {"recall_id": rid, "recall_number": number.replace("-", ""), "recall_number_display": number, "recall_number_prefix": number[:2],
            "recall_date": date, "calendar_year": int(date[:4]), "title": title, "url": f"https://www.cpsc.gov/Recalls/2024/test-{rid}",
            "description": desc, "products": [{"name": product, "number_of_units": units}], "hazards": [{"name": hazard}],
            "injuries": [{"name": injuries}], "manufacturers": [], "importers": [], "distributors": [], "retailers": [],
            "manufacturer_countries": ["Testland"]}


RULES = scope.load_rules()
CRULES = classify.load_rules()
VOCAB = classify.load_vocab()


def decide(r, overrides=None):
    return scope.decide(r, RULES, overrides or {})


class ScopeTests(unittest.TestCase):
    def test_product_name_is_primary(self):
        row = decide(rec(product="Children's Pajama Sets"))
        self.assertTrue(row["in_scope"])
        self.assertEqual((row["category"], row["subcategory"]), ("apparel", "child_sleepwear"))
        self.assertEqual(row["evidence"]["field"], "product_name")

    def test_title_alone_never_includes(self):
        row = decide(rec(product="Above-ground pools", title="Company Recalls Plush Toys Due to Choking Hazard"))
        self.assertFalse(row["in_scope"])
        self.assertTrue(row["title_only_hit"])

    def test_exclusion_beats_inclusion(self):
        self.assertFalse(decide(rec(product="Fabric 12-Drawer Dressers with blankets"))["in_scope"])
        self.assertFalse(decide(rec(product="Baby Loungers", desc="The loungers include a head pillow."))["in_scope"])
        self.assertFalse(decide(rec(product="Roller Window Shades"))["in_scope"])

    def test_category_priority(self):
        row = decide(rec(product="Plush Bath Robes for Kids"))
        self.assertEqual(row["category"], "apparel")
        row = decide(rec(product="Children's Neck Pillows", desc="neck pillows in plush fabric"))
        self.assertEqual(row["category"], "home_textile")

    def test_d17_carriers_and_play_tents(self):
        self.assertEqual(decide(rec(product="Sling Carriers"))["subcategory"], "accessory")
        self.assertEqual(decide(rec(product="Children's Play Tents"))["category"], "textile_toy")
        self.assertFalse(decide(rec(product="Bicycle Child Carriers"))["in_scope"])

    def test_textile_toy_synonyms_in_description(self):
        row = decide(rec(product="Bunny Friends Children's Toys", desc="This recall involves bunny toys. The toys consist of a small plush animal."))
        self.assertEqual(row["category"], "textile_toy")
        self.assertEqual(decide(rec(product="Sleepyhead Loveys"))["category"], "textile_toy")

    def test_sleepwear_standard_makes_child_sleepwear(self):
        row = decide(rec(product="Baby Morning Dresses", hazard="The recalled children's loungewear violates the flammability standards for children's sleepwear."))
        self.assertEqual(row["subcategory"], "child_sleepwear")

    def test_override(self):
        ov = {"99-001": {"id": "OV-T", "recall_number": "99-001", "decision": "exclude", "reason": "test", "evidence": "x"}}
        row = decide(rec(product="Children's Pajama Sets"), ov)
        self.assertFalse(row["in_scope"])
        self.assertEqual(row["decided_by"], "override")


class ClassifyTests(unittest.TestCase):
    def classify(self, r):
        s = decide(r)
        self.assertTrue(s["in_scope"])
        return classify.classify(r, s, CRULES, VOCAB, {})

    def test_sleepwear_flammability(self):
        c = self.classify(rec(product="Children's Robes", hazard="The robes fail to meet the federal flammability standards for children's sleepwear, posing a risk of burn injuries to children."))
        self.assertEqual([m["id"] for m in c["mechanisms"]], ["flam-child-sleepwear"])
        self.assertEqual([x["id"] for x in c["regulations"]], ["16cfr1615-1616"])
        self.assertIn("children's sleepwear", c["mechanisms"][0]["quote"])
        self.assertEqual(c["display_row"], "row-child-sleepwear")

    def test_two_mechanisms_and_no_regulation(self):
        c = self.classify(rec(product="Infant rompers", hazard="The snaps on the garments can detach and also expose small sharp prongs, posing choking and laceration hazards."))
        self.assertEqual(sorted(m["id"] for m in c["mechanisms"]), ["att-snap", "sharp-edge"])
        self.assertEqual([x["id"] for x in c["regulations"]], ["none"])

    def test_unclassified_placeholder(self):
        c = self.classify(rec(product="Children's Pajama Sets", hazard="Something new."))
        self.assertEqual(c["mechanisms"][0]["id"], "unclassified")

    def test_units_and_injuries(self):
        self.assertEqual(classify.parse_units("About 2.2 million"), (2200000, "about"))
        self.assertEqual(classify.parse_units("About 111,000 units have been sold in the United States and about 1,800 in Mexico"), (111000, "about"))
        self.assertEqual(classify.parse_units("4008"), (4008, "plain"))
        self.assertEqual(classify.parse_units("Several"), (None, "unparsed"))
        none = {"injury_reported": False, "death_reported": False, "hazard_event_reported": False, "hazard_event_quote": ""}  # event flag: D-21
        self.assertEqual(classify.injury_flags("None reported"), none)
        self.assertEqual(classify.injury_flags("The firm has received 3 reports. No injuries have been reported."), none)
        self.assertTrue(classify.injury_flags("Two girls became entrapped and died due to asphyxia.")["death_reported"])
        self.assertTrue(classify.injury_flags("including 17 reports of burn injuries")["injury_reported"])


def crow(rid, cat="apparel", mech="flam-child-sleepwear", number=None, units=1000):
    fam = VOCAB["mechanisms"][mech]["family"] if mech != "unclassified" else None
    sub = {"apparel": "child_sleepwear", "textile_toy": "plush", "home_textile": "bedding"}[cat]
    row = {"apparel": "row-child-sleepwear", "textile_toy": "row-textile-toy", "home_textile": "row-home-textile"}[cat]
    return {"recall_id": rid, "recall_number": number or f"24-{rid:03d}", "calendar_year": 2024, "fiscal_year": 2024, "category": cat,
            "subcategory": sub, "display_row": row, "cross_scope": False, "mechanisms": [{"id": mech, "family": fam}],
            "hazards": [{"id": "burn"}], "regulations": [{"id": "none"}],
            "attributes": {"units_us": units, "death_reported": False, "injury_reported": False}}


class CountingTests(unittest.TestCase):
    def test_relations_hold_and_break(self):
        rows = [crow(1), crow(2, "textile_toy", "att-eyes"), crow(3, "home_textile", "elec-overheat", units=None)]
        st = stats.compute(rows, VOCAB)
        self.assertEqual(stats.check_counting(st, rows), [])
        self.assertEqual(st["units"]["home_textile"]["undisclosed"], 1)
        broken = copy.deepcopy(st)
        broken["by_category"]["apparel"] += 1
        self.assertTrue(stats.check_counting(broken, rows))
        broken = copy.deepcopy(st)
        broken["matrix"]["row-textile-toy"]["fam-att"] = 5
        self.assertTrue(stats.check_counting(broken, rows))

    def test_real_data_counting(self):
        rows = [json.loads(l) for l in (REPO / "data/recalls/classified.jsonl").read_text(encoding="utf-8").splitlines()]
        st = stats.compute(rows, VOCAB)
        self.assertEqual(stats.check_counting(st, rows), [])
        self.assertEqual(sum(st["by_category"].values()), st["total"])


class QuarantineTests(unittest.TestCase):
    def setUp(self):
        self.prev = [crow(i) for i in range(1, 41)] + [crow(i, "home_textile", "elec-overheat") for i in range(41, 51)]
        self.log = [{"mode": "full", "total_records": 10000, "added": 0}, {"mode": "incremental", "added": 3}]

    def ids(self, res):
        return [c["id"] for c in res["conditions"]]

    def test_clear(self):
        new = self.prev + [crow(51)]
        self.assertEqual(self.ids(quarantine.evaluate(self.prev, new, self.log)), [])

    def test_q1_count_drop(self):
        log = self.log + [{"mode": "full", "total_records": 9800, "added": 0}]
        self.assertIn("Q1", self.ids(quarantine.evaluate(self.prev, self.prev, log)))

    def test_q2_too_many_new(self):
        self.assertIn("Q2", self.ids(quarantine.evaluate(self.prev, self.prev, self.log + [{"mode": "incremental", "added": 61}])))
        new = self.prev + [crow(100 + i) for i in range(11)]
        self.assertIn("Q2", self.ids(quarantine.evaluate(self.prev, new, self.log)))

    def test_q3_distribution(self):
        new = self.prev + [crow(100 + i, "textile_toy", "att-eyes") for i in range(3)]
        self.assertIn("Q3", self.ids(quarantine.evaluate(self.prev, new, self.log)))

    def test_q4_label_changed(self):
        new = copy.deepcopy(self.prev)
        new[0]["mechanisms"] = [{"id": "att-snap", "family": "fam-att"}]
        res = quarantine.evaluate(self.prev, new, self.log)
        self.assertIn("Q4", self.ids(res))
        self.assertIn(new[0]["recall_number"], res["conditions"][-1]["recalls"])

    def test_q5_unclassified(self):
        new = self.prev + [crow(101, mech="unclassified"), crow(102, mech="unclassified"), crow(103)]
        res = quarantine.evaluate(self.prev, new, self.log)
        self.assertIn("Q5", self.ids(res))
        new = self.prev + [crow(101, mech="unclassified"), crow(102), crow(103), crow(104)]
        self.assertNotIn("Q5", self.ids(quarantine.evaluate(self.prev, new, self.log)))


class FakeGitHub:
    def __init__(self):
        self.issues, self.comments_by = [], {}

    def open_issues(self, label):
        return [i for i in self.issues if label in i["labels"]]

    def comments(self, number):
        return self.comments_by.get(number, [])

    def create(self, title, body, labels):
        i = {"number": len(self.issues) + 1, "title": title, "body": body, "labels": labels}
        self.issues.append(i)
        return i

    def comment(self, number, body):
        self.comments_by.setdefault(number, []).append({"body": body})


class IssueDedupeTests(unittest.TestCase):
    def test_pending_single_issue_no_repeats(self):
        gh = FakeGitHub()
        self.assertEqual(issues.pending(gh, ["26-001", "26-002"])["action"], "create")
        self.assertEqual(issues.pending(gh, ["26-002"])["action"], "none")
        r = issues.pending(gh, ["26-002", "26-003"])
        self.assertEqual((r["action"], r["added"]), ("comment", ["26-003"]))
        self.assertEqual(issues.pending(gh, ["26-003"])["action"], "none")
        self.assertEqual(len(gh.issues), 1)
        self.assertEqual(issues.pending(gh, [])["action"], "none")

    def test_quarantine_one_issue_per_condition(self):
        gh = FakeGitHub()
        res = {"conditions": [{"id": "Q2", "name": "too-many-new", "detail": "x", "recalls": ["26-001"]}]}
        self.assertEqual(issues.quarantine(gh, res)[0]["action"], "create")
        self.assertEqual(issues.quarantine(gh, res)[0]["action"], "comment")
        res2 = {"conditions": [{"id": "Q4", "name": "label-changed", "detail": "y"}]}
        self.assertEqual(issues.quarantine(gh, res2)[0]["action"], "create")
        self.assertEqual(len(gh.issues), 2)


class DecisionNumberingTests(unittest.TestCase):
    def test_problems(self):
        self.assertEqual(check.numbering_problems({"D": [1, 2, 3], "R": [1, 2]}), [])
        self.assertTrue(any("missing" in p for p in check.numbering_problems({"D": [1, 3], "R": [1]})))
        self.assertTrue(any("repeated" in p for p in check.numbering_problems({"D": [1, 2, 2], "R": [1]})))

    def test_parse_ignores_handling_tables(self):
        text = "| D-01 | a |\n| D-02 | b |\n| R-01 | c |\n| R-01 意见 | 处理 |\n| 之一 | x |"
        self.assertEqual(check.decision_numbers(text), {"D": [1, 2], "R": [1]})

    def test_repository_log(self):
        nums = check.decision_numbers((REPO / "docs/decisions.md").read_text(encoding="utf-8"))
        self.assertEqual(check.numbering_problems(nums), [])


class SnapshotTests(unittest.TestCase):
    def test_verify(self):
        man = json.loads((REPO / "data/raw/snapshots.json").read_text(encoding="utf-8"))
        good = man["snapshots"][0]["sha256"]
        self.assertEqual(snapshot_release.verify(fetch=lambda tag, name: good), [])
        self.assertTrue(snapshot_release.verify(fetch=lambda tag, name: "0" * 64))


class GoldTests(unittest.TestCase):
    def test_gold_reproduced(self):
        self.assertEqual(gold.compare(), [])
        k = gold.summary()
        self.assertGreaterEqual(sum(k.values()), 100)
        self.assertTrue(k.get("negative") and k.get("boundary") and k.get("positive"))


class SiteTests(unittest.TestCase):
    def test_pages_carry_required_notes(self):
        import build_site
        pages, st = build_site.build()
        out = build_site.OUT
        for name in pages:
            self.assertIn("召回次数", (out / name).read_text(encoding="utf-8"))
        mech = (out / "mechanisms.html").read_text(encoding="utf-8")
        self.assertIn(build_site.MULTI, mech)
        self.assertIn("服装·儿童睡衣", mech)
        method = (out / "method.html").read_text(encoding="utf-8")
        self.assertIn("已排除：卷帘和百叶窗饰", method)


if __name__ == "__main__":
    unittest.main()


class ReviewFixTests(unittest.TestCase):
    """Fixes from the batch 1b read-only review."""

    def test_q1_from_drop_file(self):
        drop = {"total_records": 9800, "previous_full_total": 10144, "drop_ratio": 0.99}
        res = quarantine.evaluate([], [], [], drop=drop)
        self.assertEqual([c["id"] for c in res["conditions"]], ["Q1"])
        self.assertTrue(res["quarantined"])

    def test_accept_lets_one_condition_through(self):
        prev = [crow(i) for i in range(1, 41)]
        new = copy.deepcopy(prev)
        new[0]["mechanisms"] = [{"id": "att-snap", "family": "fam-att"}]
        log = [{"mode": "incremental", "added": 1}]
        self.assertTrue(quarantine.evaluate(prev, new, log)["quarantined"])
        res = quarantine.evaluate(prev, new, log, accept=["Q4"])
        self.assertFalse(res["quarantined"])
        self.assertEqual([c["id"] for c in res["accepted"]], ["Q4"])
        new2 = new + [crow(100 + i) for i in range(11)]
        res = quarantine.evaluate(prev, new2, log, accept=["Q4"])
        self.assertEqual([c["id"] for c in res["conditions"]], ["Q2"])

    def test_audit_consistency(self):
        import audit
        data = {"items": [{"layer": "random", "recall_number": "99-001", "should_include": False},
                          {"layer": "risk", "recall_number": "99-002", "should_include": True}]}
        scope_rows = [{"recall_number": "99-001", "in_scope": True}, {"recall_number": "99-002", "in_scope": False}]
        self.assertEqual(len(audit.consistency(data, scope_rows)), 2)
        self.assertEqual(audit.consistency(data, [{"recall_number": "99-001", "in_scope": False},
                                                  {"recall_number": "99-002", "in_scope": True}]), [])

    def test_unknown_mechanism_id_is_a_clear_error(self):
        vocab = copy.deepcopy(VOCAB)
        del vocab["mechanisms"]["flam-child-sleepwear"]
        r = rec(product="Children's Robes", hazard="The robes fail to meet the flammability standards for children's sleepwear, posing a risk of burn injuries.")
        with self.assertRaises(ValueError):
            classify.classify(r, decide(r), CRULES, vocab, {})

    def test_none_label_wording(self):
        self.assertEqual(VOCAB["regulations"]["none"]["zh"], "原文未写明法规")
