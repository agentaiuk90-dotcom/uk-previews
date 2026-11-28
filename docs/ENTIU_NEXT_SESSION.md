# ENTIU GLOBAL 4.0 — NEXT SESSION HANDOFF

**Last Updated:** 2026-11-27 (ENTIU Global 4.0 M1–M5 Complete — 60/60 APPROVED)  
**Active Git Branch:** `entiu-global-4.0` (Production `main` untouched; backup tag `backup-pre-v4-main`)  
**Repository:** `C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews`

---

## 1. Completed & Verified (M1–M5)
- [x] **Backup & Branching (`T-001`):** Immutable tag `backup-pre-v4-main`, working branch `entiu-global-4.0`.
- [x] **P0 Brand, Legal & Global Hygiene (`T-002`, `T-003`, `T-004`, `T-005`, `T-006`, `T-012`):**
  - `0` remaining `LocalWeb UK` leftovers across all core files (`audit_repo.py` verified).
  - `0` fake `AggregateRating` snippets in JSON-LD.
  - `200` legacy UK city doorway pages in `seo/` set to `<meta name="robots" content="noindex, follow" />` and excluded from `sitemap.xml` (clean `87`-URL sitemap covering storefront, `11` hreflang hubs, `60` `products/*.html`, `5` `guides/`, and `6` `blog/` pages).
  - `6` draft legal pages in `legal/` + functional opt-in Cookie Consent Manager (`js/consent.js`) wired across storefront, marketplace, and product pages.
  - Globalized domain placeholders (`tools/run_t005_globalize.py`) and generated PLN Currency Parity Report (`docs/ENTIU_CURRENCY_REPORT.md`).
- [x] **M1 — Unified Storefront, `EntiuCart` V4 & `EntiuGlobalMatrix` (`T-014`, `T-015`):**
  - Upgraded `index.html` storefront showcase + `marketplace.html`, `about.html`, `help.html`, and all `60` `products/*.html` pages wired to `js/global-matrix.js` (`34` locales × `33` currencies) and `EntiuCart` (`js/cart.js`) supporting V4 string TIDs + legacy numeric `idx`, base pricing (`£15` ZIP / `£60` Turnkey), and automatic `-10%` (`WELCOME10`) calculation.
  - `11` regional hreflang hubs (`/en-us/`..`/ar/` incl. Arabic RTL) verified alongside `catalogue.html` & `js/engine.js` preserved safely.
- [x] **M2 — Zero-Warning Polish on Original 30 Templates (`T-016`):**
  - Eliminated all narrow-viewport (`320px`/`375px`/`768px`) overflow and WCAG AA contrast (`>=4.5:1`) warnings across all `-001`..`-003` templates.
- [x] **M3A + M3B — Full 60-Template V4 Reference Collection (`T-007`..`T-009`, `T-017` — 60/60 APPROVED @ 100/100):**
  - **60 completely distinct 6-page templates = 360 real business pages, 480 exclusive photos (`0` reused, `0` broken, `0` JS errors, `0` DOM collisions, `0` mobile/desktop overflow):**
    - `80` unique Unsplash URLs across the `10` original `-001` baseline templates (`docs/asset_registry.json`).
    - `400` unique commercial-licensed Wikimedia Commons JPEG assets (`CC0`/`Public domain`/`CC BY 4.0`/`CC BY-SA 4.0`) across the `50` local-asset templates (`20` original `-002`/`-003` + `30` new M3A/M3B templates across `-001`/`-002`/`-003`), tracked in `docs/asset_sources_v4.json` (`400` records) and `docs/asset_registry.json` (`480` entries).
    - **20 Industries (3 concepts each):** `AUTO`, `GASTRO`, `BUILD`, `HOTEL`, `BEAUTY`, `ESTATE`, `PHOTO`, `LAW`, `CLINIC`, `AGENCY`, `PLUMB`, `SOLAR`, `BARBER`, `VET`, `FINANCE`, `LOGISTICS`, `FITNESS`, `ACADEMY`, `BAKERY`, `EVENTS`.
- [x] **M4 — Original SEO Blog Hub & Backend Unit Tests (`T-018`):**
  - Built `blog/index.html` + `5` original business guides with Schema.org `Article` JSON-LD (zero fake stats/claims), linked from `index.html` and `sitemap.xml`.
  - Built and verified `backend/entiu-worker/tests/*.test.js` (`node --test`: **32/32 PASS** across 5 suites covering PBKDF2-SHA256, Stripe HMAC-SHA256 webhook verification & replay window, idempotency, 11-role RBAC, and server-side `WELCOME10` `-10%` math).
- [x] **M5 — Full Rebuild, Packaging, Docs & E2E Alignment (`T-019`):**
  - `tools/package_v4_zips.py` generated **60 verified ZIP packages** in `dist/zips/` (`dist/` excluded via `.gitignore`, `60/60 PASS`).
  - Rebuilt `js/v4-catalog-data.js` (`60`), `marketplace.html` (`60`), `products/*.html` (`60`), `reference-gallery.html` (`60` cards, `20`-industry filter), `admin.html` (`60` rows, `noindex`), and `sitemap.xml` (`87` URLs).
  - Updated `tools/test_storefront_e2e.py`, `tools/test_marketplace_v4_e2e.py`, `tools/test_p2_p3_full.py`, and `tools/test_v4_collection_e2e.py` (with zero `-001` warning exemptions); `docs/ENTIU_TEST_REPORT.md` passes **100% (`PASS`)**.

## 2. Next Steps (Owner-Blocked Production Actions & Future Backlog)
1. **Owner-Blocked Production Integrations (`T-010`, `T-011`, `T-013`):** Ready to deploy once the owner provides Stripe API secrets (Cloudflare Worker Checkout Sessions + Webhooks + R2 protected ZIPs), `@entiu.store` DNS/MX routing, Seller Legal Entity details to finalize `DRAFT` legal pages, and backend stack sign-off (`docs/ENTIU_OWNER_ACTIONS.md`).
2. **Catalog Scaling Beyond 60 Templates:** Scale `templates/v4/` beyond the 60-template Reference Collection across the remaining industries in `docs/ENTIU_100_INDUSTRIES_TAXONOMY.md` after owner sign-off (`docs/ENTIU_OWNER_ACTIONS.md`).
