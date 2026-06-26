import { useEffect, useMemo, useState } from "react";
import DeckGL from "@deck.gl/react";
import { Map } from "react-map-gl/maplibre";
import { buildLayers, Toggles } from "./layers";
import { Departure, DelayModel, Weather, fetchDepartures, fetchWeather, formatTime, predictDelay } from "./live";
import Bi from "./Bi";
import { zoneOf } from "./fares";
import type { Cell, Meta, Transit } from "./types";

const BASEMAP = "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json";
const INITIAL_VIEW_STATE = { longitude: 13.405, latitude: 52.51, zoom: 10.4, pitch: 35, bearing: -8 };

const inBerlin = (lon: number, lat: number) => lon >= 13.05 && lon <= 13.78 && lat >= 52.33 && lat <= 52.68;
function sanitizeTransit(t: any): Transit {
  const stations = (t?.stations || []).filter((s: any) => inBerlin(s.lon, s.lat));
  const lines = (t?.lines || [])
    .map((l: any) => ({ ...l, path: (l.path || []).filter((p: number[]) => inBerlin(p[0], p[1])) }))
    .filter((l: any) => l.path.length >= 2);
  return { lines, stations };
}

async function getJSON(name: string) {
  return fetch(`${import.meta.env.BASE_URL}data/${name}.json`).then((r) => r.json());
}

const DEFAULT: Toggles = { lines: true, stations: true, accessibility: false, zones: false };
const mean = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);

function getTooltip({ object }: any) {
  if (!object) return null;
  if (object.transit_access !== undefined && object.polygon)
    return { text: `Transit access ${object.transit_access}${object.underserved ? " · ⚠ transit desert" : ""}\nNearest station ${object.transit_distance_km ?? "-"} km` };
  if (object.rank && object.score !== undefined && object.position) return { text: `★ Recommended station #${object.rank} · serves ~${object.served} under-served areas · score ${object.score}` };
  if (object.line && object.lon !== undefined) return { text: `${object.name} · ${object.line}` };
  if (object.path) return { text: `Line ${object.name ?? "proposed"}` };
  return null;
}

function Detail({ o, onClose }: { o: any; onClose: () => void }) {
  let title = "Feature";
  let rows: [string, any][] = [];
  if (o.transit_access !== undefined && o.polygon) {
    title = "Area";
    rows = [["Transit access", o.transit_access], ["Nearest station", o.transit_distance_km !== undefined ? `${o.transit_distance_km} km` : "-"], ["Transit desert", o.underserved ? "⚠ yes" : "no"]];
  } else if (o.rank && o.position) {
    title = `★ Recommended station #${o.rank}`;
    rows = [["Priority score", o.score], ["Current access", o.access], ["Serves under-served areas", `~${o.served}`]];
  } else if (o.line) {
    title = `Station · ${o.line}`;
    rows = [["Name", o.name], ["Fare zone", o.lon !== undefined ? zoneOf(o.lon, o.lat) : "-"]];
  }
  return (
    <div className="detail">
      <div className="detail-head"><strong>{title}</strong><button onClick={onClose}>✕</button></div>
      {rows.map(([k, v]) => <div className="detail-row" key={k}><span>{k}</span><b>{String(v)}</b></div>)}
    </div>
  );
}

export default function App() {
  const [transit, setTransit] = useState<Transit | null>(null);
  const [cells, setCells] = useState<Cell[]>([]);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [delayModel, setDelayModel] = useState<DelayModel | null>(null);
  const [weather, setWeather] = useState<Weather | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [view, setView] = useState<"map" | "bi">("map");
  const [toggles, setToggles] = useState<Toggles>(DEFAULT);
  const [selLine, setSelLine] = useState<string | null>(null);
  const [showAllLines, setShowAllLines] = useState(false);
  const [selected, setSelected] = useState<any>(null);
  const [showCandidates, setShowCandidates] = useState(true);
  const [liveStation, setLiveStation] = useState<any>(null);
  const [departures, setDepartures] = useState<Departure[]>([]);
  const [depState, setDepState] = useState<"idle" | "loading" | "error">("idle");

  useEffect(() => {
    Promise.all([getJSON("transit"), getJSON("cells"), getJSON("meta")])
      .then(([t, c, m]) => { setTransit(sanitizeTransit(t)); setCells(c); setMeta(m); })
      .catch(() => setError("Could not load /data/*.json. Run the pipeline first."));
    getJSON("delay_model").then(setDelayModel).catch(() => {});
    fetchWeather().then(setWeather).catch(() => {});
  }, []);

  // Site-selection model: rank areas that are poorly served AND high-demand,
  // and estimate how many nearby under-served areas each new station would help.
  const candidates = useMemo(() => {
    if (!cells.length) return [];
    const centroids = cells.map((c) => {
      const ring = c.polygon; const n = Math.min(4, ring.length);
      let x = 0, y = 0; for (let i = 0; i < n; i++) { x += ring[i][0]; y += ring[i][1]; }
      return [x / n, y / n] as [number, number];
    });
    const accs = cells.map((c) => c.transit_access ?? 0);
    const dens = cells.map((c) => c.building_density ?? 0);
    const aMn = Math.min(...accs), aMx = Math.max(...accs), dMn = Math.min(...dens), dMx = Math.max(...dens);
    const na = (v: number) => (aMx > aMn ? (v - aMn) / (aMx - aMn) : 0);
    const nd = (v: number) => (dMx > dMn ? (v - dMn) / (dMx - dMn) : 0);
    const R = 0.022; // ~1.7 km in degrees — walking catchment of a station
    return cells.map((c, idx) => {
      const pos = centroids[idx];
      let served = 0;
      for (let j = 0; j < cells.length; j++) {
        const d = Math.hypot(centroids[j][0] - pos[0], centroids[j][1] - pos[1]);
        if (d <= R && (cells[j].transit_access ?? 0) < 40) served++;
      }
      const score = 0.6 * (1 - na(c.transit_access ?? 0)) + 0.4 * nd(c.building_density ?? 0);
      return { position: pos, score: Math.round(score * 100), access: c.transit_access ?? 0, served };
    }).sort((a, b) => b.score - a.score).slice(0, 6).map((c, i) => ({ ...c, rank: i + 1 }));
  }, [cells]);

  const layers = useMemo(
    () => (transit ? buildLayers({ cells, transit }, toggles, { selectedLine: selLine, candidates: showCandidates ? candidates : null }) : []),
    [transit, cells, toggles, selLine, showCandidates, candidates]
  );

  async function loadDepartures(o: any) {
    if (!o?.id) return;
    setLiveStation(o); setSelected(o); setDepState("loading");
    try { setDepartures(await fetchDepartures(o.id)); setDepState("idle"); }
    catch { setDepartures([]); setDepState("error"); }
  }
  async function handleClick(info: any) {
    const o = info.object ?? null;
    if (o && o.id && o.lon !== undefined && o.line) await loadDepartures(o);
    else setSelected(o);
  }

  const set = (k: keyof Toggles, v: boolean) => setToggles((t) => ({ ...t, [k]: v }));

  if (error) return <div className="center">{error}</div>;
  if (!transit || !meta) return <div className="center">Loading Berlin transit…</div>;

  const lineCounts = transit.lines
    .map((l) => ({ ...l, stops: transit.stations.filter((s) => s.line === l.name).length }))
    .filter((l) => l.stops >= 2); // hide lines that didn't resolve any stops
  const avgAccess = cells.length ? mean(cells.map((c) => c.transit_access ?? 0)) : 0;
  const hour = new Date().getHours();
  const observed = departures.filter((d) => d.delayMin != null);
  const obsAvg = observed.length ? mean(observed.map((d) => d.delayMin as number)) : null;
  const liveIsS = !!liveStation?.line?.startsWith("S");
  const predForStation = weather && delayModel && liveStation ? predictDelay(delayModel, weather, hour, liveIsS) : null;

  return (
    <div className="app">
      <header className="topbar">
        <h1>🚇 Berlin Mobility Intelligence</h1>
        <span className="tag">real network · live delays · ML · BI</span>
        <div className="viewswitch">
          <button className={view === "map" ? "on" : ""} onClick={() => setView("map")}>🗺️ Map</button>
          <button className={view === "bi" ? "on" : ""} onClick={() => setView("bi")}>📊 BI Dashboard</button>
        </div>
      </header>

      {view === "bi" && (
        <div className="bi-wrap">
          <Bi transit={transit} cells={cells} meta={meta} delayModel={delayModel} weather={weather} />
        </div>
      )}

      <div className="body" style={{ display: view === "map" ? "grid" : "none" }}>
        {/* LEFT */}
        <aside className="col">
          <section className="card">
            <strong>Map layers</strong>
            <label><input type="checkbox" checked={toggles.lines} onChange={(e) => set("lines", e.target.checked)} /> lines</label>
            <label><input type="checkbox" checked={toggles.stations} onChange={(e) => set("stations", e.target.checked)} /> stations</label>
            <label><input type="checkbox" checked={toggles.accessibility} onChange={(e) => set("accessibility", e.target.checked)} /> transit access (deserts)</label>
            <label><input type="checkbox" checked={toggles.zones} onChange={(e) => set("zones", e.target.checked)} /> fare zones (A/B/C)</label>
            {toggles.accessibility && <p className="muted">Green = well connected · red = transit desert.</p>}
            {toggles.zones && (
              <div className="legend">
                <span><i style={{ background: "#ec0016" }} /> A — inside the Ring</span>
                <span><i style={{ background: "#d97706" }} /> B — rest of Berlin</span>
                <span><i style={{ background: "#16a35e" }} /> C — Brandenburg</span>
                <span className="muted">Approximate zones.</span>
              </div>)}
          </section>

          <section className="card">
            <strong>★ Recommend new stations (AI)</strong>
            <p className="muted">Site-selection model: ranks areas that are <b>under-served</b> (low access) and <b>high-demand</b> (dense), and estimates how many nearby under-served areas each new station would help.</p>
            <label><input type="checkbox" checked={showCandidates} onChange={(e) => setShowCandidates(e.target.checked)} /> show on map (pink ★)</label>
            <ol className="rank">
              {candidates.map((c) => (
                <li key={c.rank}><span className="dot" style={{ background: "#db2777" }} />
                  #{c.rank} · serves ~{c.served} areas<b>score {c.score}</b></li>))}
            </ol>
          </section>

          <section className="card">
            <strong>🚇 Lines ({lineCounts.length})</strong>
            <button className="linkbtn" onClick={() => setShowAllLines((v) => !v)}>
              {showAllLines ? "▾ Hide lines" : "▸ Show all lines"}
            </button>
            {showAllLines && lineCounts.map((l) => (
              <div key={l.name}>
                <div className={`line-row ${selLine === l.name ? "on" : ""}`} onClick={() => setSelLine(selLine === l.name ? null : l.name)}>
                  <span className="swatch" style={{ background: `rgb(${l.color.join(",")})` }} />
                  <b>{l.name}</b><span className="muted">{l.stops} stops</span>
                </div>
                {selLine === l.name && (
                  <div className="substations">
                    {transit.stations.filter((s) => s.line === l.name).map((s) => (
                      <div key={s.id ?? s.name} className={`subrow ${liveStation?.id === s.id ? "on" : ""}`}
                        onClick={() => loadDepartures(s)}>{s.name.replace(/ \(Berlin\)$/, "")}</div>))}
                  </div>)}
              </div>))}
          </section>
        </aside>

        {/* CENTER map */}
        <div className="mapwrap">
          <DeckGL initialViewState={INITIAL_VIEW_STATE} controller layers={layers} getTooltip={getTooltip}
            onClick={handleClick} style={{ position: "absolute", inset: 0 }}>
            <Map reuseMaps mapStyle={BASEMAP} />
          </DeckGL>
          {selected && <Detail o={selected} onClose={() => setSelected(null)} />}
        </div>

        {/* RIGHT */}
        <aside className="col">
          <section className="card">
            <strong>Network at a glance</strong>
            <div className="kpis">
              <div><span>{transit.lines.length}</span>lines</div>
              <div><span>{transit.stations.length}</span>stations</div>
              <div><span>{meta.underserved_cells ?? "-"}</span>transit deserts</div>
              <div><span>{avgAccess.toFixed(0)}</span>avg access</div>
            </div>
          </section>

          <section className="card">
            <strong>🚆 Live trains & delays</strong>
            {weather ? <p className="muted">Berlin now · {weather.temp}°C · {weather.precip} mm rain · {weather.wind} km/h wind</p> : <p className="muted">Loading weather…</p>}
            {weather && delayModel && (
              <div className="callout">Predicted delay (weather model, R² {delayModel.r2}): U-Bahn <b>{predictDelay(delayModel, weather, hour, false).toFixed(1)}</b> min · S-Bahn <b>{predictDelay(delayModel, weather, hour, true).toFixed(1)}</b> min</div>)}
            {liveStation ? (
              <>
                <p className="muted">Live departures · <b>{liveStation.name}</b></p>
                {depState === "loading" ? <p className="muted">Loading…</p>
                  : depState === "error" ? <p className="muted">Couldn't reach the VBB API.</p>
                  : departures.length === 0 ? <p className="muted">No departures returned.</p>
                  : <ul className="dep">{departures.map((d, i) => (
                      <li key={i}><span className="dl">{d.line}</span><span className="dir">{d.direction}</span>
                        <b className={d.delayMin && d.delayMin > 0 ? "late" : ""}>{formatTime(d.when)}{d.delayMin != null ? ` (+${d.delayMin})` : ""}</b></li>))}</ul>}
                {obsAvg != null && predForStation != null && (
                  <div className="callout">🤖 Model predicted <b>{predForStation.toFixed(1)}</b> min · observed now <b>{obsAvg.toFixed(1)}</b> min</div>)}
              </>
            ) : (
              <p className="muted">Click a station for live times. Real data needs <code>python fetch_transit.py</code>.</p>)}
          </section>

          <section className="card">
            <strong>📊 Transit deserts</strong>
            <p className="muted">Enable the "transit access" layer to see under-served areas (red) — cells far from any station, from the spatial accessibility analysis.</p>
          </section>
        </aside>
      </div>
    </div>
  );
}
