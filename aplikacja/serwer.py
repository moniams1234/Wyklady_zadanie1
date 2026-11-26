"""Lokalny serwer aplikacji Asseco Poland (tylko 127.0.0.1).

Uruchom: python serwer.py  (albo dwuklik na uruchom.bat). Otwiera przeglądarkę na http://127.0.0.1:8765.
Same biblioteki standardowe Pythona.
"""
import datetime as dt
import json
import os
import sys
import threading
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from baza import KATALOG, polacz
import odswiez as odsw

PORT = int(os.environ.get("APLIKACJA_PORT", "8765"))  # inny port tylko do testów
STATIC = os.path.join(KATALOG, "static")
SZABLON_FIN = os.path.join(os.path.dirname(KATALOG), "skrypty", "dashboard_szablon.html")
D3 = os.path.join(os.path.dirname(KATALOG), "skrypty", "lib", "d3.min.js")
_blokada = threading.Lock()
_stan = {"trwa": False}


def teraz():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def uruchom_odswiezanie():
    if not _blokada.acquire(blocking=False):
        return False
    _stan["trwa"] = True

    def praca():
        try:
            odsw.odswiez()
        finally:
            _stan["trwa"] = False
            _blokada.release()
    threading.Thread(target=praca, daemon=True).start()
    return True


def dane_nieaktualne():
    con = polacz()
    r = con.execute("SELECT czas FROM odswiezenia WHERE status='ok' ORDER BY id DESC LIMIT 1").fetchone()
    con.close()
    if not r:
        return True
    return dt.datetime.now() - dt.datetime.strptime(r["czas"], "%Y-%m-%d %H:%M") > dt.timedelta(hours=12)


def dodaj_sesje(con, rows):
    """Do każdej wiadomości dopisuje sesję, na którą mogła wpłynąć (do 17:00 ta sama data, później następna)."""
    import bisect
    dni = [r[0] for r in con.execute("SELECT data FROM notowania WHERE symbol='ACP' ORDER BY data")]
    for r in rows:
        d, t = r["czas"][:10], r["czas"][11:16]
        if r["typ"] == "podsumowanie rynku":
            r["sesja"] = d
            continue
        i = bisect.bisect_left(dni, d)
        if i < len(dni) and dni[i] == d and t > "17:00":
            i += 1
        r["sesja"] = dni[i] if i < len(dni) and dni[0] <= d else None
    return rows


def strona():
    shell = open(os.path.join(STATIC, "index.html"), encoding="utf-8").read()
    fin = open(SZABLON_FIN, encoding="utf-8").read().replace('<meta name="dash-one-writer">', "")
    fin = fin.replace("const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: no-preference)').matches;",
                      "const reduce = false;")
    return shell.replace("<!--FINANSE-->", fin)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def wyslij(self, kod, tresc, typ="application/json; charset=utf-8"):
        body = tresc if isinstance(tresc, bytes) else (
            tresc.encode("utf-8") if isinstance(tresc, str) else json.dumps(tresc, ensure_ascii=False).encode("utf-8"))
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def zapis_dozwolony(self):
        # tylko żądania z tej strony (chroni przed zapisem z innych witryn otwartych w przeglądarce)
        org = self.headers.get("Origin")
        return org in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}") and \
            (self.headers.get("Content-Type") or "").startswith("application/json")

    def do_GET(self):
        u = urlparse(self.path)
        p, q = u.path, parse_qs(u.query)
        try:
            if p in ("/", "/index.html"):
                return self.wyslij(200, strona(), "text/html; charset=utf-8")
            if p == "/static/d3.min.js":
                return self.wyslij(200, open(D3, "rb").read(), "text/javascript; charset=utf-8")
            if p.startswith("/static/") and "/.." not in p:
                f = os.path.join(STATIC, os.path.basename(p))
                typ = "text/javascript; charset=utf-8" if f.endswith(".js") else "text/css; charset=utf-8"
                return self.wyslij(200, open(f, "rb").read(), typ)
            con = polacz()
            try:
                return self.wyslij(200, self.api_get(con, p, q))
            finally:
                con.close()
        except FileNotFoundError:
            self.wyslij(404, {"blad": "nie znaleziono"})
        except KeyError:
            self.wyslij(404, {"blad": "nieznany adres"})
        except Exception as e:
            self.wyslij(500, {"blad": f"{type(e).__name__}: {e}"})

    def api_get(self, con, p, q):
        if p == "/api/finanse":
            out = {}
            for zb in ("kwartaly", "biznesradar"):
                out[zb] = [json.loads(r["json"]) for r in con.execute(
                    "SELECT json FROM finanse WHERE zbior=? ORDER BY poz", (zb,))]
            return out
        if p == "/api/notowania":
            out = {}
            for r in con.execute("SELECT symbol, data, zamkniecie, wolumen FROM notowania ORDER BY data"):
                out.setdefault(r["symbol"], []).append([r["data"], r["zamkniecie"], r["wolumen"]])
            return out
        if p == "/api/status":
            r = con.execute("SELECT czas, status, opis FROM odswiezenia ORDER BY id DESC LIMIT 1").fetchone()
            ok = con.execute("SELECT czas FROM odswiezenia WHERE status='ok' ORDER BY id DESC LIMIT 1").fetchone()
            return {"trwa": _stan["trwa"], "ostatnie": dict(r) if r else None, "ostatnie_ok": ok["czas"] if ok else None}
        if p == "/api/wiadomosci":
            return self.lista_wiadomosci(con, q)
        if p == "/api/moje":
            out = {
                "notatki": [dict(r) for r in con.execute(
                    "SELECT n.id, n.data, n.tekst, n.utworzono, n.zmieniono, k.zmiana, "
                    "(SELECT 1 FROM ulubione u WHERE u.data=n.data) AS ulubiony "
                    "FROM notatki n LEFT JOIN komentarze k ON k.data=n.data ORDER BY n.data DESC, n.id DESC")],
                "ulubione_dni": [dict(r) for r in con.execute(
                    "SELECT u.data, u.dodano, k.zmiana, k.zmiana_wig20, k.tekst AS komentarz, "
                    "(SELECT COUNT(*) FROM notatki n WHERE n.data=u.data) AS notatek "
                    "FROM ulubione u LEFT JOIN komentarze k ON k.data=u.data ORDER BY u.data DESC")],
                "ulubione_wiadomosci": [dict(r) for r in con.execute(
                    "SELECT w.id, w.czas, w.tytul, w.lead, w.url, w.zrodlo, w.typ, uw.dodano, 1 AS ulubiona "
                    "FROM ulubione_wiadomosci uw JOIN wiadomosci w ON w.id=uw.wiadomosc_id ORDER BY w.czas DESC")],
            }
            dodaj_sesje(con, out["ulubione_wiadomosci"])
            return out
        if p == "/api/przeglad":
            return {
                "wiadomosci": [dict(r) for r in con.execute(
                    "SELECT id, czas, tytul, url, typ FROM wiadomosci WHERE typ IN ('wiadomość', 'komunikat ESPI') "
                    "AND czas >= '2016' ORDER BY czas DESC")],
                "zdarzenia": [dict(r) for r in con.execute("SELECT data, opis, typ FROM zdarzenia ORDER BY data")],
                "dywidendy": [dict(r) for r in con.execute("SELECT data, kwota FROM dywidendy WHERE symbol='ACP' ORDER BY data")],
                "ulubione": [dict(r) for r in con.execute(
                    "SELECT u.data, u.dodano, k.zmiana, (SELECT tekst FROM notatki n WHERE n.data=u.data ORDER BY id DESC LIMIT 1) AS notatka "
                    "FROM ulubione u LEFT JOIN komentarze k ON k.data=u.data ORDER BY u.data DESC")],
                "dni_z_notatkami": [r["data"] for r in con.execute("SELECT DISTINCT data FROM notatki")],
            }
        if p == "/api/dzien":
            d = q["data"][0]
            sesje = {}
            for sym in ("ACP", "WIG20", "WIG", "mWIG40", "sWIG80"):
                rows = con.execute("SELECT data, otwarcie, max, min, zamkniecie, wolumen FROM notowania "
                                   "WHERE symbol=? AND data<=? ORDER BY data DESC LIMIT 2", (sym, d)).fetchall()
                if rows and rows[0]["data"] == d:
                    s = dict(rows[0])
                    s["zmiana"] = (rows[0]["zamkniecie"] / rows[1]["zamkniecie"] - 1) * 100 if len(rows) > 1 else None
                    s["poprzednia_data"] = rows[1]["data"] if len(rows) > 1 else None
                    sesje[sym] = s
            prev = sesje.get("ACP", {}).get("poprzednia_data") or d
            kom = con.execute("SELECT tekst FROM komentarze WHERE data=?", (d,)).fetchone()
            return {
                "data": d,
                "sesje": sesje,
                "komentarz": kom["tekst"] if kom else None,
                "wiadomosci": [dict(r) for r in con.execute(
                    "SELECT w.id, czas, tytul, lead, url, zrodlo, typ, (uw.wiadomosc_id IS NOT NULL) AS ulubiona "
                    "FROM wiadomosci w LEFT JOIN ulubione_wiadomosci uw ON uw.wiadomosc_id=w.id "
                    "WHERE typ IN ('wiadomość', 'komunikat ESPI') AND czas > ? AND czas <= ? ORDER BY czas",
                    (prev + " 17:00", d + " 17:00"))],
                "podsumowanie": next((dict(r) for r in con.execute(
                    "SELECT w.id, czas, tytul, lead, url, zrodlo, typ, (uw.wiadomosc_id IS NOT NULL) AS ulubiona "
                    "FROM wiadomosci w LEFT JOIN ulubione_wiadomosci uw ON uw.wiadomosc_id=w.id WHERE url=?",
                    ("podsumowanie:" + d,))), None),
                "rynek": [dict(r) for r in con.execute(
                    "SELECT w.id, czas, tytul, lead, url, zrodlo, typ, (uw.wiadomosc_id IS NOT NULL) AS ulubiona "
                    "FROM wiadomosci w LEFT JOIN ulubione_wiadomosci uw ON uw.wiadomosc_id=w.id "
                    "WHERE typ='rynek' AND substr(czas,1,10)=? ORDER BY czas DESC", (d,))],
                "zdarzenia": [dict(r) for r in con.execute("SELECT opis, typ FROM zdarzenia WHERE data=?", (d,))],
                "notatki": [dict(r) for r in con.execute(
                    "SELECT id, tekst, utworzono, zmieniono FROM notatki WHERE data=? ORDER BY id", (d,))],
                "ulubiony": con.execute("SELECT 1 FROM ulubione WHERE data=?", (d,)).fetchone() is not None,
            }
        raise KeyError(p)

    FILTRY = {
        "najwazniejsze": ("typ IN ('wiadomość', 'komunikat ESPI', 'podsumowanie rynku')", ()),
        "wszystkie": ("1=1", ()),
        "spolka": ("typ='wiadomość'", ()),
        "espi": ("typ='komunikat ESPI'", ()),
        "rynek": ("typ='rynek'", ()),
        "podsumowanie": ("typ='podsumowanie rynku'", ()),
        "ulubione": ("uw.wiadomosc_id IS NOT NULL", ()),
    }

    def lista_wiadomosci(self, con, q):
        g = lambda k, d="": (q.get(k) or [d])[0]
        warunek, _ = self.FILTRY.get(g("typ", "najwazniejsze"), self.FILTRY["najwazniejsze"])
        sql, par = [warunek], []
        if g("q"):
            for slowo in g("q").split()[:6]:
                sql.append("(plower(tytul) LIKE ? OR plower(lead) LIKE ?)")
                par += [f"%{slowo.lower()}%", f"%{slowo.lower()}%"]
        if g("od"):
            sql.append("czas >= ?"); par.append(g("od"))
        if g("do"):
            sql.append("czas <= ?"); par.append(g("do") + " 23:59")
        where = " AND ".join(sql)
        baza = ("FROM wiadomosci w LEFT JOIN ulubione_wiadomosci uw ON uw.wiadomosc_id=w.id WHERE " + where)
        limit = min(int(g("limit", "40")), 200)
        offset = max(int(g("offset", "0")), 0)
        razem = con.execute("SELECT COUNT(*) " + baza, par).fetchone()[0]
        rows = [dict(r) for r in con.execute(
            "SELECT w.id, czas, tytul, lead, url, zrodlo, typ, (uw.wiadomosc_id IS NOT NULL) AS ulubiona "
            + baza + " ORDER BY czas DESC LIMIT ? OFFSET ?", par + [limit, offset])]
        dodaj_sesje(con, rows)
        liczniki = {r["typ"]: r["n"] for r in con.execute("SELECT typ, COUNT(*) AS n FROM wiadomosci GROUP BY typ")}
        liczniki["ulubione"] = con.execute("SELECT COUNT(*) FROM ulubione_wiadomosci").fetchone()[0]
        return {"razem": razem, "wiadomosci": rows, "liczniki": liczniki}

    def do_POST(self):
        if not self.zapis_dozwolony():
            return self.wyslij(403, {"blad": "zapis dozwolony tylko z aplikacji"})
        p = urlparse(self.path).path
        con = polacz()
        try:
            b = self.body()
            if p == "/api/notatki":
                tekst = (b.get("tekst") or "").strip()
                if not tekst:
                    return self.wyslij(400, {"blad": "Notatka jest pusta."})
                if b.get("id"):
                    con.execute("UPDATE notatki SET tekst=?, zmieniono=? WHERE id=?", (tekst, teraz(), int(b["id"])))
                else:
                    dt.date.fromisoformat(b["data"])
                    con.execute("INSERT INTO notatki (data, tekst, utworzono, zmieniono) VALUES (?,?,?,?)",
                                (b["data"], tekst, teraz(), teraz()))
                con.commit()
                return self.wyslij(200, {"ok": True})
            if p == "/api/notatki/usun":
                con.execute("DELETE FROM notatki WHERE id=?", (int(b["id"]),))
                con.commit()
                return self.wyslij(200, {"ok": True})
            if p == "/api/ulubione":
                dt.date.fromisoformat(b["data"])
                if b.get("ulubiony"):
                    con.execute("INSERT OR IGNORE INTO ulubione VALUES (?,?)", (b["data"], teraz()))
                else:
                    con.execute("DELETE FROM ulubione WHERE data=?", (b["data"],))
                con.commit()
                return self.wyslij(200, {"ok": True})
            if p == "/api/ulubione_wiadomosci":
                wid = int(b["id"])
                if b.get("ulubiona"):
                    if not con.execute("SELECT 1 FROM wiadomosci WHERE id=?", (wid,)).fetchone():
                        return self.wyslij(404, {"blad": "Nie ma takiej wiadomości."})
                    con.execute("INSERT OR IGNORE INTO ulubione_wiadomosci VALUES (?,?)", (wid, teraz()))
                else:
                    con.execute("DELETE FROM ulubione_wiadomosci WHERE wiadomosc_id=?", (wid,))
                con.commit()
                return self.wyslij(200, {"ok": True})
            if p == "/api/zamknij":
                self.wyslij(200, {"ok": True})
                if _serwer["srv"]:
                    threading.Thread(target=_serwer["srv"].shutdown, daemon=True).start()
                return
            if p == "/api/odswiez":
                return self.wyslij(200, {"uruchomiono": uruchom_odswiezanie()})
            return self.wyslij(404, {"blad": "nieznany adres"})
        except (KeyError, ValueError) as e:
            return self.wyslij(400, {"blad": f"Złe dane: {e}"})
        finally:
            con.close()


class Serwer(ThreadingHTTPServer):
    # Na Windows ponowne użycie adresu pozwala dwóm serwerom słuchać na tym samym porcie; tego nie chcemy.
    allow_reuse_address = False
    daemon_threads = True


_serwer = {"srv": None}


def juz_dziala(url):
    try:
        with urllib.request.urlopen(url + "api/status", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    # pythonw.exe (bez okna) nie ma konsoli: komunikaty i błędy idą do pliku dane/serwer.log
    if sys.stdout is None or sys.stderr is None:
        os.makedirs(os.path.join(KATALOG, "dane"), exist_ok=True)
        log = open(os.path.join(KATALOG, "dane", "serwer.log"), "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = log
    url = f"http://127.0.0.1:{PORT}/"
    otworz = os.environ.get("BEZ_PRZEGLADARKI") != "1"
    if juz_dziala(url):
        # aplikacja już działa (np. drugi dwuklik na skrócie): tylko otwórz przeglądarkę
        if otworz:
            webbrowser.open(url)
        return
    if dane_nieaktualne():
        uruchom_odswiezanie()
    srv = Serwer(("127.0.0.1", PORT), H)
    _serwer["srv"] = srv
    print(f"{teraz()} Aplikacja działa: {url}")
    if otworz:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    print(f"{teraz()} Aplikacja zamknięta.")


if __name__ == "__main__":
    main()
