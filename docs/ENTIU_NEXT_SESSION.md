# ENTIU GLOBAL 4.2 — Next Session Handover

- **Date:** 2026-11-28
- **Active Release:** ENTIU Global 4.2 (`main` + `entiu-global-4.2`)
- **Backup Tags:** `backup-pre-v4-main` (`9b5d938`), `backup-v4-0-main` (`a52d6cd`)
- **Commercial Launch Status:** `YELLOW — OWNER ACTIONS REQUIRED` (see `docs/ENTIU_OWNER_ACTIONS.md`)

## Completed in This Session
1. Built central **ENTIU Global Language Engine** (`js/lang-engine.js` v4.2.0 + `locales/manifest.json` + 34 complete native JSON dictionaries with `246` keys each, `0` leaks, full RTL `css/rtl.css`).
2. Fixed all Section 6 Polish translation defects and eliminated all legacy `js/i18n.js` / `mapToI18nCode` / hardcoded-hub-English root causes.
3. Passed automated `34/34` language & `1,122/1,122` (`34 × 33`) switching + currency-independence Playwright gate with `68` live Desktop/Mobile screenshots (`docs/screenshots/i18n/`).
4. Fixed **33-currency parity** (`GBP → PLN = 5.3497` → `80 zł / 321 zł`, `0` currencies `> ±3%` drift, base `£15` / `£60` untouched).
5. Rebuilt `index.html` (full 35-way `hreflang`), `marketplace.html`, `60` `products/*.html` (Desktop/Tablet/Mobile + 34-language Delivery selector), `34` regional hubs (`/<locale>/index.html`), `sitemap.xml` (`104` URLs), `404.html`, `500.html`, and removed all `gmail` FormSubmit references from core JS (`cart.js`, `portal.js`, `chat-widget.js`).
6. Cleaned `200/200` legacy `seo/*/index.html` pages (`noindex, follow`, `0` LocalWeb / `11,520` / `buy.stripe.com`), audited all `480` template images, generated `60/60` `LICENSE.txt` + `ATTRIBUTIONS.md`, repackaged `60/60` private ZIPs in `dist/zips/`, and built `tools/localize_template.py`.
7. Upgraded & deployed live Cloudflare Worker `entiu-global-api` v4.2 + D1 `entiu-db` (17 tables) with full Auth, sessions, password reset, email verify, GDPR export/delete, RBAC, and live Admin Translations Manager; built `18` distinct legal `DRAFT` pages in `legal/`.
8. Authored all Section 68 & 69 reports in `docs/` (47 markdown documents total).

## Immediate Next Steps (When Owner Provides Blockers)
1. Inject official Seller Legal Entity details into `tools/build_legal_drafts.py`, rebuild `legal/*.html`, and remove `DRAFT` banners after lawyer review.
2. Bind Cloudflare R2 `entiu-private-zips` and upload `dist/zips/*.zip` (`60` files, `115.96 MB`).
3. Wire approved outbound transactional SMTP/DKIM API key into `entiu-global-api` and run live email tests.
4. Post-4.2 Performance Polish (v4.3): replace Tailwind Play CDN with precompiled minified CSS + convert heavy template images to WebP, then capture live PageSpeed / Core Web Vitals telemetry.
