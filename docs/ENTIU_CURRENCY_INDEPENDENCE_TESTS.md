# ENTIU GLOBAL 4.2 — Raport Testów Niezależności Walutowej i Logiki Płatności (`33` Waluty)

- **Zakres:** Niezależność wyboru waluty od języka/kraju/URL, zachowanie koszyka przy zmianie waluty, zgodność cen sklep <-> Stripe (`<= 3.0%` dryfu), obsługa `HUF`/`IDR` vs `JPY`/`KRW`/`VND`, walidacja kuponu `WELCOME10`, kontrola ilości `1..20` oraz blokada wyścigów w D1
- **Źródła testów:** `backend/entiu-worker/tests/*.test.js` (`71/71 PASS`), `tests/e2e_global_42/` (`199/199 PASS`)
- **Data dokumentacji:** `2026-12-23`

---

## 1. Testy jednostkowe i współbieżnościowe Workera (`71 / 71 PASS`, 15 zestawów)

Wykonane w `backend/entiu-worker` (`npm.cmd test`, czas `1 436 ms`):

| Zestaw / Obszar testowy | Liczba testów | Zweryfikowane zachowanie | Wynik |
|---|---|---|---|
| `global-geo-currency.test.js` | 15 | `GET /api/currencies` (33 waluty, `GBP->PLN = 5.3497`, max drift `<= 3%`), `HUF`/`IDR` `* 100` vs `JPY`/`KRW`/`VND` `* 1`, `422 STRIPE_CURRENCY_UNSUPPORTED` i `allowCurrencyFallback`, obsługa `currency_not_supported` ze Stripe, zachowanie tożsamości rabatu w walutach obcych, `returnPaths` anti-open-redirect, sankcje | **15/15 PASS** |
| `checkout-pricing.test.js` | 6 | Autorytatywne ceny `1500`/`6000` pensów, rabat `WELCOME10` `-10%`, blokada manipulacji ceną z klienta | **6/6 PASS** |
| `adversarial-security.test.js` | 17 | Atomowy limit pobrań `download_tokens`, atomowe tokeny resetu hasła, atomowe `stripe_events ON CONFLICT`, wyścig `WELCOME10` pod blokadą `withCouponLocks`, ścisła walidacja całkowitych `qty 1..20`, `GAP-23` anulowanie porzuconych `>24h` zamówień `pending_payment` kompatybilne ze schematem D1 `entiu-db`, wyścig rejestracji `409` | **17/17 PASS** |
| Pozostałe 5 plików testowych (`auth-*`, `rbac`, `webhook-*`) | 33 | PBKDF2-SHA256, izolacja dwóch kont, 11 ról RBAC, podpis HMAC-SHA256 webhooków Stripe (granice ±300 s, rotacja sekretów) i idempotentność | **33/33 PASS** |
| **Razem Worker** | **71** | **Wszystkie 15 zestawów** | **71 / 71 PASS** |

---

## 2. Testy E2E niezależności walutowej (`A03 = 100.00/100`, `A10 = 100.00/100`)

| ID testu | Scenariusz / Własność | Wynik |
|---|---|---|
| `T1-F03-01..07` | Niezależność 4 osi w `EntiuGlobal`: zmiana waluty nie zmienia `locale`, `country` ani `window.location.pathname`; zachowuje koszyk | **PASS** |
| `T1-F06-01..07` | Przeliczenie sumy koszyka, kodu `WELCOME10`, opisu `cartCurrencyNotice` i przygotowanie payloadu checkoutu | **PASS** |
| `T2-F02-01..07` | Warunki brzegowe Stripe: ochrona `returnPaths`, `HUF`/`IDR` minor units, `422` dla `ARS`, odrzucenie niepoprawnej ilości `qty` (`400`) | **PASS** |
| `T3-S11` | Zmiana waluty podczas zakupów (np. `PLN -> EUR` na `/pl/` z produktami w koszyku): przeliczenie cen w miejscu, zachowanie `/pl/` i koszyka | **PASS** |
| `T3-S07..S09` | Mieszane kombinacje niezależne (`DE + PLN`, `PL + USD`, `ES + GBP`) od koszyka po checkout | **PASS** |
| `T4-M01` | Macierz **`1 122` kombinacji (`34 języki × 33 waluty`)** | **PASS** |
| `T5-ADV-06`, `08`, `14`, `15`, `18` | Podwójne kliknięcie checkoutu (`_checkoutInFlight`), spójność `WELCOME10` między `cart.js` i `portal.js`, atomowe wyścigi kuponu/webhooków, spójność limitu `MAX_ITEM_QTY = 20` w `cart.js` i Workerze | **PASS** |

---

## 3. Weryfikacja bazy D1 i API produkcyjnego (LIVE)

1. **Zdalna baza D1 `entiu-db` (2026-12-23):**
   - Weryfikacja duplikatów `(coupon_code, customer_email)` dla aktywnych/oczekujących zamówień zwróciła **`0` wierszy** (w bazie istniały wyłącznie 3 stare zamówienia `cancelled`).
   - Utworzono i zweryfikowano w `sqlite_master` unikalny indeks częściowy **`idx_orders_first_coupon_email`** na `orders(coupon_code, customer_email) WHERE coupon_code IS NOT NULL AND payment_status IN ('pending_payment','payment_confirmed','paid')`.
2. **Produkcyjny Worker `entiu-global-api` (`1e7c29a1-e5d1-4d37-bf4c-570f516c7978`):**
   - `GET /api/currencies` -> **`200 OK`**, `33` waluty, `GBP->PLN = 5.3497`, max drift **`1.84%`** (`<= 3.0%`), poprawne `minorUnitMultiplier: 100` dla `HUF`/`IDR` i `1` dla `JPY`/`KRW`/`VND`.
3. **Produkcja `https://entiu.store/` (`2026-12-23`, commit `548c25c`):** zweryfikowano w przebiegu `run_e2e.py --tier all --score --base-url https://entiu.store` (z domyślnym lokalnym `MockWorkerApiServer`, bez mutacji produkcyjnego D1/Stripe: **`199 / 199 PASS`**, `A03 = 100.00/100`, `A10 = 100.00/100`), w przebiegu Tier 1 `--api-url https://entiu-global-api.agentaiuk90.workers.dev` (`62 PASS / 8 SKIP / 2 oczekiwane FAIL`) oraz w zrzutach `global_42_live/localized_{pl,ar_rtl}_cart_*.png` (`80 zł` / `321 zł`, `70 AED` / `279 AED`).
