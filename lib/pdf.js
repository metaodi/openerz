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
var config = require('./config');

exports.convertToPdf = convertToPdf;
exports.years = calendarYears;
exports.fileName = fileName;
exports.areas = normalizeAreas;
exports.areaGroups = areaGroups;
exports.regionName = regionName;
// the month columns have room for the symbols of at most two areas (or groups of areas, see areaGroups)
exports.MAX_AREAS = 2;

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
    iconColumn: 50,
    // width of the symbol column of one area if two areas are shown
    areaColumn: 40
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
            waste: 'Kehricht', organic: 'Grüngut', paper: 'Altpapier', cardboard: 'Karton', plastic: 'Kunststoff',
            metal: 'Metall', glass: 'Glas', incombustibles: 'Unbrennbares', bulky_goods: 'Sperrgut',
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
            waste: 'Waste', organic: 'Organic', paper: 'Paper', cardboard: 'Cardboard', plastic: 'Plastics',
            metal: 'Metal', glass: 'Glass', incombustibles: 'Incombustibles', bulky_goods: 'Bulky goods',
            special: 'Special waste', textile: 'Textiles', chipping_service: 'Chipping service',
            mobile: 'Recycling mobile', oekibus: 'Ökibus', etram: 'eTram', cargotram: 'Cargotram'
        }
    }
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
    var regions = config.region();
    if (regions[region]) {
        return regions[region].meta.name;
    }
    return region.charAt(0).toUpperCase() + region.slice(1);
}

// the requested areas as lowercase list (the parameter can be repeated)
function normalizeAreas(options) {
    var areas = _.flatten([options.area || []]);
    return _.uniq(_.map(areas, function(area) {
        return String(area).toLowerCase();
    }));
}

// labels of the requested areas (or the zip code), e.g. ['Gebiet A']
function areaNames(options, lang) {
    var areas = normalizeAreas(options);
    if (areas.length === 0) {
        return options.zip ? [labels(lang).zip + ' ' + options.zip] : [];
    }
    return _.map(areas, function(area) {
        return areaLabel(area, lang);
    });
}

/*
 * The areas shown in the symbol columns of the PDF: one column per area if there are at most MAX_AREAS.
 * With more areas, areas without a common waste type share a column, e.g. the separate tours for waste
 * (`Kehr MO`), cardboard (`Kar 2`) and paper (`Pap 2`) in Solothurn or the Ökibus tours in Dübendorf.
 * Returns a list of columns, each a list of areas (in the order of the request).
 */
function areaGroups(docs, areas) {
    if (areas.length <= exports.MAX_AREAS) {
        return _.map(areas, function(area) {
            return [area];
        });
    }
    var types = {};
    _.each(docs, function(doc) {
        var area = String(doc.area || '').toLowerCase();
        if (_.contains(areas, area)) {
            types[area] = _.union(types[area] || [], [doc.waste_type]);
        }
    });
    var groups = [];
    _.each(areas, function(area) {
        var own = types[area] || [];
        var group = _.find(groups, function(g) {
            return _.intersection(g.types, own).length === 0;
        });
        if (!group) {
            group = { areas: [], types: [] };
            groups.push(group);
        }
        group.areas.push(area);
        group.types = _.union(group.types, own);
    });
    return _.pluck(groups, 'areas');
}

// short marker of a column: the area itself if every column has one short area (e.g. `A`),
// the number of the column otherwise
function areaMarkers(groups) {
    var short = _.every(groups, function(group) {
        return group.length === 1 && group[0].length <= 2;
    });
    return _.map(groups, function(group, i) {
        return short ? group[0].toUpperCase() : String(i + 1);
    });
}

// index of the column of an area
function groupIndex(groups, area) {
    return _.findIndex(groups, function(group) {
        return _.contains(group, area);
    });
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
    // e.g. `oekibus-dienstag` => `Oekibus-Dienstag`
    return area.replace(/(^|[\s-])(\S)/g, function(match, sep, chr) {
        return sep + chr.toUpperCase();
    });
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

// column of an entry: entries of other areas (e.g. without area = whole region) are shown in all columns
function areaColumns(doc, groups) {
    if (groups.length <= 1) {
        return [0];
    }
    var idx = groupIndex(groups, String(doc.area || '').toLowerCase());
    return idx >= 0 ? [idx] : _.range(groups.length);
}

// short texts shown next to the date (long descriptions, e.g. the stops of the Ökibus, are left out)
function noteOf(doc) {
    if (doc.station) {
        return doc.station;
    }
    return shortText(String(doc.description || '').trim());
}

function shortText(text) {
    return (text.indexOf('\n') < 0 && text.length <= 60) ? text : null;
}

// group the entries by day: `YYYY-MM-DD` => { columns: [[types of area 1], ...], notes: [...] }
function groupByDay(docs, groups) {
    var days = {};
    var count = Math.max(groups.length, 1);
    _.each(docs, function(doc) {
        var key = dateKey(doc.col_date);
        var day = days[key] = days[key] || { columns: _.map(_.range(count), () => []), notes: [] };
        _.each(areaColumns(doc, groups), function(col) {
            day.columns[col].push(doc.waste_type);
        });
        day.notes.push(noteOf(doc));
    });
    _.each(days, function(day) {
        day.columns = _.map(day.columns, (types) => sortTypes(_.uniq(types)));
        day.notes = _.compact(_.uniq(day.notes));
    });
    return days;
}

// e.g. openerz-thalwil-a-2027.pdf, or ...-2026-2027.pdf if the calendar covers several years
function fileName(docs, options) {
    var parts = ['openerz', options.region || 'calendar'];
    var areas = normalizeAreas(options);
    if (areas.length === 0 && options.zip) {
        areas = [String(options.zip)];
    }
    _.each(areas, function(area) {
        parts.push(area.replace(/[^a-z0-9]+/g, '-'));
    });
    var years = calendarYears(docs, options);
    parts = parts.concat(_.uniq([_.first(years), _.last(years)]));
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
    return [title, regionName(options.region)].concat(areaNames(options, lang));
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
    var areas = normalizeAreas(options);
    var groups = areaGroups(docs, areas);
    var days = groupByDay(docs, groups);
    var years = calendarYears(docs, options);
    var context = {
        lang: lang,
        options: options,
        areas: areas,
        groups: groups,
        columns: columnLayout(groups),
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

// symbol columns per month (one per area or group of areas if there are two):
// marker and offset of the center from the right
function columnLayout(groups) {
    if (groups.length <= 1) {
        return [{ marker: null, center: GRID.iconColumn / 2 + 3 }];
    }
    var markers = areaMarkers(groups);
    return _.map(groups, function(group, i) {
        return { marker: markers[i], center: (groups.length - i - 0.5) * GRID.areaColumn + 2 };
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
    var pills = [{ text: regionName(context.options.region) }].concat(_.map(
        areaNames(context.options, context.lang), function(name, i) {
            var column = context.columns.length > 1 ?
                context.columns[groupIndex(context.groups, context.areas[i])] : null;
            return { text: name, marker: column ? column.marker : null };
        }));
    drawPills(doc, pills, doc.x + 14, y + 13);

    var half = l.halves[firstMonth === 0 ? 0 : 1];
    doc.font('heading').fontSize(11).fillColor(COLORS.white)
        .text(half, x, y + 10, { width: width - 14, align: 'right', lineBreak: false });
    doc.font('regular').fontSize(7.5).fillColor(COLORS.primarySoft)
        .text('openerz.metaodi.ch', x, y + 26, {
            width: width - 14, align: 'right', lineBreak: false, link: 'https://openerz.metaodi.ch'
        });
}

// region and areas as white pills next to the title, areas with the marker of their column
function drawPills(doc, pills, x, y) {
    _.each(pills, function(pill) {
        doc.font('heading').fontSize(10);
        var offset = pill.marker ? 15 : 0;
        var w = doc.widthOfString(pill.text) + 16 + offset;
        doc.roundedRect(x, y, w, 18, 9).fill(COLORS.white);
        if (pill.marker) {
            drawMarker(doc, pill.marker, x + 11, y + 9, COLORS.primary, COLORS.white);
        }
        doc.font('heading').fontSize(10).fillColor(COLORS.primaryStrong)
            .text(pill.text, x + offset, y + 4.2, { width: w - offset, align: 'center', lineBreak: false });
        x += w + 6;
    });
}

// marker of an area column: letter or number in a circle
function drawMarker(doc, marker, cx, cy, background, color) {
    doc.circle(cx, cy, 6).fill(background);
    doc.font('bold').fontSize(7).fillColor(color)
        .text(marker, cx - 6, cy - 4.2, { width: 12, align: 'center', lineBreak: false });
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
    if (context.columns.length > 1) {
        _.each(context.columns, function(column) {
            drawMarker(doc, column.marker, x + GRID.colWidth - column.center, GRID.top + GRID.headerHeight / 2,
                COLORS.primary, COLORS.white);
        });
    }
}

function drawDay(doc, context, date, x, y) {
    var key = date.format('YYYY-MM-DD');
    var holiday = context.holidays[key];
    var day = context.days[key] || { columns: [], notes: [] };

    drawDayBackground(doc, dayColor(date, holiday), x, y);
    drawDayLabel(doc, context, date, x, y);
    var iconsLeft = x + GRID.colWidth;
    _.each(day.columns, function(types, i) {
        var center = x + GRID.colWidth - context.columns[i].center;
        iconsLeft = Math.min(iconsLeft, drawDayIcons(doc, types, center, y, context.columns.length));
    });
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

// space for the badges of one day, a single column can grow to the left if there are many symbols
function availableWidth(types, columnCount) {
    if (columnCount > 1) {
        return GRID.areaColumn - 2;
    }
    return (types.length > 4) ? GRID.iconColumn + 18 : GRID.iconColumn;
}

// round badges around the center of the symbol column, returns the left edge of the badges
function drawDayIcons(doc, types, center, y, columnCount) {
    if (types.length === 0) {
        return center + GRID.iconColumn;
    }
    var gap = 1.5;
    var size = Math.min(GRID.badgeSize, availableWidth(types, columnCount) / types.length - gap);
    var width = types.length * (size + gap) - gap;
    // single column: right-aligned, two columns: centered under the marker
    var left = (columnCount > 1) ? center - width / 2 : center + GRID.iconColumn / 2 - width;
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
    var legendRight = drawLegend(doc, context, PAGE.margin + 2, y);
    var l = labels(context.lang);
    var text = l.week + ' ' + l.source + ' ' + l.asOf + ': ' + Moment().format('DD.MM.YYYY');
    var width = PAGE.width - 2 * PAGE.margin;
    doc.font('regular').fontSize(6.5);
    // next to the legend if there is enough room, below otherwise
    var fits = legendRight + 12 + doc.widthOfString(text) <= PAGE.margin + width;
    doc.fillColor(COLORS.muted).text(text, PAGE.margin, y + (fits ? 2.5 : 17), {
        width: width, align: 'right', lineBreak: false
    });
}

// returns the right edge of the legend
function drawLegend(doc, context, x, y) {
    if (context.empty) {
        doc.font('regular').fontSize(8).fillColor(COLORS.muted).text(labels(context.lang).empty, x, y + 1);
        return x + doc.widthOfString(labels(context.lang).empty);
    }
    _.each(context.types, function(type) {
        var name = typeName(type, context.lang);
        icons.drawBadge(doc, type, x + 6, y + 6, 12);
        doc.font('bold').fontSize(7.5).fillColor(COLORS.ink).text(name, x + 15, y + 2, { lineBreak: false });
        x += 15 + doc.widthOfString(name) + 12;
    });
    return drawHolidayKey(doc, context, x, y);
}

function drawHolidayKey(doc, context, x, y) {
    var text = ('de' === context.lang) ? 'Feiertag' : 'Public holiday';
    doc.roundedRect(x, y + 1, 18, 10, 3).fill(COLORS.holiday);
    doc.font('regular').fontSize(7.5).fillColor(COLORS.ink).text(text, x + 22, y + 2, { lineBreak: false });
    return x + 22 + doc.widthOfString(text);
}
