// Righe ripetibili di tutte le maschere: pulsanti "Aggiungi".
(function () {
    'use strict';

    // una riga appena inserita: editor dei testi e menu con ricerca (django-select2 ascolta l'evento)
    function added(row) {
        if (window.ArchimistaTextile) ArchimistaTextile.init(row);
        row.dispatchEvent(new CustomEvent('formset:added', {bubbles: true}));
    }

    // Gruppi di _rows.html: la riga nuova viene dal modello vuoto,
    // che contiene a sua volta il modello delle righe interne
    document.addEventListener('click', function (e) {
        const button = e.target.closest('.row-add');
        if (!button) return;
        const group = button.closest('.row-group'), prefix = group.dataset.prefix;
        const total = document.getElementById(`id_${prefix}-TOTAL_FORMS`);
        const list = group.querySelector(':scope > .row-list');
        list.insertAdjacentHTML('beforeend', group.querySelector(':scope > template').innerHTML
            .replaceAll(`${prefix}-__prefix__`, `${prefix}-${total.value}`));
        total.value = Number(total.value) + 1;
        added(list.lastElementChild);
    });

    // copia vuota di una riga
    function blankCopy(row, prefix, index) {
        const copy = row.cloneNode(true);
        if (window.ArchimistaTextile) ArchimistaTextile.strip(copy);
        copy.querySelectorAll('.select2-container, .errorlist').forEach(el => el.remove());
        copy.querySelectorAll('select').forEach(function (select) {
            select.classList.remove('select2-hidden-accessible');
            ['data-select2-id', 'aria-hidden', 'tabindex'].forEach(name => select.removeAttribute(name));
            // il menu con ricerca contiene solo la voce scelta
            if (select.classList.contains('django-select2-heavy')) select.replaceChildren(new Option('', ''));
            [...select.options].forEach(function (option) {
                option.removeAttribute('selected');
                option.removeAttribute('data-select2-id');
            });
            select.selectedIndex = 0;
        });
        copy.querySelectorAll('input, textarea').forEach(function (field) {
            if (field.type === 'checkbox') field.checked = field.defaultChecked = false;
            else if (field.type !== 'hidden' || field.name.endsWith('-id')) field.value = field.defaultValue = '';
        });
        [copy, ...copy.querySelectorAll('[name], [id], [for]')].forEach(function (el) {
            ['name', 'id', 'for'].forEach(function (name) {
                const value = el.getAttribute(name);
                if (value) el.setAttribute(name, value.replace(new RegExp(`${prefix}-\\d+(?=-)`), `${prefix}-${index}`));
            });
        });
        return copy;
    }

    // Gruppi disegnati a mano: #<nome>_formset (anche al singolare) con righe .formset-item
    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('[id$="_formset"], [id$="-formset"]').forEach(function (group) {
            const base = group.id.slice(0, -'_formset'.length);
            const prefix = [base, `${base}s`].find(p => document.getElementById(`id_${p}-TOTAL_FORMS`));
            if (!prefix) return;
            const total = document.getElementById(`id_${prefix}-TOTAL_FORMS`);
            let button = document.querySelector(
                `.add-formset-link[data-prefix="${prefix}"], .add-formset-btn[data-prefix="${prefix}"]`);
            if (!button) {
                button = document.createElement('button');
                button.type = 'button';
                button.className = 'btn btn-sm btn-outline-primary mt-2 add-formset-btn';
                button.dataset.prefix = prefix;
                button.textContent = '+ Aggiungi';
                group.after(button);
            }
            button.addEventListener('click', function (e) {
                e.preventDefault();
                const rows = group.querySelectorAll('.formset-item');
                if (!rows.length) return;
                const row = blankCopy(rows[rows.length - 1], prefix, Number(total.value));
                rows[rows.length - 1].after(row);
                total.value = Number(total.value) + 1;
                added(row);
            });
        });
    });
})();
