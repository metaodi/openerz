'use strict';

/*
 * PDF output of the calendar: a printable waste collection calendar (A4 landscape)
 * with two pages per year (January–June and July–December), one column per month.
 * Every waste type is shown with its symbol (see pdf_icons.js).
 */

var _ = require('underscore');
var fs = require('fs');
var path = require('path');
var Moment = require('moment');
var PDFDocument = require('pdfkit');
var icons = require('./pdf_icons');
var holidays = require('./holidays').holidays;

exports.convertToPdf = convertToPdf;
exports.years = calendarYears;
exports.fileName = fileName;

var INTER_DIR = path.join(path.dirname(require.resolve('@fontsource/inter/package.json')), 'files');
var OUTFIT_DIR = path.join(path.dirname(require.resolve('@fontsource/outfit/package.json')), 'files');
var FONTS = {
    regular: path.join(INTER_DIR, 'inter-latin-400-normal.woff'),
    bold: path.join(INTER_DIR, 'inter-latin-600-normal.woff'),
    title: path.join(OUTFIT_DIR, 'outfit-latin-700-normal.woff'),
    titleLight: path.join(OUTFIT_DIR, 'outfit-latin-400-normal.woff'),
    heading: path.join(OUTFIT_DIR, 'outfit-latin-600-normal.woff')
};

// colors of the OpenERZ website (docs/assets/css/app.css)
var COLORS = {
    ink: '#1f2937',
    muted: '#64748b',
    line: '#e2e8f0',
    weekend: '#f1f5f9',
    holiday: '#fef3c7',
    holidayText: '#92400e',
    primary: '#0b6bcb',
    primaryStrong: '#0957a6',
    primarySoft: '#e3f0fd',
    white: '#ffffff'
};

// A4 landscape
var PAGE = { width: 841.89, height: 595.28, margin: 26 };
var GRID = {
    cols: 6,
    gutter: 10,
    bannerTop: 22,
    bannerHeight: 44,
    headerHeight: 18,
    rowHeight: 14.4,
    badgeSize: 11.5,
    iconColumn: 50
};
GRID.colWidth = (PAGE.width - 2 * PAGE.margin - (GRID.cols - 1) * GRID.gutter) / GRID.cols;
GRID.top = GRID.bannerTop + GRID.bannerHeight + 10;
GRID.rowsTop = GRID.top + GRID.headerHeight + 3;
GRID.footerTop = GRID.rowsTop + 31 * GRID.rowHeight + 10;

var LABELS = {
    de: {
        title: 'Entsorgungskalender',
        months: ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni',
            'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'],
        weekdays: ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'],
        area: 'Gebiet',
        zip: 'PLZ',
        source: 'Daten ohne Gewähr – massgebend sind die Angaben der Gemeinde.',
        asOf: 'Stand',
        week: 'Blaue Zahl = Kalenderwoche.',
        halves: ['Januar – Juni', 'Juli – Dezember'],
        empty: 'Für diese Auswahl wurden keine Termine gefunden.',
        types: {
            waste: 'Kehricht', organic: 'Grüngut', paper: 'Altpapier', cardboard: 'Karton',
            metal: 'Metall', incombustibles: 'Unbrennbares', bulky_goods: 'Sperrgut',
            special: 'Sonderabfall', textile: 'Textilien', chipping_service: 'Häckseldienst',
            mobile: 'Recyclingmobil', oekibus: 'Ökibus', etram: 'E-Tram', cargotram: 'Cargo-Tram'
        }
    },
    en: {
        title: 'Waste collection calendar',
        months: ['January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'],
        weekdays: ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'],
        area: 'Area',
        zip: 'ZIP',
        source: 'No warranty for the data – the information of the municipality is authoritative.',
        asOf: 'As of',
        week: 'Blue number = calendar week.',
        halves: ['January – June', 'July – December'],
        empty: 'No collection dates found for this selection.',
        types: {
            waste: 'Waste', organic: 'Organic', paper: 'Paper', cardboard: 'Cardboard',
            metal: 'Metal', incombustibles: 'Incombustibles', bulky_goods: 'Bulky goods',
            special: 'Special waste', textile: 'Textiles', chipping_service: 'Chipping service',
            mobile: 'Recycling mobile', oekibus: 'Ökibus', etram: 'eTram', cargotram: 'Cargotram'
        }
    }
};

// display names of the regions (key = value of the `region` parameter)
var REGION_NAMES = {
    'basel': 'Basel', 'duebendorf': 'Dübendorf', 'gossau-zh': 'Gossau ZH', 'langnau': 'Langnau a. A.',
    'rueschlikon': 'Rüschlikon', 'staefa': 'Stäfa', 'stgallen': 'St. Gallen', 'uetikon': 'Uetikon am See',
    'waedenswil': 'Wädenswil', 'wangen-bruttisellen': 'Wangen-Brüttisellen', 'zurich': 'Zürich'
};

var logoPaths;
function logo() {
    if (!logoPaths) {
        var svg = fs.readFileSync(path.join(__dirname, '..', 'public', 'logo.svg'), 'utf8');
        logoPaths = _.map(svg.match(/<path[^>]* d="([^"]+)"/g), function(tag) {
            return tag.match(/ d="([^"]+)"/)[1];
        });
    }
    return logoPaths;
}

function labels(lang) {
    return LABELS[lang] || LABELS.en;
}

function typeName(type, lang) {
    return labels(lang).types[type] || type;
}

function regionName(region) {
    if (!region) {
        return 'OpenERZ';
    }
    return REGION_NAMES[region] || region.charAt(0).toUpperCase() + region.slice(1);
}

function areaName(options, lang) {
    if (!options.area) {
        return options.zip ? labels(lang).zip + ' ' + options.zip : null;
    }
    return areaLabel(options.area, lang);
}

function areaLabel(area, lang) {
    var l = labels(lang);
    if (/^\d{4}$/.test(area)) {
        // e.g. Zurich uses the zip codes as areas
        return l.zip + ' ' + area;
    }
    if (area.length <= 2) {
        return l.area + ' ' + area.toUpperCase();
    }
    return area.charAt(0).toUpperCase() + area.slice(1);
}

function dateKey(value) {
    return Moment.utc(Moment(value).format('YYYY-MM-DD')).format('YYYY-MM-DD');
}

// years covered by the PDF: all years with entries, the years of start/end otherwise
function calendarYears(docs, options) {
    var years = _.uniq(_.map(docs, function(doc) {
        return parseInt(dateKey(doc.col_date).slice(0, 4), 10);
    }));
    if (years.length === 0) {
        years = _.compact([options.start, options.end]).map(function(d) {
            return Moment(d).year();
        });
    }
    if (years.length === 0) {
        years = [Moment().year()];
    }
    return _.range(_.min(years), _.max(years) + 1);
}

function sortTypes(types) {
    return _.sortBy(types, function(type) {
        var idx = icons.TYPE_ORDER.indexOf(type);
        return idx < 0 ? 99 : idx;
    });
}

// group the entries by day: `YYYY-MM-DD` => { types: [...], notes: [...] }
function groupByDay(docs) {
    var days = {};
    _.each(docs, function(doc) {
        var key = dateKey(doc.col_date);
        var day = days[key] = days[key] || { types: [], notes: [] };
        day.types.push(doc.waste_type);
        if (doc.station || doc.description) {
            day.notes.push(doc.station || doc.description);
        }
    });
    _.each(days, function(day) {
        day.types = sortTypes(_.uniq(day.types));
        day.notes = _.uniq(day.notes);
    });
    return days;
}

function fileName(options) {
    var parts = ['openerz', options.region || 'calendar'];
    if (options.area || options.zip) {
        parts.push(String(options.area || options.zip).toLowerCase().replace(/[^a-z0-9]+/g, '-'));
    }
    return parts.join('-') + '.pdf';
}

function createDocument(options, lang) {
    var doc = new PDFDocument({
        size: 'A4',
        layout: 'landscape',
        margin: 0,
        autoFirstPage: false,
        info: {
            Title: titleParts(options, null, lang).join(' | '),
            Author: 'OpenERZ',
            Creator: 'OpenERZ (https://openerz.metaodi.ch)'
        }
    });
    _.each(FONTS, function(file, name) {
        doc.registerFont(name, file);
    });
    return doc;
}

function titleParts(options, year, lang) {
    var title = labels(lang).title + (year ? ' ' + year : '');
    return _.compact([title, regionName(options.region), areaName(options, lang)]);
}

function render(doc, draw) {
    return new Promise(function(resolve, reject) {
        var chunks = [];
        doc.on('data', function(chunk) {
            chunks.push(chunk);
        });
        doc.on('end', function() {
            resolve(Buffer.concat(chunks));
        });
        doc.on('error', reject);
        try {
            draw();
            doc.end();
        } catch (err) {
            reject(err);
        }
    });
}

/*
 * Convert the calendar entries to a PDF.
 * `options` contains the query parameters (region, area, zip, start, end) and `lang`.
 * Returns a Promise of a Buffer.
 */
function convertToPdf(docs, options) {
    var lang = ('de' === options.lang) ? 'de' : 'en';
    var doc = createDocument(options, lang);
    var days = groupByDay(docs);
    var years = calendarYears(docs, options);
    var context = {
        lang: lang,
        options: options,
        days: days,
        types: sortTypes(_.uniq(_.pluck(docs, 'waste_type'))),
        empty: docs.length === 0
    };
    return render(doc, function() {
        _.each(years, function(year) {
            context.year = year;
            context.holidays = holidays(year, options.region, lang);
            drawPage(doc, context, 0);
            drawPage(doc, context, 6);
        });
    });
}

function drawPage(doc, context, firstMonth) {
    doc.addPage();
    drawBanner(doc, context, firstMonth);
    _.each(_.range(GRID.cols), function(col) {
        var x = PAGE.margin + col * (GRID.colWidth + GRID.gutter);
        drawMonth(doc, context, x, firstMonth + col);
    });
    drawFooter(doc, context);
}

/* ---------- banner: logo, title, region/area and half-year ---------- */

function drawBanner(doc, context, firstMonth) {
    var x = PAGE.margin;
    var y = GRID.bannerTop;
    var width = PAGE.width - 2 * PAGE.margin;
    var h = GRID.bannerHeight;
    doc.roundedRect(x, y, width, h, 10).fill(COLORS.primary);
    drawLogo(doc, x + 12, y + 8, 28, COLORS.white);

    var l = labels(context.lang);
    doc.font('title').fontSize(19).fillColor(COLORS.white)
        .text(l.title + ' ', x + 48, y + 11, { lineBreak: false, continued: true })
        .font('titleLight').text(String(context.year), { lineBreak: false });
    drawPills(doc, _.compact([regionName(context.options.region), areaName(context.options, context.lang)]),
        doc.x + 14, y + 13);

    var half = l.halves[firstMonth === 0 ? 0 : 1];
    doc.font('heading').fontSize(11).fillColor(COLORS.white)
        .text(half, x, y + 10, { width: width - 14, align: 'right', lineBreak: false });
    doc.font('regular').fontSize(7.5).fillColor(COLORS.primarySoft)
        .text('openerz.metaodi.ch', x, y + 26, {
            width: width - 14, align: 'right', lineBreak: false, link: 'https://openerz.metaodi.ch'
        });
}

// region and area as white pills next to the title
function drawPills(doc, texts, x, y) {
    doc.font('heading').fontSize(10);
    _.each(texts, function(text) {
        var w = doc.widthOfString(text) + 16;
        doc.roundedRect(x, y, w, 18, 9).fill(COLORS.white);
        doc.fillColor(COLORS.primaryStrong).text(text, x, y + 4.2, { width: w, align: 'center', lineBreak: false });
        x += w + 6;
    });
}

function drawLogo(doc, x, y, size, color) {
    // the logo occupies the area (8, 6) – (92, 94) of the SVG
    doc.save();
    doc.translate(x, y).scale(size / 86).translate(-8, -6);
    _.each(logo(), function(d) {
        doc.path(d).fill(color);
    });
    doc.restore();
}

/* ---------- month columns ---------- */

function drawMonth(doc, context, x, month) {
    drawMonthHeader(doc, context, x, month);
    var start = Moment.utc([context.year, month, 1]);
    _.each(_.range(start.daysInMonth()), function(i) {
        var date = start.clone().add(i, 'days');
        var y = GRID.rowsTop + i * GRID.rowHeight;
        drawDay(doc, context, date, x, y);
    });
}

function drawMonthHeader(doc, context, x, month) {
    doc.roundedRect(x, GRID.top, GRID.colWidth, GRID.headerHeight, GRID.headerHeight / 2).fill(COLORS.primarySoft);
    doc.font('heading').fontSize(11).fillColor(COLORS.primaryStrong)
        .text(labels(context.lang).months[month], x + 9, GRID.top + 3, { lineBreak: false });
}

function drawDay(doc, context, date, x, y) {
    var key = date.format('YYYY-MM-DD');
    var holiday = context.holidays[key];
    var day = context.days[key] || { types: [], notes: [] };

    drawDayBackground(doc, dayColor(date, holiday), x, y);
    drawDayLabel(doc, context, date, x, y);
    var iconsLeft = drawDayIcons(doc, day.types, x + GRID.colWidth - 3, y);
    drawNote(doc, holiday, day.notes, x + 40, y, iconsLeft - (x + 40) - 3);
}

// weekends are tinted, holidays highlighted
function dayColor(date, holiday) {
    if (holiday) {
        return COLORS.holiday;
    }
    return (date.day() === 0 || date.day() === 6) ? COLORS.weekend : null;
}

function drawDayBackground(doc, color, x, y) {
    if (color) {
        doc.roundedRect(x, y + 0.6, GRID.colWidth, GRID.rowHeight - 1.2, 3).fill(color);
    } else {
        doc.moveTo(x + 6, y + GRID.rowHeight).lineTo(x + GRID.colWidth - 6, y + GRID.rowHeight)
            .lineWidth(0.5).strokeColor(COLORS.line).stroke();
    }
}

function drawDayLabel(doc, context, date, x, y) {
    if (date.day() === 1) {
        doc.font('bold').fontSize(5.5).fillColor(COLORS.primary)
            .text(String(date.isoWeek()), x + 2, y + 4.7, { width: 10, lineBreak: false });
    }
    doc.font('bold').fontSize(8).fillColor(COLORS.ink)
        .text(String(date.date()), x + 8, y + 3.3, { width: 14, align: 'right', lineBreak: false });
    doc.font('regular').fontSize(7.5).fillColor(COLORS.muted)
        .text(labels(context.lang).weekdays[date.day()], x + 25, y + 3.7, { lineBreak: false });
}

// round badges, right-aligned, returns the left edge of the badges
function drawDayIcons(doc, types, right, y) {
    if (types.length === 0) {
        return right;
    }
    var gap = 1.5;
    var available = (types.length > 4) ? GRID.iconColumn + 18 : GRID.iconColumn;
    var size = Math.min(GRID.badgeSize, available / types.length - gap);
    var left = right - types.length * (size + gap) + gap;
    var cy = y + GRID.rowHeight / 2;
    _.each(types, function(type, i) {
        icons.drawBadge(doc, type, left + i * (size + gap) + size / 2, cy, size);
    });
    return left;
}

function drawNote(doc, holiday, notes, x, y, width) {
    var note = _.compact([holiday].concat(notes)).join(', ');
    if (!note || width < 8) {
        return;
    }
    doc.font(holiday ? 'bold' : 'regular').fontSize(5.5).fillColor(holiday ? COLORS.holidayText : COLORS.ink)
        .text(note, x, y + 4.9, { width: width, height: 7, ellipsis: true, lineBreak: false });
}

/* ---------- footer: legend and source ---------- */

function drawFooter(doc, context) {
    var y = GRID.footerTop;
    drawLegend(doc, context, PAGE.margin + 2, y);
    var l = labels(context.lang);
    doc.font('regular').fontSize(6.5).fillColor(COLORS.muted)
        .text(l.week + ' ' + l.source + ' ' + l.asOf + ': ' + Moment().format('DD.MM.YYYY'), PAGE.margin, y + 2.5, {
            width: PAGE.width - 2 * PAGE.margin, align: 'right', lineBreak: false
        });
}

function drawLegend(doc, context, x, y) {
    if (context.empty) {
        doc.font('regular').fontSize(8).fillColor(COLORS.muted).text(labels(context.lang).empty, x, y + 1);
        return;
    }
    _.each(context.types, function(type) {
        var name = typeName(type, context.lang);
        icons.drawBadge(doc, type, x + 6, y + 6, 12);
        doc.font('bold').fontSize(7.5).fillColor(COLORS.ink).text(name, x + 15, y + 2, { lineBreak: false });
        x += 15 + doc.widthOfString(name) + 12;
    });
    drawHolidayKey(doc, context, x, y);
}

function drawHolidayKey(doc, context, x, y) {
    var text = ('de' === context.lang) ? 'Feiertag' : 'Public holiday';
    doc.roundedRect(x, y + 1, 18, 10, 3).fill(COLORS.holiday);
    doc.font('regular').fontSize(7.5).fillColor(COLORS.ink).text(text, x + 22, y + 2, { lineBreak: false });
}
