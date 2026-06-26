// Berlin VBB fare zones (A/B/C) and ticket recommendation.
// Zones are approximated by distance from the city centre:
//   A = inside the S-Bahn Ring, B = rest of Berlin, C = surrounding Brandenburg.
// Prices are approximate VBB single/day adult fares — confirm on bvg.de / vbb.de.

import type { LngLat } from "./types";

export type Zone = "A" | "B" | "C";

const CENTER: LngLat = [13.409, 52.521]; // ~Alexanderplatz
const A_RADIUS_KM = 6;
const B_RADIUS_KM = 15;

export function haversineKm(a: LngLat, b: LngLat): number {
  const R = 6371;
  const dLat = ((b[1] - a[1]) * Math.PI) / 180;
  const dLon = ((b[0] - a[0]) * Math.PI) / 180;
  const la1 = (a[1] * Math.PI) / 180, la2 = (b[1] * Math.PI) / 180;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(la1) * Math.cos(la2) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export function zoneOf(lon: number, lat: number): Zone {
  const d = haversineKm(CENTER, [lon, lat]);
  return d <= A_RADIUS_KM ? "A" : d <= B_RADIUS_KM ? "B" : "C";
}

export const ZONE_RADII = { A: A_RADIUS_KM, B: B_RADIUS_KM, C: 26 };
export const CITY_CENTER = CENTER;

export interface Fare {
  ticket: string;   // e.g. "AB"
  zones: string;    // "A · B"
  single: number;   // € single adult
  day: number;      // € day pass
}

/** Recommend the cheapest valid ticket for a trip between two zones. */
export function recommendFare(z1: Zone, z2: Zone): Fare {
  const set = new Set<Zone>([z1, z2]);
  const hasA = set.has("A"), hasC = set.has("C");
  if (hasA && hasC) return { ticket: "ABC", zones: "A · B · C", single: 4.9, day: 11.6 };
  if (hasC) return { ticket: "BC", zones: "B · C", single: 4.4, day: 11.4 };
  return { ticket: "AB", zones: "A · B", single: 3.8, day: 10.6 };
}
