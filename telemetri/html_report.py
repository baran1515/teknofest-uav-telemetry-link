#!/usr/bin/env python3
"""Standalone dark-theme HTML report generator with inline SVG charts."""
from __future__ import annotations

import argparse
import math
import os

from telemetri.analyze import _f, load_runs, summarize


def _svg_multi(runs, x_key, y_key, title, y_unit, ref_y=None, ref_label=None):
    w, h = 760, 210
    pad_l, pad_r, pad_t, pad_b = 54, 18, 30, 30
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    palette = ["#38bdf8", "#f5b041", "#34d399", "#a78bfa"]

    xs_all, ys_all = [], []
    for _, rows in runs:
        xs_all += [_f(r.get(x_key)) for r in rows if not math.isnan(_f(r.get(x_key)))]
        ys_all += [_f(r.get(y_key)) for r in rows if not math.isnan(_f(r.get(y_key)))]
    if ref_y is not None:
        ys_all.append(ref_y)
    if not xs_all or not ys_all:
        return ""
    xmin, xmax = min(xs_all), max(xs_all)
    ymin, ymax = min(ys_all), max(ys_all)
    dx, dy = (xmax - xmin) or 1.0, (ymax - ymin) or 1.0

    polylines = []
    legends = []
    for i, (name, rows) in enumerate(runs):
        col = palette[i % len(palette)]
        pts = []
        for r in rows:
            xv, yv = _f(r.get(x_key)), _f(r.get(y_key))
            if math.isnan(xv) or math.isnan(yv):
                continue
            px = pad_l + (xv - xmin) / dx * pw
            py = pad_t + ph - (yv - ymin) / dy * ph
            pts.append(f"{px:.1f},{py:.1f}")
        polylines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" points="{" ".join(pts)}"/>')
        legends.append(f'<span style="color:{col};margin-right:12px">&#9632; {name}</span>')

    ref_svg = ""
    if ref_y is not None:
        ry = pad_t + ph - (ref_y - ymin) / dy * ph
        ref_svg = (
            f'<line x1="{pad_l}" y1="{ry:.1f}" x2="{w-pad_r}" y2="{ry:.1f}" stroke="#ef4444" stroke-dasharray="5 4" stroke-width="1.4"/>'
            f'<text x="{w-pad_r-4}" y="{max(pad_t+10, ry-4):.1f}" text-anchor="end" fill="#fca5a5" font-size="10" font-family="monospace">{ref_label or ref_y}</text>'
        )
    return (
        f'<div style="margin-bottom:14px">'
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
        f'<rect width="{w}" height="{h}" rx="10" fill="#08111f" stroke="#1e293b"/>'
        f'<text x="{pad_l}" y="19" fill="#e2e8f0" font-size="12" font-weight="bold" font-family="monospace">{title} ({y_unit})</text>'
        f'<text x="8" y="{pad_t+8}" fill="#94a3b8" font-size="10" font-family="monospace">{ymax:.1f}</text>'
        f'<text x="8" y="{pad_t+ph}" fill="#94a3b8" font-size="10" font-family="monospace">{ymin:.1f}</text>'
        f'<text x="{pad_l}" y="{h-10}" fill="#94a3b8" font-size="10" font-family="monospace">{xmin:.0f} m</text>'
        f'<text x="{w-pad_r-36}" y="{h-10}" fill="#94a3b8" font-size="10" font-family="monospace">{xmax:.0f} m</text>'
        f'{ref_svg}{"".join(polylines)}</svg>'
        f'<div style="font-size:11px;font-family:monospace;margin-top:4px">{"".join(legends)}</div></div>'
    )


def render_html(runs, out_path: str, synthetic: bool = True) -> str:
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    summaries = [summarize(n, r) for n, r in runs]
    svg_loss = _svg_multi(runs, "dist_m", "loss_pct_1s", "Paket Kaybı (1 s) vs Mesafe", "%", ref_y=2.0, ref_label="%2 hedef eşik")
    svg_rssi = _svg_multi(runs, "dist_m", "rssi_dbm", "RSSI vs Mesafe", "dBm")
    svg_snr = _svg_multi(runs, "dist_m", "snr_db", "SNR vs Mesafe", "dB", ref_y=10.0, ref_label="10 dB sınır")

    note = ("Sentetik simülasyon veya kısa menzil doğrulama test kaydıdır; gerçek saha uçuş ölçümü değildir."
            if synthetic else "İzleme CSV loglarından oluşturulmuştur. %2 çizgisi hedef eşiktir.")
    rows_html = "".join(
        f"<tr><td>{s['run']}</td><td>{s['band']} MHz</td><td>{s['packets']}</td>"
        f"<td>{s['loss_pct']:.2f}%</td><td>{s['rssi_mean']:.1f} dBm</td>"
        f"<td>{s['snr_p5']:.1f} dB</td><td>{s['rtt_p95']:.0f} ms</td></tr>"
        for s in summaries
    )
    html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TEKNOFEST İHA Telemetri Raporu</title>
<style>
body{{margin:0;padding:24px;background:#050911;color:#f1f5f9;font-family:system-ui,Segoe UI,sans-serif}}
.wrap{{max-width:980px;margin:auto}}
.note{{padding:10px 14px;border-radius:8px;background:#1f1608;border:1px solid #f5b04155;color:#fde68a;font-size:13px;margin-bottom:16px}}
svg{{width:100%;height:auto;display:block}}
table{{width:100%;border-collapse:collapse;background:#08111f;border-radius:10px;overflow:hidden;font-size:13px}}
th,td{{padding:8px 12px;border-bottom:1px solid #1e293b;text-align:left}}
th{{color:#94a3b8;background:#0b1628}}
</style></head>
<body><div class="wrap">
<h1>TEKNOFEST İHA — Telemetri Link Raporu</h1>
<div class="note">{note}</div>
{svg_loss}{svg_rssi}{svg_snr}
<table><thead><tr><th>Koşu</th><th>Bant</th><th>Paket</th><th>Kayıp (hedef &lt;%2)</th><th>RSSI ort.</th><th>SNR p5</th><th>RTT p95</th></tr></thead>
<tbody>{rows_html}</tbody></table>
</div></body></html>
"""
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return html


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--out", default="reports/telemetry_report.html")
    args = ap.parse_args(argv)
    runs = load_runs(args.csv)
    if not runs:
        raise SystemExit("no CSV data found")
    render_html(runs, args.out)
    print(f"wrote {args.out} ({len(runs)} runs)")


if __name__ == "__main__":
    main()
