# ENTIU GLOBAL 4.2 — Mapa Migracji i Przekierowań Historycznych URL (`_redirects` & JS Migration)

- **Źródła w kodzie:** `_redirects` (61 linii), `marketplace.html:49-63`, `portal.html:10-24`, `fr-fr/index.html`, `es-es/index.html`, `pt-pt/index.html`, `nb/index.html`, `catalogue.html`, `preview.html`, `404.html`, `500.html`
- **Zasada R6:** Migracja starych adresów bez pętli przekierowań, bez utraty parametrów produktów/koszyka, bez przymusowych przekierowań IP oraz **z pełną ochroną prywatnych endpointów API, tokenów bezpieczeństwa i callbacków Stripe**.
- **Data dokumentacji:** `2026-12-23`
- **Status wdrożenia `https://entiu.store/`:** **LIVE (`status: built`, `548c25c`)** — zweryfikowano na żywo (`2026-12-23`)

---

## 1. Zestawienie reguł migracji i przekierowań

| Stary wzorzec URL | Cel kanoniczny | Mechanizm | Zachowanie parametrów / uwag |
|---|---|---|---|
| `/fr-fr`, `/fr-fr/`, `/fr-fr/*` | `/fr/`, `/fr/:splat` | `_redirects` (`301`) + statyczny stub `fr-fr/index.html` (`meta refresh` + `canonical` + `location.replace` na GitHub Pages) | Pełne przekierowanie do kanonicznego drzewa francuskiego |
| `/es-es`, `/es-es/`, `/es-es/*` | `/es/`, `/es/:splat` | `_redirects` (`301`) + statyczny stub `es-es/index.html` | Pełne przekierowanie do kanonicznego drzewa hiszpańskiego |
| `/pt-pt`, `/pt-pt/`, `/pt-pt/*` | `/pt/`, `/pt/:splat` | `_redirects` (`301`) + statyczny stub `pt-pt/index.html` | Pełne przekierowanie do kanonicznego drzewa portugalskiego |
| `/nb`, `/nb/`, `/nb/*` | `/no/`, `/no/:splat` | `_redirects` (`301`) + statyczny stub `nb/index.html` | Migracja historycznego kodu Bokmål na kanoniczny `/no/` |
| `/<34-lang>/index.html` (np. `/pl/index.html`, `/de/index.html`) | `/<lang>/` | `_redirects` (`301`, 34 jawne reguły) + self-canonical `/<lang>/` | Ujednolicenie kanonicznych adresów katalogowych |
| `/catalogue.html`, `/preview.html` | `/marketplace.html` lub `/<lang>/<catalogue-slug>/` | `_redirects` (`301`) + statyczne stuby `catalogue.html` / `preview.html` z obsługą `?lang=` | Jeśli obecne `?lang=<kod>`, migruje wprost do zlokalizowanego katalogu; w przeciwnym razie do `/marketplace.html` |
| `/marketplace.html?lang=<loc>` (np. `?lang=pl`, `?lang=de`, `?lang=fr-fr`) | `/<loc>/<catalogue-slug>/` | Wczesny skrypt migracyjny (`ENTIU-LEGACY-LANG-MIGRATION`, `marketplace.html:49-63`) | Usuwa `lang`, **zachowuje** `?q=`, `?industry=`, `?currency=`, `?tpl_lang=` oraz hash; omija, gdy wykryje chronione parametry |
| `/portal.html?lang=<loc>` (bez callbacków Stripe/auth) | `/<loc>/<portal-slug>/` | Wczesny skrypt migracyjny (`ENTIU-LEGACY-LANG-MIGRATION`, `portal.html:10-24`) | **Pomija przekierowanie**, gdy obecny którykolwiek chroniony klucz: `order`, `status`, `checkout`, `token`, `verify`, `reset`, `session_id` |

*(Uwaga dot. hostingu statycznego GitHub Pages: GitHub Pages nie przetwarza pliku `_redirects` jak Cloudflare Pages/Netlify. Z tego powodu dla zachowania realnego działania na `https://entiu.store/` wdrożono podwójny mechanizm: reguły `301` w `_redirects` dla brzegowych serwerów Pages/Netlify ORAZ realne statyczne pliki stubowe `fr-fr/index.html`, `es-es/index.html`, `pt-pt/index.html`, `nb/index.html`, `catalogue.html`, `preview.html` z `<meta name="robots" content="noindex, follow">`, `<link rel="canonical">` oraz `window.location.replace(...)`, plus wczesny skrypt w `marketplace.html` i `portal.html`.)*

---

## 2. Wykaz chronionych endpointów i stron błędów (ZERO przekierowań)

Następujące adresy są jawnie chronione i **NIGDY** nie podlegają przekierowaniom regionalnym ani językowym:

1. **Wszystkie endpointy Cloudflare Worker API (`/api/*`):**
   - `GET /api/health`, `GET /api/geo`, `GET /api/currencies`
   - `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `POST /api/auth/request-reset`, `POST /api/auth/reset-password`, `POST /api/auth/verify-email`
   - `GET /api/me`, `PATCH /api/me`, `GET /api/sessions`, `DELETE /api/sessions/:id`
   - `POST /api/checkout`, `POST /api/webhooks/stripe`
   - `GET /api/downloads/:token`, `POST /api/tickets`
   - `GET /api/gdpr/export`, `POST /api/gdpr/delete-request`
   - `GET /api/admin/overview`, `GET /api/admin/orders`, `GET /api/admin/users`, `GET /api/admin/tickets`, `GET|PUT /api/admin/translations/:locale`
2. **Callbacki Stripe Checkout i tokeny bezpieczeństwa na `/portal.html`:**
   - Wszelkie wejścia z parametrami `?order=...`, `?status=paid`, `?checkout=...`, `?session_id=...`, `?token=...`, `?verify=...`, `?reset=...` pozostają dokładnie pod adresem docelowym bez nadpisywania przez skrypt migracyjny.
   - Zlokalizowane powroty Stripe z `getCheckoutReturnUrls()` kierują bezpośrednio na `https://entiu.store/<lang>/<portal-slug>/?order=...&status=paid&currency=...&lang=...` z walidacją `validateEntiuReturnUrl()` po stronie Workera (ochrona przed open-redirect `400`).
3. **Weryfikacja Google Search Console:**
   - `/googledf19aedd5e739935.html` pozostaje nietknięty (`200 OK`).
4. **Strony błędów `404.html` i `500.html` (`GAP-05`):**
   - Zaktualizowane w M5 Phase 2 do ścieżek bezwzględnych względem korzenia (`/css/entiu-tw.min.css`, `/js/region-engine.js`, `/index.html`, `/marketplace.html`), dzięki czemu błędy pod zagnieżdżonymi ścieżkami (np. `/pl/nieistniejaca-strona`) ładują style, selektor i nawigację bez błędów zasobów 404.

---

## 3. Weryfikacja migracji (lokalnie i na produkcji)

- **Testy lokalne (`T1-F11-04..07`, `T2-F11-*`, `T5-ADV-01..02`):** zweryfikowano brak pętli przekierowań, zachowanie parametrów `?q=&currency=&tpl_lang=`, ochronę `portal.html?order=...&status=paid` i brak subresource 404 na zagnieżdżonym `404.html` — **100% PASS**.
- **Weryfikacja produkcyjna `https://entiu.store/` (`2026-12-23`):**
  - Wszystkie **`6 / 6`** historycznych stubów (`/fr-fr/ -> /fr/`, `/es-es/ -> /es/`, `/pt-pt/ -> /pt/`, `/nb/ -> /no/`, `/catalogue.html -> /marketplace.html`, `/preview.html -> /marketplace.html`) zwróciły `200 OK` z docelowymi linkami kanonicznymi i migracją JS.
  - Żądanie zagnieżdżonego nieistniejącego adresu `https://entiu.store/pl/nonexistent-live-probe-check-42` zwróciło `404` z poprawnymi root-relative zasobami `/css/entiu-tw.min.css`, `/js/region-engine.js`, `href="/"` i `href="/marketplace.html"`.
  - Testy E2E migracji na żywo (`run_e2e.py --tier all --score --base-url https://entiu.store` z lokalnym `MockWorkerApiServer` bez `--api-url`, plus bezpośrednie testy HTTP/HTML przeciwko produkcji): **`100% PASS` (`199/199`)** — bez pętli przekierowań i z pełną ochroną `/api/*` oraz parametrów Stripe/auth na `portal.html`.
