"""Tests for energy aggregation and JSON export."""
import json

from berlin_pipeline.export import build_energy, export_all
from berlin_pipeline.generate import generate
from berlin_pipeline.models import city_health, environment, solar_potential


def test_build_energy_computes_share_and_carbon():
    energy = generate()["energy"]
    out = build_energy(energy)
    assert 0 <= out["renewable_share"] <= 100
    assert out["carbon_intensity"] > 0
    assert out["mix"] and "color" in out["mix"][0]


def test_export_all_writes_files(tmp_path):
    data = generate()
    solar = solar_potential(data["buildings"])
    data["buildings"] = solar["buildings"]
    data["cells"] = environment(data["cells"], data["trees"], data["buildings"])
    data["districts"] = city_health(data["districts"], data["cells"], data["transit"]["stations"])
    export_all(data, solar["metrics"], output_dir=tmp_path)

    for name in ["buildings", "cells", "trees", "transit", "districts", "energy", "meta"]:
        f = tmp_path / f"{name}.json"
        assert f.exists()
        json.loads(f.read_text(encoding="utf-8"))  # valid JSON
