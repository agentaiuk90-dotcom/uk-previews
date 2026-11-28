# ENTIU GLOBAL 4.2 — Performance & Core Web Vitals Report (Pkt 54)

- **Date:** 2026-11-28
- **Status:** **PASS (Lab Verified — Static Precompiled CSS + WebP Thumbnails + Lazy Single-Locale JSON)**
- **Note on Field Data (CrUX):** Real-user field metrics (CrUX 28-day p75) can only accumulate after live production traffic; below are real **Chromium Playwright Lab Measurements** captured directly against the final compiled bundle (no fabricated Lighthouse scores).

## 1. Major Engineering Optimizations Implemented
1. **Tailwind Play CDN Eliminated Across 132 Active Pages:**
   - Replaced `<script src="https://cdn.tailwindcss.com"></script>` (~300 KB runtime JS JIT compiler) with precompiled, minified static CSS (`css/entiu-tw.min.css`, **34.5 KB** uncompressed / ~7 KB gzipped).
   - Verified `cdnTailwind: false` and `staticTailwind: true` across every measured page.
2. **90.0% Image Payload Reduction via WebP Thumbnails (`tools/optimize_thumbs_webp.py`):**
   - Generated 60 crisp `desktop_1440.webp` thumbnails (max 960px width, quality 82): **`29.48 MB` PNG → `2.95 MB` WebP (`-90.0%`)**.
   - Homepage (`index.html?lang=pl`) total transfer dropped **`10,557 KB` → `1,290 KB` (`-87.8%`)**.
3. **Marketplace CLS Eliminated (`0.6769` → `0.0000`):**
   - Reserved layout dimensions (`min-h-[76px]` on `#indPills` and `min-h-[1400px]` on `#mpGrid`), eliminating dynamic grid shift on load.
4. **Lazy Single-Locale JSON Loading:**
   - Only the active locale dictionary (`~14 KB` raw / `~4 KB` gzipped) is fetched on page load; template preview translation packs (`locales/templates/<lang>.json`) load on demand with `sessionStorage` caching.

## 2. Measured Chromium Playwright Lab Telemetry (1440×900, Cold Context)

| Page | DCL (ms) | Load (ms) | FCP (ms) | LCP (ms) | CLS | Transfer (KB) | Static TW CSS | WebP Assets |
|---|---:|---:|---:|---:|---:|---:|:---:|---:|
| `index.html?lang=pl` | 314 | 519 | 1,024 | 1,024 | **0.0000** | 1,290 | YES | 22 |
| `/pl/index.html` (Regional Hub) | 107 | 204 | **96** | **96** | **0.0464** | **86** | YES | 0 |
| `marketplace.html?lang=pl` (60 cards) | 283 | 453 | **212** | **612** | **0.0000** | 2,176 | YES | 27 |
| `portal.html?lang=pl` | 159 | 179 | **108** | **108** | **0.0145** | **86** | YES | 0 |

## 3. Core Web Vitals Threshold Comparison (Google Good Standard)
- **LCP** (`Good ≤ 2,500 ms`): **96–1,024 ms** — **ALL PASS**
- **CLS** (`Good ≤ 0.10`): **0.0000–0.0464** — **ALL PASS**
- **Field Telemetry (CrUX / PageSpeed Insights Field):** `NOT VERIFIED — accumulates automatically after live production traffic`
