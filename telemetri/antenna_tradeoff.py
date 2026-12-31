#!/usr/bin/env python3
"""RF antenna & transmit-power trade-off calculator (433 / 868 / 915 MHz).

Analytical free-space calculations (no field logs claimed): compares maximum
theoretical link distance for a target fade margin, required 60% first-Fresnel
clearance height, and half-wave dipole length across common radio setups.
"""
from __future__ import annotations

import argparse
import math

from telemetri.linkstats import fresnel_radius_m, fspl_db

PROFILES = [
    ("Dipole 2.15 dBi / 100 mW", 20.0, 2.15, 2.15, 1.0),
    ("Dipole 2.15 dBi / 500 mW", 27.0, 2.15, 2.15, 1.0),
    ("Yerde 6 dBi Patch / 100 mW", 20.0, 2.15, 6.0, 1.5),
    ("Yerde 9 dBi Yagi / 100 mW", 20.0, 2.15, 9.0, 1.5),
    ("Yerde 9 dBi Yagi / 1 W", 30.0, 2.15, 9.0, 2.0),
]


def max_range_km(tx_dbm: float, gtx_dbi: float, grx_dbi: float, cable_db: float,
                 sens_dbm: float, freq_mhz: float, fade_margin_db: float = 10.0) -> float:
    """Invert FSPL equation to find max free-space range [km] at given margin."""
    allow_fspl = tx_dbm + gtx_dbi + grx_dbi - cable_db - sens_dbm - fade_margin_db
    return 10.0 ** ((allow_fspl - 20.0 * math.log10(freq_mhz) - 32.44) / 20.0)


def half_wave_cm(freq_mhz: float) -> float:
    """Approximate half-wave dipole length in cm (0.95 velocity factor)."""
    return (29979.2458 / freq_mhz) * 0.5 * 0.95


def compute_table(bands=(433.0, 868.0, 915.0), sens_dbm=-108.0, fade_margin_db=10.0) -> list[dict]:
    rows = []
    for label, tx, gtx, grx, cable in PROFILES:
        for f in bands:
            r_km = max_range_km(tx, gtx, grx, cable, sens_dbm, f, fade_margin_db)
            clr_m = 0.6 * fresnel_radius_m(min(r_km, 5.0), f)
            rows.append({
                "setup": label,
                "band_mhz": int(f),
                "tx_dbm": tx,
                "max_range_km": round(r_km, 2),
                "fspl_1km_db": round(fspl_db(1.0, f), 2),
                "fresnel60_at_5km_m": round(clr_m, 1),
                "dipole_cm": round(half_wave_cm(f), 1),
            })
    return rows


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sens", type=float, default=-108.0)
    ap.add_argument("--margin", type=float, default=10.0)
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args(argv)
    rows = compute_table(sens_dbm=args.sens, fade_margin_db=args.margin)
    if args.markdown:
        print(f"| Kurulum | Bant | Teorik Menzil ({args.margin:.0f} dB marj) | 5 km %60 Fresnel | Dipol lambda/2 |")
        print("|---|---:|---:|---:|---:|")
        for r in rows:
            print(f"| {r['setup']} | {r['band_mhz']} MHz | {r['max_range_km']:.1f} km | "
                  f"{r['fresnel60_at_5km_m']:.1f} m | {r['dipole_cm']:.1f} cm |")
    else:
        for r in rows:
            print(f"{r['setup']:<28} {r['band_mhz']:>3} MHz  range={r['max_range_km']:>5.1f} km  "
                  f"Fresnel60={r['fresnel60_at_5km_m']:>4.1f} m  dipole={r['dipole_cm']:>4.1f} cm")


if __name__ == "__main__":
    main()
