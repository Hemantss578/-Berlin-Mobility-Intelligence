import { useMemo } from "react";
import { DelayModel, Weather, predictDelay } from "./live";
import type { Cell, Meta, Transit } from "./types";

const mean = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);
const DEFAULT_WEATHER: Weather = { temp: 10, precip: 0, wind: 12 };

function rating(delay: number): { label: string; cls: string } {
  if (delay < 2.5) return { label: "Good", cls: "ok" };
  if (delay < 4) return { label: "Fair", cls: "warn" };
  return { label: "Poor", cls: "bad" };
}

/** Horizontal bar list. */
function Bars({ rows, unit, max }: { rows: { label: string; value: number; color?: string }[]; unit: string; max?: number }) {
  const m = max ?? Math.max(...rows.map((r) => r.value), 1);
  return (
    <div className="bars">
      {rows.map((r) => (
        <div className="barrow" key={r.label}>
          <span className="bl">{r.label}</span>
          <div className="bt"><div className="bf" style={{ width: `${(r.value / m) * 100}%`, background: r.color ?? "#3b82f6" }} /></div>
          <span className="bv">{r.value.toFixed(unit === "min" ? 1 : 0)}{unit}</span>
        </div>))}
    </div>
  );
}

export default function Bi({ transit, cells, meta, delayModel, weather }:
  { transit: Transit; cells: Cell[]; meta: Meta; delayModel: DelayModel | null; weather: Weather | null }) {
  const w = weather ?? DEFAULT_WEATHER;
  const hour = new Date().getHours();

  const lineStats = useMemo(() => transit.lines.map((l) => {
    const stops = transit.stations.filter((s) => s.line === l.name).length;
    const isS = l.name.startsWith("S");
    const base = delayModel ? predictDelay(delayModel, w, hour, isS) : 2;
    const predDelay = +(base + 0.07 * stops).toFixed(1); // + line-complexity adjustment
    return { name: l.name, color: `rgb(${l.color.join(",")})`, type: isS ? "S-Bahn" : "U-Bahn", stops, predDelay, ...rating(base + 0.07 * stops) };
  }).sort((a, b) => b.predDelay - a.predDelay), [transit, delayModel, weather]);

  const access = cells.map((c) => c.transit_access ?? 0);
  const coveragePct = cells.length ? (access.filter((a) => a >= 50).length / cells.length) * 100 : 0;
  const desertsPct = cells.length ? ((meta.underserved_cells ?? 0) / cells.length) * 100 : 0;
  const avgPredDelay = mean(lineStats.map((l) => l.predDelay));
  const onTimePct = lineStats.length ? (lineStats.filter((l) => l.predDelay < 4).length / lineStats.length) * 100 : 0;

  // Access distribution histogram (5 buckets).
  const buckets = [0, 20, 40, 60, 80, 100];
  const hist = buckets.slice(0, -1).map((lo, i) => ({
    label: `${lo}-${buckets[i + 1]}`,
    value: access.filter((a) => a >= lo && a < buckets[i + 1] + (i === 4 ? 1 : 0)).length,
    color: ["#ef4444", "#f59e0b", "#eab308", "#84cc16", "#22c55e"][i],
  }));

  const worst = lineStats[0];
  const best = [...lineStats].sort((a, b) => a.predDelay - b.predDelay)[0];
  const biggest = transit.lines.reduce((a, l) => Math.max(a, transit.stations.filter((s) => s.line === l.name).length), 0);

  return (
    <div className="bi">
      <div className="bi-head">
        <h2>📊 Transit Operations — BI Dashboard</h2>
        <p className="muted">Operator decision-support · weather now: {w.temp}°C, {w.precip} mm rain, {w.wind} km/h wind · delay figures are model estimates (R² {delayModel?.r2 ?? "—"}).</p>
      </div>

      <div className="bi-kpis">
        <div className="kpi"><span>{transit.lines.length}</span>lines operated</div>
        <div className="kpi"><span>{transit.stations.length}</span>stations served</div>
        <div className="kpi"><span>{onTimePct.toFixed(0)}%</span>lines on-time (est.)</div>
        <div className="kpi"><span>{avgPredDelay.toFixed(1)}</span>avg delay min (est.)</div>
        <div className="kpi"><span>{coveragePct.toFixed(0)}%</span>area well-covered</div>
        <div className="kpi danger"><span>{desertsPct.toFixed(0)}%</span>area transit desert</div>
      </div>

      <div className="bi-grid">
        <section className="card">
          <strong>Predicted delay by line (worst first)</strong>
          <Bars rows={lineStats.map((l) => ({ label: l.name, value: l.predDelay, color: l.color }))} unit="min" />
        </section>
        <section className="card">
          <strong>Network coverage — accessibility distribution</strong>
          <p className="muted">Cells by transit-access score (red = desert, green = well connected).</p>
          <Bars rows={hist} unit=" cells" />
        </section>
      </div>

      <section className="card">
        <strong>Line reliability scorecard</strong>
        <table className="bi-table">
          <thead><tr><th>Line</th><th>Type</th><th>Stops</th><th>Pred. delay</th><th>Reliability</th></tr></thead>
          <tbody>
            {lineStats.map((l) => (
              <tr key={l.name}>
                <td><span className="swatch" style={{ background: l.color }} /> {l.name}</td>
                <td>{l.type}</td><td>{l.stops}</td><td>{l.predDelay} min</td>
                <td><span className={`pill ${l.cls}`}>{l.label}</span></td>
              </tr>))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <strong>📊 Also available in Power BI</strong>
        <p className="muted">This same model is exported as CSVs (<code>python export_powerbi.py</code>) and rebuilt as a Power BI dashboard — KPI cards, line reliability scorecard, fare-zone map and DAX measures. See <code>powerbi/POWER_BI_GUIDE.md</code>.</p>
      </section>

      <section className="card callouts-card">
        <strong>🧭 Decision insights</strong>
        <ul className="insights">
          <li><b>Least reliable:</b> {worst?.name} (~{worst?.predDelay} min predicted in current conditions) — prioritise for buffer/maintenance.</li>
          <li><b>Most reliable:</b> {best?.name} (~{best?.predDelay} min).</li>
          <li><b>Coverage gap:</b> {meta.underserved_cells ?? 0} areas ({desertsPct.toFixed(0)}%) are transit deserts — candidates for new service.</li>
          <li><b>Largest line:</b> {biggest} stops — operationally most complex.</li>
          <li><b>Weather sensitivity:</b> S-Bahn lines are modelled as more weather-sensitive; expect higher delays in rain/freeze.</li>
        </ul>
      </section>
    </div>
  );
}
