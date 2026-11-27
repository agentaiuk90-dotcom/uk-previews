# ENTIU GLOBAL 4.0 — NEXT SESSION HANDOFF

**Last Updated:** 2026-11-27 (Session 3 / M4 Complete — 30/30 APPROVED)  
**Active Git Branch:** `entiu-global-4.0` (Production `main` untouched; backup tag `backup-pre-v4-main`)  
**Repository:** `C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews`

---

## 1. Completed & Verified (Sessions 1–3)
- [x] **Backup & Branching (`T-001`):** Immutable tag `backup-pre-v4-main`, working branch `entiu-global-4.0`.
- [x] **P0 Brand, Legal & Global Hygiene (`T-002`, `T-003`, `T-004`, `T-005`, `T-006`, `T-012`):**
  - `0` remaining `LocalWeb UK` leftovers across all core files (`audit_repo.py` verified).
  - `0` fake `AggregateRating` snippets in JSON-LD.
  - `200` legacy UK city doorway pages in `seo/` set to `<meta name="robots" content="noindex, follow" />` and removed from `sitemap.xml` (clean 7-URL sitemap).
  - `6` draft legal pages in `legal/` + functional opt-in Cookie Consent Manager (`js/consent.js`) wired into `index.html` and `catalogue.html`.
  - Globalized domain placeholders (`tools/run_t005_globalize.py`) and generated PLN Currency Parity Report (`docs/ENTIU_CURRENCY_REPORT.md`).
- [x] **Client Portal & Newsletter `-10%` First-Order Promo:**
  - 20-language Client Portal (`js/portal.js`) + Newsletter `-10%` band wired into `index.html`, `catalogue.html`, `preview.html`.
  - Real `-10%` (`WELCOME10`) calculation (`£60 -> £54`) & unique `ENT-YYYYMMDD-XXXX` order IDs wired into `js/cart.js`.
- [x] **ENTIU Unique Design Engine & Quality Gate (`T-007`):**
  - Automated Playwright verification across all 30 templates in `templates/v4/` (`docs/ENTIU_DESIGN_QUALITY_REPORT.md`).
- [x] **Full 30-Template Reference Collection (`T-008`, `T-009` — 30/30 APPROVED @ 100/100):**
  - **30 completely distinct 6-page templates = 180 real business pages, 240 exclusive photos (`0` reused, `0` broken, `0` JS errors, `0` DOM collisions, `0` mobile/desktop overflow):**
    - `80` unique Unsplash assets for Concepts `#1` (`ENTIU-*-001`) + `160` unique commercial-licensed Wikimedia Commons assets (`CC0`/`Public domain`/`CC BY 4.0`/`CC BY-SA 4.0`) for Concepts `#2` & `#3` (`ENTIU-*-002`, `ENTIU-*-003`), tracked in `docs/asset_registry.json` (`240` entries) and `docs/asset_sources_v4.json` (`160` entries).
    - **10 Core Industries (3 concepts each):** `AUTO`, `GASTRO`, `BUILD`, `HOTEL`, `BEAUTY`, `ESTATE`, `PHOTO`, `LAW`, `CLINIC`, `AGENCY`.
  - **Packaging & Repository Protection:** `tools/package_v4_zips.py` generated **30 verified ZIP packages** in `dist/zips/` (`dist/` excluded via `.gitignore`).
  - **Comparison Gallery & Storefront E2E:** `reference-gallery.html` updated with all **30** template cards and interactive **10-industry filter** (`ALL` + 10 industries); `tools/test_storefront_e2e.py` passes **100% (`PASS`)** in `docs/ENTIU_TEST_REPORT.md`.

## 2. Next Steps (Owner-Blocked Production Actions & Future Backlog)
1. **Owner-Blocked Production Integrations (`T-010`, `T-011`, `T-013`):** Ready to deploy once the owner provides Stripe API secrets (Cloudflare Worker Checkout Sessions + Webhooks + R2 protected ZIPs), `@entiu.store` DNS/MX routing, Seller Legal Entity details to finalize `DRAFT` legal pages, and backend stack sign-off (`docs/ENTIU_OWNER_ACTIONS.md`).
2. **Locale Expansion (`T-014`):** Expand i18n from 20 to 34 locales with `/pl/`, `/de/`, `/en-us/` URL structure + `hreflang` (`TODO`).
3. **Catalog Scaling Beyond 30 Templates:** Scale `templates/v4/` beyond the 30-template Reference Collection only after owner sign-off (`docs/ENTIU_OWNER_ACTIONS.md`).
