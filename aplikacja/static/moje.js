/* Zakładka "Moje notatki i ulubione": wszystkie notatki, ulubione dni i ulubione wiadomości. */
(function () {
  const $ = (id) => document.getElementById(id);
  const el = W.el;
  const DNI = ['niedziela', 'poniedziałek', 'wtorek', 'środa', 'czwartek', 'piątek', 'sobota'];
  const S = { dane: null, q: '', zaladowane: false };

  const dzienTyg = (d) => DNI[new Date(d + 'T00:00:00Z').getUTCDay()];

  async function laduj() {
    try { S.dane = await W.api('/api/moje'); } catch (e) { $('mj-licznik').textContent = 'Nie udało się wczytać: ' + e.message; return; }
    S.zaladowane = true;
    const d = S.dane;
    $('mj-licznik').textContent = `${d.notatki.length} notatek · ${d.ulubione_dni.length} ulubionych dni · ${d.ulubione_wiadomosci.length} ulubionych wiadomości`;
    notatki(); dni(); wiadomosci();
  }

  function naglowekDnia(data, zmiana) {
    const b = el('button', 'mj-day'); b.type = 'button';
    b.title = 'Pokaż ten dzień na wykresie notowań';
    b.append(el('b', '', W.fdl(data)), el('span', 'meta', ' ' + dzienTyg(data) + ' '));
    if (zmiana != null) b.append(el('span', W.klasa(zmiana), 'Asseco ' + W.pct(zmiana)));
    b.append(el('span', 'meta', ' →'));
    b.onclick = () => window.APP.idzDoDnia(data);
    return b;
  }

  function notatki() {
    const ul = $('mj-notatki'); ul.replaceChildren();
    const q = S.q.toLowerCase();
    const lista = S.dane.notatki.filter((n) => !q || n.tekst.toLowerCase().includes(q) || W.fdl(n.data).includes(q));
    if (!lista.length) {
      ul.append(el('li', 'empty', S.dane.notatki.length ? 'Żadna notatka nie pasuje do wyszukiwania.'
        : 'Nie masz jeszcze notatek. Wybierz dzień w zakładce Notowania i dopisz notatkę w panelu dnia.'));
      return;
    }
    let ostatni = null, grupa = null;
    lista.forEach((n) => {
      if (n.data !== ostatni) {
        ostatni = n.data;
        const li = el('li', 'mj-group');
        const h = el('div', 'mj-ghead'); h.append(naglowekDnia(n.data, n.zmiana));
        if (n.ulubiony) h.append(el('span', 'mk mk-fav', '★'));
        grupa = el('div', 'mj-notes');
        li.append(h, grupa); ul.append(li);
      }
      grupa.append(notatka(n));
    });
  }

  function notatka(n) {
    const box = el('div', 'note');
    box.append(el('div', '', n.tekst));
    box.append(el('div', 'meta', 'dodano ' + n.utworzono + (n.zmieniono !== n.utworzono ? ' · zmieniono ' + n.zmieniono : '')));
    const acts = el('div', 'acts');
    const ed = el('button', 'btn link', 'Edytuj'); ed.type = 'button';
    const del = el('button', 'btn link', 'Usuń'); del.type = 'button';
    let potw = false;
    del.onclick = async () => {
      if (!potw) { potw = true; del.textContent = 'Na pewno usunąć?'; setTimeout(() => { potw = false; del.textContent = 'Usuń'; }, 4000); return; }
      try { await W.api('/api/notatki/usun', { id: n.id }); W.zmieniono(); } catch (e) { del.textContent = 'Błąd: ' + e.message; }
    };
    ed.onclick = () => {
      const ta = el('textarea'); ta.value = n.tekst; ta.id = 'mj-edit-' + n.id; ta.setAttribute('aria-label', 'Edycja notatki');
      const row = el('div', 'form-row');
      const er = el('span', 'err');
      const cn = el('button', 'btn', 'Anuluj'); cn.type = 'button'; cn.onclick = () => notatki();
      const sv = el('button', 'btn primary', 'Zapisz'); sv.type = 'button';
      sv.onclick = async () => { try { await W.api('/api/notatki', { id: n.id, tekst: ta.value }); W.zmieniono(); } catch (e) { er.textContent = e.message; } };
      ta.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) sv.click(); });
      row.append(er, cn, sv);
      box.replaceChildren(ta, row); ta.focus();
    };
    acts.append(ed, del); box.append(acts);
    return box;
  }

  function dni() {
    const ul = $('mj-dni'); ul.replaceChildren();
    if (!S.dane.ulubione_dni.length) { ul.append(el('li', 'empty', 'Brak ulubionych dni. Oznacz dzień gwiazdką ☆ w panelu dnia w zakładce Notowania.')); return; }
    S.dane.ulubione_dni.forEach((u) => {
      const li = el('li', 'mj-fav');
      const top = el('div', 'mj-ghead'); top.append(naglowekDnia(u.data, u.zmiana));
      const rm = el('button', 'star small on', '★'); rm.type = 'button'; rm.title = 'Usuń z ulubionych'; rm.setAttribute('aria-label', 'Usuń dzień ' + W.fdl(u.data) + ' z ulubionych');
      rm.onclick = async () => { await W.api('/api/ulubione', { data: u.data, ulubiony: false }); W.zmieniono(); };
      top.append(el('span', 'wd-sp'), rm);
      li.append(top);
      if (u.komentarz) li.append(el('p', 'mj-kom', u.komentarz));
      if (u.notatek) li.append(el('div', 'meta', u.notatek === 1 ? '1 notatka' : u.notatek + ' notatki'));
      ul.append(li);
    });
  }

  function wiadomosci() {
    const ul = $('mj-wiadomosci'); ul.replaceChildren();
    if (!S.dane.ulubione_wiadomosci.length) { ul.append(el('li', 'empty', 'Brak ulubionych wiadomości. Kliknij ☆ przy wiadomości lub komunikacie, aby go zapisać.')); return; }
    S.dane.ulubione_wiadomosci.forEach((n) => ul.append(W.karta(n, { skrot: 200 })));
  }

  let t;
  $('mj-q').addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { S.q = $('mj-q').value.trim(); if (S.dane) notatki(); }, 200); });
  W.zmiany.add(() => { if (S.zaladowane && !$('panel-moje').hidden) laduj(); else S.nieaktualne = true; });

  window.MJ = { pokaz() { if (!S.zaladowane || S.nieaktualne) { S.nieaktualne = false; laduj(); } } };
})();
