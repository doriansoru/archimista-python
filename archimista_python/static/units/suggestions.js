// Suggerimenti nelle maschere: i valori degli elenchi di Archimista Ruby (terms.json e places.json,
// da db/seeds) e i compilatori registrati. Come in Ruby l'elenco si apre entrando nel campo vuoto,
// senza scrivere nulla; con un clic si riapre. Si può sempre inserire un testo diverso.
(function () {
    'use strict';

    const BASE = document.currentScript.src.replace(/[^/]+$/, '');
    const EDITORS = document.currentScript.dataset.editors;
    // nome del campo -> elenco; le righe hanno un numero nel nome (sc2_authors-0-autr)
    const FIELDS = [
        [/^sc2_authors-\d+-autr$/, 'autr'],
        [/^sc2_authors-\d+-sc2_attribution_reasons-\d+-autm$/, 'autm'],
        [/^medium$/, 'medium'],
        [/^sc2_techniques-\d+-mtct$/, 'mtct'],
        [/^sc2_scales-\d+-sca$/, 'sca'],
        [/^(mtce|sdtt|sdts)$/, null],
        [/^fsc_codes-\d+-code$/, 'fsc_code'],
        [/^iccd-(denomination|object_type)$/, null],
        [/^iccd_tech-(mtcm|mtct|mtc|mtx)$/, null],
        [/^iccd_authors-\d+-autm$/, 'iccd_autm'],
        [/^iccd_authors-\d+-role$/, 'iccd_role'],
        [/^iccd_damages-\d+-code$/, 'iccd_damage'],
        [/^\w*editors?-\d+-name$/, 'editor'],
        [/^(residence|custodian_buildings-\d+-city|\w+_events-\d+-(start|end)_date_place)$/, 'city'],
        [/^custodian_buildings-\d+-country$/, 'country'],
    ];
    const LARGE = ['iccd_denomination', 'iccd_mtc'];  // in più, le voci per opere d'arte
    const MAX = 200;
    const files = {};

    function listName(field) {
        if (!(field instanceof HTMLInputElement) || field.readOnly || field.disabled) return null;
        for (const [regex, name] of FIELDS) {
            const match = regex.exec(field.name || '');
            if (match) return name || (field.name.startsWith('iccd') ? 'iccd_' : '') + match[1];
        }
        return null;
    }

    function load(file) {
        files[file] = files[file] || fetch(BASE + file).then(r => (r.ok ? r.json() : Promise.reject(r.status)));
        return files[file].catch(() => { delete files[file]; return null; });
    }

    const fold = text => text.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

    // i compilatori possono essere appena stati aggiunti in un'altra scheda del browser
    let editors = null;
    function loadEditors(typing) {
        // scrivendo si usa l'elenco chiesto entrando nel campo, anche se deve ancora arrivare
        if (!typing || !editors) editors = fetch(EDITORS).then(r => (r.ok ? r.json() : [])).catch(() => []);
        return editors;
    }

    async function unitTerms(name) {
        const byType = ((await load('terms.json')) || {})[name] || {};
        const type = (document.getElementById('id_unit_sc2_tsk') || {value: ''}).value;
        let terms = byType[type] || byType[''] || [];
        if (name === 'medium' && !type) {
            terms = [...document.querySelectorAll('#medium_terms option')].map(o => o.value).concat(terms);
        }
        if (LARGE.includes(name)) terms = terms.concat((await load(`oa_${name}.json`)) || []);
        return terms;
    }

    // il menu: uno solo, sotto il campo in uso
    const menu = document.createElement('div');
    menu.id = 'suggestions';
    menu.setAttribute('role', 'listbox');
    menu.hidden = true;
    let current = null, active = -1, request = 0;

    function close() {
        request++;  // un elenco ancora in arrivo non riapre il menu
        menu.hidden = true;
        if (current) {
            current.setAttribute('aria-expanded', 'false');
            current.removeAttribute('aria-activedescendant');
        }
        current = null;
    }

    function place() {
        if (!current) return;
        const box = current.getBoundingClientRect(), below = innerHeight - box.bottom - 8;
        const above = below < 160 && box.top > below;
        menu.style.maxHeight = `${Math.min(280, above ? box.top - 8 : below)}px`;
        menu.style.left = `${box.left}px`;
        menu.style.width = `${box.width}px`;
        menu.style.top = above ? 'auto' : `${box.bottom + 2}px`;
        menu.style.bottom = above ? `${innerHeight - box.top + 2}px` : 'auto';
    }

    function highlight(index) {
        const options = menu.children;
        if (options[active]) options[active].setAttribute('aria-selected', 'false');
        active = (index + options.length) % options.length;
        options[active].setAttribute('aria-selected', 'true');
        options[active].scrollIntoView({block: 'nearest'});
        current.setAttribute('aria-activedescendant', options[active].id);
    }

    function choose(option) {
        const field = current;
        close();
        field.value = option.dataset.value;
        // le altre parti della maschera vedono il valore come se fosse stato scritto
        field.dispatchEvent(new CustomEvent('input', {bubbles: true, detail: 'chosen'}));
        field.dispatchEvent(new Event('change', {bubbles: true}));
    }

    function option([value, label], index) {
        const item = document.createElement('div');
        item.id = `suggestion-${index}`;
        item.setAttribute('role', 'option');
        item.dataset.value = value;
        item.textContent = value;
        if (label) {
            const note = document.createElement('small');
            note.textContent = label;
            item.append(' ', note);
        }
        return item;
    }

    async function suggest(field, typing) {
        const name = listName(field);
        if (!name) return;
        const mine = ++request;
        const terms = name === 'editor' ? await loadEditors(typing)
            : name === 'city' || name === 'country' ? ((await load('places.json')) || {})[name] || []
            : await unitTerms(name);
        if (mine !== request || document.activeElement !== field) return;
        const typed = fold(field.value.trim());
        // aprendo l'elenco, un valore già scelto non nasconde gli altri
        const chosen = !typing && terms.some(t => fold(Array.isArray(t) ? t[0] : t) === typed);
        const first = [], others = [];  // prima le voci che cominciano con il testo scritto
        for (const term of new Set(terms)) {
            const [value, label] = Array.isArray(term) ? term : [term, ''];
            const at = !typed || chosen ? 0 : fold(`${value} ${label}`).indexOf(typed);
            if (at === 0 && first.length < MAX) first.push([value, label]);
            else if (at > 0 && others.length < MAX) others.push([value, label]);
        }
        const found = [...first, ...others].slice(0, MAX);
        if (!found.length) return close();
        if (!menu.isConnected) document.body.append(menu);
        menu.replaceChildren(...found.map(option));
        active = -1;
        current = field;
        field.setAttribute('aria-expanded', 'true');
        field.removeAttribute('aria-activedescendant');
        menu.hidden = false;
        place();
        menu.scrollTop = 0;
    }

    // la freccia nel campo dice che c'è un elenco; il browser non ci mette sopra i suoi suggerimenti
    function mark(root) {
        root.querySelectorAll('input').forEach(function (field) {
            if (!listName(field)) return;
            field.classList.add('has-suggestions');
            const attributes = {autocomplete: 'off', role: 'combobox', 'aria-expanded': 'false',
                                'aria-autocomplete': 'list', 'aria-controls': menu.id};
            for (const [key, value] of Object.entries(attributes)) field.setAttribute(key, value);
        });
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => mark(document));
    else mark(document);
    document.addEventListener('formset:added', e => mark(e.target));

    document.addEventListener('focusin', e => { if (!e.target.value) suggest(e.target, false); });
    document.addEventListener('click', e => { if (e.target !== current) suggest(e.target, false); });
    document.addEventListener('input', e => { if (e.detail !== 'chosen') suggest(e.target, true); });
    document.addEventListener('focusout', close);
    document.addEventListener('keydown', function (e) {
        if (e.isComposing || e.ctrlKey || e.altKey || e.metaKey) return;
        if (!current) {
            if (e.key === 'ArrowDown' && listName(e.target)) {
                e.preventDefault();
                suggest(e.target, false);
            }
        } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault();
            highlight(e.key === 'ArrowDown' ? active + 1 : active < 0 ? -1 : active - 1);
        } else if (e.key === 'Enter' && active >= 0) {
            e.preventDefault();
            choose(menu.children[active]);
        } else if (e.key === 'Escape') {
            e.preventDefault();
            close();
        }
    });
    // il campo resta attivo mentre si sceglie o si scorre l'elenco
    menu.addEventListener('mousedown', e => e.preventDefault());
    menu.addEventListener('click', function (e) {
        const item = e.target.closest('[role="option"]');
        if (item) choose(item);
    });
    addEventListener('resize', place);
    document.addEventListener('scroll', e => { if (e.target !== menu) place(); }, true);
})();
