"""Erzeugt die Karten der Webseite (docs/assets/karte/).

Quelle: swissBOUNDARIES3D von swisstopo (Open Data, data.geo.admin.ch).
Die Grenzen werden vereinfacht und als SVG-Pfade in LV95-Koordinaten (Einheit 100 m,
y nach unten) gespeichert. So kommt die Karte ohne externe Kartendienste aus.

- schweiz.json: Übersicht mit allen Kantonen
- <KT>.json (z.B. ZH.json): Detailkarte eines Kantons mit seinen Gemeinden
- suche.json: alle Gemeinden mit Kanton, Region und PLZ für die Suche

Jede Gemeinde erhält den OpenERZ-Regionsnamen, unter dem sie integriert wäre
(gleiche Logik wie build_gemeinden.py), und ihre Postleitzahlen für die Suche.
Ob eine Region tatsächlich verfügbar ist, entscheidet die Webseite zur Laufzeit
anhand von /api/parameter/regions. Die Dateien müssen also nur neu erzeugt werden,
wenn sich Gemeindegrenzen ändern (Fusionen) oder der Name einer neuen Region nicht
dem Gemeindenamen entspricht (die Zuordnung kommt aus `bfs` der Region-Config).

Aufruf: uv run --with shapely --with requests --with pyyaml research/build_karte.py
"""

import glob
import io
import json
import os
import sqlite3
import tempfile
import zipfile

import requests
from shapely import wkb
from shapely.geometry import MultiPolygon, Point

from build_gemeinden import latest_boundaries_url, load_plz, load_regions, region_bfs, slug

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "docs", "assets", "karte")
SOURCE = "swissBOUNDARIES3D, Bundesamt für Landestopografie swisstopo"
SCALE_CH = 500  # Übersicht: 1 Einheit = 500 m
SCALE_KT = 100  # Kantonskarte: 1 Einheit = 100 m


def gpkg_geometry(blob):
    """GeoPackage-Binary -> shapely-Geometrie (Header überspringen)."""
    flags = blob[3]
    envelope = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(flags >> 1) & 0x07]
    return wkb.loads(bytes(blob[8 + envelope:]))


class Projection:
    def __init__(self, geoms, scale):
        self.scale = scale
        self.minx = min(g.bounds[0] for g in geoms)
        self.miny = min(g.bounds[1] for g in geoms)
        self.maxx = max(g.bounds[2] for g in geoms)
        self.maxy = max(g.bounds[3] for g in geoms)

    def xy(self, x, y):
        return round((x - self.minx) / self.scale), round((self.maxy - y) / self.scale)

    def meta(self):
        """Umrechnung LV95 -> Kartenkoordinaten: x = (E - origin[0]) / scale, y = (origin[1] - N) / scale"""
        return {"origin": [round(self.minx), round(self.maxy)], "scale": self.scale, "size": self.size()}

    def size(self):
        return self.xy(self.maxx, self.miny)

    def point(self, geom):
        p = geom.representative_point()
        return self.xy(p.x, p.y)

    def ring(self, coords):
        pts = [self.xy(x, y) for x, y, *_ in coords]
        dedup = [pts[0]]
        for p in pts[1:]:
            if p != dedup[-1]:
                dedup.append(p)
        if len(dedup) < 4:
            return ""
        out = f"M{dedup[0][0]} {dedup[0][1]}"
        px, py = dedup[0]
        for x, y in dedup[1:-1]:
            out += f"l{x - px} {y - py}"
            px, py = x, y
        return out + "z"

    def path(self, geom):
        geom = geom.simplify(self.scale * 0.6, preserve_topology=True)
        polys = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
        parts = []
        for p in polys:
            parts.append(self.ring(p.exterior.coords))
            parts += [self.ring(r.coords) for r in p.interiors]
        return "".join(parts)


def merge(rows):
    shapes, info = {}, {}
    for key, blob, *rest in rows:
        g = gpkg_geometry(blob)
        shapes[key] = shapes[key].union(g) if key in shapes else g
        info[key] = rest
    return shapes, info


def assign_regions(muni_info, canton_abbr):
    """Regionsname pro Gemeinde. Gleichnamige Gemeinden (z.B. Kilchberg ZH/BL) erhalten
    das Kantonskürzel als Zusatz, ausser es ist die Gemeinde einer bestehenden Region."""
    region_of = {v: k for k, v in region_bfs().items()}
    by_slug = {}
    for bfs, (name, _) in muni_info.items():
        by_slug.setdefault(slug(name), []).append(bfs)
    configured = set(load_regions())
    for key, members in by_slug.items():
        free = [b for b in members if b not in region_of]
        if len(members) == 1 and free:
            region_of[free[0]] = key
            continue
        if key in configured and key not in region_of.values():
            # bestehende Region mit mehrdeutigem Namen: die Zürcher Gemeinde ist gemeint
            zh = [b for b in free if canton_abbr.get(b) == "ZH"]
            if len(zh) == 1:
                region_of[zh[0]] = key
                free.remove(zh[0])
        for b in free:
            region_of[b] = f"{key}-{canton_abbr.get(b, '').lower()}"
    return region_of


def inherit_plz(plz, shapes, current_bfs):
    """PLZ für frisch fusionierte Gemeinden, die das Ortschaftenverzeichnis noch nicht kennt:
    von der bisherigen Karte, d.h. von den Vorgängergemeinden innerhalb der neuen Grenzen."""
    old = []
    for path in glob.glob(os.path.join(OUT_DIR, "[A-Z][A-Z].json")):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        east, north = data["origin"]
        for g in data["gemeinden"]:
            x, y = g["xy"]
            old.append((g, Point(east + x * data["scale"], north - y * data["scale"])))
    previous = {g["bfs"]: g["plz"] for g, _ in old}
    for bfs in current_bfs:
        if plz.get(bfs):
            continue
        inherited = set(previous.get(bfs, []))
        if bfs not in previous:
            for g, point in old:
                if g["bfs"] not in current_bfs and shapes[bfs].contains(point):
                    inherited.update(g["plz"])
        plz[bfs] = inherited


def write(name, data):
    path = os.path.join(OUT_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    return os.path.getsize(path)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        data = requests.get(latest_boundaries_url(), timeout=300).content
        zipfile.ZipFile(io.BytesIO(data)).extractall(tmp)
        db = sqlite3.connect(glob.glob(os.path.join(tmp, "**", "*.gpkg"), recursive=True)[0])
        munis = db.execute(
            "select bfs_nummer, geom, name, kantonsnummer from tlm_hoheitsgebiet "
            "where objektart = 'Gemeindegebiet' and icc = 'CH'"
        ).fetchall()
        cantons = db.execute(
            "select kantonsnummer, geom, name from tlm_kantonsgebiet where icc = 'CH'"
        ).fetchall()

    plz, canton_abbr = load_plz()
    muni_shapes, muni_info = merge(munis)
    region_of = assign_regions(muni_info, canton_abbr)
    inherit_plz(plz, muni_shapes, set(muni_info))
    canton_shapes, canton_info = merge(cantons)

    # Kantonskürzel über die Gemeinden bestimmen (das Ortschaftenverzeichnis kennt die Kürzel)
    abbr_of_canton = {}
    for bfs, (_, kt_nr) in muni_info.items():
        if canton_abbr.get(bfs):
            abbr_of_canton.setdefault(kt_nr, canton_abbr[bfs])

    os.makedirs(OUT_DIR, exist_ok=True)
    ch = Projection(canton_shapes.values(), SCALE_CH)
    overview = {"quelle": SOURCE, **ch.meta(), "kantone": []}
    total = 0
    search = []
    for nr in sorted(canton_shapes):
        abbr = abbr_of_canton[nr]
        geom = canton_shapes[nr]
        overview["kantone"].append(
            {"kt": abbr, "name": canton_info[nr][0], "xy": ch.point(geom), "d": ch.path(geom)}
        )

        members = sorted(b for b, (_, kt_nr) in muni_info.items() if kt_nr == nr)
        kt = Projection([muni_shapes[b] for b in members], SCALE_KT)
        detail = {"quelle": SOURCE, "kt": abbr, "name": canton_info[nr][0], **kt.meta(), "gemeinden": []}
        for bfs in members:
            name = muni_info[bfs][0]
            g = muni_shapes[bfs]
            search.append([name, abbr, region_of[bfs], " ".join(sorted(plz.get(bfs, [])))])
            detail["gemeinden"].append(
                {
                    "bfs": bfs,
                    "name": name,
                    "region": region_of[bfs],
                    "plz": sorted(plz.get(bfs, [])),
                    "xy": kt.point(g),
                    "d": kt.path(g),
                }
            )
        total += write(f"{abbr}.json", detail)

    # Regionen, deren Gemeinde fusioniert ist (z.B. Greppen -> Weggis), haben keine eigene Fläche
    # mehr, bleiben aber über die Suche erreichbar.
    for region, bfs in region_bfs().items():
        if bfs not in muni_info:
            cfg = load_regions()[region]
            print(f"ohne Fläche (fusioniert?): {region} (BFS {bfs})")
            search.append([cfg["name"], cfg["canton"], region, " ".join(sorted(plz.get(bfs, [])))])

    total += write("schweiz.json", overview)
    total += write("suche.json", sorted(search))
    print(f"{len(canton_shapes)} Kantone, {len(muni_shapes)} Gemeinden, {total // 1024} KB -> {OUT_DIR}")


if __name__ == "__main__":
    main()
