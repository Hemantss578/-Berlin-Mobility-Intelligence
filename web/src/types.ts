export type LngLat = [number, number];

export interface Building {
  polygon: LngLat[];
  height: number;
  solar_kwh: number;
  solar_class: "low" | "medium" | "high";
}

export interface Cell {
  polygon: LngLat[];
  heat_index: number;
  tree_density: number;
  greening_priority: number;
  building_density: number;
  avg_building_height: number;
  cluster: number;
  transit_distance_km?: number;
  transit_access?: number;
  underserved?: boolean;
  anomaly?: number;
  anomaly_score?: number;
}

export interface Tree {
  lon: number;
  lat: number;
  species: string;
}

export interface Station {
  name: string;
  lon: number;
  lat: number;
  line: string;
  id?: string; // real VBB stop id (present after fetch_transit.py) — enables live data
}

export interface TransitLine {
  name: string;
  color: [number, number, number];
  path: LngLat[];
}

export interface Transit {
  lines: TransitLine[];
  stations: Station[];
}

export interface District {
  name: string;
  polygon: LngLat[];
  clon: number;
  clat: number;
  health_score: number;
  green: number;
  clean: number;
  connected: number;
}

export interface Energy {
  mix: { source: string; mwh: number; color: number[] }[];
  renewable_share: number;
  carbon_intensity: number;
  renewable_ts: number[];
  carbon_ts: number[];
}

export interface Meta {
  generated_at: string;
  counts: Record<string, number>;
  solar_model: { r2?: number; mae_kwh?: number; n_buildings?: number };
  energy: { renewable_share: number; carbon_intensity: number };
  underserved_cells?: number;
  anomaly_cells?: number;
  insight?: { x: string; y: string; slope: number; intercept: number; r: number };
}

export interface CityData {
  buildings: Building[];
  cells: Cell[];
  trees: Tree[];
  transit: Transit;
  districts: District[];
  energy: Energy;
  meta: Meta;
}
