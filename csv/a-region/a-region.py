#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import time
import logging
from icalendar import Calendar
from openerzpy import download as dl
from openerzpy import csv_file
from openerzpy import cache
from openerzpy import parse_config


__location__ = os.path.realpath(
    os.path.join(
        os.getcwd(),
        os.path.dirname(__file__)
    )
)

# Logging
log = logging.getLogger(__name__)
log.setLevel(logging.DEBUG)

logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.captureWarnings(True)

# Die A-Region (Abfallregion St. Gallen-Rorschach-Appenzell, https://www.a-region.ch) betreibt den Abfallkalender
# ihrer Gemeinden in der anthrazit-App (wie Schlieren oder Schaffhausen). Jede Kategorie einer Gemeinde
# (bzw. jedes Teilgebiet einer Kategorie) hat ein ICS unter /appl/ical.php?apid=<id>.
# Die Feeds enthalten nur Termine ab heute, ältere Termine werden aus dem Cache übernommen.
#
# Die apid findet man über die Gemeindeliste (https://www.a-region.ch/index.php?apid=13875680).
# Kategorien ohne Termine (Sammelstellen, Christbäume, Textilien, ...) und Abfallarten, die OpenERZ nicht kennt
# (Elektrogeräte, Bauschutt, Styropor, ...), sind nicht aufgeführt. Steinach hat in der App noch keine Kategorien.
ICS_URL = 'https://www.a-region.ch/appl/ical.php?apid={apid}'

# Pause zwischen zwei Downloads, der Server drosselt bei vielen Anfragen (429)
PAUSE = 0.3

# region: zip und Feeds (apid, Gebiet, Abfallarten)
# Das Gebiet ist ein Text oder eine Liste von Texten (der Feed gilt dann für mehrere Gebiete),
# '' gilt für die ganze Gemeinde.
municipalities = {
    'herisau': {
        'zip': '9100',
        'feeds': [
            (11665907, 'Dienstag', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Kehrichtabfuhr Dienstag
            (16226708, 'Mittwoch', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Kehrichtabfuhr Mittwoch
            (1692245, 'Donnerstag', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Kehrichtabfuhr Donnerstag
            (3987600, 'Freitag', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Kehrichtabfuhr Freitag
            (5851213, ('Dienstag', 'Donnerstag', 'Freitag'), ('organic',)),  # Grüngut > Gebiet mit Kehrichtabfuhr Dienstag, Donnerstag, Freitag
            (1835455, 'Mittwoch', ('organic',)),  # Grüngut > Gebiet mit Kehrichtabfuhr am Mittwoch
            (11871930, ('Dienstag', 'Donnerstag'), ('paper', 'cardboard')),  # Papier, Karton > Gebiet mit Kehrichtabfuhr Dienstag und Donnerstag
            (11155069, 'Mittwoch', ('paper', 'cardboard')),  # Papier, Karton > Gebiet mit Kehrichtabfuhr am Mittwoch
            (1098922627, 'Freitag', ('paper', 'cardboard')),  # Papier, Karton > Gebiet mit Kehrichtabfuhr am Freitag
        ],
    },
    'hundwil': {
        'zip': '9064',
        'feeds': [
            (9350915, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (11088455, '', ('metal',)),  # Altmetall
            (13917882, '', ('special',)),  # Giftsammlung
            (15534204, 'Hundwil', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton (Sammlung in Hundwil)
            (12441359, 'Einzugsgebiet Post Urnäsch', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton (Einzugsgebiet Post Urnäsch)
        ],
    },
    'schoenengrund': {
        'zip': '9105',
        'feeds': [
            (8208857, '', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut
            (2643585, '', ('metal',)),  # Altmetall
            (8297167, '', ('organic',)),  # Gartenabfälle
            (370687, '', ('chipping_service',)),  # Häckseldienst
            (11965553, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'schwellbrunn': {
        'zip': '9103',
        'feeds': [
            (10366374, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (1377122257, '', ('metal',)),  # Eisen- und Metallwaren
            (1995361636, 'Gemeindegebiet', ('organic',)),  # Garten- und Bioabfälle > Garten- und Bioabfälle für Gemeindegebiet
            (1220145336, 'Tüfi', ('organic',)),  # Garten- und Bioabfälle > Garten- und Bioabfälle im Gebiet Tüfi
            (12840174, '', ('chipping_service',)),  # Häckseldienst
            (13772371, '', ('special',)),  # Sondermüll, Gift, Medikamente, Chemikalien
        ],
    },
    'stein-ar': {
        'zip': '9063',
        'feeds': [
            (15364143, 'Gemeindegebiet', ('waste', 'bulky_goods')),  # Hauskehricht und brennbares Sperrgut > Gemeindegebiet
            (4540552, 'Gebiet Bruggli', ('waste', 'bulky_goods')),  # Hauskehricht und brennbares Sperrgut > Gemeindegebiet mit zusätzlich Gebiet Bruggli
            (8200685, '', ('metal',)),  # Altmetall
            (132377, '', ('organic',)),  # Grünabfälle
            (11691786, '', ('chipping_service',)),  # Häckseln
            (15459105, '', ('special',)),  # Medikamente, Chemikalien, Gifte, Sonderabfälle
            (13688903, '', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton (Sammlung)
            (6127509, '', ('paper',)),  # Papier, Karton > Papier, Sammlung (Bringtag)
        ],
    },
    'urnaesch': {
        'zip': '9107',
        'feeds': [
            (7879580, 'Dorfgebiet', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Dorfgebiet
            (13019383, 'Dorfgebiet mit Nebenstrassen', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Dorfgebiet mit zusätzlichen Nebenstrassen
            (11707736, '', ('organic',)),  # Gartenabfälle (Tour)
            (8867869, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'waldstatt': {
        'zip': '9104',
        'feeds': [
            (1466571, '', ('waste', 'bulky_goods')),  # Hauskehricht, brennbares Sperrgut > Hauskehricht / Sperrgut
            (13993922, '', ('paper', 'cardboard')),  # Altpapier und Karton
            (5498014, '', ('special',)),  # Gifte, Chemikalien, Medikamente
            (2491711, '', ('chipping_service',)),  # Grünabfälle(nur für Grossmengen) Häckseldienstleistung
            (6547088, '', ('metal',)),  # Metallabfuhren
        ],
    },
    'buehler': {
        'zip': '9055',
        'feeds': [
            (27886, '', ('waste', 'bulky_goods')),  # Hauskehricht, brennbares Sperrgut > Gebiet: Gemeinde Bühler
            (7266025, '', ('paper', 'cardboard')),  # Altpapier, Karton, Bücher
        ],
    },
    'gais': {
        'zip': '9056',
        'feeds': [
            (15630567, 'Dorfrayon Gais', ('waste', 'bulky_goods')),  # Hauskehricht, brennbares Sperrgut > Kehricht: Dorfrayon Gais
            (13167812, 'Hofgut, Schwäbrig, Gäbris, Steinleuten', ('waste', 'bulky_goods')),  # Hauskehricht, brennbares Sperrgut > Kehricht: Hofgut-Schwäbrig-Gäbris-Steinleuten
            (8902781, 'Bernbrugg, Obergais', ('waste', 'bulky_goods')),  # Hauskehricht, brennbares Sperrgut > Kehricht: Bernbrugg-Obergais
            (16578330, '', ('chipping_service',)),  # Häckseldienst
        ],
    },
    'speicher': {
        'zip': '9042',
        'feeds': [
            (13231322, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (3533957, '', ('paper', 'cardboard')),  # Altpapier und Karton > Altpapier und Karton ganzes Gemeindegebiet
            (2863793, '', ('metal',)),  # Eisen-und Metallware
            (3277382, '', ('chipping_service',)),  # Häckseldienst
            (12376721, '', ('special',)),  # Sonderabfälle, Giftsammlung
        ],
    },
    'teufen': {
        'zip': '9053',
        'feeds': [
            (13604751, 'West', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Teilgebiet West
            (2096984, 'Ost', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Teilgebiet Ost
            (5311800, '', ('metal',)),  # Altmetall
            (14703889, '', ('organic',)),  # Grüngut-Sammlung
            (13717601, '', ('chipping_service',)),  # Häckseldienst
            (15280410, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'trogen': {
        'zip': '9043',
        'feeds': [
            (5509456, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (8654479, '', ('paper', 'cardboard')),  # Altpapier, Karton
            (2206205, '', ('metal',)),  # Eisen-und Metallwaren / Kühlschränke, Tiefkühltruhen
            (15456768, '', ('special',)),  # Gifte, Chemikalien, Medikamente, Sonderabfälle > Feuerwehrdepot (Giftsammelstelle)
            (8363821, '', ('organic',)),  # Grünabfuhr
            (8295464, '', ('chipping_service',)),  # Häckseldienst
        ],
    },
    'grub-ar': {
        'zip': '9035',
        'feeds': [
            (3174806, 'Grub AR', ('waste', 'bulky_goods')),  # Kehricht / Sperrgut > Gemeinde Grub AR
            (6147790, 'Unter- und Oberrechstein', ('waste', 'bulky_goods')),  # Kehricht / Sperrgut > Unter- und Oberrechstein
            (8484404, '', ('paper', 'cardboard')),  # Altpapier, Karton
            (11505490, '', ('metal',)),  # Eisen- und Metallwaren
            (1784653, '', ('special',)),  # Sonderabfälle, Giftsammlung
            (5189060, '', ('organic',)),  # Grünabfälle
            (15485952, '', ('chipping_service',)),  # Häckseldienst
        ],
    },
    'heiden': {
        'zip': '9410',
        'feeds': [
            (1134393455, 'Heiden', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Gemeinde Heiden
            (269185366, 'Schwendi', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Gebiet Schwendi
            (6207679, '', ('metal',)),  # Altmetall
            (3194109, '', ('organic',)),  # Grünabfälle
            (11736129, '', ('chipping_service',)),  # Häckselgut
            (11814022, '', ('paper', 'cardboard')),  # Altpapier, Karton
            (7416264, '', ('special',)),  # Sonderabfälle, Giftsammlung
        ],
    },
    'lutzenberg': {
        'zip': '9426',
        'feeds': [
            (16338388, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (8817754, '', ('metal',)),  # Altmetall
            (461711, '', ('organic',)),  # Grünabfälle
            (1098862, '', ('special',)),  # Medikamente, Chemikalien, Gifte
            (7032083, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'rehetobel': {
        'zip': '9038',
        'feeds': [
            (15111426, '', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Hauskehricht / Sperrgut
            (5355057, '', ('metal',)),  # Eisen- und Metallwaren
            (3419930, '', ('organic',)),  # Grüngut
            (11255487, '', ('special',)),  # Medikamente, Chemikalien, Gifte
            (3021687, '', ('paper', 'cardboard')),  # Papier und Karton
        ],
    },
    'wald-ar': {
        'zip': '9044',
        'feeds': [
            (10666466, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (5525278, '', ('paper', 'cardboard')),  # Altpapier, Karton
            (15001649, '', ('metal',)),  # Eisen- und Metallwaren
            (12234177, '', ('chipping_service',)),  # Häckseldienst
            (14678508, '', ('special',)),  # Medikamente, Chemikalien, Gifte
        ],
    },
    'wolfhalden': {
        'zip': '9427',
        'feeds': [
            (7660515, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (15530318, '', ('metal',)),  # Eisen und Metallwaren
            (7650039, '', ('organic',)),  # Gartenabfälle
            (12453572, '', ('special',)),  # Gifte, Chemikalien, Medikamente
            (6142687, '', ('chipping_service',)),  # Häckseldienst
            (469570, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'appenzell': {
        'zip': '9050',
        'feeds': [
            (398790047, ('Schlatt', 'Göbsi'), ('waste', 'bulky_goods')),  # Hauskehricht und brennbares Sperrgut > Hauskehricht: Schlatt/Göbsi
            (10636612, ('Appenzell Dorfgebiet nördlich', 'Haslen'), ('waste', 'bulky_goods')),  # Hauskehricht und brennbares Sperrgut > Hauskehricht: Appenzell Dorfgebiet nördlich, Haslen
            (5709888, ('Appenzell Dorfgebiet südlich', 'Gonten'), ('waste', 'bulky_goods')),  # Hauskehricht und brennbares Sperrgut > Hauskehricht: Appenzell Dorfgebiet südlich, Gonten
            (10035320, ('Kau', 'Brülisau', 'Steinegg', 'Eggerstanden'), ('waste', 'bulky_goods')),  # Hauskehricht und brennbares Sperrgut > Hauskehricht: Kau Brülisau Steinegg Eggerstanden
            (9918121, ('Sonnenhalb', 'Weissbad', 'Steinegg (spez.)', 'Meistersrüte'), ('waste', 'bulky_goods')),  # Hauskehricht und brennbares Sperrgut > Hauskehricht: Sonnenhalb Weissbad Steinegg (spez.) Meistersrüte
            (9574615, ('Appenzell Dorfgebiet nördlich', 'Appenzell Dorfgebiet südlich'), ('organic',)),  # Grünabfälle > Grünabfälle Appenzell
            (15877555, ('Schlatt', 'Göbsi', 'Haslen', 'Gonten', 'Kau', 'Brülisau', 'Steinegg', 'Steinegg (spez.)', 'Eggerstanden', 'Sonnenhalb', 'Weissbad', 'Meistersrüte', 'Schwende'), ('organic',)),  # Grünabfälle > Grünabfälle Aussenbezirke
            (5977400, 'Schwende', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Schwende
            (5904562, 'Brülisau', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Brülisau
            (3617590, ('Steinegg', 'Steinegg (spez.)'), ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Steinegg
            (3982719, 'Eggerstanden', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Eggerstanden
            (5121524, 'Haslen', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Haslen
            (8407567, 'Meistersrüte', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Meistersrüte
            (14296745, 'Gonten', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Gonten
        ],
    },
    'andwil': {
        'zip': '9204',
        'feeds': [
            (12731252, '', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut
            (7546514, '', ('metal',)),  # Altmetall
            (8515418, '', ('chipping_service',)),  # Häckseldienst
            (14804237, '', ('special',)),  # Medikamente, Chemikalien, Gifte
            (4815075, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'berg-sg': {
        'zip': '9305',
        'feeds': [
            (11572869, '', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut
            (9788167, '', ('organic',)),  # Grünabfälle
            (8356332, '', ('special',)),  # Medikamente, Chemikalien, Gifte, Styropor, Sagex
            (2743823, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'eggersriet': {
        'zip': '9034',
        'feeds': [
            (7493430, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (1714992, '', ('paper', 'cardboard')),  # Altpapier, Karton
            (16414236, '', ('metal',)),  # Eisen- und Metallwaren
            (14024263, '', ('special',)),  # Gift und Sondermüll
            (8830684, '', ('organic',)),  # Grünabfuhr
            (7002259, '', ('chipping_service',)),  # Häckseldienst
        ],
    },
    'gaiserwald': {
        'zip': '9030',
        'feeds': [
            (6190359, 'Abtwil-St.Josefen', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Abtwil-St.Josefen
            (16157379, 'Engelburg', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Engelburg
            (16288761, '', ('organic',)),  # Grünabfälle
            (9953555, '', ('chipping_service',)),  # Häckseldienst
            (16216957, 'Abtwil-St.Josefen', ('special',)),  # Medikamente, Chemikalien > Abtwil-St.Josefen
            (2116028, 'Engelburg', ('special',)),  # Medikamente, Chemikalien > Engelburg
            (16401116, 'Abtwil-St.Josefen', ('paper', 'cardboard')),  # Papier und Karton > Abtwil-St.Josefen
            (5317471, 'Engelburg', ('paper', 'cardboard')),  # Papier und Karton > Engelburg
        ],
    },
    'goldach': {
        'zip': '9403',
        'feeds': [
            (10342071, 'Goldach', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Gemeinde Goldach
            (12151342, 'Übriges Gemeindegebiet', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > übriges Gemeindegebiet
            (1843587, '', ('metal',)),  # Altmetall
            (12629097, '', ('organic',)),  # Grünabfälle
            (4431827, '', ('chipping_service',)),  # Häckseldienst
            (2710180, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'haeggenschwil': {
        'zip': '9312',
        'feeds': [
            (7244494, '', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut
            (11416888, '', ('metal',)),  # Altmetall
            (6538285, '', ('organic',)),  # Gartenabfälle
            (12477342, '', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton
            (10560370, '', ('special',)),  # Sonder- und Giftsammlung
        ],
    },
    'moerschwil': {
        'zip': '9402',
        'feeds': [
            (13782608, 'Mörschwil', ('waste', 'bulky_goods')),  # Kehricht, brennbares Sperrgut > Gemeinde Mörschwil
            (3911797, 'Unter- und Oberbüel, Gärtli, Cholengrueben', ('waste', 'bulky_goods')),  # Kehricht, brennbares Sperrgut > Gebiete Unter+Oberbüel, Gärtli, Cholengrueben
            (8675065, '', ('organic',)),  # Garten- und Grünabfälle
            (4342862, '', ('special',)),  # Medikamente, Chemikalien, Gifte
            (13714939, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'muolen': {
        'zip': '9313',
        'feeds': [
            (4446613, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (8147455, '', ('metal',)),  # Altmetall
            (2492320, '', ('organic',)),  # Grünabfälle
            (608172, '', ('chipping_service',)),  # Häckseldienst
            (12128421, '', ('special',)),  # Medikamente, Chemikalien, Gifte
            (6916154, '', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton (Sammlung)
            (2485578, '', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton (Bringtag)
        ],
    },
    'rorschach': {
        'zip': '9400',
        'feeds': [
            (11239697, 'Unteres Stadtgebiet', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Hauskehricht: Unteres Stadtgebiet
            (11383725, 'Oberes Stadtgebiet', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut > Hauskehricht: Oberes Stadtgebiet
            (13400619, '', ('metal',)),  # Altmetall
            (3948028, '', ('organic',)),  # Grünabfälle
            (9980408, '', ('chipping_service',)),  # Häckseldienst
            (7508317, 'Unteres Stadtgebiet', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Unteres Stadtgebiet
            (4109649, 'Oberes Stadtgebiet', ('paper', 'cardboard')),  # Papier, Karton > Papier, Karton: Oberes Stadtgebiet
        ],
    },
    'rorschacherberg': {
        'zip': '9404',
        'feeds': [
            (4761234, '', ('waste', 'bulky_goods')),  # Kehricht, Sperrgut
            (8536840, '', ('metal',)),  # Altmetall
            (6993759, '', ('organic',)),  # Grünabfälle
            (11604627, '', ('paper', 'cardboard')),  # Papier, Karton
            (1662355118, '', ('special',)),  # Sonderabfälle, Giftsammlung
        ],
    },
    'thal': {
        'zip': '9425',
        'feeds': [
            (644755, ('Thal', 'Buechen', 'Buriet', 'Staad'), ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Thal, Buechen, Buriet, Staad
            (9914766, 'Altenrhein', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut > Altenrhein
            (14739661, ('Thal', 'Buriet'), ('metal',)),  # Altmetall > Thal, Buriet
            (5130350, ('Altenrhein', 'Buechen', 'Staad'), ('metal',)),  # Altmetall > Altenrhein, Buechen, Staad
            (2873694, '', ('chipping_service',)),  # Häckseltour
            (1358650165, ('Altenrhein', 'Buechen', 'Buriet', 'Staad'), ('paper', 'cardboard')),  # Papier, Karton: Altenrhein, Buechen, Buriet, Staad > Papier, Karton: Altenrhein, Buechen, Buriet, Staad
            (1592930654, 'Thal', ('paper', 'cardboard')),  # Papier, Karton: Thal (ab Nagelstein bis vor Schiffli Buriet) > Papier, Karton: Thal (ab Nagelstein bis vor Schiffli Buriet)
        ],
    },
    'tuebach': {
        'zip': '9327',
        'feeds': [
            (13565153, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (12873030, '', ('metal',)),  # Altmetall
            (6149277, '', ('organic',)),  # Grünabfälle
            (11582146, '', ('chipping_service',)),  # Häckseldienst
            (2119945, '', ('paper', 'cardboard')),  # Papier, Karton
            (9353023, '', ('special',)),  # Sonderabfälle
        ],
    },
    'untereggen': {
        'zip': '9033',
        'feeds': [
            (14322, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (9432665, '', ('metal',)),  # Altmetall
            (13263860, '', ('organic',)),  # Garten- und Grünabfälle
            (8432653, '', ('paper', 'cardboard')),  # Papier, Karton
        ],
    },
    'waldkirch': {
        'zip': '9205',
        'feeds': [
            (15138980, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (6167615, '', ('organic',)),  # Grünabfälle
            (13159765, '', ('special',)),  # Medikamente, Chemikalien
            (3729136, '', ('paper',)),  # Papier, Karton > Papiersammlung
            (10507047, '', ('cardboard',)),  # Papier, Karton > Kartonsammlung
            (4100811, '', ('chipping_service',)),  # Strauch- und Astmaterial (Sammlung)
        ],
    },
    'wittenbach': {
        'zip': '9300',
        'feeds': [
            (5634156, '', ('waste', 'bulky_goods')),  # Hauskehricht / Sperrgut
            (1260134, '', ('paper', 'cardboard')),  # Altpapier, Karton
            (10355167, '', ('organic',)),  # Grünabfuhr
            (15974324, '', ('special',)),  # Medikamente, Chemikalien, Styropor
        ],
    },
    'horn': {
        'zip': '9326',
        'feeds': [
            (1582187, '', ('waste', 'bulky_goods')),  # Hauskehricht, Sperrgut
            (5214572, '', ('metal',)),  # Altmetall
            (12944574, '', ('organic',)),  # Grünabfälle
            (1964049, '', ('chipping_service',)),  # Häckseldienst
            (8694522, '', ('paper', 'cardboard')),  # Papier und Karton
            (11250049, '', ('special',)),  # Sonderabfälle, Giftsammlung
        ],
    },
}


def rows_for_feed(region, zip_code, apid, areas, waste_types):
    url = ICS_URL.format(apid=apid)
    log.info(f"Download URL: {url}")
    # only VEVENTs are used, the VTIMEZONE contains DTSTARTs as well
    cal = Calendar.from_ical(dl.download_content(url))
    if isinstance(areas, str):
        areas = (areas,)
    rows = []
    for event in cal.walk('VEVENT'):
        col_date = event['DTSTART'].dt
        col_date = col_date.date() if hasattr(col_date, 'date') else col_date
        for area in areas:
            for waste_type in waste_types:
                rows.append({
                    'region': region,
                    'area': area,
                    'zip': zip_code,
                    'col_date': col_date.isoformat(),
                    'waste_type': waste_type,
                    'description': '',
                })
    if not rows:
        # categories without dates (yet) are normal, e.g. a tour that is not published
        log.warning(f"No events found in {url}")
    return rows


def generate_muni_csv(region, muni):
    config_path = os.path.join(__location__, '..', '..', 'config', 'regions', f'{region}.yml')
    config = parse_config.load_config(config_path)
    csv_path = os.path.join(__location__, '..', region, f'{region}.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    # check if the cache is available, if so skip all steps and use cached file instead
    cache_config = config.get("cache")
    if cache.use_cache(config, "calendar"):
        log.info(f"Load CSV {region}.csv from {cache_config['calendar']}...")
        cache.copy_file_from_cache(cache_config["calendar"], csv_path)
        return

    new_rows = []
    for apid, areas, waste_types in muni['feeds']:
        new_rows.extend(rows_for_feed(region, muni['zip'], apid, areas, waste_types))
        time.sleep(PAUSE)
    if not new_rows:
        raise ValueError(f"No events found for {region}")

    rows = cache.merge_with_cache(config, new_rows)

    log.info(f"Start writing {region}.csv ({len(rows)} entries)")
    csv_file.write_calendar_to_csv(csv_path, rows)


# a failing region does not stop the others
failed = []
for region, muni in municipalities.items():
    try:
        generate_muni_csv(region, muni)
    except Exception:
        log.exception(f"Error in a-region.py for {region}")
        failed.append(region)

if failed:
    log.error(f"Failed regions: {', '.join(failed)}")
    sys.exit(1)
