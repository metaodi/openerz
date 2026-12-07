'use strict';

/*
 * Public holidays shown in the PDF calendar.
 *
 * Holidays differ between the cantons, most OpenERZ regions are in the Canton of Zurich.
 * Regions of other cantons are listed in CANTONS.
 */

var Moment = require('moment');

var CANTONS = {
    'basel': 'BS',
    'stgallen': 'SG',
    'seon': 'AG'
};

// fixed holidays: [month (1-12), day, name (de), name (en), cantons (empty = all)]
var FIXED = [
    [1, 1, 'Neujahr', 'New Year\'s Day', []],
    [1, 2, 'Berchtoldstag', 'Berchtold\'s Day', ['ZH', 'AG']],
    [5, 1, 'Tag der Arbeit', 'Labour Day', ['ZH', 'BS']],
    [8, 1, 'Nationalfeiertag', 'Swiss National Day', []],
    [11, 1, 'Allerheiligen', 'All Saints\' Day', ['SG']],
    [12, 25, 'Weihnachten', 'Christmas Day', []],
    [12, 26, 'Stephanstag', 'St. Stephen\'s Day', []]
];

// holidays relative to Easter Sunday: [offset in days, name (de), name (en)]
var EASTER = [
    [-2, 'Karfreitag', 'Good Friday'],
    [0, 'Ostersonntag', 'Easter Sunday'],
    [1, 'Ostermontag', 'Easter Monday'],
    [39, 'Auffahrt', 'Ascension Day'],
    [49, 'Pfingstsonntag', 'Whit Sunday'],
    [50, 'Pfingstmontag', 'Whit Monday']
];

exports.holidays = holidays;
exports.easter = easter;

// Easter Sunday (Gregorian calendar, anonymous algorithm by Meeus/Jones/Butcher)
function easter(year) {
    var a = year % 19;
    var b = Math.floor(year / 100);
    var c = year % 100;
    var h = (19 * a + b - Math.floor(b / 4) - Math.floor((b - Math.floor((8 * b + 13) / 25)) / 3) + 15) % 30;
    var l = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - h - (c % 4)) % 7;
    var m = Math.floor((a + 11 * h + 22 * l) / 451);
    var month = Math.floor((h + l - 7 * m + 114) / 31);
    var day = ((h + l - 7 * m + 114) % 31) + 1;
    return Moment.utc([year, month - 1, day]);
}

// returns an object `YYYY-MM-DD` => name of the holiday
function holidays(year, region, lang) {
    var canton = CANTONS[region] || 'ZH';
    var nameIdx = ('de' === lang) ? 2 : 3;
    var result = {};
    FIXED.forEach(function(entry) {
        if (entry[4].length === 0 || entry[4].indexOf(canton) >= 0) {
            result[Moment.utc([year, entry[0] - 1, entry[1]]).format('YYYY-MM-DD')] = entry[nameIdx];
        }
    });
    var sunday = easter(year);
    EASTER.forEach(function(entry) {
        result[sunday.clone().add(entry[0], 'days').format('YYYY-MM-DD')] = entry[nameIdx - 1];
    });
    return result;
}
