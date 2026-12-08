/* OpenERZ – Formular "Gemeinde vorschlagen" (docs/mitmachen.qmd).
 * Sends the suggestion to the submit service (submit/ in the repository), which creates a GitHub issue.
 * If the service is not reachable, the form links to the GitHub issue form instead.
 */
(function () {
    'use strict';

    var form = document.getElementById('mm-form');
    if (!form) { return; }

    var GITHUB_NEW_ISSUE = 'https://github.com/metaodi/openerz/issues/new';
    var local = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
    var API = (new URLSearchParams(location.search).get('submit_api') || (local ? 'http://localhost:8081' : form.dataset.api)).replace(/\/$/, '');

    var STATUS_TEXT = {
        integriert: 'ist bereits in OpenERZ verfügbar.',
        recherchiert: 'kennen wir schon: Die Termine gibt es bisher nur in einer schwer lesbaren Form (meist PDF). Kennst du eine bessere Quelle, z.B. ein Kalender-Abo? Dann melde sie gerne.',
        kandidat: 'steht schon auf unserer Liste. Hinweise zur Quelle helfen trotzdem.',
        ungeeignet: 'haben wir schon angeschaut, aber keine geeignete Quelle gefunden. Kennst du eine? Dann melde sie gerne.'
    };

    var $ = function (id) { return document.getElementById(id); };
    var gemeindeInput = $('mm-gemeinde');
    var statusEl = $('mm-gemeinde-status');
    var errorEl = $('mm-error');
    var submitBtn = $('mm-submit');
    var gemeinden = {};
    var config = null;
    var captchaWidget = null;

    function issueUrl() {
        var params = new URLSearchParams({ template: 'neue-gemeinde.yml' });
        var name = gemeindeInput.value.trim();
        if (name) {
            params.set('title', 'Neue Gemeinde: ' + name);
            params.set('gemeinde', name);
        }
        if (form.quelle_url.value.trim()) { params.set('quelle_url', form.quelle_url.value.trim()); }
        if (form.bemerkung.value.trim()) { params.set('bemerkung', form.bemerkung.value.trim()); }
        return GITHUB_NEW_ISSUE + '?' + params.toString();
    }

    function showOffline() {
        $('mm-offline').hidden = false;
        $('mm-offline-link').href = issueUrl();
    }

    function showError(message, field) {
        errorEl.innerHTML = '';
        errorEl.appendChild(document.createTextNode(message + ' '));
        if (!field) {
            var a = document.createElement('a');
            a.href = issueUrl();
            a.rel = 'noopener';
            a.textContent = 'Alternativ direkt auf GitHub erfassen.';
            errorEl.appendChild(a);
        }
        errorEl.hidden = false;
        var input = field && form.elements[field];
        if (input && input.focus) {
            input.setAttribute('aria-invalid', 'true');
            input.focus();
        }
    }

    function clearErrors() {
        errorEl.hidden = true;
        Array.prototype.forEach.call(form.querySelectorAll('[aria-invalid]'), function (el) {
            el.removeAttribute('aria-invalid');
        });
    }

    function updateStatus() {
        var g = gemeinden[gemeindeInput.value.trim().toLowerCase()];
        statusEl.textContent = '';
        statusEl.className = 'hint';
        if (!g || !STATUS_TEXT[g.status]) { return; }
        statusEl.appendChild(document.createTextNode(g.name + ' ' + STATUS_TEXT[g.status]));
        if (g.status === 'integriert' && g.region) {
            statusEl.className = 'hint mm-status--ok';
            var links = [['index.html?region=' + encodeURIComponent(g.region) + '#termine', 'Zu den Terminen']];
            if (g.editierbar) {
                links.push(['editor.html?region=' + encodeURIComponent(g.region), 'Regeln ändern']);
            }
            links.forEach(function (l) {
                var a = document.createElement('a');
                a.href = l[0];
                a.textContent = l[1];
                statusEl.appendChild(document.createTextNode(' '));
                statusEl.appendChild(a);
            });
        }
    }

    function loadCaptcha(siteKey) {
        var s = document.createElement('script');
        s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
        s.async = true;
        s.onload = function () {
            /* global turnstile */
            captchaWidget = turnstile.render('#mm-captcha', { sitekey: siteKey, language: 'de' });
        };
        document.head.appendChild(s);
    }

    fetch(API + '/config')
        .then(function (r) { if (!r.ok) { throw new Error(r.status); } return r.json(); })
        .then(function (c) {
            config = c;
            if (c.turnstile_site_key) { loadCaptcha(c.turnstile_site_key); }
            return fetch(API + '/gemeinden').then(function (r) { return r.json(); });
        })
        .then(function (list) {
            var datalist = $('mm-gemeinden');
            list.sort(function (a, b) { return a.name.localeCompare(b.name, 'de'); });
            list.forEach(function (g) {
                gemeinden[g.name.toLowerCase()] = g;
                var opt = document.createElement('option');
                opt.value = g.name;
                if (g.kanton) { opt.label = g.name + ' (' + g.kanton + ')'; }
                datalist.appendChild(opt);
            });
            updateStatus();
        })
        .catch(function () {
            if (!config) { showOffline(); }
        });

    var URL_HINTS = {
        pdf: 'Link zum PDF auf der Webseite der Gemeinde, z.B. https://www.meine-gemeinde.ch/abfallkalender.pdf',
        papier: 'Falls es eine Seite der Gemeinde zum Thema Abfall gibt (optional).'
    };
    var NOTE_PLACEHOLDER = {
        papier: 'z.B. Kehricht jeden Dienstag (Feiertag: am Mittwoch). Grüngut jeden Montag von März bis November, sonst jeden 2. Montag. Papier und Karton am ersten Samstag im Monat.'
    };
    var defaultUrlHint = $('mm-url-hint').textContent;
    var defaultNotePlaceholder = form.bemerkung.placeholder;

    function updateType() {
        var type = form.quelle_typ.value;
        $('mm-url-hint').textContent = URL_HINTS[type] || defaultUrlHint;
        form.bemerkung.placeholder = NOTE_PLACEHOLDER[type] || defaultNotePlaceholder;
        $('mm-bemerkung-label').innerHTML = type === 'papier'
            ? 'Regeln <span class="mm-req" aria-hidden="true">*</span> <span class="muted">(wann wird was abgeholt?)</span>'
            : 'Bemerkung <span class="muted">(optional)</span>';
        form.bemerkung.rows = type === 'papier' ? 6 : 4;
    }

    Array.prototype.forEach.call(form.quelle_typ, function (radio) {
        radio.addEventListener('change', updateType);
    });
    gemeindeInput.addEventListener('input', updateStatus);
    form.addEventListener('input', function (e) {
        e.target.removeAttribute('aria-invalid');
        if (!$('mm-offline').hidden) { $('mm-offline-link').href = issueUrl(); }
    });

    form.addEventListener('submit', function (e) {
        e.preventDefault();
        clearErrors();

        var name = gemeindeInput.value.trim();
        if (name.length < 2) { return showError('Bitte gib den Namen der Gemeinde an.', 'gemeinde'); }
        var url = form.quelle_url.value.trim();
        if (url && !/^https?:\/\/\S+\.\S+$/.test(url)) {
            return showError('Der Link muss mit http:// oder https:// beginnen.', 'quelle_url');
        }
        var type = form.quelle_typ.value;
        var note = form.bemerkung.value.trim();
        if (type === 'pdf' && !url) {
            return showError('Bitte gib den Link zum PDF auf der Webseite der Gemeinde an. Ist der Kalender nicht online, wähle «Nicht online» und beschreibe die Regeln.', 'quelle_url');
        }
        if (type === 'papier' && note.length < 10) {
            return showError('Bitte beschreibe, wann welche Abfälle abgeholt werden.', 'bemerkung');
        }
        if (!url && !note) {
            return showError('Bitte gib einen Link an oder beschreibe in der Bemerkung, wo die Termine zu finden sind.', 'quelle_url');
        }
        if (!config) {
            window.open(issueUrl(), '_blank', 'noopener');
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = 'Wird gesendet …';
        fetch(API + '/issue', { method: 'POST', body: new FormData(form) })
            .then(function (r) {
                return r.json().catch(function () { return { ok: false, error: 'Unerwartete Antwort (' + r.status + ').' }; });
            })
            .then(function (data) {
                if (!data.ok) {
                    if (captchaWidget !== null && window.turnstile) { window.turnstile.reset(captchaWidget); }
                    return showError(data.error || 'Das hat nicht geklappt.', data.field);
                }
                form.hidden = true;
                var text = $('mm-done-text');
                text.textContent = 'Dein Vorschlag für ' + name + ' ist angekommen. ';
                if (data.issue && data.issue.number) {
                    var a = document.createElement('a');
                    a.href = data.issue.url;
                    a.rel = 'noopener';
                    a.textContent = 'Issue #' + data.issue.number + ' auf GitHub';
                    text.appendChild(document.createTextNode('Du kannst den Stand im '));
                    text.appendChild(a);
                    text.appendChild(document.createTextNode(' verfolgen.'));
                }
                $('mm-done').hidden = false;
                $('mm-done').focus();
            })
            .catch(function () {
                showError('Der Vorschlag konnte nicht gesendet werden.');
            })
            .then(function () {
                submitBtn.disabled = false;
                submitBtn.textContent = 'Vorschlag senden';
            });
    });
}());
