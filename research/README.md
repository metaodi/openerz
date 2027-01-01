# Recherche: Abfallkalender von Schweizer Gemeinden

Ziel: systematisch herausfinden, welche Gemeinden ihren Abfallkalender so publizieren,
dass OpenERZ ihn integrieren kann. Die Recherche läuft Kanton für Kanton und darin Bezirk für Bezirk.

## `gemeinden.csv`

Eine Zeile pro Gemeinde, alle Gemeinden der Schweiz sind erfasst (noch nicht angeschaute mit Status `offen`). Die Stammdaten stammen aus offiziellen swisstopo-Daten
(swissBOUNDARIES3D und Amtliches Ortschaftenverzeichnis) und werden mit
`build_gemeinden.py` erzeugt:

```bash
uv run research/build_gemeinden.py          # Kanton Zürich
uv run research/build_gemeinden.py ZH AG    # weitere Kantone hinzufügen
uv run research/build_gemeinden.py Würenlos # nur eine Gemeinde (Name, "Wangen (SZ)" oder BFS-Nummer)
```

Ein erneuter Lauf aktualisiert nur die Stammdaten. Die Recherche-Spalten bleiben erhalten.
Gemeinden mit einer Config in `config/regions/` werden automatisch als `integriert` markiert und immer aufgenommen,
auch wenn ihr Kanton nicht angegeben ist (z.B. die REAL-Gemeinden im Kanton Luzern). Ebenso alle statistischen
Städte des BFS (Typologie «Statistische Städte 2020» aus den [Raumgliederungen](https://www.agvchapp.bfs.admin.ch/de/typologies/query)).

| Spalte | Inhalt |
|---|---|
| `bfs_nr`, `gemeinde`, `kanton`, `bezirk`, `einwohner`, `plz` | Stammdaten (generiert) |
| `raumtyp` | `Stadt` (statistische Stadt des BFS) oder `Gemeinde` (generiert) |
| `openerz_region` | Name der Region in `config/regions/`, falls integriert |
| `status` | `offen`, `recherchiert`, `kandidat`, `nicht-publiziert`, `ungeeignet`, `integriert` |
| `quelle_url` | beste gefundene Quelle für den Kalender |
| `format` | `ics`, `pdf`, `html`, `api`, `app`, `keins` (kombinierbar, z.B. `ics+pdf`) |
| `plattform` | CMS bzw. Anbieter, z.B. `i-web`, `GOViS`, `WordPress` |
| `verband` | Zweckverband oder Entsorger, falls relevant |
| `naechste_pruefung` | Datum (`JJJJ-MM-TT`), ab dem die Quelle erneut geprüft werden soll; leer: keine Prüfung geplant |
| `notizen` | Freitext: aktuelles Jahr, Zonen, Besonderheiten |

Automatische Recherche mit Claude (Websuche und Abruf der Seiten/PDFs), Ergebnis direkt in `gemeinden.csv`:

```bash
uv run research_sources.py --gemeinde Allschwil           # eine Gemeinde (Name oder BFS-Nummer)
uv run research_sources.py --kanton SO --bezirk Olten     # ein Bezirk, grösste Gemeinden zuerst, max. 20
uv run research_sources.py --kanton BL --status recherchiert --limit 10
uv run research_sources.py --faellig --list               # alle fälligen Gemeinden auflisten (ohne Claude)
uv run research_sources.py --faellig --kanton LU          # fällige Gemeinden recherchieren
```

`naechste_pruefung`: Findet die Recherche den Kalender des gesuchten Jahres (ab November das nächste Jahr), wird das Datum geleert,
sonst neu gesetzt: von November bis Februar auf 14 Tage später, sonst auf den 1. Dezember. Ein Datum bei einer integrierten
Gemeinde heisst, dass Daten fehlen (Grund in `notizen`); `--faellig` listet sie nur auf, recherchiert werden sie nicht.
`build_gemeinden.py` leert das Datum, wenn eine Gemeinde neu integriert ist, danach kann es für Datenlücken wieder gesetzt werden.

Auf GitHub als manueller Workflow «Research municipalities» (`research_sources.yml`), der die Änderungen als PR vorschlägt.
Die Notiz von Claude steht am Anfang von `notizen` (`[Claude <Datum>] … || <bisherige Notizen>`) und wird bei einem
erneuten Lauf ersetzt. Fehlt eine Gemeinde oder ein Kanton in `gemeinden.csv`, trägt das Skript sie vorher mit `build_gemeinden.py` nach
(eine Gemeinde einzeln, bei `--kanton` den ganzen Kanton). Integrierte Gemeinden werden nicht recherchiert (dafür prüft `check_sources.py` die Quellen).

Bedeutung der Status:

- `offen`: noch nicht angeschaut (oder Website nicht erreichbar, siehe Notizen)
- `recherchiert`: Quelle gefunden, aber nur schwer maschinell lesbar (meist PDF)
- `kandidat`: maschinenlesbare Quelle (ICS, strukturierte HTML-Daten, API), Integration lohnt sich
- `ungeeignet`: kein Kalender oder nicht sinnvoll integrierbar
- `integriert`: in OpenERZ vorhanden

## `build_karte.py`

Erzeugt aus swissBOUNDARIES3D die Karten und den Suchindex der Webseite (`docs/assets/karte/`):
eine Schweizkarte mit den Kantonen, pro Kanton eine Karte mit den Gemeinden und `suche.json`
mit allen Gemeinden, ihren Postleitzahlen und dem passenden OpenERZ-Regionsnamen.

```bash
uv run --with shapely --with requests --with pyyaml research/build_karte.py
```

## Plattformen

Viele Gemeinden nutzen dasselbe CMS. Ein Parser pro Plattform kann deshalb viele Gemeinden abdecken.

- **i-web**: Die Seite `/abfalldaten` enthält eine Tabelle `icmsTable-abfallsammlung`, deren Daten
  als JSON im Attribut `data-entities` stehen. Manche Gemeinden pflegen dort Einzeltermine
  (z.B. Uetikon am See, Dübendorf), andere nur Regeltexte oder einen Link aufs PDF.
  `csv/duebendorf/duebendorf.py` liest dieses Format bereits.
  Viele Gemeinden haben zusätzlich eine Tabelle `regulaeresammlungen` mit Regeltexten pro Abfallart
  (Spalte `wiewannwo`, z.B. «Jeden Mittwoch ab 07.00 Uhr»). Sie eignet sich als Grundlage für eine Regel-Config.
  Die Sammelstellen stehen unter `/abfallorte` (Tabelle `icmsTable-abfallstandortList`, Abfallarten auf der
  Detailseite `/_rte/abfallstandort/<id>`), Details zu einem Termin (z.B. Ort der Sonderabfallsammlung) unter `/_rte/anlass/<id>`.
  Die Tabelle `regulaeresammlungen` hat die ID `regulaeresammlungen` (ohne Präfix `icmsTable-`); die vollständigen Regeltexte,
  oft mit Einzeldaten des laufenden Jahres, stehen auf den Detailseiten `/_rte/regelmaessigeranlass/<id>` (z.B. Dättlikon, Zell).
- **GOViS**: URLs der Form `…/dienstleistungen-a-z.html/<id>/service/<id>` und `/public/upload/assets/`.
  Einzelne Gemeinden legen dort ein ICS ab (z.B. Stäfa, Volketswil mit einer Datei pro Abfuhrkreis).
  Abfuhren, die als Ereignis im Gemeinde-Kalender stehen, lassen sich als iCalendar exportieren
  (`/route/core-iCalendar-generate/entityid/<id>/entitytypeid/320`, mit RRULE und EXDATE), z.B. Hüttikon.
  Einige GOViS-Websites im Bezirk Winterthur (Altikon, Dinhard, Elgg, Hagenbuch, Turbenthal) antworten auf curl mit 403
  (Sperre durch die Website selbst, nicht durch den Proxy) und lassen sich deshalb nicht automatisch auswerten.
- **eventfrog.ch**: Veranstaltungsplattform, über die Bülach seine Entsorgungskalender als ICS publiziert
  (`https://eventfrog.ch/stream/de/eventgroup/<id>.ics`, eine Eventgruppe pro Gebiet).
- **entsorglos.swiss**: Die Gemeinden im Bezirk Horgen und Unterengstringen binden ihren Kalender als Widget ein
  (`https://<gemeinde>.entsorglos.swiss/widget.js`); das ICS liegt unter `https://<gemeinde>.entsorglos.swiss/calendar.ics`.
- **anthrazit-App** (`m.<gemeinde>.ch`): Schlieren publiziert seine Sammeltage in der Gemeinde-App. Der Baum lässt sich
  über `index.php?apid=<id>` durchlaufen, jedes Blatt hat ein ICS unter `/appl/ical.php?apid=<id>`
  (beim Auswerten nur die `VEVENT`-Blöcke lesen, die `VTIMEZONE` enthält ebenfalls `DTSTART`).
- **ZAM** (Zweckverband Abfallentsorgung March, Kanton Schwyz): `https://z-a-m.ch/<ortschaft>/` zeigt pro Ortschaft
  (Altendorf, Galgenen, Lachen, Siebnen, Tuggen, Wangen usw.) nur die nächsten Sondersammlungen als HTML, ohne ICS oder API.
  Nützlich sind die dort verlinkten Merkblätter pro Gemeinde (`/media/<jahr>/<monat>/<ortschaft>-…-<jahr>.pdf`),
  die oft früher online sind als auf der Gemeinde-Website. Kehricht folgt einer Wochenregel (Galgenen: `config/regions/galgenen.yml`).
- **Google Calendar**: Wollerau publiziert pro Abfallart einen öffentlichen Google-Kalender. Die Links «In Google Kalender abonnieren»
  (`https://calendar.google.com/calendar/u/0?cid=<base64>`) enthalten die Kalender-ID base64-kodiert, das ICS liegt unter
  `https://calendar.google.com/calendar/ical/<Kalender-ID>/public/basic.ics` (mit RRULE, EXDATE und RECURRENCE-ID).
- **KEWY** (Zweckverband Kehrichtorganisation Wyland, `kewy.ch`, WordPress): sammelt Kehricht und Sperrgut für
  18 der 20 Gemeinden im Bezirk Andelfingen (alle ausser Feuerthalen und Flurlingen). Der Tourenplan
  (`/wp-content/uploads/Tourenplan-Kehrichtabfuhr.pdf`) legt einen Wochentag pro Gemeinde bzw. Ortsteil fest
  (z.B. Andelfingen Di, Humlikon Mo, Adlikon Mi), die Feiertagsverschiebungen stehen jährlich in
  `/wp-content/uploads/Verschiebung-<jahr>.pdf`. Damit ist Kehricht für jede KEWY-Gemeinde als Regel-Config abbildbar,
  die übrigen Abfallarten (Grüngut, Papier, Häckseldienst) organisiert jede Gemeinde selbst.
- **DILECA** (Dienstleistungscenter Amt, `dileca.ch`): Abfallamt der 14 Gemeinden im Bezirk Affoltern.
  Unter `https://www.dileca.ch/uploads_abfallkalender/<Gemeinde> - <Jahr>.pdf` liegt pro Gemeinde ein Jahreskalender
  (Raster mit einer Zeile pro Tag, sechs Monate pro Spalte; die 2026er-PDFs erschienen am 10.12.2025).
  Die Abfallarten sind Symbole (Bilder), unterscheidbar an der Grösse: Kehricht 6.4×8.8, Grüngut ca. 11×11,
  Christbaum 11.4×12.2, Sammelstelle offen 10.5×10.5; Papier/Karton steht als Text «P+K», Sonderabfall als «s».
  Ein gemeinsamer Parser (z.B. mit pdfplumber) könnte damit alle Gemeinden des Bezirks abdecken.
  Einzelne Gemeinden publizieren eigene Layouts (Stallikon: Textliste pro Monat).
- **WordPress-Entsorgungskalender** (Gossau ZH, Fischenthal): Die Kategorie `/evt-kategorie/entsorgungskalender/` liefert
  direkt ein ICS (`text/calendar`, `PRODID:GEMEINDE-GOSSAU:TERMINE-Entsorgungskalender`, wöchentliche Abfuhren als RRULE).
  Der Feed enthält nur kommende Termine. `csv/gossau-zh/gossau-zh.py` liest dieses Format bereits.
- **REAL** (Recycling Entsorgung Abwasser Luzern, 22 Gemeinden): Der Abfallkalender auf `real-luzern.ch/abfall/abfallkalender/`
  liefert ein ICS pro Tour und Jahr (`?abfk_calendar_download=1&calendar[tourId]=…`). Grössere Gemeinden wählen die Tour
  über die Strasse (`?gemid=<id>&strid=<id>`), siehe `csv/real/real.py`. Die Sammelstellen stehen auf recycling-map.ch.
- **ZEBA-Sammelkalender** (Kanton Zug, alle 11 Gemeinden): `www.zeba.sammelkalender.ch` (auf zebazug.ch als IFrame) hat eine
  JSON-API: Gemeinden, Sammelgebiete, Adressen -> Sammelgebiet, Termine pro Sammelgebiet und Jahr. Adressen mit Unterflurcontainer
  haben keine Kehricht-Strassensammlung (`ausnahmeMeldung_desktop.php` pro Adresse), siehe `csv/zeba/zeba.py`.
  Die Plattform `sammelkalender.ch` gibt es evtl. auch für andere Verbände (Subdomain pro Kunde).
- **KVA Thurgau** (Verband KVA Thurgau, `kvatg.ch`, TYPO3): publiziert unter `/fuer-private/entsorgungsplaene/`
  den Entsorgungsplan für 70 Verbandsgemeinden (66 im Thurgau, dazu Buch, Hemishofen, Ramsen und Stein am Rhein SH):
  `/fileadmin/user_upload/Entsorgung/Entsorgungsplane_<jahr>/<Gemeinde>_EP_<jahr>_KVA_Web.pdf`
  (Umlaute als ae/oe/ue, Bindestrich teils als `_`, z.B. `Pfyn_Dettighofen`; die 2027er-PDFs waren Anfang Dezember 2026 online).
  Alle PDFs haben dasselbe InDesign-Layout auf einer Seite: Kehricht als Wochentag («Abfuhrtag <Gemeinde>: Dienstag»,
  bei rund 50 Gemeinden per Text auslesbar), Papier, Karton und Grüngut als Tabellen mit einer Spalte pro Monat
  (mehrere Zeilen bei Gebieten/Zonen, z.B. Weinfelden Grünabfuhr Nord/Süd, Frauenfeld und Kreuzlingen mit Zonenplänen).
  Ein gemeinsamer Parser (pdfplumber, Monat über die x-Position) könnte den ganzen Verband abdecken.
  Die Feiertagsverschiebungen für Kehricht stehen nicht im Plan, sondern in separaten PDFs pro Feiertag
  (`/fileadmin/user_upload/www.kvatg.ch/PDF_s_KVA/Ausfallregelung_Feiertage/`, nach Sammeltour und Gemeinde).
  Nicht dabei sind die Gemeinden im Bezirk Münchwilen (Aadorf, Sirnach, Wängi usw.) sowie Horn.
- **ZAB Bazenheid** (Zweckverband Abfallverwertung Bazenheid, `zab.ch`): Kehricht im Bezirk Münchwilen, in Wuppenau (TG) und in den
  Bezirken Wil und Toggenburg (SG, ohne Wildhaus-Alt St. Johann).
  Alle Agenden 2027 sind zentral auf https://zab.ch/sammelstellen/ verlinkt (`/wp-content/uploads/<jahr>/12/<gemeinde>2027_1page.pdf`, Umlaute im
  Dateinamen kaputt: Links von der Seite übernehmen). Dazu gibt es die App ZAB von moapp, und jede Gemeinde publiziert eine «Abfall-Agenda» (PDF) im gleichen Layout:
  Zeile «Kehricht (nur Sperrgut, Gewerbecontainer)» mit Wochentag und Feiertagsregeln, Tabelle «Sammlungen» mit einer Spalte pro Monat,
  auf der letzten Seite die Sammelstellen pro Material. Hauskehricht nur noch in Unterflurbehältern (UFB), die wöchentliche Tour
  ist deshalb `bulky_goods`. Text per pdfplumber lesbar, die Monatsspalten aber nur über die x-Position (leere Zellen).
  Integriert (Stand 2026-12-26, Regel-Configs): Aadorf, Bettwiesen, Bichelsee-Balterswil, Braunau, Eschlikon, Fischingen, Münchwilen, Rickenbach, Sirnach, Tobel-Tägerschen, Wängi, Wilen, Wuppenau.
  Kanton SG (Stand 2026-12-24, Regel-Configs): Bütschwil-Ganterschwil, Degersheim, Ebnat-Kappel, Jonschwil, Kirchberg, Lichtensteig, Lütisburg,
  Mosnang, Neckertal, Nesslau, Niederbüren, Niederhelfenschwil, Oberbüren, Oberuzwil, Wattwil und Zuzwil.
  Der Textlayer einzelner Zeilen kann versetzt sein (Papier in Oberbüren): immer mit der gerenderten Seite abgleichen.
- **MEMODéchets** (Fondation Arc Jurassien Déchets, UDITIS, `www.memodechets.ch`): Abfall-App von 251 Einträgen (Gemeinden,
  teils Zonen oder Jahrgänge) in JU, FR, NE, im Berner Jura und in einzelnen Gemeinden von VD und VS (Liste `/FR/Cities.json`).
  JSON ohne Schlüssel: Strassen -> Zone (`/Main/Streets?lang=FR&commune=<Gemeinde>`), Tournée-ID pro Zone im Logo der Zonenseite
  (`/Main/Logo/<id>`), Termine als FullCalendar-Events (`/Main/Tournees/<id>?start=…&end=…`, `TypeDechetId`, 0 = Feiertag).
  Skript `csv/memodechets/memodechets.py` (La Chaux-de-Fonds), weitere Gemeinden brauchen nur einen Eintrag.
  Prüfung aller Einträge am 2026-12-20 (Notiz pro Gemeinde in `gemeinden.csv`): 132 Gemeinden mit Terminen 2027, 84 ohne
  (nur Feiertage, z.B. Bulle, Estavayer, Neuchâtel). Viele Typen sind nicht abbildbar (Déchèterie, Conteneur 800 litres, Molok,
  Plastiques agricoles); Kehricht heisst je nach Sackgebühr «Ordures ménagères sacs <Verband>» (eigene `TypeDechetId`).
- **Contao**: Hochfelden legt ICS-Dateien pro Jahr und Abfallart unter `/files/content/…` ab.
- **Weblication**: Rickenbach ZH hat einen Abfallkalender unter `/de/abfallwirtschaft/abfallkalender/` mit Einzeldaten
  aller Abfallarten (Filter `?abfall_id=`); jeder Termin hat ein ICS unter `ical.php?i=<id>`, mehrere lassen sich mit
  `ical.php?i[]=<id>&i[]=<id>…` zusammen abrufen (die Liste der IDs steht in einem Sammel-Link auf der Seite).
- **Google Kalender**: Die Gemeindewerke Pfäffikon (gwpzh.ch) publizieren öffentliche Google-Kalender pro Abfallart
  und Sammelkreis; das ICS liegt unter `https://calendar.google.com/calendar/ical/<id>%40group.calendar.google.com/public/basic.ics`
  (die IDs stehen in den Links `calendar/u/0/embed?src=<id>@group.calendar.google.com` auf der Seite `/kalender`).
- **TYPO3**: Schwerzenbach legt ICS-Dateien pro Jahr (gesamt und pro Abfallart) unter
  `/fileadmin/user_upload/Abfall_und_Entsorgung/digitaler_Abfallkalender_<jahr>/` ab.

## Kanton Basel-Landschaft (Stand 2026-12-10)

**Nachtrag 2026-12-10 (direkte Abrufe von einem lokalen Rechner, ohne Netzwerkfreigabe der Cloud):**

- Die meisten Gemeindeseiten sind direkt erreichbar, auch viele unten als «ohne Quelle» geführte (u.a. Pratteln, Muttenz,
  Münchenstein, Birsfelden, Bubendorf, Sissach). Viele nutzen i-web, nicht nur Liestal.
- Termine 2027 stehen in der i-web-Tabelle `/abfalldaten` von Aesch, Muttenz, Oberwil und Pfeffingen.
  Alle vier sind integriert.
- `baselland.ch` lässt sich in einem normalen Browser (Claude in Chrome) öffnen (getestet mit Arisdorf).
- 403 bei Ramlinsburg, Maisprach, Eptingen; Zertifikatsfehler unter `www.<name>.ch` u.a. bei Arisdorf, Augst, Giebenach,
  Hersberg, Nenzlingen, Wahlen (vermutlich kantonal gehostet, ungeprüft).

**Nachtrag 2026-12-30 (Abrufe aus der Cloud, Kalender 2027):**

- **AGSE** hat pro Gemeinde eine Seite mit dem Kalender 2027 als PDF (`https://www.agse.ch/de/gemeinde/<name>.php`, gleiches Layout mit
  Jahresraster): 14 Gemeinden in BL und Nuglar-St. Pantaleon (SO).
- **OBAV** verlinkt die Kalender aller 12 Mitglieder unter `https://www.obav.ch/index.php/verbands-gebiet/mitgliedsgemeinden`, dort zum Teil noch 2026;
  die Gemeindeseiten sind teilweise aktueller.
- Die Server von 20 Gemeinden (u.a. Allschwil, Reinach, Binningen, Therwil, Laufen) lassen die TLS-Verbindung aus der Cloud auslaufen:
  von einem lokalen Rechner prüfen.

Die folgenden Befunde sind vom 2026-12-09.

Recherche per Websuche (PDFs nicht geöffnet); alle 86 Gemeinden stehen in `gemeinden.csv`.

- **Kein gemeinsames Portal, keine ICS-Quelle:** Die Abfuhrdaten stehen pro Gemeinde, fast immer als PDF.
  Einzige i-web-Gemeinde ist Liestal (`/abfalldaten`, `/abfallorte`), dort aber nur Regeltexte, der Kalender ist ein PDF.
- **Kalender 2027** ist am 2026-12-09 für keine Gemeinde publiziert. Die Funde sind 2026 oder älter.
  Erneut prüfen, sobald die Kalender erscheinen (Januar 2027), dann Worker starten.
- **Gemeinsame Kalender/Entsorger** (PDF, Gemeinden mit eigenen Seiten pro Gemeinde):
  - **OBAV** (Oberbaselbieter Abfallverband, Zweckverband, obav.ch): Gemeinschaftskalender auf
    `rickenbach-bl.ch/images/OBAV/Abfallkalender_2026.pdf` (u.a. Böckten, Gelterkinden, Ormalingen, Rünenberg, Wenslingen,
    Zeglingen, Tecknau). Seit Ende 2025 neuer Sammler (Ausschreibung), Name unbekannt.
  - **GAF** (abfall-gaf.ch): Buus, Wintersingen, Arisdorf, Augst, evtl. Maisprach; GAF-App.
  - **AGSE** (Autogesellschaft Sissach-Eptingen, agse.ch): Bezirk Waldenburg (Niederdorf, Eptingen, Diegten, Bennwil, Titterten,
    Waldenburg) und Wittinsburg; Kalender pro Gemeinde im selben Layout.
  - **KELSAG** (Liesberg): Entsorger im Laufental.
- **`baselland.ch`** hostet rund 15 Gemeinden (`/politik-und-behorden/gemeinden/<name>`, Dateien über `bl-api.webcloud7.ch`).
  Die Seite antwortet automatisierten Abrufen mit 403, der Zugriff wird nicht umgangen.
- **Plattformen** (aus URL-Mustern abgeleitet, unsicher): Weblication (`/wAssets`: Allschwil, Bottmingen, Therwil, Gelterkinden),
  GOViS (`/public/upload/assets`: Laufen, Binningen, Schönenbuch, Ziefen, Biel-Benken), Drupal (`/sites/default/files`: Buus,
  Ormalingen, Rothenfluh, Niederdorf, Bennwil, Diegten), WordPress (Rümlingen, Langenbruck).
- **Möglicher Ansatzpunkt:** Arlesheim und Reinach nutzen dasselbe Weblication-Muster wie Rickenbach ZH
  (`/de/abfallwirtschaft/abfallkalender/`, siehe oben), dort gibt es ICS pro Termin. Für Arlesheim/Reinach ungeprüft.
- **Ohne Quelle** (Domain/Kalender nicht gefunden): u.a. Pratteln, Muttenz, Münchenstein, Birsfelden, Oberwil, Pfeffingen,
  Bubendorf, Sissach und die meisten Laufentaler Gemeinden; gezielte Suche bzw. Direktprüfung nötig.
- Freigegebene Hosts in der Cloud-Umgebung (Auswahl): `baselland.ch`, `liestal.ch`, `reinach-bl.ch`, `allschwil.ch`, `www.binningen.ch`,
  `www.therwil.ch`, `www.bottmingen.ch`, `www.ruemlingen.ch`; für weitere Gemeinden zuerst die Domain belegen und freigeben lassen.

## Kanton Bern: Nachtrag 2026-12-31

- 54 Gemeinden ab 2000 Einwohnern geprüft (Adressen aus Wikipedia). 12 publizieren 2027 strukturierte oder als PDF lesbare Termine,
  bei 15 war kein Kalender 2027 zu finden, 27 Websites waren aus der Cloud-Umgebung nicht erreichbar (Verbindungsabbruch). Notizen pro Gemeinde in `gemeinden.csv`.
- **Schwendimann AG** (`schwendimann.ch/entsorgung-<gemeinde>/`): führt zusätzlich Deisswil und Wiggiswil mit Terminen 2027,
  Diessbach und Wichtrach stehen dort noch ohne Termine.
- **Koppigen** (`www.koppigen.ch/abfalldaten`): die Tabelle gilt auch für Willadingen, Alchenstorf ist als Kreis angelegt, aber ohne Termine 2027.
- **Haldimann AG** (`abfuhrplan.haldimannag.ch`): das Formular antwortete am 31.12.2026 mit Fehler 500, weitere Berner Gemeinden sind dort ungeprüft.
- Die rund 160 offenen Gemeinden unter 2000 Einwohnern sind noch nicht geprüft (Ausnahme: die oben genannten).
