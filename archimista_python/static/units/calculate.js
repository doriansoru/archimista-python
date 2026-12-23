// Pulsanti "Calcola" della maschera delle unità, con le regole di Archimista Ruby:
// segnatura da busta e fascicolo, titolo del fascicolo personale, classificazione dell'edilizia.
(function () {
    'use strict';

    const field = name => document.querySelector(`[name="${name}"]`);
    const value = name => ((field(name) || {}).value || '').trim();
    const PREFIXES = {folder: 'b. ', file: 'fasc. '};
    const stored = key => localStorage.getItem(`archimista-prefix-${key}`) ?? PREFIXES[key];

    function write(name, text) {
        const target = field(name);
        if (target.value.trim() && target.value.trim() !== text
            && !confirm(`Sostituire "${target.value.trim()}" con "${text}"?`)) return;
        target.value = text;
        target.dispatchEvent(new Event('input', {bubbles: true}));
        target.dispatchEvent(new Event('change', {bubbles: true}));
    }

    function bound(side) {
        const at = name => value(`unit_events-0-${side}_${name}`);
        const format = document.querySelector(`[name="unit_events-0-${side}_date_format"]:checked`);
        const kind = format ? format.value : '';
        if (kind === 'O') return '31-12-9999';
        if (kind === 'C') {
            const chosen = name => {
                const select = field(`unit_events-0-${side}_${name}`);
                return select && select.value ? select.options[select.selectedIndex].text : '';
            };
            return `${chosen('century') || 'sec. ?'} - ${chosen('century_interval') || '?'}`;
        }
        if (kind !== 'Y') return '?-?-?';
        return ['day', 'month', 'year'].map(part => at(`date_from_${part}`) || '?').join('-');
    }

    const actions = {
        reference() {
            if (!value('folder_number') || !value('file_number')) {
                return alert('I campi Busta e Fascicolo non devono essere vuoti');
            }
            write('reference_number',
                `${stored('folder')}${value('folder_number')}, ${stored('file')}${value('file_number')}`);
        },
        prefixes() {
            for (const [key, label] of [['folder', 'la busta'], ['file', 'il fascicolo']]) {
                const text = prompt(`Prefisso per ${label} (vuoto e OK: nessun prefisso)`, stored(key));
                if (text === null) return;
                localStorage.setItem(`archimista-prefix-${key}`, text);
            }
        },
        personal() {
            const name = [value('fsc_surname'), value('fsc_name')].filter(Boolean).join(', ');
            if (!name) return alert('Scrivere prima il cognome o il nome');
            const equal = field('unit_events-0-equal_bounds');
            const start = bound('start');
            write('title', `${name} [ ${start} / ${equal && equal.checked ? start : bound('end')} ]`);
        },
        building() {
            const code = value('fe_identifications-0-code');
            if (!code) return alert('Il campo Identificativo non deve essere vuoto');
            const others = ['fe_identifications-0-category', 'fe_identifications-0-identification_class',
                'fe_contexts-0-number', 'fe_contexts-0-sub_number', 'fe_identifications-0-file_year']
                .map(value).filter(Boolean);
            write('fe_contexts-0-classification', others.length ? `${code}-${others.join('.')}` : code);
        },
    };

    document.addEventListener('click', function (e) {
        const button = e.target.closest('[data-calculate]');
        if (button) actions[button.dataset.calculate]();
    });
})();
