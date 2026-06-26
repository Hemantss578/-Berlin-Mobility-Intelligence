"""Tests for the data generator."""
from berlin_pipeline.generate import generate


def test_generate_keys_and_nonempty():
    d = generate()
    assert set(d) >= {"cells", "trees", "buildings", "transit", "energy", "districts"}
    assert d["cells"] and d["trees"] and d["buildings"]
    assert d["transit"]["lines"] and d["transit"]["stations"]


def test_generate_deterministic():
    a, b = generate(7), generate(7)
    assert len(a["buildings"]) == len(b["buildings"])
    assert a["buildings"][0]["polygon"] == b["buildings"][0]["polygon"]


def test_buildings_have_solar_features():
    b = generate()["buildings"][0]
    assert {"roof_area_m2", "orientation_deg", "shading", "height"} <= set(b)
