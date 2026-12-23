/* Tabella delle unità: ogni cella si salva da sola, una richiesta alla volta e in ordine. */
(function () {
    const table = document.getElementById('units-table');
    const box = document.getElementById('table-error');
    const token = document.querySelector('meta[name="csrf-token"]').content;
    const failed = new Set();
    let queue = Promise.resolve();
    let waiting = 0;
    let leaving = false;

    const read = (cell) => cell.type === 'checkbox' ? (cell.checked ? 'on' : '') : cell.value;
    const cells = table.querySelectorAll('[data-field]');
    cells.forEach((cell) => { cell.dataset.saved = read(cell); });

    function mark(cell, state) {
        const td = cell.closest('td');
        td.classList.remove('saving', 'saved', 'failed');
        if (state) td.classList.add(state);
    }

    function report() {
        const first = failed.values().next().value;
        box.hidden = !first;
        box.textContent = first ? 'Non salvato (' + first.getAttribute('aria-label') + '): ' + first.title : '';
    }

    async function send(cell) {
        const value = read(cell);
        if (value === cell.dataset.saved && !failed.has(cell)) { mark(cell, ''); return; }
        let error = '';
        try {
            const response = await fetch(cell.closest('tr').dataset.url, {
                method: 'POST',
                headers: { 'X-CSRFToken': token },
                body: new URLSearchParams({ field: cell.dataset.field, value: value }),
            });
            let answer = {};
            try { answer = await response.json(); } catch (e) { error = 'il server non ha risposto come previsto; ricarica la pagina.'; }
            if (!error && !response.ok) error = answer.error || 'operazione non riuscita.';
            if (!error) {
                cell.dataset.saved = value;
                // il server toglie per esempio gli spazi in più; se intanto si è scritto altro, resta quello
                if (cell.type !== 'checkbox' && read(cell) === value) {
                    cell.value = answer.value;
                    cell.dataset.saved = cell.value;
                }
            }
        } catch (e) {
            error = 'il programma non risponde.';
        }
        cell.title = error;
        if (error) failed.add(cell); else failed.delete(cell);
        mark(cell, error ? 'failed' : 'saved');
        report();
    }

    function save(cell) {
        mark(cell, 'saving');
        waiting += 1;
        queue = queue.then(() => send(cell)).finally(() => { waiting -= 1; });
    }

    table.addEventListener('change', (event) => {
        if (event.target.matches('[data-field]')) save(event.target);
    });

    const fit = (area) => { area.style.height = 'auto'; area.style.height = Math.max(area.scrollHeight, 32) + 'px'; };
    table.addEventListener('input', (event) => { if (event.target.matches('textarea')) fit(event.target); });
    table.addEventListener('focusin', (event) => { if (event.target.matches('textarea')) fit(event.target); });
    table.addEventListener('focusout', (event) => { if (event.target.matches('textarea')) event.target.style.height = ''; });

    table.addEventListener('keydown', (event) => {
        const cell = event.target;
        if (!cell.matches('textarea, input[data-field]:not([type=checkbox])') || event.isComposing) return;
        const arrows = cell.tagName === 'INPUT' && { ArrowDown: 1, ArrowUp: -1 }[event.key];
        if (event.key === 'Escape') {
            cell.value = cell.dataset.saved;
            if (failed.delete(cell)) { cell.title = ''; report(); }
            mark(cell, '');
        } else if ((event.key === 'Enter' && !event.shiftKey) || arrows) {
            event.preventDefault();
            const row = cell.closest('tr');
            const next = arrows === -1 ? row.previousElementSibling : row.nextElementSibling;
            const target = next && next.querySelector('[data-field="' + cell.dataset.field + '"]');
            if (target) { target.focus(); target.select(); } else { cell.blur(); }
        }
    });

    // Selezione ed eliminazione
    const boxes = [...table.querySelectorAll('.select-unit')];
    const button = document.getElementById('delete-selected');
    const chosen = () => boxes.filter((b) => b.checked).length;
    const refresh = () => { button.disabled = !chosen(); };
    document.getElementById('select-all').addEventListener('change', (event) => {
        boxes.forEach((b) => { b.checked = event.target.checked; });
        refresh();
    });
    boxes.forEach((b) => b.addEventListener('change', refresh));
    refresh();

    // Riordino, aggiunte ecc. partono solo quando tutte le celle sono salvate
    document.querySelectorAll('#delete-form, .modal form').forEach((form) => form.addEventListener('submit', async (event) => {
        event.preventDefault();
        if (form.id === 'delete-form' &&
            !confirm('Eliminare ' + chosen() + ' unità, con le loro sottounità e gli allegati? Non si può annullare.')) return;
        await queue;
        if (failed.size) {
            const modal = form.closest('.modal');
            if (modal) bootstrap.Modal.getOrCreateInstance(modal).hide();
            failed.values().next().value.scrollIntoView({ block: 'center' });
            return;
        }
        leaving = true;
        form.submit();
    }));

    window.addEventListener('beforeunload', (event) => {
        const active = document.activeElement;
        const typing = active && active.matches('#units-table [data-field]') && read(active) !== active.dataset.saved;
        if (!leaving && (waiting || failed.size || typing)) event.preventDefault();
    });
}());
