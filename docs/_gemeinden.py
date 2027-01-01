#!/usr/bin/env python3
"""
Writes one page per region: docs/gemeinde/<region>/index.qmd (pre-render step in _quarto.yml).

The page is meant to be linked by the municipality: only its dates (the app of the start page with a fixed
region, see `app-config` in docs/assets/js/app.js), a summary of the rules of the config
(openerzpy/summary.py), the collection stations and the source of the data.
The metadata comes from config/regions/<region>.yml, the source from research/gemeinden.csv.
The folder docs/gemeinde/ is generated and not in git.

Usage (from docs/, Quarto runs it before rendering): uv run python _gemeinden.py
"""

import csv
import html
import logging
import os
import shutil
import sys
from datetime import date
from urllib.parse import quote

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)

from openerzpy import summary  # noqa: E402

DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "gemeinde")
SITE_URL = "https://metaodi.ch/openerz/"

CANTONS = {
    "AG": "Aargau", "AI": "Appenzell Innerrhoden", "AR": "Appenzell Ausserrhoden", "BE": "Bern",
    "BL": "Basel-Landschaft", "BS": "Basel-Stadt", "FR": "Freiburg", "GE": "Genf", "GL": "Glarus",
    "GR": "Graubünden", "JU": "Jura", "LU": "Luzern", "NE": "Neuenburg", "NW": "Nidwalden", "OW": "Obwalden",
    "SG": "St. Gallen", "SH": "Schaffhausen", "SO": "Solothurn", "SZ": "Schwyz", "TG": "Thurgau", "TI": "Tessin",
    "UR": "Uri", "VD": "Waadt", "VS": "Wallis", "ZG": "Zug", "ZH": "Zürich",
}


def esc(text):
    return html.escape(str(text), quote=True)


def format_number(number):
    """Swiss thousands separator: 1013 -> 1'013"""
    return f"{number:,}".replace(",", "'")


def upper_first(text):
    return text[:1].upper() + text[1:]


def sources():
    """BFS number -> URL of the source (research/gemeinden.csv)."""
    result = {}
    with open(os.path.join(ROOT, "research", "gemeinden.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("quelle_url", "").startswith("http"):
                result[row["bfs_nr"]] = row["quelle_url"]
    return result


def type_names(config):
    names = [summary.TYPES.get(t, t) for t in summary.TYPES if t in (config.get("collections") or {})]
    return names


# a card with this many groups (areas with different rules) spans the full width, the groups side by side
WIDE_GROUPS = 3


def rules_html(result):
    """Cards of the rules: the wide ones (many areas) first, the others in columns (masonry)."""
    wide, cards = [], []
    for t in result["types"]:
        groups = []
        for g in t["groups"]:
            parts = []
            if g["areas"]:
                parts.append(f'<p class="rule-group__areas">{esc(", ".join(g["areas"]))}</p>')
            if g["items"]:
                parts.append('<ul class="rule-list">' +
                             "".join(f"<li>{esc(upper_first(item))}</li>" for item in g["items"]) + "</ul>")
            for key in ("station", "description"):
                if g[key]:
                    label = "Ort: " if key == "station" else ""
                    parts.append(f'<p class="rule-meta">{esc(label + g[key])}</p>')
            if g["holidays"]:
                intro = (f"Fällt die Abfuhr auf einen Feiertag, {g['holiday_rule']}:" if g["holiday_rule"]
                         else "An Feiertagen:")
                parts.append('<div class="rule-holidays"><p>' + esc(intro) + "</p><ul>" +
                             "".join(f"<li>{esc(h)}</li>" for h in g["holidays"]) + "</ul></div>")
            for text in g["excluded"]:
                parts.append(f'<p class="rule-meta">{esc(text)}.</p>')
            areas = "|".join(g["area_keys"])
            groups.append(f'<div class="rule-group" data-areas="{esc(areas)}">' + "".join(parts) + "</div>")
        # one dot per waste type (waste types with the same rules share a card)
        dots = "".join(f'<span class="tag__dot t-{esc(wt)}" aria-hidden="true"></span>' for wt in t["types"])
        is_wide = len(groups) >= WIDE_GROUPS
        (wide if is_wide else cards).append(
            f'<article class="oe-card rule-card{" rule-card--wide" if is_wide else ""}">'
            f'<h3><span class="rule-card__dots">{dots}</span>{esc(t["name"])}</h3>'
            f'<div class="rule-groups">{"".join(groups)}</div></article>'
        )
    return ("".join(f"\n{c}" for c in wide) +
            ('\n<div class="rule-cards">' + "".join(f"\n{c}" for c in cards) + "\n</div>" if cards else ""))


def page(region, config, result, source):
    name = config.get("name") or region
    canton = CANTONS.get(str(config.get("canton", "")).upper(), "")
    types = type_names(config)
    types_text = summary.join(types[:4]) + (" und mehr" if len(types) > 4 else "")
    url = f"{SITE_URL}gemeinde/{region}/"
    description = (f"Abfuhrtermine {name}: {types_text}. Nächste Termine ansehen, "
                   f"als Kalender abonnieren oder als PDF ausdrucken.")

    has_rules = bool(result and result["types"])
    rules = ""
    if has_rules:
        note = ("<p class=\"muted small\">Die übrigen Abfallarten übernimmt OpenERZ direkt aus dem Abfallkalender "
                "der Gemeinde.</p>" if result["cache"] else "")
        rules = f'''
<section class="oe-section oe-section--alt" id="regeln" aria-labelledby="regeln-title">
  <div class="oe-container">
    <div class="oe-section__head">
      <h2 id="regeln-title">So wird in {esc(name)} gesammelt</h2>
      <p class="muted">Die Regeln, aus denen OpenERZ die Termine berechnet, in Worten<span id="rules-area"></span>.
        Massgebend sind die Termine im Kalender oben und die Angaben der Gemeinde.</p>
      {note}
    </div>
{rules_html(result)}
  </div>
</section>
'''

    origin = ("OpenERZ berechnet die Termine aus den Regeln des Abfallkalenders der Gemeinde."
              if has_rules and not result["cache"] else
              "OpenERZ übernimmt die Termine aus dem Abfallkalender der Gemeinde und gleicht sie regelmässig ab.")
    source_html = (f' Quelle: <a href="{esc(source)}" rel="noopener">Abfallkalender von {esc(name)}</a>.'
                   if source else "")
    editor = (f' – oder schlag eine Korrektur der Regeln im <a href="../../editor.html?region={esc(quote(region))}">'
              'Regel-Editor</a> vor' if has_rules and not result["cache"] else "")
    cta_rules = ('<a class="oe-btn oe-btn--ghost oe-btn--lg" href="#regeln">So wird gesammelt</a>'
                 if has_rules else "")
    hero_meta = " · ".join(x for x in [f"Kanton {canton}" if canton else "", "Abfuhrkalender"] if x)

    return f'''---
pagetitle: "Abfuhrtermine {esc(name)} – Kalender abonnieren"
description: "{esc(description)}"
page-layout: custom
anchor-sections: false
---

<!-- Erzeugt von docs/_gemeinden.py aus config/regions/{region}.yml – nicht von Hand ändern. -->

```{{=html}}
<section class="hero hero--gemeinde">
  <div class="oe-container">
    <p class="eyebrow">{esc(hero_meta)}</p>
    <h1>Abfuhrtermine {esc(name)}</h1>
    <p class="lead">{esc(types_text)}: die nächsten Termine auf einen Blick, als Kalender abonnieren
      oder als PDF ausdrucken.</p>
    <div class="hero__cta">
      <a class="oe-btn oe-btn--primary oe-btn--lg" href="#abonnieren">Kalender abonnieren</a>
      {cta_rules}
    </div>
  </div>
</section>

<section class="oe-section oe-section--tight" id="termine" aria-label="Termine">
  <div class="oe-container">
    <div id="app-config" data-region="{esc(region)}" data-name="{esc(name)}" hidden></div>
```

{{{{< include /_app.qmd >}}}}

```{{=html}}
  </div>
</section>
{rules}
<section class="oe-section" id="sammelstellen" aria-labelledby="sammelstellen-title" hidden>
  <div class="oe-container">
    <div class="oe-section__head">
      <h2 id="sammelstellen-title">Sammelstellen</h2>
      <p class="muted">Für Glas, Metall, Altöl, Textilien und weitere Abfälle.</p>
    </div>
    <ul class="stations" id="stations"></ul>
  </div>
</section>

<section class="oe-section{' oe-section--alt' if not has_rules else ''}" id="ueber" aria-labelledby="ueber-title">
  <div class="oe-container oe-container--narrow">
    <h2 id="ueber-title">Über diese Daten</h2>
    <p>{esc(origin)}{source_html} <span id="data-range"></span></p>
    <p>Stimmt ein Termin nicht? <a id="report-link-about" href="../../feedback.html?art=problem&amp;gemeinde={esc(quote(name))}">Melde es uns</a>{editor}.</p>
    <div class="oe-card share">
      <h3>Für die Gemeinde: diese Seite verlinken</h3>
      <p class="muted small">Gerne darf die Gemeinde {esc(name)} auf ihrer Website auf diese Seite verweisen.
        Sie zeigt nur die Termine von {esc(name)} und ist kostenlos und ohne Werbung oder Tracking.</p>
      <div class="copy-field">
        <input id="share-url" type="text" readonly spellcheck="false" value="{esc(url)}" aria-label="Link auf diese Seite">
        <button type="button" class="oe-btn oe-btn--primary" data-copy="share-url">Kopieren</button>
      </div>
    </div>
    <p class="muted small">Weitere Gemeinden: <a href="../../index.html#gemeinden">alle Gemeinden mit Daten</a>.</p>
  </div>
</section>

<div class="oe-toast" id="toast" role="status" aria-live="polite"></div>
<script src="../../assets/js/app.js" defer></script>
```
'''


def overview(regions):
    """docs/gemeinde/index.qmd: links to the pages of all municipalities, grouped by canton."""
    by_canton = {}
    for region, config in regions:
        canton = str(config.get("canton", "")).upper()
        by_canton.setdefault(canton, []).append((config.get("name") or region, region))
    sections = []
    for canton in sorted(by_canton, key=lambda c: CANTONS.get(c, c)):
        items = sorted(by_canton[canton], key=lambda item: item[0].lower())
        links = "".join(f'<li><a href="{esc(region)}/">{esc(name)}</a></li>' for name, region in items)
        title = f"Kanton {CANTONS[canton]}" if canton in CANTONS else "Weitere"
        sections.append(f'<h2>{esc(title)} <span class="muted small">({format_number(len(items))})</span></h2>'
                        f'<ul class="gemeinde-list">{links}</ul>')
    return f'''---
pagetitle: "Abfuhrtermine aller Gemeinden"
description: "Die Abfuhrtermine von {format_number(len(regions))} Schweizer Gemeinden, eine Seite pro Gemeinde – ansehen, als Kalender abonnieren oder als PDF ausdrucken."
page-layout: custom
anchor-sections: false
---

<!-- Erzeugt von docs/_gemeinden.py aus config/regions/*.yml – nicht von Hand ändern. -->

```{{=html}}
<section class="oe-section">
  <div class="oe-container">
    <div class="oe-section__head">
      <h1>Abfuhrtermine aller Gemeinden</h1>
      <p class="lead">Jede der {format_number(len(regions))} Gemeinden hat eine eigene Seite: die nächsten Termine, die Regeln in Worten,
        die Sammelstellen und das Kalender-Abo. Die Termine aller Gemeinden findest du auch auf der
        <a href="../index.html#termine">Startseite</a>.</p>
    </div>
    {"".join(sections)}
  </div>
</section>
```
'''


def write(target, content):
    """Writes only changed files, so that quarto preview does not render all pages again."""
    os.makedirs(os.path.dirname(target), exist_ok=True)
    old = open(target, encoding="utf-8").read() if os.path.exists(target) else None
    if old != content:
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)


def main():
    logging.disable(logging.WARNING)
    today = date.today()
    source_urls = sources()
    regions_dir = os.path.join(ROOT, "config", "regions")
    written = set()
    configs = []
    for file in sorted(os.listdir(regions_dir)):
        if not file.endswith(".yml"):
            continue
        path = os.path.join(regions_dir, file)
        region = file[:-4]
        with open(path, encoding="utf-8") as f:
            config = yaml.safe_load(f)
        result = summary.summarize(path, today=today)
        content = page(region, config, result, source_urls.get(str(config.get("bfs", ""))))
        write(os.path.join(OUT, region, "index.qmd"), content)
        written.add(region)
        configs.append((region, config))
    write(os.path.join(OUT, "index.qmd"), overview(configs))
    # pages of regions that no longer exist
    for name in os.listdir(OUT):
        if name not in written and os.path.isdir(os.path.join(OUT, name)):
            shutil.rmtree(os.path.join(OUT, name))
    print(f"{len(written)} Gemeindeseiten in docs/gemeinde/")


if __name__ == "__main__":
    main()
