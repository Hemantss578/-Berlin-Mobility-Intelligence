"""Real Berlin U-Bahn + S-Bahn network definition and resolver.

Each line is an ordered list of real station names. ``build_real_transit`` calls
the VBB REST API (v6.vbb.transport.rest, keyless + CORS) to resolve each name to
a real stop ID and coordinates, then assembles lines (paths) and stations. Real
IDs are what the live-departures API needs.
"""
from __future__ import annotations

import time
from typing import Callable, Optional

# name: (color RGB, [ordered station names])
LINES: dict[str, tuple[list[int], list[str]]] = {
    "U1": ([122, 173, 76], [
        "Uhlandstraße", "Kurfürstendamm", "Wittenbergplatz", "Nollendorfplatz", "Kurfürstenstraße",
        "Gleisdreieck", "Möckernbrücke", "Hallesches Tor", "Prinzenstraße", "Kottbusser Tor",
        "Görlitzer Bahnhof", "Schlesisches Tor", "Warschauer Straße"]),
    "U2": ([218, 66, 30], [
        "Pankow", "Vinetastraße", "Schönhauser Allee", "Eberswalder Straße", "Senefelderplatz",
        "Rosa-Luxemburg-Platz", "Alexanderplatz", "Klosterstraße", "Spittelmarkt", "Hausvogteiplatz",
        "Stadtmitte", "Mohrenstraße", "Potsdamer Platz", "Gleisdreieck", "Bülowstraße", "Nollendorfplatz",
        "Wittenbergplatz", "Zoologischer Garten", "Ernst-Reuter-Platz", "Deutsche Oper", "Bismarckstraße",
        "Sophie-Charlotte-Platz", "Kaiserdamm", "Theodor-Heuss-Platz", "Neu-Westend", "Olympia-Stadion", "Ruhleben"]),
    "U3": ([0, 122, 91], [
        "Nollendorfplatz", "Wittenbergplatz", "Augsburger Straße", "Spichernstraße", "Hohenzollernplatz",
        "Fehrbelliner Platz", "Heidelberger Platz", "Rüdesheimer Platz", "Breitenbachplatz", "Podbielskiallee",
        "Dahlem-Dorf", "Oskar-Helene-Heim", "Onkel Toms Hütte", "Krumme Lanke"]),
    "U4": ([240, 215, 34], [
        "Nollendorfplatz", "Viktoria-Luise-Platz", "Bayerischer Platz", "Rathaus Schöneberg", "Innsbrucker Platz"]),
    "U5": ([126, 83, 48], [
        "Hauptbahnhof", "Bundestag", "Brandenburger Tor", "Unter den Linden", "Museumsinsel", "Rotes Rathaus",
        "Alexanderplatz", "Schillingstraße", "Strausberger Platz", "Frankfurter Tor", "Frankfurter Allee",
        "Lichtenberg", "Friedrichsfelde", "Tierpark", "Biesdorf-Süd", "Elsterwerdaer Platz", "Wuhletal",
        "Kienberg", "Hellersdorf", "Louis-Lewin-Straße", "Hönow"]),
    "U6": ([140, 109, 171], [
        "Alt-Tegel", "Borsigwerke", "Holzhauser Straße", "Scharnweberstraße", "Kurt-Schumacher-Platz",
        "Afrikanische Straße", "Rehberge", "Seestraße", "Leopoldplatz", "Wedding", "Reinickendorfer Straße",
        "Naturkundemuseum", "Oranienburger Tor", "Friedrichstraße", "Stadtmitte", "Kochstraße", "Hallesches Tor",
        "Mehringdamm", "Platz der Luftbrücke", "Paradestraße", "Tempelhof", "Alt-Tempelhof", "Ullsteinstraße",
        "Westphalweg", "Alt-Mariendorf"]),
    "U7": ([82, 141, 186], [
        "Rathaus Spandau", "Altstadt Spandau", "Zitadelle", "Haselhorst", "Paulsternstraße", "Rohrdamm",
        "Siemensdamm", "Halemweg", "Jakob-Kaiser-Platz", "Jungfernheide", "Mierendorffplatz",
        "Richard-Wagner-Platz", "Bismarckstraße", "Wilmersdorfer Straße", "Adenauerplatz", "Konstanzer Straße",
        "Fehrbelliner Platz", "Blissestraße", "Berliner Straße", "Bayerischer Platz", "Eisenacher Straße",
        "Kleistpark", "Yorckstraße", "Möckernbrücke", "Mehringdamm", "Gneisenaustraße", "Südstern",
        "Hermannplatz", "Rathaus Neukölln", "Karl-Marx-Straße", "Neukölln", "Grenzallee", "Blaschkoallee",
        "Parchimer Allee", "Britz-Süd", "Johannisthaler Chaussee", "Lipschitzallee", "Wutzkyallee",
        "Zwickauer Damm", "Rudow"]),
    "U8": ([34, 79, 134], [
        "Wittenau", "Rathaus Reinickendorf", "Karl-Bonhoeffer-Nervenklinik", "Lindauer Allee", "Paracelsus-Bad",
        "Residenzstraße", "Franz-Neumann-Platz", "Osloer Straße", "Pankstraße", "Gesundbrunnen", "Voltastraße",
        "Bernauer Straße", "Rosenthaler Platz", "Weinmeisterstraße", "Alexanderplatz", "Jannowitzbrücke",
        "Heinrich-Heine-Straße", "Moritzplatz", "Kottbusser Tor", "Schönleinstraße", "Hermannplatz",
        "Boddinstraße", "Leinestraße", "Hermannstraße"]),
    "U9": ([243, 121, 29], [
        "Osloer Straße", "Nauener Platz", "Leopoldplatz", "Amrumer Straße", "Westhafen", "Birkenstraße",
        "Turmstraße", "Hansaplatz", "Zoologischer Garten", "Kurfürstendamm", "Spichernstraße", "Güntzelstraße",
        "Berliner Straße", "Bundesplatz", "Friedrich-Wilhelm-Platz", "Walther-Schreiber-Platz", "Schloßstraße",
        "Rathaus Steglitz"]),
    "S41": ([162, 60, 46], [
        "Gesundbrunnen", "Schönhauser Allee", "Prenzlauer Allee", "Greifswalder Straße", "Landsberger Allee",
        "Storkower Straße", "Frankfurter Allee", "Ostkreuz", "Treptower Park", "Sonnenallee", "Neukölln",
        "Hermannstraße", "Tempelhof", "Südkreuz", "Schöneberg", "Innsbrucker Platz", "Bundesplatz",
        "Heidelberger Platz", "Hohenzollerndamm", "Halensee", "Westkreuz", "Charlottenburg", "Westend",
        "Jungfernheide", "Beusselstraße", "Westhafen", "Wedding", "Gesundbrunnen"]),
    "S1": ([222, 77, 164], [
        "Wittenau", "Wilhelmsruh", "Schönholz", "Wollankstraße", "Bornholmer Straße", "Gesundbrunnen",
        "Humboldthain", "Nordbahnhof", "Oranienburger Straße", "Friedrichstraße", "Brandenburger Tor",
        "Potsdamer Platz", "Anhalter Bahnhof", "Yorckstraße", "Schöneberg", "Friedenau", "Rathaus Steglitz",
        "Botanischer Garten", "Lichterfelde West", "Zehlendorf", "Mexikoplatz", "Schlachtensee", "Nikolassee", "Wannsee"]),
    "S3": ([10, 79, 158], [
        "Spandau", "Stresow", "Pichelsberg", "Olympiastadion", "Heerstraße", "Messe Süd", "Westkreuz",
        "Charlottenburg", "Savignyplatz", "Zoologischer Garten", "Tiergarten", "Bellevue", "Hauptbahnhof",
        "Friedrichstraße", "Hackescher Markt", "Alexanderplatz", "Jannowitzbrücke", "Ostbahnhof",
        "Warschauer Straße", "Ostkreuz", "Karlshorst", "Köpenick", "Erkner"]),
    "S7": ([129, 109, 166], [
        "Wannsee", "Nikolassee", "Grunewald", "Westkreuz", "Charlottenburg", "Savignyplatz", "Zoologischer Garten",
        "Tiergarten", "Bellevue", "Hauptbahnhof", "Friedrichstraße", "Hackescher Markt", "Alexanderplatz",
        "Ostbahnhof", "Ostkreuz", "Lichtenberg", "Springpfuhl", "Marzahn", "Ahrensfelde"]),
    "S2": ([0, 119, 82], [
        "Buch", "Karow", "Blankenburg", "Bornholmer Straße", "Gesundbrunnen", "Nordbahnhof", "Friedrichstraße",
        "Potsdamer Platz", "Anhalter Bahnhof", "Yorckstraße", "Südkreuz", "Priesterweg", "Südende", "Lankwitz",
        "Lichterfelde Ost", "Lichtenrade", "Blankenfelde"]),
    "S25": ([0, 119, 82], [
        "Hennigsdorf", "Tegel", "Schönholz", "Wollankstraße", "Bornholmer Straße", "Gesundbrunnen", "Nordbahnhof",
        "Friedrichstraße", "Potsdamer Platz", "Yorckstraße", "Südkreuz", "Lankwitz", "Lichterfelde Ost", "Teltow Stadt"]),
    "S26": ([0, 119, 82], [
        "Waidmannslust", "Wittenau", "Schönholz", "Bornholmer Straße", "Gesundbrunnen", "Nordbahnhof",
        "Friedrichstraße", "Potsdamer Platz", "Südkreuz", "Lichterfelde Ost", "Teltow Stadt"]),
    "S5": ([255, 99, 25], [
        "Spandau", "Stresow", "Pichelsberg", "Olympiastadion", "Heerstraße", "Messe Süd", "Westkreuz",
        "Charlottenburg", "Zoologischer Garten", "Hauptbahnhof", "Friedrichstraße", "Alexanderplatz",
        "Ostbahnhof", "Ostkreuz", "Lichtenberg", "Friedrichsfelde Ost", "Biesdorf", "Wuhletal", "Kaulsdorf",
        "Mahlsdorf", "Hoppegarten", "Strausberg"]),
    "S8": ([111, 125, 28], [
        "Hohen Neuendorf", "Blankenburg", "Pankow", "Bornholmer Straße", "Gesundbrunnen", "Ostkreuz",
        "Treptower Park", "Schöneweide", "Grünau", "Zeuthen", "Königs Wusterhausen"]),
    "S85": ([111, 125, 28], [
        "Waidmannslust", "Pankow", "Bornholmer Straße", "Schönhauser Allee", "Prenzlauer Allee",
        "Greifswalder Straße", "Landsberger Allee", "Frankfurter Allee", "Ostkreuz", "Treptower Park",
        "Schöneweide", "Grünau"]),
    "S9": ([158, 56, 112], [
        "Flughafen BER", "Schönefeld", "Grünau", "Schöneweide", "Treptower Park", "Ostkreuz", "Ostbahnhof",
        "Alexanderplatz", "Friedrichstraße", "Hauptbahnhof", "Zoologischer Garten", "Westkreuz", "Spandau"]),
    "S42": ([205, 123, 0], [
        "Gesundbrunnen", "Wedding", "Westhafen", "Beusselstraße", "Jungfernheide", "Westend", "Westkreuz",
        "Halensee", "Hohenzollerndamm", "Heidelberger Platz", "Bundesplatz", "Innsbrucker Platz", "Schöneberg",
        "Südkreuz", "Tempelhof", "Hermannstraße", "Neukölln", "Sonnenallee", "Treptower Park", "Ostkreuz",
        "Frankfurter Allee", "Storkower Straße", "Landsberger Allee", "Greifswalder Straße", "Prenzlauer Allee",
        "Schönhauser Allee", "Gesundbrunnen"]),
    "S45": ([193, 143, 56], [
        "Südkreuz", "Tempelhof", "Hermannstraße", "Neukölln", "Köllnische Heide", "Baumschulenweg",
        "Schöneweide", "Flughafen BER"]),
    "S46": ([193, 143, 56], [
        "Westend", "Westkreuz", "Halensee", "Heidelberger Platz", "Bundesplatz", "Innsbrucker Platz", "Schöneberg",
        "Südkreuz", "Tempelhof", "Hermannstraße", "Neukölln", "Baumschulenweg", "Schöneweide", "Adlershof",
        "Grünau", "Königs Wusterhausen"]),
    "S47": ([193, 143, 56], [
        "Hermannstraße", "Köllnische Heide", "Baumschulenweg", "Schöneweide", "Spindlersfeld"]),
    "S75": ([90, 142, 186], [
        "Westkreuz", "Charlottenburg", "Zoologischer Garten", "Hauptbahnhof", "Friedrichstraße", "Alexanderplatz",
        "Ostbahnhof", "Ostkreuz", "Lichtenberg", "Friedrichsfelde Ost", "Springpfuhl", "Wartenberg"]),
}


# Berlin bounding box — reject stops resolved to other cities (ambiguous names).
_LON_MIN, _LON_MAX = 13.05, 13.78
_LAT_MIN, _LAT_MAX = 52.33, 52.68


def _in_berlin(lon: float, lat: float) -> bool:
    return _LON_MIN <= lon <= _LON_MAX and _LAT_MIN <= lat <= _LAT_MAX


def _query_vbb(name: str, prefer: str = "subway") -> Optional[dict]:
    """Resolve a station name to a VBB stop inside Berlin, preferring a stop that
    actually serves the right mode (``subway`` for U-, ``suburban`` for S-Bahn)."""
    import requests

    url = "https://v6.vbb.transport.rest/locations"
    r = requests.get(url, params={"query": f"{name}, Berlin", "results": 8, "stops": "true",
                                  "addresses": "false", "poi": "false"}, timeout=20)
    r.raise_for_status()
    in_berlin = []
    for s in r.json():
        loc = s.get("location") or {}
        if loc.get("latitude") is None:
            continue
        lon, lat = float(loc["longitude"]), float(loc["latitude"])
        if _in_berlin(lon, lat):
            in_berlin.append((s, lon, lat))
    if not in_berlin:
        return None
    # Prefer a stop that serves the expected product; else fall back to first.
    for s, lon, lat in in_berlin:
        if (s.get("products") or {}).get(prefer):
            return {"id": str(s["id"]), "name": s.get("name", name), "lon": lon, "lat": lat}
    s, lon, lat = in_berlin[0]
    return {"id": str(s["id"]), "name": s.get("name", name), "lon": lon, "lat": lat}


def build_real_transit(query_fn: Callable[..., Optional[dict]] = _query_vbb,
                       sleep: float = 0.7) -> dict:
    """Resolve all lines/stations into a transit dict with real IDs + coords.

    Stations are emitted PER LINE (not globally de-duplicated) so every line —
    including ones that share stations, like the S41/S42 Ring — lists its own
    stops. The same physical stop may appear once per line it serves.
    """
    cache: dict[tuple, Optional[dict]] = {}
    lines_out, stations_out = [], []

    def resolve(name: str, prefer: str) -> Optional[dict]:
        key = (name, prefer)
        if key not in cache:
            try:
                cache[key] = query_fn(name, prefer)
            except Exception:
                cache[key] = None
            time.sleep(sleep)
        return cache[key]

    for line, (color, names) in LINES.items():
        prefer = "subway" if line.startswith("U") else "suburban"
        path, seen_in_line = [], set()
        for nm in names:
            st = resolve(nm, prefer)
            if not st:
                continue
            path.append([round(st["lon"], 5), round(st["lat"], 5)])
            if st["id"] not in seen_in_line:          # avoid dup within the same line
                seen_in_line.add(st["id"])
                stations_out.append({"name": st["name"], "id": st["id"],
                                     "lon": round(st["lon"], 5), "lat": round(st["lat"], 5), "line": line})
        if len(path) >= 2:
            lines_out.append({"name": line, "color": color, "path": path})

    return {"lines": lines_out, "stations": stations_out}
