# ENTIU GLOBAL 4.2 — Mapowanie 33 Walut, Parytet FX i Integracja ze Stripe

- **Ceny bazowe (GBP, autorytatywne po stronie serwera):** `£15.00` (`1500` pensów) za **Template ZIP** oraz `£60.00/rok` (`6000` pensów) za **Turnkey Launch**
- **Kod promocyjny pierwszego zamówienia:** `WELCOME10` (`-10%`: `£13.50` / `£54.00`, weryfikowany po stronie serwera D1 + unikalny indeks `idx_orders_first_coupon_email`)
- **Kotwica kursowa (`FX_DATE = 2026-11-28`):** `GBP = 1.0000`, `GBP -> PLN = 5.3497` (`80 zł` ZIP / `321 zł` Turnkey)
- **Maksymalne dopuszczalne odchylenie (`MAX_FX_DRIFT_PCT`):** `<= 3.0%` (zmierzone maksimum w `/api/currencies`: **`1.84%`**)
- **Endpoint produkcyjny (LIVE):** `GET https://entiu-global-api.agentaiuk90.workers.dev/api/currencies` (`HTTP 200`, `33` waluty, Worker Version ID `1e7c29a1-e5d1-4d37-bf4c-570f516c7978`)
- **Źródła w kodzie:** `js/global-matrix.js:51-85, 153-194`, `backend/entiu-worker/src/index.js:12-34, 279-299, 571-602, 1114-1290`
- **Data dokumentacji:** `2026-12-23`

---

## 1. Mechanika przeliczania i zgodność wyświetlania ze Stripe

1. **Jedno źródło prawdy przeliczeń:**
   - W sklepie (`js/global-matrix.js:convertFromGbp`) i w Workerze (`convertGbpMinorToCurrencyMinor`) obowiązuje ta sama tabela 33 kursów (`CURRENCIES_33` / `STRIPE_FX_RATES`).
   - Dla ceny bazowej `gbpWhole` (np. `15` lub `60`) wartość w pełnych jednostkach danej waluty wynosi `convertedMajor = Math.round(gbpWhole * rate)`.
2. **Kluczowe rozróżnienie `DISPLAY_ZERO_DECIMAL` vs `STRIPE_ZERO_DECIMAL` (R4 / M1):**
   - **Prezentacja w sklepie bez groszy (`DISPLAY_ZERO_DECIMAL`, 5 walut):** `JPY`, `KRW`, `VND`, `HUF`, `IDR`.
   - **Prawdziwe waluty bezdziesiętne w Stripe API (`STRIPE_ZERO_DECIMAL`, 3 waluty):** `JPY`, `KRW`, `VND` (`minorUnitMultiplier = 1`).
   - **Waluty dwumianowe w Stripe wyświetlane w całościach (`HUF`, `IDR`):** Stripe Checkout API wymaga mnożnika `* 100` (`minorUnitMultiplier = 100`). Dzięki temu:
     - `HUF`: sklep pokazuje `7 395 Ft` / `29 580 Ft`, a Stripe otrzymuje `739500` / `2958000` (`driftPercent = 0%`).
     - `IDR`: sklep pokazuje `Rp 302.250` / `Rp 1.209.000`, a Stripe otrzymuje `30225000` / `120900000` (`driftPercent = 0%`).
   - Błędne wysłanie `7395` dla `HUF` oznaczałoby pobranie `73,95 Ft` (100× za mało) — przetestowane jawnie w testach jednostkowych Workera i w `GET /api/currencies`.
3. **Brak ukrytej zmiany ceny między sklepem a Stripe:**
   - `orders.currency`, `orders.fx_rate`, `orders.subtotal_minor`, `orders.discount_minor`, `orders.total_minor` zapisywane są w D1 w walucie rozliczeniowej.
   - Metadane sesji Stripe zawierają zarówno `display_currency`, jak i `settlement_currency`.
   - Jeśli użytkownik wyśle nieobsługiwaną walutę (np. `ARS`):
     - bez flagi `allowCurrencyFallback: true` -> Worker zwraca `422` (`STRIPE_CURRENCY_UNSUPPORTED`) wraz z listą `suggestedAlternatives` (`GBP`, `EUR`, `USD`) w dokładnie przeliczonych `totalMinor`,
     - z `allowCurrencyFallback: true` -> przełącza rozliczenie na `fallbackCurrency` (`GBP`/`EUR`/`USD`), informując kupującego w `#cartCurrencyNotice`.

---

## 2. Pełna tabela 33 walut (zweryfikowana z `/api/currencies` na żywo)

| # | Waluta | Symbol / Pozycja | Kurs (`GBP=1`) | `displayZeroDecimal` | `stripeZeroDecimal` | `minorUnitMultiplier` | ZIP (`£15`) -> Minor | Turnkey (`£60`) -> Minor | Drift % |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `GBP` | `£` (`pre`) | `1.0000` | `false` | `false` | `100` | `1500` (£15) | `6000` (£60) | `0.00%` |
| 2 | `PLN` | ` zł` (`post`) | `5.3497` | `false` | `false` | `100` | `8000` (80 zł) | `32100` (321 zł) | `-0.31%` |
| 3 | `USD` | `$` (`pre`) | `1.2680` | `false` | `false` | `100` | `1900` ($19) | `7600` ($76) | `-0.11%` |
| 4 | `EUR` | `€` (`pre`) | `1.2010` | `false` | `false` | `100` | `1800` (€18) | `7200` (€72) | `-0.08%` |
| 5 | `CHF` | `CHF ` (`pre`) | `1.1210` | `false` | `false` | `100` | `1700` (CHF 17) | `6700` (CHF 67) | `+1.10%` |
| 6 | `CAD` | `C$` (`pre`) | `1.7780` | `false` | `false` | `100` | `2700` (C$27) | `10700` (C$107) | `+1.24%` |
| 7 | `AUD` | `A$` (`pre`) | `1.9480` | `false` | `false` | `100` | `2900` (A$29) | `11700` (A$117) | `-0.75%` |
| 8 | `NZD` | `NZ$` (`pre`) | `2.1420` | `false` | `false` | `100` | `3200` (NZ$32) | `12900` (NZ$129) | `-0.40%` |
| 9 | `JPY` | `¥` (`pre`) | `193.50` | **`true`** | **`true`** | **`1`** | `2903` (¥2,903) | `11610` (¥11,610) | `+0.02%` |
| 10 | `KRW` | `₩` (`pre`) | `1768.0` | **`true`** | **`true`** | **`1`** | `26520` (₩26,520) | `106080` (₩106,080) | `0.00%` |
| 11 | `CNY` | `¥` (`pre`) | `9.1850` | `false` | `false` | `100` | `13800` (¥138) | `55100` (¥551) | `+0.16%` |
| 12 | `INR` | `₹` (`pre`) | `107.20` | `false` | `false` | `100` | `160800` (₹1,608) | `643200` (₹6,432) | `0.00%` |
| 13 | `BRL` | `R$ ` (`pre`) | `7.3600` | `false` | `false` | `100` | `11000` (R$ 110) | `44200` (R$ 442) | `-0.36%` |
| 14 | `MXN` | `MX$` (`pre`) | `25.750` | `false` | `false` | `100` | `38600` (MX$386) | `154500` (MX$1,545) | `-0.06%` |
| 15 | `SEK` | ` kr` (`post`) | `13.850` | `false` | `false` | `100` | `20800` (208 kr) | `83100` (831 kr) | `+0.12%` |
| 16 | `NOK` | ` kr` (`post`) | `14.080` | `false` | `false` | `100` | `21100` (211 kr) | `84500` (845 kr) | `-0.09%` |
| 17 | `DKK` | ` kr` (`post`) | `8.9580` | `false` | `false` | `100` | `13400` (134 kr) | `53700` (537 kr) | `-0.28%` |
| 18 | `CZK` | ` Kč` (`post`) | `30.350` | `false` | `false` | `100` | `45500` (455 Kč) | `182100` (1 821 Kč) | `-0.05%` |
| 19 | `HUF` | ` Ft` (`post`) | `493.00` | **`true`** | **`false`** | **`100`** | `739500` (7 395 Ft) | `2958000` (29 580 Ft) | `0.00%` |
| 20 | `RON` | ` lei` (`post`) | `5.9780` | `false` | `false` | `100` | `9000` (90 lei) | `35900` (359 lei) | `+0.37%` |
| 21 | `TRY` | ` ₺` (`post`) | `43.950` | `false` | `false` | `100` | `65900` (659 ₺) | `263700` (2.637 ₺) | `-0.04%` |
| 22 | `AED` | ` AED` (`post`) | `4.6580` | `false` | `false` | `100` | `7000` (70 AED) | `27900` (279 AED) | `+0.19%` |
| 23 | `SAR` | ` SAR` (`post`) | `4.7560` | `false` | `false` | `100` | `7100` (71 SAR) | `28500` (285 SAR) | `-0.48%` |
| 24 | `ZAR` | `R ` (`pre`) | `22.950` | `false` | `false` | `100` | `34400` (R 344) | `137700` (R 1 377) | `-0.07%` |
| 25 | `SGD` | `S$` (`pre`) | `1.7020` | `false` | `false` | `100` | `2600` (S$26) | `10200` (S$102) | **`+1.84%`** |
| 26 | `HKD` | `HK$` (`pre`) | `9.8650` | `false` | `false` | `100` | `14800` (HK$148) | `59200` (HK$592) | `+0.02%` |
| 27 | `THB` | `฿` (`pre`) | `43.750` | `false` | `false` | `100` | `65600` (฿656) | `262500` (฿2,625) | `-0.04%` |
| 28 | `IDR` | `Rp ` (`pre`) | `20150.0` | **`true`** | **`false`** | **`100`** | `30225000` (Rp 302.250) | `120900000` (Rp 1.209.000) | `0.00%` |
| 29 | `MYR` | `RM ` (`pre`) | `5.6450` | `false` | `false` | `100` | `8500` (RM 85) | `33900` (RM 339) | `+0.38%` |
| 30 | `PHP` | `₱` (`pre`) | `74.350` | `false` | `false` | `100` | `111500` (₱1,115) | `446100` (₱4,461) | `-0.02%` |
| 31 | `VND` | ` ₫` (`post`) | `32220.0` | **`true`** | **`true`** | **`1`** | `483300` (483.300 ₫) | `1933200` (1.933.200 ₫) | `0.00%` |
| 32 | `ILS` | `₪` (`pre`) | `4.6950` | `false` | `false` | `100` | `7000` (₪70) | `28200` (₪282) | `-0.60%` |
| 33 | `UAH` | ` ₴` (`post`) | `52.650` | `false` | `false` | `100` | `79000` (790 ₴) | `315900` (3 159 ₴) | `+0.03%` |

---

## 3. Weryfikacja na produkcji (`entiu-global-api`)

Bezpośrednie odpytanie wdrożonego Workera `https://entiu-global-api.agentaiuk90.workers.dev/api/currencies` (`Version ID: 1e7c29a1-e5d1-4d37-bf4c-570f516c7978`) w dniu `2026-12-23T09:53:03Z` zwróciło:
- Status: **`200 OK`**
- Liczba walut: **`33`**
- `anchorPair`: **`{"from": "GBP", "to": "PLN", "rate": 5.3497}`**
- Maksymalne zmierzone odchylenie (`max_drift`): **`1.84%`** (`SGD`), w pełnej zgodności z progiem `<= 3.0%`
- Potwierdzone `HUF`: `displayZeroDecimal: true`, `stripeZeroDecimal: false`, `minorUnitMultiplier: 100`, `zipMinor: 739500`, `turnkeyMinor: 2958000`
- Potwierdzone `IDR`: `displayZeroDecimal: true`, `stripeZeroDecimal: false`, `minorUnitMultiplier: 100`, `zipMinor: 30225000`, `turnkeyMinor: 120900000`
- Potwierdzone `JPY`: `displayZeroDecimal: true`, `stripeZeroDecimal: true`, `minorUnitMultiplier: 1`, `zipMinor: 2903`, `turnkeyMinor: 11610`
