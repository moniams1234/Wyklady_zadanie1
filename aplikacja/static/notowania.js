/* Zakładka "Notowania i wiadomości": wykres, panel dnia, notatki, ulubione. */
(function () {
  const pl = d3.formatLocale({ decimal: ',', thousands: ' ', grouping: [3], currency: ['', ' zł'] });
  const f2 = pl.format(',.2f'), f1 = pl.format(',.1f'), f0 = pl.format(',.0f');
  const fd = d3.utcFormat('%d.%m.%Y'), fdl = (s) => { const [y, m, d] = s.split('-'); return `${d}.${m}.${y}`; };
  const DNI = ['niedziela', 'poniedziałek', 'wtorek', 'środa', 'czwartek', 'piątek', 'sobota'];
  const NAZWY = { ACP: 'Asseco Poland', WIG20: 'WIG20', WIG: 'WIG', mWIG40: 'mWIG40', sWIG80: 'sWIG80' };
  const KOLOR = { ACP: 'var(--c0)', WIG20: 'var(--c1)', WIG: 'var(--c2)', mWIG40: 'var(--c4)', sWIG80: 'var(--c3)' };
  const S = { not: null, prz: null, zakres: (new URLSearchParams(location.search)).get('z') || '1R', tryb: (new URLSearchParams(location.search)).get('t') || 'kurs', idx: new Set(['WIG20', 'WIG']), dzien: null, zaladowane: false };
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const pct = (v) => v == null || isNaN(v) ? '–' : (v > 0 ? '+' : v < 0 ? '−' : '') + f1(Math.abs(v)) + '%';
  const klasa = (v) => v == null ? 'flat' : v > 0.005 ? 'up' : v < -0.005 ? 'down' : 'flat';
  const num = (v, sym) => v == null ? '–' : (sym === 'ACP' ? f2(v) : f1(v));
  const parse = (s) => new Date(s + 'T00:00:00Z');

  async function api(url, body) {
    const opt = body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {};
    const r = await fetch(url, opt);
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.blad || ('Błąd ' + r.status));
    return j;
  }

  function sesjaDla(czas) {
    // wiadomość wpływa na sesję: ta sama data do 17:00, później następna sesja
    const acp = S.not && S.not.ACP; if (!acp) return null;
    const d = czas.slice(0, 10), t = czas.slice(11, 16) || '00:00';
    const i = d3.bisectLeft(acp.map((r) => r[0]), d);
    if (i >= acp.length) return null;
    if (acp[i][0] === d && t > '17:00') return i + 1 < acp.length ? acp[i + 1][0] : null;
    return acp[i][0];
  }

  async function laduj() {
    const [not, prz] = await Promise.all([api('/api/notowania'), api('/api/przeglad')]);
    S.not = not; S.prz = prz; S.zaladowane = true;
    const acp = not.ACP || [];
    if (!S.dzien && acp.length) S.dzien = acp[acp.length - 1][0];
    status();
    if (S.cel) { ustawZakresDla(S.cel); S.cel = null; }
    kursy(); rysuj(); dzien();
  }

  async function status() {
    try {
      const s = await api('/api/status');
      const acp = S.not && S.not.ACP, ost = acp && acp.length ? fdl(acp[acp.length - 1][0]) : '–';
      const txt = $('nt-status-txt'), b = $('nt-odswiez');
      if (s.trwa) { txt.textContent = 'Trwa pobieranie danych…'; b.disabled = true; return true; }
      b.disabled = false;
      let t = `Ostatnia sesja w bazie: ${ost} · odświeżono: ${s.ostatnie_ok ? fdl(s.ostatnie_ok.slice(0, 10)) + s.ostatnie_ok.slice(10) : 'nigdy'}`;
      if (s.ostatnie && s.ostatnie.status !== 'ok') t += ' · ostatnia próba z błędem (szczegóły w opisie odświeżeń)';
      txt.textContent = t;
      txt.title = s.ostatnie ? s.ostatnie.opis : '';
      return false;
    } catch (e) { $('nt-status-txt').textContent = 'Brak połączenia z aplikacją. Uruchom uruchom.bat.'; return false; }
  }

  $('nt-odswiez').addEventListener('click', async () => {
    $('nt-odswiez').disabled = true;
    await api('/api/odswiez', {}).catch(() => {});
    const czekaj = async () => { if (await status()) setTimeout(czekaj, 3000); else laduj(); };
    setTimeout(czekaj, 1500);
  });

  function kursy() {
    const box = $('nt-quotes'); box.replaceChildren();
    ['ACP', 'WIG20', 'WIG', 'mWIG40', 'sWIG80'].forEach((sym) => {
      const s = S.not[sym] || [];
      const a = s[s.length - 1], b = s[s.length - 2];
      const q = el('div', 'q' + (sym === 'ACP' ? ' main' : ''));
      q.append(el('h3', '', NAZWY[sym] + (sym === 'ACP' ? ' (PLN)' : '')));
      q.append(el('div', 'v', a ? num(a[1], sym) : '–'));
      const ch = a && b ? (a[1] / b[1] - 1) * 100 : null;
      const c = el('div', 'c');
      c.append(el('span', klasa(ch), pct(ch)), document.createTextNode(a ? ' · ' + fdl(a[0]) : ''));
      q.append(c);
      box.append(q);
    });
  }

  function okno() {
    const acp = S.not.ACP; const last = parse(acp[acp.length - 1][0]);
    const od = new Date(last);
    const m = { '1M': 1, '3M': 3, '6M': 6, '1R': 12, '3R': 36, '5R': 60, MAX: 120 }[S.zakres];
    if (S.zakres === 'YTD') { od.setUTCMonth(0); od.setUTCDate(1); } else od.setUTCMonth(od.getUTCMonth() - m);
    return [od.toISOString().slice(0, 10), acp[acp.length - 1][0]];
  }

  function znaczniki(od, doo) {
    const out = [];
    const w = new Map();
    (S.prz.wiadomosci || []).forEach((n) => { const s = sesjaDla(n.czas); if (s && s >= od && s <= doo) w.set(s, (w.get(s) || 0) + 1); });
    w.forEach((n, d) => out.push({ d, t: 'news', z: '●', opis: n === 1 ? '1 wiadomość' : n + ' wiadomości' }));
    (S.prz.zdarzenia || []).forEach((z) => { const s = sesjaDla(z.data + ' 09:00'); if (s && s >= od && s <= doo) out.push({ d: s, t: 'rap', z: 'R', opis: z.opis }); });
    (S.prz.dywidendy || []).forEach((z) => { if (z.data >= od && z.data <= doo) out.push({ d: z.data, t: 'dyw', z: 'D', opis: 'odcięcie dywidendy' }); });
    (S.prz.ulubione || []).forEach((u) => { if (u.data >= od && u.data <= doo) out.push({ d: u.data, t: 'fav', z: '★', opis: 'ulubiony' }); });
    (S.prz.dni_z_notatkami || []).forEach((d) => { if (d >= od && d <= doo) out.push({ d, t: 'note', z: '✎', opis: 'notatka' }); });
    return out;
  }

  function rysuj() {
    if (!S.zaladowane || $('panel-notowania').hidden) return;
    const box = $('nt-chart'); box.replaceChildren();
    const [od, doo] = okno();
    const syms = S.tryb === 'kurs' ? ['ACP'] : ['ACP', ...['WIG20', 'WIG', 'mWIG40', 'sWIG80'].filter((s) => S.idx.has(s))];
    const serie = syms.map((sym) => {
      const pts = (S.not[sym] || []).filter((r) => r[0] >= od && r[0] <= doo);
      const base = pts.length ? pts[0][1] : 1;
      return { sym, pts: pts.map((r) => ({ d: r[0], x: parse(r[0]), raw: r[1], v: S.tryb === 'kurs' ? r[1] : r[1] / base * 100 })) };
    }).filter((s) => s.pts.length);
    const W = Math.max(300, box.clientWidth), H = 380, strip = 22;
    const vals = serie.flatMap((s) => s.pts.map((p) => p.v));
    const y = d3.scaleLinear().domain(d3.extent(vals)).nice(6);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('height', H).attr('viewBox', `0 0 ${W} ${H}`)
      .attr('role', 'img').attr('tabindex', 0)
      .attr('aria-label', S.tryb === 'kurs' ? `Kurs Asseco Poland od ${fdl(od)} do ${fdl(doo)}` : `Asseco Poland i indeksy, 100 = ${fdl(od)}`);
    const tf = S.tryb === 'kurs' ? pl.format(',.0f') : pl.format(',.0f');
    const probe = svg.append('g').call(d3.axisLeft(y).ticks(6).tickFormat(tf));
    let mw = 0; probe.selectAll('text').each(function () { mw = Math.max(mw, this.getComputedTextLength()); }); probe.remove();
    const m = { t: 14, r: 16, b: 26 + strip, l: Math.ceil(mw) + 14 };
    y.range([H - m.b, m.t]);
    const x = d3.scaleUtc().domain([parse(od), parse(doo)]).range([m.l, W - m.r]);
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(6).tickFormat(tf).tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove());
    const days = (parse(doo) - parse(od)) / 864e5;
    const xf = days <= 95 ? d3.utcFormat('%d.%m') : days <= 800 ? (d) => ['sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru'][d.getUTCMonth()] + (d.getUTCMonth() === 0 ? ' ' + d.getUTCFullYear() : '') : d3.utcFormat('%Y');
    svg.append('g').attr('transform', `translate(0,${H - m.b + strip})`).call(d3.axisBottom(x).ticks(days > 800 ? d3.utcYear.every(days > 2500 && W < 700 ? 2 : 1) : Math.max(3, Math.floor((W - m.l) / 90))).tickFormat(xf).tickSizeOuter(0));
    if (S.tryb === 'porownanie') svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(100)).attr('y2', y(100)).style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '3 3');
    if (S.tryb === 'kurs' && serie[0]) {
      svg.append('path').datum(serie[0].pts).attr('d', d3.area().x((p) => x(p.x)).y0(H - m.b).y1((p) => y(p.v))).style('fill', 'var(--accent)').style('opacity', 0.16);
    }
    serie.forEach((s) => {
      svg.append('path').datum(s.pts).attr('d', d3.line().x((p) => x(p.x)).y((p) => y(p.v)))
        .style('fill', 'none').style('stroke', KOLOR[s.sym]).style('stroke-width', s.sym === 'ACP' ? 2.2 : 1.6);
    });
    // pasek znaczników
    const yStrip = H - m.b + strip / 2 + 2;
    const order = { news: 0, rap: 1, dyw: 2, note: 3, fav: 4 };
    const mk = znaczniki(od, doo).sort((a, b) => order[a.t] - order[b.t]);
    const g = svg.append('g');
    mk.forEach((k) => {
      const t = g.append('text').attr('class', 'mk mk-' + k.t).attr('x', x(parse(k.d))).attr('y', yStrip + (k.t === 'news' ? 0 : 4)).attr('text-anchor', 'middle')
        .style('fill', k.t === 'news' ? 'var(--c4)' : k.t === 'rap' ? 'var(--c2)' : k.t === 'dyw' ? 'var(--color-ok)' : k.t === 'fav' ? 'var(--c1)' : 'var(--c0)')
        .style('font-size', k.t === 'news' ? '9px' : '11px').text(k.z);
      t.append('title').text(fdl(k.d) + ': ' + k.opis);
    });
    // wybrany dzień
    const selG = svg.append('g');
    function zaznacz() {
      selG.selectAll('*').remove();
      if (!S.dzien || S.dzien < od || S.dzien > doo) return;
      const xx = x(parse(S.dzien));
      selG.append('line').attr('x1', xx).attr('x2', xx).attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--c1)').style('stroke-width', 2);
      serie.forEach((s) => { const p = s.pts.find((q) => q.d === S.dzien); if (p) selG.append('circle').attr('cx', xx).attr('cy', y(p.v)).attr('r', 4.5).style('fill', KOLOR[s.sym]).style('stroke', 'var(--color-panel)').style('stroke-width', 2); });
    }
    zaznacz();
    // interakcja
    const acpPts = serie[0] ? serie[0].pts : [];
    const guide = svg.append('line').style('stroke', 'var(--cds-chart-reference)').attr('y1', m.t).attr('y2', H - m.b).style('display', 'none');
    let tip = box.querySelector('.nt-tip'); if (!tip) { tip = el('div', 'nt-tip'); tip.hidden = true; box.append(tip); }
    const bis = d3.bisector((p) => p.x).center;
    function punkt(ev) {
      const [mx] = d3.pointer(ev, svg.node()); // współrzędne już w układzie viewBox
      return acpPts[bis(acpPts, x.invert(mx))] || null;
    }
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b + strip).style('fill', 'transparent').style('cursor', 'pointer')
      .on('mousemove', (ev) => {
        const p = punkt(ev); if (!p) return;
        const xx = x(p.x); guide.attr('x1', xx).attr('x2', xx).style('display', null);
        const i = acpPts.indexOf(p), prev = acpPts[i - 1];
        const lines = [[fdl(p.d), '']];
        if (S.tryb === 'kurs') {
          lines.push(['Kurs', f2(p.raw) + ' PLN']);
          if (prev) lines.push(['Zmiana', pct((p.raw / prev.raw - 1) * 100)]);
        } else serie.forEach((s) => { const q = s.pts.find((z) => z.d === p.d); if (q) lines.push([NAZWY[s.sym], f1(q.v) + ' (' + pct(q.v - 100) + ')']); });
        mk.filter((k) => k.d === p.d).forEach((k) => lines.push(['', k.z + ' ' + k.opis]));
        tip.replaceChildren(...lines.map(([k, v]) => { const d = el('div'); if (k) d.append(el('span', 'k', k + (v ? ': ' : ''))); if (v) d.append(el('b', '', v)); return d; }));
        tip.hidden = false;
        const r = box.getBoundingClientRect(); let lx = ev.clientX - r.left + 14; const tw = tip.offsetWidth;
        if (lx + tw > r.width) lx = ev.clientX - r.left - tw - 14;
        tip.style.left = Math.max(0, lx) + 'px'; tip.style.top = Math.max(0, ev.clientY - r.top - 20) + 'px';
      })
      .on('mouseleave', () => { guide.style('display', 'none'); tip.hidden = true; })
      .on('click', (ev) => { const p = punkt(ev); if (p) wybierz(p.d); });
    svg.on('keydown', (ev) => {
      if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
      ev.preventDefault();
      const i = acpPts.findIndex((p) => p.d === S.dzien);
      const j = i < 0 ? acpPts.length - 1 : Math.min(acpPts.length - 1, Math.max(0, i + (ev.key === 'ArrowRight' ? 1 : -1)));
      if (acpPts[j]) wybierz(acpPts[j].d);
    });
    S.zaznacz = zaznacz;
    // legenda
    const lg = $('nt-legend'); lg.replaceChildren();
    serie.forEach((s) => { const sp = el('span'); const i = el('i'); i.style.background = KOLOR[s.sym]; sp.append(i, document.createTextNode(NAZWY[s.sym])); lg.append(sp); });
  }

  function wybierz(d) { S.dzien = d; if (S.zaznacz) S.zaznacz(); dzien(); }

  async function dzien() {
    const box = $('nt-day');
    if (!S.dzien) return;
    let D;
    try { D = await api('/api/dzien?data=' + S.dzien); } catch (e) { box.replaceChildren(el('p', 'err', 'Nie udało się wczytać dnia: ' + e.message)); return; }
    if (D.data !== S.dzien) return;
    box.replaceChildren();
    const h = el('h2');
    const dt = parse(D.data);
    h.append(el('span', '', `${fdl(D.data)}, ${DNI[dt.getUTCDay()]}`));
    const star = el('button', 'star' + (D.ulubiony ? ' on' : ''), D.ulubiony ? '★' : '☆');
    star.type = 'button'; star.title = D.ulubiony ? 'Usuń z ulubionych' : 'Dodaj do ulubionych';
    star.setAttribute('aria-pressed', D.ulubiony ? 'true' : 'false');
    star.setAttribute('aria-label', star.title);
    star.onclick = async () => { await api('/api/ulubione', { data: D.data, ulubiony: !D.ulubiony }); await odswiezPrzeglad(); dzien(); };
    h.append(star);
    box.append(h);
    const a = D.sesje.ACP;
    if (a) {
      const top = el('div');
      top.append(el('div', 'px', f2(a.zamkniecie) + ' PLN'));
      const c = el('div', 'c'); c.append(el('span', klasa(a.zmiana), pct(a.zmiana)), document.createTextNode(a.poprzednia_data ? ' względem ' + fdl(a.poprzednia_data) : ''));
      top.append(c);
      if (a.max != null) top.append(el('div', 'meta', `Otwarcie ${f2(a.otwarcie)} · max ${f2(a.max)} · min ${f2(a.min)} · wolumen ${f0(a.wolumen || 0)} szt.`));
      box.append(top);
    } else box.append(el('p', 'as-note', 'Tego dnia nie było sesji z kursem Asseco w bazie.'));
    const t = el('table'); const tb = el('tbody'); t.append(tb);
    ['WIG20', 'WIG', 'mWIG40', 'sWIG80'].forEach((sym) => {
      const s = D.sesje[sym]; if (!s) return;
      const tr = el('tr'); tr.append(el('td', '', NAZWY[sym]), el('td', '', f1(s.zamkniecie)));
      const td = el('td'); td.append(el('span', klasa(s.zmiana), pct(s.zmiana))); tr.append(td); tb.append(tr);
    });
    if (tb.children.length) { const sec = el('div'); sec.append(el('h3', '', 'Indeksy tego dnia'), t); box.append(sec); }
    if (D.komentarz) { const sec = el('div'); sec.append(el('h3', '', 'Co wpłynęło na kurs (komentarz automatyczny)'), el('p', 'kom', D.komentarz)); box.append(sec); }
    if (D.zdarzenia.length || D.wiadomosci.length) {
      const sec = el('div'); sec.append(el('h3', '', 'Wydarzenia i wiadomości o Asseco'));
      const ul = el('ul', 'wd-list compact');
      D.zdarzenia.forEach((z) => ul.append(el('li', 'wd-item', '📄 ' + z.opis)));
      D.wiadomosci.forEach((n) => ul.append(W.karta(n, { dzien: false, skrot: 180 })));
      sec.append(ul); box.append(sec);
    }
    if (D.podsumowanie) {
      const sec = el('div'); sec.append(el('h3', '', 'Podsumowanie rynku'));
      const ul = el('ul', 'wd-list compact'); ul.append(W.karta(D.podsumowanie, { dzien: false, skrot: 220 }));
      sec.append(ul); box.append(sec);
    }
    if (D.rynek.length) {
      const det = el('details', 'day-det');
      det.append(el('summary', '', `Wiadomości z rynku tego dnia (${D.rynek.length})`));
      const ul = el('ul', 'wd-list compact');
      D.rynek.forEach((n) => ul.append(W.karta(n, { dzien: false, skrot: 160 })));
      det.append(ul); box.append(det);
    }
    // notatki
    const ns = el('div'); ns.append(el('h3', '', 'Moje notatki'));
    const ul = el('ul');
    D.notatki.forEach((n) => {
      const li = el('li', 'note');
      const txt = el('div', '', n.tekst);
      const meta = el('div', 'meta', 'dodano ' + n.utworzono + (n.zmieniono !== n.utworzono ? ' · zmieniono ' + n.zmieniono : ''));
      const acts = el('div', 'acts');
      const ed = el('button', 'btn link', 'Edytuj'); ed.type = 'button';
      const del = el('button', 'btn link', 'Usuń'); del.type = 'button';
      let potw = false;
      del.onclick = async () => {
        if (!potw) { potw = true; del.textContent = 'Na pewno usunąć?'; setTimeout(() => { potw = false; del.textContent = 'Usuń'; }, 4000); return; }
        await api('/api/notatki/usun', { id: n.id }); await odswiezPrzeglad(); dzien();
      };
      ed.onclick = () => {
        const ta = el('textarea'); ta.value = n.tekst; ta.id = 'note-edit-' + n.id; ta.setAttribute('aria-label', 'Edycja notatki');
        const row = el('div', 'form-row');
        const sv = el('button', 'btn primary', 'Zapisz'); sv.type = 'button';
        const cn = el('button', 'btn', 'Anuluj'); cn.type = 'button';
        const er = el('span', 'err');
        sv.onclick = async () => { try { await api('/api/notatki', { id: n.id, tekst: ta.value }); await odswiezPrzeglad(); dzien(); } catch (e) { er.textContent = e.message; } };
        cn.onclick = () => dzien();
        row.append(er, cn, sv);
        li.replaceChildren(ta, row); ta.focus();
      };
      acts.append(ed, del);
      li.append(txt, meta, acts);
      ul.append(li);
    });
    ns.append(ul);
    const ta = el('textarea'); ta.id = 'nowa-notatka'; ta.placeholder = 'Dopisz notatkę lub komentarz do tego dnia…'; ta.setAttribute('aria-label', 'Nowa notatka');
    const row = el('div', 'form-row');
    const er = el('span', 'err');
    const sv = el('button', 'btn primary', 'Zapisz notatkę'); sv.type = 'button';
    sv.onclick = async () => {
      if (!ta.value.trim()) { er.textContent = 'Wpisz treść notatki.'; return; }
      sv.disabled = true;
      try { await api('/api/notatki', { data: D.data, tekst: ta.value }); await odswiezPrzeglad(); dzien(); }
      catch (e) { er.textContent = e.message; sv.disabled = false; }
    };
    ta.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) sv.click(); });
    row.append(er, sv);
    ns.append(ta, row);
    box.append(ns);
  }

  async function odswiezPrzeglad() {
    S.prz = await api('/api/przeglad');
    rysuj();
    S.wTrakcie = true; W.zmieniono(); S.wTrakcie = false; // inne zakładki; własny nasłuch pomija
  }

  function ustawZakresDla(d) {
    const [od] = okno();
    if (d < od) {
      const lat = (parse(S.not.ACP[S.not.ACP.length - 1][0]) - parse(d)) / (365.25 * 864e5);
      S.zakres = lat < 1 ? '1R' : lat < 3 ? '3R' : lat < 5 ? '5R' : 'MAX';
      document.querySelectorAll('#nt-zakres button').forEach((b) => b.classList.toggle('on', b.dataset.z === S.zakres));
    }
  }

  function idzDo(d) {
    S.dzien = d;
    if (!S.zaladowane) { S.cel = d; return; } // zakres ustawi laduj()
    ustawZakresDla(d);
    rysuj(); dzien();
    $('nt-day').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  document.querySelectorAll('#nt-zakres button').forEach((b) => b.addEventListener('click', () => {
    S.zakres = b.dataset.z; document.querySelectorAll('#nt-zakres button').forEach((x) => x.classList.toggle('on', x === b)); rysuj();
  }));
  document.querySelectorAll('#nt-tryb button').forEach((b) => b.addEventListener('click', () => {
    S.tryb = b.dataset.t; document.querySelectorAll('#nt-tryb button').forEach((x) => x.classList.toggle('on', x === b));
    $('nt-idx').hidden = S.tryb !== 'porownanie'; rysuj();
  }));
  document.querySelectorAll('#nt-idx input').forEach((c) => c.addEventListener('change', () => { if (c.checked) S.idx.add(c.value); else S.idx.delete(c.value); rysuj(); }));

  document.querySelectorAll('#nt-zakres button').forEach((x) => x.classList.toggle('on', x.dataset.z === S.zakres));
  document.querySelectorAll('#nt-tryb button').forEach((x) => x.classList.toggle('on', x.dataset.t === S.tryb));
  $('nt-idx').hidden = S.tryb !== 'porownanie';

  window.NT = {
    pokaz() { if (!S.zaladowane) laduj().catch((e) => { $('nt-status-txt').textContent = 'Nie udało się wczytać danych: ' + e.message; }); else rysuj(); },
    rysuj,
    idzDo,
  };
  // zmiany notatek i ulubionych z innych zakładek: odśwież znaczniki i panel dnia
  W.zmiany.add(async () => {
    if (!S.zaladowane || S.wTrakcie) return;
    S.wTrakcie = true;
    try { S.prz = await api('/api/przeglad'); if (!$('panel-notowania').hidden) { rysuj(); dzien(); } } finally { S.wTrakcie = false; }
  });
})();
