// Suggerimenti nelle maschere: i valori degli elenchi di Archimista Ruby (terms.json e places.json,
// da db/seeds) e i compilatori registrati, mentre si scrive. Si può sempre inserire un testo diverso.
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
    let editors = [];
    async function loadEditors(typing) {
        if (!typing) editors = await fetch(EDITORS).then(r => (r.ok ? r.json() : [])).catch(() => []);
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

    async function suggest(field, typing) {
        const name = listName(field);
        if (!name) return;
        const terms = name === 'editor' ? await loadEditors(typing)
            : name === 'city' || name === 'country' ? ((await load('places.json')) || {})[name] || []
            : await unitTerms(name);
        const typed = fold(field.value.trim());
        // entrando nel campo, un valore già scelto non nasconde gli altri
        const chosen = !typing && terms.some(t => fold(Array.isArray(t) ? t[0] : t) === typed);
        const first = [], others = [];  // prima le voci che cominciano con il testo scritto
        for (const term of new Set(terms)) {
            const [value, label] = Array.isArray(term) ? term : [term, ''];
            const at = !typed || chosen ? 0 : fold(`${value} ${label}`).indexOf(typed);
            if (at === 0 && first.length < MAX) first.push(new Option(label, value));
            else if (at > 0 && others.length < MAX) others.push(new Option(label, value));
        }
        const found = [...first, ...others].slice(0, MAX);
        let list = document.getElementById('unit-suggestions');
        if (!list) {
            list = document.createElement('datalist');
            list.id = 'unit-suggestions';
            document.body.append(list);
        }
        if (document.activeElement !== field) return;
        list.replaceChildren(...found);
        field.setAttribute('list', list.id);
    }

    document.addEventListener('focusin', e => suggest(e.target, false));
    document.addEventListener('input', e => suggest(e.target, true));
})();
