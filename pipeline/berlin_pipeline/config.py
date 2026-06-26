"""Configuration: Berlin geography, grid, domain constants, output paths."""
from __future__ import annotations

from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = PIPELINE_DIR.parent
OUTPUT_DIR = REPO_DIR / "web" / "public" / "data"

# Berlin bounding box (lon/lat).
LON_MIN, LON_MAX = 13.088, 13.761
LAT_MIN, LAT_MAX = 52.338, 52.675
CENTER_LON = (LON_MIN + LON_MAX) / 2
CENTER_LAT = (LAT_MIN + LAT_MAX) / 2

KM_PER_DEG_LAT = 111.0
KM_PER_DEG_LON = 67.5

# Analysis grid (environment cells) and coarse districts.
GRID_NX, GRID_NY = 16, 12
DISTRICT_NX, DISTRICT_NY = 3, 3
DISTRICT_NAMES = [
    "Mitte", "Friedrichshain-Kreuzberg", "Pankow",
    "Charlottenburg-Wilmersdorf", "Spandau", "Steglitz-Zehlendorf",
    "Tempelhof-Schöneberg", "Neukölln", "Treptow-Köpenick",
]

TREE_SPECIES = ["Linde", "Ahorn", "Eiche", "Platane", "Kastanie", "Birke", "Robinie"]

# Carbon-intensity factors (gCO2eq/kWh) for the energy mix.
CARBON_FACTORS = {
    "Lignite": 1075, "Hard Coal": 900, "Natural Gas": 430, "Nuclear": 12,
    "Biomass": 230, "Hydro": 24, "Wind": 11, "Solar": 45,
}
ENERGY_COLORS = {
    "Lignite": [107, 68, 35], "Hard Coal": [63, 63, 70], "Natural Gas": [156, 163, 175],
    "Nuclear": [168, 85, 247], "Biomass": [101, 163, 13], "Hydro": [14, 165, 233],
    "Wind": [56, 189, 248], "Solar": [250, 204, 21],
}

SEED = 42
