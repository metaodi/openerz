/*
 * OpenERZ – Erklär- und Kalender-Webapp
 *
 * Plain JavaScript, no build step. Loads the data from the OpenERZ API
 * (https://openerz.metaodi.ch) and lets the user filter by region, area and
 * waste type. The selection is stored in the URL so it can be shared and is
 * used to build the calendar subscription links.
 */
(function () {
    'use strict';

    var DEFAULT_API = 'https://openerz.metaodi.ch';
    var LIST_PAGE = 20;
    var STORAGE_KEY = 'openerz:selection';

    // Display names and area hints of the regions (key = value of the `region` parameter).
    // Regions returned by the API but missing here are still shown with a generated name.
    var REGIONS = {
        'adliswil': { name: 'Adliswil' },
        'basel': { name: 'Basel', areas: 'Zone A–H' },
        'bassersdorf': { name: 'Bassersdorf' },
        'duebendorf': { name: 'Dübendorf', areas: 'Kehrichtkreise 1–4' },
        'embrach': { name: 'Embrach', areas: 'Ost und West' },
        'gossau-zh': { name: 'Gossau ZH', areas: 'Dorf und Aussenwachten' },
        'hombrechtikon': { name: 'Hombrechtikon' },
        'horgen': { name: 'Horgen', areas: 'Zone A–D' },
        'kilchberg': { name: 'Kilchberg', areas: 'Zone A und B' },
        'langnau': { name: 'Langnau a. A.' },
        'oberrieden': { name: 'Oberrieden' },
        'richterswil': { name: 'Richterswil', areas: 'Zone A und B' },
        'rueschlikon': { name: 'Rüschlikon', areas: 'Zone A und B' },
        'seon': { name: 'Seon' },
        'staefa': { name: 'Stäfa' },
        'stgallen': { name: 'St. Gallen', areas: 'Gebiete A–K, L Ost und L West' },
        'thalwil': { name: 'Thalwil', areas: 'Zone A–C' },
        'uetikon': { name: 'Uetikon am See' },
        'uster': { name: 'Uster', areas: 'Kehrichtkreise 1–4' },
        'waedenswil': { name: 'Wädenswil', areas: 'Zone A–D' },
        'wangen-bruttisellen': { name: 'Wangen-Brüttisellen' },
        'wetzikon': { name: 'Wetzikon', areas: 'Kreise 1–4' },
        'wiesendangen': { name: 'Wiesendangen', areas: 'Dorf und Aussenwachten' },
        'winterthur': { name: 'Winterthur', areas: 'A + B (Altstadt) und Tour 1–9' },
        'zurich': { name: 'Zürich', areas: 'nach Postleitzahl', zipAreas: true }
    };

    // Waste types in display order (key = value of the `types` parameter)
    var TYPES = {
        'waste': 'Kehricht',
        'organic': 'Grüngut',
        'paper': 'Altpapier',
        'cardboard': 'Karton',
        'metal': 'Metall',
        'incombustibles': 'Unbrennbares',
        'bulky_goods': 'Sperrgut',
        'special': 'Sonderabfall',
        'textile': 'Textilien',
        'chipping_service': 'Häckseldienst',
        'mobile': 'Mobiler Recyclinghof',
        'oekibus': 'Ökibus'
    };
    var TYPE_ORDER = Object.keys(TYPES);

    var WEEKDAYS_SHORT = ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'];
    var WEEKDAYS = ['Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag'];
    var MONTHS = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];

    var api = apiBase();
    var state = {
        regions: [],
        areas: [],
        areasStatus: 'idle',   // idle | loading | ok | error (request for the areas of the region)
        region: '',
        area: '',
        types: null,           // null = all types, otherwise a Set of selected types
        available: [],         // types present in the loaded data
        entries: [],           // all entries of region/area
        view: 'list',
        showPast: false,
        listLimit: LIST_PAGE,
        month: startOfMonth(today()),
        selectedDay: null,
        pdfArea: ''            // optional second area in the PDF
    };
    var cache = {};
    var loadToken = 0;
    var $ = function (id) { return document.getElementById(id); };

    document.addEventListener('DOMContentLoaded', init);

    /* ---------------- Init ---------------- */

    function init() {
        if (!$('filters')) { return; }
        readSelection();
        bindEvents();
        loadRegions().then(function () {
            if (state.region) {
                selectRegion(state.region, true);
            }
        });
    }

    // The API base can be overridden for local development, e.g. ?api=http://localhost:8080
    function apiBase() {
        var param = new URLSearchParams(location.search).get('api');
        if (param) {
            try {
                var u = new URL(param);
                if (['localhost', '127.0.0.1'].indexOf(u.hostname) >= 0) {
                    return u.origin;
                }
            } catch (e) { /* ignore invalid values */ }
        }
        return DEFAULT_API;
    }

    function readSelection() {
        var params = new URLSearchParams(location.search);
        if (!params.get('region')) {
            try {
                var stored = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null');
                if (stored && stored.region) {
                    params = new URLSearchParams(stored.query);
                }
            } catch (e) { /* ignore */ }
        }
        state.region = params.get('region') || '';
        state.area = (params.get('area') || '').toLowerCase();
        var types = params.getAll('types');
        state.types = types.length ? new Set(types) : null;
        state.view = params.get('view') === 'month' ? 'month' : 'list';
    }

    function writeSelection() {
        var params = new URLSearchParams();
        var apiOverride = new URLSearchParams(location.search).get('api');
        if (apiOverride) { params.set('api', apiOverride); }
        if (state.region) { params.set('region', state.region); }
        if (state.area) { params.set('area', state.area); }
        if (state.types) {
            sortTypes(Array.from(state.types)).forEach(function (t) { params.append('types', t); });
        }
        if (state.view === 'month') { params.set('view', 'month'); }
        var query = params.toString();
        history.replaceState(null, '', location.pathname + (query ? '?' + query : '') + location.hash);
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify({ region: state.region, query: query }));
        } catch (e) { /* private mode etc. */ }
    }

    function bindEvents() {
        $('region').addEventListener('change', function (e) {
            state.area = '';
            state.pdfArea = '';
            state.types = null;
            selectRegion(e.target.value, false);
        });
        $('area').addEventListener('change', function (e) {
            state.area = e.target.value;
            state.pdfArea = '';
            writeSelection();
            loadEntries();
        });
        $('pdf-area').addEventListener('change', function (e) {
            state.pdfArea = e.target.value;
            renderSubscribe();
        });
        $('types-all').addEventListener('click', function () {
            state.types = null;
            onTypesChanged();
        });
        $('types-none').addEventListener('click', function () {
            state.types = new Set();
            onTypesChanged();
        });
        $('tab-list').addEventListener('click', function () { setView('list'); });
        $('tab-month').addEventListener('click', function () { setView('month'); });
        $('show-past').addEventListener('change', function (e) {
            state.showPast = e.target.checked;
            state.listLimit = LIST_PAGE;
            renderList();
        });
        $('month-prev').addEventListener('click', function () { shiftMonth(-1); });
        $('month-next').addEventListener('click', function () { shiftMonth(1); });
        $('month-today').addEventListener('click', function () {
            state.month = startOfMonth(today());
            state.selectedDay = null;
            renderMonth();
        });
        $('copy-url').addEventListener('click', copyUrl);
        $('retry').addEventListener('click', function () { selectRegion(state.region, true); });
        $('sub-url').addEventListener('focus', function (e) { e.target.select(); });
    }

    /* ---------------- API ---------------- */

    function getJSON(path) {
        return fetch(api + path, { headers: { Accept: 'application/json' } }).then(function (res) {
            if (!res.ok) {
                throw new Error('HTTP ' + res.status);
            }
            return res.json();
        });
    }

    function loadRegions() {
        return getJSON('/api/parameter/regions')
            .then(function (data) { return data.result; })
            .catch(function () { return Object.keys(REGIONS); })
            .then(function (regions) {
                state.regions = regions.slice().sort(function (a, b) {
                    return regionName(a).localeCompare(regionName(b), 'de');
                });
                renderRegions();
            });
    }

    function selectRegion(region, keepSelection) {
        state.region = region;
        $('region').value = region;
        if (!keepSelection) {
            state.area = '';
        }
        state.entries = [];
        state.available = [];
        state.areas = [];
        state.areasStatus = region ? 'loading' : 'idle';
        writeSelection();
        renderAreas();
        updateVisibility();
        if (!region) {
            return;
        }
        var token = ++loadToken;
        getJSON('/api/parameter/areas?region=' + encodeURIComponent(region))
            .then(function (data) {
                return data.result.map(function (r) { return r.area; }).filter(Boolean);
            })
            .then(function (areas) {
                if (token !== loadToken) { return; }
                state.areasStatus = 'ok';
                state.areas = uniqueAreas(areas);
                if (state.area && state.areas.indexOf(state.area) < 0) {
                    state.area = '';
                }
                if (state.areas.length === 1) {
                    state.area = state.areas[0];
                }
                renderAreas();
                writeSelection();
                loadEntries();
            })
            .catch(function () {
                // do NOT treat a failed request as "no areas": the region might well have areas
                if (token !== loadToken) { return; }
                state.areasStatus = 'error';
                renderAreas();
                updateVisibility();
            });
    }

    function loadEntries() {
        updateVisibility();
        if (!state.region || state.areasStatus !== 'ok' || (state.areas.length && !state.area)) {
            return;
        }
        var params = new URLSearchParams({ region: state.region, lang: 'de', sort: 'date', limit: '5000' });
        if (state.area) { params.set('area', state.area); }
        var key = params.toString();
        var token = ++loadToken;

        setStatus('<span class="spinner"></span>Termine werden geladen …');
        var promise = cache[key] ? Promise.resolve(cache[key]) : getJSON('/api/calendar.json?' + key);
        promise.then(function (data) {
            if (token !== loadToken) { return; }
            cache[key] = data;
            state.entries = data.result || [];
            state.available = sortTypes(unique(state.entries.map(function (e) { return e.waste_type; })));
            state.listLimit = LIST_PAGE;
            state.selectedDay = null;
            setStatus('');
            renderAll();
        }).catch(function (err) {
            if (token !== loadToken) { return; }
            state.entries = [];
            state.available = [];
            renderAll();
            setStatus('Die Termine konnten nicht geladen werden (' + esc(err.message) + '). ' +
                'Bitte später nochmals versuchen – die Abo-URL unten funktioniert trotzdem.', true);
        });
    }

    /* ---------------- State helpers ---------------- */

    function onTypesChanged() {
        if (state.types && state.available.length &&
            state.available.every(function (t) { return state.types.has(t); }) &&
            state.types.size === state.available.length) {
            state.types = null;
        }
        state.listLimit = LIST_PAGE;
        writeSelection();
        renderTypes();
        renderResults();
        renderSubscribe();
    }

    function isTypeSelected(type) {
        return !state.types || state.types.has(type);
    }

    function toggleType(type) {
        if (!state.types) {
            state.types = new Set(state.available);
        }
        if (state.types.has(type)) {
            state.types.delete(type);
        } else {
            state.types.add(type);
        }
        onTypesChanged();
    }

    function filteredEntries() {
        return state.entries.filter(function (e) { return isTypeSelected(e.waste_type); });
    }

    function setView(view) {
        state.view = view;
        writeSelection();
        renderView();
    }

    function shiftMonth(delta) {
        state.month = new Date(state.month.getFullYear(), state.month.getMonth() + delta, 1);
        state.selectedDay = null;
        renderMonth();
    }

    /* ---------------- Rendering ---------------- */

    function renderAll() {
        updateVisibility();
        renderTypes();
        renderResults();
        renderSubscribe();
    }

    function updateVisibility() {
        var hasRegion = !!state.region;
        var areasOk = state.areasStatus === 'ok';
        var needsArea = areasOk && state.areas.length > 0 && !state.area;
        var ready = hasRegion && areasOk && !needsArea;
        $('area-field').hidden = !hasRegion;
        $('types-field').hidden = !ready || !state.available.length;
        $('results-content').hidden = !ready;
        $('empty-state').hidden = ready;
        var empty = $('empty-state');
        $('retry').hidden = state.areasStatus !== 'error';
        if (!hasRegion) {
            empty.querySelector('h3').textContent = 'Wähle zuerst deine Gemeinde';
            empty.querySelector('p').textContent = 'Danach siehst du hier alle kommenden Abfuhrtermine – als Liste oder im Monatskalender.';
        } else if (state.areasStatus === 'loading') {
            empty.querySelector('h3').textContent = 'Gebiete werden geladen …';
            empty.querySelector('p').textContent = 'Einen Moment bitte.';
        } else if (state.areasStatus === 'error') {
            empty.querySelector('h3').textContent = 'Keine Verbindung zum OpenERZ-API';
            empty.querySelector('p').textContent = 'Die Gebiete von ' + regionName(state.region) +
                ' konnten nicht geladen werden. Bitte versuche es später nochmals.';
        } else if (needsArea) {
            empty.querySelector('h3').textContent = 'Wähle jetzt dein Gebiet';
            empty.querySelector('p').textContent = regionName(state.region) + ' ist in mehrere Gebiete aufgeteilt. ' +
                'Welches deines ist, steht im Abfallkalender deiner Gemeinde.';
        }
        renderApiExample();
    }

    function renderRegions() {
        var select = $('region');
        var options = '<option value="">Gemeinde wählen …</option>';
        state.regions.forEach(function (r) {
            options += '<option value="' + esc(r) + '">' + esc(regionName(r)) + '</option>';
        });
        select.innerHTML = options;
        select.value = state.region;

        var grid = $('region-grid');
        grid.innerHTML = '';
        state.regions.forEach(function (r) {
            var li = document.createElement('li');
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.innerHTML = '<strong>' + esc(regionName(r)) + '</strong><span>' +
                esc((REGIONS[r] && REGIONS[r].areas) ? 'Gebiete: ' + REGIONS[r].areas : 'ganze Gemeinde') + '</span>';
            btn.addEventListener('click', function () {
                state.area = '';
                state.types = null;
                selectRegion(r, false);
                $('termine').scrollIntoView();
            });
            li.appendChild(btn);
            grid.appendChild(li);
        });
        Array.prototype.forEach.call(document.querySelectorAll('[data-region-count]'), function (el) {
            el.textContent = state.regions.length;
        });
    }

    function renderAreas() {
        var select = $('area');
        var selectBox = $('area-field').querySelector('.select');
        select.disabled = false;
        if (state.areasStatus === 'loading') {
            selectBox.hidden = false;
            select.innerHTML = '<option value="">Gebiete werden geladen …</option>';
            select.disabled = true;
            $('area-hint').textContent = '';
            return;
        }
        if (state.areasStatus === 'error') {
            selectBox.hidden = true;
            $('area-hint').textContent = 'Die Gebiete konnten nicht geladen werden.';
            return;
        }
        if (!state.areas.length) {
            $('area-field').querySelector('.select').hidden = true;
            $('area-hint').textContent = 'Für ' + regionName(state.region) + ' gibt es keine Aufteilung in Gebiete.';
            return;
        }
        $('area-field').querySelector('.select').hidden = false;
        var options = '<option value="">Gebiet wählen …</option>';
        state.areas.forEach(function (a) {
            options += '<option value="' + esc(a) + '">' + esc(areaLabel(a)) + '</option>';
        });
        select.innerHTML = options;
        select.value = state.area;
        var info = REGIONS[state.region] && REGIONS[state.region].areas;
        $('area-hint').textContent = info ? 'Aufteilung: ' + info + '.' : '';
    }

    function renderTypes() {
        var container = $('types');
        container.innerHTML = '';
        state.available.forEach(function (type) {
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'chip ' + typeClass(type);
            btn.setAttribute('aria-pressed', isTypeSelected(type) ? 'true' : 'false');
            btn.innerHTML = '<span class="chip__dot" aria-hidden="true"></span>' + esc(typeName(type));
            btn.addEventListener('click', function () { toggleType(type); });
            container.appendChild(btn);
        });
        $('types-field').hidden = !state.available.length || $('results-content').hidden;
    }

    function renderResults() {
        renderNext();
        renderView();
    }

    function renderView() {
        var isList = state.view === 'list';
        $('tab-list').setAttribute('aria-selected', String(isList));
        $('tab-month').setAttribute('aria-selected', String(!isList));
        $('view-list').hidden = !isList;
        $('view-month').hidden = isList;
        $('past-toggle').hidden = !isList;
        if (isList) {
            renderList();
        } else {
            renderMonth();
        }
    }

    function groupByDate(entries) {
        var map = new Map();
        entries.forEach(function (e) {
            if (!map.has(e.date)) { map.set(e.date, []); }
            map.get(e.date).push(e);
        });
        map.forEach(function (list) {
            list.sort(function (a, b) { return typeIndex(a.waste_type) - typeIndex(b.waste_type); });
        });
        return map;
    }

    function renderNext() {
        var container = $('next');
        var todayKey = dateKey(today());
        var groups = groupByDate(filteredEntries().filter(function (e) { return e.date >= todayKey; }));
        var dates = Array.from(groups.keys()).sort().slice(0, 3);
        if (!dates.length) {
            container.innerHTML = '';
            return;
        }
        container.innerHTML = dates.map(function (d, i) {
            var date = parseDate(d);
            return '<div class="next__item' + (i === 0 ? ' next__item--first' : '') + '">' +
                (i === 0 ? '<span class="small" style="opacity:.85">Nächste Abfuhr</span>' : '') +
                '<div class="next__rel">' + esc(relativeDay(date)) + '</div>' +
                '<div class="next__date">' + esc(longDate(date)) + '</div>' +
                '<div class="next__tags">' + uniqueTypes(groups.get(d)).map(tagHtml).join('') + '</div>' +
                '</div>';
        }).join('');
    }

    function renderList() {
        var container = $('view-list');
        var entries = filteredEntries();
        if (state.types && state.types.size === 0) {
            container.innerHTML = '<p class="muted">Keine Abfallart ausgewählt.</p>';
            return;
        }
        var todayKey = dateKey(today());
        if (!state.showPast) {
            entries = entries.filter(function (e) { return e.date >= todayKey; });
        }
        var groups = groupByDate(entries);
        var dates = Array.from(groups.keys()).sort();
        if (!dates.length) {
            container.innerHTML = state.entries.length ?
                '<p class="muted">Keine kommenden Termine für diese Auswahl.</p>' : '';
            return;
        }
        var shown = dates.slice(0, state.listLimit);
        var html = '';
        var currentMonth = '';
        shown.forEach(function (d) {
            var date = parseDate(d);
            var monthKey = d.slice(0, 7);
            if (monthKey !== currentMonth) {
                if (currentMonth) { html += '</div>'; }
                currentMonth = monthKey;
                html += '<div class="list-month"><h4 class="list-month__title">' +
                    MONTHS[date.getMonth()] + ' ' + date.getFullYear() + '</h4>';
            }
            html += dayRowHtml(d, groups.get(d), todayKey);
        });
        html += '</div>';
        if (dates.length > shown.length) {
            html += '<div class="list-more"><button type="button" class="oe-btn oe-btn--ghost" id="list-more">' +
                'Weitere Termine anzeigen (' + (dates.length - shown.length) + ')</button></div>';
        }
        container.innerHTML = html;
        var more = $('list-more');
        if (more) {
            more.addEventListener('click', function () {
                state.listLimit += LIST_PAGE * 2;
                renderList();
            });
        }
    }

    function dayRowHtml(d, entries, todayKey) {
        var date = parseDate(d);
        var cls = 'day-row' + (d < todayKey ? ' day-row--past' : '') + (d === todayKey ? ' day-row--today' : '');
        var extras = [];
        entries.forEach(function (e) {
            if (e.station) { extras.push(typeName(e.waste_type) + ': ' + e.station); }
            if (e.description) { extras.push(e.description); }
        });
        return '<div class="' + cls + '">' +
            '<div class="day-badge" aria-hidden="true"><span class="day-badge__wd">' + WEEKDAYS_SHORT[date.getDay()] +
            '</span><span class="day-badge__d">' + date.getDate() + '</span></div>' +
            '<div class="day-row__body">' +
            '<span class="day-row__rel">' + esc(longDate(date)) + ' · ' + esc(lowerFirst(relativeDay(date))) + '</span>' +
            '<div class="day-row__items">' + uniqueTypes(entries).map(tagHtml).join('') + '</div>' +
            unique(extras).map(function (x) { return '<p class="day-row__extra">' + esc(x) + '</p>'; }).join('') +
            '</div></div>';
    }

    function renderMonth() {
        var grid = $('month-grid');
        var month = state.month;
        $('month-title').textContent = MONTHS[month.getMonth()] + ' ' + month.getFullYear();
        var groups = groupByDate(filteredEntries());
        var todayKey = dateKey(today());

        var html = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'].map(function (w) {
            return '<div class="month-grid__wd" aria-hidden="true">' + w + '</div>';
        }).join('');
        var offset = (month.getDay() + 6) % 7; // Monday first
        var start = new Date(month.getFullYear(), month.getMonth(), 1 - offset);
        for (var i = 0; i < 42; i++) {
            var day = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i);
            if (i >= 35 && day.getMonth() !== month.getMonth()) { break; }
            var key = dateKey(day);
            var list = groups.get(key) || [];
            var types = uniqueTypes(list);
            var cls = 'cell' + (day.getMonth() !== month.getMonth() ? ' cell--out' : '') +
                (types.length ? ' cell--has' : '') + (key === todayKey ? ' cell--today' : '') +
                (key === state.selectedDay ? ' cell--sel' : '');
            var label = longDate(day) + (types.length ? ': ' + types.map(typeName).join(', ') : '');
            html += '<button type="button" class="' + cls + '" data-day="' + key + '" aria-label="' + esc(label) + '"' +
                (types.length ? '' : ' tabindex="-1"') + '>' +
                '<span class="cell__num">' + day.getDate() + '</span>' +
                types.map(function (t) {
                    return '<span class="cell__ev ' + typeClass(t) + '">' + esc(typeName(t)) + '</span>';
                }).join('') +
                '<span class="cell__dots">' + types.map(function (t) {
                    return '<span class="' + typeClass(t) + '"></span>';
                }).join('') + '</span>' +
                '</button>';
        }
        grid.innerHTML = html;
        Array.prototype.forEach.call(grid.querySelectorAll('.cell--has'), function (cell) {
            cell.addEventListener('click', function () {
                state.selectedDay = cell.getAttribute('data-day');
                renderMonth();
            });
        });

        var detail = $('day-detail');
        if (state.selectedDay && groups.get(state.selectedDay)) {
            detail.innerHTML = dayRowHtml(state.selectedDay, groups.get(state.selectedDay), todayKey);
        } else {
            detail.innerHTML = '';
        }
    }

    function renderSubscribe() {
        var ics = calendarUrl('ics');
        var webcal = ics.replace(/^https?:/, 'webcal:');
        var name = calendarName();
        var disabled = !!(state.types && state.types.size === 0);

        $('sub-url').value = disabled ? '' : ics;
        $('sub-apple').href = webcal;
        $('sub-google').href = 'https://calendar.google.com/calendar/render?cid=' + encodeURIComponent(webcal);
        $('sub-outlook').href = 'https://outlook.live.com/calendar/0/addfromweb?url=' +
            encodeURIComponent(ics) + '&name=' + encodeURIComponent(name);
        $('sub-o365').href = 'https://outlook.office.com/calendar/0/addfromweb?url=' +
            encodeURIComponent(ics) + '&name=' + encodeURIComponent(name);
        $('dl-ics').href = ics;
        $('dl-json').href = calendarUrl('json');
        renderPdfLinks(disabled);
        Array.prototype.forEach.call(document.querySelectorAll('.sub-btn, #copy-url'), function (el) {
            el.style.pointerEvents = disabled ? 'none' : '';
            el.style.opacity = disabled ? '.45' : '';
        });

        var parts = [regionName(state.region)];
        if (state.area) { parts.push(areaLabel(state.area)); }
        var typeText = !state.types ? 'alle Abfallarten' :
            (state.types.size ? sortTypes(Array.from(state.types)).map(typeName).join(', ') : 'keine Abfallart gewählt');
        $('subscribe-summary').textContent = parts.join(', ') + ' · ' + typeText +
            '. Wird automatisch aktualisiert, sobald neue Termine (z.B. fürs nächste Jahr) verfügbar sind.';
        renderApiExample();
    }

    // one PDF download per year with collection dates
    function renderPdfLinks(disabled) {
        var years = unique(state.entries.map(function (e) { return String(e.date).slice(0, 4); }))
            .filter(function (y) { return /^\d{4}$/.test(y); })
            .sort();
        $('print').hidden = !years.length;
        $('pdf-links').innerHTML = years.map(function (year) {
            return '<a class="oe-btn oe-btn--small oe-btn--ghost" href="' + esc(pdfUrl(year)) + '"' +
                (disabled ? ' aria-disabled="true" tabindex="-1"' : '') + ' download>' +
                '<span aria-hidden="true">⤓</span> PDF ' + esc(year) + '</a>';
        }).join('');
        renderPdfArea();
    }

    // the PDF has room for a second area (e.g. the Ökibus tour in Dübendorf)
    function renderPdfArea() {
        var others = state.areas.filter(function (a) { return a !== state.area; });
        $('pdf-area-field').hidden = !state.area || !others.length;
        if (others.indexOf(state.pdfArea) < 0) { state.pdfArea = ''; }
        $('pdf-area').innerHTML = '<option value="">– kein zweites Gebiet –</option>' + others.map(function (a) {
            return '<option value="' + esc(a) + '"' + (a === state.pdfArea ? ' selected' : '') + '>' +
                esc(areaLabel(a)) + '</option>';
        }).join('');
    }

    function renderApiExample() {
        if (!$('api-example') || !state.region || (state.areas.length && !state.area)) { return; }
        $('api-example').textContent = calendarUrl('json');
        $('api-example-note').textContent = 'Passend zu deiner Auswahl oben.';
    }

    function setStatus(html, isError) {
        var el = $('status');
        el.innerHTML = html;
        el.classList.toggle('status--error', !!isError);
    }

    /* ---------------- URLs ---------------- */

    function calendarUrl(format) {
        var params = new URLSearchParams();
        params.set('region', state.region);
        if (state.area) { params.set('area', state.area); }
        if (state.types) {
            sortTypes(Array.from(state.types)).forEach(function (t) { params.append('types', t); });
        }
        params.set('lang', 'de');
        return api + '/api/calendar.' + format + '?' + params.toString();
    }

    function pdfUrl(year) {
        var url = calendarUrl('pdf') + '&start=' + year + '-01-01&end=' + year + '-12-31';
        if (state.pdfArea) { url += '&area=' + encodeURIComponent(state.pdfArea); }
        return url;
    }

    function calendarName() {
        return 'Abfuhr ' + regionName(state.region) + (state.area ? ' (' + areaLabel(state.area) + ')' : '');
    }

    function copyUrl() {
        var input = $('sub-url');
        var text = input.value;
        if (!text) { return; }
        var done = function () { toast('Kalender-URL kopiert'); };
        if (navigator.clipboard && window.isSecureContext) {
            navigator.clipboard.writeText(text).then(done, fallback);
        } else {
            fallback();
        }
        function fallback() {
            input.focus();
            input.select();
            try { document.execCommand('copy'); done(); } catch (e) { toast('Bitte manuell kopieren'); }
        }
    }

    var toastTimer;
    function toast(msg) {
        var el = $('toast');
        el.textContent = msg;
        el.classList.add('oe-toast--show');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () { el.classList.remove('oe-toast--show'); }, 2200);
    }

    /* ---------------- Formatting ---------------- */

    function regionName(key) {
        if (REGIONS[key]) { return REGIONS[key].name; }
        return key.split('-').map(function (p) { return p.charAt(0).toUpperCase() + p.slice(1); }).join('-');
    }

    function areaLabel(area) {
        if (REGIONS[state.region] && REGIONS[state.region].zipAreas) { return 'PLZ ' + area; }
        if (/^[a-z0-9]{1,2}$/i.test(area)) { return 'Gebiet ' + area.toUpperCase(); }
        return area.split(/(\s|-)/).map(function (p) { return p.charAt(0).toUpperCase() + p.slice(1); }).join('');
    }

    function uniqueAreas(areas) {
        var list = unique(areas.map(function (a) { return String(a).toLowerCase(); }));
        return list.sort(function (a, b) { return a.localeCompare(b, 'de', { numeric: true }); });
    }

    function typeName(type) { return TYPES[type] || type; }
    function typeIndex(type) { var i = TYPE_ORDER.indexOf(type); return i < 0 ? 99 : i; }
    function typeClass(type) { return TYPES[type] ? 't-' + type : 't-other'; }
    function sortTypes(types) { return types.slice().sort(function (a, b) { return typeIndex(a) - typeIndex(b) || a.localeCompare(b); }); }
    function uniqueTypes(entries) { return sortTypes(unique(entries.map(function (e) { return e.waste_type; }))); }

    function tagHtml(type) {
        return '<span class="tag ' + typeClass(type) + '"><span class="tag__dot" aria-hidden="true"></span>' +
            esc(typeName(type)) + '</span>';
    }

    function today() {
        var d = new Date();
        return new Date(d.getFullYear(), d.getMonth(), d.getDate());
    }
    function startOfMonth(d) { return new Date(d.getFullYear(), d.getMonth(), 1); }
    function parseDate(s) {
        var p = s.split('-');
        return new Date(+p[0], +p[1] - 1, +p[2]);
    }
    function dateKey(d) {
        return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
    }
    function pad(n) { return n < 10 ? '0' + n : String(n); }
    function longDate(d) {
        return WEEKDAYS[d.getDay()] + ', ' + d.getDate() + '. ' + MONTHS[d.getMonth()] + ' ' + d.getFullYear();
    }
    function relativeDay(d) {
        var diff = Math.round((d - today()) / 86400000);
        if (diff === 0) { return 'Heute'; }
        if (diff === 1) { return 'Morgen'; }
        if (diff === 2) { return 'Übermorgen'; }
        if (diff > 2 && diff < 7) { return 'Am ' + WEEKDAYS[d.getDay()]; }
        if (diff >= 7 && diff < 14) { return 'In ' + diff + ' Tagen'; }
        if (diff >= 14 && diff < 60) { return 'In ' + Math.round(diff / 7) + ' Wochen'; }
        if (diff >= 60) { return 'In ' + Math.round(diff / 30.4) + ' Monaten'; }
        if (diff === -1) { return 'Gestern'; }
        return 'Vor ' + (-diff) + ' Tagen';
    }

    // only the first letter: «In 2 Wochen» → «in 2 Wochen», «Am Donnerstag» → «am Donnerstag»
    function lowerFirst(text) {
        return text.charAt(0).toLowerCase() + text.slice(1);
    }

    function unique(list) {
        return list.filter(function (v, i, a) { return v && a.indexOf(v) === i; });
    }

    function esc(s) {
        return String(s).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '\'': '&#39;' }[c];
        });
    }
}());
