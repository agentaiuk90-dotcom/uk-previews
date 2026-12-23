# ENTIU GLOBAL 4.2 — Macierz Krajów, Regionów i Języków (`65 × 7 × 34`)

- **Źródło prawdy (kod):** `js/region-engine.js` (`REGIONS`, `COUNTRIES`, `LOCALE_TO_COUNTRY`, `ROUTE_SLUGS`), `locales/manifest.json`, `js/lang-engine.js` (`LOCALE_META`, `ALIASES`)
- **Zakres:** **7** regionów sprzedaży, **65** krajów z klasyfikacją dostępności i sankcji, **34** kanoniczne wersje językowe R5, **24** aliasy zgodności wstecznej
- **Data dokumentacji:** `2026-12-23`

---

## 1. Siedem regionów sprzedaży (R3)

Wszystkie 7 regionów posiada zlokalizowane etykiety UI w 38 plikach `locales/*.json` pod kluczami `region_<id>`:

| ID regionu | Etykieta polska (UI) | Klucz słownika | Liczba krajów w `COUNTRIES` |
|---|---|---|---|
| `europe` | Europa | `region_europe` | 26 |
| `north_america` | Ameryka Północna | `region_north_america` | 5 |
| `south_america` | Ameryka Południowa | `region_south_america` | 5 |
| `asia` | Azja | `region_asia` | 14 |
| `middle_east` | Bliski Wschód | `region_middle_east` | 7 |
| `africa` | Afryka | `region_africa` | 5 |
| `oceania` | Australia i Oceania | `region_oceania` | 3 |
| **Razem** | **7 regionów** | — | **65 krajów** |

### Podsumowanie statusów dostępności sprzedaży (65 krajów)
- **`active` (39 krajów):** pełna dostępność zakupu i płatności Stripe.
- **`active_restricted_regions` (1 kraj — `UA`):** aktywna dla kontynentalnej Ukrainy z wyłączeniem regionów objętych sankcjami (`UA-43`, `UA-40`).
- **`display_only` (5 krajów — `BR`, `JP`, `KR`, `IN`, `CN`):** pełna lokalizacja i prezentacja walut, wymagana ostrożność / brak deklarowania lokalnych bramek bez weryfikacji (np. brak Alipay/WeChat Pay dla `CN`, kwalifikacja Pix dla `BR`, RBI e-mandate dla `IN`).
- **`unverified` (14 krajów — `LU`, `CR`, `AR`, `CL`, `CO`, `PE`, `PK`, `QA`, `KW`, `NG`, `EG`, `MA`, `KE`, `FJ`):** kraj widoczny w katalogu bez bezpodstawnej deklaracji pełnego lokalnego rozliczenia podatkowego/płatniczego (domyślne rozliczenie międzynarodowe USD/EUR).
- **`blocked` (6 krajów — `RU`, `BY`, `CU`, `KP`, `IR`, `SY`):** twarda blokada checkoutu (`403 Forbidden`) na poziomie frontendu i Workera (`SANCTIONED_COUNTRIES`), przy jednoczesnym zachowaniu dostępu do języka rosyjskiego (`/ru/`) dla kupujących w krajach nieobjętych sankcjami (diaspora).

---

## 2. Pełny katalog 65 krajów (`js/region-engine.js:36-115`)

| ISO-2 | Kraj (PL/EN) | Region | Status | Języki | Waluta dom. | Waluta lok. | Wybrane metody płatności / Wskazówka podatkowa |
|---|---|---|---|---|---|---|---|
| `GB` | Wielka Brytania (`United Kingdom`) | `europe` | `active` | `en-gb` | `GBP` | `GBP` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna, Link · UK VAT (20%) |
| `PL` | Polska (`Polska`) | `europe` | `active` | `pl` | `PLN` | `PLN` | Visa, Mastercard, **BLIK**, Apple/Google/Revolut Pay, Klarna, Link · EU VAT / OSS (23% PL) |
| `DE` | Niemcy (`Deutschland`) | `europe` | `active` | `de` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google Pay, Klarna, Revolut Pay, Link · EU VAT / OSS (19% DE) |
| `FR` | Francja (`France`) | `europe` | `active` | `fr` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google Pay, Klarna, Revolut Pay, Link · EU VAT / OSS (20% FR) |
| `ES` | Hiszpania (`España`) | `europe` | `active` | `es` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google Pay, Klarna, Revolut Pay, Link · EU VAT / OSS (21% ES) |
| `NL` | Holandia (`Nederland`) | `europe` | `active` | `nl` | `EUR` | `EUR` | **iDEAL**, **Wero**, Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (21% NL) |
| `IT` | Włochy (`Italia`) | `europe` | `active` | `it` | `EUR` | `EUR` | Visa, Mastercard, **Satispay**, Apple/Google/Revolut Pay, Klarna · EU VAT (22% IT) |
| `AT` | Austria (`Österreich`) | `europe` | `active` | `de` | `EUR` | `EUR` | **EPS**, Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (20% AT) |
| `BE` | Belgia (`België / Belgique`) | `europe` | `active` | `nl`, `fr`, `de` | `EUR` | `EUR` | **Bancontact**, Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (21% BE) |
| `PT` | Portugalia (`Portugal`) | `europe` | `active` | `pt` | `EUR` | `EUR` | **MB WAY**, Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (23% PT) |
| `IE` | Irlandia (`Éire / Ireland`) | `europe` | `active` | `en-gb` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna, Link · EU VAT (23% IE) |
| `CH` | Szwajcaria (`Schweiz / Suisse / Svizzera`) | `europe` | `active` | `de`, `fr`, `it` | `CHF` | `CHF` | Visa, Mastercard, Apple/Google Pay, Klarna, Link · Swiss VAT (8.1%) |
| `SE` | Szwecja (`Sverige`) | `europe` | `active` | `sv` | `SEK` | `SEK` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (25% SE) |
| `NO` | Norwegia (`Norge`) | `europe` | `active` | `no` | `NOK` | `NOK` | Visa, Mastercard, Apple/Google Pay, Klarna · VOEC VAT (25%) |
| `DK` | Dania (`Danmark`) | `europe` | `active` | `da` | `DKK` | `DKK` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (25% DK) |
| `FI` | Finlandia (`Suomi`) | `europe` | `active` | `fi`, `sv` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (25.5% FI) |
| `CZ` | Czechy (`Česko`) | `europe` | `active` | `cs` | `CZK` | `CZK` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (21% CZ) |
| `SK` | Słowacja (`Slovensko`) | `europe` | `active` | `sk` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google/Revolut Pay · EU VAT (23% SK) |
| `RO` | Rumunia (`România`) | `europe` | `active` | `ro` | `RON` | `RON` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (19% RO) |
| `HU` | Węgry (`Magyarország`) | `europe` | `active` | `hu` | `HUF` | `HUF` | Visa, Mastercard, Apple/Google/Revolut Pay · EU VAT (27% HU) |
| `GR` | Grecja (`Ελλάδα`) | `europe` | `active` | `el` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google/Revolut Pay, Klarna · EU VAT (24% GR) |
| `UA` | Ukraina (`Україна`) | `europe` | `active_restricted_regions` | `uk` | `UAH` | `UAH` | Visa, Mastercard, Apple/Google Pay · UA VAT (wył. `UA-43`/`UA-40`) |
| `TR` | Turcja (`Türkiye`) | `europe` | `active` | `tr` | `TRY` | `TRY` | Visa, Mastercard · Digital Service VAT (20% TR) |
| `LU` | Luksemburg (`Luxembourg`) | `europe` | `unverified` | `fr`, `de` | `EUR` | `EUR` | Visa, Mastercard, Apple/Google Pay · EU VAT (17% LU) |
| `RU` | Rosja (`Россия`) | `europe` | `blocked` | `—` | `USD` | `RUB` | Zablokowany (sankcje) |
| `BY` | Białoruś (`Беларусь`) | `europe` | `blocked` | `—` | `EUR` | `BYN` | Zablokowany (sankcje) |
| `US` | Stany Zjednoczone (`United States`) | `north_america` | `active` | `en-us` | `USD` | `USD` | Visa, Mastercard, Apple/Google Pay, Klarna, Link · US State sales tax |
| `CA` | Kanada (`Canada`) | `north_america` | `active` | `en-us`, `fr-ca` | `CAD` | `CAD` | Visa, Mastercard, Apple/Google Pay, Klarna, Link · GST/HST + PST/QST (Bill 96) |
| `MX` | Meksyk (`México`) | `north_america` | `active` | `es-mx` | `MXN` | `MXN` | Visa, Mastercard, Apple/Google Pay, Link · Mexican IVA (16%) |
| `CR` | Kostaryka (`Costa Rica`) | `north_america` | `unverified` | `es` | `USD` | `CRC` | Visa, Mastercard · Digital VAT w trakcie weryfikacji |
| `CU` | Kuba (`Cuba`) | `north_america` | `blocked` | `—` | `USD` | `CUP` | Zablokowany (sankcje) |
| `BR` | Brazylia (`Brasil`) | `south_america` | `display_only` | `pt-br` | `BRL` | `BRL` | Visa, Mastercard, Pix (warunkowo) · LGPD / cross-border tax |
| `AR` | Argentyna (`Argentina`) | `south_america` | `unverified` | `es` | `USD` | `ARS` | Visa, Mastercard · rozliczenie międzynarodowe USD |
| `CL` | Chile (`Chile`) | `south_america` | `unverified` | `es` | `USD` | `CLP` | Visa, Mastercard · rozliczenie międzynarodowe USD |
| `CO` | Kolumbia (`Colombia`) | `south_america` | `unverified` | `es` | `USD` | `COP` | Visa, Mastercard · rozliczenie międzynarodowe USD |
| `PE` | Peru (`Perú`) | `south_america` | `unverified` | `es` | `USD` | `PEN` | Visa, Mastercard · rozliczenie międzynarodowe USD |
| `SG` | Singapur (`Singapore`) | `asia` | `active` | `en-gb`, `zh-cn` | `SGD` | `SGD` | Visa, Mastercard, Apple/Google Pay, Link · OVR GST (9%) |
| `HK` | Hongkong (`香港`) | `asia` | `active` | `zh-tw`, `en-gb` | `HKD` | `HKD` | Visa, Mastercard, Apple/Google Pay · brak ogólnego VAT/GST |
| `TW` | Tajwan (`台灣`) | `asia` | `active` | `zh-tw` | `HKD` | `TWD` | Visa, Mastercard, Apple/Google Pay · Cross-border VAT (rozl. HKD/USD) |
| `ID` | Indonezja (`Indonesia`) | `asia` | `active` | `id` | `IDR` | `IDR` | Visa, Mastercard · PMSE Digital VAT (11%) |
| `MY` | Malezja (`Malaysia`) | `asia` | `active` | `en-gb`, `zh-cn` | `MYR` | `MYR` | Visa, Mastercard · Digital Service Tax (8%) |
| `VN` | Wietnam (`Việt Nam`) | `asia` | `active` | `vi` | `VND` | `VND` | Visa, Mastercard, Apple/Google Pay · Foreign Contractor VAT (10%) |
| `TH` | Tajlandia (`ประเทศไทย`) | `asia` | `active` | `th` | `THB` | `THB` | Visa, Mastercard, Apple/Google Pay · Digital Service VAT (7%) |
| `PH` | Filipiny (`Pilipinas`) | `asia` | `active` | `en-gb` | `PHP` | `PHP` | Visa, Mastercard, Apple/Google Pay · Digital Services VAT (12%) |
| `JP` | Japonia (`日本`) | `asia` | `display_only` | `ja` | `JPY` | `JPY` | Visa, Mastercard, Apple/Google Pay · JCT / Tokushoho |
| `KR` | Korea Płd. (`대한민국`) | `asia` | `display_only` | `ko` | `KRW` | `KRW` | Visa, Mastercard · Korean Digital VAT (10%) |
| `IN` | Indie (`भारत`) | `asia` | `display_only` | `hi`, `en-gb` | `INR` | `INR` | Visa, Mastercard (RBI e-mandate) · OIDAR GST (18%) |
| `CN` | Chiny (`中国`) | `asia` | `display_only` | `zh-cn` | `CNY` | `CNY` | Visa, Mastercard (brak Alipay/WeChat) · Display / Discovery |
| `PK` | Pakistan (`پاکستان`) | `asia` | `unverified` | `en-gb` | `USD` | `PKR` | Visa, Mastercard · rozliczenie USD |
| `KP` | Korea Płn. (`조선민주주의인민공화국`) | `asia` | `blocked` | `—` | `USD` | `KPW` | Zablokowany (sankcje) |
| `AE` | ZEA (`الإمارات العربية المتحدة`) | `middle_east` | `active` | `ar`, `en-gb` | `AED` | `AED` | Visa, Mastercard, Apple/Google Pay, Link · UAE VAT (5%) |
| `SA` | Arabia Saudyjska (`المملكة العربية السعودية`) | `middle_east` | `active` | `ar` | `SAR` | `SAR` | Visa, Mastercard, Apple/Google Pay · KSA VAT (15%) |
| `IL` | Izrael (`ישראל`) | `middle_east` | `active` | `he` | `ILS` | `ILS` | Visa, Mastercard, Apple/Google Pay · przegląd lokalnego VAT |
| `QA` | Katar (`قطر`) | `middle_east` | `unverified` | `ar`, `en-gb` | `USD` | `QAR` | Visa, Mastercard · rozliczenie USD |
| `KW` | Kuwejt (`الكويت`) | `middle_east` | `unverified` | `ar`, `en-gb` | `USD` | `KWD` | Visa, Mastercard · rozliczenie USD |
| `IR` | Iran (`ایران`) | `middle_east` | `blocked` | `—` | `USD` | `IRR` | Zablokowany (sankcje) |
| `SY` | Syria (`سوريا`) | `middle_east` | `blocked` | `—` | `USD` | `SYP` | Zablokowany (sankcje) |
| `ZA` | RPA (`South Africa`) | `africa` | `active` | `en-gb` | `ZAR` | `ZAR` | Visa, Mastercard, Apple/Google Pay · SA Digital VAT (15%) |
| `NG` | Nigeria (`Nigeria`) | `africa` | `unverified` | `en-gb` | `USD` | `NGN` | Visa, Mastercard · rozliczenie USD |
| `EG` | Egipt (`مصر`) | `africa` | `unverified` | `ar` | `USD` | `EGP` | Visa, Mastercard · rozliczenie USD |
| `MA` | Maroko (`المغرب`) | `africa` | `unverified` | `ar`, `fr` | `EUR` | `MAD` | Visa, Mastercard · rozliczenie EUR/USD |
| `KE` | Kenia (`Kenya`) | `africa` | `unverified` | `en-gb` | `USD` | `KES` | Visa, Mastercard · rozliczenie USD |
| `AU` | Australia (`Australia`) | `oceania` | `active` | `en-gb` | `AUD` | `AUD` | Visa, Mastercard, Apple/Google Pay, Klarna, Link · Australian GST (10%) |
| `NZ` | Nowa Zelandia (`New Zealand`) | `oceania` | `active` | `en-gb` | `NZD` | `NZD` | Visa, Mastercard, Apple/Google Pay, Klarna, Link · NZ GST (15%) |
| `FJ` | Fidżi (`Fiji`) | `oceania` | `unverified` | `en-gb` | `USD` | `FJD` | Visa, Mastercard · rozliczenie USD |

*(Uwaga geo-API: po stronie Edge `backend/entiu-worker/src/index.js:126-217` `COUNTRY_GEO_MAP` obsługuje dodatkowo mniejsze terytoria/państwa powiązane — np. `LI -> de/CHF`, `MC -> fr/EUR`, `SM/VA -> it/EUR`, `CY -> el/EUR`, `MD -> ro/USD`, `DZ/TN -> ar/USD`, `UY/EC/VE/BO/PY -> es/USD`, `BH/OM/JO/LB/IQ/YE/PS -> ar/USD`, `MO -> zh-tw/HKD`.)*

---

## 3. Macierz 34 kanonicznych języków (`locales/manifest.json` & `js/lang-engine.js`)

Wszystkie **34** języki posiadają:
- kompletny plik słownika UI `locales/<code>.json` (**401** kluczy = `_meta` + `400` kluczy interfejsu, `0` brakujących),
- pełną paczkę tłumaczeń szablonów `locales/templates/<code>.json` (**10 688** stringów: `0..3924` indeksy strony głównej/katalogu + `3925..10687` podstrony dla 60 szablonów × 6 stron = 360 stron),
- dedykowane statyczne drzewo sklepu `/<code>/` (**71** plików HTML na język = **2 414** stron łącznie).

| # | Kod R5 | BCP-47 | Nazwa natywna | Kierunek | Waluta dom. | `stripeLocale` | Skrypt / Czcionka Google |
|---|---|---|---|---|---|---|---|
| 1 | `pl` | `pl-PL` | Polski | `ltr` | `PLN` | `pl` | Latin |
| 2 | `de` | `de-DE` | Deutsch | `ltr` | `EUR` | `de` | Latin |
| 3 | `en-gb` | `en-GB` | English (United Kingdom) | `ltr` | `GBP` | `en-GB` | Latin |
| 4 | `en-us` | `en-US` | English (United States) | `ltr` | `USD` | `en` | Latin |
| 5 | `fr` | `fr-FR` | Français (France) | `ltr` | `EUR` | `fr` | Latin |
| 6 | `fr-ca` | `fr-CA` | Français (Canada) | `ltr` | `CAD` | `fr-CA` | Latin |
| 7 | `es` | `es-ES` | Español (España) | `ltr` | `EUR` | `es` | Latin |
| 8 | `es-mx` | `es-MX` | Español (México) | `ltr` | `MXN` | `es-419` | Latin |
| 9 | `it` | `it-IT` | Italiano | `ltr` | `EUR` | `it` | Latin |
| 10 | `pt` | `pt-PT` | Português (Portugal) | `ltr` | `EUR` | `pt` | Latin |
| 11 | `pt-br` | `pt-BR` | Português (Brasil) | `ltr` | `BRL` | `pt-BR` | Latin |
| 12 | `nl` | `nl-NL` | Nederlands | `ltr` | `EUR` | `nl` | Latin |
| 13 | `cs` | `cs-CZ` | Čeština | `ltr` | `CZK` | `cs` | Latin |
| 14 | `sk` | `sk-SK` | Slovenčina | `ltr` | `EUR` | `sk` | Latin |
| 15 | `ro` | `ro-RO` | Română | `ltr` | `RON` | `ro` | Latin |
| 16 | `hu` | `hu-HU` | Magyar | `ltr` | `HUF` | `hu` | Latin |
| 17 | `sv` | `sv-SE` | Svenska | `ltr` | `SEK` | `sv` | Latin |
| 18 | `no` | `nb-NO` | Norsk | `ltr` | `NOK` | `nb` | Latin |
| 19 | `da` | `da-DK` | Dansk | `ltr` | `DKK` | `da` | Latin |
| 20 | `fi` | `fi-FI` | Suomi | `ltr` | `EUR` | `fi` | Latin |
| 21 | `el` | `el-GR` | Ελληνικά | `ltr` | `EUR` | `el` | Greek (`Noto Sans`) |
| 22 | `tr` | `tr-TR` | Türkçe | `ltr` | `TRY` | `tr` | Latin |
| 23 | `uk` | `uk-UA` | Українська | `ltr` | `UAH` | `auto` | Cyrillic (`Noto Sans`) |
| 24 | `ru` | `ru-RU` | Русский | `ltr` | `USD` | `ru` | Cyrillic (`Noto Sans`) |
| 25 | `ar` | `ar-AE` | العربية | **`rtl`** | `AED` | `auto` | Arabic (`Noto Sans Arabic`) + `css/rtl.css` |
| 26 | `he` | `he-IL` | עברית | **`rtl`** | `ILS` | `auto` | Hebrew (`Noto Sans Hebrew`) + `css/rtl.css` |
| 27 | `hi` | `hi-IN` | हिन्दी | `ltr` | `INR` | `auto` | Devanagari (`Noto Sans Devanagari`) |
| 28 | `zh-cn` | `zh-CN` | 中文简体 | `ltr` | `CNY` | `zh` | CJK-SC (`Noto Sans SC`) |
| 29 | `zh-tw` | `zh-TW` | 中文繁體 | `ltr` | `HKD` | `zh-TW` | CJK-TC (`Noto Sans TC`) |
| 30 | `ja` | `ja-JP` | 日本語 | `ltr` | `JPY` | `ja` | Japanese (`Noto Sans JP`) |
| 31 | `ko` | `ko-KR` | 한국어 | `ltr` | `KRW` | `ko` | Korean (`Noto Sans KR`) |
| 32 | `id` | `id-ID` | Bahasa Indonesia | `ltr` | `IDR` | `id` | Latin |
| 33 | `vi` | `vi-VN` | Tiếng Việt | `ltr` | `VND` | `vi` | Latin |
| 34 | `th` | `th-TH` | ไทย | `ltr` | `THB` | `th` | Thai (`Noto Sans Thai`) |

---

## 4. Mapa 24 aliasów zgodności wstecznej (`locales/manifest.json:20-45`)

| Alias wejściowy | Kod kanoniczny R5 | Zastosowanie |
|---|---|---|
| `fr-fr` | `fr` | Migracja starego drzewa `/fr-fr/` i `?lang=fr-fr` |
| `es-es` | `es` | Migracja starego drzewa `/es-es/` i `?lang=es-es` |
| `pt-pt` | `pt` | Migracja starego drzewa `/pt-pt/` i `?lang=pt-pt` |
| `nb`, `nb-no`, `nn`, `nn-no` | `no` | Migracja `/nb/` oraz kodów Bokmål/Nynorsk z `navigator.languages` |
| `en`, `en-au`, `en-nz`, `en-ie`, `en-sg`, `en-za` | `en-gb` | Odmiany Commonwealth -> English (UK) |
| `en-ca` | `en-us` | Angielski kanadyjski -> English (US) |
| `zh`, `zh-hans`, `zh-sg` | `zh-cn` | Chiński uproszczony |
| `zh-hant`, `zh-hk` | `zh-tw` | Chiński tradycyjny |
| `jp` -> `ja`, `ua` -> `uk`, `iw` -> `he`, `gr` -> `el`, `kr` -> `ko` | `ja`, `uk`, `he`, `el`, `ko` | Historyczne lub potoczne kody ISO/Google |
