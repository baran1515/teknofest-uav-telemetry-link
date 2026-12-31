import os
import tempfile
import unittest

from telemetri.antenna_tradeoff import compute_table, half_wave_cm, max_range_km
from telemetri.replay_to_html import run_pipeline


class AntennaAndPipelineTest(unittest.TestCase):
    def test_max_range_ordering(self):
        r433 = max_range_km(20.0, 2.15, 2.15, 1.0, -108.0, 433.0, 10.0)
        r915 = max_range_km(20.0, 2.15, 2.15, 1.0, -108.0, 915.0, 10.0)
        r433_hi = max_range_km(27.0, 2.15, 2.15, 1.0, -108.0, 433.0, 10.0)
        self.assertGreater(r433, r915)
        self.assertGreater(r433_hi, r433)
        self.assertGreater(half_wave_cm(433.0), half_wave_cm(915.0))
        tbl = compute_table()
        self.assertEqual(len(tbl), 15)

    def test_end_to_end_synthetic_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = run_pipeline(out_dir=tmp, duration_s=20, max_dist_m=1800.0)
            self.assertEqual(len(res["csvs"]), 3)
            self.assertTrue(os.path.exists(res["html"]))
            self.assertEqual(res["mission_issues"], [])


if __name__ == "__main__":
    unittest.main()
