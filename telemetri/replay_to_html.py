#!/usr/bin/env python3
"""One-command synthetic demo pipeline: channel_sim -> analyze -> html_report -> mission_check."""
from __future__ import annotations

import argparse
import os

from telemetri import analyze, channel_sim, html_report, mission_check


def run_pipeline(out_dir: str = "demo_bundle", duration_s: int = 45,
                 max_dist_m: float = 2500.0, mission_csv: str = "config/example_mission.csv") -> dict:
    os.makedirs(out_dir, exist_ok=True)
    log_dir = os.path.join(out_dir, "logs")
    rep_dir = os.path.join(out_dir, "reports")
    os.makedirs(log_dir, exist_ok=True)
    os.makedirs(rep_dir, exist_ok=True)

    csv_paths = []
    for idx, band in enumerate((433.0, 868.0, 915.0)):
        rows = channel_sim.simulate_band(band, max_dist_m=max_dist_m, duration_s=duration_s, seed=42 + idx)
        p = os.path.join(log_dir, f"sim_{int(band)}mhz.csv")
        channel_sim.write_sim_csv(rows, p)
        csv_paths.append(p)

    runs = analyze.load_runs(csv_paths)
    html_path = os.path.join(rep_dir, "telemetry_report.html")
    html_report.render_html(runs, html_path, synthetic=True)

    issues = mission_check.validate_mission_csv(mission_csv) if os.path.exists(mission_csv) else []
    return {"csvs": csv_paths, "html": html_path, "mission_issues": issues}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default="demo_bundle")
    ap.add_argument("--duration-s", type=int, default=45)
    ap.add_argument("--max-dist-m", type=float, default=2500.0)
    args = ap.parse_args(argv)
    res = run_pipeline(args.out_dir, args.duration_s, args.max_dist_m)
    print(f"[SYNTHETIC DEMO] wrote {len(res['csvs'])} CSVs + {res['html']}, mission issues={len(res['mission_issues'])}")


if __name__ == "__main__":
    main()
