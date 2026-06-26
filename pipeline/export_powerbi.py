"""Export analytics-ready CSVs for Power BI.

Reads the JSON the web app uses (web/public/data/*.json) and writes flat,
star-schema-friendly CSVs into ../powerbi/ that import cleanly into Power BI
Desktop. Run AFTER run_pipeline.py (and fetch_transit.py for the real network).

Usage:  python export_powerbi.py
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from berlin_pipeline.config import OUTPUT_DIR, REPO_DIR  # noqa: E402

PB_DIR = REPO_DIR / "powerbi"
CENTER = (13.409, 52.521)


def _km(lon, lat):
    R = 6371
    dlat = math.radians(lat - CENTER[1])
    dlon = math.radians(lon - CENTER[0])
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(CENTER[1])) * math.cos(math.radians(lat)) * math.sin(dlon / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _zone(lon, lat):
    d = _km(lon, lat)
    return "A" if d <= 6 else "B" if d <= 15 else "C"


def _load(name):
    p = OUTPUT_DIR / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _write(name, header, rows):
    PB_DIR.mkdir(parents=True, exist_ok=True)
    with open(PB_DIR / name, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  wrote powerbi/{name} ({len(rows)} rows)")


def main() -> int:
    transit = _load("transit") or {"lines": [], "stations": []}
    cells = _load("cells") or []
    meta = _load("meta") or {}
    delay = _load("delay_model") or {"features": [], "coef": [], "intercept": 0}

    # Predicted delay under neutral weather (model deployed to BI as a measure input).
    def predict(sbahn, stops):
        feat = {"precip_mm": 0, "wind_kmh": 10, "freeze": 0, "peak": 0, "sbahn": 1 if sbahn else 0}
        base = delay["intercept"] + sum(delay["coef"][i] * feat.get(delay["features"][i], 0) for i in range(len(delay["features"])))
        return round(base + 0.07 * stops, 2)

    # Dimension: lines
    line_rows = []
    for l in transit["lines"]:
        stops = sum(1 for s in transit["stations"] if s["line"] == l["name"])
        is_s = l["name"].startswith("S")
        pred = predict(is_s, stops)
        rating = "Good" if pred < 2.5 else "Fair" if pred < 4 else "Poor"
        line_rows.append([l["name"], "S-Bahn" if is_s else "U-Bahn", stops, pred, rating,
                          "#%02x%02x%02x" % tuple(l["color"])])
    _write("lines.csv", ["Line", "Type", "Stops", "PredictedDelayMin", "Reliability", "ColorHex"], line_rows)

    # Fact/dimension: stations
    st_rows = [[s.get("id", ""), s["name"], s["line"], s["lon"], s["lat"], _zone(s["lon"], s["lat"])]
               for s in transit["stations"]]
    _write("stations.csv", ["StationId", "Station", "Line", "Lon", "Lat", "FareZone"], st_rows)

    # Accessibility cells
    cell_rows = [[i, c.get("transit_access", 0), int(bool(c.get("underserved")))] for i, c in enumerate(cells)]
    _write("accessibility.csv", ["CellId", "TransitAccess", "Underserved"], cell_rows)

    # Fares
    _write("fares.csv", ["Ticket", "Zones", "SingleEUR", "DayEUR"],
           [["AB", "A+B", 3.80, 10.60], ["BC", "B+C", 4.40, 11.40], ["ABC", "A+B+C", 4.90, 11.60]])

    # KPI snapshot
    n_cells = len(cells) or 1
    cov = sum(1 for c in cells if c.get("transit_access", 0) >= 50) / n_cells * 100
    kpis = [
        ["Lines", len(transit["lines"])],
        ["Stations", len(transit["stations"])],
        ["TransitDeserts", meta.get("underserved_cells", 0)],
        ["CoveragePct", round(cov, 1)],
        ["DelayModelR2", delay.get("r2", "")],
    ]
    _write("kpis.csv", ["Metric", "Value"], kpis)

    print(f"\nDone. Import the CSVs in {PB_DIR} into Power BI Desktop (see POWER_BI_GUIDE.md).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
