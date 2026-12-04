import json
import statistics
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from flexproof.finding import finding_copy, placebo_severity
from flexproof.replay import METER, assess, extract, valid_hour


class ReplayContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = extract(Path("out/electricity.csv"), METER, "source-label")
        cls.evidence = json.loads(Path("dist/evidence.json").read_text())

    def test_known_observed_difference(self):
        w = self.evidence["windows"][0]
        self.assertEqual(w["complete_hours"], 3)
        self.assertAlmostEqual(w["summary"]["signed_delta_kwh"], 21.5641, places=4)
        self.assertAlmostEqual(w["summary"]["mean_delta_kw"], 21.5641 / 3, places=6)

    def test_export_replays_without_source_engine(self):
        for w in self.evidence["windows"][:2]:
            total = 0
            for row in w["intervals"]:
                baseline = statistics.median(value for _, value in row["sample"])
                self.assertAlmostEqual(row["baseline"], baseline, places=6)
                difference = baseline - row["observed"]
                self.assertAlmostEqual(row["delta"], difference, places=6)
                total += difference
                self.assertTrue(all(t < w["start"] for t, _ in row["sample"]))
            self.assertAlmostEqual(total, w["summary"]["signed_delta_kwh"], places=2)
            self.assertTrue(all(p["start"] < w["start"] for p in w["diagnostics"]["placebos"]))

    def test_real_gap_and_duplicate(self):
        missing = self.evidence["windows"][2]
        self.assertEqual(missing["status"], "insufficient")
        self.assertEqual([i["timestamp"] for i in missing["issues"]],
                         ["2017-02-14T19:00:00", "2017-02-14T20:00:00"])
        self.assertIsNone(missing["summary"])
        when = datetime.fromisoformat(self.evidence["windows"][0]["start"])
        same = next(x for x in self.records if x.when == when)
        duplicate = assess([*self.records, same], when, 3)
        self.assertEqual(duplicate["status"], "insufficient")
        self.assertEqual(duplicate["issues"], [{"timestamp": when.isoformat(), "reason": "Duplicate measured intervals"}])

    def test_future_data_cannot_change_baseline(self):
        train_start = datetime.fromisoformat(self.evidence["windows"][0]["start"])
        baseline = assess(self.records, train_start, 3)
        changed = [x for x in self.records if x.when < train_start + timedelta(hours=3)]
        self.assertEqual(assess(changed, train_start, 3), baseline)

    def test_negative_sign_export(self):
        window = self.evidence["windows"][1]
        self.assertLess(window["summary"]["signed_delta_kwh"], 0)
        self.assertLess(window["summary"]["mean_delta_kw"], 0)
        self.assertTrue(all(row["delta"] < 0 for row in window["intervals"]))
        self.assertIn(",-", Path("dist/window-2.csv").read_text())

    def test_dst_repeated_hour_is_unique_in_utc(self):
        first = valid_hour("2024-11-03T01:00:00-04:00", "UTC")
        second = valid_hour("2024-11-03T01:00:00-05:00", "UTC")
        self.assertEqual(first.utcoffset(), timedelta(0))
        self.assertEqual(second - first, timedelta(hours=1))
        with self.assertRaises(ValueError):
            valid_hour("2024-11-03T01:00:00", "UTC")

    def test_headline_matches_placebo_errors(self):
        window = self.evidence["windows"][0]
        delta = abs(Decimal(str(window["summary"]["signed_delta_kwh"])))
        counted = sum(
            abs(Decimal(str(row["total_error_kwh"]))) >= delta
            for row in window["diagnostics"]["placebos"]
        )
        stats = placebo_severity(window)
        headline = self.evidence["headline"]
        self.assertEqual(counted, 9)
        self.assertEqual(len(window["diagnostics"]["placebos"]), 16)
        self.assertEqual(stats["placebos_at_least_as_large"], counted)
        self.assertEqual(stats["placebo_windows"], 16)
        self.assertFalse(stats["direction_robust"])
        self.assertEqual(headline["count_label"], "9 of 16")
        self.assertEqual(headline["placebos_at_least_as_large"], 9)
        self.assertEqual(headline["metered_hours"], 14155)
        copy = finding_copy(stats, self.evidence["meter"], self.evidence["metered_hours"])
        self.assertEqual(copy["body"], headline["body"])
        self.assertIn("the sign is not robust", headline["body"])
        self.assertIn("+21.5641 kWh", headline["body"])
        self.assertEqual(headline["facts"][3]["value"], "9.1578 vs 9.3695 kWh")
        page = Path("dist/index.html").read_text()
        self.assertIn('href="/"', page)
        self.assertIn("9 of 16", page)
        self.assertIn("Earlier Wednesday afternoons", page)
        self.assertIn("+21.5641", page)
        self.assertTrue((Path("dist") / "favicon.svg").is_file())
        self.assertEqual(page.count("<circle "), 16)
        self.assertIn(self.evidence["source_sha256"], page)

    def test_earlier_baseline_error_is_visible(self):
        window = self.evidence["windows"][0]
        lo, hi = window["summary"]["historical_error_sensitivity_kwh"]
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        self.assertGreaterEqual(window["diagnostics"]["complete_placebo_windows"], 8)
        self.assertGreater(window["diagnostics"]["rmse_kwh"], 0)


if __name__ == "__main__":
    unittest.main()
