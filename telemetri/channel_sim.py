#!/usr/bin/env python3
"""Synthetic RF channel & Gilbert-Elliott burst-loss simulator (no hardware needed).

Models distance-dependent FSPL, SiK RADIO_STATUS quantization, fade margin,
and correlated burst losses across 433 / 868 / 915 MHz bands. All outputs are
explicitly synthetic simulation data (NOT field measurement logs).
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import random

from telemetri.linkstats import (
    SIK_OFFSET_DBM,
    SIK_SCALE,
    SeqLossTracker,
    fresnel_radius_m,
    fspl_db,
    link_grade,
    link_margin_db,
)


def _dbm_to_sik_raw(dbm: float) -> int:
    return max(0, min(255, round((dbm - SIK_OFFSET_DBM) * SIK_SCALE)))


def simulate_band(
    band_mhz: float,
    max_dist_m: float = 3000.0,
    duration_s: int = 120,
    rate_hz: int = 10,
    tx_dbm: float = 20.0,
    gtx_dbi: float = 2.15,
    grx_dbi: float = 2.15,
    cable_db: float = 1.0,
    sens_dbm: float = -108.0,
    noise_dbm: float = -105.0,
    p_gb: float = 0.015,
    p_bg: float = 0.35,
    loss_in_bad: float = 0.65,
    seed: int = 42,
) -> list[dict]:
    """Return 1-Hz synthetic monitor rows matching `telemetri/analyze.py` columns."""
    rng = random.Random(seed)
    tracker = SeqLossTracker()
    in_bad = False
    seq = 0
    rows: list[dict] = []

    for sec in range(1, duration_s + 1):
        dist_m = max(50.0, max_dist_m * (sec / duration_s))
        dist_km = dist_m / 1000.0
        path_loss = fspl_db(dist_km, band_mhz)
        margin = link_margin_db(tx_dbm, gtx_dbi, grx_dbi, cable_db, dist_km, band_mhz, sens_dbm)
        rx_dbm = sens_dbm + margin + rng.gauss(0.0, 2.0)
        rssi_raw = _dbm_to_sik_raw(rx_dbm)
        noise_raw = _dbm_to_sik_raw(noise_dbm + rng.gauss(0.0, 0.8))
        snr_db = (rssi_raw - noise_raw) / SIK_SCALE

        # Higher probability of drop as margin tightens, plus Gilbert-Elliott bursts
        margin_drop_p = 0.0 if margin >= 18.0 else min(0.5, max(0.0, (18.0 - margin) * 0.018))
        win_rx = 0
        win_lost = 0
        for _ in range(rate_hz):
            in_bad = (rng.random() >= p_bg) if in_bad else (rng.random() < p_gb)
            dropped = (in_bad and rng.random() < loss_in_bad) or (rng.random() < margin_drop_p)
            if dropped:
                win_lost += 1
            else:
                tracker.update(1, 1, seq & 0xFF)
                win_rx += 1
            seq += 1

        rtt_ms = 24.0 + dist_km * 1.4 + (14.0 if in_bad else 0.0) + abs(rng.gauss(0.0, 3.0))
        rows.append({
            "t_s": sec,
            "band_mhz": int(band_mhz),
            "dist_m": round(dist_m, 1),
            "fspl_db": round(path_loss, 2),
            "margin_db": round(margin, 2),
            "fresnel_r_m": round(fresnel_radius_m(dist_km, band_mhz), 2),
            "rssi_dbm": round(rx_dbm, 1),
            "snr_db": round(snr_db, 1),
            "grade": link_grade(snr_db),
            "rtt_ms": round(rtt_ms, 1),
            "att_hz": win_rx,
            "rx_pkts": tracker.received,
            "lost_pkts": tracker.lost,
            "loss_pct_1s": round(100.0 * win_lost / max(1, win_rx + win_lost), 2),
        })
    return rows


def write_sim_csv(rows: list[dict], path: str) -> str:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return path


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bands", type=float, nargs="+", default=[433.0, 868.0, 915.0])
    ap.add_argument("--max-dist-m", type=float, default=3000.0)
    ap.add_argument("--duration-s", type=int, default=120)
    ap.add_argument("--out-dir", default="sim_logs")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)

    for idx, band in enumerate(args.bands):
        rows = simulate_band(band, max_dist_m=args.max_dist_m, duration_s=args.duration_s,
                             seed=args.seed + idx)
        out = os.path.join(args.out_dir, f"sim_{int(band)}mhz.csv")
        write_sim_csv(rows, out)
        last = rows[-1]
        tot = max(1, last["rx_pkts"] + last["lost_pkts"])
        loss_pct = 100.0 * last["lost_pkts"] / tot
        print(f"[SYNTHETIC] {int(band)} MHz: rx={last['rx_pkts']} lost={last['lost_pkts']} "
              f"({loss_pct:.2f}% | hedef <%2) min_margin={min(r['margin_db'] for r in rows):.1f} dB -> {out}")


if __name__ == "__main__":
    main()
