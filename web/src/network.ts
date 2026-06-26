import type { Station, Transit, LngLat } from "./types";

// Speeds / penalties used to weight the transit graph (minutes).
const LINE_SPEED_KMH = 35;
const NEW_LINE_SPEED_KMH = 50; // a direct express link is faster
const TRANSFER_MAX_KM = 0.45;
const TRANSFER_MINUTES = 5;

export function haversineKm(a: LngLat, b: LngLat): number {
  const R = 6371;
  const dLat = ((b[1] - a[1]) * Math.PI) / 180;
  const dLon = ((b[0] - a[0]) * Math.PI) / 180;
  const la1 = (a[1] * Math.PI) / 180;
  const la2 = (b[1] * Math.PI) / 180;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(la1) * Math.cos(la2) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

type Graph = Map<string, { to: string; w: number }[]>;

function addEdge(g: Graph, a: string, b: string, w: number) {
  if (!g.has(a)) g.set(a, []);
  if (!g.has(b)) g.set(b, []);
  g.get(a)!.push({ to: b, w });
  g.get(b)!.push({ to: a, w });
}

/** Build a transit graph: consecutive stations on each line + nearby transfers. */
export function buildGraph(transit: Transit): { graph: Graph; byName: Map<string, Station> } {
  const g: Graph = new Map();
  const byName = new Map<string, Station>();
  transit.stations.forEach((s) => byName.set(s.name, s));

  // Edges along each line (stations are stored in order per line).
  const byLine = new Map<string, Station[]>();
  transit.stations.forEach((s) => {
    if (!byLine.has(s.line)) byLine.set(s.line, []);
    byLine.get(s.line)!.push(s);
  });
  byLine.forEach((stations) => {
    for (let i = 0; i < stations.length - 1; i++) {
      const a = stations[i], b = stations[i + 1];
      const km = haversineKm([a.lon, a.lat], [b.lon, b.lat]);
      addEdge(g, a.name, b.name, (km / LINE_SPEED_KMH) * 60);
    }
  });

  // Transfer edges between nearby stations on different lines.
  const all = transit.stations;
  for (let i = 0; i < all.length; i++) {
    for (let j = i + 1; j < all.length; j++) {
      if (all[i].line === all[j].line) continue;
      const km = haversineKm([all[i].lon, all[i].lat], [all[j].lon, all[j].lat]);
      if (km <= TRANSFER_MAX_KM) addEdge(g, all[i].name, all[j].name, TRANSFER_MINUTES);
    }
  }
  return { graph: g, byName };
}

/** Dijkstra shortest travel time (minutes) between two stations. */
export function shortestMinutes(graph: Graph, start: string, end: string): number {
  const dist = new Map<string, number>();
  graph.forEach((_, k) => dist.set(k, Infinity));
  dist.set(start, 0);
  const visited = new Set<string>();
  while (visited.size < dist.size) {
    let u: string | null = null;
    let best = Infinity;
    dist.forEach((d, k) => { if (!visited.has(k) && d < best) { best = d; u = k; } });
    if (u === null) break;
    if (u === end) return dist.get(end)!;
    visited.add(u);
    for (const e of graph.get(u) || []) {
      const nd = dist.get(u)! + e.w;
      if (nd < (dist.get(e.to) ?? Infinity)) dist.set(e.to, nd);
    }
  }
  return dist.get(end) ?? Infinity;
}

export interface PlanResult {
  baseline: number;
  proposed: number;
  saved: number;
  pct: number;
  newConnection: boolean;
  worthwhile: boolean;
}

/** Evaluate adding a direct link between two stations: predicted time saved. */
export function evaluateNewLink(transit: Transit, aName: string, bName: string): PlanResult | null {
  const { graph, byName } = buildGraph(transit);
  const a = byName.get(aName), b = byName.get(bName);
  if (!a || !b) return null;

  const baseline = shortestMinutes(graph, aName, bName);

  // Clone graph + add the proposed direct edge.
  const g2: Graph = new Map();
  graph.forEach((edges, k) => g2.set(k, [...edges]));
  const km = haversineKm([a.lon, a.lat], [b.lon, b.lat]);
  addEdge(g2, aName, bName, (km / NEW_LINE_SPEED_KMH) * 60 + 1);
  const proposed = shortestMinutes(g2, aName, bName);

  const newConnection = !isFinite(baseline);
  const saved = isFinite(baseline) ? baseline - proposed : Infinity;
  const pct = isFinite(baseline) && baseline > 0 ? (saved / baseline) * 100 : 100;
  return {
    baseline,
    proposed,
    saved,
    pct,
    newConnection,
    worthwhile: newConnection || (isFinite(saved) && saved >= 5),
  };
}
