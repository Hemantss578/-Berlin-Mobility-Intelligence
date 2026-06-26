// Live data: VBB realtime departures + Open-Meteo weather + the delay model.

export interface Departure {
  line: string;
  direction: string;
  when: string | null;
  delayMin: number | null;
}

export interface Weather {
  temp: number;
  precip: number;
  wind: number;
}

export interface DelayModel {
  features: string[];
  coef: number[];
  intercept: number;
  r2: number;
}

const VBB = "https://v6.vbb.transport.rest";

/** Live departures for a real VBB stop id (with realtime delays). */
export async function fetchDepartures(stopId: string): Promise<Departure[]> {
  const url = `${VBB}/stops/${encodeURIComponent(stopId)}/departures?duration=60&results=12&subway=true&suburban=true&tram=true&bus=false&ferry=false&regional=true&express=false`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`VBB ${res.status}`);
  const data = await res.json();
  const list = Array.isArray(data) ? data : data.departures ?? [];
  return list.map((d: any) => ({
    line: d.line?.name ?? "?",
    direction: d.direction ?? "",
    when: d.when ?? d.plannedWhen ?? null,
    delayMin: typeof d.delay === "number" ? Math.round(d.delay / 60) : null,
  }));
}

/** Current Berlin weather from Open-Meteo (keyless, CORS-enabled). */
export async function fetchWeather(): Promise<Weather> {
  const url = "https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=13.405&current=temperature_2m,precipitation,wind_speed_10m";
  const res = await fetch(url);
  if (!res.ok) throw new Error(`weather ${res.status}`);
  const c = (await res.json()).current;
  return { temp: c.temperature_2m, precip: c.precipitation, wind: c.wind_speed_10m };
}

function isPeak(hour: number): boolean {
  return (hour >= 7 && hour <= 9) || (hour >= 16 && hour <= 19);
}

/** Apply the exported linear model to predict expected delay minutes. */
export function predictDelay(model: DelayModel, w: Weather, hour: number, sbahn: boolean): number {
  const feat: Record<string, number> = {
    precip_mm: w.precip,
    wind_kmh: w.wind,
    freeze: w.temp < 0 ? 1 : 0,
    peak: isPeak(hour) ? 1 : 0,
    sbahn: sbahn ? 1 : 0,
  };
  const y = model.features.reduce((s, f, i) => s + model.coef[i] * (feat[f] ?? 0), model.intercept);
  return Math.max(0, y);
}

export function formatTime(iso: string | null): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "—";
  }
}
