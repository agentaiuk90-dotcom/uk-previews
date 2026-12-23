# ENTIU GLOBAL 4.2 — Architektura Regionalnych Adresów URL (`34` Wersje Statyczne)

- **Generator statyczny:** `tools/build_localized_storefront.py` (3 132 linie) + `tools/storefront_i18n_data.json`
- **Arkusz stylów:** prekompilowany `css/entiu-tw.min.css` (**34 596 bajtów**, brak Tailwind Play CDN w runtime)
- **Zasób szablonów:** 60 szablonów V4 × 6 stron = 360 stron (`locales/templates/*.json` × `10 688` stringów; `counts_as_new_layout: false`) + **347** lokalnych paczek ZIP (`dist/zips/`: 60 domyślnych + 287 zlokalizowanych w 33 katalogach językowych)
- **Skumulowana liczba zlokalizowanych stron sklepu:** **2 414** plików HTML (`34` języki × `71` stron w każdym drzewie)
- **Data dokumentacji:** `2026-12-23`
- **Status wdrożenia `https://entiu.store/`:** **LIVE (`status: built`, `548c25c`)** — wszystkie 34 drzewa regionalne i sitemapy zweryfikowane na żywo (`2026-12-23`)

---

## 1. Struktura jednego drzewa regionalnego (`/<lang>/` — `71` plików HTML)

Każdy z 34 kanonicznych prefiksów R5 posiada kompletny zestaw statycznie wyrenderowanych i przetłumaczonych stron HTML z naturalnymi lokalnymi slugami:

| Typ strony | Liczba plików / język | Ścieżka dla `pl` (przykład) | Ścieżka dla `de` (przykład) | Indeksowanie (`robots`) |
|---|---|---|---|---|
| Strona główna regionu | `1` | `/pl/index.html` (`/pl/`) | `/de/index.html` (`/de/`) | `index, follow` |
| Katalog szablonów (60) + Cennik + Branże | `1` | `/pl/katalog/` | `/de/katalog/` | `index, follow` |
| Strony produktowe (`ENTIU-<CAT>-<NNN>`) | `60` | `/pl/produkty/ENTIU-AUTO-001.html` | `/de/produkte/ENTIU-AUTO-001.html` | `index, follow` |
| Portal klienta / Logowanie / Zamówienia / Pobieranie | `1` | `/pl/konto/` | `/de/kundenportal/` | **`noindex, nofollow`** |
| Indeks bloga i poradników inżynierskich | `1` | `/pl/blog/` | `/de/blog/` | `index, follow` |
| Artykuły eksperckie (5 poradników) | `5` | `/pl/blog/<slug>.html` | `/de/blog/<slug>.html` | `index, follow` |
| O nas | `1` | `/pl/o-nas/` | `/de/ueber-uns/` | `index, follow` |
| Centrum pomocy | `1` | `/pl/pomoc/` | `/de/hilfe/` | `index, follow` |
| **Razem w 1 języku** | **`71` plików HTML** | (**`70`** w `sitemap-<lang>.xml`) | (**`70`** w `sitemap-<lang>.xml`) | `70` indeksowalne |
| **Razem dla 34 języków** | **`2 414` plików HTML** | (`34 × 71`) | (`34 × 70 = 2 380` w mapach) | — |

Ponadto:
- Wszystkie 60 stron produktowych zachowują niezmienione identyfikatory `ENTIU-*` oraz obsługują niezależny wybór `templateLocale` (Live Demo + `tpl_lang` + koszyk).
- Linki prawne wskazują istniejące 18 szkiców `legal/*.html` z zachowaniem odznak `DRAFT — PENDING OWNER LEGAL REVIEW` i `noindex, follow` (bez fabrykowania danych sprzedawcy).
- Każda zlokalizowana strona ładuje centralny `js/region-engine.js`, zintegrowany `js/cart.js` i `js/portal.js`, co eliminuje problem powrotu do języka angielskiego przy kliknięciu dowolnego linku nawigacyjnego (`a[data-preserve-lang]` + `localizeInternalHref`).

---

## 2. Pełna tabela slugów `ROUTE_SLUGS` dla 34 języków (`js/region-engine.js:129-164`)

| # | Prefiks | `catalogue` | `products` | `portal` (`noindex`) | `blog` | `about` | `help` |
|---|---|---|---|---|---|---|---|
| 1 | `/pl/` | `katalog` | `produkty` | `konto` | `blog` | `o-nas` | `pomoc` |
| 2 | `/de/` | `katalog` | `produkte` | `kundenportal` | `blog` | `ueber-uns` | `hilfe` |
| 3 | `/en-gb/` | `catalogue` | `products` | `portal` | `blog` | `about` | `help` |
| 4 | `/en-us/` | `catalogue` | `products` | `portal` | `blog` | `about` | `help` |
| 5 | `/fr/` | `catalogue` | `produits` | `portail` | `blog` | `a-propos` | `aide` |
| 6 | `/fr-ca/` | `catalogue` | `produits` | `portail` | `blog` | `a-propos` | `aide` |
| 7 | `/es/` | `catalogo` | `productos` | `portal` | `blog` | `nosotros` | `ayuda` |
| 8 | `/es-mx/` | `catalogo` | `productos` | `portal` | `blog` | `nosotros` | `ayuda` |
| 9 | `/it/` | `catalogo` | `prodotti` | `portale` | `blog` | `chi-siamo` | `assistenza` |
| 10 | `/pt/` | `catalogo` | `produtos` | `portal` | `blog` | `sobre` | `ajuda` |
| 11 | `/pt-br/` | `catalogo` | `produtos` | `portal` | `blog` | `sobre` | `ajuda` |
| 12 | `/nl/` | `catalogus` | `producten` | `portaal` | `blog` | `over-ons` | `hulp` |
| 13 | `/cs/` | `katalog` | `produkty` | `portal` | `blog` | `o-nas` | `napoveda` |
| 14 | `/sk/` | `katalog` | `produkty` | `portal` | `blog` | `o-nas` | `pomoc` |
| 15 | `/ro/` | `catalog` | `produse` | `portal` | `blog` | `despre-noi` | `ajutor` |
| 16 | `/hu/` | `katalogus` | `termekek` | `ugyfelkapu` | `blog` | `rolunk` | `sugo` |
| 17 | `/sv/` | `katalog` | `produkter` | `portal` | `blog` | `om-oss` | `hjalp` |
| 18 | `/no/` | `katalog` | `produkter` | `portal` | `blog` | `om-oss` | `hjelp` |
| 19 | `/da/` | `katalog` | `produkter` | `portal` | `blog` | `om-os` | `hjaelp` |
| 20 | `/fi/` | `luettelo` | `tuotteet` | `portaali` | `blogi` | `meista` | `ohje` |
| 21 | `/el/` | `katalogos` | `proionta` | `pyli` | `blog` | `schetika` | `voitheia` |
| 22 | `/tr/` | `katalog` | `urunler` | `portal` | `blog` | `hakkimizda` | `yardim` |
| 23 | `/uk/` | `kataloh` | `produkty` | `portal` | `blog` | `pro-nas` | `dopomoha` |
| 24 | `/ru/` | `katalog` | `produkty` | `portal` | `blog` | `o-nas` | `pomoshch` |
| 25 | `/ar/` | `katalog` | `muntajat` | `bawaba` | `mudawwana` | `man-nahnu` | `musaada` |
| 26 | `/he/` | `katalog` | `mutzarim` | `portal` | `blog` | `odot` | `ezra` |
| 27 | `/hi/` | `katalog` | `utpad` | `portal` | `blog` | `hamare-bare-mein` | `sahayata` |
| 28 | `/zh-cn/` | `mulu` | `chanpin` | `menhu` | `boke` | `guanyu` | `bangzhu` |
| 29 | `/zh-tw/` | `mulu` | `chanpin` | `menhu` | `buluoge` | `guanyu` | `bangzhu` |
| 30 | `/ja/` | `katarogu` | `seihin` | `potaru` | `burogu` | `kaisha` | `herupu` |
| 31 | `/ko/` | `katalrogeu` | `jepum` | `poteol` | `beullogeu` | `sogae` | `doum` |
| 32 | `/id/` | `katalog` | `produk` | `portal` | `blog` | `tentang` | `bantuan` |
| 33 | `/vi/` | `danh-muc` | `san-pham` | `cong-khach-hang` | `blog` | `gioi-thieu` | `tro-giup` |
| 34 | `/th/` | `katalok` | `sinkha` | `photan` | `blok` | `kiao-kap-rao` | `chuai-luea` |

---

## 3. Weryfikacja architektury URL (lokalnie i na produkcji)

- **Lokalne testy E2E (`T4-M02`, `T1-F05-*`, `T2-F05-*`):** wszystkie `34` główne wejścia oraz podstrony przeszły bez błędów HTTP 404/500, z poprawnym wykrywaniem lokalnych ścieżek (`getLocalizedPageUrl`) i brakiem wycieków angielskiej nawigacji (`0` niepowodzeń w `A05: 53/53`, `A09: 84/84`).
- **Weryfikacja produkcyjna `https://entiu.store/` (`2026-12-23`):**
  - Bezpośrednia sonda HTTP: `/` oraz **`34 / 34`** katalogi regionalne (`/pl/` .. `/th/`) zwróciły **`HTTP 200 OK`**, obecny `js/region-engine.js`, poprawny `canonical`, `35` tagów `hreflang` z `x-default`, oraz `dir="rtl"` dla `ar` i `he`.
  - Pełny przebieg Playwright E2E `run_e2e.py --tier all --score --base-url https://entiu.store` (z domyślnym lokalnym `MockWorkerApiServer`, bez `--api-url` produkcyjnego): **`199 / 199 PASS`** (`A05: 53/53 = 100.00/100`, `A09: 84/84 = 100.00/100`, `0` błędów konsoli/HTTP na wszystkich 34 sklepach); dodatkowo Tier 1 live `--api-url https://entiu-global-api.agentaiuk90.workers.dev` przeszedł wszystkie testy read-only (`62 PASS / 8 SKIP / 2 oczekiwane X-Mock-CF-Country FAIL`).
