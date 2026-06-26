"""Fetch the REAL Berlin U-Bahn + S-Bahn network from the VBB API.

Resolves every station to a real VBB stop ID + coordinates and writes
web/public/data/transit.json. Run this BEFORE run_pipeline so the rest of the
pipeline (and the live-departures feature) use real stations.

Usage:  python fetch_transit.py
Requires internet. Respects the API's 100 req/min limit (~2-3 min to run).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from berlin_pipeline.config import OUTPUT_DIR  # noqa: E402
from berlin_pipeline.transit_real import build_real_transit  # noqa: E402


def main() -> int:
    print("Fetching real Berlin transit from v6.vbb.transport.rest …")
    transit = build_real_transit()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "transit.json").write_text(json.dumps(transit, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {len(transit['lines'])} lines and {len(transit['stations'])} stations "
          f"with real IDs to {OUTPUT_DIR / 'transit.json'}")
    print("Now run:  python run_pipeline.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
