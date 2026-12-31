import csv
import os
import tempfile
import unittest

from telemetri.channel_sim import simulate_band, write_sim_csv
from telemetri.html_report import render_html
from telemetri.analyze import load_runs
from telemetri.linkstats import SeqLossTracker
from telemetri.mission_check import validate_mission_csv


class AdvancedTelemetryTest(unittest.TestCase):
    def test_channel_sim_433_vs_915_and_html_report(self):
        r433 = simulate_band(433.0, max_dist_m=2000.0, duration_s=40, seed=10)
        r915 = simulate_band(915.0, max_dist_m=2000.0, duration_s=40, seed=10)
        self.assertEqual(len(r433), 40)
        # 433 MHz has ~6.5 dB lower FSPL than 915 MHz at identical distance
        self.assertGreater(r433[-1]["margin_db"], r915[-1]["margin_db"] + 6.0)
        self.assertLess(r433[-1]["fspl_db"], r915[-1]["fspl_db"])

        with tempfile.TemporaryDirectory() as tmp:
            p433 = write_sim_csv(r433, os.path.join(tmp, "sim_433.csv"))
            p915 = write_sim_csv(r915, os.path.join(tmp, "sim_915.csv"))
            runs = load_runs([p433, p915])
            out_html = os.path.join(tmp, "report.html")
            html = render_html(runs, out_html, synthetic=True)
            self.assertIn("<svg", html)
            self.assertIn("%2 hedef eşik", html)
            self.assertIn("gerçek saha uçuş ölçümü değildir", html)
            self.assertTrue(os.path.exists(out_html))

    def test_mission_validator(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.csv")
            with open(good, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["lat", "lon", "alt_m"])
                w.writerow([37.72, 30.29, 25])
                w.writerow([37.721, 30.291, 40])
            self.assertEqual(validate_mission_csv(good), [])

            bad = os.path.join(tmp, "bad.csv")
            with open(bad, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["lat", "lon", "alt_m"])
                w.writerow([37.72, 30.29, 150])       # ALT_LIMIT
                w.writerow([37.72, 30.29, 150])       # DUPLICATE_WP
                w.writerow([38.00, 30.29, 40])        # GEOFENCE
            codes = {i.code for i in validate_mission_csv(bad)}
            self.assertIn("ALT_LIMIT", codes)
            self.assertIn("DUPLICATE_WP", codes)
            self.assertIn("GEOFENCE", codes)

    def test_seq_double_wrap_and_reboot(self):
        tr = SeqLossTracker()
        tr.update(1, 1, 254)
        self.assertEqual(tr.update(1, 1, 2), 3)   # 255, 0, 1 lost
        self.assertEqual(tr.update(1, 1, 200), 0) # gap=197 >= 128 -> reset
        self.assertEqual(tr.resets, 1)
        self.assertEqual(tr.lost, 3)


if __name__ == "__main__":
    unittest.main()
