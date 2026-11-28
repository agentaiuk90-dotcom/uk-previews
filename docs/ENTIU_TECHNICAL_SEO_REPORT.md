# ENTIU GLOBAL 4.2 — Technical SEO Audit & Architecture Report

**Date:** 2026-11-28 | **Production Origin:** `https://entiu.store` | **Audit Basis:** Direct static repository inspection (`robots.txt`, `sitemap.xml`, HTML `<head>` markup, JSON-LD, `seo/` doorway archive). Live crawl/field telemetry is **`NOT VERIFIED`** pending post-deploy GSC check.

---

## 1. Crawlability & Indexability Verification

| Control | Verified Repository State | Status |
| :--- | :--- | :---: |
| **`robots.txt`** | `User-agent: *`, `Allow: /`, `Sitemap: https://entiu.store/sitemap.xml` | **PASS** |
| **`sitemap.xml`** | **104** clean canonical URLs (4 core + 34 regional hubs + 60 `/products/` + 6 `/blog/`). Zero doorway pages, zero private/portal/admin URLs, zero parameterized URLs. | **PASS** |
| **Doorway Page De-indexing** | All **200** legacy `seo/*/index.html` pages carry `<meta name="robots" content="noindex, follow" />`, `0` `LocalWeb` mentions, `0` `11,520` claims, `0` `buy.stripe.com` links. | **PASS** |
| **Private Surface Protection** | `admin.html` and `portal.html` excluded from `sitemap.xml`; API Worker endpoints return `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. | **PASS** |
| **Error Pages** | Dedicated `404.html` and `500.html` present at repository root. | **PASS** |
| **HTTPS / Canonical Host** | All canonical, OG, sitemap, and `hreflang` URLs strictly use `https://entiu.store/` (no `http://`, no `www.` split). | **PASS** |

---

## 2. On-Page Metadata, Canonicals & `hreflang`

| Page Group | `<title>` & `<meta description>` | Canonical Tag | `hreflang` | Open Graph / Twitter |
| :--- | :---: | :---: | :---: | :---: |
| **Root `index.html`** | Unique ENTIU 4.2 copy | Self-canonical `https://entiu.store/` | `x-default` + 12 hubs *(see Gap #1 below)* | Complete (`og:image: og-cover.png`) |
| **34 Regional Hubs (`/<locale>/`)** | Native localized copy + parity prices | Self-canonical `https://entiu.store/<locale>/` | Full **35-tag** cluster (all 34 BCP-47 + `x-default`) | Minimal `<head>` *(see Gap #2 below)* |
| **60 Product Pages (`/products/*.html`)** | Template-specific industry/style metadata | Self-canonical `https://entiu.store/products/<TID>.html` | Single-URL canonical (`?lang=` ignored by canonical) | Present |
| **6 Blog Pages (`/blog/*.html`)** | Original editorial metadata | Self-canonical | English primary | Present + `Article` JSON-LD |
| **60 V4 Demo Templates (`templates/v4/`)** | Distinct demo titles across 360 pages | Demo showcase only (not in `sitemap.xml`) | N/A | N/A |

---

## 3. Structured Data (Schema.org JSON-LD) Audit

- **Root `index.html`:** Valid `@graph` with `WebSite` (including `SearchAction` targeting `https://entiu.store/marketplace.html?q={search_term_string}`) and `Organization` (`ENTIU`, `https://entiu.store/`, `hello@entiu.store`).
- **Fake Schema Eliminated:** Legacy fabricated `AggregateRating` (`4.9` / `142` reviews) completely removed (**0 occurrences**).
- **Blog Guides (`/blog/*.html`):** Valid `Article` structured data without fabricated ratings or author accolades.
- **Cleaned Legacy `seo/` Pages:** Contain honest `Service` + `BreadcrumbList` + `FAQPage` referencing real `£15.00` / `£60.00` GBP offers while remaining `noindex, follow`.
- **Rich Results Test (Google):** `NOT VERIFIED` live — must be validated against live `https://entiu.store` URLs immediately after production merge.

---

## 4. Honest Technical SEO Action Items (Post-Merge Polish)

| # | Observed Gap in Current Repo | Impact | Recommended Fix |
| :---: | :--- | :---: | :--- |
| **1** | Root `index.html` declares 12 regional `hreflang` tags + `x-default`, while the 34 hubs each declare all 34 + `x-default`. | Medium (asymmetric reciprocity for 22 hubs) | Add the remaining 22 `<link rel="alternate" hreflang="..." />` entries to `index.html` `<head>`. |
| **2** | Regional hub pages (`/<locale>/index.html`) omit `og:title`, `og:description`, `og:image`, and localized `WebPage` JSON-LD. | Low–Medium (social share previews) | Add localized OG/Twitter meta tags to the 34 hub generator script. |
| **3** | `index.html` and hubs load Tailwind via Play CDN (`https://cdn.tailwindcss.com`). | Medium–High (render-blocking JS & LCP/INP overhead) | Replace Play CDN with a precompiled minified CSS stylesheet (`css/storefront.min.css`) before scaling organic acquisition. |
| **4** | `sitemap.xml` omits `<lastmod>` timestamps. | Low | Add accurate ISO-8601 `<lastmod>` dates from real file modification timestamps on each deploy. |
| **5** | Root still contains `111` legacy outreach preview directories (e.g. `108-leeds/`, etc.) not listed in `sitemap.xml`. | Medium (crawl budget hygiene) | Audit whether legacy outreach directories should be archived out of production root or marked `noindex` in a controlled cleanup pass (`REQUIRES OWNER APPROVAL` if any links are still active with prospects). |
