"""Deterministic synthetic Berlin data across all domains.

Realistic spatial structure: dense, tall, sealed centre with fewer trees;
greener outskirts. Buildings carry roof geometry so the solar model has real
features to learn from.
"""
from __future__ import annotations

import numpy as np

from .config import (
    CENTER_LAT, CENTER_LON, DISTRICT_NAMES, DISTRICT_NX, DISTRICT_NY,
    GRID_NX, GRID_NY, KM_PER_DEG_LAT, KM_PER_DEG_LON,
    LAT_MAX, LAT_MIN, LON_MAX, LON_MIN, TREE_SPECIES,
)

DLON_M = 1.0 / (KM_PER_DEG_LON * 1000)
DLAT_M = 1.0 / (KM_PER_DEG_LAT * 1000)


def centrality(clon: float, clat: float) -> float:
    cx = (clon - CENTER_LON) / ((LON_MAX - LON_MIN) / 2)
    cy = (clat - CENTER_LAT) / ((LAT_MAX - LAT_MIN) / 2)
    return float(max(0.0, 1.0 - min(1.0, np.hypot(cx, cy))))


def _grid(nx: int, ny: int) -> list[dict]:
    dlon, dlat = (LON_MAX - LON_MIN) / nx, (LAT_MAX - LAT_MIN) / ny
    cells = []
    for j in range(ny):
        for i in range(nx):
            lon0, lat0 = LON_MIN + i * dlon, LAT_MIN + j * dlat
            clon, clat = lon0 + dlon / 2, lat0 + dlat / 2
            cells.append({
                "id": j * nx + i, "i": i, "j": j,
                "lon0": lon0, "lat0": lat0, "dlon": dlon, "dlat": dlat,
                "clon": clon, "clat": clat, "central": centrality(clon, clat),
                "polygon": [[lon0, lat0], [lon0 + dlon, lat0], [lon0 + dlon, lat0 + dlat],
                            [lon0, lat0 + dlat], [lon0, lat0]],
            })
    return cells


def _rect(lon, lat, w_m, l_m):
    hw, hl = w_m / 2 * DLON_M, l_m / 2 * DLAT_M
    return [[lon - hw, lat - hl], [lon + hw, lat - hl],
            [lon + hw, lat + hl], [lon - hw, lat + hl], [lon - hw, lat - hl]]


def _transit_lines() -> dict:
    # Hand-drawn schematic U-/S-Bahn lines spanning the bbox.
    defs = [
        ("U2", [255, 127, 14], [(13.20, 52.50), (13.30, 52.50), (13.38, 52.52), (13.45, 52.51), (13.55, 52.52)]),
        ("U6", [124, 58, 237], [(13.37, 52.62), (13.39, 52.55), (13.40, 52.49), (13.41, 52.42), (13.42, 52.38)]),
        ("S1", [16, 185, 129], [(13.20, 52.62), (13.30, 52.56), (13.38, 52.50), (13.46, 52.44), (13.50, 52.40)]),
        ("U8", [33, 99, 235], [(13.34, 52.61), (13.40, 52.54), (13.43, 52.49), (13.46, 52.43)]),
        ("S7", [214, 39, 40], [(13.12, 52.47), (13.25, 52.48), (13.38, 52.51), (13.52, 52.53), (13.66, 52.52)]),
    ]
    lines, stations = [], []
    for name, color, pts in defs:
        path = [[lon, lat] for lon, lat in pts]
        lines.append({"name": name, "color": color, "path": path})
        # Stations interpolated along the polyline.
        for k in range(len(pts) - 1):
            (lo0, la0), (lo1, la1) = pts[k], pts[k + 1]
            for f in (0.0, 0.5):
                stations.append({"name": f"{name}-{k}-{int(f*10)}",
                                 "lon": round(lo0 + (lo1 - lo0) * f, 5),
                                 "lat": round(la0 + (la1 - la0) * f, 5), "line": name})
        stations.append({"name": f"{name}-end", "lon": round(pts[-1][0], 5),
                         "lat": round(pts[-1][1], 5), "line": name})
    return {"lines": lines, "stations": stations}


def _energy(rng) -> dict:
    # A plausible instantaneous German generation mix (MWh in the hour).
    mix = {
        "Wind": rng.uniform(12000, 30000), "Solar": rng.uniform(2000, 22000),
        "Lignite": rng.uniform(6000, 12000), "Hard Coal": rng.uniform(3000, 8000),
        "Natural Gas": rng.uniform(4000, 9000), "Biomass": rng.uniform(4000, 5000),
        "Hydro": rng.uniform(1500, 2500), "Nuclear": 0.0,
    }
    hours = np.arange(24)
    solar_shape = np.clip(np.sin((hours - 6) / 12 * np.pi), 0, None)
    ren_ts = np.clip(40 + 25 * solar_shape + rng.normal(0, 4, 24), 5, 95)
    ci_ts = np.clip(520 - 4.5 * ren_ts + rng.normal(0, 12, 24), 60, 520)
    return {"mix": {k: round(v, 1) for k, v in mix.items()},
            "renewable_ts": [round(float(x), 1) for x in ren_ts],
            "carbon_ts": [round(float(x), 1) for x in ci_ts]}


def generate(seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    cells = _grid(GRID_NX, GRID_NY)
    for c in cells:
        c["sealed_pct"] = float(np.clip(28 + 58 * c["central"] + rng.normal(0, 6), 5, 96))
        c["population"] = int(max(200, 2000 + 16000 * c["central"] + rng.normal(0, 1500)))

    trees, buildings = [], []
    for c in cells:
        for _ in range(int(max(0, rng.poisson(8 + 44 * (1 - c["central"]))))):
            trees.append({"lon": round(rng.uniform(c["lon0"], c["lon0"] + c["dlon"]), 5),
                          "lat": round(rng.uniform(c["lat0"], c["lat0"] + c["dlat"]), 5),
                          "species": str(rng.choice(TREE_SPECIES)), "cell": c["id"]})
        for _ in range(int(max(0, rng.poisson(1 + 9 * c["central"])))):
            blon = rng.uniform(c["lon0"], c["lon0"] + c["dlon"])
            blat = rng.uniform(c["lat0"], c["lat0"] + c["dlat"])
            w, l = rng.uniform(12, 50), rng.uniform(12, 50)
            buildings.append({
                "lon": round(blon, 5), "lat": round(blat, 5),
                "polygon": [[round(x, 6), round(y, 6)] for x, y in _rect(blon, blat, w, l)],
                "height": round(float(np.clip(rng.normal(9 + 34 * c["central"], 6), 4, 120)), 1),
                "roof_area_m2": round(float(w * l), 1),
                "orientation_deg": round(float(rng.uniform(0, 180)), 1),
                "shading": round(float(np.clip(c["central"] * 0.5 + rng.uniform(0, 0.4), 0, 0.95)), 3),
                "cell": c["id"],
            })

    districts = _grid(DISTRICT_NX, DISTRICT_NY)
    for d, name in zip(districts, DISTRICT_NAMES):
        d["name"] = name

    return {"cells": cells, "trees": trees, "buildings": buildings,
            "transit": _transit_lines(), "energy": _energy(rng), "districts": districts}
