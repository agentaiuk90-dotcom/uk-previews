# ENTIU GLOBAL 4.2 — Raport Geolokalizacji Edge (`GET /api/geo`) i Banera Pierwszego Wejścia

- **Endpoint Edge:** `GET https://entiu-global-api.agentaiuk90.workers.dev/api/geo`
- **Wdrożona wersja Workera:** `1e7c29a1-e5d1-4d37-bf4c-570f516c7978` (`2026-12-23T09:52:41.727Z`)
- **Implementacja backendu:** `backend/entiu-worker/src/index.js:112-277, 565-568` (`resolveRequestGeo`, `COUNTRY_GEO_MAP`, `MIDDLE_EAST_COUNTRIES`, `isSanctionedJurisdiction`)
- **Implementacja frontendu:** `js/region-engine.js:1406-1554` (`dismissGeoBanner`, `renderGeoBanner`, `detectAndShowGeoBanner`; dwuwierszowy układ `.er-geo-row` + `.er-geo-text` w `992-994` i `1442, 1458`)
- **Data dokumentacji:** `2026-12-23`

---

## 1. Mechanizm geolokalizacji bez żądania GPS

Zgodnie z wymaganiami **R2** i **R7**:
- Platforma **nigdy** nie wywołuje `navigator.geolocation.getCurrentPosition` ani nie wyświetla przeglądarkowej prośby o dostęp do lokalizacji urządzenia (zweryfikowane testem `T1-F01-05`).
- Wykrywanie odbywa się w warstwie brzegowej Cloudflare Workers (`resolveRequestGeo(req)`):
  1. Priorytet ma obiekt Cloudflare `req.cf?.country` (autorytatywny kod kraju IP na brzegu sieci).
  2. Jeśli `req.cf?.country` nie występuje (np. lokalny test/proxy), sprawdzany jest nagłówek `CF-IPCountry`.
  3. Gdy oba zwracają `XX` (nieznany), `T1` (Tor — oznaczany dodatkowo polem `"tor": true`) lub niepoprawny format, bezpiecznym fallbackiem jest `GB` (`source: "fallback"`).
  4. **Blokada spoofingu na produkcji:** Cloudflare Edge nadpisuje `CF-IPCountry` prawdziwym adresem IP klienta, a `corsHeaders()` celowo nie dopuszcza nagłówka `X-Mock-CF-Country` w `Access-Control-Allow-Headers` (`index.js:420`), uniemożliwiając podszywanie się pod inne kraje z poziomu przeglądarki.
- Nagłówki odpowiedzi: **`Cache-Control: no-store`** oraz **`Vary: CF-IPCountry`**, aby brzegowe cache CDN nie mieszały odpowiedzi między krajami.

### Rzeczywista odpowiedź z produkcji (`2026-12-23T09:53:03Z`)
```json
{
  "ok": true,
  "country": "PL",
  "region": "europe",
  "continent": "EU",
  "suggestedLocale": "pl",
  "suggestedCurrency": "PLN",
  "stripeSupported": true,
  "sanctioned": false,
  "source": "cf",
  "regionCode": "06"
}
```

---

## 2. Klasyfikacja Bliskiego Wschodu i polityka sankcji

1. **Rozróżnienie 16 państw Bliskiego Wschodu (`MIDDLE_EAST_COUNTRIES`):**
   - Ponieważ Cloudflare `req.cf.continent` przypisuje państwa Bliskiego Wschodu do Azji (`AS`) lub Afryki (`AF`, np. `EG`), `resolveRequestGeo()` sprawdza zbiór `MIDDLE_EAST_COUNTRIES` (`AE, SA, IL, TR, QA, KW, BH, OM, JO, LB, IQ, YE, EG, PS, IR, SY`) **przed** fallbackiem kontynentu, zwracając poprawny region `"middle_east"`.
2. **Kontrola sankcji (`isSanctionedJurisdiction`):**
   - Blokada płatności (`sanctioned: true`, `stripeSupported: false`): `RU`, `BY`, `IR`, `KP`, `SY`, `CU` oraz terytoria Ukrainy o kodach `regionCode`: `43` / `UA-43` (Krym) i `40` / `UA-40` (Sewastopol).
   - Kontynentalna Ukraina (`UA` bez `43`/`40`) oraz użytkownicy języka rosyjskiego (`/ru/`) w krajach niesankcjonowanych (np. `DE`, `US`, `PL`) **nie są blokowani**.

---

## 3. Nieinwazyjny baner pierwszego wejścia (`#entiuGeoBanner`) i obsługa VPN

- **Wyświetlany wyłącznie na globalnej stronie głównej `/`** i tylko wtedy, gdy `bannerDismissed === false`, brak jawnie wybranego kraju/języka (`!explicitLocale && !explicitCountry`) oraz brak parametrów `?lang=`/`?currency=`.
- **Brak przymusowych przekierowań IP:** wejście na `/de/` lub `/fr/` bezpośrednio z Polski (lub przez VPN) **nigdy** nie przekierowuje użytkownika na `/pl/`.
- **Scenariusz VPN (`isVpnMismatch`, `js/region-engine.js:1452-1493`):** jeśli wykryty kraj IP (np. `DE`) sugeruje inny język niż `navigator.languages` (np. `pl`), baner prezentuje jednocześnie przycisk języka przeglądarki (`#erGeoBrowserLangBtn`) oraz przycisk języka kraju IP (`#erGeoGoBtn`), pozwalając użytkownikowi zdecydować jednym kliknięciem.
- **Trwałość odrzucenia:** kliknięcie `#erGeoStayBtn` („Zostań tutaj”) lub `#erGeoDismissBtn` („✕”) zapisuje `bannerDismissed: true` w `entiu_global_prefs_v4`, dzięki czemu baner nie pojawia się ponownie po odświeżeniu.
- **Kraj objęty sankcjami:** zamiast przycisku zakupu wyświetla się wyraźny komunikat o niedostępności rozliczeń w danym regionie (`#erGeoSanctionedBanner`).

---

## 4. Wyniki weryfikacji geolokalizacji

| Test / Kontrola | Opis | Wynik |
|---|---|---|
| Worker `global-geo-currency.test.js` | `req.cf.country`, fallback `CF-IPCountry`, `XX`/`T1`, 16 państw ME, sankcje + `UA-43/40` | **PASS** (w ramach `71/71`) |
| E2E `T1-F01-01..06`, `T1-F04-01..06`, `T2-F01-01..05` | API `/api/geo`, brak GPS, 7 regionów, baner, VPN, zapamiętanie odrzucenia | **PASS** (lokalnie w `199/199`; live `--api-url` Tier 1: `T1-F01-01/03/05/06 PASS`, `T1-F01-02/04` oczekiwane `X-Mock-CF-Country FAIL`) |
| E2E `T3-S01..S05`, `T3-S15..S16`, `T5-ADV-20` | Pierwsze wejścia PL/DE/ES/UK/US, bezpośredni `/de/`, użytkownik za VPN, geometria `#entiuGeoBanner` (`1440/768/375` + RTL) | **PASS** (lokalnie w `199/199`) |
| Live Worker `GET /api/geo` | `https://entiu-global-api.agentaiuk90.workers.dev/api/geo` | **200 OK**, `no-store`, `Vary: CF-IPCountry`, pełny JSON M1 |
| Live Storefront `https://entiu.store/` baner geo | Zrzuty `docs/screenshots/global_42_live/geo_banner_*.png`, sonda DOM Playwright (`1440×900`: `textW=686px, bannerH=124.19px`; `768×1024`: `textW=686px, bannerH=124.19px`; `375×812`: `textW=317px, bannerH=233.13px`, `0px` kolizji) + E2E `--base-url https://entiu.store` (`MockWorkerApiServer`) | **PASS (`200 OK`, `3/3` viewporty, `0px` kolizji/overflow, `199/199`)** |
