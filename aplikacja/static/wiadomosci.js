/* Zakładka "Wiadomości i komunikaty": filtry, wyszukiwanie, stronicowanie, ulubione. */
(function () {
  const $ = (id) => document.getElementById(id);
  const S = { typ: 'najwazniejsze', q: '', od: '', do: '', offset: 0, razem: 0, zaladowane: false, nr: 0 };
  const ETYKIETY = { najwazniejsze: ['wiadomość', 'komunikat ESPI', 'podsumowanie rynku'], wszystkie: null, spolka: 'wiadomość', espi: 'komunikat ESPI', podsumowanie: 'podsumowanie rynku', rynek: 'rynek', ulubione: 'ulubione' };

  function url() {
    const p = new URLSearchParams({ typ: S.typ, limit: '40', offset: String(S.offset) });
    if (S.q) p.set('q', S.q);
    if (S.od) p.set('od', S.od);
    if (S.do) p.set('do', S.do);
    return '/api/wiadomosci?' + p;
  }

  async function laduj(dopisz) {
    const nr = ++S.nr;
    if (!dopisz) S.offset = 0;
    const lista = $('wd-lista');
    let d;
    try { d = await W.api(url()); } catch (e) { $('wd-licznik').textContent = 'Nie udało się wczytać wiadomości: ' + e.message; return; }
    if (nr !== S.nr) return; // nowsze zapytanie w drodze
    S.zaladowane = true; S.razem = d.razem;
    if (!dopisz) lista.replaceChildren();
    d.wiadomosci.forEach((n) => lista.append(W.karta(n, {
      poZmianie: (x) => { if (S.typ === 'ulubione' && !x.ulubiona) laduj(false); },
    })));
    S.offset += d.wiadomosci.length;
    if (!d.razem) {
      lista.replaceChildren(W.el('li', 'empty', S.typ === 'ulubione'
        ? 'Nie masz jeszcze ulubionych wiadomości. Kliknij ☆ przy wiadomości, aby ją zapisać.'
        : 'Brak wiadomości dla tych filtrów.'));
    }
    $('wd-licznik').textContent = `Znaleziono ${W.f0(d.razem)} · pokazano ${W.f0(Math.min(S.offset, d.razem))}`;
    $('wd-wiecej').hidden = S.offset >= d.razem;
    // liczniki na przyciskach filtrów
    document.querySelectorAll('#wd-typ button').forEach((b) => {
      const k = ETYKIETY[b.dataset.typ];
      const n = k == null ? Object.entries(d.liczniki).filter(([t]) => t !== 'ulubione').reduce((s, [, v]) => s + v, 0)
        : Array.isArray(k) ? k.reduce((s, x) => s + (d.liczniki[x] || 0), 0) : d.liczniki[k] || 0;
      const nazwa = b.dataset.nazwa || (b.dataset.nazwa = b.textContent);
      b.textContent = `${nazwa} (${W.f0(n)})`;
    });
  }

  document.querySelectorAll('#wd-typ button').forEach((b) => b.addEventListener('click', () => {
    S.typ = b.dataset.typ;
    document.querySelectorAll('#wd-typ button').forEach((x) => x.classList.toggle('on', x === b));
    laduj(false);
  }));
  let t;
  $('wd-q').addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { S.q = $('wd-q').value.trim(); laduj(false); }, 300); });
  $('wd-od').addEventListener('change', () => { S.od = $('wd-od').value; laduj(false); });
  $('wd-do').addEventListener('change', () => { S.do = $('wd-do').value; laduj(false); });
  $('wd-wiecej').addEventListener('click', () => laduj(true));

  W.zmiany.add(() => { if (S.zaladowane && $('panel-wiadomosci').hidden) S.nieaktualne = true; });

  window.WD = {
    pokaz() { if (!S.zaladowane || S.nieaktualne) { S.nieaktualne = false; laduj(false); } },
  };
})();
