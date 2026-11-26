# Wykłady: dane i dashboard Asseco Poland

Materiały do wykładów: wyniki finansowe Asseco Poland S.A. (GPW: ACP) od I kw. 2025 oraz interaktywny dashboard.

## Zawartość

| Plik | Co to jest |
|---|---|
| Skrót „Asseco Poland - aplikacja” na pulpicie | **Główna aplikacja.** Dwuklik uruchamia ją w tle, bez okna (przez `pythonw.exe`), i otwiera przeglądarkę na http://127.0.0.1:8765. Ponowny dwuklik, gdy aplikacja już działa, tylko otwiera przeglądarkę. Zakładki: „Wyniki finansowe”, „Notowania”, „Wiadomości i komunikaty”, „Moje notatki i ulubione”. Aplikację zatrzymuje przycisk „Zamknij aplikację” w prawym górnym rogu strony (kliknij dwa razy). Komunikaty i błędy trafiają do `aplikacja/dane/serwer.log`. |
| `aplikacja/uruchom.bat` | To samo z widocznym oknem konsoli, przydatne, gdy coś nie działa. |
| `aplikacja/dane/baza.sqlite` | Baza: notowania, wiadomości, komentarze dzienne, notatki i ulubione. **Tego pliku nie usuwaj**, bo są w nim Twoje notatki. |
| `Asseco_Poland_dashboard.html` | Starsza wersja offline, tylko z wynikami finansowymi. Otwierasz ją dwuklikiem, bez serwera. |
| `Dane źródłowe/Asseco_Poland_dane_finansowe_2025-2026.xlsx` | Dane źródłowe: arkusze RZiS, Bilans, Przepływy, BiznesRadar, Źródła. |
| `skrypty/` | Skrypty, z których powstały plik xlsx i wersja offline. |

Wymagania: Python 3 (wystarczą biblioteki standardowe; `openpyxl` jest potrzebny tylko w `skrypty/`).

## Zakładka „Wiadomości i komunikaty”

**Filtry:**
- Najważniejsze: wiadomości o Asseco, komunikaty ESPI i podsumowania sesji (widok domyślny);
- O Asseco;
- Komunikaty ESPI;
- Podsumowania sesji;
- Rynek;
- Wszystkie;
- ★ Ulubione.

Możesz też szukać w tytułach i treści oraz zawęzić zakres dat. Każda pozycja ma gwiazdkę ☆, która zapisuje ją w ulubionych, i odnośnik „Sesja …”, który otwiera dany dzień na wykresie notowań.

- **O Asseco:** lista wiadomości o spółce na Bankier.pl (od 2006 r.) oraz wiadomości rynkowe, które wspominają Asseco.
- **Komunikaty ESPI:** kanał RSS Bankier.pl (patrz ograniczenie niżej).
- **Podsumowania sesji:** tworzone automatycznie dla każdej sesji od 2016 r. Zawierają:
  - zamknięcia i zmiany WIG20, WIG, mWIG40 i sWIG80;
  - porównanie dużych i małych spółek;
  - obroty WIG20 na tle 20 sesji (od 2026 r.);
  - Asseco na tle rynku;
  - wynik WIG20 od początku roku;
  - nagłówki dnia, najpierw te o całym rynku.
- **Rynek:** wiadomości giełdowe z Bankier.pl i Parkietu, zbierane od 17.11.2026 przy każdym odświeżeniu.

Powtórzone wiadomości, czyli ten sam tytuł w ciągu 3 dni, są pomijane.

## Zakładka „Moje notatki i ulubione”

- **Notatki:** wszystkie Twoje notatki, pogrupowane według dni, z wyszukiwaniem, edycją i usuwaniem.
- **Ulubione dni:** każdy z komentarzem dnia i liczbą notatek.
- **Ulubione wiadomości i komunikaty.**

Kliknięcie daty otwiera ten dzień w zakładce Notowania. Notatki dodajesz w panelu dnia w zakładce Notowania.

## Zakładka „Notowania”

- **Kursy:** Asseco Poland oraz indeksy WIG20, WIG, mWIG40 i sWIG80, każdy z ostatnią zmianą dzienną.
- **Wykres historyczny** w zakresach od 1 miesiąca do 10 lat, w dwóch trybach:
  - „Kurs Asseco” w PLN;
  - „Porównanie” Asseco z wybranymi indeksami, gdzie 100 to początek okresu.

  Pod osią są znaczniki: ● wiadomość, R raport okresowy, D odcięcie dywidendy, ★ ulubiony dzień, ✎ notatka.
- **Panel dnia** pojawia się po kliknięciu dnia na wykresie (przełączasz dni strzałkami ← →). Pokazuje:
  - kurs, zmianę i indeksy tego dnia;
  - komentarz „co wpłynęło na kurs”;
  - wiadomości i wydarzenia dotyczące Asseco;
  - podsumowanie rynku;
  - rozwijaną listę wiadomości z rynku z tego dnia.

  Możesz tu dodawać, edytować i usuwać własne notatki oraz oznaczać gwiazdką dzień i poszczególne wiadomości.

**Komentarz dzienny** tworzy reguła, nie analityk. Reguła porównuje zmianę kursu z WIG20, sprawdza obrót na tle 20 sesji i zestawia sesję z wiadomościami, raportami okresowymi i dywidendą. Pokazuje zbieżności w czasie, a nie udowodnione przyczyny.

**Źródła notowań i wiadomości:**
- Asseco: Yahoo Finance (ACP.WA).
- Indeksy: Bankier.pl (historia do 2.01.2026) i BiznesRadar.pl (kolejne sesje).
- Wiadomości: zobacz zakładkę „Wiadomości i komunikaty”.

Kanał ESPI pokazuje tylko 10 ostatnich komunikatów całej giełdy. Raport ESPI Asseco trafi więc do bazy tylko wtedy, gdy odświeżenie wypadnie niedługo po jego publikacji. Na razie nie ma ani jednego, a pełnej listy komunikatów spółki nie da się pobrać automatycznie: strona Bankiera ładuje ją skryptem, a strona inwestorska Asseco blokuje pobieranie.

**Odświeżanie danych:**
- codziennie o 18:30 przez zadanie „Asseco - odswiezanie danych” w Harmonogramie zadań Windows (jeśli komputer był wyłączony, zadanie uruchomi się po jego włączeniu);
- przy starcie aplikacji, jeśli dane są starsze niż 12 godzin;
- przyciskiem „Odśwież teraz”.

Przebieg zapisuje się w `aplikacja/dane/odswiez.log`. Zadanie usuniesz w Harmonogramie zadań albo poleceniem `schtasks /Delete /TN "Asseco - odswiezanie danych"`.

## Dashboard

- **Kafelki:** przychody, EBITDA, zysk netto akcjonariuszy jednostki dominującej i gotówka netto dla wybranego kwartału. Pokazują zmianę r/r albo k/k dla kwartałów 2025, bo nie ma danych za 2024.
- **Wykres słupkowy:** pozycję wybierasz z listy. Kliknięcie słupka zmienia kwartał na kafelkach i w tabeli.
- **Wykres zysku netto:** działalność kontynuowana, zaniechana (Sapiens) i część przypadająca akcjonariuszom jednostki dominującej.
- **Wykres gotówki i zadłużenia finansowego.**
- **Tabele:** wszystkie dane kwartalne oraz porównanie z danymi BiznesRadar.

Po najechaniu kursorem na wykres widać dokładne wartości.

## Dane

- **Zakres:** I kw. 2025 – II kw. 2026, dane skonsolidowane, MSSF, w mln PLN (arkusz BiznesRadar w tys. PLN). Raport za III kw. 2026 nie był dostępny 22.11.2026.
- **Źródła:**
  - [StockAnalysis.com](https://stockanalysis.com/quote/wse/ACP/financials/?p=quarterly) (arkusze główne);
  - [BiznesRadar.pl](https://www.biznesradar.pl/raporty-finansowe-rachunek-zyskow-i-strat/ASSECO-POLAND,Q) (porównanie).

  Dane pobrano 22.11.2026. To serwisy agregujące, a nie raporty spółki, więc kluczowe liczby sprawdź na inwestor.asseco.com.
- **Kwartały 2025 w arkuszach głównych są przekształcone:** Sapiens jest w nich działalnością zaniechaną (MSSF 5), więc da się je porównywać z 2026. BiznesRadar pokazuje I i II kw. 2025 sprzed przekształcenia. Jego III kw. 2025 jest różnicą między danymi przekształconymi i nieprzekształconymi, dlatego przychody za ten kwartał są zaniżone. Sumy roczne w obu źródłach są zgodne: przychody 2025 to 16 780 mln PLN.
- **Zysk operacyjny i EBITDA** ze StockAnalysis są liczone według definicji serwisu. Suma za 2025 to 1 820 mln PLN, a raportowany EBIT wynosi 1 615 mln PLN (wartość z BiznesRadar).
- **Braki:** przepływów pieniężnych za III kw. 2025 nie ma w StockAnalysis.

## Aktualizacja po nowym raporcie

Uruchom z folderu `skrypty`:

1. Dopisz nowy kwartał w `zbuduj_xlsx.py`, czyli w listach `Q` i `END` oraz w wartościach każdego wiersza. Potem uruchom `python zbuduj_xlsx.py`. Formuły przelicz w Excelu: otwórz plik i zapisz go.
2. Uruchom `python xlsx_do_json.py`. Skrypt czyta przeliczony xlsx i dopisuje kwartał do listy `IDS`.
3. Uruchom `python zbuduj_dashboard.py`. Skrypt nadpisuje `Asseco_Poland_dashboard.html`.

Aplikacja wczyta nowe dane finansowe przy najbliższym odświeżeniu, bo czyta te same pliki JSON z folderu `skrypty`.

Wymagania: Python z pakietem `openpyxl`.
