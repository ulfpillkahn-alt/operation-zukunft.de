/* ============================================================
   OPERATION::ZUKUNFT — anfrage.js
   Anfrageformular auf Startseite und Paketseite (25.12.2026).
   Das Formular erscheint nur, wenn der Empfänger auf
   anfrage.operation-zukunft.de antwortet. Sonst bleiben Telefon- und Mail-Links wie im HTML.
   Links mit data-anfrage="Thema" führen dann zum Formular und
   wählen das Thema vor.
   ============================================================ */
(function () {
    'use strict';
    var ENDPUNKT = 'https://anfrage.operation-zukunft.de/anfrage.php';
    var form = document.getElementById('anfrage');
    if (!form || !window.fetch || !window.URLSearchParams) return;
    var status = form.querySelector('.anfrage-status');
    var knopf = form.querySelector('button[type="submit"]');

    function aktivieren() {
        form.hidden = false;
        document.querySelectorAll('[data-ohne-formular]').forEach(function (el) { el.hidden = true; });
        document.querySelectorAll('a[data-anfrage]').forEach(function (a) {
            a.setAttribute('href', '#anfrage');
            a.addEventListener('click', function (ev) {
                ev.preventDefault();
                form.elements.thema.value = a.getAttribute('data-anfrage');
                form.scrollIntoView({ block: 'center' });
                form.elements.name.focus({ preventScroll: true });
            });
        });
        if (location.hash === '#anfrage') form.scrollIntoView({ block: 'center' });
    }

    function melden(text, fehler) {
        status.textContent = text;
        status.classList.toggle('anfrage-status--fehler', !!fehler);
    }

    form.addEventListener('submit', function (ev) {
        ev.preventDefault();
        knopf.disabled = true;
        melden('Wird gesendet …');
        fetch(ENDPUNKT, { method: 'POST', body: new URLSearchParams(new FormData(form)) })
            .then(function (r) { return r.json().then(function (d) { return r.ok && d.ok; }); })
            .catch(function () { return false; })
            .then(function (ok) {
                knopf.disabled = false;
                if (!ok) {
                    melden('Das hat nicht geklappt. Bitte rufen Sie an: +49 152 3619 1599, oder schreiben Sie an info@operation-zukunft.de.', true);
                    return;
                }
                form.reset();
                melden('Danke, Ihre Anfrage ist angekommen. Ich melde mich innerhalb eines Werktags.');
                if (window.ozZaehlen) window.ozZaehlen({ aktion: 'klick', ziel: 'anfrage-gesendet' });
            });
    });

    fetch(ENDPUNKT).then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d && d.ok) aktivieren(); })
        .catch(function () { /* Telefon und Mail bleiben */ });
})();
