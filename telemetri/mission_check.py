#!/usr/bin/env python3
"""Offline validator for CSV waypoint missions before MAVLink upload."""
from __future__ import annotations

import argparse
import csv
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Issue:
    row: int
    code: str
    detail: str


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2.0 * r * math.asin(math.sqrt(a))


def validate_mission_csv(path: str, max_alt_m: float = 120.0, max_radius_m: float = 1500.0) -> list[Issue]:
    issues: list[Issue] = []
    raw_lines = []
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            raw_lines.append(s)
    if not raw_lines:
        return [Issue(0, "EMPTY", "Görev dosyasında hiç waypoint yok.")]

    # Support either headered CSV (lat,lon,alt_m) or headerless 3-column CSV
    first_cells = [c.strip().lower() for c in next(csv.reader([raw_lines[0]]))]
    if any(k in first_cells for k in ("lat", "latitude")):
        rows = list(csv.DictReader(raw_lines))
    else:
        rows = []
        for ln in raw_lines:
            parts = [c.strip() for c in next(csv.reader([ln]))]
            if len(parts) < 3:
                rows.append({"lat": None, "lon": None, "alt_m": None})
            else:
                rows.append({"lat": parts[0], "lon": parts[1], "alt_m": parts[2]})
    home = None
    prev = None
    for idx, r in enumerate(rows, start=1):
        try:
            lat = float(r.get("lat") or r.get("latitude"))
            lon = float(r.get("lon") or r.get("longitude"))
            alt = float(r.get("alt") or r.get("alt_m") or 0.0)
        except (TypeError, ValueError):
            issues.append(Issue(idx, "BAD_NUMBER", f"Geçersiz sayısal değer: {r}"))
            continue

        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            issues.append(Issue(idx, "BAD_COORD", f"Koordinat aralık dışı: ({lat}, {lon})"))
            continue
        if alt < 0.0 or alt > max_alt_m:
            issues.append(Issue(idx, "ALT_LIMIT", f"İrtifa sınır dışı ({alt:.1f} m > {max_alt_m:.0f} m)."))

        if home is None:
            home = (lat, lon)
        else:
            d_home = haversine_m(home[0], home[1], lat, lon)
            if d_home > max_radius_m:
                issues.append(Issue(idx, "GEOFENCE", f"Home noktasından çok uzak: {d_home:.0f} m > {max_radius_m:.0f} m."))

        if prev is not None and haversine_m(prev[0], prev[1], lat, lon) < 0.5 and abs(alt - prev[2]) < 0.5:
            issues.append(Issue(idx, "DUPLICATE_WP", "Önceki waypoint ile aynı konum/irtifa."))
        prev = (lat, lon, alt)

    return issues


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mission_csv")
    ap.add_argument("--max-alt-m", type=float, default=120.0)
    ap.add_argument("--max-radius-m", type=float, default=1500.0)
    args = ap.parse_args(argv)
    issues = validate_mission_csv(args.mission_csv, args.max_alt_m, args.max_radius_m)
    if not issues:
        print(f"OK: {args.mission_csv} passed all mission checks.")
        return
    for it in issues:
        print(f"[{it.code}] row {it.row}: {it.detail}")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
