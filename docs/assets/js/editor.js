/* OpenERZ – Regel-Editor (docs/editor.qmd).
 * Builds a region config (config/regions/<region>.yml) from structured rules, shows a preview of all dates
 * (computed by the submit service with the same parser as OpenERZ) and sends it as pull request.
 * The submit service lives in submit/ in the repository.
 */
(function () {
    'use strict';

    var root = document.getElementById('editor');
    if (!root) { return; }
    document.body.classList.add('oe-editor');

    var local = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
    var API = (new URLSearchParams(location.search).get('submit_api') ||
        (local ? 'http://localhost:8081' : root.dataset.api)).replace(/\/$/, '');
    var DRAFT_KEY = 'openerz:editor-draft';

    var TYPES = {
        'waste': 'Kehricht',
        'organic': 'Grüngut',
        'paper': 'Altpapier',
        'cardboard': 'Karton',
        'plastic': 'Kunststoff',
        'metal': 'Metall',
        'glass': 'Glas',
        'incombustibles': 'Unbrennbares',
        'bulky_goods': 'Sperrgut',
        'special': 'Sonderabfall',
        'textile': 'Textilien',
        'chipping_service': 'Häckseldienst',
        'mobile': 'Mobiler Recyclinghof',
        'oekibus': 'Ökibus'
    };
    var CANTONS = ['AG', 'AI', 'AR', 'BE', 'BL', 'BS', 'FR', 'GE', 'GL', 'GR', 'JU', 'LU', 'NE', 'NW',
        'OW', 'SG', 'SH', 'SO', 'SZ', 'TG', 'TI', 'UR', 'VD', 'VS', 'ZG', 'ZH'];
    var WEEKDAYS = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag'];
    var WEEKDAYS_SHORT = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'];
    var WEEKDAYS_EN = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
    var MONTHS = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September',
        'Oktober', 'November', 'Dezember'];
    var NTH = [
        ['first', '1.'], ['second', '2.'], ['third', '3.'], ['fourth', '4.'], ['fifth', '5.'], ['last', 'letzten']
    ];
    var NTH_ALIASES = { '1st': 'first', '2nd': 'second', '3rd': 'third', '4th': 'fourth', '5th': 'fifth' };
    var RULE_KINDS = [
        ['weekly', 'Jede Woche'],
        ['interval', 'Alle 2 (oder mehr) Wochen'],
        ['monthly', 'Einmal im Monat'],
        ['dates', 'Einzelne Daten'],
        ['raw', 'Freie Regel (englisch)']
    ];

    var $ = function (id) { return document.getElementById(id); };
    var state = emptyState();
    var holidayCache = {};
    var knownHolidays = {};  // date -> holiday (from /feiertage) of the shown years
    var gemeinden = [];
    var baseline = null;      // events of the loaded config (mode "aendern")
    var lastPreview = null;
    var previewTimer = null;
    var previewSeq = 0;
    var captchaWidget = null;
    var nextId = 1;

    // ---------- helpers ----------

    function esc(s) {
        return String(s === undefined || s === null ? '' : s).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '\'': '&#39;' }[c];
        });
    }
    function pad(n) { return (n < 10 ? '0' : '') + n; }
    function parseIso(iso) {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
        return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null;
    }
    function weekdayOf(iso) {
        var d = parseIso(iso);
        return d ? (d.getDay() + 6) % 7 : null;
    }
    function fmt(iso) {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
        return m ? m[3] + '.' + m[2] + '.' + m[1] : iso;
    }
    function slugify(name) {
        return name.toLowerCase().replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue')
            .normalize('NFKD').replace(/[̀-ͯ]/g, '')
            .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    }
    function yamlStr(s) {
        s = String(s);
        // plain scalars only for simple text, everything else as JSON string (valid YAML)
        if (/^[A-Za-z0-9ÄÖÜäöüéèà][^:#\n"'{}\[\]]*$/.test(s) && !/\s$/.test(s) &&
            !/^(true|false|yes|no|on|off|null|~)$/i.test(s)) {
            return s;
        }
        return JSON.stringify(s);
    }
    function comment(text) {
        text = (text || '').replace(/\s+/g, ' ').trim();
        return text ? ' # ' + text : '';
    }

    // a line «2027-03-30 # Ersatz», «30.03.2027 Ersatz» or «30.3.27 – Ersatz» → {date, comment}
    function parseDateLine(line) {
        var m = /^\s*(\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.\d{2,4})\s*(?:[#–—-]\s*)?(.*)$/.exec(line);
        if (!m) { return null; }
        var date = m[1];
        if (date.indexOf('.') > 0) {
            var p = date.split('.');
            var y = p[2].length === 2 ? '20' + p[2] : p[2];
            date = y + '-' + pad(+p[1]) + '-' + pad(+p[0]);
        }
        var d = parseIso(date);
        if (!d || d.getMonth() + 1 !== +date.slice(5, 7)) { return null; }
        return { date: date, comment: m[2].trim() };
    }
    function parseLines(text, allowRules) {
        var items = [];
        var errors = [];
        (text || '').split('\n').forEach(function (line) {
            if (!line.trim()) { return; }
            var d = parseDateLine(line);
            if (d) {
                items.push(d);
            } else if (allowRules) {
                var parts = line.split(' # ');
                items.push({ rule: parts[0].trim(), comment: (parts[1] || '').trim() });
            } else {
                errors.push(line.trim());
            }
        });
        return { items: items, errors: errors };
    }
    function linesText(items) {
        return items.map(function (i) {
            return (i.date ? fmt(i.date) : i.rule) + (i.comment ? (i.date ? ' ' : ' # ') + i.comment : '');
        }).join('\n');
    }

    function emptyState() {
        var year = new Date().getFullYear() + (new Date().getMonth() >= 8 ? 1 : 0);
        return {
            mode: 'neu', loaded: null, name: '', region: '', regionTouched: false, zip: '', kanton: 'ZH',
            start: year + '-01-01', end: year + '-12-31', areas: '', notes: [], cache: null,
            // further metadata of the region that the editor keeps as it is (bfs, area_type, places, holidays)
            meta: {},
            collections: [], holidays: {}, loadedYears: [], exclude: '',
            // `holidays` in exclude: all holidays of the region (canton or `holidays` of the config)
            allHolidays: true,
            url: '', note: '', rolle: '', person: ''
        };
    }
    function newCollection(type) {
        return {
            id: nextId++, type: type, area: '', station: '', description: '', zip: '',
            locked: false, rules: [newRule('weekly')], exclude: '',
            // holiday_replacement: '' (none), a rule like 'next day', or 'custom' (mapping from the config)
            replacement: '', replacementMap: null
        };
    }

    // choices for holiday_replacement (the rules of openerzpy/parse/parse_config.py)
    var REPLACEMENTS = [['', 'kein Ersatz'], ['next day', 'am nächsten Tag'], ['previous day', 'am Tag davor']];
    ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'].forEach(function (w, i) {
        REPLACEMENTS.push(['next ' + w, 'am nächsten ' + WEEKDAYS[i]]);
    });
    ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'].forEach(function (w, i) {
        REPLACEMENTS.push(['previous ' + w, 'am ' + WEEKDAYS[i] + ' davor']);
    });

    function replacementOptions(c) {
        var opts = REPLACEMENTS.slice();
        if (c.replacementMap) { opts.push(['custom', 'eigene Zuordnung (aus der Config)']); }
        if (c.replacement && c.replacement !== 'custom' &&
            !opts.some(function (o) { return o[0] === c.replacement; })) {
            opts.push([c.replacement, c.replacement]);  // e.g. a fixed date for all holidays
        }
        return opts.map(function (o) {
            return '<option value="' + esc(o[0]) + '"' + (o[0] === c.replacement ? ' selected' : '') + '>' + esc(o[1]) + '</option>';
        }).join('');
    }

    function replacementLines(c) {
        if (c.replacement === 'custom' && c.replacementMap) {
            return ['holiday_replacement:'].concat(Object.keys(c.replacementMap).map(function (k) {
                var name = /^\d{4}-\d{2}-\d{2}$/.test(k) && knownHolidays[k] ? knownHolidays[k].name : '';
                return '  ' + yamlStr(k) + ': ' + yamlStr(String(c.replacementMap[k])) + comment(name);
            }));
        }
        return c.replacement && c.replacement !== 'custom' ? ['holiday_replacement: ' + yamlStr(c.replacement)] : [];
    }
    function newRule(kind) {
        return {
            id: nextId++, kind: kind, weekday: 0, nth: 'first', weeks: 2,
            from: '', until: '', start: '', dates: '', text: '', comment: ''
        };
    }

    // ---------- rules: model <-> text ----------

    function ruleText(r) {
        var range = (r.from ? ' starting ' + r.from : '') + (r.until ? ' until ' + r.until : '');
        if (r.kind === 'weekly') {
            return range ? 'every ' + WEEKDAYS_EN[r.weekday] + range : 'weekly every ' + WEEKDAYS_EN[r.weekday];
        }
        if (r.kind === 'interval') {
            if (!r.start) { return null; }
            return 'every ' + r.weeks + ' weeks on ' + WEEKDAYS_EN[weekdayOf(r.start)] + ' starting ' + r.start +
                (r.until ? ' until ' + r.until : '');
        }
        if (r.kind === 'monthly') {
            return 'every ' + r.nth + ' ' + WEEKDAYS_EN[r.weekday] + ' of the month' + range;
        }
        if (r.kind === 'raw') { return r.text.trim() || null; }
        return null;
    }

    var WD = '(monday|tuesday|wednesday|thursday|friday|saturday|sunday)';
    var RANGE = '(?: (?:starting|from) (\\d{4}-\\d{2}-\\d{2}))?(?: until (\\d{4}-\\d{2}-\\d{2}))?';
    var RE_WEEKLY = new RegExp('^(?:weekly )?every ' + WD + RANGE + '$', 'i');
    var RE_INTERVAL = new RegExp('^every (other|(\\d+) weeks on) ' + WD + ' (?:starting|from) (\\d{4}-\\d{2}-\\d{2})' +
        '(?: until (\\d{4}-\\d{2}-\\d{2}))?$', 'i');
    var RE_MONTHLY = new RegExp('^every (first|second|third|fourth|fifth|last|1st|2nd|3rd|4th|5th) ' + WD +
        ' of the month' + RANGE + '$', 'i');

    function wdIndex(name) { return WEEKDAYS_EN.indexOf(name.charAt(0).toUpperCase() + name.slice(1).toLowerCase()); }

    // a schedule entry of an existing config → rule (dates are collected separately)
    function parseRule(text, cmt) {
        var r, m;
        if ((m = RE_WEEKLY.exec(text))) {
            r = newRule('weekly');
            r.weekday = wdIndex(m[1]);
            r.from = m[2] || '';
            r.until = m[3] || '';
        } else if ((m = RE_INTERVAL.exec(text)) && weekdayOf(m[4]) === wdIndex(m[3])) {
            r = newRule('interval');
            r.weeks = m[2] ? +m[2] : 2;
            r.start = m[4];
            r.until = m[5] || '';
        } else if ((m = RE_MONTHLY.exec(text))) {
            r = newRule('monthly');
            r.nth = NTH_ALIASES[m[1].toLowerCase()] || m[1].toLowerCase();
            r.weekday = wdIndex(m[2]);
            r.from = m[3] || '';
            r.until = m[4] || '';
        } else {
            r = newRule('raw');
            r.text = text;
        }
        r.comment = cmt || '';
        return r;
    }

    // ---------- YAML ----------

    function scheduleLines(col) {
        var lines = [];
        col.rules.forEach(function (r) {
            if (r.kind === 'dates') {
                parseLines(r.dates).items.forEach(function (i) { lines.push(i.date + comment(i.comment)); });
                return;
            }
            var t = ruleText(r);
            if (t) { lines.push(yamlStr(t) + comment(r.comment)); }
        });
        return lines;
    }

    // holiday of the region: of the canton, or listed in `holidays` of the config (e.g. districts of Aargau)
    function isRegionHoliday(d) {
        var h = knownHolidays[d];
        if (!h) { return false; }
        var names = (state.meta || {}).holidays;
        return names ? names.indexOf(h.name) >= 0 : h.default;
    }

    // excluded dates; with `holidays` only the ones that are not holidays of the region
    function holidayExcludes() {
        return Object.keys(state.holidays).sort().filter(function (d) {
            return state.holidays[d].checked && d >= state.start && d <= state.end &&
                !(state.allHolidays && isRegionHoliday(d));
        }).map(function (d) { return d + comment(state.holidays[d].name); });
    }

    function buildYaml() {
        var out = [];
        state.notes.forEach(function (n) { out.push('#' + (n ? ' ' + n : '')); });
        out.push('region: ' + yamlStr(state.region || 'neue-gemeinde'));
        // metadata of the region (website, PDF calendar, holidays)
        out.push('name: ' + yamlStr(state.name.trim() || state.region || 'Neue Gemeinde'));
        out.push('canton: ' + state.kanton);
        var meta = state.meta || {};  // drafts saved before the metadata existed
        var bfs = meta.bfs || bfsOf(state.name, state.kanton);
        if (bfs) { out.push('bfs: ' + bfs); }
        if ((state.areas || '').trim()) { out.push('area_label: ' + yamlStr(state.areas.trim())); }
        if (meta.area_type) { out.push('area_type: ' + meta.area_type); }
        if (meta.places && meta.places.length) {
            out.push('places: ' + JSON.stringify(meta.places));
        }
        if (meta.holidays && meta.holidays.length) {
            out.push('holidays: ' + JSON.stringify(meta.holidays));
        }
        if (/^\d{4}$/.test(state.zip)) { out.push('zip: ' + state.zip); }
        out.push('start_date: ' + state.start);
        out.push('end_date: ' + state.end);
        out.push('status: done');
        if (state.cache) {
            out.push('cache:');
            Object.keys(state.cache).forEach(function (k) { out.push('  ' + k + ': ' + yamlStr(state.cache[k])); });
        }
        out.push('', 'collections:');
        var order = [];
        state.collections.forEach(function (c) { if (order.indexOf(c.type) < 0) { order.push(c.type); } });
        order.forEach(function (type) {
            var cols = state.collections.filter(function (c) { return c.type === type; });
            if (cols[0].locked) {
                out.push('  ' + type + ': ~');
                return;
            }
            out.push('  ' + type + ':');
            cols.forEach(function (c) {
                var first = true;
                var item = function (line) { out.push((first ? '    - ' : '      ') + line); first = false; };
                if (c.area.trim()) { item('area: ' + yamlStr(c.area.trim())); }
                if (c.station.trim()) { item('station: ' + yamlStr(c.station.trim())); }
                if (c.description.trim()) { item('description: ' + yamlStr(c.description.trim())); }
                if (/^\d{4}$/.test(c.zip)) { item('zip: ' + c.zip); }
                item('schedule:');
                scheduleLines(c).forEach(function (l) { out.push('        - ' + l); });
                replacementLines(c).forEach(function (l) { out.push('      ' + l); });
                var ex = parseLines(c.exclude, true).items;
                if (ex.length) {
                    out.push('      exclude:');
                    ex.forEach(function (i) {
                        out.push('        - ' + (i.date || yamlStr(i.rule)) + comment(i.comment));
                    });
                }
            });
        });
        var global = (state.allHolidays ? ['holidays # alle Feiertage der Gemeinde'] : []).concat(holidayExcludes());
        parseLines(state.exclude, true).items.forEach(function (i) {
            global.push((i.date || yamlStr(i.rule)) + comment(i.comment));
        });
        if (global.length) {
            out.push('', 'exclude:');
            global.forEach(function (l) { out.push('  - ' + l); });
        }
        return out.join('\n') + '\n';
    }

    // ---------- loading an existing config ----------

    function fromConfig(data) {
        var cfg = data.config;
        var cmts = data.kommentare || {};
        var s = emptyState();
        s.mode = 'aendern';
        s.loaded = data.region;
        s.name = data.name;
        s.region = data.region;
        s.regionTouched = true;
        s.zip = cfg.zip ? String(cfg.zip) : '';
        var g = findGemeinde(data.region);
        s.name = cfg.name || data.name;
        s.kanton = cfg.canton || (g && g.kanton) || 'ZH';
        s.areas = cfg.area_label || '';
        ['bfs', 'area_type', 'places', 'holidays'].forEach(function (k) { if (cfg[k]) { s.meta[k] = cfg[k]; } });
        s.start = String(cfg.start_date);
        s.end = String(cfg.end_date);
        s.notes = data.notizen || [];
        s.cache = cfg.cache || null;
        Object.keys(cfg.collections || {}).forEach(function (type) {
            var cols = cfg.collections[type];
            if (!cols) {
                var locked = newCollection(type);
                locked.locked = true;
                locked.rules = [];
                s.collections.push(locked);
                return;
            }
            cols.forEach(function (c) {
                var col = newCollection(type);
                col.area = c.area ? String(c.area) : '';
                col.station = c.station || '';
                col.description = c.description || '';
                col.zip = c.zip ? String(c.zip) : '';
                var hr = c.holiday_replacement;
                if (hr && typeof hr === 'object') {
                    col.replacement = 'custom';
                    col.replacementMap = hr;
                } else {
                    col.replacement = hr ? String(hr) : '';
                }
                col.rules = [];
                var dates = [];
                (c.schedule || []).forEach(function (entry) {
                    entry = String(entry);
                    if (/^\d{4}-\d{2}-\d{2}$/.test(entry)) {
                        dates.push({ date: entry, comment: cmts[entry] || '' });
                    } else {
                        col.rules.push(parseRule(entry, cmts[entry]));
                    }
                });
                if (dates.length) {
                    var r = newRule('dates');
                    r.dates = linesText(dates);
                    col.rules.push(r);
                }
                col.exclude = linesText((c.exclude || []).map(function (e) {
                    e = String(e);
                    return /^\d{4}-\d{2}-\d{2}$/.test(e) ? { date: e, comment: cmts[e] || '' } :
                        { rule: e, comment: cmts[e] || '' };
                }));
                s.collections.push(col);
            });
        });
        // global exclusions: holidays become checkboxes, the rest stays as text.
        // Holidays of the loaded years that are not excluded stay unchecked.
        for (var y = parseInt(s.start, 10); y <= parseInt(s.end, 10); y++) { s.loadedYears.push(y); }
        var rest = [];
        s.allHolidays = false;
        (cfg.exclude || []).forEach(function (e) {
            e = String(e);
            if (e.trim().toLowerCase() === 'holidays') {
                s.allHolidays = true;
            } else if (/^\d{4}-\d{2}-\d{2}$/.test(e)) {
                s.holidays[e] = { name: cmts[e] || '', checked: true, fromFile: true };
            } else {
                rest.push({ rule: e, comment: cmts[e] || '' });
            }
        });
        s.exclude = linesText(rest);
        return s;
    }

    // BFS number of the municipality with this name (and canton), from the research list
    function bfsOf(name, kanton) {
        var matches = gemeinden.filter(function (g) { return g.name === String(name).trim() && g.bfs; });
        if (matches.length > 1) {
            matches = matches.filter(function (g) { return g.kanton === kanton; });
        }
        return matches.length === 1 ? matches[0].bfs : null;
    }

    function findGemeinde(region) {
        for (var i = 0; i < gemeinden.length; i++) {
            if (gemeinden[i].region === region) { return gemeinden[i]; }
        }
        return null;
    }

    // ---------- holidays ----------

    function years() {
        var a = parseInt(state.start, 10);
        var b = parseInt(state.end, 10);
        var list = [];
        for (var y = a; y <= b && list.length < 3; y++) { list.push(y); }
        return list;
    }

    function loadHolidays() {
        var wanted = years();
        return Promise.all(wanted.map(function (y) {
            var key = y + '-' + state.kanton;
            if (holidayCache[key]) { return holidayCache[key]; }
            holidayCache[key] = fetch(API + '/feiertage?jahr=' + y + '&kanton=' + state.kanton)
                .then(function (r) { return r.json(); });
            return holidayCache[key];
        })).then(function (lists) {
            var known = {};
            lists.forEach(function (list) {
                list.forEach(function (h) {
                    known[h.date] = h;
                    var current = state.holidays[h.date];
                    if (!current) {
                        // in a loaded config, only the excluded dates are checked (new years: default)
                        var loaded = (state.loadedYears || []).indexOf(parseInt(h.date, 10)) >= 0;
                        state.holidays[h.date] = { name: h.name, checked: !loaded && h.default };
                    } else if (!current.name || current.fromFile) {
                        current.name = current.name || h.name;
                    }
                });
            });
            // other dates from the loaded file stay in the list (e.g. 24.12.)
            knownHolidays = known;
            renderHolidays(known);
            update();
        }).catch(function () { renderHolidays({}); });
    }

    function renderHolidays(known) {
        $('ed-all-holidays').checked = !!state.allHolidays;
        var dates = Object.keys(state.holidays).sort().filter(function (d) {
            return d >= state.start && d <= state.end;
        });
        $('ed-holidays').innerHTML = dates.length ? dates.map(function (d) {
            var h = state.holidays[d];
            var isHoliday = !!known[d];
            // covered by `holidays`: always excluded
            var covered = state.allHolidays && isRegionHoliday(d);
            return '<label class="ed-holiday' + (isHoliday && !isRegionHoliday(d) ? ' ed-holiday--other' : '') + '">' +
                '<input type="checkbox" data-holiday="' + d + '"' + (h.checked || covered ? ' checked' : '') +
                (covered ? ' disabled' : '') + '>' +
                '<span class="ed-holiday__date">' + WEEKDAYS_SHORT[weekdayOf(d)] + ' ' + fmt(d) + '</span>' +
                '<span>' + esc(h.name || 'Ausnahme') + '</span></label>';
        }).join('') : '<p class="hint">Keine Feiertage im gewählten Zeitraum.</p>';
    }

    // ---------- rendering ----------

    function typeOptions(selected, lockedTypes) {
        return Object.keys(TYPES).map(function (t) {
            var disabled = lockedTypes.indexOf(t) >= 0 && t !== selected;
            return '<option value="' + t + '"' + (t === selected ? ' selected' : '') + (disabled ? ' disabled' : '') + '>' +
                esc(TYPES[t]) + (disabled ? ' (aus Datenquelle)' : '') + '</option>';
        }).join('');
    }
    function lockedTypes() {
        return state.collections.filter(function (c) { return c.locked; }).map(function (c) { return c.type; });
    }
    function weekdaySelect(r, field) {
        return '<select data-rule-field="' + field + '" aria-label="Wochentag">' + WEEKDAYS.map(function (w, i) {
            return '<option value="' + i + '"' + (+r[field] === i ? ' selected' : '') + '>' + w + '</option>';
        }).join('') + '</select>';
    }
    function rangeFields(r) {
        return '<span class="ed-range"><label>von <input type="date" data-rule-field="from" value="' + esc(r.from) +
            '"></label> <label>bis <input type="date" data-rule-field="until" value="' + esc(r.until) + '"></label></span>';
    }

    function ruleBody(r) {
        if (r.kind === 'weekly') {
            return '<span>jeden</span>' + weekdaySelect(r, 'weekday') + rangeFields(r) +
                '<p class="hint">Ohne «von/bis» gilt die Regel im ganzen Zeitraum.</p>';
        }
        if (r.kind === 'interval') {
            var wd = weekdayOf(r.start);
            return '<span>alle</span><input type="number" min="2" max="8" data-rule-field="weeks" value="' + r.weeks +
                '" class="ed-num" aria-label="Anzahl Wochen"><span>Wochen, erster Termin</span>' +
                '<input type="date" data-rule-field="start" value="' + esc(r.start) + '" aria-label="Erster Termin">' +
                '<label class="ed-range">bis <input type="date" data-rule-field="until" value="' + esc(r.until) + '"></label>' +
                '<p class="hint" data-weekday-hint>' + (wd === null ? 'Wähle das Datum des ersten Termins.' :
                    'Immer am ' + WEEKDAYS[wd] + '.') + '</p>';
        }
        if (r.kind === 'monthly') {
            return '<span>jeden</span><select data-rule-field="nth" aria-label="Woche im Monat">' + NTH.map(function (n) {
                return '<option value="' + n[0] + '"' + (r.nth === n[0] ? ' selected' : '') + '>' + n[1] + '</option>';
            }).join('') + '</select>' + weekdaySelect(r, 'weekday') + '<span>im Monat</span>' + rangeFields(r);
        }
        if (r.kind === 'dates') {
            var errs = parseLines(r.dates).errors;
            return '<textarea rows="3" data-rule-field="dates" placeholder="Ein Datum pro Zeile, z.B.&#10;30.03.2027 Ersatz für Ostermontag">' +
                esc(r.dates) + '</textarea><p class="hint ed-line-errors">' +
                (errs.length ? 'Kein gültiges Datum: ' + esc(errs.join(', ')) : '') + '</p>';
        }
        return '<input type="text" data-rule-field="text" value="' + esc(r.text) + '" class="ed-wide" spellcheck="false" ' +
            'placeholder="z.B. every 1st and 3rd Monday in Jan" aria-label="Regel">' +
            '<p class="hint">Englische Regel, wie sie die Bibliothek <a href="https://github.com/kvh/recurrent" rel="noopener">recurrent</a> versteht. Prüfe das Ergebnis in der Vorschau.</p>';
    }

    function renderCollections() {
        var locked = lockedTypes();
        $('ed-collections').innerHTML = state.collections.map(function (c, ci) {
            if (c.locked) {
                return '<div class="ed-col ed-col--locked t-' + c.type + '"><div class="ed-col__head">' +
                    '<span class="ed-dot"></span><strong>' + esc(TYPES[c.type] || c.type) + '</strong></div>' +
                    '<p class="hint">Diese Termine stammen automatisch aus der Datenquelle der Gemeinde und lassen sich hier nicht ändern.</p></div>';
            }
            return '<div class="ed-col t-' + c.type + '" data-col="' + ci + '">' +
                '<div class="ed-col__head"><span class="ed-dot"></span>' +
                '<div class="select select--small"><select data-col-field="type" aria-label="Abfallart">' +
                typeOptions(c.type, locked) + '</select></div>' +
                '<input type="text" data-col-field="area" value="' + esc(c.area) + '" placeholder="Gebiet (optional)" ' +
                'aria-label="Gebiet" class="ed-area">' +
                '<button type="button" class="ed-icon" data-action="remove-col" aria-label="Abfallart entfernen" title="Entfernen">✕</button></div>' +
                c.rules.map(function (r, ri) {
                    return '<div class="ed-rule" data-rule="' + ri + '"><div class="ed-rule__kind">' +
                        '<select data-rule-field="kind" aria-label="Art der Regel">' + RULE_KINDS.map(function (k) {
                            return '<option value="' + k[0] + '"' + (r.kind === k[0] ? ' selected' : '') + '>' + k[1] + '</option>';
                        }).join('') + '</select>' +
                        '<button type="button" class="ed-icon" data-action="remove-rule" aria-label="Regel entfernen" title="Entfernen">✕</button></div>' +
                        '<div class="ed-rule__body">' + ruleBody(r) + '</div>' +
                        (r.kind === 'dates' ? '' : '<input type="text" class="ed-comment" data-rule-field="comment" value="' +
                            esc(r.comment) + '" placeholder="Kommentar (optional)" aria-label="Kommentar">') +
                        '</div>';
                }).join('') +
                '<div class="ed-col__actions">' +
                '<button type="button" class="oe-btn oe-btn--ghost oe-btn--small" data-action="add-rule">+ Regel</button>' +
                '<button type="button" class="oe-btn oe-btn--ghost oe-btn--small" data-action="add-dates">+ Einzelne Daten</button>' +
                '</div>' +
                '<div class="field ed-col__replacement"><label>Ersatztermin, wenn die Abfuhr auf einen Feiertag fällt</label>' +
                '<div class="select select--small"><select data-col-field="replacement">' + replacementOptions(c) + '</select></div>' +
                '<p class="hint">Sonntage und Feiertage werden übersprungen. Einzelne abweichende Ersatzdaten trägst du als Datum ein.</p></div>' +
                '<details class="ed-col__more"' + (c.exclude || c.station || c.description ? ' open' : '') + '>' +
                '<summary>Ausnahmen und weitere Angaben</summary>' +
                '<div class="field"><label>Ausnahmen nur für diese Abfallart</label>' +
                '<textarea rows="2" data-col-field="exclude" placeholder="Ein Datum pro Zeile">' + esc(c.exclude) + '</textarea></div>' +
                '<div class="ed-grid"><div class="field"><label>Ort / Sammelstelle</label>' +
                '<input type="text" data-col-field="station" value="' + esc(c.station) + '" placeholder="z.B. Werkhof, Dorfstrasse 1"></div>' +
                '<div class="field"><label>Beschreibung</label>' +
                '<input type="text" data-col-field="description" value="' + esc(c.description) + '"></div></div>' +
                '</details></div>';
        }).join('') || '<p class="hint">Noch keine Abfallart erfasst.</p>';

        var used = state.collections.map(function (c) { return c.type; });
        var next = Object.keys(TYPES).filter(function (t) { return used.indexOf(t) < 0 && locked.indexOf(t) < 0; })[0];
        $('ed-add-type').innerHTML = typeOptions(next || 'waste', locked);
    }

    function renderFields() {
        document.querySelector('input[name="ed-mode"][value="' + state.mode + '"]').checked = true;
        $('ed-load-field').hidden = state.mode !== 'aendern';
        $('ed-name').value = state.name;
        $('ed-region').value = state.region;
        $('ed-region').readOnly = state.mode === 'aendern';
        $('ed-zip').value = state.zip;
        $('ed-kanton').value = state.kanton;
        $('ed-start').value = state.start;
        $('ed-end').value = state.end;
        $('ed-areas').value = state.areas;
        $('ed-exclude').value = state.exclude;
        $('ed-url').value = state.url;
        $('ed-note').value = state.note;
        $('ed-rolle').value = state.rolle;
        $('ed-person').value = state.person;
        $('ed-load').value = state.loaded || '';
        renderYears();
    }

    function renderYears() {
        var y = new Date().getFullYear();
        $('ed-years').innerHTML = 'Ganzes Jahr: ' + [y, y + 1].map(function (yy) {
            return '<button type="button" class="ed-link" data-year="' + yy + '">' + yy + '</button>';
        }).join(' · ');
    }

    function renderAll() {
        renderFields();
        renderCollections();
        loadHolidays();
    }

    // ---------- preview ----------

    function update() {
        var yaml = buildYaml();
        $('ed-yaml').textContent = yaml;
        var errs = parseLines(state.exclude, true).items.filter(function (i) { return i.rule && !/^(every |holidays$)/i.test(i.rule); });
        document.querySelector('[data-errors="exclude"]').textContent = errs.length ?
            'Kein gültiges Datum: ' + errs.map(function (i) { return i.rule; }).join(', ') : '';
        saveDraft();
        clearTimeout(previewTimer);
        $('ed-preview-state').textContent = 'wird berechnet …';
        previewTimer = setTimeout(function () { preview(yaml); }, 500);
    }

    function preview(yaml) {
        var seq = ++previewSeq;
        fetch(API + '/preview', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ yaml: yaml })
        }).then(function (r) { return r.json(); }).then(function (data) {
            if (seq !== previewSeq) { return; }
            $('ed-preview-state').textContent = '';
            if (!data.ok) {
                $('ed-preview-error').textContent = data.error;
                $('ed-preview-error').hidden = false;
                return;
            }
            $('ed-preview-error').hidden = true;
            lastPreview = data;
            if (state.mode === 'aendern' && baseline === null) { baseline = data.events; }
            renderPreview(data);
        }).catch(function () {
            if (seq !== previewSeq) { return; }
            $('ed-preview-state').textContent = '';
            $('ed-preview-error').textContent = 'Die Vorschau ist im Moment nicht erreichbar.';
            $('ed-preview-error').hidden = false;
        });
    }

    function key(e) { return e.date + '|' + e.waste_type + '|' + e.area; }

    function renderPreview(data) {
        var counts = {};
        data.events.forEach(function (e) { counts[e.waste_type] = (counts[e.waste_type] || 0) + 1; });
        var html = '<p><strong>' + data.count + ' Termine</strong> vom ' + fmt(state.start) + ' bis ' + fmt(state.end) + '</p>' +
            '<ul class="ed-counts">' + Object.keys(counts).map(function (t) {
                return '<li class="t-' + t + '"><span class="ed-dot"></span>' + esc(TYPES[t] || t) + ' <strong>' + counts[t] + '</strong></li>';
            }).join('') + '</ul>';

        var added = {};
        var removed = [];
        if (baseline) {
            var before = {};
            baseline.forEach(function (e) { before[key(e)] = true; });
            var now = {};
            data.events.forEach(function (e) {
                now[key(e)] = true;
                if (!before[key(e)]) { added[key(e)] = true; }
            });
            removed = baseline.filter(function (e) { return !now[key(e)]; });
            var nAdded = Object.keys(added).length;
            html += '<p class="ed-diff">' + (nAdded || removed.length ?
                'Gegenüber heute: <span class="ed-plus">+' + nAdded + '</span> neue, <span class="ed-minus">−' +
                removed.length + '</span> entfallene Termine' : 'Noch keine Änderungen gegenüber heute.') + '</p>';
        }
        var sundays = data.events.filter(function (e) { return weekdayOf(e.date) === 6; });
        if (sundays.length) {
            html += '<p class="mm-error">' + sundays.length + ' Termin(e) an einem Sonntag – stimmt das?</p>';
        }
        var empty = state.collections.filter(function (c) {
            return !c.locked && !data.events.some(function (e) {
                return e.waste_type === c.type && e.area === c.area.trim().toLowerCase();
            });
        });
        if (empty.length) {
            html += '<p class="mm-error">Keine Termine für: ' + empty.map(function (c) {
                return esc(TYPES[c.type] + (c.area ? ' (' + c.area + ')' : ''));
            }).join(', ') + '</p>';
        }
        $('ed-summary').innerHTML = html;

        $('ed-excluded').innerHTML = data.excluded.length ? '<details class="ed-excluded" open><summary>' +
            data.excluded.length + ' Termine fallen wegen Feiertagen oder Ausnahmen aus</summary>' +
            '<p class="hint">Gibt es ein Ersatzdatum? Dann trage es hier ein.</p><ul>' +
            data.excluded.map(function (e, i) {
                var h = state.holidays[e.date];
                var replacement = replacementFor(e);
                return '<li><span>' + WEEKDAYS_SHORT[weekdayOf(e.date)] + ' ' + fmt(e.date) + ' ' +
                    '<span class="t-' + e.waste_type + '"><span class="ed-dot"></span>' + esc(TYPES[e.waste_type] || e.waste_type) +
                    (e.area ? ' (' + esc(e.area) + ')' : '') + '</span>' +
                    (h && h.name ? ' <span class="muted">' + esc(h.name) + '</span>' : '') + '</span>' +
                    (replacement ? '<span class="ed-replaced">✓ Ersatz am ' + WEEKDAYS_SHORT[weekdayOf(replacement)] + ' ' +
                        fmt(replacement) + '</span>' :
                        '<span class="ed-replace"><input type="date" data-replace="' + i + '" aria-label="Ersatzdatum">' +
                        '<button type="button" class="oe-btn oe-btn--ghost oe-btn--small" data-replace-add="' + i + '">Ersatz</button></span>') +
                    '</li>';
            }).join('') + '</ul></details>' : '';

        var byMonth = {};
        data.events.forEach(function (e) { (byMonth[e.date.slice(0, 7)] = byMonth[e.date.slice(0, 7)] || []).push(e); });
        removed.forEach(function (e) {
            (byMonth[e.date.slice(0, 7)] = byMonth[e.date.slice(0, 7)] || []).push({
                date: e.date, waste_type: e.waste_type, area: e.area, removed: true
            });
        });
        $('ed-months').innerHTML = Object.keys(byMonth).sort().map(function (m) {
            var days = {};
            byMonth[m].forEach(function (e) { (days[e.date] = days[e.date] || []).push(e); });
            return '<details class="ed-month"><summary>' + MONTHS[+m.slice(5) - 1] + ' ' + m.slice(0, 4) +
                ' <span class="muted">(' + byMonth[m].filter(function (e) { return !e.removed; }).length + ')</span></summary><ul>' +
                Object.keys(days).sort().map(function (d) {
                    return '<li><span class="ed-day">' + WEEKDAYS_SHORT[weekdayOf(d)] + ' ' + fmt(d).slice(0, 6) + '</span>' +
                        days[d].map(function (e) {
                            var cls = e.removed ? ' ed-ev--removed' : (added[key(e)] ? ' ed-ev--added' : '');
                            return '<span class="ed-ev t-' + e.waste_type + cls + '"><span class="ed-dot"></span>' +
                                esc(TYPES[e.waste_type] || e.waste_type) + (e.area ? ' (' + esc(e.area) + ')' : '') + '</span>';
                        }).join('') + '</li>';
                }).join('') + '</ul></details>';
        }).join('');
    }

    // ---------- events ----------

    function onFieldInput(e) {
        var f = e.target.dataset.field;
        if (!f) { return; }
        state[f] = e.target.value;
        if (f === 'name' && state.mode === 'neu' && !state.regionTouched) {
            state.region = slugify(state.name);
            $('ed-region').value = state.region;
        }
        if (f === 'name' && state.mode === 'neu') {
            // known municipality: take over its canton (holidays)
            var known = gemeinden.filter(function (g) { return g.name === state.name.trim() && g.kanton; });
            if (known.length === 1 && known[0].kanton !== state.kanton) {
                state.kanton = known[0].kanton;
                $('ed-kanton').value = state.kanton;
                state.holidays = {};
                loadHolidays();
            }
        }
        if (f === 'region') {
            state.regionTouched = true;
        }
        if (f === 'start' || f === 'end' || f === 'kanton') {
            if (f === 'kanton' && state.mode === 'neu') {
                state.holidays = {};
            }
            loadHolidays();
            return;
        }
        update();
    }

    function collectionOf(el) {
        var node = el.closest('[data-col]');
        return node ? state.collections[+node.dataset.col] : null;
    }
    function ruleOf(el, col) {
        var node = el.closest('[data-rule]');
        return node && col ? col.rules[+node.dataset.rule] : null;
    }

    function onCollectionsInput(e) {
        var col = collectionOf(e.target);
        if (!col) { return; }
        var t = e.target;
        if (t.dataset.colField) {
            col[t.dataset.colField] = t.value;
            if (t.dataset.colField === 'type' && e.type === 'change') { renderCollections(); }
            update();
            return;
        }
        var rule = ruleOf(t, col);
        var f = t.dataset.ruleField;
        if (!rule || !f) { return; }
        rule[f] = (f === 'weekday' || f === 'weeks') ? parseInt(t.value, 10) || 0 : t.value;
        if (f === 'kind' && e.type === 'change') {
            if (rule.kind === 'interval' && !rule.start) { rule.start = state.start; }
            renderCollections();
        }
        if (f === 'start') {
            var hint = t.closest('.ed-rule').querySelector('[data-weekday-hint]');
            var wd = weekdayOf(rule.start);
            if (hint) { hint.textContent = wd === null ? 'Wähle das Datum des ersten Termins.' : 'Immer am ' + WEEKDAYS[wd] + '.'; }
        }
        if (f === 'dates' && e.type === 'change') {
            var errs = parseLines(rule.dates).errors;
            t.parentNode.querySelector('.ed-line-errors').textContent = errs.length ? 'Kein gültiges Datum: ' + errs.join(', ') : '';
        }
        update();
    }

    function onCollectionsClick(e) {
        var btn = e.target.closest('[data-action]');
        if (!btn) { return; }
        var col = collectionOf(btn);
        var action = btn.dataset.action;
        if (action === 'remove-col') {
            state.collections.splice(state.collections.indexOf(col), 1);
        } else if (action === 'add-rule') {
            col.rules.push(newRule('weekly'));
        } else if (action === 'add-dates') {
            col.rules.push(newRule('dates'));
        } else if (action === 'remove-rule') {
            col.rules.splice(col.rules.indexOf(ruleOf(btn, col)), 1);
        }
        renderCollections();
        update();
    }

    function collectionFor(e) {
        return state.collections.filter(function (c) {
            return !c.locked && c.type === e.waste_type && c.area.trim().toLowerCase() === e.area;
        })[0];
    }

    // a single date of the collection whose comment says «Ersatz für <holiday or date>»
    function replacementFor(e) {
        var col = collectionFor(e);
        if (!col) { return null; }
        var h = state.holidays[e.date];
        var labels = [fmt(e.date), e.date];
        if (h && h.name) { labels.push(h.name); }
        var found = null;
        col.rules.forEach(function (r) {
            if (r.kind !== 'dates') { return; }
            parseLines(r.dates).items.forEach(function (i) {
                var c = (i.comment || '').toLowerCase();
                if (c.indexOf('ersatz') >= 0 && labels.some(function (l) { return c.indexOf(l.toLowerCase()) >= 0; })) {
                    found = found || i.date;
                }
            });
        });
        return found;
    }

    function addReplacement(i) {
        var e = lastPreview && lastPreview.excluded[i];
        var input = document.querySelector('[data-replace="' + i + '"]');
        var date = input && input.value;
        if (!e || !date) { input && input.focus(); return; }
        var col = collectionFor(e);
        if (!col) { return; }
        var rule = col.rules.filter(function (r) { return r.kind === 'dates'; })[0];
        if (!rule) {
            rule = newRule('dates');
            col.rules.push(rule);
        }
        var h = state.holidays[e.date];
        rule.dates = (rule.dates.trim() ? rule.dates.trim() + '\n' : '') + fmt(date) + ' Ersatz für ' +
            (h && h.name ? h.name : fmt(e.date));
        renderCollections();
        update();
    }

    function setMode(mode) {
        if (mode === state.mode) { return; }
        if (mode === 'neu') {
            state = emptyState();
            state.collections.push(newCollection('waste'));
            baseline = null;
            renderAll();
        } else {
            state.mode = 'aendern';
            renderFields();
            $('ed-load').focus();
        }
    }

    function loadRegion(region) {
        if (!region) { return; }
        $('ed-preview-state').textContent = 'wird geladen …';
        fetch(API + '/regionen/' + encodeURIComponent(region)).then(function (r) { return r.json(); }).then(function (data) {
            if (!data.config) { throw new Error(data.error); }
            if (!data.editierbar) {
                showError('Die Termine von ' + data.name + ' stammen automatisch aus einer Datenquelle und lassen sich hier nicht ändern. Bitte melde Fehler über das Formular.');
                return;
            }
            state = fromConfig(data);
            baseline = null;
            hideError();
            renderAll();
        }).catch(function (err) {
            showError('Die Gemeinde konnte nicht geladen werden' + (err && err.message ? ': ' + err.message : '.'));
        });
    }

    function showError(msg) {
        $('ed-error').textContent = msg;
        $('ed-error').hidden = false;
        $('ed-error').scrollIntoView({ block: 'nearest' });
    }
    function hideError() { $('ed-error').hidden = true; }

    function submit() {
        hideError();
        if (state.name.trim().length < 2) { return showError('Bitte gib den Namen der Gemeinde an.'); }
        if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(state.region)) {
            return showError('Das Kürzel darf nur Kleinbuchstaben, Ziffern und Bindestriche enthalten.');
        }
        if (!state.url.trim() && state.note.trim().length < 10) {
            return showError('Bitte gib einen Link zur Quelle an oder beschreibe in der Bemerkung, woher die Regeln stammen.');
        }
        if (!lastPreview || !lastPreview.count) {
            return showError('Die Vorschau enthält noch keine Termine.');
        }
        var btn = $('ed-submit');
        btn.disabled = true;
        btn.textContent = 'Wird gesendet …';
        fetch(API + '/pr', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                modus: state.mode, yaml: buildYaml(), gemeinde: state.name.trim(), gebiete: state.areas,
                quelle_url: state.url.trim(), bemerkung: state.note, name: state.person, rolle: state.rolle,
                website: $('ed-website').value,
                captcha: captchaWidget !== null && window.turnstile ? window.turnstile.getResponse(captchaWidget) : ''
            })
        }).then(function (r) {
            return r.json().catch(function () { return { ok: false, error: 'Unerwartete Antwort (' + r.status + ').' }; });
        }).then(function (data) {
            if (!data.ok) {
                if (captchaWidget !== null && window.turnstile) { window.turnstile.reset(captchaWidget); }
                return showError(data.error || 'Das hat nicht geklappt.');
            }
            localStorage.removeItem(DRAFT_KEY);
            $('ed-form').querySelectorAll('fieldset').forEach(function (f) { f.hidden = true; });
            var text = $('ed-done-text');
            text.textContent = 'Dein Vorschlag für ' + state.name + ' ist angekommen. ';
            if (data.pull && data.pull.number) {
                var a = document.createElement('a');
                a.href = data.pull.url;
                a.rel = 'noopener';
                a.textContent = 'Pull Request #' + data.pull.number + ' auf GitHub';
                text.appendChild(document.createTextNode('Du kannst den Stand im '));
                text.appendChild(a);
                text.appendChild(document.createTextNode(' verfolgen.'));
            }
            $('ed-done').hidden = false;
            $('ed-done').focus();
        }).catch(function () {
            showError('Der Vorschlag konnte nicht gesendet werden. Bitte versuche es später nochmals.');
        }).then(function () {
            btn.disabled = false;
            btn.textContent = 'Vorschlag senden';
        });
    }

    // ---------- draft ----------

    function saveDraft() {
        try {
            if (state.collections.length || state.name) {
                localStorage.setItem(DRAFT_KEY, JSON.stringify({ state: state, saved: Date.now() }));
            }
        } catch (e) { /* storage not available */ }
    }
    function offerDraft() {
        var draft = null;
        try { draft = JSON.parse(localStorage.getItem(DRAFT_KEY) || 'null'); } catch (e) { draft = null; }
        if (!draft || !draft.state) { return; }
        $('ed-draft-name').textContent = draft.state.name ? ' für ' + draft.state.name : '';
        $('ed-draft').hidden = false;
        $('ed-draft-restore').onclick = function () {
            state = draft.state;
            state.collections.forEach(function (c) {
                c.id = nextId++;
                c.rules.forEach(function (r) { r.id = nextId++; });
            });
            baseline = null;
            $('ed-draft').hidden = true;
            if (state.mode === 'aendern' && state.loaded) {
                // baseline: the current config
                fetch(API + '/regionen/' + encodeURIComponent(state.loaded)).then(function (r) { return r.json(); })
                    .then(function (data) {
                        var current = fromConfig(data);
                        var saved = state;
                        state = current;
                        var yaml = buildYaml();
                        state = saved;
                        return fetch(API + '/preview', {
                            method: 'POST', headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ yaml: yaml })
                        });
                    }).then(function (r) { return r.json(); })
                    .then(function (data) { baseline = data.events || null; renderAll(); })
                    .catch(function () { renderAll(); });
            } else {
                renderAll();
            }
        };
        $('ed-draft-discard').onclick = function () {
            localStorage.removeItem(DRAFT_KEY);
            $('ed-draft').hidden = true;
        };
    }

    // ---------- start ----------

    $('ed-kanton').innerHTML = CANTONS.map(function (c) { return '<option>' + c + '</option>'; }).join('');
    $('ed-form').addEventListener('input', onFieldInput);
    $('ed-form').addEventListener('change', function (e) {
        if (e.target.name === 'ed-mode') { setMode(e.target.value); }
        if (e.target.id === 'ed-load') { loadRegion(e.target.value); }
        if (e.target.dataset.holiday) {
            state.holidays[e.target.dataset.holiday].checked = e.target.checked;
            update();
        }
        if (e.target.id === 'ed-all-holidays') {
            state.allHolidays = e.target.checked;
            renderHolidays(knownHolidays);
            update();
        }
    });
    $('ed-collections').addEventListener('input', function (e) { e.stopPropagation(); onCollectionsInput(e); });
    $('ed-collections').addEventListener('change', function (e) { e.stopPropagation(); onCollectionsInput(e); });
    $('ed-collections').addEventListener('click', onCollectionsClick);
    $('ed-add').addEventListener('click', function () {
        state.collections.push(newCollection($('ed-add-type').value));
        renderCollections();
        update();
    });
    $('ed-years').addEventListener('click', function (e) {
        var y = e.target.dataset.year;
        if (!y) { return; }
        state.start = y + '-01-01';
        state.end = y + '-12-31';
        $('ed-start').value = state.start;
        $('ed-end').value = state.end;
        loadHolidays();
    });
    $('ed-excluded').addEventListener('click', function (e) {
        if (e.target.dataset.replaceAdd !== undefined) { addReplacement(+e.target.dataset.replaceAdd); }
    });
    $('ed-submit').addEventListener('click', submit);
    $('ed-copy').addEventListener('click', function () {
        if (navigator.clipboard) { navigator.clipboard.writeText(buildYaml()); }
    });

    fetch(API + '/config').then(function (r) {
        if (!r.ok) { throw new Error(r.status); }
        return r.json();
    }).then(function (c) {
        if (c.turnstile_site_key) {
            var s = document.createElement('script');
            s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
            s.async = true;
            s.onload = function () {
                /* global turnstile */
                captchaWidget = turnstile.render('#ed-captcha', { sitekey: c.turnstile_site_key, language: 'de' });
            };
            document.head.appendChild(s);
        }
        return fetch(API + '/gemeinden').then(function (r) { return r.json(); });
    }).then(function (list) {
        gemeinden = list.sort(function (a, b) { return a.name.localeCompare(b.name, 'de'); });
        $('ed-gemeinden').innerHTML = gemeinden.filter(function (g) { return g.status !== 'integriert'; }).map(function (g) {
            return '<option value="' + esc(g.name) + '">';
        }).join('');
        $('ed-load').innerHTML = '<option value="">Gemeinde wählen …</option>' +
            gemeinden.filter(function (g) { return g.region; }).map(function (g) {
                return '<option value="' + esc(g.region) + '"' + (g.editierbar ? '' : ' disabled') + '>' +
                    esc(g.name) + (g.editierbar ? '' : ' (automatisch)') + '</option>';
            }).join('');

        var params = new URLSearchParams(location.search);
        if (params.get('region')) {
            state.mode = 'aendern';
            renderFields();
            loadRegion(params.get('region'));
        } else {
            if (location.hash === '#laden') {
                state.mode = 'aendern';
            }
            if (params.get('gemeinde')) {
                state.name = params.get('gemeinde');
                state.region = slugify(state.name);
            }
            state.collections.push(newCollection('waste'));
            renderAll();
            offerDraft();
        }
    }).catch(function () {
        $('ed-offline').hidden = false;
        $('ed-form').hidden = true;
        $('ed-preview').hidden = true;
    });
}());
