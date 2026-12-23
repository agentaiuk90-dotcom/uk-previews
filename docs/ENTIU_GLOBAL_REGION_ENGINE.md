# ENTIU GLOBAL 4.2 — Architektura Centralnego Silnika ENTIU GLOBAL REGION ENGINE

- **Platforma:** ENTIU (`https://entiu.store/`)
- **Wersja silnika:** `window.EntiuGlobal` `v4.2.0` (`js/region-engine.js`, 1 699 linii)
- **Integracja z silnikami:** `window.EntiuLang` `v4.2.0` (`js/lang-engine.js`) oraz `window.EntiuGlobalMatrix` (`js/global-matrix.js`)
- **Backend Edge API:** `https://entiu-global-api.agentaiuk90.workers.dev` (Cloudflare Worker `entiu-global-api`, Version ID `1e7c29a1-e5d1-4d37-bf4c-570f516c7978`, wdrożony `2026-12-23T09:52:41.727Z`)
- **Data dokumentacji:** `2026-12-23`
- **Status wdrożenia GitHub Pages:** **LIVE (`status: built`)** na zweryfikowanym commicie kodu `548c25c399552567a3f4c625c9c09be33410e7ea` (`main` i `entiu-global-4.2`, z zachowaniem kopii historycznej `cfb9772a` w `backup-origin-main-20261201`)

---

## 1. Cel i rola centralnego silnika

`ENTIU GLOBAL REGION ENGINE` (`window.EntiuGlobal`) stanowi jedyne źródło prawdy po stronie przeglądarki dla:
1. Kraju użytkownika (`country`, ISO-3166-1 alpha-2, 65 zdefiniowanych krajów w 7 regionach sprzedaży),
2. Języka interfejsu sklepu (`locale`, 34 kanoniczne prefiksy R5 + 24 aliasy),
3. Waluty prezentacji i rozliczenia (`currency`, 33 zweryfikowane waluty zakotwiczone do `GBP = 1.0000` oraz `GBP -> PLN = 5.3497`),
4. Języka kupowanego/podglądanego szablonu (`templateLocale`, niezależny 4. osiowy parametr),
5. Lokalnych metod płatności (`getPaymentMethods`), formatów adresowych (`getAddressFormat`), formatowania dat/liczb (`Intl.DateTimeFormat`, `Intl.NumberFormat`), wskazówek podatkowych (`getTaxHint`), weryfikacji zgodności waluty ze Stripe (`getStripeCurrencyInfo`), ochrony przed niezamierzonym nadpisaniem bezpośrednich ścieżek regionalnych (`isProtectedLocale`), banera pierwszego wejścia (`#entiuGeoBanner`), responsywnego przycisku flagowego w nagłówku (`#entiuFlagBtn`) oraz modalu 7 regionów (`#entiuRegionModal`),
6. Synchronizacji preferencji z globalnym kontem D1 (`GET /api/me`, `PATCH /api/me`) oraz koszykiem (`js/cart.js`) i portalem klienta (`js/portal.js`).

W ramach integracji bez powielania silników (`js/region-engine.js:9`):
- `window.EntiuGlobal` ustawia flagę `global.__ENTIU_GLOBAL_MANAGED__ = true`, wyłączając autonomiczny podwójny `boot()` w `js/lang-engine.js` oraz `js/global-matrix.js`,
- `js/lang-engine.js` pozostaje warstwą ładowania i interpolacji słowników `locales/<code>.json` (401 kluczy: `_meta` + 400 kluczy UI), obsługi `dir="rtl"` (`css/rtl.css`) i czcionek skryptowych (`el`, `uk`, `ru`, `ar`, `he`, `hi`, `zh-cn`, `zh-tw`, `ja`, `ko`, `th`),
- `js/global-matrix.js` dostarcza kanoniczną tabelę `LOCALES_34`, `CURRENCIES_33` (FX `2026-11-28`), `ALIASES`, `convertFromGbp()` oraz kompatybilne API `window.EntiuGlobalMatrix`.

---

## 2. Architektura 4-osiowej niezależności i hierarchia preferencji

Silnik utrzymuje w pamięci oraz w `localStorage` pod kluczem `entiu_global_prefs_v4` strukturę stanu:

```json
{
  "version": 4,
  "country": "GB",
  "region": "europe",
  "locale": "en-gb",
  "currency": "GBP",
  "templateLocale": "en-gb",
  "explicitCountry": false,
  "explicitLocale": false,
  "explicitCurrency": false,
  "explicitTemplateLocale": false,
  "bannerDismissed": false,
  "bannerDismissedAt": null,
  "geoDetected": null,
  "updatedAt": 1766480000000
}
```

### Hierarchia pierwszeństwa przy inicjalizacji (`boot()`, `js/region-engine.js:1557-1655`)
1. **Jawny prefiks ścieżki URL** (`/<locale>/...`, wykrywany przez `detectPathLocale()`).
2. **Jawny parametr zapytania URL** (`?lang=`, `?currency=`, `?country=`, `?tpl_lang=`).
3. **Zapisane preferencje użytkownika** (`localStorage['entiu_global_prefs_v4']` / synchronizacja konta D1 `GET /api/me`).
4. **Języki przeglądarki** (`navigator.languages` z normalizacją aliasów).
5. **Edge IP Geolocation** (`GET /api/geo` z Workera Cloudflare — tylko do wyświetlenia nieinwazyjnego banera na stronie głównej `/`, nigdy do przymusowego przekierowania IP).
6. **Wartość domyślna** (`en-gb` / `GB` / `GBP`).

### Ochrona bezpośredniego URL i świadomych wyborów (`isProtectedLocale`, `js/region-engine.js:899-937`)
- Wywołanie `setCountry(iso2, { applySuggestions })`:
  - Flaga `isProtectedLocale = Boolean(state.explicitLocale || detectPathLocale())` chroni aktywną lokalizację URL (np. bezpośrednie wejście na `/pl/` lub `/de/` z pustym `localStorage`).
  - Jeśli nowy kraj ma inne domyślne sugestie niż jawnie wybrana waluta (`state.explicitCurrency`) lub chroniony język (`isProtectedLocale`), silnik otwiera okno potwierdzenia `#erOverwritePrompt` z dwoma przyciskami: `#erOverwriteKeep` (zachowaj bieżący język/walutę, zmień tylko kraj) oraz `#erOverwriteApply` (zastosuj sugerowany język/walutę i przejdź do odpowiednika URL).
  - Kliknięcie konkretnej pary kraj+język w karcie kraju (`[data-country-lang='CH:fr']`) jawnie wybiera język i przenosi na `/fr/` z zachowaniem kraju `CH` oraz wybranej waluty.
- Wywołanie `setCurrency(ccy)` zmienia wyłącznie `currency` + `explicitCurrency: true`, przelicza ceny `[data-price-gbp]` i renderuje ponownie koszyk/portal bez zmiany URL, języka i kraju.
- Wywołanie `setLocale(locale, { navigate })` przenosi użytkownika na dokładny zlokalizowany odpowiednik bieżącej podstrony (`link[rel="alternate"][hreflang]` lub `getLocalizedPageUrl()` z mapą `ROUTE_SLUGS`), zachowując `currency`, `country`, `templateLocale`, koszyk (`entiu_cart_v2`) i sesję.
- Wywołanie `setTemplateLocale(tplLocale)` zmienia język Live Demo i zamawianego pakietu (`order_items.project_locale`) niezależnie od języka sklepu (`storeLocale`).

---

## 3. Publiczne API `window.EntiuGlobal`

| Metoda / Właściwość | Opis i odpowiedzialność |
|---|---|
| `VERSION` / `API_BASE` | `"4.2.0"` oraz domyślny endpoint Workera `https://entiu-global-api.agentaiuk90.workers.dev` (nadpisywalny przez `window.__ENTIU_API_BASE__` w testach). |
| `REGIONS` / `COUNTRIES` / `SANCTIONED_COUNTRIES` / `ROUTE_SLUGS` | Słowniki 7 regionów, 65 krajów, 6 krajów sankcjonowanych (`RU, BY, IR, KP, SY, CU`) i 34 map slugów URL. |
| `getState()` | Zwraca aktualny niemutowalny zrzut stanu + metadane aktywnego kraju i języka (`dir`, `bcp47`, itp.). |
| `setCountry(iso2, opts)` | Zmiana kraju sprzedaży, weryfikacja sankcji/dostepności, opcjonalne `#erOverwritePrompt` przy konflikcie z jawnym językiem/walutą. |
| `setLocale(locale, opts)` | Zmiana języka interfejsu, dynamiczne ładowanie słownika i nawigacja na odpowiednik URL (`{ navigate: true }`). |
| `setCurrency(ccy)` | Zmiana waluty bez przeładowania strony i bez utraty koszyka, z powiadomieniem o statusie Stripe. |
| `setTemplateLocale(tplLocale)` | Niezależna zmiana języka kupowanego projektu strony (`#tplLangSelect`, `#cartTplLangSelect`, `entiu:template-locale`). |
| `formatPrice(gbp, ccy, loc)` / `formatMinorAmount(minor, ccy)` | Deterministyczne formatowanie cen wg `CURRENCIES_33` i `Intl.NumberFormat(bcp47)`. |
| `formatDate(date, loc, country)` | Formatowanie dat wg `bcp47` (`Intl.DateTimeFormat`). |
| `getAddressFormat(country)` / `getPaymentMethods(country, ccy)` / `getTaxHint(country)` | Lokalne reguły adresowe (`postalLabel`, `postalExample`, `dialCode`), metody płatności (np. `BLIK`, `iDEAL`, `Bancontact`, `EPS`, `MB WAY`, `Satispay`) i podpowiedzi VAT/GST. |
| `getStripeCurrencyInfo(ccy, country)` | Weryfikuje wsparcie waluty w Stripe, obsługę sankcji oraz reguły `zeroDecimal` vs `stripeZeroDecimal` (`HUF`/`IDR`). |
| `getLocalizedPageUrl(targetLocale)` / `getCheckoutReturnUrls()` / `localizeInternalHref(href)` | Mapowanie 34 drzew URL oraz bezpieczne URL powrotu Stripe (`https://entiu.store/<locale>/<portal_slug>/`). |
| `syncFromAccount(user)` / `pushPrefsToAccount()` | Dwukierunkowa synchronizacja `{ country_code, locale, currency }` z D1 `/api/me`. |
| `mountHeaderSelector()`, `openModal()`, `closeModal()`, `dismissGeoBanner()` | Obsługa UI selektora flagowego (desktop + mobile poza hamburgerem), modalu 7 regionów i banera geo. |

---

## 4. Przegląd najważniejszych poprawek bezpieczeństwa i niezawodności (M5 Phase 1 & 2)

Podczas testów E2E i utwardzania Tier 5 (`GAP-01..24`) zweryfikowano i wdrożono w silniku oraz powiązanych modułach:
- **Ochrona przed DOM XSS (`GAP-01`):** zastąpiono `innerHTML` przy prezentacji wpisu `#heroDomainInput` bezpiecznym `createElement("span")` + `textContent` + `replaceChildren` na stronie głównej i wszystkich 34 stronach `/<lang>/index.html`.
- **Ochrona przed Prototype Pollution (`hasKey`):** wszystkie odczyty słowników w `region-engine.js`, `lang-engine.js`, `global-matrix.js` oraz `backend/entiu-worker/src/index.js` używają `Object.prototype.hasOwnProperty` / `Object.hasOwn`.
- **Spójność walidacji koszyka i konta (`GAP-07..13, 20..24`):** ujednolicono obsługę kodu `WELCOME10`, limitu ilości `1..20`, blokad podwójnego wysłania formularza (`_checkoutInFlight`, `_authInFlight`), zamykania modali klawiszem `Escape`, propagacji błędów `PATCH /api/me`, głębokich linków `?tpl_lang=`, czyszczenia przeterminowanych (`>24h`) nieopłaconych zamówień `pending_payment` do `cancelled` oraz obsługi współbieżnych żądań w Workerze.
- **Poprawka produkcyjna wykryta w weryfikacji live (`e8c3d186`):** `js/portal.js:603` oraz `portal.html` (+ 34 zlokalizowane strony portalu) uruchamiają automatyczne `GET /api/me` na starcie wyłącznie przy obecności śladu aktywnej sesji (`hasRealApiSession()` / `hasPortalAuthHint`), eliminując nadmiarowe błędy `401 Unauthorized` w konsoli u niezalogowanych gości.
- **Poprawka `isProtectedLocale` (M5 Phase 1):** bezpośrednie wejście na `/pl/`, `/de/`, itd. chroni wybrany prefiks URL przed cichym nadpisaniem po kliknięciu karty innego kraju w modalu.

---

## 5. Weryfikacja przedwdrożeniowa i status produkcyjny

| Kontrola | Zakres | Wynik (przed publikacją GitHub Pages) |
|---|---|---|
| `node --check js/*.js` | 12 plików JS (`region-engine.js`, `lang-engine.js`, `global-matrix.js`, `cart.js`, `portal.js`, `template-i18n.js`, itd.) | **12/12 PASS** (exit `0`) |
| `cd backend/entiu-worker; npm.cmd test` | 15 zestawów testów Workera (auth, RBAC, geo, waluty, checkout, webhooki, wyścigi D1) | **71/71 PASS** (`0` fail, `0` skip) |
| `run_e2e.py --tier all --score` (lokalnie) | Tiery 1–5 (`199` testów, w tym 22 scenariusze Sekcji 21 i 20 testów Tier 5) | **199/199 PASS**, `overall_passed=True`, `min=100.00/100`, `mean=100.00/100` |
| `capture_screenshots.py --strict` (lokalnie) | 6 scen × 3 rozdzielczości (`1440×900`, `768×1024`, `375×812`) | **18/18 PNG**, `incomplete_count: 0`, `hash_check_ok: true`, `overflow_px: 0` |
| Cloudflare Worker `entiu-global-api` (LIVE) | `npx.cmd wrangler deploy` (`ZIPS_BUCKET` wykomentowany) + `/api/{health,geo,currencies}` | **DEPLOYED** Version ID `1e7c29a1-e5d1-4d37-bf4c-570f516c7978`, **200 OK** |
| GitHub Pages `https://entiu.store/` (LIVE) | Publikacja `main` i `entiu-global-4.2` (`548c25c`), zrzuty live `global_42_live/`, E2E `--base-url https://entiu.store` (+ lokalny `MockWorkerApiServer`) oraz Tier 1 live `--api-url` | **LIVE PASS**: `Pages: built`, **`18/18` PNG** (`hash_check_ok: true`, `overflow_px: 0`), **`199/199 PASS` (`min=100.00/100`, `MockWorkerApiServer`)**, Tier 1 live `--api-url`: `62 PASS / 8 SKIP / 2 oczekiwane FAIL` |
