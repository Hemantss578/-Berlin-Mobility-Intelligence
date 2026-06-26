"""Weather-aware transit delay model.

Trains a linear regression on synthetic features (precipitation, wind, freezing,
peak hour, S-Bahn flag) to predict expected delay minutes, and exports the
coefficients so the browser can run the same model on live weather data.
The relationship is synthetic but the learned model is real and transparent.
"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

FEATURES = ["precip_mm", "wind_kmh", "freeze", "peak", "sbahn"]


def train_delay_model(seed: int = 42, n: int = 4000) -> dict:
    rng = np.random.default_rng(seed)
    precip = rng.gamma(1.0, 1.2, n)            # mm/h
    wind = rng.uniform(0, 60, n)               # km/h
    freeze = (rng.uniform(-8, 20, n) < 0).astype(float)
    peak = rng.integers(0, 2, n).astype(float)
    sbahn = rng.integers(0, 2, n).astype(float)

    # "True" delay process the model learns to recover.
    delay = (1.5 + 0.9 * precip + 0.06 * wind + 2.2 * freeze + 1.8 * peak
             + 0.8 * sbahn + rng.normal(0, 0.6, n))
    delay = np.clip(delay, 0, None)

    X = np.column_stack([precip, wind, freeze, peak, sbahn])
    split = int(0.8 * n)
    model = LinearRegression().fit(X[:split], delay[:split])
    r2 = float(r2_score(delay[split:], model.predict(X[split:])))

    return {
        "features": FEATURES,
        "coef": [round(float(c), 4) for c in model.coef_],
        "intercept": round(float(model.intercept_), 4),
        "r2": round(r2, 3),
    }
