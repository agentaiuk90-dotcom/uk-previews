# ENTIU GLOBAL 4.2 — Raport Międzynarodowego SEO, GEO i AEO

- **Zakres:** Osobne indeksowalne adresy URL dla **34** języków, wzajemne 35-kierunkowe `hreflang` + `x-default`, self-referencing `canonical`, **37** map witryny XML (**2 450** kanonicznych URL), zlokalizowane metadane i Schema.org JSON-LD, pełna dostępność dla Googlebot oraz robotów wyszukiwania AI (`robots.txt` + `llms.txt`), brak osobnych URL dla walut i brak cloakingu
- **Źródła w kodzie:** `sitemap.xml`, `sitemap_index.xml`, `sitemap-core.xml`, `sitemap-<lang>.xml` (34 pliki), `robots.txt`, `llms.txt`, `tools/build_localized_storefront.py`, `tests/e2e_global_42/` (`T1-F11-*`, `T2-F11-*`, `T3-S20`, `T4-M02`)
- **Data dokumentacji:** `2026-12-23`
- **Status wdrożenia na `https://entiu.store/`:** **LIVE (`status: built`, `548c25c`)** — zweryfikowano na żywo (`2026-12-23`); ponowne zgłoszenie/odświeżenie w Google Search Console po stronie Właściciela (nie sfabrykowano metryk GSC)

---

## 1. Architektura indeksacji i `hreflang` (35-kierunkowa siatka wzajemna)

1. **Osobne statyczne URL dla języków, brak parametrów dla walut:**
   - Każdy język ma własny katalog (`https://entiu.store/<lang>/...`).
   - Zmiana waluty (`setCurrency`) działa wyłącznie po stronie JS i `localStorage`, bez tworzenia duplikujących URL `?currency=` w `canonical`, `hreflang` ani mapach witryny.
2. **Wzajemne `hreflang` + `x-default`:**
   - Każda indeksowana strona (globalna root + wszystkie 34 odpowiedniki regionalne) emituje pełny zestaw **35 tagów `<link rel="alternate" hreflang="...">`**:
     - `x-default` -> odpowiednik globalny (np. `https://entiu.store/`, `https://entiu.store/marketplace.html`, `https://entiu.store/products/ENTIU-AUTO-001.html`),
     - 34 kody BCP-47 (`pl-PL`, `de-DE`, `en-GB`, `en-US`, `fr-FR`, `fr-CA`, `es-ES`, `es-MX`, `it-IT`, `pt-PT`, `pt-BR`, `nl-NL`, `cs-CZ`, `sk-SK`, `ro-RO`, `hu-HU`, `sv-SE`, `nb-NO`, `da-DK`, `fi-FI`, `el-GR`, `tr-TR`, `uk-UA`, `ru-RU`, `ar-AE`, `he-IL`, `hi-IN`, `zh-CN`, `zh-TW`, `ja-JP`, `ko-KR`, `id-ID`, `vi-VN`, `th-TH`) wskazujące dokładnie odpowiadającą sobie podstronę w danym języku (z lokalnym slugiem).
   - Każda strona zawiera **self-referencing `<link rel="canonical">`** bez parametrów `?lang=` ani `?currency=`.
3. **Kontrola `noindex` na stronach prywatnych, szkicowych i historycznych:**
   - Wszystkie **34** lokalne strony portalu (`/<lang>/<portal-slug>/`) oraz `/portal.html` posiadają `<meta name="robots" content="noindex, nofollow">` i **są wykluczone z map witryny**.
   - Wszystkie **18** szkiców prawnych `legal/*.html` zachowują `DRAFT — PENDING OWNER LEGAL REVIEW` oraz `noindex, follow`.
   - Wszystkie **200** historycznych stron `seo/*.html` zachowują `noindex, follow` i nie znajdują się w `sitemap*.xml`.

---

## 2. Mapy witryny (`37` plików XML = `2 450` kanonicznych URL)

| Plik | Rola | Liczba pozycji |
|---|---|---|
| `sitemap.xml` oraz `sitemap_index.xml` | Indeksy map witryny (`<sitemapindex>`) | **35** map podrzędnych (`sitemap-core.xml` + 34 × `sitemap-<lang>.xml`) |
| `sitemap-core.xml` | Globalne strony `x-default` (`/`, `/marketplace.html`, `60` `/products/*.html`, `/blog/index.html`, `5` artykułów, `/about.html`, `/help.html`) | **70** kanonicznych URL z 35-kierunkowym `xhtml:link` |
| `sitemap-<lang>.xml` (34 pliki) | Indeksowalne strony każdej z 34 wersji językowych (`/<lang>/`, katalog, `60` produktów, blog + `5` artykułów, o nas, pomoc) | **70** URL / język × **34** = **2 380** URL |
| **Łącznie** | **37 plików XML** | **2 450 kanonicznych URL** |

---

## 3. GEO / AEO (wyszukiwarki konwersacyjne i roboty AI)

1. **`robots.txt` (80 linii):**
   - Jawnie dopuszcza: `Googlebot`, `Bingbot`, `OAI-SearchBot`, `GPTBot`, `ChatGPT-User`, `ClaudeBot`, `Claude-Web`, `PerplexityBot`, `Google-Extended`, `Applebot-Extended`, `Amazonbot`, `DuckAssistBot` oraz `*` dla całej publicznej witryny.
   - Blokuje wyłącznie ścieżki prywatne i robocze: `Disallow: /api/`, `Disallow: /admin.html`, `Disallow: /dist/`.
   - Deklaruje `Sitemap: https://entiu.store/sitemap.xml` oraz `Sitemap: https://entiu.store/sitemap_index.xml`.
2. **`llms.txt` (27 linii):**
   - Zawiera zweryfikowane fakty o ofercie (`60` szablonów × `6` stron = `360` stron, `480` zweryfikowanych zdjęć, `£15` ZIP / `£60/yr` Turnkey, `WELCOME10`, `GBP->PLN = 5.3497`, `34` prefiksy, `33` waluty), linki kanoniczne oraz odniesienia do `sitemap_index.xml` i `/api/currencies`.
3. **Dane strukturalne Schema.org JSON-LD:**
   - Zlokalizowane na wszystkich 34 drzewach (`Organization`, `WebSite`, `Product` / `Offer`, `BreadcrumbList`, `Article`), z **0** sfabrykowanych ocen `AggregateRating` oraz **0** zakazanych terminów (`LocalWeb`, `11,520`, `agentaiuk90@gmail.com`).
4. **Brak cloakingu i przymusowych przekierowań IP (`T3-S20`):**
   - Googlebot i roboty AI otrzymują pełny statyczny HTML w języku przypisanym do URL niezależnie od nagłówków IP.

---

## 4. Wyniki testów SEO/GEO/AEO i status produkcyjny

- **E2E `A08 Międzynarodowe SEO` (`21/21`, `100.00/100`) & `T3-S20` (symulacja Googlebot):** `PASS` dla wszystkich 34 drzew regionalnych, map XML, `robots.txt`, `llms.txt`, `hreflang` i `canonical`.
- **Stan na produkcji `https://entiu.store/` (`2026-12-23`, commit `548c25c`):**
  - Bezpośrednia sonda HTTP na żywo potwierdziła `200 OK` dla `sitemap.xml` (35 map), `sitemap_index.xml` (35 map), `sitemap-core.xml` (70 URL), próbek `sitemap-{pl,de,ar,ja}.xml` (po 70 URL), `robots.txt` (`Googlebot`, `GPTBot`, `ClaudeBot`, `Disallow: /api/`) oraz `llms.txt`.
  - Root `/` oraz wszystkie `34 / 34` regionalne strony główne zwróciły `200 OK` z poprawnym self-canonicalem i 35 tagami `hreflang` + `x-default`.
  - Pełny przebieg `run_e2e.py --tier all --score --base-url https://entiu.store` (z domyślnym lokalnym `MockWorkerApiServer` dla API): `A08 Międzynarodowe SEO = 100.00/100` (`21/21 PASS`, `199/199 PASS` łącznie); ponadto wszystkie testy SEO `T1-F11-*` w Tier 1 przeciwko `--api-url https://entiu-global-api.agentaiuk90.workers.dev` przeszły (`PASS`).
  - Po publikacji zalecane jest odświeżenie `https://entiu.store/sitemap_index.xml` w Google Search Console (nie należy zmyślać telemetrycznych danych GSC przed faktycznym przeindeksowaniem).
