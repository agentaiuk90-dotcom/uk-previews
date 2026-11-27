# ENTIU GLOBAL 4.0 — NEXT SESSION HANDOFF

**Last Updated:** 2026-11-27 (Session 2 Complete)  
**Active Git Branch:** `entiu-global-4.0` (Production `main` untouched; backup tag `backup-pre-v4-main`)  
**Repository:** `C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews`

---

## 1. Completed & Verified (Sessions 1 & 2)
- [x] **Backup & Branching (`T-001`):** Immutable tag `backup-pre-v4-main`, working branch `entiu-global-4.0`.
- [x] **P0 Brand & Legal Hygiene (`T-002`, `T-003`, `T-004`, `T-012`):**
  - `0` remaining `LocalWeb UK` leftovers across all core files (`audit_repo.py` verified).
  - `0` fake `AggregateRating` snippets in JSON-LD.
  - `200` legacy UK city doorway pages in `seo/` set to `<meta name="robots" content="noindex, follow" />` and removed from `sitemap.xml` (clean 7-URL sitemap).
  - `6` draft legal pages in `legal/` + functional opt-in Cookie Consent Manager (`js/consent.js`) wired into `index.html` and `catalogue.html`.
- [x] **Client Portal & Newsletter `-10%` First-Order Promo:**
  - 20-language Client Portal (`js/portal.js`) + Newsletter `-10%` band wired into `index.html`, `catalogue.html`, `preview.html`.
  - Real `-10%` (`WELCOME10`) calculation & unique `ENT-YYYYMMDD-XXXX` order IDs wired into `js/cart.js`.
- [x] **ENTIU Unique Design Engine & Quality Gate (`T-007`):**
  - Automated Playwright verification across all templates in `templates/v4/`.
- [x] **10-Industry Reference Collection (`T-008` / `T-009` Part 1 — 10/10 APPROVED @ 100/100):**
  - **10 completely distinct 6-page templates = 60 real business pages, 80 exclusive photos (`0` reused, `0` broken, `0` JS errors, `0` DOM collisions, `0` mobile/desktop overflow):**
    1. `ENTIU-AUTO-001` (Automotive Motorsport Dark — fixed `Syne` H1)
    2. `ENTIU-GASTRO-001` (Fine Dining Editorial)
    3. `ENTIU-BUILD-001` (Architectural Construction Swiss Grid)
    4. `ENTIU-HOTEL-001` (Boutique Coastal Hospitality)
    5. `ENTIU-BEAUTY-001` (Soft Minimalism Salon)
    6. `ENTIU-ESTATE-001` (Luxury Real Estate Bento)
    7. `ENTIU-PHOTO-001` (Monochrome Gallery Portfolio)
    8. `ENTIU-LAW-001` (Modern Heritage Corporate Law)
    9. `ENTIU-CLINIC-001` (Modern Medical Dental Clinic)
   10. `ENTIU-AGENCY-001` (Contemporary Brutalist Creative Studio)
  - Review gallery live locally at `reference-gallery.html`.

## 2. Next Steps (Session 3 — Resume Directly Here)
1. **Complete Full 30-Template Reference Collection (`T-009`):** Add Concepts `#2` and `#3` for each of the 10 industries (20 more 6-page templates = 180 total pages, 240 exclusive photos) and verify all 30 through `tools/entiu_quality_gate.py`.
2. **Globalize Remaining `.co.uk` References (`T-005`):** Update `js/chat-widget.js` and `catalogue.html` domain placeholders to use dynamic regional TLD from `EntiuI18n.region().tld`.
3. **Owner-Blocked Production Integrations (`T-010`, `T-011`, `T-013`):** Ready to deploy as soon as owner provides Stripe API secrets (Cloudflare Worker Checkout Sessions + Webhooks + R2 protected ZIPs), `@entiu.store` DNS/MX routing, and Seller Legal Entity details (`docs/ENTIU_OWNER_ACTIONS.md`).
