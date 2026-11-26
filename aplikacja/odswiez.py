"""Pobiera notowania, wiadomości i dane finansowe do bazy oraz tworzy komentarze dzienne.

Uruchamiane codziennie przez Harmonogram zadań Windows, przy starcie serwera (gdy dane są
starsze niż 12 h) i przyciskiem "Odśwież teraz". Same biblioteki standardowe Pythona.
"""
import datetime as dt
import glob
import html
import json
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

from baza import KATALOG, polacz

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
# symbol w bazie: (kod na Bankier.pl, kod na BiznesRadar.pl)
INDEKSY = {
    "WIG20": ("WIG20", "WIG20"),
    "WIG": ("WIG", "WIG"),
    "mWIG40": ("MWIG40", "mWIG40"),
    "sWIG80": ("SWIG80", "sWIG80"),
}
BANKIER_NEWS = "https://www.bankier.pl/gielda/notowania/akcje/ASSECOPOL/wiadomosci"
BANKIER_ESPI = "https://www.bankier.pl/rss/espi.xml"
BANKIER_RYNEK = "https://www.bankier.pl/gielda/wiadomosci"
BANKIER_GIELDA_RSS = "https://www.bankier.pl/rss/gielda.xml"
PARKIET_RSS = "https://www.parkiet.com/rss_main"
# Daty publikacji raportów okresowych (BiznesRadar, wiersz "Data publikacji").
RAPORTY = {
    "2025-05-27": "Raport za I kw. 2025",
    "2025-09-03": "Raport za I półrocze 2025",
    "2025-12-01": "Raport za III kw. 2025 (przesunięty: Sapiens jako działalność zaniechana)",
    "2026-03-31": "Raport roczny za 2025",
    "2026-05-27": "Raport za I kw. 2026",
    "2026-08-27": "Raport za I półrocze 2026",
}


def pobierz(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        cs = r.headers.get_content_charset()
    for enc in [cs, "utf-8", "iso-8859-2"]:
        if not enc:
            continue
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            pass
    return raw.decode("utf-8", "replace")


def ostatnia_data(con, sym):
    return con.execute("SELECT MAX(data) FROM notowania WHERE symbol=?", (sym,)).fetchone()[0]


def akcje_yahoo(con, log):
    """Asseco Poland: Yahoo Finance (ACP.WA), dzienne OHLC, wolumen w sztukach i dywidendy."""
    zakres = "3mo" if ostatnia_data(con, "ACP") else "10y"
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/ACP.WA?range={zakres}&interval=1d&events=div"
    d = json.loads(pobierz(url))["chart"]["result"][0]
    off = d["meta"].get("gmtoffset", 3600)
    q = d["indicators"]["quote"][0]
    rows = []
    for i, ts in enumerate(d.get("timestamp") or []):
        if q["close"][i] is None:
            continue
        day = dt.datetime.fromtimestamp(ts + off, dt.timezone.utc).date().isoformat()
        r2 = [None if q[k][i] is None else round(q[k][i], 2) for k in ("open", "high", "low", "close")]
        rows.append(("ACP", day, *r2, q["volume"][i]))
    con.executemany("INSERT OR REPLACE INTO notowania VALUES (?,?,?,?,?,?,?)", rows)
    for ev in (d.get("events", {}).get("dividends") or {}).values():
        day = dt.datetime.fromtimestamp(ev["date"] + off, dt.timezone.utc).date().isoformat()
        con.execute("INSERT OR REPLACE INTO dywidendy VALUES (?,?,?)", ("ACP", day, ev.get("amount")))
    log.append(f"Asseco Poland: {len(rows)} sesji z Yahoo")


def indeks_bankier(con, sym, kod_bankier):
    """Długa historia indeksu z wykresów Bankier.pl (tylko zamknięcia; dane Bankiera kończą się 2.01.2026)."""
    url = f"https://www.bankier.pl/new-charts/get-data?symbol={kod_bankier}&intraday=false&type=area&max_period=true"
    d = json.loads(pobierz(url, timeout=60))
    vol = {t: v for t, v in d.get("volume") or []}
    rows = []
    for t, c in d.get("main") or []:
        day = dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).date().isoformat()
        rows.append((sym, day, None, None, None, c, vol.get(t)))
    con.executemany("INSERT OR IGNORE INTO notowania VALUES (?,?,?,?,?,?,?)", rows)
    return len(rows)


def liczba(s):
    s = s.replace(" ", "").replace("\xa0", "")
    return float(s) if s else None


def indeks_biznesradar(con, sym, kod_br, do_daty, maks_stron=12):
    """Ostatnie sesje indeksu z BiznesRadar (50 sesji na stronę), aż do daty już zapisanej w bazie."""
    n = 0
    for strona in range(1, maks_stron + 1):
        url = f"https://www.biznesradar.pl/notowania-historyczne/{kod_br}" + (f",{strona}" if strona > 1 else "")
        t = pobierz(url)
        wiersze = re.findall(r"<tr>\s*<td>(\d\d)\.(\d\d)\.(\d{4})</td>(.*?)</tr>", t, re.S)
        if not wiersze:
            break
        for dd, mm, rr, reszta in wiersze:
            v = [liczba(x) for x in re.findall(r"<td[^>]*>([\d \.,\xa0]*)</td>", reszta)]
            if len(v) < 4 or v[3] is None:
                continue
            con.execute("INSERT OR REPLACE INTO notowania VALUES (?,?,?,?,?,?,?)",
                        (sym, f"{rr}-{mm}-{dd}", v[0], v[1], v[2], v[3], v[4] if len(v) > 4 else None))
            n += 1
        najstarsza = "{2}-{1}-{0}".format(*wiersze[-1][:3])
        if do_daty and najstarsza <= do_daty:
            break
        time.sleep(1)
    return n


def notowania(con, log):
    akcje_yahoo(con, log)
    for sym, (kod_bankier, kod_br) in INDEKSY.items():
        przed = ostatnia_data(con, sym)
        if not przed:
            ile = indeks_bankier(con, sym, kod_bankier)
            log.append(f"{sym}: {ile} sesji historii z Bankier.pl")
            przed = ostatnia_data(con, sym)
        ile = indeks_biznesradar(con, sym, kod_br, przed)
        log.append(f"{sym}: {ile} sesji z BiznesRadar")


LISTA_RE = re.compile(
    r'<a class="m-listing-article-list__anchor" href="(/wiadomosc/[^"]+)".*?'
    r'__date-time">([^<]+)</div>.*?__title">([^<]+)</div>(?:<div class="m-listing-article-list__lead">([^<]*)</div>)?',
    re.S)


def o_asseco(*teksty):
    return any("asseco" in (t or "").lower() for t in teksty)


def zapisz_wiadomosc(con, czas, tytul, lead, url, zrodlo, typ):
    """Zwraca True, jeśli wiadomość jest nowa. Wiadomość rynkowa o Asseco staje się wiadomością o spółce."""
    tytul, lead = html.unescape(tytul.strip()), html.unescape((lead or "").strip())
    if typ == "rynek" and o_asseco(tytul, lead):
        typ = "wiadomość"
    # ta sama wiadomość opublikowana ponownie (inny adres, ten sam tytuł w ciągu 3 dni)
    if con.execute("SELECT 1 FROM wiadomosci WHERE tytul=? AND czas BETWEEN date(?, '-3 day') AND date(?, '+4 day') LIMIT 1",
                   (tytul, czas[:10], czas[:10])).fetchone():
        return False
    cur = con.execute(
        "INSERT OR IGNORE INTO wiadomosci (czas, tytul, lead, url, zrodlo, typ) VALUES (?,?,?,?,?,?)",
        (czas, tytul, lead, url, zrodlo, typ))
    return cur.rowcount > 0


def lista_bankier(con, baza_url, typ, maks_stron, do_konca=False):
    """Przegląda kolejne strony listy wiadomości Bankier.pl, aż trafi na stronę bez nowych pozycji
    (albo, przy `do_konca`, aż do `maks_stron` lub końca listy: pierwsze uzupełnienie historii)."""
    nowe = 0
    for strona in range(1, maks_stron + 1):
        t = pobierz(baza_url + (f"/{strona}" if strona > 1 else ""))
        wpisy = LISTA_RE.findall(t)
        if not wpisy:
            break
        n = sum(zapisz_wiadomosc(con, c.strip(), ti, le, "https://www.bankier.pl" + u, "Bankier.pl", typ)
                for u, c, ti, le in wpisy)
        nowe += n
        if n == 0 and not do_konca:
            break
        time.sleep(1)
    return nowe


def rss(con, url, zrodlo, wybierz):
    """Kanał RSS; `wybierz(tytul, kategoria)` zwraca typ wiadomości albo None (pomiń)."""
    root = ET.fromstring(pobierz(url).encode("utf-8"))
    nowe = 0
    for it in root.iter("item"):
        tytul = (it.findtext("title") or "").strip()
        kat = (it.findtext("category") or "").strip()
        lead = re.sub(r"<[^>]+>", "", it.findtext("description") or "").strip()[:600]
        typ = wybierz(tytul, kat, lead)
        if not typ or not it.findtext("pubDate"):
            continue
        czas = dt.datetime.strptime(it.findtext("pubDate").strip(), "%a, %d %b %Y %H:%M:%S %z")
        czas = czas.astimezone(dt.timezone(dt.timedelta(hours=1 if czas.month in (1, 2, 3, 11, 12) else 2)))
        link = (it.findtext("link") or "").split("?utm")[0].strip()
        nowe += zapisz_wiadomosc(con, czas.strftime("%Y-%m-%d %H:%M"), tytul, lead, link, zrodlo, typ)
    return nowe


def wiadomosci(con, log):
    pierwszy = con.execute("SELECT COUNT(*) FROM wiadomosci WHERE zrodlo='Bankier.pl' AND typ='wiadomość'").fetchone()[0] < 50
    n = lista_bankier(con, BANKIER_NEWS, "wiadomość", 60 if pierwszy else 5, do_konca=pierwszy)
    log.append(f"wiadomości o Asseco (Bankier): {n} nowych")
    n = lista_bankier(con, BANKIER_RYNEK, "rynek", 10)
    log.append(f"wiadomości giełdowe (Bankier): {n} nowych")
    n = rss(con, BANKIER_ESPI, "Bankier.pl ESPI",
            lambda t, k, l: "komunikat ESPI" if t.upper().startswith("ASSECO POLAND") else None)
    log.append(f"komunikaty ESPI Asseco: {n} nowych")
    n = rss(con, BANKIER_GIELDA_RSS, "Bankier.pl", lambda t, k, l: "rynek")
    n += rss(con, PARKIET_RSS, "Parkiet",
             lambda t, k, l: "rynek" if k in ("Giełda", "Barometr Parkietu", "Rynki", "Waluty", "Surowce") or o_asseco(t, l) else None)
    log.append(f"wiadomości z kanałów RSS: {n} nowych")


def finanse(con, log):
    """Wczytuje dane kwartalne z plików JSON zbudowanych z xlsx (skrypty/xlsx_do_json.py)."""
    skr = os.path.join(os.path.dirname(KATALOG), "skrypty")
    for zbior, plik in (("kwartaly", "asseco_kwartalnie.json"), ("biznesradar", "asseco_biznesradar.json")):
        p = os.path.join(skr, plik)
        if not os.path.exists(p):
            continue
        rows = json.load(open(p, encoding="utf-8"))["rows"]
        con.execute("DELETE FROM finanse WHERE zbior=?", (zbior,))
        con.executemany("INSERT INTO finanse VALUES (?,?,?,?)",
                        [(zbior, r["id"], i, json.dumps(r, ensure_ascii=False)) for i, r in enumerate(rows)])
    for d, opis in RAPORTY.items():
        con.execute("INSERT OR IGNORE INTO zdarzenia VALUES (?,?,?)", (d, opis, "raport okresowy"))


def num1(v):
    return f"{v:.1f}".replace(".", ",")


def pct(v):
    v = round(v, 1)
    return ("+" if v > 0 else "−" if v < 0 else "") + num1(abs(v)) + "%"


def komentarze(con, log):
    """Komentarz regułowy do każdej sesji: zestawia ruch kursu z rynkiem, obrotem i wydarzeniami.

    Wskazuje zbieżności w czasie, nie dowodzi przyczyn."""
    def seria(sym):
        return [dict(r) for r in con.execute(
            "SELECT data, zamkniecie, wolumen FROM notowania WHERE symbol=? ORDER BY data", (sym,))]
    acp = seria("ACP")
    w20 = {r["data"]: r["zamkniecie"] for r in seria("WIG20")}
    w20_dni = sorted(w20)
    news = [dict(r) for r in con.execute(
        "SELECT czas, tytul, typ FROM wiadomosci WHERE typ IN ('wiadomość', 'komunikat ESPI') ORDER BY czas")]
    zdarz = {}
    for r in con.execute("SELECT data, opis FROM zdarzenia"):
        zdarz.setdefault(r["data"], []).append(r["opis"])
    for r in con.execute("SELECT data, kwota FROM dywidendy WHERE symbol='ACP'"):
        kw = f"{r['kwota']:.2f}".replace(".", ",") if r["kwota"] else "?"
        zdarz.setdefault(r["data"], []).append(f"dzień odcięcia dywidendy ({kw} PLN na akcję)")
    out = []
    for i in range(1, len(acp)):
        d, prev = acp[i], acp[i - 1]
        ch = (d["zamkniecie"] / prev["zamkniecie"] - 1) * 100
        # WIG20: ta sama sesja względem poprzedniej sesji indeksu
        cw = None
        if d["data"] in w20:
            j = w20_dni.index(d["data"])
            if j > 0:
                cw = (w20[d["data"]] / w20[w20_dni[j - 1]] - 1) * 100
        czesci = []
        if cw is None:
            czesci.append(f"Kurs {pct(ch)}; brak notowania WIG20 tej sesji.")
        else:
            roznica = ch - cw
            if abs(ch) < 1 and abs(roznica) < 1:
                czesci.append(f"Spokojna sesja: kurs {pct(ch)}, WIG20 {pct(cw)}.")
            elif abs(roznica) < 1:
                czesci.append(f"Kurs {pct(ch)} razem z rynkiem (WIG20 {pct(cw)}); ruch wynika głównie z nastrojów na całej giełdzie.")
            elif ch * cw < 0 or abs(cw) < 0.3:
                czesci.append(f"Kurs {pct(ch)} wbrew rynkowi (WIG20 {pct(cw)}); ruch dotyczy samej spółki.")
            else:
                strona = "lepiej" if roznica > 0 else "gorzej"
                czesci.append(f"Kurs {pct(ch)} przy WIG20 {pct(cw)}: spółka wypadła {strona} od rynku "
                              f"o {num1(abs(roznica))} pp.")
        okno = [x["wolumen"] for x in acp[max(0, i - 20):i] if x["wolumen"]]
        if okno and d["wolumen"]:
            sr = sum(okno) / len(okno)
            if sr and d["wolumen"] / sr >= 1.8:
                czesci.append(f"Obrót {num1(d['wolumen'] / sr)}× wyższy niż średnio z 20 sesji.")
        for z in zdarz.get(d["data"], []):
            czesci.append(f"Tego dnia: {z}.")
        # wiadomości od zamknięcia poprzedniej sesji (17:00) do zamknięcia tej
        od, do = prev["data"] + " 17:00", d["data"] + " 17:00"
        dot = [n for n in news if od < n["czas"] <= do]
        if dot:
            czesci.append("Wiadomości od poprzedniej sesji: " + "; ".join(f"„{n['tytul']}”" for n in dot[:3]) + ".")
        elif abs(ch) >= 3 and cw is not None and abs(ch - cw) >= 2:
            czesci.append("W bazie nie ma wiadomości o spółce z tego okresu; przyczyny szukaj w komunikatach ESPI i rekomendacjach.")
        out.append((d["data"], " ".join(czesci), round(ch, 2), None if cw is None else round(cw, 2)))
    con.executemany("INSERT OR REPLACE INTO komentarze VALUES (?,?,?,?)", out)
    log.append(f"komentarze: {len(out)} sesji")


def liczba_pl(v, miejsca=1):
    s = f"{v:,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return s


def podsumowania(con, log):
    """Automatyczne podsumowanie każdej sesji: indeksy, szerokość rynku, Asseco na tle rynku,
    obroty WIG20 (gdy są dane z BiznesRadar) i nagłówki dnia. Zapisywane jako wiadomość typu
    'podsumowanie rynku' (url 'podsumowanie:RRRR-MM-DD'), więc można je dodać do ulubionych."""
    idx = ["WIG20", "WIG", "mWIG40", "sWIG80"]
    ser = {}
    for sym in idx + ["ACP"]:
        ser[sym] = [dict(r) for r in con.execute(
            "SELECT data, otwarcie, zamkniecie, wolumen FROM notowania WHERE symbol=? ORDER BY data", (sym,))]
    pos = {s: {r["data"]: i for i, r in enumerate(ser[s])} for s in ser}
    naglowki = {}
    for r in con.execute("SELECT czas, tytul FROM wiadomosci WHERE typ='rynek' ORDER BY czas"):
        naglowki.setdefault(r["czas"][:10], []).append(r["tytul"])
    koniec_roku = {r["data"][:4]: r["zamkniecie"] for r in ser["WIG20"]}  # ostatnia sesja każdego roku
    start = ser["ACP"][0]["data"] if ser["ACP"] else "2016-01-01"
    out = []
    for i, w in enumerate(ser["WIG20"]):
        d = w["data"]
        if d < start or i == 0:
            continue
        zm = {}
        for s in idx + ["ACP"]:
            j = pos[s].get(d)
            if j:
                zm[s] = (ser[s][j]["zamkniecie"] / ser[s][j - 1]["zamkniecie"] - 1) * 100
        if "WIG20" not in zm:
            continue
        w20 = zm["WIG20"]
        nastroj = ("silne spadki" if w20 <= -2 else "spadki" if w20 <= -0.5 else "silne wzrosty" if w20 >= 2
                   else "wzrosty" if w20 >= 0.5 else "sesja bez wyraźnego kierunku")
        tytul = f"Podsumowanie sesji {d[8:]}.{d[5:7]}.{d[:4]}: WIG20 {pct(w20)}" + (f", Asseco {pct(zm['ACP'])}" if "ACP" in zm else "")
        cz = [f"Na GPW {nastroj}. WIG20 zamknął się na poziomie {liczba_pl(w['zamkniecie'])} pkt ({pct(w20)})"
              + "".join(f", {s} {pct(zm[s])}" for s in idx[1:] if s in zm) + "."]
        if "sWIG80" in zm:
            r = w20 - zm["sWIG80"]
            if abs(r) >= 1:
                cz.append(("Duże spółki radziły sobie lepiej od małych" if r > 0 else "Małe spółki radziły sobie lepiej od dużych")
                          + f" (różnica WIG20 i sWIG80: {num1(abs(r))} pp.).")
        # obroty WIG20 na tle 20 sesji, tylko gdy całe okno pochodzi z BiznesRadar (ma kurs otwarcia)
        okno = ser["WIG20"][max(0, i - 20):i]
        if w["wolumen"] and w["otwarcie"] is not None and len(okno) == 20 and all(o["otwarcie"] is not None and o["wolumen"] for o in okno):
            sr = sum(o["wolumen"] for o in okno) / 20
            k = w["wolumen"] / sr
            if k >= 1.3 or k <= 0.7:
                cz.append(f"Obroty na spółkach z WIG20: {liczba_pl(w['wolumen'] / 1e9, 2)} mld zł, "
                          f"{'o ' + str(round((k - 1) * 100)) + '% więcej' if k > 1 else 'o ' + str(round((1 - k) * 100)) + '% mniej'} niż średnio z 20 sesji.")
        if "ACP" in zm:
            a = ser["ACP"][pos["ACP"][d]]["zamkniecie"]
            r = zm["ACP"] - w20
            wzgl = "zgodnie z rynkiem" if abs(r) < 1 else (f"o {num1(abs(r))} pp. lepiej od WIG20" if r > 0 else f"o {num1(abs(r))} pp. gorzej od WIG20")
            cz.append(f"Asseco Poland: {liczba_pl(a, 2)} zł ({pct(zm['ACP'])}), {wzgl}.")
        # od początku roku
        koniec_poprz = koniec_roku.get(str(int(d[:4]) - 1))
        if koniec_poprz:
            cz.append(f"WIG20 od początku roku: {pct((w['zamkniecie'] / koniec_poprz - 1) * 100)}.")
        if naglowki.get(d):
            # najpierw nagłówki o całym rynku, potem pozostałe
            rynkowe = re.compile(r"GPW|WIG|giełd|sesj|Wall Street|rynk|indeks|złot[ya]|S&P|Nasdaq|DAX|obligacj|stop[yach]? procent|RPP|inflacj", re.I)
            wybrane = sorted(naglowki[d], key=lambda t: 0 if rynkowe.search(t) else 1)[:4]
            cz.append("Nagłówki dnia: " + "; ".join(f"„{t}”" for t in wybrane) + ".")
        out.append((f"{d} 17:35", tytul, " ".join(cz), f"podsumowanie:{d}", "Aplikacja (automatycznie)", "podsumowanie rynku"))
    con.executemany(
        "INSERT INTO wiadomosci (czas, tytul, lead, url, zrodlo, typ) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(url) DO UPDATE SET tytul=excluded.tytul, lead=excluded.lead, czas=excluded.czas", out)
    log.append(f"podsumowania sesji: {len(out)}")


def odswiez():
    con = polacz()
    log, bledy = [], []
    for krok in (finanse, notowania, wiadomosci, komentarze, podsumowania):
        try:
            krok(con, log)
            con.commit()
        except Exception as e:  # jeden nieudany krok nie blokuje pozostałych
            con.rollback()
            bledy.append(f"{krok.__name__}: {type(e).__name__}: {e}")
    teraz = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    con.execute("INSERT INTO odswiezenia (czas, status, opis) VALUES (?,?,?)",
                (teraz, "błąd" if bledy else "ok", "; ".join(log + bledy)))
    con.commit()
    con.close()
    return not bledy, log, bledy


if __name__ == "__main__":
    ok, log, bledy = odswiez()
    for l in log + bledy:
        print(l)
    sys.exit(0 if ok else 1)
