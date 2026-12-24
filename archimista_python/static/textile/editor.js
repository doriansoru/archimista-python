// Editor visuale (Quill 2) per i campi in formato Textile: <textarea class="textile">.
// Ripreso da Archimista 4 della Provincia di Lucca (public/javascripts/textile-editor.js).
//
// Il dato resta Textile: lo leggono schede, report ed export (archive/textile.py, stesse regole).
// Formati: *grassetto*, _corsivo_, "testo":https://link, righe "* " e "# " (elenchi).
// - Un campo non modificato si salva identico, carattere per carattere.
// - Un testo che l'editor non riprodurrebbe uguale si apre come testo semplice.
// - Il pulsante "Textile" mostra il testo con i simboli, modificabile a mano.
(function () {
    'use strict';

    const TITLES = {
        'button.ql-bold': 'Grassetto',
        'button.ql-italic': 'Corsivo',
        'button.ql-list[value="ordered"]': 'Elenco numerato',
        'button.ql-list[value="bullet"]': 'Elenco puntato',
        'button.ql-link': 'Collegamento',
        'button.ql-clean': 'Togli la formattazione',
    };

    // ---- Textile -> contenuto dell'editor (Delta di Quill) ----

    const AFTER_LINK = /^[.,;:!?)\]]*(?:\s|$)/;
    const PATTERNS = [
        // la punteggiatura finale resta fuori dall'indirizzo
        ['link', /"([^"\n]+)":(https?:\/\/[^\s"<>](?:[^\s"<>]*[^\s"<>.,;:!?)\]])?)(?=[.,;:!?)\]]*(?:\s|$))/],
        ['bold', /(^|[\s(\["'])\*(?=\S)([^*\n]*?\S)\*(?=$|[\s.,;:!?)\]"'])/],
        ['italic', /(^|[\s(\["'])_(?=\S)([^_\n]*?\S)_(?=$|[\s.,;:!?)\]"'])/],
    ];

    function parseInline(text, attributes, ops) {
        const push = (insert, attrs) => { if (insert) ops.push({ insert, attributes: attrs }); };
        while (text) {
            let best = null;
            for (const [kind, regex] of PATTERNS) {
                const match = attributes[kind] ? null : regex.exec(text);
                if (!match) continue;
                const start = match.index + (kind === 'link' ? 0 : match[1].length);
                if (!best || start < best.start) best = { match, kind, start };
            }
            if (!best) break;
            const { match, kind, start } = best;
            push(text.slice(0, start), attributes);
            if (kind === 'link') push(match[1], { ...attributes, link: match[2] });
            else parseInline(match[2], { ...attributes, [kind]: true }, ops);
            text = text.slice(match.index + match[0].length);
        }
        push(text, attributes);
    }

    const normalize = text => String(text || '').replace(/\r\n?/g, '\n');

    function toDelta(text) {
        const ops = [];
        for (const line of normalize(text).split('\n')) {
            const item = /^([*#]) (.*)$/.exec(line);
            parseInline(item ? item[2] : line, {}, ops);
            ops.push(item ? { insert: '\n', attributes: { list: item[1] === '#' ? 'ordered' : 'bullet' } }
                          : { insert: '\n' });
        }
        return { ops };
    }

    // ---- contenuto dell'editor -> Textile ----

    // Righe del Delta: { chars: [{ c, bold, italic, link }], list }
    function deltaLines(delta) {
        const lines = [];
        let chars = [];
        for (const { insert, attributes = {} } of delta.ops) {
            if (typeof insert !== 'string') continue;
            for (const c of insert) {
                if (c === '\n') {
                    lines.push({ chars, list: attributes.list });
                    chars = [];
                } else {
                    chars.push({ c, bold: !!attributes.bold, italic: !!attributes.italic, link: attributes.link || '' });
                }
            }
        }
        if (chars.length) lines.push({ chars });
        return lines;
    }

    // Intervalli consecutivi con lo stesso valore di un attributo
    function runs(chars, kind) {
        const out = [];
        for (let start = 0, end; start < chars.length; start = end) {
            for (end = start; end < chars.length && chars[end][kind] === chars[start][kind];) end++;
            out.push([start, end, chars[start][kind]]);
        }
        return out;
    }

    // Textile segna solo parole intere: una formattazione che finisce a metà parola si estende,
    // e gli spazi ai bordi restano fuori.
    function snap(chars, kind) {
        const symbol = kind === 'bold' ? '*' : '_';
        const set = (from, to, value) => { for (let i = from; i < to; i++) chars[i][kind] = value; };
        const sameLink = i => chars[i].link && chars[i].link === chars[i - 1].link;
        for (let [start, end, on] of runs(chars, kind)) {
            if (!on) continue;
            set(start, end, false);
            while (start < end && /\s/.test(chars[start].c)) start++;
            while (end > start && /\s/.test(chars[end - 1].c)) end--;
            if (start === end) continue;
            while (start > 0 && (sameLink(start) || !/[\s(\["']/.test(chars[start - 1].c))) start--;
            while (end < chars.length && (sameLink(end) || !/[\s.,;:!?)\]"']/.test(chars[end].c))) end++;
            // il simbolo dentro al testo chiuderebbe la formattazione prima del tempo
            if (!chars.slice(start, end).some(x => x.c === symbol || x.link.includes(symbol))) set(start, end, true);
        }
    }

    const escapeChar = c => '%' + c.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0');

    // Indirizzo scrivibile in Textile: con http(s), senza spazi e senza punteggiatura in fondo
    function cleanUrl(url) {
        url = String(url || '').trim();
        if (/^[\w-]+(\.[\w-]+)+([/?#:]|$)/.test(url)) url = 'https://' + url;
        return url.replace(/[\s"<>]/g, c => encodeURIComponent(c)).replace(/[.,;:!?)\]]+$/, s => [...s].map(escapeChar).join(''));
    }

    function writeLinks(chars) {
        return runs(chars, 'link').map(([start, end, link]) => {
            const text = chars.slice(start, end).map(x => x.c).join('');
            if (!/^https?:\/\/./.test(link) || !text.trim()) return text;
            const [, before, body, after] = /^(\s*)([^]*?)(\s*)$/.exec(text);
            let open = false;
            const label = body.replace(/"/g, () => ((open = !open) ? '“' : '”'));
            const next = chars[end];
            const rest = after + (next && next.link ? 'x' : chars.slice(end).map(x => x.c).join(''));
            // senza uno spazio la parola seguente diventerebbe parte dell'indirizzo
            return `${before}"${label}":${link}${AFTER_LINK.test(rest) ? '' : ' '}${after}`;
        }).join('');
    }

    function writeLine(chars) {
        return runs(chars, 'bold').map(([start, end, bold]) => {
            const part = chars.slice(start, end);
            const text = runs(part, 'italic').map(([from, to, italic]) => {
                const inner = writeLinks(part.slice(from, to));
                return italic ? inner.replace(/^(\s*)([^]*?)(\s*)$/, (_, a, b, c) => (b ? `${a}_${b}_${c}` : a + c)) : inner;
            }).join('');
            return bold ? `*${text}*` : text;
        }).join('');
    }

    // Testo visibile, per controllare che nessun simbolo resti in vista
    function visible(text) {
        const ops = [];
        parseInline(text, {}, ops);
        return ops.map(op => op.insert).join('').replace(/[\s"“”]/g, '');
    }

    function serializeLine(chars) {
        const plain = chars.map(x => x.c).join('');
        if (!chars.some(x => x.bold || x.italic || x.link)) return plain;
        let first;
        for (const kinds of [['bold', 'italic', 'link'], ['bold', 'link'], ['italic', 'link'], ['link']]) {
            const line = chars.map(x => ({
                c: x.c,
                bold: x.bold && kinds.includes('bold'),
                italic: x.italic && kinds.includes('italic'),
                link: x.link && cleanUrl(x.link),
            }));
            snap(line, 'bold');
            snap(line, 'italic');
            const text = writeLine(line);
            if (first === undefined) first = text;
            if (visible(text) === plain.replace(/[\s"“”]/g, '')) return text;
        }
        return first;  // simboli scritti a mano nell'editor: valgono come formattazione
    }

    function fromDelta(delta) {
        return deltaLines(delta).map(({ chars, list }) =>
            ({ bullet: '* ', ordered: '# ' }[list] || '') + serializeLine(chars)).join('\n');
    }

    // ---- campo ----

    function setup(textarea) {
        if (textarea.closest('.textile-field') || textarea.name.includes('__prefix__')) return;
        const field = document.createElement('div');
        field.className = 'textile-field';
        textarea.before(field);
        const notice = document.createElement('div');
        notice.className = 'textile-notice';
        notice.textContent = "Formattazione non gestita dall'editor visuale: il testo si modifica con i simboli Textile.";
        const editor = document.createElement('div');
        editor.className = 'textile-editor';
        const box = document.createElement('div');
        editor.append(box);
        const toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'btn btn-sm btn-outline-secondary py-0 textile-toggle';
        toggle.textContent = 'Textile';
        toggle.title = 'Mostra il testo con i simboli di formattazione (Textile)';
        field.append(notice, editor, textarea, toggle);

        const quill = new Quill(box, {
            theme: 'snow',
            formats: ['bold', 'italic', 'link', 'list'],
            placeholder: textarea.placeholder,
            modules: {
                toolbar: [['bold', 'italic'], [{ list: 'ordered' }, { list: 'bullet' }], ['link', 'clean']],
                // Tab passa al campo successivo; "1903. " a inizio riga non diventa un elenco
                keyboard: { bindings: { 'tab': null, 'indent': null, 'outdent': null, 'list autofill': null } },
            },
        });
        for (const [selector, title] of Object.entries(TITLES)) {
            for (const button of editor.querySelectorAll('.ql-toolbar ' + selector)) {
                button.title = title;
                button.setAttribute('aria-label', title);
            }
        }
        const tooltipInput = editor.querySelector('.ql-tooltip input');
        if (tooltipInput) tooltipInput.dataset.link = 'https://…';
        quill.root.style.minHeight = `calc(${Math.max(textarea.rows, 2) * 1.5}em + 24px)`;
        const label = textarea.id && document.querySelector(`label[for="${CSS.escape(textarea.id)}"]`);
        const near = label || (field.parentNode.querySelector(':scope > label'));
        quill.root.setAttribute('aria-label', near ? near.textContent.trim() : 'Testo');
        quill.root.setAttribute('role', 'textbox');
        quill.root.setAttribute('aria-multiline', 'true');
        if (label) label.addEventListener('click', () => { if (!field.classList.contains('as-text')) quill.focus(); });

        // false se l'editor non restituirebbe esattamente lo stesso testo
        function showEditor() {
            const text = normalize(textarea.value);
            quill.setContents(toDelta(text), 'silent');
            const same = fromDelta(quill.getContents()) === text;
            quill.history.clear();
            field.classList.toggle('as-text', !same);
            notice.hidden = same;
            toggle.setAttribute('aria-pressed', String(!same));
            toggle.classList.toggle('active', !same);
            return same;
        }

        showEditor();
        toggle.addEventListener('click', () => {
            if (field.classList.contains('as-text')) {
                if (showEditor()) quill.focus();
                return;
            }
            field.classList.add('as-text');
            toggle.classList.add('active');
            toggle.setAttribute('aria-pressed', 'true');
            textarea.focus();
        });
        // la textarea, che è il campo salvato, cambia solo se si scrive nell'editor
        quill.on('text-change', (delta, old, source) => {
            if (source === 'silent') return;
            textarea.value = fromDelta(quill.getContents());
            textarea.dispatchEvent(new Event('change', { bubbles: true }));
        });
    }

    // Prepara i campi di una pagina o di una riga aggiunta
    function init(root) {
        (root || document).querySelectorAll('textarea.textile').forEach(setup);
    }

    // Toglie l'editor da una riga clonata: resta la textarea, da passare di nuovo a init()
    function strip(root) {
        root.querySelectorAll('.textile-field').forEach(field => field.replaceWith(field.querySelector(':scope > textarea')));
    }

    window.ArchimistaTextile = { init, strip, toDelta, fromDelta };
    document.addEventListener('DOMContentLoaded', () => init(document));
})();
