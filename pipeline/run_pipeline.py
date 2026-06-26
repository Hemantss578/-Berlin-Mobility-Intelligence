"""Run the full pipeline: generate data, run models, export JSON for the web app.

Usage:  python run_pipeline.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import json  # noqa: E402

from berlin_pipeline.config import OUTPUT_DIR, SEED  # noqa: E402
from berlin_pipeline.analysis import detect_anomalies, mobility_access  # noqa: E402
from berlin_pipeline.delay import train_delay_model  # noqa: E402
from berlin_pipeline.export import export_all  # noqa: E402
from berlin_pipeline.generate import generate  # noqa: E402
from berlin_pipeline.models import city_health, environment, solar_potential  # noqa: E402


def main() -> int:
    print("1/4  Generating Berlin data…")
    data = generate(seed=SEED)

    # Use the REAL transit network if it has been fetched (fetch_transit.py).
    real_transit = OUTPUT_DIR / "transit.json"
    if real_transit.exists():
        loaded = json.loads(real_transit.read_text(encoding="utf-8"))
        if loaded.get("stations") and "id" in (loaded["stations"][0] if loaded["stations"] else {}):
            data["transit"] = loaded
            print(f"      using REAL transit: {len(loaded['lines'])} lines, {len(loaded['stations'])} stations")

    print("2/4  Training solar-potential model…")
    solar = solar_potential(data["buildings"])
    data["buildings"] = solar["buildings"]
    print(f"      solar model: R²={solar['metrics'].get('r2')} "
          f"MAE={solar['metrics'].get('mae_kwh')} kWh on {solar['metrics'].get('n_buildings')} buildings")

    print("3/4  Computing environment, mobility access, anomalies + city-health…")
    data["cells"] = environment(data["cells"], data["trees"], data["buildings"])
    data["cells"] = mobility_access(data["cells"], data["transit"]["stations"])
    data["cells"] = detect_anomalies(data["cells"])
    data["districts"] = city_health(data["districts"], data["cells"], data["transit"]["stations"])
    n_under = sum(c["underserved"] for c in data["cells"])
    n_anom = sum(c["anomaly"] for c in data["cells"])
    print(f"      {n_under} underserved cells · {n_anom} anomalies flagged")

    print("4/4  Exporting JSON + training delay model…")
    meta = export_all(data, solar["metrics"])
    delay_model = train_delay_model()
    (OUTPUT_DIR / "delay_model.json").write_text(json.dumps(delay_model), encoding="utf-8")
    print(f"      wrote {len(meta['counts'])} datasets to {OUTPUT_DIR}")
    print(f"      delay model R²={delay_model['r2']} (weather → expected delay minutes)")
    top = max(data["districts"], key=lambda d: d["health_score"])
    print(f"\nHealthiest district: {top['name']} (score {top['health_score']})")
    print(f"Grid renewable share: {meta['energy']['renewable_share']}% · "
          f"carbon intensity {meta['energy']['carbon_intensity']} gCO₂/kWh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
