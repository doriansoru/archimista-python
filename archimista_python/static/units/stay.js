// Maschera dell'unità: dopo Salva si resta sulla stessa linguetta e allo stesso punto;
// Precedente e Successiva tengono la linguetta. Con modifiche non salvate si chiede prima di uscire.
(function () {
    'use strict';

    const KEY = 'unit-form-place';
    const form = document.getElementById('unit-form'), tabs = document.getElementById('unitTabs');
    const failed = 'unsaved' in form.dataset;  // rifiutata dal server: non salvata, e gli errori sono in cima

    function remember(scroll) {
        sessionStorage.setItem(KEY, JSON.stringify({tab: tabs.querySelector('.nav-link.active').id, scroll}));
    }

    const place = JSON.parse(sessionStorage.getItem(KEY) || 'null');
    sessionStorage.removeItem(KEY);
    const tab = place && document.getElementById(place.tab);
    if (tab && !tab.classList.contains('active')) {
        // senza dissolvenza: l'altezza della pagina serve subito
        const old = tabs.querySelector('.nav-link.active');
        old.classList.remove('active');
        old.setAttribute('aria-selected', 'false');
        document.querySelector(old.dataset.bsTarget).classList.remove('show', 'active');
        tab.classList.add('active');
        tab.setAttribute('aria-selected', 'true');
        document.querySelector(tab.dataset.bsTarget).classList.add('show', 'active');
    }

    const content = () => JSON.stringify([...new FormData(form)]);
    let before = null;
    window.addEventListener('load', function () {
        before = content();  // dopo che editor dei testi, date ed elenchi sono pronti
        if (place && place.scroll && !failed) window.scrollTo({top: place.scroll, behavior: 'instant'});
    });

    form.addEventListener('submit', () => remember(window.scrollY));
    form.querySelectorAll('.leaves-unit').forEach(link => link.addEventListener('click', function (e) {
        const unsaved = failed || (before !== null && content() !== before);
        if (unsaved && !confirm('Ci sono modifiche non salvate. Uscire da questa unità senza salvarle?')) {
            e.preventDefault();
        } else if (link.id) {
            remember(0);
        }
    }));
})();
