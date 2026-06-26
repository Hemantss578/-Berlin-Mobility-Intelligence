# 📊 Berlin Transit — Power BI Dashboard Guide

This builds a **Power BI** dashboard on top of the project's data — the same
transit + accessibility + ML-delay analysis, in the industry-standard BI tool.
Great to show for BI / data-analyst roles.

## 1. Generate the data

From `pipeline/` (after `fetch_transit.py` + `run_pipeline.py`):

```bash
python export_powerbi.py
```

This writes CSVs into `powerbi/`:

| File | Grain | Key columns |
|---|---|---|
| `lines.csv` | one row per line | Line, Type, Stops, PredictedDelayMin, Reliability, ColorHex |
| `stations.csv` | one row per station | StationId, Station, Line, Lon, Lat, FareZone |
| `accessibility.csv` | one row per grid cell | CellId, TransitAccess, Underserved |
| `fares.csv` | one row per ticket | Ticket, Zones, SingleEUR, DayEUR |
| `kpis.csv` | metric snapshot | Metric, Value |

## 2. Load into Power BI Desktop

**Home → Get data → Text/CSV**, import all five files. They're UTF-8 with a BOM
so umlauts (ü, ö, ß) load correctly.

## 3. Model (relationships)

In **Model view**, create one relationship:

- `stations[Line]` → `lines[Line]`  (many-to-one, single direction)

`accessibility` and `fares` stay as standalone tables (used by their own visuals
and cards). This is a clean little star schema with `lines` as the dimension.

## 4. DAX measures

Create these (Home → New measure):

```DAX
Total Lines      = DISTINCTCOUNT(lines[Line])
Total Stations   = COUNTROWS(stations)
Avg Delay (min)  = AVERAGE(lines[PredictedDelayMin])
On-Time %        = DIVIDE(CALCULATE(COUNTROWS(lines), lines[PredictedDelayMin] < 4), COUNTROWS(lines))
Coverage %       = DIVIDE(CALCULATE(COUNTROWS(accessibility), accessibility[TransitAccess] >= 50), COUNTROWS(accessibility))
Transit Deserts  = CALCULATE(COUNTROWS(accessibility), accessibility[Underserved] = 1)
```

## 5. Visuals (suggested layout)

**Top row — KPI cards:** Total Lines · Total Stations · On-Time % · Avg Delay (min) · Coverage % · Transit Deserts.

**Map (top-right or centre):** *Map* visual → Location = `stations[Lat]`,`stations[Lon]`
(or add a Lat/Lon location); Legend = `stations[FareZone]` (A/B/C) or `stations[Line]`.
Shows the network coloured by fare zone.

**Bar chart — reliability:** *Clustered bar* → Axis = `lines[Line]`, Value =
`lines[PredictedDelayMin]`, sort descending. Title "Predicted delay by line".

**Donut / column — fleet mix:** count of `lines[Reliability]` (Good/Fair/Poor),
or `lines[Type]` (U-Bahn vs S-Bahn).

**Matrix — line scorecard:** Rows = `lines[Line]`; Values = Stops, PredictedDelayMin,
Reliability. Add **conditional formatting** on PredictedDelayMin (green→red) and on
Reliability (icons or background colour).

**Slicers:** `lines[Type]` (U/S-Bahn) and `stations[FareZone]` to filter everything.

**Fares card/table:** show `fares` so a viewer sees ticket prices by zone.

## 6. The story to tell (for interviews)

> "I built a data pipeline (Python) that pulls Berlin's real U/S-Bahn network from
> the VBB API, runs an ML delay model and a spatial accessibility analysis, and
> exports a star schema into Power BI. The dashboard gives a transit operator
> on-time %, a line reliability scorecard, network coverage and transit-desert
> KPIs, with fare-zone mapping — turning raw open data into operational decisions."

## Tips

- Theme: **View → Themes** → pick a light theme; set accent to DB red `#EC0016`.
- Use the `lines[ColorHex]` column to colour each line consistently.
- Publish to **Power BI Service** for a shareable link, or export the `.pbix`
  and add a screenshot to your portfolio.
