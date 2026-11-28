# ENTIU GLOBAL 4.2 — Performance Architecture & Core Web Vitals Report

**Date:** 2026-11-28 | **Lab Lighthouse Scores (Mobile / Desktop):** **`NOT VERIFIED — Measurable Post-Deploy`** | **Field CrUX Telemetry:** **`NOT VERIFIED — Pending Live Traffic`**

> [!IMPORTANT]
> **Strict Lab vs Field Separation:** No Lighthouse performance scores (e.g., "99/100") or field CrUX numbers (LCP/INP/CLS) are fabricated in this report. Below are verified static architecture measurements from the repository, clear engineering bottlenecks already identified, and the exact post-deploy benchmarking protocol.

---

## 1. Verified Static Architecture & Payload Footprint (On-Disk Measurements)

| Asset / Layer | Verified On-Disk Size (Uncompressed) | Architectural Property |
| :--- | :---: | :--- |
| **Root Storefront (`index.html`)** | `58.1 KB` | Pure static HTML5; zero backend SSR latency; edge-cacheable globally. |
| **Marketplace (`marketplace.html`)** | `20.6 KB` + `js/v4-catalog-data.js` (`49.0 KB`) | Instant client-side filtering across 60 templates / 20 industries without API roundtrips. |
| **Language Engine (`js/lang-engine.js`)** | `14.4 KB` | Lazy-loads **only 1** active locale JSON per session (instead of loading all 34 languages). |
| **Active Locale Dictionary (`locales/<code >.json`)** | `13.9 KB` (`en-us`/`en-gb`) – `28.4 KB` (`th`) | Cached in memory + `sessionStorage` (`entiu_dict_v42_<code >`); typically ~4–7 KB compressed over Brotli/gzip. |
| **Pricing & Matrix (`js/global-matrix.js`)** | `15.4 KB` | Zero external FX API calls at runtime (deterministic embedded 33-currency table). |
| **RTL Stylesheet (`css/rtl.css`)** | `1.2 KB` | Conditionally injected **only** when `dir === "rtl"` (`ar`, `he`); 0 bytes loaded for LTR users. |
| **Script Fonts (Noto Sans families)** | `0 bytes` for Latin locales | Dynamically appended only for non-Latin scripts (`ar`, `he`, `hi`, `el`, `uk`, `ru`, `zh-cn`, `zh-tw`, `ja`, `ko`, `th`). |
| **Cookie Consent (`js/consent.js`)** | `6.3 KB` | Lightweight vanilla JS; blocks optional analytics until explicit user opt-in. |
| **Cart (`js/cart.js`)** | `39.6 KB` | LocalStorage-backed cart calling Cloudflare Edge Worker (`/api/checkout`) only on checkout submit. |
| **API Backend (`entiu-global-api`)** | Cloudflare Workers Edge + D1 | Runs at edge PoPs; zero cold-start VM containers. |

---

## 2. Honest Performance Bottlenecks Identified (Pre-Optimization)

Direct code inspection reveals three real optimization opportunities that should be prioritized post-launch before expecting peak mobile Lighthouse scores:

1. **Tailwind Play CDN (`https://cdn.tailwindcss.com`) on Storefront & 34 Regional Hubs:**
   - Currently `index.html` and the 34 `/<locale>/index.html` hubs execute Tailwind's runtime JIT compiler script in `<head>`. This adds synchronous JS download + runtime style generation overhead, impacting mobile **FCP**, **LCP**, and **TBT/INP**.
   - **Fix (Day 1–30 Roadmap):** Compile a static minified Tailwind CSS file (`css/storefront.min.css`, typically ~12–20 KB Brotli) via Tailwind CLI and remove `cdn.tailwindcss.com`.
2. **Legacy Unused Monolithic i18n Files Present in Repo:**
   - `js/i18n-full.js` (`122.6 KB`) and `js/i18n.js` (`61.2 KB`) remain in `js/` for legacy `catalogue.html` compatibility. Ensure core ENTIU 4.2 pages (`index.html`, `marketplace.html`, `products/*.html`, 34 hubs) exclusively load `js/lang-engine.js` (`14.4 KB`) and never pull legacy i18n scripts.
3. **Wikimedia JPEG Image Compression on 50 V4 Templates:**
   - Local assets across the 50 Wikimedia templates average ~1.93 MB per 6-page ZIP (~240 KB per image). Converting demo preview images to responsive WebP/AVIF with explicit `width`/`height` and `loading="lazy"` on below-the-fold images will materially improve template demo LCP and mobile data usage.

---

## 3. Post-Deploy Verification Protocol (Lab vs Field)

Once ENTIU 4.2 is live on `https://entiu.store`, execute and record real measurements here:

| Audit Type | Tool / Source | Target URLs | Target Thresholds | Current Status |
| :--- | :--- | :--- | :--- | :---: |
| **Lab Audit (Mobile & Desktop)** | Chrome Lighthouse CLI / PageSpeed Insights (Simulated 4G Mobile + Desktop) | `/`, `/marketplace.html`, `/pl/`, `/ar/`, `/products/ENTIU-AUTO-001.html`, `/blog/index.html` | LCP `< 2.5s`, CLS `< 0.1`, TBT `< 200ms`, Accessibility `>= 95` | `NOT VERIFIED — Run Post-Deploy` |
| **Field Telemetry (Real Users)** | Google Search Console Core Web Vitals (CrUX 28-day p75) | Origin `https://entiu.store` | Good LCP `<= 2.5s`, INP `<= 200ms`, CLS `<= 0.1` | `NOT VERIFIED — Pending CrUX Sample` |
| **API Latency** | Cloudflare Workers Analytics (p50 / p95) | `/api/health`, `/api/checkout`, `/api/me` | p95 `< 150ms` (excl. upstream Stripe API RTT) | `NOT VERIFIED — Pending Live Traffic` |
