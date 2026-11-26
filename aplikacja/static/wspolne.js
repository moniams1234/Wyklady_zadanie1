/* Funkcje wspólne dla zakładek: formaty, zapytania do serwera, karta wiadomości z gwiazdką. */
(function () {
  const pl = d3.formatLocale({ decimal: ',', thousands: ' ', grouping: [3], currency: ['', ' zł'] });
  const W = window.W = {
    pl,
    f2: pl.format(',.2f'), f1: pl.format(',.1f'), f0: pl.format(',.0f'),
    fdl(s) { if (!s) return ''; const [y, m, d] = s.slice(0, 10).split('-'); return `${d}.${m}.${y}` + (s.length > 10 ? ' ' + s.slice(11, 16) : ''); },
    pct(v) { return v == null || isNaN(v) ? '–' : (v > 0 ? '+' : v < 0 ? '−' : '') + pl.format(',.1f')(Math.abs(v)) + '%'; },
    klasa(v) { return v == null ? 'flat' : v > 0.005 ? 'up' : v < -0.005 ? 'down' : 'flat'; },
    el(tag, cls, txt) { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; },
    async api(url, body) {
      const opt = body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {};
      const r = await fetch(url, opt);
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.blad || ('Błąd ' + r.status));
      return j;
    },
    zmiany: new Set(), // nasłuchujący na zmianę ulubionych/notatek (odświeżają swoje widoki)
    zmieniono() { W.zmiany.forEach((fn) => { try { fn(); } catch (e) { console.error(e); } }); },
    TYP: {
      'wiadomość': ['O Asseco', 't-spolka'],
      'komunikat ESPI': ['Komunikat ESPI', 't-espi'],
      'rynek': ['Rynek', 't-rynek'],
      'podsumowanie rynku': ['Podsumowanie sesji', 't-pods'],
    },
    gwiazdka(n, poZmianie) {
      const b = W.el('button', 'star small' + (n.ulubiona ? ' on' : ''), n.ulubiona ? '★' : '☆');
      b.type = 'button';
      const opis = () => (n.ulubiona ? 'Usuń z ulubionych' : 'Dodaj do ulubionych');
      b.title = opis(); b.setAttribute('aria-label', opis()); b.setAttribute('aria-pressed', n.ulubiona ? 'true' : 'false');
      b.onclick = async (ev) => {
        ev.stopPropagation();
        b.disabled = true;
        try {
          await W.api('/api/ulubione_wiadomosci', { id: n.id, ulubiona: !n.ulubiona });
          n.ulubiona = !n.ulubiona;
          b.className = 'star small' + (n.ulubiona ? ' on' : ''); b.textContent = n.ulubiona ? '★' : '☆';
          b.title = opis(); b.setAttribute('aria-label', opis()); b.setAttribute('aria-pressed', n.ulubiona ? 'true' : 'false');
          if (poZmianie) poZmianie(n);
          W.zmieniono();
        } catch (e) { b.title = 'Nie zapisano: ' + e.message; }
        b.disabled = false;
      };
      return b;
    },
    // Karta wiadomości: typ, czas, źródło, tytuł (link), treść z rozwijaniem, gwiazdka, przejście do dnia.
    karta(n, opt = {}) {
      const li = W.el('li', 'wd-item');
      const top = W.el('div', 'wd-top');
      const [nazwa, cls] = W.TYP[n.typ] || [n.typ, ''];
      top.append(W.gwiazdka(n, opt.poZmianie), W.el('span', 'badge ' + cls, nazwa), W.el('span', 'meta', W.fdl(n.czas) + ' · ' + n.zrodlo));
      const sp = W.el('span', 'wd-sp'); top.append(sp);
      if (opt.dzien !== false && n.sesja && window.APP) {
        const b = W.el('button', 'btn link', 'Sesja ' + W.fdl(n.sesja) + ' →'); b.type = 'button';
        b.title = 'Pokaż ten dzień na wykresie notowań';
        b.onclick = () => window.APP.idzDoDnia(n.sesja);
        top.append(b);
      }
      li.append(top);
      const h = W.el('div', 'wd-title');
      if (/^https?:\/\//.test(n.url || '')) { const a = W.el('a', '', n.tytul); a.href = n.url; a.target = '_blank'; a.rel = 'noopener'; h.append(a); }
      else h.textContent = n.tytul;
      li.append(h);
      if (n.lead) {
        const p = W.el('p', 'wd-lead', n.lead);
        li.append(p);
        if (n.lead.length > (opt.skrot || 260)) {
          p.classList.add('clamp');
          const more = W.el('button', 'btn link', 'Rozwiń'); more.type = 'button';
          more.setAttribute('aria-expanded', 'false');
          more.onclick = () => { const z = p.classList.toggle('clamp'); more.textContent = z ? 'Rozwiń' : 'Zwiń'; more.setAttribute('aria-expanded', z ? 'false' : 'true'); };
          li.append(more);
          // przycisk tylko, gdy tekst rzeczywiście się nie mieści
          requestAnimationFrame(() => { if (p.isConnected && p.scrollHeight <= p.clientHeight + 1) { p.classList.remove('clamp'); more.remove(); } });
        }
      }
      return li;
    },
  };
})();
