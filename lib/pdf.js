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

var FONT_DIR = path.dirname(require.resolve('@fontsource/inter/package.json'));
var SLAB_DIR = path.dirname(require.resolve('@fontsource/roboto-slab/package.json'));
var FONTS = {
    regular: path.join(FONT_DIR, 'files', 'inter-latin-400-normal.woff'),
    bold: path.join(FONT_DIR, 'files', 'inter-latin-600-normal.woff'),
    title: path.join(SLAB_DIR, 'files', 'roboto-slab-latin-700-normal.woff'),
    titleLight: path.join(SLAB_DIR, 'files', 'roboto-slab-latin-400-normal.woff')
};

var COLORS = {
    ink: '#1f2937',
    muted: '#6b7280',
    line: '#d6d6d6',
    shade: '#ececec',
    primary: '#0b6bcb'
};

// A4 landscape
var PAGE = { width: 841.89, height: 595.28, margin: 28 };
var GRID = {
    cols: 6,
    gutter: 11,
    top: 26,
    headerHeight: 20,
    rowHeight: 15.2,
    iconSize: 11,
    iconColumn: 47
};
GRID.colWidth = (PAGE.width - 2 * PAGE.margin - (GRID.cols - 1) * GRID.gutter) / GRID.cols;
GRID.rowsTop = GRID.top + GRID.headerHeight + 2;
GRID.footerTop = GRID.rowsTop + 31 * GRID.rowHeight + 18;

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
        week: 'KW = Kalenderwoche',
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
        week: 'CW = calendar week',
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
    _.each(_.range(GRID.cols), function(col) {
        var x = PAGE.margin + col * (GRID.colWidth + GRID.gutter);
        drawMonth(doc, context, x, firstMonth + col);
    });
    drawFooter(doc, context);
}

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
    var y = GRID.top;
    doc.font('bold').fontSize(10.5).fillColor(COLORS.ink)
        .text(labels(context.lang).months[month], x + 1, y + 4, { lineBreak: false });
    drawAreaBadge(doc, context, x + GRID.colWidth - GRID.iconColumn / 2, y + 9);
    doc.moveTo(x, y + GRID.headerHeight).lineTo(x + GRID.colWidth, y + GRID.headerHeight)
        .lineWidth(1.2).strokeColor(COLORS.ink).stroke();
    drawSeparator(doc, x + GRID.colWidth - GRID.iconColumn, y + 3, y + GRID.headerHeight - 3);
}

// dotted line between the dates and the symbol column
function drawSeparator(doc, x, top, bottom) {
    doc.moveTo(x, top).lineTo(x, bottom)
        .lineWidth(0.6).dash(1, { space: 1.5 }).strokeColor(COLORS.muted).stroke().undash();
}

// short area labels (e.g. `A`) are shown in a circle like on the paper calendars
function drawAreaBadge(doc, context, cx, cy) {
    var area = context.options.area;
    if (!area || area.length > 2) {
        return;
    }
    doc.circle(cx, cy, 6.5).fill(COLORS.primary);
    doc.font('bold').fontSize(7.5).fillColor('#ffffff')
        .text(area.toUpperCase(), cx - 6.5, cy - 4.4, { width: 13, align: 'center', lineBreak: false });
}

function drawDay(doc, context, date, x, y) {
    var key = date.format('YYYY-MM-DD');
    var holiday = context.holidays[key];
    var day = context.days[key] || { types: [], notes: [] };
    var h = GRID.rowHeight;

    drawDayBackground(doc, date.day() === 0 || !!holiday, x, y);
    drawDayLabel(doc, context, date, x, y);
    var iconsLeft = drawDayIcons(doc, day.types, x + GRID.colWidth, y);
    var note = _.compact([holiday].concat(day.notes)).join(', ');
    drawNote(doc, note, x + 41, y, iconsLeft - (x + 41) - 3);
    // the separator of the symbol column is left out if a long text (e.g. a holiday) runs into it
    if (!note || day.types.length) {
        drawSeparator(doc, x + GRID.colWidth - GRID.iconColumn, y + 1.5, y + h - 1.5);
    }
    doc.moveTo(x, y + h).lineTo(x + GRID.colWidth, y + h).lineWidth(0.4).strokeColor(COLORS.line).stroke();
}

// Sundays and holidays are shaded
function drawDayBackground(doc, shaded, x, y) {
    if (shaded) {
        doc.rect(x, y, GRID.colWidth, GRID.rowHeight).fill(COLORS.shade);
    }
}

function drawDayLabel(doc, context, date, x, y) {
    if (date.day() === 1) {
        doc.font('bold').fontSize(5.8).fillColor(COLORS.muted)
            .text(String(date.isoWeek()), x + 1.5, y + 4.6, { width: 10, lineBreak: false });
    }
    doc.font('regular').fontSize(8).fillColor(COLORS.ink)
        .text(String(date.date()), x + 10, y + 3.4, { width: 12, align: 'right', lineBreak: false })
        .text(labels(context.lang).weekdays[date.day()], x + 25, y + 3.4, { lineBreak: false });
}

// icons are right-aligned in the symbol column, returns the left edge of the icons
function drawDayIcons(doc, types, right, y) {
    if (types.length === 0) {
        return right;
    }
    var gap = 1.6;
    var available = (types.length > 4) ? GRID.iconColumn + 18 : GRID.iconColumn;
    var size = Math.min(GRID.iconSize, (available - 4) / types.length - gap);
    var width = types.length * (size + gap) - gap;
    var left = right - GRID.iconColumn / 2 - Math.min(width, GRID.iconColumn - 4) / 2;
    left = Math.min(left, right - 2 - width);
    var top = y + (GRID.rowHeight - size) / 2;
    _.each(types, function(type, i) {
        icons.drawIcon(doc, type, left + i * (size + gap), top, size);
    });
    return left;
}

function drawNote(doc, note, x, y, width) {
    if (!note || width < 8) {
        return;
    }
    doc.font('regular').fontSize(5.5).fillColor(COLORS.ink)
        .text(note, x, y + 4.8, { width: width, height: 7, ellipsis: true, lineBreak: false });
}

function drawFooter(doc, context) {
    var y = GRID.footerTop;
    var x = PAGE.margin;
    drawLogo(doc, x, y - 2, 26);
    var parts = titleParts(context.options, context.year, context.lang);
    doc.font('title').fontSize(15).fillColor(COLORS.ink)
        .text(parts[0], x + 31, y + 1, { lineBreak: false, continued: parts.length > 1 });
    if (parts.length > 1) {
        doc.font('titleLight').fillColor(COLORS.ink).text('  |  ' + parts.slice(1).join('  |  '), { lineBreak: false });
    }
    drawLegend(doc, context, x + 31, y + 24);
    drawSource(doc, context, y);
}

function drawLogo(doc, x, y, size) {
    // the logo occupies the area (8, 6) – (92, 94) of the SVG
    doc.save();
    doc.translate(x, y).scale(size / 86).translate(-8, -6);
    _.each(logo(), function(d) {
        doc.path(d).fill(COLORS.primary);
    });
    doc.restore();
}

function drawLegend(doc, context, x, y) {
    if (context.empty) {
        doc.font('regular').fontSize(8).fillColor(COLORS.muted).text(labels(context.lang).empty, x, y + 1);
        return;
    }
    doc.font('bold').fontSize(7.5).fillColor(COLORS.ink);
    _.each(context.types, function(type) {
        var name = typeName(type, context.lang);
        icons.drawIcon(doc, type, x, y, 10);
        doc.font('bold').fontSize(7.5).fillColor(COLORS.ink).text(name, x + 12.5, y + 1.6, { lineBreak: false });
        x += 12.5 + doc.widthOfString(name) + 12;
    });
}

function drawSource(doc, context, y) {
    var l = labels(context.lang);
    var width = 330;
    var x = PAGE.width - PAGE.margin - width;
    doc.font('bold').fontSize(9).fillColor(COLORS.primary)
        .text('openerz.metaodi.ch', x, y + 2, {
            width: width, align: 'right', lineBreak: false, link: 'https://openerz.metaodi.ch'
        });
    doc.font('regular').fontSize(6.5).fillColor(COLORS.muted)
        .text(l.source, x, y + 15, { width: width, align: 'right', lineBreak: false })
        .text(l.week + ' · ' + l.asOf + ': ' + Moment().format('DD.MM.YYYY'), x, y + 24, {
            width: width, align: 'right', lineBreak: false
        });
}
