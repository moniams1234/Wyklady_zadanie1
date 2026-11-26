from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L

OUT = r"C:\Users\48519\Documents\Monika\WYKŁADY\Dane źródłowe\Asseco_Poland_dane_finansowe_2025-2026.xlsx"
Q = ["I kw. 2025", "II kw. 2025", "III kw. 2025", "IV kw. 2025", "I kw. 2026", "II kw. 2026"]
END = ["31.03.2025", "30.06.2025", "30.09.2025", "31.12.2025", "31.03.2026", "30.06.2026"]
B = None  # brak danych

F = "Arial"
f_norm = Font(name=F, size=10)
f_bold = Font(name=F, size=10, bold=True)
f_title = Font(name=F, size=12, bold=True, color="FFD400")
f_head = Font(name=F, size=10, bold=True, color="FFFFFF")
f_note = Font(name=F, size=9, italic=True, color="595959")
f_input = Font(name=F, size=10, color="0000FF")
fill_title = PatternFill("solid", fgColor="000000")
fill_head = PatternFill("solid", fgColor="262626")
fill_key = PatternFill("solid", fgColor="FFF2B3")
thin = Side(style="thin", color="BFBFBF")
NUM = '#,##0.0;(#,##0.0);"-"'
NUM0 = '#,##0;(#,##0);"-"'
EPS = '0.00;(0.00);"-"'
PCT = '0.0%;(0.0%);"-"'


def sheet(wb, name, title, unit, src, rows, fmt=NUM, totals=True, notes=()):
    ws = wb.create_sheet(name)
    ncol = 1 + len(Q) + (2 if totals else 0)
    ws["A1"] = title
    for c in range(1, ncol + 1):
        ws.cell(1, c).fill = fill_title
    ws["A1"].font = f_title
    ws["A2"] = f"Dane skonsolidowane, {unit}. Źródło: {src}"
    ws["A2"].font = f_note
    hdr = ["Pozycja"] + Q + (["Rok 2025", "I półr. 2026"] if totals else [])
    for c, h in enumerate(hdr, 1):
        cell = ws.cell(4, c, h)
        cell.font, cell.fill = f_head, fill_head
        cell.alignment = Alignment(horizontal="center" if c > 1 else "left", wrap_text=True)
    ws.cell(5, 1, "Koniec okresu").font = f_note
    for i, d in enumerate(END):
        ws.cell(5, 2 + i, d).font = f_note
        ws.cell(5, 2 + i).alignment = Alignment(horizontal="center")
    r = 6
    pos = {}
    for row in rows:
        label, vals = row[0], row[1]
        opt = row[2] if len(row) > 2 else {}
        pos[label] = r
        ws.cell(r, 1, label).font = f_bold if opt.get("key") else f_norm
        rfmt = opt.get("fmt", fmt)
        for i, v in enumerate(vals):
            c = ws.cell(r, 2 + i)
            if isinstance(v, str) and v.startswith("="):
                c.value = v.format(r=r, **{k: pos[k] for k in []})
                c.font = f_bold if opt.get("key") else f_norm
            elif v is None:
                c.value = "brak"
                c.font = f_note
                c.alignment = Alignment(horizontal="center")
            else:
                c.value = v
                c.font = Font(name=F, size=10, color="0000FF", bold=bool(opt.get("key")))
            c.number_format = rfmt
        if totals:
            agg = opt.get("agg", "sum")
            a, b2 = ws.cell(r, 8), ws.cell(r, 9)
            if agg == "sum" and None not in vals[:4]:
                a.value = f"=SUM(B{r}:E{r})"
            elif agg == "last":
                a.value = f"=E{r}"
            else:
                a.value = "brak" if agg == "sum" else None
            if agg == "sum" and None not in vals[4:6]:
                b2.value = f"=SUM(F{r}:G{r})"
            elif agg == "last":
                b2.value = f"=G{r}"
            elif agg == "sum":
                b2.value = "brak"
            for c in (a, b2):
                c.number_format = rfmt
                c.font = f_note if c.value == "brak" else (f_bold if opt.get("key") else f_norm)
                if c.value == "brak":
                    c.alignment = Alignment(horizontal="center")
        if opt.get("key"):
            for c in range(1, ncol + 1):
                ws.cell(r, c).fill = fill_key
        for c in range(1, ncol + 1):
            ws.cell(r, c).border = Border(bottom=thin)
        r += 1
    r += 1
    for n in notes:
        ws.cell(r, 1, n).font = f_note
        r += 1
    ws.column_dimensions["A"].width = 52
    for c in range(2, ncol + 1):
        ws.column_dimensions[L(c)].width = 13
    ws.freeze_panes = "B6"
    ws.sheet_view.showGridLines = False
    return ws, pos


wb = Workbook()
wb.remove(wb.active)
SA = "StockAnalysis.com (stockanalysis.com/quote/wse/ACP/financials), stan na 27.08.2026, pobrano 22.11.2026"
BR = "BiznesRadar.pl (raporty finansowe ASSECO-POLAND, kwartalnie), pobrano 22.11.2026"

# --- RZiS ---
ws, p = sheet(wb, "RZiS", "ASSECO POLAND S.A. - RACHUNEK ZYSKÓW I STRAT (kwartalnie)", "mln PLN", SA, [
    ("Przychody ze sprzedaży", [4044, 3943, 4268, 4525, 4399, 4851], {"key": True}),
    ("Koszt własny sprzedaży", [3181, 3072, 3345, 3541, 3381, 3707]),
    ("Zysk brutto ze sprzedaży", ["=B6-B7", "=C6-C7", "=D6-D7", "=E6-E7", "=F6-F7", "=G6-G7"]),
    ("EBITDA (definicja StockAnalysis)", [581.4, 585.1, 544.5, 635.2, 690.1, 789]),
    ("Zysk operacyjny (definicja StockAnalysis)", [397.9, 398.7, 431.4, 591.7, 508.1, 589.2]),
    ("Zysk przed opodatkowaniem", [359.5, 341.2, 373.9, 394.3, 567.8, 556.6], {"key": True}),
    ("Zysk netto z działalności kontynuowanej", [279.6, 259.8, 304.1, 317.9, 465.4, 407.9]),
    ("Zysk netto z działalności zaniechanej (Sapiens)", [7.7, 5.6, 5.2, 502.4, 0, 0]),
    ("Zysk netto ogółem", ["=B12+B13", "=C12+C13", "=D12+D13", "=E12+E13", "=F12+F13", "=G12+G13"]),
    ("Zysk netto przypadający udziałom niekontrolującym", [151.1, 119.6, 138.2, 134.8, 237.0, 206.7]),
    ("Zysk netto akcjonariuszy jednostki dominującej", [136.2, 145.8, 171.1, 685.5, 228.4, 201.2], {"key": True}),
    ("EPS podstawowy (PLN)", [2.00, 2.14, 2.51, 8.50, 2.84, 2.50], {"fmt": EPS}),
    ("Liczba akcji (mln, średnia)", [68, 68, 68, 81, 81, 81], {"fmt": NUM0, "agg": "none"}),
    ("Marża brutto ze sprzedaży", ["=IFERROR(B8/B6,0)", "=IFERROR(C8/C6,0)", "=IFERROR(D8/D6,0)", "=IFERROR(E8/E6,0)", "=IFERROR(F8/F6,0)", "=IFERROR(G8/G6,0)"], {"fmt": PCT, "agg": "none"}),
    ("Marża netto (akcjonariusze jedn. dominującej)", ["=IFERROR(B16/B6,0)", "=IFERROR(C16/C6,0)", "=IFERROR(D16/D6,0)", "=IFERROR(E16/E6,0)", "=IFERROR(F16/F6,0)", "=IFERROR(G16/G6,0)"], {"fmt": PCT, "agg": "none"}),
], notes=[
    "Niebieskie liczby to dane pobrane ze źródła. Czarne to formuły.",
    "Kwartały 2025 są przekształcone (Sapiens jako działalność zaniechana, MSSF 5), więc są porównywalne z 2026.",
    "Przychody z czterech kwartałów 2025 sumują się do 16 780 mln PLN, czyli do przychodów roku 2025 raportowanych przez Asseco.",
    "Zysk operacyjny i EBITDA wylicza StockAnalysis według własnej definicji. Suma za 2025 (1 820 mln) różni się od raportowanego EBIT 1 615 mln PLN; zob. arkusz BiznesRadar.",
    "Działalność zaniechana w 2026: źródło pokazuje '-' (brak pozycji); przyjęto 0.",
    "Brak danych za III kw. 2026: raport nie był jeszcze opublikowany w źródłach na dzień pobrania.",
])
# marże: łączne za okresy
for col, a, b in (("H", "H8", "H6"), ("I", "I8", "I6")):
    ws[f"{col}19"] = f"=IFERROR({a}/{b},0)"
    ws[f"{col}20"] = f"=IFERROR({col}16/{b},0)"
    for rr in (19, 20):
        ws[f"{col}{rr}"].number_format = PCT
        ws[f"{col}{rr}"].font = f_norm
for rr in (16, 17):
    pass

# --- Bilans ---
sheet(wb, "Bilans", "ASSECO POLAND S.A. - BILANS (na koniec kwartału)", "mln PLN", SA, [
    ("Aktywa trwałe", ["=B8-B7", "=C8-C7", "=D8-D7", "=E8-E7", "=F8-F7", "=G8-G7"]),
    ("Aktywa obrotowe", [9143, 8355, 10441, 12461, 13097, 11584]),
    ("Aktywa razem", [19852, 19447, 20032, 23064, 24050, 22774], {"key": True}),
    ("Środki pieniężne i ekwiwalenty", [3075, 2469, 2709, 7246, 6581, 5105]),
    ("Środki pieniężne i inwestycje krótkoterminowe", [3077, 2527, 2739, 7313, 6586, 5357]),
    ("Kapitał własny akcjonariuszy jednostki dominującej", [5530, 5375, 5640, 7426, 7787, 6959], {"key": True}),
    ("Udziały niekontrolujące", [3927, 3828, 4293, 5467, 5698, 5178]),
    ("Kapitał własny ogółem", ["=B11+B12", "=C11+C12", "=D11+D12", "=E11+E12", "=F11+F12", "=G11+G12"]),
    ("Zobowiązania ogółem", [10395, 10243, 10099, 10171, 10565, 10637]),
    ("w tym zadłużenie finansowe", [3712, 3793, 3593, 3309, 3674, 3638]),
    ("Dług netto (gotówka netto, gdy ujemny)", ["=B15-B9", "=C15-C9", "=D15-D9", "=E15-E9", "=F15-F9", "=G15-G9"]),
    ("Kontrola: aktywa - kapitał - zobowiązania", ["=B8-B13-B14", "=C8-C13-C14", "=D8-D13-D14", "=E8-E13-E14", "=F8-F13-F14", "=G8-G13-G14"]),
], totals=False, notes=[
    "Dane na koniec każdego kwartału (stany, nie sumy).",
    "Wiersz kontrolny powinien być bliski zeru; drobne różnice wynikają z zaokrągleń źródła do 1 mln PLN.",
    "Wzrost gotówki w IV kw. 2025 to wpływy ze sprzedaży Sapiens.",
])

# --- Przepływy ---
sheet(wb, "Przepływy", "ASSECO POLAND S.A. - PRZEPŁYWY PIENIĘŻNE (kwartalnie)", "mln PLN", SA, [
    ("Przepływy z działalności operacyjnej", [417.3, 382.5, B, 1470, -187.3, 382], {"key": True}),
    ("Przepływy z działalności inwestycyjnej", [-266.8, -257.6, B, 2265, -752.6, 291.7]),
    ("Przepływy z działalności finansowej", [-266.7, -737.2, B, 446.7, 107.2, -2223]),
    ("Nakłady inwestycyjne (CAPEX)", [-45.8, -48.7, B, -52.7, -47.4, -51.4]),
    ("Dywidendy wypłacone akcjonariuszom", [B, -268.7, B, B, B, -1051]),
    ("Wolne przepływy pieniężne (FCF = CFO + CAPEX)", ["=B6+B9", "=C6+C9", B, "=E6+E9", "=F6+F9", "=G6+G9"], {"key": True}),
    ("Przepływy pieniężne netto (wg źródła)", [-251.2, -640.4, B, 4288, -646.3, -1472]),
], notes=[
    "III kw. 2025: StockAnalysis nie podaje przepływów (raport przekształcony po klasyfikacji Sapiens). Arkusz BiznesRadar ma wartości za ten kwartał.",
    "Dywidendy 'brak' oznacza '-' w źródle; nie wiadomo, czy to zero, czy brak danych.",
    "Przepływy netto podane przez źródło mogą nie równać się sumie trzech sekcji (różnice kursowe, działalność zaniechana).",
])
# fix FCF brak cell font
ws = wb["Przepływy"]
ws["D11"].font = f_note
ws["D11"].alignment = Alignment(horizontal="center")

# --- BiznesRadar ---
sheet(wb, "BiznesRadar", "ASSECO POLAND S.A. - DANE PORÓWNAWCZE Z BIZNESRADAR", "tys. PLN", BR, [
    ("Przychody ze sprzedaży", [4576900, 4460600, 3217000, 4525300, 4399400, 4851000], {"key": True}),
    ("Techniczny koszt wytworzenia produkcji sprzedanej", [3533700, 3437700, 2649600, 3540600, 3381200, 3724100]),
    ("Koszty sprzedaży", [253900, 247600, 121600, 226200, 218400, 238500]),
    ("Koszty ogólnego zarządu", [302700, 308100, 158200, 282100, 276200, 294700]),
    ("Zysk ze sprzedaży", [486600, 467200, 287600, 476400, 523600, 593700]),
    ("Zysk operacyjny (EBIT)", [470100, 458200, 285000, 401700, 512600, 570100], {"key": True}),
    ("Zysk przed opodatkowaniem", [446900, 403000, 224800, 394300, 567800, 556600]),
    ("Przepływy z działalności operacyjnej", [417300, 382500, 610500, 1470300, -187300, 382000]),
    ("Free Cash Flow (definicja BiznesRadar)", [271800, 227200, 504400, 1335600, -320100, 238000]),
    ("Przepływy pieniężne razem", [-116200, -612300, 541900, 4181600, -832700, -1549200]),
], fmt=NUM0, notes=[
    "BiznesRadar wylicza kwartały z danych narastających. I i II kw. 2025 pochodzą z raportów sprzed przekształcenia (z Sapiens),",
    "a III kw. 2025 to różnica między przekształconymi danymi za 9 miesięcy a nieprzekształconym I półroczem, stąd zaniżone przychody.",
    "Sumy roczne są poprawne: przychody 2025 = 16 780 mln PLN, EBIT 2025 = 1 615 mln PLN (zgodnie z raportem rocznym Asseco).",
    "Do analizy kwartalnej używaj arkuszy RZiS/Bilans/Przepływy; ten arkusz służy do porównania i uzupełnienia III kw. 2025.",
    "Wartości zysku netto, EBITDA i pozostałych pozycji bilansu nie zostały odczytane z tej strony.",
])

# --- Źródła ---
ws = wb.create_sheet("Źródła")
lines = [
    ("ŹRÓDŁA I UWAGI", f_title),
    ("Spółka: Asseco Poland S.A. (GPW: ACP), dane skonsolidowane, MSSF.", f_norm),
    ("Zakres: I kw. 2025 - II kw. 2026 (ostatni opublikowany raport: 27.08.2026). Raport za III kw. 2026 nie był dostępny 22.11.2026.", f_norm),
    ("", f_norm),
    ("1. StockAnalysis.com, Asseco Poland (WSE:ACP), kwartalne sprawozdania (mln PLN):", f_bold),
    ("   https://stockanalysis.com/quote/wse/ACP/financials/?p=quarterly", f_norm),
    ("   https://stockanalysis.com/quote/wse/ACP/financials/balance-sheet/?p=quarterly", f_norm),
    ("   https://stockanalysis.com/quote/wse/ACP/financials/cash-flow-statement/?p=quarterly", f_norm),
    ("2. BiznesRadar.pl, raporty finansowe ASSECO-POLAND, kwartalnie (tys. PLN):", f_bold),
    ("   https://www.biznesradar.pl/raporty-finansowe-rachunek-zyskow-i-strat/ASSECO-POLAND,Q", f_norm),
    ("   https://www.biznesradar.pl/raporty-finansowe-przeplywy-pieniezne/ASSECO-POLAND,Q", f_norm),
    ("", f_norm),
    ("Dane są z serwisów agregujących, nie z raportów spółki. Przed użyciem w publikacji sprawdź je z raportami okresowymi na inwestor.asseco.com.", f_bold),
    ("Kontrola: przychody 2025 i zysk przed opodatkowaniem 2025 są zgodne w obu źródłach (16 780 mln i 1 469 mln PLN).", f_norm),
]
for i, (t, f) in enumerate(lines, 1):
    ws.cell(i, 1, t).font = f
ws["A1"].fill = fill_title
ws.column_dimensions["A"].width = 120
ws.sheet_view.showGridLines = False

wb.save(OUT)
print("saved", OUT)
