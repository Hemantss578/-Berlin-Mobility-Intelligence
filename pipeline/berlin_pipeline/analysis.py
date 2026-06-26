"""Advanced spatial analytics: transit access (mobility deserts) and anomaly
detection over the city grid."""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from .config import KM_PER_DEG_LAT, KM_PER_DEG_LON, SEED


def _scale01(a: np.ndarray) -> np.ndarray:
    rng = a.max() - a.min()
    return np.zeros_like(a) if rng < 1e-9 else (a - a.min()) / rng


def _planar_km(dlon: np.ndarray, dlat: np.ndarray) -> np.ndarray:
    return np.hypot(dlon * KM_PER_DEG_LON, dlat * KM_PER_DEG_LAT)


def mobility_access(cells: list[dict], stations: list[dict]) -> list[dict]:
    """Distance from each cell to the nearest station; flag mobility deserts."""
    if stations:
        st = np.array([[s["lon"], s["lat"]] for s in stations])
    else:
        st = np.zeros((0, 2))
    dist = np.empty(len(cells))
    for i, c in enumerate(cells):
        if len(st) == 0:
            dist[i] = 99.0
        else:
            dist[i] = float(_planar_km(st[:, 0] - c["clon"], st[:, 1] - c["clat"]).min())

    access = (1 - _scale01(dist)) * 100  # closer to a station → higher access
    threshold = float(np.quantile(dist, 0.75))
    for i, c in enumerate(cells):
        c["transit_distance_km"] = round(float(dist[i]), 2)
        c["transit_access"] = round(float(access[i]), 1)
        c["underserved"] = bool(dist[i] > threshold)
    return cells


def detect_anomalies(cells: list[dict], contamination: float = 0.08, seed: int = SEED) -> list[dict]:
    """Flag unusual cells with an Isolation Forest over their key features."""
    feats = np.array([[c["tree_density"], c["building_density"], c["avg_building_height"],
                       c["heat_index"], c.get("transit_access", 0.0)] for c in cells])
    X = StandardScaler().fit_transform(feats)
    iso = IsolationForest(contamination=contamination, random_state=seed)
    pred = iso.fit_predict(X)            # -1 = anomaly
    score = iso.score_samples(X)         # lower = more anomalous
    for i, c in enumerate(cells):
        c["anomaly"] = int(pred[i] == -1)
        c["anomaly_score"] = round(float(-score[i]), 3)
    return cells


def heat_tree_regression(cells: list[dict]) -> dict:
    """Simple OLS of heat_index on tree_density — the headline relationship."""
    x = np.array([c["tree_density"] for c in cells], dtype=float)
    y = np.array([c["heat_index"] for c in cells], dtype=float)
    if len(x) < 2 or x.std() < 1e-9:
        return {"slope": 0.0, "intercept": float(y.mean()), "r": 0.0}
    slope, intercept = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    return {"slope": round(float(slope), 4), "intercept": round(float(intercept), 2), "r": round(r, 3)}
