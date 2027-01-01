/*
 * OpenERZ – Erklär- und Kalender-Webapp
 *
 * Plain JavaScript, no build step. Loads the data from the OpenERZ API
 * (https://openerz.metaodi.ch) and lets the user filter by region, area and
 * waste type. The selection is stored in the URL so it can be shared and is
 * used to build the calendar subscription links.
 *
 * On the page of a municipality (docs/gemeinde/<region>/, see docs/_gemeinden.py) the element
 * #app-config fixes the region: no search, no stored selection, but the next date of every waste type,
 * the summary of the rules filtered by the chosen areas and the collection stations.
 */
(function () {
    'use strict';

    var DEFAULT_API = 'https://openerz.metaodi.ch';
    var LIST_PAGE = 20;
    var PDF_MAX_AREAS = 2;  // columns of the PDF, see MAX_AREAS and areaGroups in lib/pdf.js
    // words that stay in lower case in area names (the areas come in lower case from the rule configs)
    var AREA_LOWER_WORDS = ['und', 'oder', 'am', 'an', 'im', 'in', 'ob', 'bei', 'beim', 'bis', 'von', 'vom', 'zum', 'zur', 'der', 'die', 'das', 'des', 'dem', 'den', 'mit', 'ohne', 'auf', 'ab'];
    var AREA_CHIPS_MAX = 12; // more areas (or streets) are chosen with a search field
    var STORAGE_KEY = 'openerz:selection';
    // root of the website (the pages of the municipalities are two folders deeper than the start page)
    var ROOT = siteRoot();

    // Display names and area hints of the regions (key = value of the `region` parameter),
    // loaded from /api/regions.json (metadata in config/regions/<region>.yml):
    // `name`, `areas`: description of the areas, `places`: villages of the municipality that the search
    // should find as well (e.g. «Pfäffikon SZ»), `streetAreas`: the areas are streets (e.g. Luzern),
    // the street has to be chosen to see the dates, `zipAreas`: the areas are zip codes (Zürich).
    // Regions missing here are still shown with a generated name.
    var REGIONS = {};

    // Waste types in display order (key = value of the `types` parameter)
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
    var TYPE_ORDER = Object.keys(TYPES);

    var WEEKDAYS_SHORT = ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'];
    var WEEKDAYS = ['Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag'];
    var MONTHS = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];

    var api = apiBase();
    var state = {
        regions: [],
        areas: [],             // areas of the region (lower case, as in the URL)
        areaNames: {},         // area (lower case) -> name as returned by the API, e.g. «Haldenstrasse 4-34 gerade»
        areasStatus: 'idle',   // idle | loading | ok | error (request for the areas of the region)
        region: '',
        area: [],              // selected areas (lowercase, sorted), empty = all areas
        types: null,           // null = all types, otherwise a Set of selected types
        available: [],         // types present in the loaded data
        entries: [],           // all entries of region/area
        view: 'list',
        showPast: false,
        listLimit: LIST_PAGE,
        month: startOfMonth(today()),
        selectedDay: null
    };
    var cache = {};
    var loadToken = 0;
    var fixedRegion = '';      // region of the page of a municipality (#app-config)
    var $ = function (id) { return document.getElementById(id); };

    document.addEventListener('DOMContentLoaded', init);

    /* ---------------- Init ---------------- */

    function init() {
        if (!$('filters')) { return; }
        var config = $('app-config');
        fixedRegion = config ? config.getAttribute('data-region') : '';
        readSelection();
        bindEvents();
        bindAnchors();
        if (fixedRegion) {
            // shorter list: the summary of the rules follows below the app
            LIST_PAGE = 10;
            state.listLimit = LIST_PAGE;
            $('region-field').hidden = true;
            loadStations();
        }
        loadRegions().then(function () {
            if (state.region) {
                selectRegion(state.region, true);
            }
            renderDataRange();
        });
    }

    // e.g. «https://metaodi.ch/openerz/» from the URL of this script
    function siteRoot() {
        var script = document.currentScript;
        var src = script && script.src;
        return src ? src.replace(/assets\/js\/app\.js(\?.*)?$/, '') : '';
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
        if (!params.get('region') && !fixedRegion) {
            try {
                var stored = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null');
                if (stored && stored.region) {
                    params = new URLSearchParams(stored.query);
                }
            } catch (e) { /* ignore */ }
        }
        state.region = fixedRegion || params.get('region') || '';
        state.area = uniqueAreas(params.getAll('area').filter(Boolean));
        var types = params.getAll('types');
        state.types = types.length ? new Set(types) : null;
        state.view = params.get('view') === 'month' ? 'month' : 'list';
    }

    function writeSelection() {
        var params = new URLSearchParams();
        var apiOverride = new URLSearchParams(location.search).get('api');
        if (apiOverride) { params.set('api', apiOverride); }
        if (state.region && !fixedRegion) { params.set('region', state.region); }
        state.area.forEach(function (a) { params.append('area', a); });
        if (state.types) {
            sortTypes(Array.from(state.types)).forEach(function (t) { params.append('types', t); });
        }
        if (state.view === 'month') { params.set('view', 'month'); }
        var query = params.toString();
        history.replaceState(null, '', location.pathname + (query ? '?' + query : '') + location.hash);
        // the page of a municipality does not change the selection of the start page
        if (fixedRegion) { return; }
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify({ region: state.region, query: query }));
        } catch (e) { /* private mode etc. */ }
    }

    function bindEvents() {
        bindCombo();
        bindAreaCombo();
        bindMap();
        Array.prototype.forEach.call(document.querySelectorAll('[data-locate]'), function (btn) {
            if (!navigator.geolocation) { btn.hidden = true; return; }
            btn.addEventListener('click', function () { locate(btn); });
        });
        $('areas-all').addEventListener('click', function () { setAreas([]); });
        $('sub-area-select').addEventListener('change', function (e) {
            if (e.target.value) { toggleArea(e.target.value, $('sub-areas')); }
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
        $('copy-url').addEventListener('click', function () { copyField($('sub-url'), 'Kalender-URL kopiert'); });
        Array.prototype.forEach.call(document.querySelectorAll('[data-copy]'), function (btn) {
            btn.addEventListener('click', function () { copyField($(btn.getAttribute('data-copy')), 'Link kopiert'); });
        });
        $('retry').addEventListener('click', function () { selectRegion(state.region, true); });
        $('sub-url').addEventListener('focus', function (e) { e.target.select(); });
    }

    /* ---------------- Anchors ---------------- */

    // The navbar links point to «./index.html#gemeinden». Once a region is selected the URL carries
    // «?region=…», so the browser would reload the page instead of scrolling. After a reload (or when
    // coming from another page) the calendar, map and region list are filled asynchronously and push
    // the section down, and Quarto's Safari workaround (scrollTo(0, 1) → scrollTo(0, 0)) resets the
    // position on iOS. Handle same-page anchors here and keep the target aligned while the page settles.
    var anchorGuard = null;

    function bindAnchors() {
        document.addEventListener('click', function (e) {
            if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) { return; }
            var link = e.target.closest && e.target.closest('a[href*="#"]');
            if (!link || link.target === '_blank') { return; }
            var url = new URL(link.href, location.href);
            if (url.origin !== location.origin || samePath(url.pathname) !== samePath(location.pathname)) { return; }
            var target = url.hash.length > 1 && document.getElementById(decodeURIComponent(url.hash.slice(1)));
            if (!target) { return; }
            e.preventDefault();
            closeNavbar();
            history.pushState(null, '', location.pathname + location.search + url.hash);
            alignTo(target);
        });
        window.addEventListener('popstate', function () {
            var target = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
            if (target) { alignTo(target); }
        });
        var initial = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
        if (initial) { alignTo(initial); }
    }

    function samePath(path) {
        return path.replace(/index\.html$/, '');
    }

    function closeNavbar() {
        var menu = document.getElementById('navbarCollapse');
        var toggler = document.querySelector('.navbar-toggler');
        // the toggler also unfreezes Quarto's headroom (frozen while the menu is open)
        if (menu && toggler && menu.classList.contains('show')) { toggler.click(); }
    }

    function scrollToTarget(target) {
        // jump without the smooth scrolling from the CSS, so repeated corrections don't fight each other
        var root = document.documentElement;
        var previous = root.style.scrollBehavior;
        root.style.scrollBehavior = 'auto';
        target.scrollIntoView({ block: 'start' });
        root.style.scrollBehavior = previous;
    }

    // Run a function that changes the page without moving the element on the screen
    // (Safari has no scroll anchoring)
    function keepInPlace(el, change) {
        var before = el && el.getClientRects().length ? el.getBoundingClientRect().top : null;
        change();
        if (before === null || !el.getClientRects().length) { return; }
        var diff = el.getBoundingClientRect().top - before;
        if (Math.abs(diff) > 1) { window.scrollBy({ top: diff, behavior: 'instant' }); }
    }

    // Scroll to the target and keep it there while content above it changes (async data, closing menu),
    // until the user scrolls or interacts or a few seconds have passed.
    function alignTo(target) {
        if (anchorGuard) { anchorGuard.stop(); }
        var offset = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
        var start = Date.now();
        var frame = null;
        var events = ['wheel', 'touchstart', 'keydown', 'mousedown'];
        var guard = {
            stop: function () {
                if (frame) { cancelAnimationFrame(frame); }
                events.forEach(function (name) { window.removeEventListener(name, guard.stop, true); });
                if (anchorGuard === guard) { anchorGuard = null; }
            }
        };
        function check() {
            if (Date.now() - start > 5000) { guard.stop(); return; }
            var top = target.getBoundingClientRect().top;
            var atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 1;
            if (Math.abs(top - offset) > 2 && !(atBottom && top > offset)) { scrollToTarget(target); }
            frame = requestAnimationFrame(check);
        }
        events.forEach(function (name) { window.addEventListener(name, guard.stop, { capture: true, passive: true }); });
        anchorGuard = guard;
        scrollToTarget(target);
        frame = requestAnimationFrame(check);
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

    function regionEntry(r) {
        return {
            name: r.name || r.region,
            canton: r.canton,
            areas: r.area_label,
            places: r.places || [],
            streetAreas: r.area_type === 'street',
            zipAreas: r.area_type === 'zip',
            firstDate: r.first_date,
            lastDate: r.last_date
        };
    }

    function loadRegions() {
        return getJSON('/api/regions.json')
            .then(function (data) {
                data.result.forEach(function (r) { REGIONS[r.region] = regionEntry(r); });
                return Object.keys(REGIONS);
            })
            // older API without metadata: only the keys, names are generated
            .catch(function () {
                return getJSON('/api/parameter/regions').then(function (data) { return data.result; });
            })
            .catch(function () { return []; })
            .then(function (regions) {
                state.regions = regions.slice().sort(function (a, b) {
                    return regionName(a).localeCompare(regionName(b), 'de');
                });
                renderRegions();
            });
    }

    // user picked a region (search, map, list, location): start with a fresh filter
    function chooseRegion(region) {
        state.area = [];
        state.types = null;
        selectRegion(region, false);
    }

    function selectRegion(region, keepSelection) {
        state.region = region;
        $('region').value = region;
        syncCombo();
        highlightMap();
        if (!keepSelection) {
            state.area = [];
        }
        state.entries = [];
        state.available = [];
        state.areas = [];
        state.areaNames = {};
        state.areasStatus = region ? 'loading' : 'idle';
        writeSelection();
        renderAreas();
        updateVisibility();
        renderRegionPage();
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
                state.areaNames = {};
                areas.forEach(function (a) {
                    var key = String(a).toLowerCase();
                    if (!state.areaNames[key]) { state.areaNames[key] = String(a); }
                });
                state.area = state.area.filter(function (a) { return state.areas.indexOf(a) >= 0; });
                if (state.areas.length === 1) {
                    state.area = state.areas.slice();
                }
                renderAreas();
                renderRules();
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

    // keep: element that stays at its position on the screen when the content above it changes
    function loadEntries(keep) {
        updateVisibility();
        // without a chosen area the entries of all areas are shown (except for streets, see needsArea)
        if (!state.region || state.areasStatus !== 'ok' || needsArea()) {
            state.entries = [];
            state.available = [];
            return;
        }
        var params = new URLSearchParams({ region: state.region, lang: 'de', sort: 'date', limit: '5000' });
        state.area.forEach(function (a) { params.append('area', a); });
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
            keepInPlace(keep, renderAll);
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
        var ready = hasRegion && areasOk && !needsArea();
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
        } else if (areasOk && needsArea()) {
            empty.querySelector('h3').textContent = 'Wähle deine Strasse';
            empty.querySelector('p').textContent = 'In ' + regionName(state.region) +
                ' hängen die Abfuhrtermine von der Strasse ab, teilweise auch von der Hausnummer.';
        } else if (state.areasStatus === 'error') {
            empty.querySelector('h3').textContent = 'Keine Verbindung zum OpenERZ-API';
            empty.querySelector('p').textContent = 'Die Gebiete von ' + regionName(state.region) +
                ' konnten nicht geladen werden. Bitte versuche es später nochmals.';
        }
        renderApiExample();
    }

    function renderRegions() {
        syncCombo();
        renderMap();

        var grid = $('region-grid');
        if (!grid) { return; }
        grid.innerHTML = '';
        state.regions.forEach(function (r) {
            var li = document.createElement('li');
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.innerHTML = '<strong>' + esc(regionName(r)) + '</strong><span>' +
                esc((REGIONS[r] && REGIONS[r].areas) ? 'Gebiete: ' + REGIONS[r].areas : 'ganze Gemeinde') + '</span>';
            btn.addEventListener('click', function () {
                chooseRegion(r);
                $('termine').scrollIntoView();
            });
            li.appendChild(btn);
            // the page of the municipality (gemeinde/<region>/, see docs/_gemeinden.py)
            var page = document.createElement('a');
            page.className = 'region-grid__page';
            page.href = ROOT + 'gemeinde/' + encodeURIComponent(r) + '/';
            page.textContent = 'Seite →';
            page.setAttribute('aria-label', 'Seite von ' + regionName(r));
            li.appendChild(page);
            grid.appendChild(li);
        });
        Array.prototype.forEach.call(document.querySelectorAll('[data-region-count]'), function (el) {
            el.textContent = formatNumber(state.regions.length);
        });
    }

    function renderAreas() {
        var combo = $('area-combo');
        var input = $('area-input');
        var chips = $('areas');
        var search = areaSearch();
        chips.innerHTML = '';
        renderSubscribeAreas();
        $('areas-all').hidden = true;
        input.disabled = false;
        $('area-label').textContent = streetAreas() ? 'Strasse' : (zipAreas() ? 'Postleitzahl' : 'Gebiet');
        $('areas-all').textContent = zipAreas() ? 'Alle Postleitzahlen' : (streetAreas() ? 'Auswahl aufheben' : 'Alle Gebiete');
        input.placeholder = streetAreas() ? 'Strasse suchen …' : (zipAreas() ? 'PLZ suchen …' : 'Gebiet suchen …');
        if (state.area.length && search) {
            input.placeholder = streetAreas() ? 'Weitere Strasse hinzufügen …' :
                (zipAreas() ? 'Weitere PLZ hinzufügen …' : 'Weiteres Gebiet hinzufügen …');
        }
        $('area-toggle').setAttribute('aria-label', streetAreas() ? 'Alle Strassen anzeigen' : 'Alle Gebiete anzeigen');
        if (state.areasStatus === 'loading') {
            combo.hidden = true;
            closeAreaCombo();
            input.value = '';
            $('area-hint').textContent = 'Gebiete werden geladen …';
            return;
        }
        if (state.areasStatus === 'error') {
            combo.hidden = true;
            $('area-hint').textContent = 'Die Gebiete konnten nicht geladen werden.';
            return;
        }
        if (!state.areas.length) {
            combo.hidden = true;
            $('area-hint').textContent = 'Für ' + regionName(state.region) + ' gibt es keine Aufteilung in Gebiete.';
            return;
        }
        combo.hidden = !search;
        // few areas: one chip per area; with the search field: one chip per chosen area (click removes it)
        renderAreaChips(chips);
        chips.hidden = !chips.children.length;
        $('areas-all').hidden = !state.area.length || state.areas.length < 2;
        syncAreaCombo(true);
        var info = REGIONS[state.region] && REGIONS[state.region].areas;
        if (streetAreas()) {
            $('area-hint').textContent = state.area.length ? '' : 'Tippe den Namen deiner Strasse ein. ' +
                'Ist eine Strasse aufgeteilt, wähle den Abschnitt mit deiner Hausnummer.';
            return;
        }
        var hint = info ? 'Aufteilung: ' + info + '. ' : '';
        if (allAreas()) {
            hint += 'Angezeigt werden die Termine aller ' + (zipAreas() ? 'Postleitzahlen' : 'Gebiete') + '. Wähle ' +
                areaNoun() + ', um nur deine Termine zu sehen' +
                (zipAreas() ? '.' : ' (auch mehrere, z.B. wenn Kehricht und Grüngut verschieden eingeteilt sind).');
        }
        $('area-hint').textContent = hint;
    }

    // keep: see loadEntries
    function renderAreaChips(chips, keep) {
        var search = areaSearch();
        chips.innerHTML = '';
        (search ? state.area : state.areas).forEach(function (area) {
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'chip chip--area' + (search ? ' chip--remove' : '');
            btn.setAttribute('data-area', area);
            btn.setAttribute('aria-pressed', state.area.indexOf(area) >= 0 ? 'true' : 'false');
            btn.textContent = areaLabel(area);
            if (search) { btn.setAttribute('aria-label', areaLabel(area) + ' entfernen'); }
            btn.addEventListener('click', function () { toggleArea(area, keep); });
            chips.appendChild(btn);
        });
    }

    // the same choice of areas at the top of the subscription block (small screens, see .subscribe__areas in app.css):
    // chips, or a native select for long lists
    function renderSubscribeAreas() {
        var box = $('sub-areas');
        var chips = $('sub-area-chips');
        var select = $('sub-area-select');
        var search = areaSearch();
        // streets: one is always chosen here (see needsArea), only surplus ones have to be removed
        box.hidden = state.areasStatus !== 'ok' || state.areas.length < 2 ||
            (streetAreas() && state.area.length < 2);
        if (box.hidden) { return; }
        $('sub-areas-label').textContent = streetAreas() ? 'Strasse' : (zipAreas() ? 'Postleitzahl' : 'Gebiet');

        var focused = chips.contains(document.activeElement) ? document.activeElement.getAttribute('data-area') : null;
        renderAreaChips(chips, box);
        chips.hidden = !chips.children.length;
        if (focused !== null) {
            Array.prototype.forEach.call(chips.children, function (btn) {
                if (btn.getAttribute('data-area') === focused) { btn.focus({ preventScroll: true }); }
            });
        }

        select.parentNode.hidden = !search || streetAreas();
        if (!select.parentNode.hidden) {
            var placeholder = state.area.length ?
                (zipAreas() ? 'Weitere PLZ hinzufügen …' : 'Weiteres Gebiet hinzufügen …') :
                (zipAreas() ? 'PLZ wählen …' : 'Gebiet wählen …');
            select.innerHTML = '<option value="">' + placeholder + '</option>' +
                state.areas.filter(function (a) { return state.area.indexOf(a) < 0; }).map(function (a) {
                    return '<option value="' + esc(a) + '">' + esc(areaLabel(a)) + '</option>';
                }).join('');
        }
        var info = REGIONS[state.region] && REGIONS[state.region].areas;
        $('sub-areas-info').hidden = !info;
        $('sub-areas-info').textContent = info ? 'Aufteilung: ' + info + '.' : '';
    }

    // streets and long lists of areas are chosen with a search field instead of chips
    function areaSearch() { return streetAreas() || state.areas.length > AREA_CHIPS_MAX; }

    function toggleArea(area, keep) {
        var selected = state.area.slice();
        var i = selected.indexOf(area);
        if (i >= 0) { selected.splice(i, 1); } else { selected.push(area); }
        setAreas(selected, keep);
    }

    function setAreas(areas, keep) {
        state.area = uniqueAreas(areas);
        writeSelection();
        keepInPlace(keep, function () {
            renderAreas();
            renderRules();
            // the subscription links do not depend on the dates: update them right away
            if (state.areasStatus === 'ok' && !needsArea()) { renderSubscribe(); }
        });
        // the PDF links still belong to the previous areas until the new dates are loaded
        Array.prototype.forEach.call($('pdf-links').querySelectorAll('a'), function (a) {
            a.setAttribute('aria-disabled', 'true');
            a.tabIndex = -1;
        });
        loadEntries(keep);
    }

    /* ---------------- Area search (combobox) ---------------- */

    var areaCombo = { items: [], active: -1, open: false };

    // the options of the area combobox: the areas matching the text (picking one adds or removes it)
    function areaItems(text) {
        var query = norm(text);
        var items = [];
        state.areas.forEach(function (a, i) {
            var label = areaLabel(a);
            var score = query ? nameScore(query, norm(label)) : 0;
            if (score < 0 && query) {
                // «Zürich» is found with «zur…» and «zuer…» (see matchScore)
                score = matchScore(query, label);
            }
            if (score >= 0) { items.push({ value: a, label: label, score: score, index: i }); }
        });
        // best matches first, otherwise in the order of the areas
        return items.sort(function (a, b) { return a.score - b.score || (a.index || 0) - (b.index || 0); });
    }

    function bindAreaCombo() {
        var input = $('area-input');
        input.addEventListener('click', function () { openAreaCombo(true); });
        input.addEventListener('input', function () { openAreaCombo(false); });
        input.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                e.preventDefault();
                if (!areaCombo.open) { openAreaCombo(true); return; }
                moveAreaActive(e.key === 'ArrowDown' ? 1 : -1);
            } else if (e.key === 'Enter') {
                e.preventDefault();
                if (areaCombo.open && areaCombo.items.length) {
                    pickArea(areaCombo.items[areaCombo.active >= 0 ? areaCombo.active : 0]);
                }
            } else if (e.key === 'Escape') {
                if (areaCombo.open) { e.preventDefault(); }
                closeAreaCombo();
                syncAreaCombo(true);
            }
        });
        input.addEventListener('blur', function () {
            setTimeout(function () {
                if (document.activeElement !== input) { closeAreaCombo(); syncAreaCombo(); }
            }, 150);
        });
        $('area-toggle').addEventListener('click', function () {
            if (areaCombo.open) { closeAreaCombo(); return; }
            input.focus();
            openAreaCombo(true);
        });
        // mousedown instead of click: fires before the input loses focus
        $('area-list').addEventListener('mousedown', function (e) {
            var li = e.target.closest('[data-index]');
            if (!li) { return; }
            e.preventDefault();
            pickArea(areaCombo.items[+li.getAttribute('data-index')]);
        });
    }

    function openAreaCombo(showAll) {
        var input = $('area-input');
        if (input.disabled) { return; }
        var text = showAll ? '' : input.value;
        areaCombo.items = areaItems(text);
        areaCombo.active = -1;
        areaCombo.open = true;
        var list = $('area-list');
        if (!areaCombo.items.length) {
            list.innerHTML = '<li class="combo__empty" role="presentation">' +
                (streetAreas() ? 'Keine Strasse gefunden' : 'Kein Gebiet gefunden') + '</li>';
        } else {
            list.innerHTML = areaCombo.items.map(function (item, i) {
                return '<li role="option" id="area-opt-' + i + '" data-index="' + i + '" class="combo__option"' +
                    ' aria-selected="' + (state.area.indexOf(item.value) >= 0) + '"><span>' + esc(item.label) + '</span></li>';
            }).join('');
        }
        list.hidden = false;
        input.setAttribute('aria-expanded', 'true');
        input.removeAttribute('aria-activedescendant');
        var selected = list.querySelector('[aria-selected="true"]');
        if (selected) { selected.scrollIntoView({ block: 'nearest' }); }
    }

    function closeAreaCombo() {
        areaCombo.open = false;
        $('area-list').hidden = true;
        $('area-input').setAttribute('aria-expanded', 'false');
        $('area-input').removeAttribute('aria-activedescendant');
    }

    function moveAreaActive(step) {
        if (!areaCombo.items.length) { return; }
        areaCombo.active = (areaCombo.active + step + areaCombo.items.length) % areaCombo.items.length;
        Array.prototype.forEach.call($('area-list').children, function (li, i) {
            li.classList.toggle('combo__option--active', i === areaCombo.active);
        });
        var el = $('area-opt-' + areaCombo.active);
        $('area-input').setAttribute('aria-activedescendant', el.id);
        el.scrollIntoView({ block: 'nearest' });
    }

    function pickArea(item) {
        closeAreaCombo();
        $('area-input').value = '';
        toggleArea(item.value);
    }

    // the search field is empty, the chosen areas are shown as chips below it
    function syncAreaCombo(force) {
        var input = $('area-input');
        if (input && (force || document.activeElement !== input)) {
            input.value = '';
        }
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
        renderNextTypes();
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
                '<div class="next__tags">' + uniqueTypes(groups.get(d)).map(function (t) {
                    return tagHtml(t, areasOf(groups.get(d), t));
                }).join('') + '</div>' +
                '</div>';
        }).join('');
    }

    // page of a municipality: the next date of every waste type
    function renderNextTypes() {
        var box = $('next-types');
        if (!box) { return; }
        var todayKey = dateKey(today());
        var upcoming = filteredEntries().filter(function (e) { return e.date >= todayKey; });
        var types = sortTypes(unique(upcoming.map(function (e) { return e.waste_type; })));
        box.hidden = !fixedRegion || !types.length;
        if (box.hidden) { return; }
        box.innerHTML = '<h3>Nächster Termin pro Abfallart</h3><ul class="next-types__list">' +
            types.map(function (t) {
                var first = upcoming.filter(function (e) { return e.waste_type === t; })
                    .reduce(function (min, e) { return !min || e.date < min ? e.date : min; }, '');
                var day = upcoming.filter(function (e) { return e.date === first; });
                var date = parseDate(first);
                return '<li>' + tagHtml(t, areasOf(day, t)) + '<span class="next-types__date"><strong>' +
                    esc(relativeDay(date)) + '</strong> · ' + esc(longDate(date)) + '</span></li>';
            }).join('') + '</ul>';
    }

    // page of a municipality: only the rules of the chosen areas (data-areas: areas of the config, empty = all)
    function renderRules() {
        var groups = document.querySelectorAll('.rule-group[data-areas]');
        if (!groups.length) { return; }
        Array.prototype.forEach.call(groups, function (g) {
            var areas = g.getAttribute('data-areas');
            var list = areas ? areas.toLowerCase().split('|') : [];
            g.hidden = !!(list.length && state.area.length &&
                !list.some(function (a) { return state.area.indexOf(a) >= 0; }));
        });
        Array.prototype.forEach.call(document.querySelectorAll('.rule-card'), function (card) {
            card.hidden = !card.querySelector('.rule-group:not([hidden])');
        });
        var label = $('rules-area');
        if (label) {
            label.textContent = state.area.length ? ', gefiltert auf ' + state.area.map(areaLabel).join(', ') : '';
        }
    }

    var STATION_KINDS = [['glass', 'Glas'], ['cans', 'Alu/Dosen'], ['scrap_metal', 'Altmetall'], ['metal', 'Metall'],
        ['oil', 'Altöl'], ['textile', 'Textilien'], ['paper', 'Papier'], ['cardboard', 'Karton'], ['pet', 'PET'],
        ['plastic', 'Kunststoff'], ['batteries', 'Batterien'], ['organic', 'Grüngut']];
    var STATIONS_SHOWN = 12;

    // page of a municipality: collection stations (Sammelstellen) of the region
    function loadStations() {
        var list = $('stations');
        if (!list) { return; }
        getJSON('/api/stations.json?region=' + encodeURIComponent(fixedRegion) + '&sort=name')
            .then(function (data) {
                var rows = data.result || [];
                if (!rows.length) { return; }
                list.innerHTML = rows.map(function (r, i) {
                    var kinds = STATION_KINDS.filter(function (k) {
                        // «Metall» only if it is not known which kind of metal
                        if ('metal' === k[0] && r.kind && (r.kind.cans || r.kind.scrap_metal)) { return false; }
                        return r.kind && r.kind[k[0]];
                    });
                    return '<li class="station"' + (i >= STATIONS_SHOWN ? ' hidden' : '') + '><strong>' + esc(r.name) +
                        '</strong>' + (r.description ? '<span class="muted small">' + esc(r.description) + '</span>' : '') +
                        '<span class="station__kinds">' + kinds.map(function (k) {
                            return '<span class="tag t-' + k[0] + '"><span class="tag__dot" aria-hidden="true"></span>' +
                                k[1] + '</span>';
                        }).join('') + '</span></li>';
                }).join('');
                if (rows.length > STATIONS_SHOWN) {
                    var more = document.createElement('button');
                    more.type = 'button';
                    more.className = 'oe-btn oe-btn--ghost stations__more';
                    more.textContent = 'Alle ' + formatNumber(rows.length) + ' Sammelstellen anzeigen';
                    more.addEventListener('click', function () {
                        Array.prototype.forEach.call(list.children, function (li) { li.hidden = false; });
                        more.remove();
                    });
                    list.parentNode.appendChild(more);
                }
                $('sammelstellen').hidden = false;
            })
            .catch(function () { /* no stations: the section stays hidden */ });
    }

    // page of a municipality: years with data, e.g. «Daten für 2026 und 2027.»
    function renderDataRange() {
        var el = $('data-range');
        if (el && fixedRegion && REGIONS[fixedRegion]) {
            el.textContent = dataLabel(fixedRegion) + '.';
        }
    }

    // start page: link to the page of the chosen municipality
    function renderRegionPage() {
        var link = $('region-page');
        if (!link) { return; }
        link.hidden = !state.region || !!fixedRegion;
        link.href = ROOT + 'gemeinde/' + encodeURIComponent(state.region) + '/';
        link.textContent = 'Seite von ' + regionName(state.region) + ' →';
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
        extras = unique(extras);
        if (extras.length > 4) {
            extras = extras.slice(0, 3).concat(['… und ' + (extras.length - 3) + ' weitere']);
        }
        return '<div class="' + cls + '">' +
            '<div class="day-badge" aria-hidden="true"><span class="day-badge__wd">' + WEEKDAYS_SHORT[date.getDay()] +
            '</span><span class="day-badge__d">' + date.getDate() + '</span></div>' +
            '<div class="day-row__body">' +
            '<span class="day-row__rel">' + esc(longDate(date)) + ' · ' + esc(lowerFirst(relativeDay(date))) + '</span>' +
            '<div class="day-row__items">' + uniqueTypes(entries).map(function (t) {
                return tagHtml(t, areasOf(entries, t));
            }).join('') + '</div>' +
            extras.map(function (x) { return '<p class="day-row__extra">' + esc(x) + '</p>'; }).join('') +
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
        if (state.area.length) { parts.push(state.area.map(areaLabel).join(', ')); }
        if (allAreas()) { parts.push(zipAreas() ? 'alle Postleitzahlen' : 'alle Gebiete'); }
        var typeText = !state.types ? 'alle Abfallarten' :
            (state.types.size ? sortTypes(Array.from(state.types)).map(typeName).join(', ') : 'keine Abfallart gewählt');
        $('subscribe-summary').textContent = parts.join(', ') + ' · ' + typeText +
            '. Wird automatisch aktualisiert, sobald neue Termine (z.B. fürs nächste Jahr) verfügbar sind.' +
            (allAreas() ? ' Tipp: Wähle ' + areaNoun() + ', damit dein Kalender nur deine Termine enthält.' : '');
        renderApiExample();
        renderReportLink();
    }

    // link to the feedback form, prefilled with the selected municipality
    function renderReportLink() {
        var link = $('report-link');
        if (!link) { return; }
        var params = new URLSearchParams({ art: 'problem', gemeinde: regionName(state.region) });
        if (state.area.length) { params.set('gebiet', state.area.map(areaLabel).join(', ')); }
        link.href = ROOT + 'feedback.html?' + params.toString();
    }

    // number of symbol columns the PDF needs for the chosen areas (same as areaGroups in lib/pdf.js):
    // with more than PDF_MAX_AREAS areas, areas without a common waste type share a column
    // (e.g. the separate tours for waste, cardboard and paper in Solothurn)
    function pdfColumns() {
        if (state.area.length <= PDF_MAX_AREAS) { return state.area.length; }
        var types = {};
        state.entries.forEach(function (e) {
            var area = String(e.area || '').toLowerCase();
            if (state.area.indexOf(area) < 0) { return; }
            types[area] = types[area] || {};
            types[area][e.waste_type] = true;
        });
        var groups = [];
        state.area.forEach(function (area) {
            var own = Object.keys(types[area] || {});
            var group = groups.filter(function (g) {
                return !own.some(function (t) { return g[t]; });
            })[0];
            if (!group) { group = {}; groups.push(group); }
            own.forEach(function (t) { group[t] = true; });
        });
        return groups.length;
    }

    // one PDF download per year with collection dates
    function renderPdfLinks(disabled) {
        var years = unique(state.entries.map(function (e) { return String(e.date).slice(0, 4); }))
            .filter(function (y) { return /^\d{4}$/.test(y); })
            .sort();
        $('print').hidden = !years.length;
        var hint = $('pdf-hint');
        var noun = zipAreas() ? 'Postleitzahlen' : (streetAreas() ? 'Strassen' : 'Gebiete');
        // the PDF has room for at most two areas and does not mark the area of a collection
        if (allAreas()) {
            $('pdf-links').innerHTML = '<small class="muted">Wähle für das PDF ' +
                (zipAreas() ? 'eine oder zwei Postleitzahlen' : 'ein oder zwei Gebiete') + '.</small>';
            hint.hidden = true;
            return;
        }
        if (pdfColumns() > PDF_MAX_AREAS) {
            $('pdf-links').innerHTML = '<small class="muted">Im PDF können lediglich ' + PDF_MAX_AREAS + ' ' + noun +
                ' angezeigt werden, du hast ' + state.area.length + ' gewählt. Wähle höchstens ' + PDF_MAX_AREAS +
                ' aus, um das PDF herunterzuladen.</small>';
            hint.hidden = true;
            return;
        }
        $('pdf-links').innerHTML = years.map(function (year) {
            return '<a class="oe-btn oe-btn--small oe-btn--ghost" href="' + esc(pdfUrl(year)) + '"' +
                (disabled ? ' aria-disabled="true" tabindex="-1"' : '') + ' download>' +
                '<span aria-hidden="true">⤓</span> PDF ' + esc(year) + '</a>';
        }).join('');
        // the PDF has room for a second area (e.g. the Ökibus tour in Dübendorf)
        hint.hidden = state.area.length !== 1 || state.areas.length < 2 || streetAreas();
    }

    function renderApiExample() {
        if (!$('api-example') || !state.region) { return; }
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
        state.area.forEach(function (a) { params.append('area', a); });
        if (state.types) {
            sortTypes(Array.from(state.types)).forEach(function (t) { params.append('types', t); });
        }
        params.set('lang', 'de');
        return api + '/api/calendar.' + format + '?' + params.toString();
    }

    function pdfUrl(year) {
        return calendarUrl('pdf') + '&start=' + year + '-01-01&end=' + year + '-12-31';
    }

    function calendarName() {
        return 'Abfuhr ' + regionName(state.region) + (state.area.length ? ' (' + state.area.map(areaLabel).join(', ') + ')' : '');
    }

    function copyField(input, message) {
        var text = input && input.value;
        if (!text) { return; }
        var done = function () { toast(message); };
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

    /* ---------------- Municipality search (combobox) ---------------- */

    var KARTE = ROOT + 'assets/karte/';
    var ISSUE_URL = 'https://github.com/metaodi/openerz/issues/new';
    var combo = { items: [], active: -1, open: false };
    var searchIndex = null;      // [[name, kanton, region, plz], …] of all Swiss municipalities
    var searchIndexPromise = null;
    var json = {};

    function loadJSON(file) {
        if (!json[file]) {
            json[file] = fetch(KARTE + file).then(function (res) {
                if (!res.ok) { throw new Error('HTTP ' + res.status); }
                return res.json();
            });
            json[file].catch(function () { delete json[file]; });
        }
        return json[file];
    }

    function loadSearchIndex() {
        if (!searchIndexPromise) {
            searchIndexPromise = loadJSON('suche.json').then(function (rows) {
                searchIndex = rows;
                return rows;
            }, function () {
                searchIndexPromise = null;
                return [];
            });
        }
        return searchIndexPromise;
    }

    function municipalityOf(region) {
        if (!searchIndex) { return null; }
        for (var i = 0; i < searchIndex.length; i++) {
            if (searchIndex[i][2] === region) { return searchIndex[i]; }
        }
        return null;
    }

    function isAvailable(region) { return state.regions.indexOf(region) >= 0; }

    // Data of a region that ends within the next month (usually: only this year, not yet the next)
    // is hatched on the map. A month, because the data of a year often ends only on 30/31 December.
    // Without date range (older API) the data counts as current.
    var DATA_SOON_DAYS = 30;
    function dataEndsSoon(region) {
        var r = REGIONS[region];
        if (!r || !r.lastDate) { return false; }
        var limit = today();
        limit.setDate(limit.getDate() + DATA_SOON_DAYS);
        return r.lastDate < dateKey(limit);
    }

    // e.g. «Daten für 2026 und 2027», «Daten für 2026, für 2027 noch keine»
    function dataLabel(region) {
        var r = REGIONS[region];
        if (!r || !r.lastDate) { return 'Daten verfügbar'; }
        var year = today().getFullYear();
        var last = parseDate(r.lastDate);
        var lastYear = last.getFullYear();
        if (lastYear < year) { return 'Daten nur bis ' + MONTHS[last.getMonth()] + ' ' + lastYear; }
        var firstYear = Math.max(+r.firstDate.slice(0, 4), year);
        var text = 'Daten für ' + (firstYear === lastYear ? lastYear
            : firstYear + (lastYear - firstYear === 1 ? ' und ' : '–') + lastYear);
        if (last.getMonth() < 10) {
            text += ' (bis ' + MONTHS[last.getMonth()] + ')';
        }
        if (dataEndsSoon(region) && lastYear === year) {
            text += ', für ' + (year + 1) + ' noch keine';
        }
        return text;
    }

    // lower case, without accents/umlauts and punctuation: «St. Gallen» → «st gallen», «Stäfa» → «stafa»
    function norm(text) {
        return String(text).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
            .replace(/[^a-z0-9]+/g, ' ').trim();
    }

    function matchScore(query, name, plz) {
        if (/^\d+$/.test(query)) {
            return plz && (' ' + plz).indexOf(' ' + query) >= 0 ? 0 : -1;
        }
        // «Zürich» is found with «zur…» and «zuer…»
        var umlauts = String(name).replace(/[äöü]/gi, function (c) { return c + 'e'; });
        var a = nameScore(query, norm(name));
        var b = nameScore(query, norm(umlauts));
        return a < 0 ? b : (b < 0 ? a : Math.min(a, b));
    }

    function nameScore(query, n) {
        if (n.indexOf(query) === 0) { return 0; }
        if ((' ' + n).indexOf(' ' + query) >= 0) { return 1; }
        if (query.length < 2) { return -1; }
        if (n.replace(/ /g, '').indexOf(query.replace(/ /g, '')) >= 0) { return 2; }
        return -1;
    }

    function searchItems(text) {
        var query = norm(text);
        var items = [];
        var seen = {};
        state.regions.forEach(function (r) {
            var m = municipalityOf(r);
            var score = query ? matchScore(query, regionName(r), m && m[3]) : 0;
            if (score < 0 && m && query) { score = matchScore(query, m[0], m[3]); }
            if (score < 0 && query) { score = placeScore(query, r); }
            if (score < 0) { return; }
            seen[r] = true;
            // municipalities with data always come first
            items.push({ region: r, name: regionName(r), kt: m ? m[1] : '', available: true, score: score });
        });
        if (query && searchIndex) {
            var others = [];
            searchIndex.forEach(function (row) {
                if (seen[row[2]]) { return; }
                var score = matchScore(query, row[0], row[3]);
                if (score >= 0) {
                    others.push({ region: row[2], name: row[0], kt: row[1], available: false, score: score + 10 });
                }
            });
            others.sort(byScore);
            items = items.concat(others.slice(0, 8));
        }
        return items.sort(byScore);
    }

    // best score of the villages (`places`) of a region, -1 if none matches
    function placeScore(query, region) {
        var places = (REGIONS[region] && REGIONS[region].places) || [];
        return places.reduce(function (best, place) {
            var score = matchScore(query, place);
            return score >= 0 && (best < 0 || score < best) ? score : best;
        }, -1);
    }

    function byScore(a, b) {
        return a.score - b.score || a.name.localeCompare(b.name, 'de');
    }

    function bindCombo() {
        var input = $('region-input');
        input.addEventListener('focus', function () { loadSearchIndex(); });
        input.addEventListener('click', function () { openCombo(true); });
        input.addEventListener('input', function () {
            $('region-hint').hidden = true;
            openCombo(false);
            loadSearchIndex().then(function () { if (combo.open) { openCombo(false); } });
        });
        input.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                e.preventDefault();
                if (!combo.open) { openCombo(true); return; }
                moveActive(e.key === 'ArrowDown' ? 1 : -1);
            } else if (e.key === 'Enter') {
                e.preventDefault();
                if (combo.open && combo.items.length) {
                    pickItem(combo.items[combo.active >= 0 ? combo.active : 0]);
                } else if (!searchIndex && input.value) {
                    // typed faster than the search index loaded
                    loadSearchIndex().then(function () {
                        openCombo(false);
                        if (combo.items.length) { pickItem(combo.items[0]); }
                    });
                }
            } else if (e.key === 'Escape') {
                if (combo.open) { e.preventDefault(); }
                closeCombo();
                syncCombo(true);
            }
        });
        input.addEventListener('blur', function () {
            setTimeout(function () {
                if (document.activeElement !== input) { closeCombo(); syncCombo(); }
            }, 150);
        });
        $('region-toggle').addEventListener('click', function () {
            if (combo.open) { closeCombo(); return; }
            input.focus();
            openCombo(true);
        });
        // mousedown instead of click: fires before the input loses focus
        $('region-list').addEventListener('mousedown', function (e) {
            var li = e.target.closest('[data-index]');
            if (!li) { return; }
            e.preventDefault();
            pickItem(combo.items[+li.getAttribute('data-index')]);
        });
    }

    function openCombo(showAll) {
        var input = $('region-input');
        var text = showAll && state.region && input.value === regionName(state.region) ? '' : input.value;
        combo.items = searchItems(text);
        combo.active = -1;
        combo.open = true;
        var list = $('region-list');
        if (!combo.items.length) {
            list.innerHTML = '<li class="combo__empty" role="presentation">Keine Gemeinde gefunden</li>';
        } else {
            list.innerHTML = combo.items.map(function (item, i) {
                var meta = item.available ? (item.kt ? item.kt : '') : (item.kt ? item.kt + ' · ' : '') + 'noch keine Daten';
                return '<li role="option" id="region-opt-' + i + '" data-index="' + i + '"' +
                    ' class="combo__option' + (item.available ? '' : ' combo__option--na') + '"' +
                    ' aria-selected="' + (item.region === state.region) + '">' +
                    '<span>' + esc(item.name) + '</span><small>' + esc(meta) + '</small></li>';
            }).join('');
        }
        list.hidden = false;
        input.setAttribute('aria-expanded', 'true');
        input.removeAttribute('aria-activedescendant');
        var selected = list.querySelector('[aria-selected="true"]');
        if (selected) { selected.scrollIntoView({ block: 'nearest' }); }
    }

    function closeCombo() {
        combo.open = false;
        $('region-list').hidden = true;
        $('region-input').setAttribute('aria-expanded', 'false');
        $('region-input').removeAttribute('aria-activedescendant');
    }

    function moveActive(step) {
        if (!combo.items.length) { return; }
        combo.active = (combo.active + step + combo.items.length) % combo.items.length;
        var list = $('region-list');
        Array.prototype.forEach.call(list.children, function (li, i) {
            li.classList.toggle('combo__option--active', i === combo.active);
        });
        var el = $('region-opt-' + combo.active);
        $('region-input').setAttribute('aria-activedescendant', el.id);
        el.scrollIntoView({ block: 'nearest' });
    }

    function pickItem(item) {
        closeCombo();
        if (item.available) {
            $('region-hint').hidden = true;
            chooseRegion(item.region);
            syncCombo(true);
        } else {
            syncCombo(true);
            showMissing(item.name, $('region-hint'));
            if (item.kt) { showCanton(item.kt, item.region); }
        }
    }

    function showMissing(name, el) {
        el.innerHTML = 'Für <strong>' + esc(name) + '</strong> gibt es leider noch keine Daten. ' +
            '<a href="' + ISSUE_URL + '" rel="noopener">Gemeinde vorschlagen</a>';
        el.hidden = false;
    }

    function syncCombo(force) {
        var input = $('region-input');
        if (input && (force || document.activeElement !== input)) {
            input.value = state.region ? regionName(state.region) : '';
        }
    }

    /* ---------------- Map ---------------- */

    var map = { visible: false, kt: null, mark: null, data: null, pending: null };
    var SVG_NS = 'http://www.w3.org/2000/svg';

    function bindMap() {
        if (!$('karte')) { return; }
        $('karte-back').addEventListener('click', function () { showOverview(); });
        var container = $('karte-map');
        container.addEventListener('pointermove', function (e) {
            var el = e.target.closest('[data-label]');
            if (!el || e.pointerType === 'touch') { hideTip(); return; }
            showTip(el, e);
        });
        container.addEventListener('pointerleave', hideTip);
        container.addEventListener('click', function (e) {
            var el = e.target.closest('[data-label]');
            if (el) { activateShape(el, e); }
        });
        container.addEventListener('keydown', function (e) {
            if ((e.key === 'Enter' || e.key === ' ') && e.target.hasAttribute('data-label')) {
                e.preventDefault();
                activateShape(e.target, null);
            }
        });
        container.addEventListener('focusin', function (e) {
            if (e.target.hasAttribute('data-label')) { setInfo(infoText(e.target)); }
        });
        // only load the map data once the map is (almost) visible
        if ('IntersectionObserver' in window) {
            var io = new IntersectionObserver(function (entries) {
                if (entries.some(function (en) { return en.isIntersecting; })) {
                    io.disconnect();
                    map.visible = true;
                    renderMap();
                }
            }, { rootMargin: '400px' });
            io.observe(container);
        } else {
            map.visible = true;
        }
    }

    // called when the map comes into view and when the regions are loaded
    function renderMap() {
        if (!map.visible || !state.regions.length) { return; }
        if (map.kt) { showCanton(map.kt, map.mark); } else { showOverview(); }
    }

    function regionsByCanton() {
        var counts = {};
        state.regions.forEach(function (r) {
            var m = municipalityOf(r);
            if (m) { counts[m[1]] = (counts[m[1]] || 0) + 1; }
        });
        return counts;
    }

    // regions per canton whose data ends within the next month
    function soonByCanton() {
        var counts = {};
        state.regions.forEach(function (r) {
            var m = municipalityOf(r);
            if (m && dataEndsSoon(r)) { counts[m[1]] = (counts[m[1]] || 0) + 1; }
        });
        return counts;
    }

    function showOverview() {
        map.kt = null;
        map.mark = null;
        var token = map.pending = {};
        Promise.all([loadJSON('schweiz.json'), loadSearchIndex()]).then(function (res) {
            if (map.pending !== token) { return; }
            var data = res[0];
            var counts = regionsByCanton();
            var soon = soonByCanton();
            var nextYear = today().getFullYear() + 1;
            var svg = createSvg(data, 'Karte der Schweiz mit Kantonen');
            // cantons with data last: drawn on top and easier to hit (e.g. the small Basel-Stadt)
            var kantone = data.kantone.slice().sort(function (a, b) { return (counts[a.kt] ? 1 : 0) - (counts[b.kt] ? 1 : 0); });
            var badges = [];
            kantone.forEach(function (k) {
                var n = counts[k.kt] || 0;
                var label = 'Kanton ' + k.name + ': ' + (n ? (n === 1 ? '1 Gemeinde' : formatNumber(n) + ' Gemeinden') + ' mit Daten' : 'noch keine Daten');
                if (soon[k.kt]) {
                    label += soon[k.kt] === n ? ', noch keine für ' + nextYear
                        : ', davon ' + soon[k.kt] + ' noch nicht für ' + nextYear;
                }
                var p = shape(svg, k.d, label, 'karte__kanton' + (n ? ' is-ok' : ''));
                p.setAttribute('data-kt', k.kt);
                p.setAttribute('tabindex', '0');
                if (n) { badges.push([k, n, label]); }
            });
            // number of municipalities with data as a badge, also a larger click target
            badges.forEach(function (item) {
                var g = document.createElementNS(SVG_NS, 'g');
                g.setAttribute('class', 'karte__badge');
                g.setAttribute('data-kt', item[0].kt);
                g.setAttribute('data-label', item[2]);
                g.setAttribute('aria-hidden', 'true');
                g.innerHTML = '<circle cx="' + item[0].xy[0] + '" cy="' + item[0].xy[1] + '" r="11"></circle>' +
                    '<text x="' + item[0].xy[0] + '" y="' + item[0].xy[1] + '">' + item[1] + '</text>';
                svg.appendChild(g);
            });
            mountSvg(svg);
            $('karte-title').textContent = 'Schweiz';
            $('karte-back').hidden = true;
            setInfo('Kantone mit Daten sind farbig markiert. Klicke auf einen Kanton, um seine Gemeinden zu sehen.');
        }).catch(mapError);
    }

    function showCanton(kt, mark) {
        map.kt = kt;
        map.mark = mark || null;
        var token = map.pending = {};
        return Promise.all([loadJSON(kt + '.json'), loadSearchIndex()]).then(function (res) {
            if (map.pending !== token) { return; }
            var data = res[0];
            map.data = data;
            var svg = createSvg(data, 'Karte des Kantons ' + data.name + ' mit Gemeinden');
            var ok = 0, soon = 0;
            data.gemeinden.forEach(function (g) {
                var available = isAvailable(g.region);
                ok += available ? 1 : 0;
                var label = g.name + ': ' + (available ? dataLabel(g.region) : 'noch keine Daten');
                var ending = available && dataEndsSoon(g.region);
                soon += ending ? 1 : 0;
                var cls = 'karte__gemeinde' + (available ? ' is-ok' : '') + (ending ? ' is-soon' : '');
                var p = shape(svg, g.d, label, cls);
                p.setAttribute('data-region', g.region);
                p.setAttribute('data-name', g.name);
                if (available) { p.setAttribute('tabindex', '0'); }
            });
            mountSvg(svg);
            highlightMap();
            $('karte-title').textContent = 'Kanton ' + data.name;
            $('karte-back').hidden = false;
            setInfo(ok ? (ok === 1 ? '1 Gemeinde' : formatNumber(ok) + ' Gemeinden') + ' im Kanton ' + data.name +
                ' mit Daten. Klicke auf eine farbige Gemeinde, um ihre Termine zu sehen.' +
                (soon ? ' Bei schraffierten Gemeinden enden die Daten bald.' : '')
                : 'Im Kanton ' + data.name + ' gibt es leider noch keine Gemeinden mit Daten.');
        }).catch(mapError);
    }

    function mapError() {
        var container = $('karte-map');
        Array.prototype.forEach.call(container.querySelectorAll('svg, .karte__loading'), function (el) { el.remove(); });
        setInfo('Die Karte konnte nicht geladen werden.');
    }

    function createSvg(data, label) {
        var svg = document.createElementNS(SVG_NS, 'svg');
        svg.setAttribute('viewBox', '-4 -4 ' + (data.size[0] + 8) + ' ' + (data.size[1] + 8));
        svg.setAttribute('role', 'group');
        svg.setAttribute('aria-label', label);
        svg.setAttribute('class', 'karte__svg');
        // hatching for municipalities whose data ends soon, stripes about 6px apart on screen
        var width = $('karte-map').clientWidth || 600;
        var step = 6 * (data.size[0] + 8) / width;
        var defs = document.createElementNS(SVG_NS, 'defs');
        defs.innerHTML = '<pattern id="karte-hatch" class="karte__hatch" patternUnits="userSpaceOnUse" width="' + step +
            '" height="' + step + '" patternTransform="rotate(45)">' +
            '<rect width="' + step + '" height="' + step + '"></rect>' +
            '<rect width="' + (step / 2) + '" height="' + step + '" class="karte__hatch-line"></rect></pattern>';
        svg.appendChild(defs);
        return svg;
    }

    function shape(svg, d, label, cls) {
        var p = document.createElementNS(SVG_NS, 'path');
        p.setAttribute('d', d);
        p.setAttribute('class', cls);
        p.setAttribute('data-label', label);
        p.setAttribute('role', 'button');
        p.setAttribute('aria-label', label);
        svg.appendChild(p);
        return p;
    }

    function mountSvg(svg) {
        var container = $('karte-map');
        Array.prototype.forEach.call(container.querySelectorAll('svg, .karte__loading'), function (el) { el.remove(); });
        container.insertBefore(svg, $('karte-tip'));
        hideTip();
    }

    function highlightMap() {
        var container = $('karte-map');
        if (!container) { return; }
        Array.prototype.forEach.call(container.querySelectorAll('.karte__gemeinde'), function (p) {
            var r = p.getAttribute('data-region');
            var on = r === state.region || r === map.mark;
            p.classList.toggle('is-selected', on);
            if (on) { p.parentNode.appendChild(p); } // draw on top so the outline is visible
        });
    }

    function activateShape(el, event) {
        var kt = el.getAttribute('data-kt');
        if (kt) {
            showCanton(kt).then(function () {
                var first = $('karte-map').querySelector('.karte__gemeinde.is-ok');
                if (!event && first) { first.focus(); }
            });
            return;
        }
        var region = el.getAttribute('data-region');
        if (isAvailable(region)) {
            chooseRegion(region);
            $('termine').scrollIntoView();
        } else {
            map.mark = region;
            highlightMap();
            showMissing(el.getAttribute('data-name'), $('karte-info'));
            if (event && event.pointerType !== 'mouse') { showTip(el, event); }
        }
    }

    function infoText(el) { return el.getAttribute('data-label'); }

    function setInfo(text) { $('karte-info').textContent = text; }

    function showTip(el, e) {
        var tip = $('karte-tip');
        var box = $('karte-map').getBoundingClientRect();
        tip.textContent = infoText(el);
        tip.hidden = false;
        var x = e.clientX - box.left;
        tip.style.left = Math.min(Math.max(x, 80), box.width - 80) + 'px';
        tip.style.top = (e.clientY - box.top) + 'px';
    }

    function hideTip() { var tip = $('karte-tip'); if (tip) { tip.hidden = true; } }

    /* ---------------- Location ---------------- */

    function locate(btn) {
        var text = btn.textContent;
        btn.disabled = true;
        btn.textContent = 'Standort wird bestimmt …';
        var done = function () { btn.disabled = false; btn.textContent = text; };
        navigator.geolocation.getCurrentPosition(function (pos) {
            findMunicipality(pos.coords.latitude, pos.coords.longitude).then(function (found) {
                done();
                if (!found) {
                    toast('Dein Standort liegt nicht in der Schweiz.');
                    return;
                }
                showCanton(found.kt, found.g.region);
                if (isAvailable(found.g.region)) {
                    toast('Standort: ' + found.g.name);
                    chooseRegion(found.g.region);
                    if (btn.hasAttribute('data-locate-scroll')) { $('termine').scrollIntoView(); }
                } else {
                    showMissing(found.g.name, $('region-hint'));
                    toast('Für ' + found.g.name + ' gibt es noch keine Daten.');
                }
            }).catch(function () {
                done();
                toast('Die Gemeinde konnte nicht bestimmt werden.');
            });
        }, function (err) {
            done();
            toast(err.code === err.PERMISSION_DENIED ? 'Standortfreigabe wurde abgelehnt.' : 'Standort nicht verfügbar.');
        }, { enableHighAccuracy: false, timeout: 15000, maximumAge: 60000 });
    }

    // Everything happens in the browser: the coordinates are never sent anywhere.
    function findMunicipality(lat, lon) {
        var lv = wgs84ToLv95(lat, lon);
        return loadJSON('schweiz.json').then(function (ch) {
            var hit = null;
            ch.kantone.forEach(function (k) {
                if (!hit && inside(k.d, ch, lv)) { hit = k; }
            });
            if (!hit) { return null; }
            return loadJSON(hit.kt + '.json').then(function (data) {
                var g = null;
                data.gemeinden.forEach(function (m) { if (!g && inside(m.d, data, lv)) { g = m; } });
                if (!g) { g = nearest(data, lv); } // e.g. on a lake
                return { kt: hit.kt, g: g };
            });
        });
    }

    var pathCtx = null;
    function inside(d, data, lv) {
        pathCtx = pathCtx || document.createElement('canvas').getContext('2d');
        var x = (lv[0] - data.origin[0]) / data.scale;
        var y = (data.origin[1] - lv[1]) / data.scale;
        return pathCtx.isPointInPath(new Path2D(d), x, y, 'evenodd');
    }

    function nearest(data, lv) {
        var x = (lv[0] - data.origin[0]) / data.scale;
        var y = (data.origin[1] - lv[1]) / data.scale;
        var best = null;
        var dist = Infinity;
        data.gemeinden.forEach(function (m) {
            var dd = Math.pow(m.xy[0] - x, 2) + Math.pow(m.xy[1] - y, 2);
            if (dd < dist) { dist = dd; best = m; }
        });
        return best;
    }

    // approximate formulas of swisstopo (accuracy ~1 m), WGS84 → LV95
    function wgs84ToLv95(lat, lon) {
        var p = (lat * 3600 - 169028.66) / 10000;
        var l = (lon * 3600 - 26782.5) / 10000;
        var e = 2600072.37 + 211455.93 * l - 10938.51 * l * p - 0.36 * l * p * p - 44.54 * l * l * l;
        var n = 1200147.07 + 308807.95 * p + 3745.25 * l * l + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p * p * p;
        return [e, n];
    }

    /* ---------------- Formatting ---------------- */

    function regionName(key) {
        if (REGIONS[key]) { return REGIONS[key].name; }
        return key.split('-').map(function (p) { return p.charAt(0).toUpperCase() + p.slice(1); }).join('-');
    }

    function areaLabel(area) {
        if (REGIONS[state.region] && REGIONS[state.region].zipAreas) { return 'PLZ ' + area; }
        if (/^[a-z0-9]{1,2}$/i.test(area)) { return 'Gebiet ' + area.toUpperCase(); }
        // names with capitals as in the data, e.g. «Haldenstrasse 4-34 gerade» or «Honau»
        var name = state.areaNames[String(area).toLowerCase()];
        if (name && name !== name.toLowerCase()) { return name; }
        // e.g. «dorf und münigen» -> «Dorf und Münigen»
        return area.split(/(\s|-)/).map(function (p, i) {
            return (i > 0 && AREA_LOWER_WORDS.indexOf(p) >= 0) ? p : p.charAt(0).toUpperCase() + p.slice(1);
        }).join('');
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

    // areas: only set when the entries of all areas are shown (see areasOf)
    function tagHtml(type, areas) {
        var suffix = areas && areas.length ? '<span class="tag__areas">' + esc(areas.map(areaShort).join(', ')) + '</span>' : '';
        return '<span class="tag ' + typeClass(type) + '"><span class="tag__type">' +
            '<span class="tag__dot" aria-hidden="true"></span>' + esc(typeName(type)) + '</span>' + suffix + '</span>';
    }

    // the areas a collection on this day applies to, if several areas are shown and it does not apply to all of them
    function areasOf(entries, type) {
        var shown = state.area.length ? state.area : state.areas;
        if (shown.length < 2) { return null; }
        var areas = entries.filter(function (e) { return e.waste_type === type; })
            .map(function (e) { return e.area; });
        // an entry without area applies to the whole region
        if (areas.some(function (a) { return !a; })) { return null; }
        areas = uniqueAreas(areas);
        return areas.length < shown.length ? areas : null;
    }

    function allAreas() { return state.areas.length > 1 && !state.area.length; }
    function zipAreas() { return !!(REGIONS[state.region] && REGIONS[state.region].zipAreas); }
    // the areas are streets (e.g. Luzern): too many to show all of them, the street has to be chosen
    function streetAreas() { return !!(REGIONS[state.region] && REGIONS[state.region].streetAreas); }
    function needsArea() { return streetAreas() && state.areas.length > 0 && !state.area.length; }
    function areaNoun() { return zipAreas() ? 'deine Postleitzahl' : (streetAreas() ? 'deine Strasse' : 'dein Gebiet'); }

    function areaShort(area) {
        if (zipAreas()) { return area; }
        return areaLabel(area).replace(/^Gebiet /, '');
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

    // Swiss thousands separator: 1013 -> 1'013 (toLocaleString uses ’ or ' depending on the browser)
    function formatNumber(n) {
        return String(n).replace(/\B(?=(\d{3})+$)/g, '\'');
    }

    function esc(s) {
        return String(s).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '\'': '&#39;' }[c];
        });
    }
}());
