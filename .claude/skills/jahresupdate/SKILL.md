---
name: jahresupdate
description: Jährliche Aktualisierung der OpenERZ-Abfuhrdaten aller Gemeinden auf das neue Jahr (Configs, Download-Skripte, Cache, Workflows). Verwenden bei "Daten fürs neue Jahr", "Jahreswechsel", "Gemeinde X aktualisieren", "Daten 2027 einspielen" oder wenn Regionen-Configs veraltete start_date/end_date haben.
---

# Jahresupdate OpenERZ

Ziel: Für jede Region in `config/regions/*.yml` liegen Kalenderdaten für das Zieljahr vor,
der Status ist `done` und die Daten liegen eingefroren in `cache/`.
Zieljahr = nächstes Jahr, ausser der User sagt etwas anderes.

## Wie die Daten fliessen (wichtig zum Verständnis)

- `generate_csvs.sh` führt pro Region `csv/<region>/<region>.py` aus (falls vorhanden) und danach
  `generate_from_config.py --status=done` für jede Config. Configs mit `status: in-progress` werden übersprungen.
- Skript-Regionen prüfen zuerst `cache:` in der Config. Ist ein Cache-Eintrag gesetzt **und** `status: done`,
  wird nur `cache/<datei>.csv` kopiert und **nichts heruntergeladen**. Bei `status: in-progress` lädt das Skript neu. Der Cache ist eingefroren, damit sich die
  Daten nicht ändern, wenn die Quelle verschwindet oder Unsinn liefert.
- `cache/` ist Teil des Repos. Jede Änderung an `cache/` oder `config/regions/` auf `main` löst den Workflow
  "Deploy to fly.io" aus: CSVs generieren → Parquet exportieren → Deploy. Datenupdates laufen also über Commits/PRs.
- Der Workflow "Check for new data" (`refresh_data.yml`, 2. und 16. jedes Monats) lädt alle Skript-Regionen mit
  `OPENERZ_REFRESH=1` neu, übernimmt geänderte Daten nach `cache/` (`compare_data.py --apply`: Termine vor heute
  bleiben aus dem Cache, ab heute kommen sie aus der Quelle, alles begrenzt auf `start_date`/`end_date` der Config;
  Termine nach `end_date` werden nur im Bericht gemeldet) und erstellt bzw.
  aktualisiert den PR "Neue Abfuhrdaten verfügbar" (Branch `data-update`). Für Skript-Regionen, deren Quelle
  bereits stimmt, reicht es also, diesen PR zu prüfen und zu mergen (bzw. den Workflow manuell zu starten).
- `zimmerberg.py` erzeugt die CSVs für adliswil, horgen, kilchberg, langnau, oberrieden, richterswil,
  rueschlikon, thalwil, waedenswil und unterengstringen (Quelle `https://<gemeinde>.entsorglos.swiss/calendar.ics`).
- `real.py` erzeugt die CSVs der 21 REAL-Regionen (Kanton Luzern, Quelle REAL-Abfallkalender, ICS pro Tour und Jahr).
  Neue Jahre erscheinen automatisch im Jahres-Dropdown von real-luzern.ch; der Refresh-Workflow erkennt sie.
- `zeba.py` erzeugt die CSVs der 11 Zuger Gemeinden (Quelle ZEBA-Sammelkalender, JSON-API). Das Folgejahr wird
  ab Mitte November freigeschaltet (`input.php`); der Refresh-Workflow erkennt es.

## Regionstypen

| Typ | Regionen | Quelle |
|---|---|---|
| Open Data CSV | zurich, basel, stgallen | Jahres-URL (Zürich: Jahr aus `start_date`/`end_date` der Config) bzw. Gesamt-Datensatz |
| Regel-Config aus PDF des KVV Nidwalden | beckenried, buochs, dallenwil, emmetten, ennetbuergen, ennetmoos, hergiswil, oberdorf-nw, stans, stansstad, wolfenschiessen | Pro Jahr und Gemeinde `suibr.ch/wp-content/uploads/suibr-sammeldaten-<jahr>-<gemeinde>.pdf` (`oberdorf` ohne `-nw`); Stationen von `suibr.ch/abfall/sammelstellen/` |
| ICS-Skript | gossau-sg (ZAB-App anthrazit, apid 3414158, ICS nur ab heute, 429 möglich), burgdorf (HTML-Liste Weblication, nur ab heute, merge_with_cache), montreux, vevey und la-tour-de-peilz (`csv/infotri/infotri.py`, HTML pro Monat/Sektor; end_date erweitern, OPENERZ_REFRESH=1; Stationen mit `infotri_stationen.py`), arth, gersau, ingenbohl, kuessnacht, lauerz, morschach, muotathal, rothenthurm, sattel, schwyz, steinen, steinerberg (`csv/zkri/zkri.py`, JSON-API ZKRI, Strassenzuordnung schwyz/ingenbohl/kuessnacht in `cache/<r>_areas.csv`, Mindestabstand 7 Tage), la-chaux-de-fonds, villars-sur-glane, marly, duedingen, mont-vully, le-locle, val-de-travers, milvignes, boudry, le-landeron, preverenges, avenches, moutier und 61 weitere MEMODéchets-Gemeinden (Gruppe 2, Keys in `memodechets.py`; bei porrentruy die Slugs `Secteur-A/B-<Jahr>` jährlich anpassen) (kein ICS: JSON von MEMODéchets, `csv/memodechets/memodechets.py`, Zonen aus der Strassenliste oder explizite `tours`; neues Jahr: `end_date` erweitern, `OPENERZ_REFRESH=1`, neue `TypeDechetId` prüfen, Seiten mit Jahr im Slug wie «Marly - 2026» ersetzen; Stationen mit `memodechets_stationen.py`), rapperswil-jona (kein ICS: i-web-Tabelle `/abfallsammlung`, Kreis pro Termin von der Detailseite, Cache `cache/rapperswil-jona_kreise.csv`; erster Lauf ~35 Min.), koeniz (anthrazit/citymobile, 55 ICS-Feeds pro Ortsteil und Abfallart, `apid` in `koeniz.py`, Feeds nur ab heute (Cache); neues Jahr: `end_date` erweitern und Refresh-PR prüfen, Kontrolle gegen das Abfallmerkblatt), thun (ein ICS pro Strasse, Links von der Publikation «ICS-Datei» auf thun.ch/abfall, Touren pro Abfallart, `cache: areas`; Strassenverzeichnis im Abfallkalender-PDF), biel (vier öffentliche Google-Kalender, Kreis 1-4, URLs fest in `biel.py`, Serien mit `UNTIL` Jahresende: prüfen, ob das neue Jahr drin ist), regensdorf (zwei ICS Nord/Süd in der Dienstleistung «Entsorgungskalender», `_doc`-IDs jährlich neu in `regensdorf.py`), buelach (eventfrog.ch, Ost/West), uster, duebendorf, gossau-zh, wetzikon, winterthur, zimmerberg (9 Gemeinden + unterengstringen), staefa, hochfelden, lostorf (ICS-Link von /abfallkalender), schlieren, volketswil, schwerzenbach, pfaeffikon, riehen (+ bettingen), wollerau | ICS-URLs im `source`-Dict des Skripts; können jährlich ändern (staefa, hochfelden, volketswil und schwerzenbach lesen die ICS-Links selbst von der Gemeindeseite, wollerau die Google-Kalender-Links, pfaeffikon die Google-Kalender-IDs von gwpzh.ch/kalender; bei wollerau stehen die Termine 2026 als Regeln in der Config, bei staefa die Termine 2027 (nur PDF, ICS im Skript per `ICS_UNTIL` bis 31.12.2026 begrenzt); riehen baut die URL pro Jahr und Zone aus `start_date`/`end_date`, Bettingen = Zone 2) |
| anthrazit-ICS pro Kategorie (A-Region) | andwil, appenzell, berg-sg, buehler, eggersriet, gais, gaiserwald, goldach, grub-ar, haeggenschwil, heiden, herisau, horn, hundwil, lutzenberg, moerschwil, muolen, rehetobel, rorschach, rorschacherberg, schoenengrund, schwellbrunn, speicher, stein-ar, teufen, thal, trogen, tuebach, untereggen, urnaesch, wald-ar, waldkirch, waldstatt, wittenbach, wolfhalden | `csv/a-region/a-region.py` lädt pro Gemeinde, Kategorie und Teilgebiet ein ICS von a-region.ch (`/appl/ical.php?apid=<id>`, Tabelle `municipalities` im Skript). Die Feeds enthalten nur Termine ab heute, ältere kommen aus dem Cache (`cache.merge_with_cache`). Neue Jahre: `end_date` der Configs erweitern, Refresh-PR prüfen; neue Kategorien/Teilgebiete (apid) stehen auf `a-region.ch/index.php?apid=13875680`. Stationen: `a-region_stationen.py` (recycling-map.ch, manuell) |
| i-web-Tabelle (+ Regeln) | illnau-effretikon (Karton/Papier/Sonderabfall aus `/abfalldaten`, Kehricht/Sperrgut Kreis 1 Mo, 2+4 Mi, 3 Do und Grüngut Kreise 1+4 Di, 2+3 Mo als Regeln aus dem Abfallkalender-PDF, `_doc`-ID jährlich neu), olten, haegendorf, starrkirch-wil (Kehricht Fr als Regel), uetikon, maennedorf, wallisellen, schoefflisdorf, oberengstringen, birmensdorf, urdorf, freienbach, lufingen, oberembrach, opfikon, henggart, wald-zh, hinwil, sursee, oberkirch (Kehricht Dorf/Haselwart als Regel), seuzach, elsau, neftenbach (Grüngut-Bringsammlung und Sonderabfall aus `/abfalldaten`, Kehricht/Sperrgut Fr als Regel mit Feiertagsersatz Sa; Papier/Karton-Sammeltouren von `/_rte/abfallart/10294` und `/10307`; Häckseln aus dem Recyclingkalender-PDF nachtragen, sobald publiziert), oberwil-bl, muttenz, pfeffingen, aesch-bl, bonstetten (Kehricht Mo als Regel aus dem Abfall-Kalender), zuchwil (Liste /abfallkalender, Kehricht/Sperrgut als Regel pro Gebiet, Feiertage ohne Ersatz; Entsorgungsblatt `<datum>-Zuchwil-Entsorgungsblatt<jj>-….pdf` unter /de/verwaltung/dokumente/ prüfen), samnaun (nur Altpapier; Kehrichtplan prüfen), duernten (kein Kalender 2027; Kehricht/Sperrgut Di als Regel aus dem Merkblatt Abfallgebühren, Grüngut und Feiertage mit dem Entsorgungskalender ergänzen), moenchaltorf (kein PDF; Kehricht/Sperrgut Mo, Grüngut Di Feb.–Nov. und Karton erster Freitag als Regeln, Grüngut Jan./Dez. mit dem Abfallkalender ergänzen) | Termine aus `/abfalldaten` bzw. `/sammeltage` (nur ab heute, ältere aus dem Cache via `cache.merge_with_cache`); bei uetikon, schoefflisdorf, lufingen, oberembrach und opfikon Wochenregeln (Kehricht, Sperrgut, Grüngut, Feiertage) in der Config jährlich gemäss Entsorgungskalender nachführen. Bei schoefflisdorf kommt Grüngut aus Tabelle (Winter) und Regel (Sommer): Die Regel-Daten dürfen die Tabellen-Daten nicht überschneiden. Bei wald-zh kommt Grüngut aus Regel (pro Kreis) und Tabelle (Christbaumabfuhr), `organic` steht deshalb in `source_types`; bei hinwil Kehricht/Sperrgut pro Gebiet als Regel, Ausfalltage ohne Ersatzdaten. Bei freienbach Kehricht/Sperrgut jeden Dienstag als Regel, Feiertage ausschliessen (Nachholtage kommen aus der Tabelle). Bei sursee liegt die Tabelle unter `/abfallsammlung`; Kehricht/Sperrgut nur Dezember 2026 als Regel (`source_types`), Gebiete Stadt/Aussentour mit dem Entsorgungskalender 2027 prüfen. Bei oberkirch Kehricht Dorf (Fr) und Haselwart (Do) samt Verschiebungen als Regeln aus dem Abfallentsorgungskalender-PDF (Online-Schalter 86113), Berggebiet aus der Tabelle (`source_types`); fehlt dort ein Aussentour-Termin des PDFs, als Einzeldatum in die Regel. Bei seuzach Kehricht/Sperrgut (Di) und Grünabfuhr (Mo, März–Nov.) als Regeln gemäss Recyclingkalender; Grünabfuhr-Einzeltermine (Winter, Wiederaufnahme, Ersatzdaten) aus der Tabelle (`source_types`), die Regel darf den Wiederaufnahme-Termin nicht doppeln. Bei elsau Kehricht/Sperrgut (Fr, Feiertage `next day`) als Regel, die Kehricht-Ersatzdaten der Tabelle ignoriert das Skript; Grüngut-Daten (Mi, ohne festes Muster) jährlich aus dem Abfallkalender-PDF übertragen |
| ICS pro Tour + Strassen (REAL) | real (adligenswil, buchrain, dierikon, dietwil, ebikon, emmen, gisikon, greppen, horw, inwil, kriens, luzern, malters, meggen, meierskappel, root, rothenburg, schwarzenberg, udligenswil, vitznau, weggis) | `real.py` lädt pro Tour und Jahr ein ICS von real-luzern.ch. In horw, inwil, kriens, luzern, malters und rothenburg ist die Strasse das Gebiet: Cache pro Tour (`cache: calendar`, `area` = Tour) plus Zuordnung Strasse -> Tour (`cache: areas`), daraus entsteht die CSV pro Strasse. Neue Jahre: nur `end_date` der Configs erweitern und den Refresh-PR prüfen (meldet auch geänderte Strassen) |
| anthrazit-Touren + Strassen | schaffhausen | `schaffhausen.py` liest Termine und Strassen von den HTML-Seiten der Touren (nicht aus dem ICS: dort fehlen die Ausfälle an Feiertagen). Die Seiten zeigen nur Termine ab heute, ältere kommen aus dem Cache. Cache pro Tour (`area` = z.B. `waste-6`) plus Zuordnung Strasse -> Touren (eine Tour pro Abfallart, `cache: areas`). Kartonsammlung Altstadt (jeden Donnerstag, an Feiertagen am Vortag) erzeugt das Skript selbst für die Strassen von Kehricht-Tour 6, Feiertage aus den Ausnahmen der Touren; prüfen, ob die Regel auf der App-Seite noch gilt. Neue Jahre: `end_date` erweitern und Refresh-PR prüfen |
| Weblication-Liste | rickenbach-zh | `rickenbach-zh.py` liest die Terminliste von `rickenbach-zh.ch/de/abfallwirtschaft/abfallkalender/` (nur ab heute, ältere aus dem Cache). Neue Jahre: `end_date` erweitern, sobald die Termine online sind, und mit dem Merkblatt Abfallwesen vergleichen (2027 fehlte die Häckseltour vom 3.7. auf der Website) |
| JSON-API + Strassen (ZEBA) | zeba (baar, cham, huenenberg, menzingen, neuheim, oberaegeri, risch, steinhausen, unteraegeri, walchwil, zug) | `zeba.py` lädt pro Sammelgebiet und Jahr die Termine von zeba.sammelkalender.ch und prüft pro Adresse (~17'000 Anfragen, ~1 h), ob ein Unterflurcontainer zugeordnet ist (dann kein Kehricht). Strasse = Gebiet, Cache pro Tour plus `cache: areas` wie bei REAL. Neue Jahre: nur `end_date` erweitern und den Refresh-PR prüfen |
| JSON-API + Sammelgebiete (ZAKU) | zaku (die 19 Urner Gemeinden) | `zaku.py` lädt pro Sammelgebiet und Jahr die Termine von zaku.sammelkalender.ch. Neue Jahre: nur `end_date` erweitern und den Refresh-PR prüfen; Karton Andermatt/Wassen, Papier Seelisberg und Urnerboden Nov/Dez 2027 nachprüfen |
| ICS pro Zone + Strassen (Bern) | bern | `bern.py` zählt alle Adressen per Präfix-Suche auf bernentsorgung.glue.ch auf (`searchAddress`, max. 20 Treffer, ~13'000 Anfragen, ~1 Min.) und lädt ein ICS pro Zone (RRULE/EXDATE). Strasse = Gebiet, Cache pro Zone plus `cache: areas` wie bei REAL; Strassen in mehreren Zonen nach Hausnummern aufgeteilt. Neue Jahre: `end_date` erweitern, Refresh-PR prüfen (meldet geänderte Strassen/Zonen), Feiertage ohne Ersatztermin mit dem Entsorgungskalender-PDF abgleichen |
| Regel-Config EZV Obwalden | alpnach, engelberg, giswil, kerns, lungern, sachseln, sarnen | PDF pro Gemeinde, `https://www.ezvow.ch/media/files/kehrichtabfuhr-<jahr>-<gemeinde>.pdf` (Dateiname prüfen, 2026 bei Alpnach `-zus`). Nur Kehricht: Wochentag pro Gebiet als Regel, Verschiebedaten (gelb) und Ausnahmen neu übertragen, Kalender reicht bis Ende Januar des Folgejahres |
| HTML-Kalender + PDF-Ergänzung (AVM) | albula-alvra, andeer, avers, berguen-filisur, bonaduz, cazis, domat-ems, domleschg, felsberg, ferrera, flerden, fuerstenau, lantsch-lenz, masein, muntogna-da-schons, rhaezuens, rheinwald, rongellen, rothenbrunnen, scharans, schmitten-gr, sils-im-domleschg, sufers, surses, tamins, thusis, trin, tschappina, urmein, zillis-reischen | `csv/avm/avm.py` liest abfall.avm-gr.ch. `avm_zusatz.yml` (fehlender Karton, Sonderabfall) jährlich von Hand aus den PDF-Plänen auf avm-gr.ch nachführen; `end_date` erweitern |
| PDF-Daten im Skript + Strassen (Chur) | chur | Termine pro Tour stehen fest in `csv/chur/chur.py` und müssen jährlich aus dem Abfuhrplan-PDF übertragen werden; Strasse -> Tour von chur.ch/abfallstrassenabschnitte (`cache: areas`) |
| Regel-Config Region Maloja | bever, bregaglia, celerina, la-punt-chamues-ch, madulain, pontresina, s-chanf, samedan, sils-im-engadin, silvaplana, st-moritz, zuoz | Sammelpläne (PDF) auf regio-maloja.ch laufen von Juni bis Mai: neue Pläne jeweils ab Juni übertragen |
| Regel-Config | aarau (Entsorgungskalender-PDF `_docn/<id>/WEB_WerkhofAarau_Entsorgungskalender<jj>_A4_8S_DE.pdf`, Monatsraster per pdfplumber lesen), baden (Entsorgungskalender-PDF `_doc`-ID jährlich neu, Verschiebungstabelle prüfen), wohlen-ag (Entsorgungsplan-PDF über wohlen.ch/abfall, `_doc`-ID jährlich neu), lyss (`lyss.ch/wAssets/docs/B-P/Entsorgungs-Kalender-<jahr>.pdf`), steffisburg (`3_11_Abfallkalender_<jahr>_8_Seiten_592x210mm-1.pdf` unter tiefbau_umwelt, Verschiebungen den Kreisen nach Wochentag zuordnen), wil-sg (3 PDFs der Abfall-Agenda auf stadtwil.ch/topics/abfall/abfall-agenda plus Strassenverzeichnis), nyon (calendrierdechet-PDF, Karton als Daten pro Sektor), onex (levee-des-dechets-<jahr>-PDF, Ausnahmetabellen), ostermundigen (Abfuhrplan-PDF, URL enthält «Gebuehrenanpassung-2027», jährlich neu suchen), liestal (Entsorgungskalender-PDF über `/verwaltungabfall`, `_doc`-ID jährlich neu; Kehricht Kreis 1 Fr / Kreis 2 Di, Grünabfuhr Mi, Papier/Karton/Häcksel als Einzeldaten), martigny (Seite «Moyens de collecte»: Zone bleue Mo/Do, rose Di/Fr, Papier/Karton Mi, Feiertagstabelle jährlich übernehmen), lancy (grafisches PDF `lancy_calendrier<jj>_web.pdf`, alle Monatsseiten lesen: blau Petit-Lancy, orange Grand-Lancy; Feiertagsverschiebungen unregelmässig), carouge (PDF «calendrier collecte déchets», Zonen rouge/jaune/verte, Feiertagstabelle), dietikon (Entsorgungskalender PDF `/entsorgungskalender`, i-web `/abfalldaten` nur Gegenprobe; Gebiete pro Abfallart, Auffahrt-Ersatz Zone 3 prüfen), vernier (Symbol-PDF «Calendrier des déchets», Zone villas ohne Mittwoch, Ersatztermine von Hand; Stationen mit `vernier_stationen.py`), bubikon (grafisches PDF über `/abfallkalender`, `_doc`-ID jährlich neu, Kreis 1 Di / Kreis 2 Mi, Papier/Karton mit Tabelle `/abfallsammlung` abgleichen), grueningen (grafisches PDF `public/upload/assets/<id>/Abfallkalender%20<jahr>.pdf`, Website sonst 403), rueti-zh (grafisches PDF `Abfallkalender_Ruti_<jahr>_web.pdf` unter `public/upload/assets/<id>/`, Symbole pro Tag, Kreis I/II, Ersatztermine prüfen, Website sonst 403; Bezirk Hinwil, alle nur 2027), geneve (Sektoren und Wochentage aus dem GIS der Stadt, seit 2015 stabil; jährlich nur das Feiertags-PDF `reports-levees-voirie-<jahr>-ville-geneve` auf geneve.ch lesen, Verschiebungen der Montags- und Donnerstags-Feiertage stehen explizit in der Config; Neujahrswoche aus dem PDF des Vorjahres), lausanne (Calendrier des déchets PDF auf lausanne.ch/calendrier-des-dechets, Jahresraster pro Zone als Bild prüfen; Abgleich mit dem App-API `ramassage.php?action=getCalendarFor`, das Feiertage erst spät nachträgt), egg (gescanntes A3-PDF, Datei liegt evtl. unter der URL des Vorjahres `/_docn/6437477/Abfallkalender_<jahr>.pdf`, Kehricht/Sperrgut Do, Grüngut Di, Auffahrt-Ersatz prüfen), faellanden (PDF über `/abfallkalender`, Papier durch Vereine, keine Gebiete), maur (PDF `public/upload/assets/<id>/Entsorgungskalender%20<jahr>.pdf`, Website sperrt mit 403; Bezirk Uster, alle nur 2027), fribourg (feste Wochentage, Feiertage ohne Ersatz; `calendrier_dechet_<jahr>.pdf` auf ville-fribourg.ch/dechets, Feiertagsliste in der Config prüfen, 2027 nur nach Regel ohne publizierten Kalender), bachs (grafisches PDF, Symbole), buchs-zh (i-web-Regeltexte `/abfalldaten` mit Einzeldaten, Grüngut Dezember prüfen), daenikon, dielsdorf (PDF `/abfallkalender`, Zone A/B), neerach, niederhasli (Broschüre + Agenda auf `/gebuehren`, Touren Nord/Süd), niederweningen (grafisches PDF, Farben), ruemlang (Ersatzabfuhren S. 6), schleinikon (Farbkalender über `/_rtr/dienst_15978`), stadel, weiach (Bezirk Dielsdorf, alle nur 2027), gunzgen (ICS), schoenenwerd, daeniken, kappel-so (PDF, Dateiname mit Version), dulliken, fulenbach, rickenbach-so (Einzeldaten der Website), bettlach (PDF `documents/<nr>.PDF`, Grün Nord/Süd), gerlafingen (PDF `Entsorgungskalender_<jahr>.pdf`, Monatsspalten), breitenbach (PDF, Metallsammlung prüfen), solothurn (gescanntes Entsorgungsblatt, News auf der Startseite verlinkt das PDF; Gebiete pro Abfallart: Kehr MO/DI/FR, Kar 1–4/E, Pap 1–4, Termine von Hand übertragen), bassersdorf, buch-am-irchel, dachsen, embrach, erlenbach (PDF `Abfallkalender_web_<jahr>.pdf`), herrliberg (PDF, farbiger Kalender), dietlikon (Webseite + PDF, Karton-/Papier-Verschiebungen prüfen), hoeri, kloten (Broschüre, Touren Nord/Süd), nuerensdorf, rorbas (PDF `<Jahr> Abfallkalender.pdf`, gescannt), feuerthalen, galgenen, glarus (PDF Recycling-Kalender, Config für 2026 und 2027; ab 2027 Grüngut-Wintertermine im Kalender), glarus-nord (PDF Recycling-Kalender, 8 Ortsteile, nur 2026), glarus-sued (PDF Abfuhrplan pro Gebiet, 16 Ortschaften, nur 2026), glattfelden, hombrechtikon, rifferswil, seon, stallikon, wangen-bruttisellen, wettingen, wettswil, wiesendangen, wil-zh, winkel (PDF, Karton/Papier/Häckseln/Sonderabfälle auch in der i-web-Tabelle `/abfalldaten`), zell, zollikon, landquart, maienfeld (Vorabversion, mit der Vollausgabe Frühjahr 2027 abgleichen), freienstein-teufen (PDF `public/upload/assets/1438/Abfallkalender%20.pdf` ohne Jahr, Website sonst 403; Ostern/Pfingsten, Grüngut-Winter und Karton im Januar jährlich prüfen; Hofabfuhren nicht erfasst), huentwangen (PDF `wp-content/uploads/<jahr-1>/12/Abfallkalender-<jahr>.pdf` plus Zusatzblatt, Seite /politik/aemter/abfallsammelstelle/), kuesnacht (PDF «Abfallkalender <jahr>» unter `/public/upload/assets/`, Website sperrt mit 403: Link vom User holen; Jahresübersicht mit Symbolen, per pdfplumber Zeichen + Position lesen), fehraltorf (grafisches PDF «Entsorgungsplan <jahr>» über `/abfalldaten`, `_doc`-ID jährlich neu; Kehricht/Sperrgut Di, Grüngut Mi, Jan./Feb. und Dez. zweiwöchentlich; Papier/Karton Vereinssamstage und Sonderabfallmobil als Einzeldaten), lindau (grafisches PDF «Abfallkalender <jahr>» über `/abfalldaten`, `_doc`-ID jährlich neu; Kehricht/Sperrgut Mi, Grüngut Do; Papier/Karton, Altmetall, Häckseldienst pro Ortsteil und Sonderabfall nur als Farben in der Kalendergrafik; Bezirk Pfäffikon, beide nur 2027), aesch-zh (grafisches PDF «Abfallkalender <jahr>» über `/dienstleistungen/78874`, `_doc`-ID jährlich neu; Kehricht/Sperrgut Do, Grüngut Mo, Symbole per Pixelprobe; Auffahrt-Ersatz und Winter-Grüngut prüfen), geroldswil (PDF `public/upload/assets/<id>/Entsorgungskalender_<jahr>.pdf`, Website sonst 403: Link vom User holen; Kehricht/Sperrgut Mo, Bio Do, Papier/Karton zusätzlich nur Fahrweid; Sonderabfallmobil separates PDF), oetwil-an-der-limmat (grafisches PDF «Entsorgungskalender_<jahr>» unter `oetwiladl.ch/public/upload/assets/<id>/`, Website 403/429; Kehricht/Sperrgut Mo, Bio Fr mit 14-Tage-Rhythmus Jan./Feb./Dez.), weiningen-zh (PDF «Entsorgungskalender <jahr> Dorf und Fahrweid» unter `/publikationen`, `_doc`-ID jährlich neu; Papier/Karton pro Gebiet Dorf/Fahrweid; Bezirk Dietikon, alle nur 2027), altikon (PDF `public/upload/assets/<id>/<jahr> Abfallkalender.pdf`, Seite `/verwaltung/abteilung/gemeindewerke/entsorgung/abfall.html/184`; Auffahrt-Ersatz Sa), daegerlen (grafisches PDF «Abfall- und Entsorgungsplan <jahr>» über `/abfall`, `_doc`-ID jährlich neu; Kehricht/Sperrgut Mo mit Ersatz Samstag davor, Grüngut alle 14 Tage Mi), dinhard (PDF «Übersicht der Sammel- und Häckseltouren <jahr>» unter `public/upload/assets/<id>/` plus Abfall-Leitfaden; Kehricht/Sperrgut Mo, Ersatz Ostermontag/Pfingstmontag angenommen am Folgetag: prüfen), ellikon-an-der-thur (PDF «Abfallkalender <jahr>» unter `ellikonanderthur.ch/public/upload/assets/<id>/`, nicht ellikon.ch; Kehricht Do, Auffahrt-Ersatz Sa), hagenbuch (PDF über `/verwaltung/dienstleistungen.html/218/service/369`; Kehricht/Sperrgut Do), pfungen (Entsorgungsplan-PDF, `_docn`-ID jährlich neu, i-web-Regeltexte `/abfallsammlung`; Kehricht/Sperrgut Di, Grüngut Mi 14-täglich), schlatt-zh (PDF `wp-content/uploads/<jahr-1>/12/Abfallkalender_<jahr>.pdf`; Kehricht alle 2 Wochen Mo), turbenthal (grafisches PDF `public/upload/assets/<id>/Entsorgungskalender%20<jahr>.pdf`; Kreis 1 jeden Freitag, Kreis 2/3 als Einzeldaten, Grüngut nur Dorf; Bezirk Winterthur, alle nur 2027; GOViS-Seiten nur mit Browser-User-Agentmeilen (grafisches PDF «Abfallkalender <jahr>» über die Publikationen von meilen.ch, Abfuhrtage nur als Farben markiert: Farben per Pixelprobe aus dem gerenderten PDF lesen; i-web-Tabelle `/abfall` nur laufendes Jahr), naters (PDF-Raster `naters.ch/wp-content/uploads/<jahr-1>/11/naters_abfallkalender<jahr>.pdf`, Symbole pro Tag; REVO), visperterminen (PDF «Abfallkalender <jahr>» auf heidadorf.ch, Storyblok-Link ändert sich; Grünabfuhr-Zeitraum prüfen; REVO), monthey (PDF `Calendrier_<jahr>_MontheyDechet.pdf` auf monthey.ch/dechets, nur Papier/Karton 1./3. Donnerstag, Feiertage im Kalender prüfen), saint-maurice (kein Kalender: Regeltext auf st-maurice.ch/fr/pratique/gestion-des-dechets-109/ prüfen, Config beginnt Ende Dezember wegen der Ersatztermine; Kanton Wallis, alle nur 2027; weitere REVO-Gemeinden: revo.ch/gemeinde/<name>), evionnaz, massongex, riddes, vernayaz, verossaz (Kehricht-Wochentag aus dem Regeltext der Gemeindeseite, Feiertagsregel dort; riddes: Megaphone-Seite nur mit JavaScript, Papierdaten (6× pro Jahr) jährlich nachtragen), collombey-muraz, saint-leonard, saxon, sierre (nur Papier/Karton nach Monatsregel, Kehricht in Moloks; saxon: Flyer «collecte papier-carton <jahr>» im Dezember, sierre: Guide gestion déchets, Christbäume Do nach 6.1.; alle Unterwallis, Regeln jährlich prüfen, bioggio, castel-san-pietro, coldrerio, manno, sorengo (Tessin: Calendario ecologico bzw. Informativa <jahr> als PDF der Gemeinde, Assolo-CMS-Links mit `?i=1`, Daten explizit im schedule; Feiertag Peter und Paul 29.6.), torricella-taverne (ICS pro Event aus WordPress/Modern Events Calendar: `/?method=ical&id=<id>`, IDs über `/wp-json/wp/v2/mec-events?search=rifiuti`), novazzano, stabio, val-mara, vezia (Tessin, Regeltext der Gemeindeseite; stabio: Feiertagsregeln aus dem Calendario ecologico, Kalender 2027 erst Ende Dezember), acquarossa, airolo, bedretto, biasca, blenio, dalpe, faido, giornico, personico, pollegio, quinto, riviera, serravalle (CNU Biasca e Valli: Sommer- und Winterplan auf cnu.ch/Raccolta-RSU-db0a4400, Sommerzeitraum aus dem CNU-Schreiben des Jahres, Fraktionen als areas; Papierplan «Carta <jahr>» nachtragen) | Abfallkalender (PDF/Website) der Gemeinde, manuell in YAML-Regeln übertragen (dachsen: Kehricht-Verschiebungen auch bei der KEWY, `kewy.ch/wp-content/uploads/Verschiebung-<jahr>.pdf`; zell: Gebiete für die Weiler Lettenberg/Obere Rüti und Garten/Schooren, Ersatz für Neujahr als festes Datum (Samstag, auch wenn es der Berchtoldstag ist)) |
| Regel-Config KVA Thurgau | 70 Gemeinden TG/SH (z.B. frauenfeld, kreuzlingen, weinfelden, arbon, stein-am-rhein; alle Configs mit Quelle `kvatg.ch`) | Entsorgungsplan pro Gemeinde, `https://www.kvatg.ch/fileadmin/user_upload/Entsorgung/Entsorgungsplane_<jahr>/<Gemeinde>_EP_<jahr>_KVA_Web.pdf` (Übersicht: kvatg.ch/fuer-private/entsorgungsplaene/). Kehricht-Wochentag pro Gebiet als Regel, Feiertage gemäss Vor- und Nachholregelung der KVA (kvatg.ch/fuer-private/entsorgung/kehrichtsammeldienst/) als Ersatzdaten; Papier, Karton, Grüngut, Häckseldienst als Daten. `grep -l kvatg.ch config/regions/*.yml` listet die Configs |
| Regel-Config ZAB Thurgau | bettwiesen, braunau, rickenbach-tg, sirnach, tobel-taegerschen, waengi, wilen-tg, wuppenau | Abfall-Agenda (PDF, gleiches Layout) auf der Gemeindeseite, URL pro Jahr neu suchen (GOViS `/public/upload/assets/<id>/Abfallagenda%20<jahr>.pdf`, i-web Publikation `/_doc/<id>`, Rickenbach `assets/resources/Dateien/Entsorgung/abfallagenda-<jahr>.pdf`). Wöchentliche Tour = `bulky_goods` (Hauskehricht in UFB), Feiertagsregeln in der Zeile «Kehricht»; Tabelle «Sammlungen» (Monatsspalten) als Daten. Aadorf, Eschlikon, Fischingen, Münchwilen gleiches Layout, sobald die Agenda des Jahres online ist |
| Regel-Config KEWY (Bezirk Andelfingen) | andelfingen, benken-zh, berg-am-irchel, dorf-zh, flaach, kleinandelfingen, laufen-uhwiesen, marthalen, rheinau, thalheim-an-der-thur, truttikon (nur Kehricht/Sperrgut); stammheim, truellikon, ossingen, volken (dazu Abfallarten der Gemeinde) | Kehricht: KEWY-Tourenplan `kewy.ch/wp-content/uploads/Tourenplan-Kehrichtabfuhr.pdf` und Feiertagsverschiebungen `Verschiebung-<jahr>.pdf`; übrige Abfallarten aus Merkblatt/Website der Gemeinde: stammheim und volken i-web-Regeltexte `/abfalldaten` (Daten jährlich neu), truellikon Abfallmerkblatt unter `/abfallkalender` (`_doc`-ID jährlich neu), ossingen `ossingen.ch/verwaltung/abfall` und Agenda (Ortsteile Dorf und Höfe Mo, Dachsenhausen Mi, Gisenhard Do); bei den reinen KEWY-Regionen Grüngut/Papier/Stationen ergänzen, sobald die Merkblätter erscheinen |

Beim Start immer `uv run status_config.py` bzw. `check_coverage.py` laufen lassen, um den aktuellen Stand zu sehen;
die Tabelle oben kann veraltet sein.

## Ablauf pro Region

Arbeite eine Region (bzw. Zimmerberg als Gruppe) nach der anderen ab und committe pro Region/Gruppe
(Commit-Stil: `Add new <region> data for <jahr>` / `Update <region> data`).

Fortschritt wird in einem GitHub-Issue "Update <jahr>" mit Checkliste verfolgt (2027: metaodi/openerz#209).
Zu Beginn das Issue lesen (`gh issue view <nr> --repo metaodi/openerz`). Gibt es noch keins, eine Checkliste
nach Regionstyp gruppiert vorschlagen und erst auf Wunsch des Users erstellen. Ist eine Region fertig,
die Checkbox abhaken (Body mit `gh issue edit --body-file` aktualisieren) und den Commit mit `refs #<nr>` referenzieren.
Neue Erkenntnisse (z.B. neue Quell-URL, Quelle noch nicht publiziert) als Notiz beim jeweiligen Punkt ergänzen.

### 1. Bestandsaufnahme
```bash
uv run status_config.py
uv run .claude/skills/jahresupdate/scripts/check_coverage.py --year <jahr>
```
Liegt das CSV unter `csv/` lokal noch nicht vor, ist das normal (die generierten CSV-Dateien sind gitignored, `cache/` nicht).
Falls `uv run` mit "missing `distutils`" scheitert (lokales venv auf Python 3.8): Skripte direkt mit
`.venv/bin/python3 <skript>` ausführen und den User darauf hinweisen.

### 2. Skript-Regionen (Open Data & ICS)

1. Config auf Bearbeitung stellen: `end_date` aufs Zieljahr, `status: in-progress`.
   **`start_date` bleibt auf dem 1.1. des laufenden Jahres** (z.B. Update im Dezember 2026: `2026-01-01` bis
   `2027-12-31`). Bei ICS-Skripten (`date_range()`) und Zürich (Jahres-CSVs) bestimmt der Zeitraum, welche Daten
   geladen werden – ein zu frühes Umstellen würde die restlichen Termine des laufenden Jahres verlieren.
   `start_date` rückt erst beim ersten Update im neuen Jahr nach.
   Der `cache:`-Block bleibt stehen (er wird bei `in-progress` ignoriert bzw. von zimmerberg.py für den Merge gebraucht).
   Der alte Stand ist in Git (`git show main:cache/<region>.csv`), man kann also jederzeit vergleichen.
2. Quelle prüfen:
   - Zürich: Das Jahr kommt aus `start_date`/`end_date` der Config (kein Code-Change nötig); prüfen ob alle URLs 200 liefern
     (`curl -sL -o /dev/null -w '%{http_code}'`). Datensatznamen ändern sich gelegentlich → auf
     data.stadt-zuerich.ch nach "entsorgungskalender" suchen.
   - Basel/St. Gallen: Datensatz enthält mehrere Jahre; prüfen, bis wann Daten vorhanden sind.
     St. Gallen publiziert oft nur halbjährlich → `end_date` entsprechend setzen.
   - ICS-Gemeinden: Die Gemeinden publizieren oft neue Dokument-IDs (`_doc/…`, `_rtr/publikation_…`, `apid=…`).
     Website der Gemeinde (Abfallkalender/Entsorgung) im Browser öffnen und neue ICS-Links pro Zone holen.
     Prüfen, dass das ICS tatsächlich Termine im Zieljahr enthält – nicht nur Ausläufer bis Januar/März.
3. Skript laufen lassen: `uv run csv/<region>/<region>.py` (Zimmerberg: `uv run csv/zimmerberg/zimmerberg.py`).
   Unbekannte Kategorien im ICS führen zu KeyErrors im `waste_type`-Mapping → Mapping ergänzen
   (gültige Typen in `config/waste_types.yml`) oder bewusst ignorieren (z.B. `other_categories` in zimmerberg.py).
4. Prüfen:
   ```bash
   uv run sort_csv.py -i csv/<region>/<region>.csv -o csv/<region>/<region>.csv -s "col_date, waste_type"
   uv run .claude/skills/jahresupdate/scripts/check_coverage.py --year <jahr> --detail <region>
   ```
   Plausibilität: Jede Zone/jeder Abfalltyp sollte über das ganze Jahr verteilt Termine haben,
   Anzahl ungefähr wie im Vorjahr (Vorjahreswerte stehen in `cache/<region>.csv`, falls vorhanden – vor dem
   Überschreiben vergleichen!). Stichprobe von 2–3 Daten gegen den offiziellen Kalender der Gemeinde.
   Zimmerberg/entsorglos: `calendar.ics` liefert nur ein **rollendes Fenster (heute bis heute + 1 Jahr)**;
   vergangene Abfuhren verschwinden aus dem Feed. `zimmerberg.py` übernimmt deshalb alle Termine vor heute
   aus `cache/<gemeinde>.csv` und ab heute den Feed – die lokale Cache-Datei muss also vorhanden sein.
   Wird vor dem 1. Januar aktualisiert, fehlen die letzten Dezembertage des Zieljahres → im Januar nochmals
   laufen lassen (macht auch der Workflow "Check for new data"). Ob die Termine offiziell sind: `CREATED` der Events im
   Zieljahr prüfen (frisch erfasst = publiziert) und dass an Feiertagen keine Abfuhren liegen.
5. Cache einfrieren:
   - `cp csv/<region>/<region>.csv cache/<region>.csv` (Stationen analog, falls im Cache).
   - Config: `status: done` (und `cache:`-Block ergänzen, falls die Region noch keinen hatte).
   - Config und Cache-Datei zusammen committen (`git diff --stat cache/` zeigt, was sich ändert).
     Nach dem Merge auf `main` werden die Daten automatisch deployt.
6. `uv run validate_config.py` und `npm test`.

### 2b. i-web-Tabellen-Regionen

Die Tabelle enthält nur Termine ab heute, das Skript übernimmt ältere Termine aus `cache/<region>.csv`
(`cache.merge_with_cache`). Die Region deshalb **nicht** auf `in-progress` stellen und den Cache nicht leeren.
Den neuen Stand mit `OPENERZ_REFRESH=1 uv run csv/<region>/<region>.py` laden und mit
`compare_data.write_cache('cache/<region>.csv', compare_data.load_csv(...))` übernehmen (oder den PR des
Workflows "Check for new data" nehmen). Danach `end_date` aufs Zieljahr setzen und die Wochenregeln der Config
(Feiertage, Ersatzdaten, Beginn/Ende des wöchentlichen Grünguts) gemäss neuem Entsorgungskalender nachführen.

### 3. Regel-Config-Regionen

1. Aktuellen Abfallkalender der Gemeinde für das Zieljahr finden (Gemeinde-Website, meist PDF).
   Ist er noch nicht publiziert: Region auf `in-progress` lassen und im Abschluss-Bericht vermerken.
2. Config analog zur bestehenden Struktur und `config/example.yml` neu schreiben:
   - `start_date`/`end_date` aufs Zieljahr. Ausnahme von der `start_date`-Regel oben: Die Regeln gelten für den
     ganzen Zeitraum, mit Regeln des Zieljahres würde ein `start_date` im laufenden Jahr falsche Termine erzeugen.
     Da das generierte CSV komplett ersetzt wird, fehlen danach die restlichen Termine des laufenden Jahres –
     Regel-Gemeinden deshalb erst kurz vor Neujahr (bzw. nach der letzten Abfuhr des Jahres) einspielen.
   - Wiederkehrende Abfuhren als Regel (`weekly every Tuesday`, `every 1st Wednesday of the month` …),
     einzelne Daten als `YYYY-MM-DD # Kommentar`.
   - `exclude:` mit `holidays` (alle Feiertage der Region, aus `config/holidays.yml` und `canton` bzw. `holidays`
     der Config – gilt für jedes Jahr, muss also nicht nachgeführt werden). Prüfen, dass laut Kalender wirklich
     an allen diesen Feiertagen nichts gesammelt wird; sonst `holidays` in der Config anpassen oder das Schlüsselwort
     nur bei einzelnen Sammlungen verwenden. Weitere Ausfalltage als Datum mit Kommentar ergänzen.
   - Ersatzdaten (verschobene Abfuhren) mit `holiday_replacement` der Sammlung beschreiben (z.B. `next day`,
     abweichende Feiertage per Name oder Datum, siehe `config/example.yml`). Prüfen, dass die erzeugten Ersatztermine
     des Zieljahres dem Kalender entsprechen: Feste Daten aus dem Vorjahr (Schlüssel = Datum) gelten nicht weiter,
     die Regel kann im neuen Jahr anders ausfallen. Einzelfälle als Datum im `schedule` oder mit Datum als Schlüssel.
3. Generieren und prüfen:
   ```bash
   uv run validate_config.py
   uv run generate_from_config.py -c config/regions/<region>.yml -o csv/<region>/<region>.csv --verbose
   uv run .claude/skills/jahresupdate/scripts/check_coverage.py --year <jahr> --detail <region>
   ```
   Alle Termine gegen das PDF abgleichen (bei wenigen Einzeldaten vollständig, bei Regeln Stichproben
   inkl. aller Feiertagswochen).
4. `status: done` setzen, wenn alles stimmt.

### 4. Abschluss

- Dokumentation nachführen, falls sich Gemeinden/Typen geändert haben (Metadaten `name`/`area_label`/`area_type`
  in der Region-Config, `TYPES` in `docs/assets/js/app.js`, `csv/README.md`, `test/test.api.js`). Für neue Gemeinden gilt die Checkliste in `CLAUDE.md`.
- Stationen: Jede Region sollte `csv/<region>/<region>_stationen.csv` haben (mit Ausnahme in `.gitignore`).
  Stimmen die Sammelstellen laut neuem Abfallkalender noch (neue/aufgehobene Standorte)?
  Fehlt die Datei, ergänzen (siehe `CLAUDE.md`).
- `CHANGELOG.md` ergänzen.
- News-Beitrag für die Webseite vorschlagen: Gibt es in `docs/news/` bereits einen Entwurf (`draft: true`)
  zum Jahresupdate, diesen ergänzen. Sonst eine Kopie von `docs/news/_vorlage.qmd` nach
  `docs/news/JJJJ-MM-TT-titel.qmd`, Kategorie `Neue Daten` (bzw. `Neue Gemeinde`), mit einer Tabelle der
  Gemeinden und dem neuen Enddatum (`end_date` der Configs). Mit `draft: true` anlegen, wenn die Daten erst
  nach dem Deploy live sind, und den User entscheiden lassen.
- Dem User eine Übersicht geben: welche Regionen `done`, welche noch offen (und warum). Der Merge auf `main`
  deployt die Daten (Workflow "Deploy to fly.io").
- Nicht selbst pushen, Workflows auslösen oder Releases erstellen, ausser der User verlangt es.

## Stolpersteine aus früheren Jahren

- Ein vergessenes `status: done` bzw. ein fehlender `cache:`-Eintrag führt dazu, dass die Region in der CI
  neu herunterlädt oder ganz fehlt; eine nicht nach `cache/` kopierte CSV dazu, dass still die alten Daten verwendet werden.
- Früher wurden Skripte mit `sys.exit(0)` am Anfang "abgeschaltet" – solche Zeilen entfernen.
- Neue Kategorien in Quell-Daten (z.B. `Metall` statt `Altmetall`, `Wertstoffsammelstelle (verlängert)`)
  brechen das Mapping.
- St. Gallen-/Basel-CSV: `quoting=csv.QUOTE_MINIMAL` und `encoding='utf-8-sig'` nötig.
- Winterthur/Wetzikon-Skripte enthalten pro Zone und Abfalltyp eine eigene URL – alle prüfen.
- Neue Regionen bekamen anfangs keine Stationen-CSV (2026: staefa, uetikon, wallisellen, hochfelden, glattfelden,
  wil-zh, schoefflisdorf nachgetragen) – beim Abschluss prüfen, dass jede Region eine hat.
