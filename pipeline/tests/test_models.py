"""Tests for solar model, environment metrics and city-health score."""
from berlin_pipeline.generate import generate
from berlin_pipeline.models import city_health, environment, solar_potential


def test_solar_model_predicts_and_scores():
    data = generate()
    out = solar_potential(data["buildings"])
    assert "r2" in out["metrics"] and "mae_kwh" in out["metrics"]
    b = out["buildings"][0]
    assert b["solar_kwh"] >= 0
    assert b["solar_class"] in {"low", "medium", "high"}


def test_environment_metrics_ranges():
    data = generate()
    cells = environment(data["cells"], data["trees"], data["buildings"])
    assert all(0 <= c["heat_index"] <= 100 for c in cells)
    assert all(0 <= c["greening_priority"] <= 100 for c in cells)
    assert all("cluster" in c for c in cells)
    # Every tree counted exactly once.
    assert sum(c["tree_count"] for c in cells) == len(data["trees"])


def test_city_health_scores():
    data = generate()
    solar_potential(data["buildings"])
    cells = environment(data["cells"], data["trees"], data["buildings"])
    districts = city_health(data["districts"], cells, data["transit"]["stations"])
    assert all(0 <= d["health_score"] <= 100 for d in districts)
    assert all("green" in d and "clean" in d and "connected" in d for d in districts)
