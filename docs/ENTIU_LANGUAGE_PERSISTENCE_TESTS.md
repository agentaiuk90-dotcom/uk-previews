# ENTIU GLOBAL 4.2 — Raport Testów Języka, Trwałości Preferencji i Szablonów (`34 × 33` + `T1..T5`)

- **Zestaw testowy:** `tests/e2e_global_42/` (`test_tier1_features.py`, `test_tier2_boundaries.py`, `test_tier3_scenarios.py`, `test_tier4_journeys_matrix.py`, `test_tier5_adversarial.py`, `scorer_96.py`)
- **Zakres:** **34** kanoniczne wersje językowe, **1 122** przejść macierzowych (`34 języki × 33 waluty`), hierarchia preferencji, trwałość między odświeżeniami/nawigacją/logowaniem/powrotem ze Stripe, niezależność `templateLocale` (60 szablonów / 360 stron)
- **Data dokumentacji:** `2026-12-23`

---

## 1. Wyniki przedwdrożeniowe (pełny lokalny przebieg `199/199 PASS`)

Wykonane polecenie:
```powershell
python.exe tests/e2e_global_42/run_e2e.py --tier all --score
```
- **Łączny wynik:** **`199 / 199 PASS` (`0` FAIL, `0` SKIP, `0` ERROR, `0` NOT_RUN)** w czasie `203 057,11 ms`.
- **Podział wg poziomów (Tiers):**
  - Tier 1 (testy jednostkowe funkcji i API): **`72 / 72 PASS`**
  - Tier 2 (warunki brzegowe, aliasy, RTL, walidacje): **`67 / 67 PASS`**
  - Tier 3 (10 testów pairwise + 22 scenariusze Sekcji 21): **`32 / 32 PASS`**
  - Tier 4 (6 podróży E2E + macierz 34×33 + 34 witryny statyczne): **`8 / 8 PASS`**
  - Tier 5 (testy adwersarialne i regresyjne `GAP-01..24` + strażnik geometrii banera `#entiuGeoBanner`): **`20 / 20 PASS`**
- **Wyniki obszarów Sekcji 22 powiązanych z językiem i trwałością:**
  - `A01 Wybór kraju`: **`100.00 / 100`** (`40/40`)
  - `A02 Wybór języka`: **`100.00 / 100`** (`39/39`)
  - `A05 Regionalne adresy URL`: **`100.00 / 100`** (`53/53`)
  - `A06 Zapamiętywanie preferencji`: **`100.00 / 100`** (`44/44`)
  - `A09 Każda wersja językowa`: **`100.00 / 100`** (`84/84`)

---

## 2. Kluczowe scenariusze trwałości i niezależności języka

| ID testu | Badane zachowanie | Wynik |
|---|---|---|
| `T4-M01` | Macierz **`1 122` kombinacji (`34 języki × 33 waluty`)** w silniku `EntiuGlobal`: brak błędów konwersji, poprawne formatowanie `Intl.NumberFormat`, zachowanie waluty przy zmianie języka | **PASS** |
| `T4-M02` | Audyt wszystkich **34 statycznych sklepów** (`/pl/` .. `/th/`): HTTP 200, `document.documentElement.lang`, `dir` (`rtl` dla `ar`/`he`), `region-engine.js`, brak wycieków kluczy `[key]` ani angielskiego UI | **PASS** |
| `T3-S06..S09` | Polak w Niemczech (`DE + pl + EUR`), kombinacje `DE + PLN`, `PL + USD`, `ES + GBP` — pełna niezależność kraju, języka i waluty | **PASS** |
| `T3-S10` | Zmiana języka z produktem w koszyku (`PL -> DE` przy `USD`): przeniesienie na `/de/...`, zachowanie zawartości koszyka (`entiu_cart_v2`), waluty `USD` i kraju | **PASS** |
| `T3-S12` | Logowanie w portalu po zmianie języka: `GET/PATCH /api/me` synchronizuje `{ country_code, locale, currency }` w bazie D1 na jednym globalnym koncie | **PASS** |
| `T3-S13` | Powrót ze Stripe Checkout (`&lang=&currency=`): zachowanie wybranego języka, kraju i waluty po powrocie z płatności | **PASS** |
| `T3-S14` | Zamknięcie i ponowne otwarcie przeglądarki (`localStorage['entiu_global_prefs_v4']`): pełne odtworzenie wszystkich 4 osi preferencji | **PASS** |
| `T3-S15` | Bezpośredni URL innego języka (np. `/de/` przy IP `PL`): brak przymusowego przekierowania IP, ochrona bezpośredniego prefiksu przed cichym nadpisaniem (`isProtectedLocale`) | **PASS** |
| `T3-S21` + `T5-ADV-19` | Niezależny język kupowanego projektu (`templateLocale = fr` w sklepie `/pl/`, bezpośredni link `?tpl_lang=fr` na stronie produktu): Live Demo, `#tplLangSelect` i `order_items.project_locale` używają `fr`, podczas gdy interfejs sklepu pozostaje po polsku (`pl`) | **PASS** |
| `T5-ADV-10` | Zero surowych kluczy `[...]` i zero regresji językowych we wszystkich 34 wersjach sklepu i 38 słownikach | **PASS** |

---

## 3. Weryfikacja na produkcji (`https://entiu.store/`)

- **Stan po wdrożeniu Workera (`1e7c29a1`):** endpointy `/api/me` i `/api/checkout` obsługują pełny kontrakt 34 języków i `project_locale` w D1 `entiu-db`.
- **Stan witryny statycznej `https://entiu.store/` (`2026-12-23`, commit `548c25c`):**
  - Wykonano pełny nieinwazyjny przebieg `python.exe tests/e2e_global_42/run_e2e.py --tier all --score --base-url https://entiu.store` (z domyślnym lokalnym `MockWorkerApiServer` dla scenariuszy wymagających deterministycznego spoofingu kraju/konta bez zapisu w produkcyjnym D1/Stripe): **`199 / 199 PASS` (`0` FAIL, `0` SKIP, `0` ERROR, `303 702,15 ms`)**, **`overall_passed=True`, `min=100.00/100`, `mean=100.00/100`** we wszystkich 10 obszarach `A01..A10`.
  - Przebieg przeciwko produkcyjnemu Workerowi (`run_e2e.py --tier 1 --base-url https://entiu.store --api-url https://entiu-global-api.agentaiuk90.workers.dev`): **`62 PASS / 8 SKIP` (strażnik `is_live_api`) `/ 2 oczekiwane FAIL`** (`T1-F01-02`, `T1-F01-04` z uwagi na ochronę Edge `CF-IPCountry` i `corsHeaders()`).
  - Bezpośrednia sonda HTTP na żywo potwierdziła `200 OK` na `/` oraz wszystkich `34/34` drzewach `/pl/` .. `/th/`.
- **Zasada uczciwości (R7 / Sekcja 21):** **26** testów mutujących bazę/Stripe/nagłówki mockowe posiada strażnik `if ctx.is_live_api:` (`8` w Tier 1, `8` w Tier 2, `3` w Tier 3, `0` w Tier 4, `7` w Tier 5) i w trybie produkcyjnego API raportowanych jest jako `SKIP` (nigdy `PASS`), natomiast testy spoofujące `CF-IPCountry` nie przechodzą przeciwko prawdziwemu Cloudflare Edge ze względów bezpieczeństwa (Edge nadpisuje nagłówek realnym IP klienta).
