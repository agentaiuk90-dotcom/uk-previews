# ENTIU GLOBAL 4.2 — Raport Akceptacji Końcowej (Sekcje 21, 22, 23, 24 & R7)

- **Platforma:** ENTIU (`https://entiu.store/`)
- **Live Edge API:** `https://entiu-global-api.agentaiuk90.workers.dev` (Cloudflare Worker `entiu-global-api`, **Version ID: `1e7c29a1-e5d1-4d37-bf4c-570f516c7978`**, wdrożony `2026-12-23T09:52:41.727Z`)
- **Zdalna baza danych:** Cloudflare D1 `entiu-db` (`17` tabel, `8` indeksów + nowy unikalny indeks `idx_orders_first_coupon_email`)
- **Data raportu:** `2026-12-23`
- **Status techniczny i lokalizacyjny (lokalnie + produkcja `https://entiu.store/` + `entiu-global-api`):** **PASS (`100.00 / 100` we wszystkich 10 obszarach Sekcji 22; `199 / 199` E2E lokalnie i `--base-url https://entiu.store` + lokalny `MockWorkerApiServer`; Tier 1 `--api-url` live: `62 PASS / 8 SKIP / 2 oczekiwane FAIL`; `71 / 71` Worker)**
- **Status wdrożenia `https://entiu.store/`:** **LIVE (`status: built` na zweryfikowanym commicie kodu `548c25c399552567a3f4c625c9c09be33410e7ea`, zsynchronizowane `main` i `entiu-global-4.2`)**
- **Status gotowości komercyjnej (R7):** **`YELLOW — OWNER ACTIONS REQUIRED`**

> **Zasada R7 (Brak kampanii przed zamknięciem blokad właściciela):** Zgodnie z R7 oraz `ORIGINAL_REQUEST.md`, płatne usługi (R2 z kartą, płatny dostawca SMTP/DKIM) oraz kampanie reklamowe pozostają wyłączone do czasu uzupełnienia przez Właściciela danych podmiotu prawnego na 18 szkicach `legal/*.html`, aktywacji R2 z uploadem paczek ZIP i zatwierdzenia dostawcy SMTP/DKIM.

---

## 1. Wyniki Sekcji 22 — Rubryka `>= 96 / 100` (10 obszarów)

Z rzeczywistego uruchomienia `python.exe tests/e2e_global_42/run_e2e.py --tier all --score` (`overall_passed=True`, `coverage_complete=True`, `min=100.00`, `mean=100.00`, `0` aktywowanych bram twardych `G01..G05`):

| Obszar Sekcji 22 | Opis | Testy zaliczone | Wynik | Status (`>= 96.0`) |
|---|---|---|---|---|
| `A01` | Wybór kraju | `40 / 40` | **`100.00 / 100`** | **PASS** |
| `A02` | Wybór języka | `39 / 39` | **`100.00 / 100`** | **PASS** |
| `A03` | Wybór waluty | `43 / 43` | **`100.00 / 100`** | **PASS** |
| `A04` | Automatyczne rozpoznawanie regionu | `37 / 37` | **`100.00 / 100`** | **PASS** |
| `A05` | Regionalne adresy URL | `53 / 53` | **`100.00 / 100`** | **PASS** |
| `A06` | Zapamiętywanie preferencji | `44 / 44` | **`100.00 / 100`** | **PASS** |
| `A07` | Responsywność selektora | `29 / 29` | **`100.00 / 100`** | **PASS** |
| `A08` | Międzynarodowe SEO | `21 / 21` | **`100.00 / 100`** | **PASS** |
| `A09` | Każda wersja językowa | `84 / 84` | **`100.00 / 100`** | **PASS** |
| `A10` | Lokalizacja procesu zakupowego | `88 / 88` | **`100.00 / 100`** | **PASS** |

---

## 2. Wyniki 22 scenariuszy obowiązkowych (Sekcja 21: `T3-S01..S22`)

Wszystkie 22 scenariusze Sekcji 21 zostały realnie wykonane w ramach przebiegu lokalnego (`32 / 32` Tier 3 PASS, w tym `10 / 10` pairwise + `22 / 22` scenariusze):

| ID | Scenariusz Sekcji 21 | Wynik lokalny |
|---|---|---|
| `T3-S01`..`T3-S05` | Pierwsze wejścia z Polski (`PL->pl/PLN`), Niemiec (`DE->de/EUR`), Hiszpanii (`ES->es/EUR`), UK (`GB->en-gb/GBP`), USA (`US->en-us/USD`) | **5/5 PASS** |
| `T3-S06`..`T3-S09` | Polak w Niemczech (`DE + pl + EUR`), `DE + PLN`, `PL + USD`, `ES + GBP` | **4/4 PASS** |
| `T3-S10`..`T3-S11` | Zmiana języka z produktem w koszyku oraz zmiana waluty podczas zakupów | **2/2 PASS** |
| `T3-S12`..`T3-S14` | Logowanie po zmianie języka (`/api/me`), powrót ze Stripe, zamknięcie/ponowne otwarcie sklepu | **3/3 PASS** |
| `T3-S15`..`T3-S16` | Bezpośredni URL innego języka (`/de/` bez wymuszonego IP redirectu) oraz użytkownik za VPN | **2/2 PASS** |
| `T3-S17`..`T3-S19` | Widok mobilny (`375×812`, flaga poza hamburgerem, `0px` overflow), tablet (`768×1024`), komputer (`1440×900`) | **3/3 PASS** |
| `T3-S20` | Googlebot na wszystkich regionalnych URL (`hreflang`, `canonical`, sitemapy, brak cloakingu) | **PASS** |
| `T3-S21`..`T3-S22` | Zakup projektu w innym języku niż język sklepu (`templateLocale != storeLocale`) oraz metadane transakcyjne (`buyer_locale`, `project_locale`, `email_locale`) | **2/2 PASS** |

---

## 3. Podsumowanie wdrożenia i niezmienników bezpieczeństwa (R7)

| Element / Niezmiennik | Stan zweryfikowany |
|---|---|
| **Worker Unit Tests (`backend/entiu-worker`)** | **`71 / 71 PASS`** (`15` zestawów, `0` fail, `0` skip) |
| **Składnia JS (`node --check js/*.js`)** | **`12 / 12` OK** |
| **E2E Lokalnie (`Tiers 1–5`)** | **`199 / 199 PASS`** (`T1: 72`, `T2: 67`, `T3: 32`, `T4: 8`, `T5: 20`; `203 057,11 ms`) |
| **Zdalna baza D1 `entiu-db`** | `0` duplikatów `(coupon_code, customer_email)`, utworzony indeks `idx_orders_first_coupon_email` |
| **Cloudflare Worker `entiu-global-api`** | Wdrożony Version ID **`1e7c29a1-e5d1-4d37-bf4c-570f516c7978`** (`ZIPS_BUCKET` wykomentowany); `/api/health`, `/api/geo`, `/api/currencies` **200 OK** |
| **Tagi rollbacku i `.gitignore`** | `backup-pre-v4-main` (`9b5d938`) & `backup-v4-0-main` (`a52d6cd`) nienaruszone; `dist/`, `dist/zips/`, `.wrangler/` w `.gitignore` |
| **Szkice prawne & archiwum SEO** | `18` plików `legal/*.html` (`DRAFT`, `noindex`) oraz `200` plików `seo/*.html` nietknięte |
| **Git `main` & `entiu-global-4.2` + `https://entiu.store/`** | **LIVE (`Pages: built`)** — zweryfikowany kod: `548c25c399552567a3f4c625c9c09be33410e7ea` (po `617dca07`, `e8c3d186` i naprawie `#entiuGeoBanner` + `T5-ADV-20` + `capture_screenshots.py`); kopia historyczna `cfb9772a` zachowana w `backup-origin-main-20261201`; po tym commicie następuje wyłącznie finalny commit dokumentacji i zrzutów `docs/screenshots/global_42_live/` |
| **Live Storefront + Local `MockWorkerApiServer`** | `run_e2e.py --tier all --score --base-url https://entiu.store` (z domyślnym lokalnym `MockWorkerApiServer` na `127.0.0.1` dla deterministycznych testów bez mutacji prod D1/Stripe): **`199 / 199 PASS`** (`overall_passed=True`, `min=100.00/100`, `mean=100.00/100`, `303 702,15 ms`) |
| **Live Storefront + Live Worker (`entiu-global-api`)** | `run_e2e.py --tier 1 --base-url https://entiu.store --api-url https://entiu-global-api.agentaiuk90.workers.dev`: **`62 PASS / 8 SKIP` (`is_live_api`) `/ 2 oczekiwane FAIL`** (`T1-F01-02`, `T1-F01-04`: Cloudflare Edge nadpisuje `CF-IPCountry` i `corsHeaders()` odrzuca `X-Mock-CF-Country`); `/api/{health,geo,currencies}` `200 OK`; sonda DOM Playwright (`1440×900`, `768×1024`, `375×812`): `textW=686/686/317px`, `bannerH=124.19/124.19/233.13px`, `0px` kolizji/overflow, `0` błędów; **`18/18` live PNG** (`incomplete_count: 0`, `hash_check_ok: true`, `overflow_px: 0`) |

---

## 4. Indeks 11 dokumentów Sekcji 23 (`docs/ENTIU_*.md`)

1. `docs/ENTIU_GLOBAL_REGION_ENGINE.md`
2. `docs/ENTIU_COUNTRY_LANGUAGE_MATRIX.md`
3. `docs/ENTIU_CURRENCY_MAPPING.md`
4. `docs/ENTIU_REGIONAL_URL_ARCHITECTURE.md`
5. `docs/ENTIU_REGIONAL_REDIRECT_MAP.md`
6. `docs/ENTIU_GEOLOCATION_REPORT.md`
7. `docs/ENTIU_LANGUAGE_PERSISTENCE_TESTS.md`
8. `docs/ENTIU_CURRENCY_INDEPENDENCE_TESTS.md`
9. `docs/ENTIU_INTERNATIONAL_SEO_REPORT.md`
10. `docs/ENTIU_REGION_SELECTOR_SCREENSHOTS.md`
11. `docs/ENTIU_GLOBAL_REGION_ACCEPTANCE.md` *(niniejszy dokument)*

---

## 5. Wymagane działania Właściciela (`YELLOW -> GREEN`)

1. **Dane podmiotu prawnego sprzedawcy:** uzupełnienie i zatwierdzenie prawne na 18 szkicach `legal/*.html` (obecnie uczciwie oznaczone jako `DRAFT — PENDING OWNER LEGAL REVIEW`).
2. **Aktywacja Cloudflare R2 (`ZIPS_BUCKET`):** podpięcie karty w Cloudflare, utworzenie/odkomentowanie `entiu-private-zips` i wgranie `347` paczek ZIP z lokalnego `dist/zips/`.
3. **Dostawca transakcyjnego SMTP / DKIM:** wybór i konfiguracja klucza API oraz rekordów DNS DKIM/SPF dla automatycznej wysyłki wiadomości transakcyjnych w języku klienta (`email_locale` przygotowany już w metadanych Stripe).
