// Schede in lettura: toglie le righe senza valore, i titoli rimasti senza righe
// e segna le linguette che non contengono dati. In modifica i campi ci sono tutti.
(function () {
    const isDash = el => /^[-—\s]*[-—][-—\s]*$/.test(el.textContent) && !el.querySelector('img, input, a');

    document.querySelectorAll('.row').forEach(function (row) {
        if (row.children.length === 2 && isDash(row.children[1])) row.hidden = true;
    });
    document.querySelectorAll('tr').forEach(function (tr) {
        if (tr.children.length === 2 && tr.children[0].tagName === 'TH' && isDash(tr.children[1])) tr.hidden = true;
    });

    function shown(el) {
        if (el.hidden || /^(SCRIPT|STYLE)$/.test(el.tagName)) return false;
        if (el.matches('p.text-muted') && !el.querySelector('a') && /^\s*Nessun/.test(el.textContent)) return false;
        if (el.tagName === 'TABLE') return [...el.rows].some(tr => !tr.hidden);
        return true;
    }

    document.querySelectorAll('h6.border-bottom, h3.section').forEach(function (title) {
        const group = [];
        for (let el = title.nextElementSibling; el && el.tagName !== title.tagName; el = el.nextElementSibling) group.push(el);
        if (!group.some(shown)) [title, ...group].forEach(el => { el.hidden = true; });
    });

    document.querySelectorAll('.tab-pane').forEach(function (pane) {
        const body = pane.querySelector('.card-body');
        if (!body || [...body.children].some(shown)) return;
        [...body.children].forEach(el => { el.hidden = true; });
        body.insertAdjacentHTML('beforeend', '<p class="text-muted mb-0">Nessun dato inserito.</p>');
        const tab = document.querySelector(`[data-bs-target="#${pane.id}"]`);
        if (tab) tab.classList.add('is-empty');
    });
})();
