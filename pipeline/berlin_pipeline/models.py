"""ML and derived metrics for every domain.

* solar_potential   — trains a regressor to predict per-roof annual PV yield.
* environment       — per-cell heat index, greening priority, KMeans typology.
* city_health       — per-district composite score (green / clean / connected).
"""
from __future__ import annotations

import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler

from .config import GRID_NX, GRID_NY, KM_PER_DEG_LAT, KM_PER_DEG_LON, LAT_MAX, LAT_MIN, LON_MAX, LON_MIN, SEED

_CELL_AREA_KM2 = (
    (LON_MAX - LON_MIN) / GRID_NX * KM_PER_DEG_LON
    * (LAT_MAX - LAT_MIN) / GRID_NY * KM_PER_DEG_LAT
)


def _scale01(a: np.ndarray) -> np.ndarray:
    rng = a.max() - a.min()
    return np.zeros_like(a) if rng < 1e-9 else (a - a.min()) / rng


# --------------------------------------------------------------------------- #
# Solar potential (supervised regression)
# --------------------------------------------------------------------------- #
def solar_potential(buildings: list[dict], seed: int = SEED) -> dict:
    if not buildings:
        return {"metrics": {}, "buildings": buildings}
    area = np.array([b["roof_area_m2"] for b in buildings])
    height = np.array([b["height"] for b in buildings])
    orient = np.array([b["orientation_deg"] for b in buildings])
    shading = np.array([b["shading"] for b in buildings])

    # Physics-based target the model learns to reproduce (specific yield ~ Berlin).
    align = (np.cos(np.radians(orient - 90)) + 1) / 2          # 1 at due south
    usable = area * 0.6
    rng = np.random.default_rng(seed)
    target = usable * 144.0 * align * (1 - shading) + rng.normal(0, 200, len(area))
    target = np.clip(target, 0, None)

    X = np.column_stack([area, height, orient, shading])
    n_test = max(1, int(0.2 * len(X)))
    Xtr, Xte, ytr, yte = X[:-n_test], X[-n_test:], target[:-n_test], target[-n_test:]
    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.07, random_state=seed)
    model.fit(Xtr, ytr)
    metrics = {
        "r2": round(float(r2_score(yte, model.predict(Xte))), 3),
        "mae_kwh": round(float(mean_absolute_error(yte, model.predict(Xte))), 1),
        "n_buildings": len(buildings),
    }

    preds = np.clip(model.predict(X), 0, None)
    q1, q2 = np.quantile(preds, [0.33, 0.66])
    for b, p in zip(buildings, preds):
        b["solar_kwh"] = round(float(p), 0)
        b["solar_class"] = "high" if p >= q2 else ("medium" if p >= q1 else "low")
    return {"metrics": metrics, "buildings": buildings}


# --------------------------------------------------------------------------- #
# Environment (heat, greening, typology)
# --------------------------------------------------------------------------- #
def environment(cells: list[dict], trees: list[dict], buildings: list[dict], k: int = 4) -> list[dict]:
    tree_count = np.zeros(len(cells))
    bld_count = np.zeros(len(cells))
    bld_height_sum = np.zeros(len(cells))
    id_to_idx = {c["id"]: idx for idx, c in enumerate(cells)}
    for t in trees:
        tree_count[id_to_idx[t["cell"]]] += 1
    for b in buildings:
        idx = id_to_idx[b["cell"]]
        bld_count[idx] += 1
        bld_height_sum[idx] += b["height"]

    sealed = np.array([c["sealed_pct"] for c in cells])
    pop = np.array([c["population"] for c in cells], dtype=float)
    avg_h = np.divide(bld_height_sum, bld_count, out=np.zeros_like(bld_height_sum), where=bld_count > 0)
    tree_density = tree_count / _CELL_AREA_KM2
    bld_density = bld_count / _CELL_AREA_KM2

    raw_heat = (0.40 * _scale01(sealed) + 0.30 * _scale01(bld_density)
                + 0.15 * _scale01(avg_h) - 0.35 * _scale01(tree_density))
    heat = _scale01(raw_heat) * 100
    priority = _scale01(_scale01(heat) + (1 - _scale01(tree_density))) * 100

    feats = StandardScaler().fit_transform(
        np.column_stack([tree_density, bld_density, avg_h, sealed, pop])
    )
    clusters = KMeans(n_clusters=min(k, len(cells)), n_init=10, random_state=SEED).fit_predict(feats)

    for idx, c in enumerate(cells):
        c["tree_count"] = int(tree_count[idx])
        c["building_count"] = int(bld_count[idx])
        c["avg_building_height"] = round(float(avg_h[idx]), 1)
        c["tree_density"] = round(float(tree_density[idx]), 1)
        c["building_density"] = round(float(bld_density[idx]), 1)
        c["heat_index"] = round(float(heat[idx]), 1)
        c["greening_priority"] = round(float(priority[idx]), 1)
        c["cluster"] = int(clusters[idx])
    return cells


# --------------------------------------------------------------------------- #
# City-health score per district
# --------------------------------------------------------------------------- #
def _in_cell(lon, lat, d) -> bool:
    return d["lon0"] <= lon < d["lon0"] + d["dlon"] and d["lat0"] <= lat < d["lat0"] + d["dlat"]


def city_health(districts: list[dict], cells: list[dict], stations: list[dict]) -> list[dict]:
    green = np.zeros(len(districts))
    clean = np.zeros(len(districts))
    connected = np.zeros(len(districts))
    for di, d in enumerate(districts):
        inside = [c for c in cells if _in_cell(c["clon"], c["clat"], d)]
        if inside:
            green[di] = np.mean([c["tree_density"] for c in inside])
            clean[di] = np.mean([100 - c["heat_index"] for c in inside])
        connected[di] = sum(1 for s in stations if _in_cell(s["lon"], s["lat"], d))

    g, cl, cn = _scale01(green) * 100, _scale01(clean) * 100, _scale01(connected) * 100
    health = 0.4 * g + 0.3 * cl + 0.3 * cn
    for di, d in enumerate(districts):
        d["green"] = round(float(g[di]), 1)
        d["clean"] = round(float(cl[di]), 1)
        d["connected"] = round(float(cn[di]), 1)
        d["health_score"] = round(float(health[di]), 1)
    return districts
