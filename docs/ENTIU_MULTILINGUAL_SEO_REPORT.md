# ENTIU GLOBAL 4.2 — Multilingual SEO Architecture Report

**Date:** 2026-11-28 | **Indexable Sitemap URLs:** `104` | **Regional Hubs:** `34` | **Cleaned Legacy Doorway Pages:** `200` (`noindex, follow`)

---

## 1. Indexable URL Architecture (`sitemap.xml` — 104 URLs)

Every URL in `sitemap.xml` is an intentional, canonical, high-signal landing page:

| Section | Count | URL Pattern | Indexing Policy | Purpose |
| :--- | :---: | :--- | :---: | :--- |
| **Core Storefront** | **4** | `/`, `/marketplace.html`, `/about.html`, `/help.html` | `index, follow` | Primary commercial & brand entry points |
| **34 Regional Language Hubs** | **34** | `/en-us/`, `/en-gb/`, `/pl/`, `/de/`, ..., `/th/` | `index, follow` | Native-language crawlable regional landing pages with localized `<title>`, `<meta description>`, H1, pricing, and links |
| **V4 Product Detail Pages** | **60** | `/products/ENTIU-<INDUSTRY>-00[1-3].html` | `index, follow` | Dedicated product specs, live demo links, 6-page breakdown, and cart actions across 20 industries |
| **Editorial Blog & Guides** | **6** | `/blog/index.html` + 5 technical/business guides | `index, follow` | Original educational search entry points with Schema.org `Article` markup |
| **Total in `sitemap.xml`** | **104** | — | — | **0** doorway pages, **0** admin/portal pages, **0** parameterized URLs |

### Non-Indexed / Excluded Pages (By Design)
- **200 Legacy UK Doorway Pages (`seo/*/index.html`):** Cleaned of all `LocalWeb UK`, `11,520`, and `buy.stripe.com` references; set to `<meta name="robots" content="noindex, follow" />` and removed from `sitemap.xml` so PageRank flows safely to `/marketplace.html` without triggering doorway spam classifiers.
- **Utility / Private Surfaces:** `admin.html`, `portal.html`, `404.html`, `500.html`, `catalogue.html` (legacy archive), `preview.html`, and `legal/*.html` (draft legal docs) are excluded from `sitemap.xml`.

---

## 2. Reciprocal `hreflang` & Canonical Audit

### 2.1 Regional Hub Pages (`/en-us/` through `/th/` — 34 Hubs)
Each of the 34 regional hub HTML files ships static, server-rendered native-language HTML (`<html lang="<bcp47>" dir="ltr|rtl" data-locale="<code>">`), self-referencing `<link rel="canonical" href="https://entiu.store/<locale>/" />`, and a complete **35-link** `hreflang` cluster:
- All **34** BCP-47 alternates (`en-US`, `en-GB`, `pl-PL`, `de-DE`, `fr-FR`, `es-ES`, `es-MX`, `it-IT`, `pt-PT`, `pt-BR`, `nl-NL`, `fr-CA`, `cs-CZ`, `sk-SK`, `ro-RO`, `hu-HU`, `sv-SE`, `nb-NO`, `da-DK`, `fi-FI`, `el-GR`, `tr-TR`, `uk-UA`, `ru-RU`, `ar-AE`, `he-IL`, `hi-IN`, `zh-CN`, `zh-TW`, `ja-JP`, `ko-KR`, `id-ID`, `vi-VN`, `th-TH`).
- Plus `<link rel="alternate" hreflang="x-default" href="https://entiu.store/" />`.

### 2.2 Honest Reciprocity Gap Identified on Root `index.html`
- **Verified Finding:** Direct inspection of `index.html` (lines 13–25) shows `index.html` currently declares `x-default` + **12** primary `hreflang` alternates (`en-US`, `en-GB`, `pl-PL`, `de-DE`, `fr-FR`, `es-ES`, `es-MX`, `it-IT`, `pt-BR`, `ja-JP`, `ar-AE`, `he-IL`), whereas the 34 hubs each declare all 34 alternates + `x-default`.
- **Required Follow-Up (Post-Merge Polish):** Add the remaining 22 `<link rel="alternate" hreflang="..." />` tags to root `index.html` so `x-default` reciprocity is 100% symmetric with all 34 regional hubs.

---

## 3. Parameter Handling & Duplicate Prevention

- Internal navigation links from regional hubs pass `?lang=<locale>` (`data-preserve-lang`) so dynamic JS pages (`index.html`, `marketplace.html`, `products/*.html`) retain the user's chosen language immediately on load.
- Every core and product page carries a **clean, parameter-free self-referencing `<link rel="canonical">`** (e.g., `https://entiu.store/marketplace.html`, `https://entiu.store/products/ENTIU-AUTO-001.html`), preventing `?lang=` or `?currency=` query strings from creating duplicate indexed URLs.
- Future Phase 2 expansion (if justified by GSC impressions per locale) can introduce static localized product subpaths (`/<locale>/products/<TID>.html`) rather than relying on query parameters.

---

## 4. Current Live Indexing Status

- **Google Search Console Live Indexing:** `NOT VERIFIED` (domain verification token present in `index.html` and `googledf19aedd5e739935.html`, live 104-URL sitemap submission pending final deploy).
- **Bing Webmaster Tools Indexing:** `NOT VERIFIED` (pending post-deploy submission).
- **Zero Traffic / Ranking Claims:** No multilingual impressions, clicks, or rankings are claimed prior to live GSC/Bing verification.
