// Pagina del complesso: i livelli si aprono sul posto e il contenuto si carica alla prima apertura.
// Quelli aperti o chiusi si ricordano finché la finestra resta aperta: tornando indietro si ritrovano.
(function () {
    const KEY = 'archimista-levels';
    const remembered = JSON.parse(sessionStorage.getItem(KEY) || '{}');

    async function load(box) {
        const content = box.querySelector(':scope > .level-content');
        if (content.childElementCount) return;
        content.innerHTML = '<p class="text-muted small mb-0">Caricamento…</p>';
        try {
            const response = await fetch(box.dataset.url);
            // sessione scaduta: arriverebbe la pagina di accesso
            if (!response.ok || response.redirected) throw new Error(response.status);
            content.innerHTML = await response.text();
            prepare(content);
        } catch (e) {
            content.innerHTML = '';
            box.open = false;
            alert('Non è stato possibile aprire il livello. Ricarica la pagina e riprova.');
        }
    }

    function prepare(root) {
        root.querySelectorAll('details[data-level]').forEach(function (box) {
            const id = box.dataset.level;
            if (id in remembered) box.open = remembered[id];
            if (box.open) load(box);
            box.addEventListener('toggle', function () {
                remembered[id] = box.open;
                sessionStorage.setItem(KEY, JSON.stringify(remembered));
                if (box.open) load(box);
            });
        });
    }

    document.querySelectorAll('#serie-sottofondi ~ .levels').forEach(prepare);
})();
