"""Erzeugt bzw. aktualisiert research/gemeinden.csv aus offiziellen swisstopo-Daten.

Quellen (data.geo.admin.ch):
- swissBOUNDARIES3D (Gemeinden mit BFS-Nr., Bezirk, Kanton, Einwohnerzahl)
- Amtliches Ortschaftenverzeichnis (PLZ pro Gemeinde)

Die Recherche-Spalten (quelle_url, format, ...) werden bei einem erneuten Lauf
beibehalten, nur die Stammdaten werden neu geschrieben.

Aufruf: uv run research/build_gemeinden.py [KANTON ...]   (Standard: ZH)
Integrierte Regionen werden immer aufgenommen, auch aus anderen Kantonen.
"""

import csv
import glob
import io
import os
import sqlite3
import sys
import tempfile
import unicodedata
import zipfile

import requests
import yaml

STAC = "https://data.geo.admin.ch/api/stac/v0.9/collections"
PLZ_URL = (
    "https://data.geo.admin.ch/ch.swisstopo-vd.ortschaftenverzeichnis_plz/"
    "ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz_2056.csv.zip"
)
HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "gemeinden.csv")
REGIONS_DIR = os.path.join(HERE, "..", "config", "regions")

BASE_COLUMNS = ["bfs_nr", "gemeinde", "kanton", "bezirk", "einwohner", "plz"]
RESEARCH_COLUMNS = [
    "openerz_region",
    "status",
    "quelle_url",
    "format",
    "plattform",
    "verband",
    "notizen",
]
COLUMNS = BASE_COLUMNS + RESEARCH_COLUMNS

# Regionen, deren Name nicht direkt einem Gemeindenamen entspricht
REGION_BFS = {"stgallen": 3203, "berg-tg": 4891, "buerglen-tg": 4911, "schlatt-tg": 4546, "roggwil-tg": 4431, "buch-sh": 2961, "gossau-zh": 115, "langnau": 136, "uetikon": 159, "wald-zh": 120, "wangen-bruttisellen": 200, "wettswil": 14, "wil-zh": 71, "zurich": 261}


def slug(name):
    name = name.split(" (")[0].lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue")):
        name = name.replace(a, b)
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "-".join(name.replace("-", " ").split())


def latest_boundaries_url():
    url = f"{STAC}/ch.swisstopo.swissboundaries3d/items?limit=100"
    items = requests.get(url, timeout=60).json()["features"]
    item = sorted(items, key=lambda f: f["id"])[-1]
    return next(a["href"] for a in item["assets"].values() if a["href"].endswith(".gpkg.zip"))


def load_municipalities(tmp):
    data = requests.get(latest_boundaries_url(), timeout=300).content
    zipfile.ZipFile(io.BytesIO(data)).extractall(tmp)
    db = sqlite3.connect(glob.glob(os.path.join(tmp, "**", "*.gpkg"), recursive=True)[0])
    rows = db.execute(
        """
        select h.bfs_nummer, h.name, h.kantonsnummer, b.name, h.einwohnerzahl
        from tlm_hoheitsgebiet h
        left join tlm_bezirksgebiet b on b.bezirksnummer = h.bezirksnummer
        where h.objektart = 'Gemeindegebiet'
        """
    ).fetchall()
    return rows


def load_plz():
    data = requests.get(PLZ_URL, timeout=120).content
    zf = zipfile.ZipFile(io.BytesIO(data))
    name = next(n for n in zf.namelist() if n.endswith(".csv"))
    reader = csv.DictReader(io.TextIOWrapper(zf.open(name), encoding="utf-8-sig"), delimiter=";")
    plz, canton = {}, {}
    for r in reader:
        bfs = int(r["BFS-Nr"])
        plz.setdefault(bfs, set()).add(r["PLZ4"])
        canton[bfs] = r["Kantonskürzel"]
    return plz, canton


def load_regions():
    regions = {}
    for path in sorted(glob.glob(os.path.join(REGIONS_DIR, "*.yml"))):
        with open(path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        regions[cfg.get("region") or os.path.basename(path)[:-4]] = cfg
    return regions


def main():
    cantons = sys.argv[1:] or ["ZH"]
    plz, canton_of = load_plz()
    with tempfile.TemporaryDirectory() as tmp:
        munis = load_municipalities(tmp)

    regions = load_regions()
    region_by_bfs = {}
    by_slug = {slug(m[1]): m[0] for m in munis}
    for region in regions:
        bfs = REGION_BFS.get(region) or by_slug.get(region)
        if bfs:
            region_by_bfs[bfs] = region

    existing = {}
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, encoding="utf-8") as f:
            existing = {int(r["bfs_nr"]): r for r in csv.DictReader(f)}

    out = []
    for bfs, name, _, bezirk, einwohner in munis:
        kanton = canton_of.get(bfs)
        # integrated regions are always listed, other municipalities only for the given cantons
        if kanton not in cantons and bfs not in existing and bfs not in region_by_bfs:
            continue
        row = {c: "" for c in COLUMNS}
        row.update(existing.get(bfs, {}))
        row.update(
            bfs_nr=bfs,
            gemeinde=name,
            kanton=kanton or "",
            bezirk=bezirk or "",
            einwohner=einwohner or "",
            plz=" ".join(sorted(plz.get(bfs, []))),
        )
        if bfs in region_by_bfs:
            row["openerz_region"] = region_by_bfs[bfs]
            row["status"] = "integriert"
        row["status"] = row["status"] or "offen"
        out.append(row)

    out.sort(key=lambda r: (r["kanton"], int(r["bfs_nr"])))
    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    print(f"{len(out)} Gemeinden geschrieben nach {CSV_PATH}")


if __name__ == "__main__":
    main()
