var Localize = require('localize');

/* eslint-disable */
var trans = new Localize({
    "Waste collection calendar": {
        "de": "Entsorungskalender"
    },
    "Station": {
        "de": "Sammelstelle"
    },
    "Tram stop": {
        "de": "Tramhaltestelle"
    },
    "Paper waste collection": {
        "de": "Altpapier"
    },
    "Calendar of paper waste collection": {
        "de": "Altpapier-Kalender"
    },
    "Cardboard waste collection": {
        "de": "Karton"
    },
    "Calendar of cardboard waste collection": {
        "de": "Kartonabfuhr-Kalender"
    },
    "Plastic waste collection": {
        "de": "Kunststoffsammlung"
    },
    "Calendar of plastic waste collection": {
        "de": "Kunststoffsammlung-Kalender"
    },
    "Textile waste collection": {
        "de": "Altkleidersammlung"
    },
    "Metal waste collection": {
        "de": "Grobmetall"
    },
    "Calendar of metal waste collection": {
        "de": "Grobmetall-Kalendar"
    },
    "Calendar of textile waste collection": {
        "de": "Altkleidersammlungs-Kalender"
    },
    "General waste collection": {
        "de": "Abfall"
    },
    "Calendar of waste collection": {
        "de": "Kehrichtabfuhrkalender"
    },
    "Special waste collection": {
        "de": "Sonderabfall"
    },
    "Calendar of special waste collection": {
        "de": "Sonderabfall-Kalender"
    },
    "eTram": {
        "de": "E-Tram"
    },
    "Calendar of eTram": {
        "de": "eTram-Kalender"
    },
    "Cargotram": {
        "de": "Cargotram"
    },
    "Calendar of CargoTram": {
        "de": "CargoTram-Kalender"
    },
    "ZIP: $[1]": {
        "de": "PLZ: $[1]"
    },
    "Area: $[1]": {
        "de": "Gebiet: $[1]"
    },
    "Organic waste collection": {
        "de": "Bioabfall"
    },
    "Calendar of organic waste collection": {
        "de": "Bioabfall-Kalender"
    },
    "Glass waste collection": {
        "de": "Altglas"
    },
    "Calendar of glass waste collection": {
        "de": "Altglas-Kalender"
    },
    "Bulky Goods waste collection": {
        "de": "Sperrgut"
    },
    "Calendar of bulky goods waste collection": {
        "de": "Sperrgut-Kalender"
    },
    "Incombustible waste collection": {
        "de": "Unbrennbares/Grubengut"
    },
    "Calendar of incombustible waste collection": {
        "de": "Kalender für Unbrennbares"
    },
    "Chipping Service": {
        "de": "Häkseldienst"
    },
    "Calendar of chipping service": {
        "de": "Häkseldienst-Kalender"
    },
    "Ökibus": {
        "de": "Ökibus"
    },
    "Calendar of Ökibus": {
        "de": "Ökibus-Kalender"
    }
});
/* eslint-enable */

// do not throw error when a translation is missing
trans.throwOnMissingTranslation(false);

exports.trans = trans;
