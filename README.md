# 🚇 Berlin Mobility Intelligence

An interactive, **light DB-style** web app and **BI dashboard** for Berlin public
transport. It loads the **real U1–U9 + S-Bahn network** from the VBB API, shows
**live train departures and delays**, predicts delays with a **weather-aware ML
model**, maps the **A/B/C fare zones**, recommends **tickets + prices** for a
route, and analyses **transit deserts** — plus a **Power BI** export for a
classic BI deliverable.

![Python](https://img.shields.io/badge/pipeline-Python%20%2B%20scikit--learn-3776ab)
![React](https://img.shields.io/badge/web-React%20%2B%20Vite%20%2B%20deck.gl-61dafb)
![PowerBI](https://img.shields.io/badge/BI-Power%20BI%20export-F2C811)
![CI](https://img.shields.io/badge/tests-pytest-success)
![License](https://img.shields.io/badge/license-MIT-green)

> _Add a GIF of the map + BI dashboard here once you've run it._
> Trees / greening / urban heat live in a separate project (*Berlin Carbon Analysis*).

---

## Features

- **Real network** — all U-Bahn + S-Bahn lines & stations with real VBB IDs.
- **Live departures & delays** — click a line → station, or a station on the map.
- **Weather-aware delay model (ML)** — gradient-of-features linear model trained in
  the pipeline, run in the browser on live Open-Meteo weather; shows predicted vs.
  actual observed delay.
- **Transit-desert analysis** — per-cell accessibility (distance to nearest station).
- **New-connection planner** — Dijkstra over the transit graph predicts travel-time
  saved by a proposed link, with a build/skip verdict.
- **A/B/C fare zones** on the map + **ticket recommendation & price** for a route.
- **BI dashboard view** — operator KPIs, line reliability scorecard, charts, insights.
- **Power BI export** — analytics-ready CSVs + a full build guide (`powerbi/`).

## Architecture

```
        Python pipeline                         Static web app
  ┌────────────────────────────┐        ┌──────────────────────────────┐
  │ fetch_transit (VBB API)     │  JSON  │ React + Vite + deck.gl +      │
  │ mobility access + anomalies │ ─────▶ │ MapLibre (light DB theme)     │
  │ weather delay model (ML)    │        │ map · live · planner · BI tab │
  └────────────────────────────┘        └──────────────────────────────┘
        │ export_powerbi.py → powerbi/*.csv → Power BI Desktop
```

## Run it

```bash
# 1) data (Python)
cd pipeline
pip install -r requirements.txt
python fetch_transit.py     # real U1–U9 + S-Bahn from VBB (internet, ~2-3 min)
python run_pipeline.py      # accessibility, anomalies, delay model → web/public/data
python export_powerbi.py    # optional: CSVs for Power BI → powerbi/

# 2) web app (Node)
cd ../web
npm install
npm run dev                 # http://localhost:5173
```

Ships with sample data, so the web app runs before the pipeline too. Use the
**Map / BI Dashboard** toggle in the header. See `powerbi/POWER_BI_GUIDE.md` to
build the Power BI dashboard from the exported CSVs.

## Data sources

- **VBB REST API** (live + network): https://v6.vbb.transport.rest/ — keyless, CORS.
- **VBB GTFS** (open data): https://daten.berlin.de/datensaetze/vbb-fahrplandaten-via-gtfs
- **Open-Meteo** (weather): https://open-meteo.com/

## Tests

```bash
cd pipeline && pip install -r requirements-dev.txt && pytest -q
```

## Deploy

`cd web && npm run build` → deploy `web/dist/` to Vercel / Netlify (static).

## License

MIT — see [LICENSE](LICENSE).

---

*Built by Hemant — M.Sc. Data Science, Berlin.*
