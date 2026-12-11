/* OpenERZ – Formular "Frage oder Rückmeldung" (docs/feedback.qmd).
 * Sends the message to the submit service (submit/ in the repository), which creates a GitHub issue.
 */
(function () {
    'use strict';

    var form = document.getElementById('fb-form');
    if (!form) { return; }

    var local = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
    var API = (new URLSearchParams(location.search).get('submit_api') || (local ? 'http://localhost:8081' : form.dataset.api)).replace(/\/$/, '');

    var $ = function (id) { return document.getElementById(id); };
    var errorEl = $('fb-error');
    var submitBtn = $('fb-submit');
    var config = null;
    var captchaWidget = null;

    function showError(message, field) {
        errorEl.textContent = message;
        errorEl.hidden = false;
        var input = field && form.elements[field];
        if (input && input.focus) {
            if (input.setAttribute) { input.setAttribute('aria-invalid', 'true'); }
            input.focus();
        }
    }

    function clearErrors() {
        errorEl.hidden = true;
        Array.prototype.forEach.call(form.querySelectorAll('[aria-invalid]'), function (el) {
            el.removeAttribute('aria-invalid');
        });
    }

    function loadCaptcha(siteKey) {
        var s = document.createElement('script');
        s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
        s.async = true;
        s.onload = function () {
            /* global turnstile */
            captchaWidget = turnstile.render('#fb-captcha', { sitekey: siteKey, language: 'de' });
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
            var datalist = $('fb-gemeinden');
            list.sort(function (a, b) { return a.name.localeCompare(b.name, 'de'); });
            list.forEach(function (g) {
                var opt = document.createElement('option');
                opt.value = g.name;
                if (g.kanton) { opt.label = g.name + ' (' + g.kanton + ')'; }
                datalist.appendChild(opt);
            });
        })
        .catch(function () {
            if (!config) { $('fb-offline').hidden = false; }
        });

    // prefill from the link, e.g. feedback.html?art=problem&gemeinde=Bülach&gebiet=Gebiet%20A
    var params = new URLSearchParams(location.search);
    var art = params.get('art');
    Array.prototype.forEach.call(form.art, function (radio) { radio.checked = radio.value === art; });
    if (params.get('gemeinde')) { form.gemeinde.value = params.get('gemeinde').slice(0, 80); }
    if (params.get('gebiet') && !form.nachricht.value) {
        form.nachricht.value = 'Gebiet: ' + params.get('gebiet').slice(0, 200) + '\n\n';
    }
    if (form.gemeinde.value && !form.nachricht.value) {
        form.nachricht.placeholder = 'Welcher Termin stimmt nicht? Was steht im Abfallkalender der Gemeinde?';
    }

    form.addEventListener('input', function (e) { e.target.removeAttribute('aria-invalid'); });

    form.addEventListener('submit', function (e) {
        e.preventDefault();
        clearErrors();

        if (!form.art.value) { return showError('Bitte wähle, worum es geht.', 'art'); }
        if (form.nachricht.value.trim().length < 10) {
            return showError('Bitte schreibe etwas mehr, damit wir deine Rückmeldung verstehen.', 'nachricht');
        }
        if (!config) {
            return showError('Das Formular ist im Moment nicht erreichbar. Bitte erfasse die Rückmeldung direkt auf GitHub.');
        }

        submitBtn.disabled = true;
        submitBtn.textContent = 'Wird gesendet …';
        fetch(API + '/feedback', { method: 'POST', body: new FormData(form) })
            .then(function (r) {
                return r.json().catch(function () { return { ok: false, error: 'Unerwartete Antwort (' + r.status + ').' }; });
            })
            .then(function (data) {
                if (!data.ok) {
                    if (captchaWidget !== null && window.turnstile) { window.turnstile.reset(captchaWidget); }
                    return showError(data.error || 'Das hat nicht geklappt.', data.field);
                }
                form.hidden = true;
                var text = $('fb-done-text');
                text.textContent = 'Deine Rückmeldung ist angekommen. ';
                if (data.issue && data.issue.number) {
                    var a = document.createElement('a');
                    a.href = data.issue.url;
                    a.rel = 'noopener';
                    a.textContent = 'Issue #' + data.issue.number + ' auf GitHub';
                    text.appendChild(document.createTextNode('Antworten findest du im '));
                    text.appendChild(a);
                    text.appendChild(document.createTextNode('.'));
                }
                $('fb-done').hidden = false;
                $('fb-done').focus();
            })
            .catch(function () {
                showError('Die Rückmeldung konnte nicht gesendet werden.');
            })
            .then(function () {
                submitBtn.disabled = false;
                submitBtn.textContent = 'Rückmeldung senden';
            });
    });
}());
