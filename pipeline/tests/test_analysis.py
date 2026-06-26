"""Tests for transit access, anomaly detection and the insight regression."""
from berlin_pipeline.analysis import detect_anomalies, heat_tree_regression, mobility_access
from berlin_pipeline.generate import generate
from berlin_pipeline.models import environment


def _prepared():
    data = generate()
    data["cells"] = environment(data["cells"], data["trees"], data["buildings"])
    return data


def test_mobility_access_fields():
    data = _prepared()
    cells = mobility_access(data["cells"], data["transit"]["stations"])
    assert all("transit_distance_km" in c and "underserved" in c for c in cells)
    assert all(0 <= c["transit_access"] <= 100 for c in cells)
    # Some cells should be flagged as underserved, but not all.
    n = sum(c["underserved"] for c in cells)
    assert 0 < n < len(cells)


def test_anomaly_detection_flags_minority():
    data = _prepared()
    cells = mobility_access(data["cells"], data["transit"]["stations"])
    cells = detect_anomalies(cells)
    flagged = sum(c["anomaly"] for c in cells)
    assert all(c["anomaly"] in (0, 1) for c in cells)
    assert 0 < flagged < len(cells) * 0.5  # a minority, as expected


def test_heat_tree_regression_negative_slope():
    data = _prepared()
    reg = heat_tree_regression(data["cells"])
    # More trees → cooler, so heat should fall with tree density.
    assert reg["slope"] <= 0
    assert -1 <= reg["r"] <= 1
