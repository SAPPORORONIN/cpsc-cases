"""End-to-end and unit tests for the batch 1a data layer.

    python3 -m unittest discover -s tests

The records below are SYNTHETIC test data shaped like the API response; they
are not CPSC recalls and never enter data/. Each end-to-end test runs the
scripts in a temporary copy of the repository.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import normalize  # noqa: E402
import report  # noqa: E402


def fake(rid, date, number, title, url, product="Test product"):
    return {
        "RecallID": rid, "RecallNumber": number, "RecallDate": f"{date}T00:00:00",
        "Description": "SYNTHETIC TEST RECORD", "URL": url, "Title": title,
        "ConsumerContact": "n/a", "LastPublishDate": f"{date}T00:00:00",
        "Products": [{"Name": product, "Description": "", "Model": "", "Type": "", "CategoryID": "",
                      "NumberOfUnits": "About 1,000"}],
        "Inconjunctions": [], "Images": [], "Injuries": [{"Name": "None reported"}], "Manufacturers": [],
        "Retailers": [], "Importers": [], "Distributors": [], "SoldAtLabel": None,
        "ManufacturerCountries": [{"Country": "Testland"}], "ProductUPCs": [],
        "Hazards": [{"Name": "SYNTHETIC hazard text", "HazardType": "", "HazardTypeID": ""}],
        "Remedies": [{"Name": "Refund"}], "RemedyOptions": [{"Option": "Refund"}],
    }


A = fake(1, "2020-03-05", "20090", "Acme Recalls Plush Toys Due to Choking Hazard",
         "https://www.cpsc.gov/Recalls/2020/Acme-Recalls-Plush-Toys-Due-to-Choking-Hazard", "Plush toy")
B = fake(2, "2021-10-07", "22001", "Beta Recalls Pajamas Due to Burn Hazard",
         "https://cpsc.gov/Recalls/2022/Beta-Recalls-Pajamas-Due-to-Burn-Hazard?utm_source=x", "Pajamas")
OLD = fake(3, "2019-05-02", "19100", "Old Recalls Blankets Due to Fire Hazard",
           "https://www.cpsc.gov/Recalls/2019/Old-Recalls-Blankets-Due-to-Fire-Hazard")


class Repo:
    def __init__(self):
        self.dir = Path(tempfile.mkdtemp(prefix="cpsc-test-"))
        for name in ("scripts", "config", "integrations"):
            shutil.copytree(REPO / name, self.dir / name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(REPO / "sources.md", self.dir / "sources.md")
        (self.dir / "data" / "raw" / "changes").mkdir(parents=True)
        self.feed = self.dir / "feed"
        self.feed.mkdir()

    def write_feed(self, records):
        for f in self.feed.glob("*.json"):
            f.unlink()
        by_year = {}
        for r in records:
            by_year.setdefault(r["RecallDate"][:4], []).append(r)
        for y, rows in by_year.items():
            (self.feed / f"{y}.json").write_text(json.dumps(rows), encoding="utf-8")

    def run(self, *args):
        return subprocess.run([sys.executable, *args], cwd=self.dir, capture_output=True, text=True)

    def fetch(self):
        return self.run("scripts/fetch.py", "--mode", "full", "--from-dir", str(self.feed))

    def mark_uploaded(self):
        """Simulate the workflow's Release upload (D-14: a snapshot that is not uploaded fails the check)."""
        path = self.dir / "data" / "raw" / "snapshots.json"
        man = json.loads(path.read_text())
        for s in man["snapshots"]:
            s["uploaded"] = True
        path.write_text(json.dumps(man))

    def log(self):
        lines = (self.dir / "data" / "raw" / "fetch-log.jsonl").read_text().splitlines()
        return [json.loads(x) for x in lines]

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()

    def tearDown(self):
        self.repo.close()

    def test_add_change_missing_and_drop_check(self):
        r = self.repo
        r.write_feed([A, B, OLD])
        p = r.fetch()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        first = r.log()[-1]
        self.assertEqual((first["total_records"], first["in_scope_records"], first["added"]), (3, 2, 2))

        # Same data again: nothing new is written to the change log.
        size = sum(f.stat().st_size for f in (r.dir / "data/raw/changes").glob("*"))
        self.assertEqual(r.fetch().returncode, 0)
        self.assertEqual(r.log()[-1]["added"] + r.log()[-1]["changed"], 0)
        self.assertEqual(size, sum(f.stat().st_size for f in (r.dir / "data/raw/changes").glob("*")))

        # One record changed upstream, one more added.
        a2 = copy.deepcopy(A)
        a2["Description"] = "SYNTHETIC TEST RECORD (edited)"
        c = fake(4, "2022-01-06", "22050", "Gamma Recalls Rugs Due to Fall Hazard",
                 "https://www.cpsc.gov/Recalls/2022/Gamma-Recalls-Rugs-Due-to-Fall-Hazard")
        r.write_feed([a2, B, OLD, c])
        self.assertEqual(r.fetch().returncode, 0)
        self.assertEqual((r.log()[-1]["added"], r.log()[-1]["changed"]), (1, 1))

        # B disappears and the total falls from 4 to 3 (75%): the drop check stops the run.
        r.write_feed([a2, OLD, c])
        p = r.fetch()
        self.assertEqual(p.returncode, 3, p.stdout)
        self.assertEqual(len(r.log()), 3, "a failed drop check must not write the log")
        drop = json.loads((r.dir / "build" / "drop.json").read_text())
        self.assertEqual((drop["total_records"], drop["previous_full_total"]), (3, 4))

        # Forced (manual) run records B as missing.
        p = r.run("scripts/fetch.py", "--mode", "full", "--from-dir", str(r.feed), "--force")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(r.log()[-1]["missing"], 1)

        # Normalize, report and check on the result.
        for script in ("scripts/normalize.py", "scripts/report.py"):
            p = r.run(script)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        rows = [json.loads(x) for x in (r.dir / "data/recalls/recalls.jsonl").read_text().splitlines()]
        self.assertEqual([x["recall_id"] for x in rows], [1, 4])
        self.assertEqual(rows[0]["description"], "SYNTHETIC TEST RECORD (edited)")
        r.mark_uploaded()
        p = r.run("scripts/check.py", "--data-layer-only")
        # The forced drop makes count-drop fail; everything else passes.
        self.assertEqual(p.returncode, 1)
        fails = [ln for ln in p.stdout.splitlines() if ln.startswith("FAIL")]
        self.assertTrue(fails and all("[count-drop]" in ln for ln in fails), p.stdout)

    def test_integrations_must_be_empty_without_vocab(self):
        r = self.repo
        r.write_feed([A, B])
        self.assertEqual(r.fetch().returncode, 0)
        r.run("scripts/normalize.py")
        r.run("scripts/report.py")
        r.mark_uploaded()
        self.assertEqual(r.run("scripts/check.py", "--data-layer-only").returncode, 0)
        path = r.dir / "integrations" / "us-reg-monitor.json"
        data = json.loads(path.read_text())
        data["mappings"] = [{"cpsc_cases_id": "flammability-sleepwear", "external_id": "flammability"}]
        path.write_text(json.dumps(data))
        p = r.run("scripts/check.py", "--data-layer-only")
        self.assertEqual(p.returncode, 1)
        self.assertIn("[integrations]", p.stdout)

    def _data_layer_ready(self):
        r = self.repo
        r.write_feed([A, B])
        self.assertEqual(r.fetch().returncode, 0)
        r.run("scripts/normalize.py")
        r.run("scripts/report.py")
        r.mark_uploaded()
        self.assertEqual(r.run("scripts/check.py", "--data-layer-only").returncode, 0)
        return r

    def test_integrations_only_the_d25_file(self):
        """D-25: the link target is us-reg-monitor only; a leftover mapping file for another repo fails."""
        r = self._data_layer_ready()
        (r.dir / "integrations" / "textile-quality-cases.json").write_text('{"mappings": []}')
        p = r.run("scripts/check.py", "--data-layer-only")
        self.assertEqual(p.returncode, 1)
        self.assertIn("integrations/ may only hold us-reg-monitor.json", p.stdout)

    def test_integrations_target_must_be_us_reg_monitor(self):
        r = self._data_layer_ready()
        path = r.dir / "integrations" / "us-reg-monitor.json"
        data = json.loads(path.read_text())
        data["target"] = "SAPPORORONIN/textile-quality-cases"
        path.write_text(json.dumps(data))
        p = r.run("scripts/check.py", "--data-layer-only")
        self.assertEqual(p.returncode, 1)
        self.assertIn("'target' must be 'SAPPORORONIN/us-reg-monitor'", p.stdout)

    def test_bad_structure_is_rejected_before_writing(self):
        r = self.repo
        bad = copy.deepcopy(A)
        bad["RecallID"] = "1"
        r.write_feed([bad])
        p = r.fetch()
        self.assertEqual(p.returncode, 2)
        self.assertFalse((r.dir / "data/raw/fetch-log.jsonl").exists())


class Units(unittest.TestCase):
    def test_url_normalization(self):
        self.assertEqual(normalize.norm_url("https://cpsc.gov/Recalls/2022/X?utm_source=a&utm_medium=b"),
                         ("https://www.cpsc.gov/Recalls/2022/X", ["no-www", "utm-query"]))
        self.assertEqual(normalize.norm_url("hhttps://www.cpsc.gov/Recalls/2023/Y")[0], "https://www.cpsc.gov/Recalls/2023/Y")
        self.assertEqual(normalize.norm_url("https:/www.cpsc.gov/Recalls/2026/Z")[0], "https://www.cpsc.gov/Recalls/2026/Z")
        self.assertEqual(normalize.norm_url(""), (None, []))

    def test_number_display(self):
        self.assertEqual(normalize.number_display("26625"), "26-625")
        self.assertEqual(normalize.number_display("A1"), "A1")

    def test_fiscal_year(self):
        self.assertEqual(report.fy_two_digits("2026-09-30"), "26")
        self.assertEqual(report.fy_two_digits("2026-10-01"), "27")

    def test_hazard_terms(self):
        self.assertEqual(report.hazard_terms("Risk of Serious Injury or Death from Fire and Burn Hazards"), ["fire", "burn"])
        self.assertEqual(report.hazard_terms("Violation of Federal Flammability Standards and Burn Hazard"), ["burn"])

    def test_due_to_phrase(self):
        self.assertEqual(report.due_to_phrase("X Recalls Y Due to Fire Hazard (Recall Alert)"), "Fire Hazard")
        self.assertEqual(report.due_to_phrase("X Recalls Y Due to Burn Hazard; Violate Mandatory Standard"), "Burn Hazard")
        self.assertIsNone(report.due_to_phrase("No phrase here"))

    def test_keyword_regex(self):
        rx = report.kw_regex("crib bumper")
        self.assertTrue(rx.search("Crib Bumpers Recalled"))
        self.assertTrue(rx.search("crib-bumper"))
        self.assertFalse(report.kw_regex("robe").search("wardrobe"))


if __name__ == "__main__":
    unittest.main()
