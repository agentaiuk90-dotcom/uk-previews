# ENTIU GLOBAL 4.0 — MASTER TASK TRACKER

**Branch:** `entiu-global-4.0`  
**Status Legend:** `TODO` | `IN PROGRESS` | `TESTING` | `COMPLETED` | `BLOCKED` | `REQUIRES OWNER APPROVAL`

| Task ID | Priority | Description | Dependencies | Status | Modified Files / Evidence |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **T-001** | P0 | Full repository backup tag (`backup-pre-v4-main`), branch `entiu-global-4.0`, and automated repo audit | None | `COMPLETED` | `tools/audit_repo.py`, `docs/ENTIU_AUDIT_REPORT.md` |
| **T-002** | P0 | Remove all `LocalWeb UK` brand leftovers from core storefront & preview files | T-001 | `IN PROGRESS` | `index.html`, `preview.html`, `js/engine.js` |
| **T-003** | P0 | Remove unverified `AggregateRating` from `index.html` JSON-LD (honest SEO compliance) | T-001 | `IN PROGRESS` | `index.html` |
| **T-004** | P0 | Create `DRAFT` legal suite (`terms`, `privacy`, `cookies`, `refunds`, `license`, `company`) + functional Cookie Consent Manager | T-001 | `IN PROGRESS` | `legal/*.html`, `js/consent.js` |
| **T-005** | P0 | Remove UK-only `.co.uk` hardcoding in storefront forms & chat widget | T-001 | `IN PROGRESS` | `index.html`, `catalogue.html`, `js/chat-widget.js` |
| **T-006** | P0 | Generate automated PLN Currency Parity Audit Report (3% deviation alert threshold) | T-001 | `IN PROGRESS` | `tools/currency_report.py`, `docs/ENTIU_CURRENCY_REPORT.md` |
| **T-007** | P1 | Build **ENTIU Unique Design Engine & Quality Gate** (`tools/entiu_quality_gate.py`) + Global Asset Registry (`docs/asset_registry.json`) | T-001 | `IN PROGRESS` | `tools/entiu_quality_gate.py`, `docs/asset_registry.json` |
| **T-008** | P1 | Build **Reference Collection Batch 1** (3 completely distinct multipage 6+ page templates across 3 industries with unique imagery) + Playwright verification | T-007 | `IN PROGRESS` | `templates/v4/*` |
| **T-009** | P1 | Expand Reference Collection to full **30 templates** (10 industries × 3 distinct concepts = 180+ pages) + Owner comparison gallery | T-008 | `TODO` | `templates/v4/*`, `reference-gallery.html` |
| **T-010** | P0 | Server-side Stripe Checkout Sessions, Webhook verification, unique server Order IDs & protected expiring ZIP delivery | Owner Stripe Secret + Worker | `BLOCKED` | Requires Stripe live/test secret keys in Cloudflare Worker |
| **T-011** | P1 | Configure professional domain emails (`hello@entiu.store`, `support@entiu.store`, `legal@entiu.store`) with SPF/DKIM/DMARC | Owner DNS/MX | `BLOCKED` | Requires Cloudflare Email Routing / Google Workspace |
| **T-012** | P1 | Audit & remediate 200 UK `seo/` doorway pages (apply `noindex` or consolidate into high-value hubs) | T-001 | `TODO` | `seo/*`, `sitemap.xml` |
| **T-013** | P2 | Real backend Client Portal & Admin Panel (Auth, Orders, Invoices, Protected ZIPs, Support Tickets) | Backend Stack Approval | `REQUIRES OWNER APPROVAL` | Architecture in `docs/ENTIU_ARCHITECTURE.md` |
| **T-014** | P2 | Expand i18n from 20 to 34 locales with `/pl/`, `/de/`, `/en-us/` URL structure + `hreflang` | T-008 | `TODO` | `js/i18n.js`, `js/i18n-full.js` |
