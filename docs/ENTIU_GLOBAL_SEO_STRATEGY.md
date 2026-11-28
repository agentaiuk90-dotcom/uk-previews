# ENTIU GLOBAL 4.2 — Global SEO Strategy

**Date:** 2026-11-28 | **Status:** Strategy Blueprint — Live Search Metrics `NOT VERIFIED` (Pending Post-Deploy GSC & Bing Data)

---

## 1. Strategic Foundation & Honesty Policy

ENTIU competes in a high-trust commercial category (business website templates and turnkey small-business website launches). Rather than chasing vanity keyword volume or mass-generated city doorway pages (which were explicitly de-indexed in 4.2), ENTIU's SEO strategy focuses on **high-intent commercial pages backed by verifiable technical craftsmanship**.

- **Zero Invented Metrics:** No fabricated search volumes, keyword difficulty indices, click-through curves, or traffic forecasts appear in this strategy.
- **Zero Ranking Guarantees:** Search rankings depend on external competition, crawl history, domain authority, and Google/Bing algorithm updates outside ENTIU's control.
- **Strict White-Hat Compliance:** Full adherence to Google Search Essentials and Spam Policies (no doorway pages, no fake `AggregateRating` schema, no hidden backlinks in client footers, no link schemes).

---

## 2. Four-Pillar Organic Acquisition Architecture

### Pillar 1: 60 Industry-Specific Product Pages (`/products/ENTIU-*.html`)
- **Target Intent:** Bottom-of-funnel buyers searching for a specific vertical website design (e.g., dental clinic 6-page website template, solar PV installer website, law firm HTML5 template, fine dining restaurant website).
- **Differentiators Indexed on Page:** Real 6-page sitemap list, live interactive preview, transparent GBP/local pricing (`£15` ZIP / `£60/yr` Turnkey), explicit asset license provenance (`LICENSE.txt` / `ATTRIBUTIONS.md`), and zero monthly subscription lock-in.

### Pillar 2: 34 Native-Language Regional Hubs (`/<locale>/`)
- **Target Intent:** Non-English SMB owners searching in their native language (`strona internetowa dla firmy`, `Firmenwebsite Vorlage`, `création site web entreprise`, `plantilla web empresa`, etc.).
- **Tiered Rollout Priority:**
  - **Tier 1 (Immediate Commercial Focus):** `en-gb` (UK), `pl` (Poland), `en-us` (US), `de` (DACH), `fr-fr` (France), `es-es` (Spain), `nl` (Netherlands), `it` (Italy) — strong alignment with Stripe's 13 active live payment methods (Cards, Apple/Google Pay, BLIK, iDEAL|Wero, Klarna, Bancontact, EPS, Satispay).
  - **Tier 2 (Regional Growth):** `pt-pt`, `pt-br`, `es-mx`, `fr-ca`, `cs`, `sk`, `ro`, `hu`, `sv`, `nb`, `da`, `fi`, `ar`, `he`.
  - **Tier 3 (Long-Term Global Discovery):** `el`, `tr`, `uk`, `ru`, `hi`, `zh-cn`, `zh-tw`, `ja`, `ko`, `id`, `vi`, `th` — live indexable hubs ready to capture demand and collect real GSC query data before investing in localized long-form content.

### Pillar 3: Editorial Technical & SMB Guides (`/blog/`)
- **Current Foundation:** `blog/index.html` + 5 original guides covering multipage vs single-page architecture, static HTML DNS/TLS deployment, Schema.org + image licensing, WCAG accessibility, and multilingual/multi-currency UX.
- **Expansion Plan:** 100 structured topic clusters (`docs/ENTIU_CONTENT_PLAN.md`) prioritized strictly by real GSC impression/query data once live.

### Pillar 4: Earned Authority & Developer/SMB Utility
- Ethical, link-worthy resources (open HTML5/WCAG checklists, transparent Creative Commons attribution guides, interactive live template demos) paired with white-hat outreach (`docs/ENTIU_BACKLINK_STRATEGY.md`).

---

## 3. Technical Hygiene Guardrails

| Guardrail | Implementation in ENTIU 4.2 |
| :--- | :--- |
| **Doorway Page Elimination** | All 200 legacy `seo/` UK city-swap pages marked `noindex, follow` and purged from `sitemap.xml`. |
| **Clean Sitemap** | `104` canonical, 200-OK URLs only (`sitemap.xml`). |
| **Honest Structured Data** | Valid `WebSite`, `Organization`, `Article`, `Product`/`Offer` JSON-LD only; zero fake `AggregateRating`. |
| **Canonical Hygiene** | Parameter-free self-canonicals protect against `?lang=` / `?currency=` index bloat. |
| **Core Web Vitals Discipline** | Static HTML/CSS delivery, lazy per-locale JSON dictionaries, no bloated CMS runtime; Tailwind Play CDN replacement scheduled as primary post-launch LCP/INP optimization. |

---

## 4. Measurement Framework (Once Live Telemetry Is Connected)

All KPIs below are currently **`NOT VERIFIED`** until Google Search Console, Bing Webmaster Tools, and privacy-respecting analytics (consent-gated via `js/consent.js`) are active post-deploy:
- **Crawl & Index Health:** Valid indexed count vs 104 submitted sitemap URLs, `hreflang` error rate (`0` target), Core Web Vitals field pass rate (CrUX when traffic qualifies).
- **Organic Demand Validation:** Real query impressions, CTR, and average position segmented by `/products/`, `/<locale>/`, and `/blog/`.
- **Commercial Conversion:** Organic landing page → live demo open → add-to-cart → Stripe Checkout Session completed (measured server-side in D1 `orders`).
