import json, glob, os
from openpyxl import load_workbook

SCR = os.path.dirname(os.path.abspath(__file__))
src = glob.glob(r"C:\Users\48519\Documents\Monika\WYK*ADY\Dane*\Asseco_Poland_dane_finansowe_2025-2026.xlsx")[0]
wb = load_workbook(src, data_only=True)

IDS = ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2"]


def grab(sheet, mapping):
    ws = wb[sheet]
    labels = {ws.cell(r, 1).value: r for r in range(6, ws.max_row + 1)}
    out = {}
    for key, label in mapping.items():
        r = labels[label]
        vals = []
        for c in range(2, 8):
            v = ws.cell(r, c).value
            vals.append(None if v in (None, "brak") else round(float(v), 2 if label.startswith("EPS") else 1))
        out[key] = vals
    return ws, out


ws, rz = grab("RZiS", {
    "przychody": "Przychody ze sprzedaży",
    "koszt_wlasny": "Koszt własny sprzedaży",
    "zysk_brutto_sprzedaz": "Zysk brutto ze sprzedaży",
    "ebitda": "EBITDA (definicja StockAnalysis)",
    "ebit": "Zysk operacyjny (definicja StockAnalysis)",
    "zysk_przed_opodatkowaniem": "Zysk przed opodatkowaniem",
    "zysk_kontynuowana": "Zysk netto z działalności kontynuowanej",
    "zysk_zaniechana": "Zysk netto z działalności zaniechanej (Sapiens)",
    "zysk_netto": "Zysk netto ogółem",
    "zysk_niekontrolujace": "Zysk netto przypadający udziałom niekontrolującym",
    "zysk_akcjonariusze": "Zysk netto akcjonariuszy jednostki dominującej",
    "eps": "EPS podstawowy (PLN)",
})
quarters = [ws.cell(4, c).value for c in range(2, 8)]
ends = [ws.cell(5, c).value for c in range(2, 8)]
_, bl = grab("Bilans", {
    "aktywa_razem": "Aktywa razem",
    "aktywa_obrotowe": "Aktywa obrotowe",
    "gotowka": "Środki pieniężne i ekwiwalenty",
    "kapital_dominujacy": "Kapitał własny akcjonariuszy jednostki dominującej",
    "udzialy_niekontrolujace": "Udziały niekontrolujące",
    "zobowiazania": "Zobowiązania ogółem",
    "zadluzenie": "w tym zadłużenie finansowe",
})
_, cf = grab("Przepływy", {
    "cfo": "Przepływy z działalności operacyjnej",
    "cfi": "Przepływy z działalności inwestycyjnej",
    "cff": "Przepływy z działalności finansowej",
    "capex": "Nakłady inwestycyjne (CAPEX)",
    "dywidendy": "Dywidendy wypłacone akcjonariuszom",
    "fcf": "Wolne przepływy pieniężne (FCF = CFO + CAPEX)",
})
rows = []
for i, qid in enumerate(IDS):
    row = {"id": qid, "kwartal": quarters[i], "koniec_okresu": ends[i]}
    for d in (rz, bl, cf):
        for k, v in d.items():
            row[k] = v[i]
    rows.append(row)

_, br = grab("BiznesRadar", {
    "przychody_tys": "Przychody ze sprzedaży",
    "ebit_tys": "Zysk operacyjny (EBIT)",
    "zysk_przed_opodatkowaniem_tys": "Zysk przed opodatkowaniem",
    "cfo_tys": "Przepływy z działalności operacyjnej",
})
brrows = []
for i, qid in enumerate(IDS):
    row = {"id": qid, "kwartal": quarters[i]}
    for k, v in br.items():
        row[k] = None if v[i] is None else int(round(v[i]))
    brrows.append(row)

meta_common = [{"label": "Plik źródłowy", "value": os.path.basename(src)}]
json.dump({"rows": rows, "meta": meta_common + [
    {"label": "Jednostka", "value": "mln PLN (EPS w PLN)"},
    {"label": "Pochodzenie", "value": "StockAnalysis.com, Asseco Poland (WSE:ACP), dane kwartalne przekształcone (Sapiens jako działalność zaniechana), stan na 27.08.2026, pobrano 22.11.2026"},
]}, open(os.path.join(SCR, "asseco_kwartalnie.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump({"rows": brrows, "meta": meta_common + [
    {"label": "Jednostka", "value": "tys. PLN"},
    {"label": "Pochodzenie", "value": "BiznesRadar.pl, raporty finansowe ASSECO-POLAND (kwartalnie), pobrano 22.11.2026; kwartały 2025 sprzed przekształcenia"},
]}, open(os.path.join(SCR, "asseco_biznesradar.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(json.dumps(rows[-1], ensure_ascii=False))
print(json.dumps(brrows[0], ensure_ascii=False))
