"""Assemble domain outputs and write the JSON the web app consumes."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .analysis import heat_tree_regression
from .config import CARBON_FACTORS, ENERGY_COLORS, OUTPUT_DIR

_RENEWABLE = {"Wind", "Solar", "Biomass", "Hydro"}


def _write(output_dir: Path, name: str, obj) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / name).write_text(json.dumps(obj, separators=(",", ":")), encoding="utf-8")


def build_energy(energy: dict) -> dict:
    mix = energy["mix"]
    total = sum(mix.values()) or 1.0
    renewable_share = sum(v for k, v in mix.items() if k in _RENEWABLE) / total * 100
    carbon = sum(v * CARBON_FACTORS.get(k, 0) for k, v in mix.items()) / total
    mix_list = [{"source": k, "mwh": v, "color": ENERGY_COLORS.get(k, [150, 150, 150])}
                for k, v in sorted(mix.items(), key=lambda kv: -kv[1])]
    return {
        "mix": mix_list,
        "renewable_share": round(renewable_share, 1),
        "carbon_intensity": round(carbon, 1),
        "renewable_ts": energy["renewable_ts"],
        "carbon_ts": energy["carbon_ts"],
    }


def export_all(data: dict, solar_metrics: dict, output_dir: Path = OUTPUT_DIR, max_trees: int = 4000) -> dict:
    buildings = [
        {"polygon": b["polygon"], "height": b["height"],
         "solar_kwh": b.get("solar_kwh", 0), "solar_class": b.get("solar_class", "low")}
        for b in data["buildings"]
    ]
    cells = [
        {"polygon": c["polygon"], "heat_index": c["heat_index"], "tree_density": c["tree_density"],
         "greening_priority": c["greening_priority"], "building_density": c["building_density"],
         "avg_building_height": c["avg_building_height"], "cluster": c["cluster"],
         "transit_distance_km": c.get("transit_distance_km", 0), "transit_access": c.get("transit_access", 0),
         "underserved": c.get("underserved", False), "anomaly": c.get("anomaly", 0),
         "anomaly_score": c.get("anomaly_score", 0)}
        for c in data["cells"]
    ]
    trees = [{"lon": t["lon"], "lat": t["lat"], "species": t["species"]}
             for t in data["trees"][:max_trees]]
    districts = [
        {"name": d["name"], "polygon": d["polygon"], "clon": round(d["clon"], 5), "clat": round(d["clat"], 5),
         "health_score": d["health_score"], "green": d["green"], "clean": d["clean"], "connected": d["connected"]}
        for d in data["districts"]
    ]
    energy = build_energy(data["energy"])
    meta = {
        "generated_at": dt.datetime.utcnow().isoformat() + "Z",
        "counts": {"buildings": len(buildings), "cells": len(cells),
                   "trees": len(data["trees"]), "districts": len(districts),
                   "transit_lines": len(data["transit"]["lines"]),
                   "stations": len(data["transit"]["stations"])},
        "solar_model": solar_metrics,
        "energy": {"renewable_share": energy["renewable_share"], "carbon_intensity": energy["carbon_intensity"]},
        "underserved_cells": sum(1 for c in data["cells"] if c.get("underserved")),
        "anomaly_cells": sum(1 for c in data["cells"] if c.get("anomaly")),
        "insight": {"x": "tree_density", "y": "heat_index", **heat_tree_regression(data["cells"])},
    }

    _write(output_dir, "buildings.json", buildings)
    _write(output_dir, "cells.json", cells)
    _write(output_dir, "trees.json", trees)
    _write(output_dir, "transit.json", data["transit"])
    _write(output_dir, "districts.json", districts)
    _write(output_dir, "energy.json", energy)
    _write(output_dir, "meta.json", meta)
    return meta
