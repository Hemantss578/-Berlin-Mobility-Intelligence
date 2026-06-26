import { PathLayer, PolygonLayer, ScatterplotLayer } from "@deck.gl/layers";
import type { Cell, CityData, LngLat, Station, TransitLine } from "./types";
import { CITY_CENTER, ZONE_RADII } from "./fares";

export interface Toggles {
  lines: boolean;
  stations: boolean;
  accessibility: boolean; // transit-access choropleth (deserts in red)
  zones: boolean;         // A/B/C fare zones
}

function circle(center: LngLat, km: number, n = 72): LngLat[] {
  const [lon, lat] = center;
  const dLatKm = km / 111;
  const dLonKm = km / (111 * Math.cos((lat * Math.PI) / 180));
  const pts: LngLat[] = [];
  for (let i = 0; i <= n; i++) {
    const a = (2 * Math.PI * i) / n;
    pts.push([lon + dLonKm * Math.cos(a), lat + dLatKm * Math.sin(a)]);
  }
  return pts;
}

const ZONE_DATA = [
  { zone: "C", polygon: circle(CITY_CENTER, ZONE_RADII.C), fill: [22, 163, 94, 26], line: [22, 163, 94, 180] },
  { zone: "B", polygon: circle(CITY_CENTER, ZONE_RADII.B), fill: [245, 158, 11, 30], line: [217, 119, 6, 200] },
  { zone: "A", polygon: circle(CITY_CENTER, ZONE_RADII.A), fill: [236, 0, 22, 34], line: [236, 0, 22, 220] },
];

export interface LayerExtras {
  selectedLine?: string | null;
  proposedPath?: LngLat[] | null;
  candidates?: { position: LngLat; score: number; rank: number }[] | null;
}

function clamp01(x: number) {
  return Math.max(0, Math.min(1, x));
}

/** Higher transit access → green; low (transit desert) → red. */
export function rampAccess(v: number): [number, number, number] {
  const n = clamp01(v / 100);
  return [Math.round(220 * (1 - n)) + 20, Math.round(110 + 130 * n), 80];
}

export function buildLayers(data: { cells: Cell[]; transit: CityData["transit"] }, t: Toggles, extra: LayerExtras = {}) {
  const layers: any[] = [];
  const sel = extra.selectedLine;

  if (t.zones) {
    layers.push(
      new PolygonLayer({
        id: "fare-zones",
        data: ZONE_DATA,
        getPolygon: (d: any) => d.polygon,
        getFillColor: (d: any) => d.fill,
        getLineColor: (d: any) => d.line,
        lineWidthMinPixels: 2,
        stroked: true,
        filled: true,
        pickable: true,
      })
    );
  }

  if (t.accessibility) {
    layers.push(
      new PolygonLayer<Cell>({
        id: "accessibility",
        data: data.cells,
        getPolygon: (c) => c.polygon,
        getFillColor: (c) => [...rampAccess(c.transit_access ?? 0), 110] as any,
        getLineColor: [255, 255, 255, 30],
        lineWidthMinPixels: 0.5,
        stroked: true,
        filled: true,
        pickable: true,
      })
    );
  }

  if (t.lines) {
    layers.push(
      new PathLayer<TransitLine>({
        id: "transit-lines",
        data: data.transit.lines,
        getPath: (l) => l.path,
        getColor: (l) => (sel && l.name !== sel ? [120, 120, 140, 110] : [...l.color, 255]) as any,
        getWidth: (l) => (sel && l.name === sel ? 8 : 4.5),
        widthMinPixels: 3,
        capRounded: true,
        jointRounded: true,
        pickable: true,
        updateTriggers: { getColor: [sel], getWidth: [sel] },
      })
    );
  }

  if (t.stations) {
    layers.push(
      new ScatterplotLayer<Station>({
        id: "stations",
        data: data.transit.stations,
        getPosition: (s) => [s.lon, s.lat],
        getRadius: 70,
        radiusMinPixels: 3.5,
        radiusMaxPixels: 8,
        getFillColor: [33, 37, 45],
        getLineColor: [255, 255, 255],
        lineWidthMinPixels: 1.5,
        stroked: true,
        pickable: true,
      })
    );
  }

  if (extra.candidates && extra.candidates.length) {
    layers.push(
      new ScatterplotLayer({
        id: "candidate-stations",
        data: extra.candidates,
        getPosition: (d: any) => d.position,
        getRadius: 320,
        radiusMinPixels: 9,
        radiusMaxPixels: 22,
        getFillColor: [219, 39, 119, 210],
        getLineColor: [255, 255, 255],
        lineWidthMinPixels: 2.5,
        stroked: true,
        pickable: true,
      })
    );
  }

  if (extra.proposedPath && extra.proposedPath.length === 2) {
    layers.push(
      new PathLayer({
        id: "proposed-link",
        data: [{ path: extra.proposedPath }],
        getPath: (d: any) => d.path,
        getColor: [236, 72, 153, 255],
        getWidth: 8,
        widthMinPixels: 4,
        capRounded: true,
        jointRounded: true,
      })
    );
    layers.push(
      new ScatterplotLayer({
        id: "proposed-endpoints",
        data: extra.proposedPath.map((p) => ({ position: p })),
        getPosition: (d: any) => d.position,
        getRadius: 130,
        radiusMinPixels: 5,
        getFillColor: [236, 72, 153],
        getLineColor: [255, 255, 255],
        lineWidthMinPixels: 2,
        stroked: true,
      })
    );
  }

  return layers;
}
