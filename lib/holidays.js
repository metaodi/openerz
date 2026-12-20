'use strict';

/*
 * Public holidays shown in the PDF calendar.
 *
 * The holidays are defined in config/holidays.yml (shared with the rule editor, see submit/holidays.py),
 * the canton comes from `canton` in the config of the region (Canton of Zurich if unknown),
 * a list `holidays` in the config of the region replaces the holidays of the canton (e.g. districts of Aargau).
 */

var Moment = require('moment');
var config = require('./config');

exports.holidays = holidays;
exports.easter = easter;
exports.canton = canton;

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

function canton(region) {
    var regions = config.region();
    return (regions[region] && regions[region].meta.canton) || 'ZH';
}

// names of the holidays of the region (`holidays` in the config), null = holidays of the canton
function regionHolidays(region) {
    var regions = config.region();
    return (regions[region] && regions[region].meta.holidays) || null;
}

function applies(entry, kt) {
    if (entry.cantons) {
        return entry.cantons.indexOf(kt) >= 0;
    }
    return (entry.except || []).indexOf(kt) < 0;
}

function holidayDate(entry, year, sunday) {
    if (entry.easter !== undefined) {
        return sunday.clone().add(entry.easter, 'days');
    }
    if (entry.sunday) {
        var first = Moment.utc([year, entry.sunday.month - 1, 1]);
        var nth = first.clone().add((7 - first.day()) % 7 + 7 * (entry.sunday.nth - 1), 'days');
        return nth.add(entry.offset || 0, 'days');
    }
    var parts = String(entry.date).split('-');
    return Moment.utc([year, parseInt(parts[0], 10) - 1, parseInt(parts[1], 10)]);
}

// returns an object `YYYY-MM-DD` => name of the holiday
function holidays(year, region, lang) {
    var kt = canton(region);
    var names = regionHolidays(region);
    var sunday = easter(year);
    var result = {};
    config.holidays().forEach(function(entry) {
        if (names ? names.indexOf(entry.name) >= 0 : applies(entry, kt)) {
            var name = ('de' === lang) ? entry.name : entry.name_en;
            result[holidayDate(entry, year, sunday).format('YYYY-MM-DD')] = name;
        }
    });
    return result;
}
