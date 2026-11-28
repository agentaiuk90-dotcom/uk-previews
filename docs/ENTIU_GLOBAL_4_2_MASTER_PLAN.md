# ENTIU GLOBAL 4.2 — Master Plan & Operating Blueprint

**Version:** 4.2.0 | **Date:** 2026-11-28 | **Production Domain:** `https://entiu.store`  
**Live API Worker:** `https://entiu-global-api.agentaiuk90.workers.dev` | **Database:** Cloudflare D1 (`entiu-db`, `023bf764-258c-44d7-a0b7-5cf939da0cdd`)

---

## 1. Strategic Mission & Positioning

ENTIU GLOBAL 4.2 transforms a legacy UK-only single-page generator (`LocalWeb UK`) into an honest, globally localized digital storefront for **architecturally distinct multipage business websites**. Every claim, price, asset, and operational capability is verified against repository state or explicitly marked pending owner action.

### Core Commercial Offer (GBP Authoritative Baseline)
| Package | GBP Baseline | PLN Equivalent (`5.3497`) | Scope | Delivery Model |
| :--- | :---: | :---: | :--- | :--- |
| **Template ZIP** | **£15.00** (one-time) | **80 zł** (`-0.31%` drift) | Complete 6-page HTML5/CSS/JS archive + `LICENSE.txt` + `ATTRIBUTIONS.md` + `README.md` | Authenticated expiring R2 download token (7 days, max 10 downloads) |
| **Turnkey Launch** | **£60.00 / yr** | **321 zł / yr** (`+0.01%` drift) | Customized 6-page website + standard domain (`.com`/`.co.uk`/`.pl`/`.de`, wholesale ≤£12/yr) + static HTTPS hosting + SSL | Order intake brief → build/QA → live deployment → portal status tracking |
| **First-Order Promo** | **`WELCOME10` (-10%)** | `72 zł` / `289 zł` | Validated server-side in D1 `coupons` + `orders` (first paid order only) | Enforced by Cloudflare Worker `/api/checkout` |

---

## 2. Verified Platform Inventory (Current State)

| Pillar | Verified Fact | Evidence / Source | Status |
| :--- | :--- | :--- | :---: |
| **V4 Multipage Templates** | **60** distinct 6-page templates across **20** industries (**360** real HTML pages) | `templates/v4/ENTIU-*`, `docs/ENTIU_TEMPLATE_INVENTORY.md` | **VERIFIED (60/60 APPROVED)** |
| **Image Assets & Licensing** | **480** catalog-unique assets (**400** local Wikimedia Commons JPEGs + **80** Unsplash `-001` CDN URLs); `0` cross-template duplicates; `LICENSE.txt` & `ATTRIBUTIONS.md` in all 60 ZIPs | `docs/asset_registry.json`, `docs/asset_sources_v4.json`, `docs/ENTIU_IMAGE_LICENSE_REPORT.md` | **VERIFIED** |
| **Packaged Archives** | **60** verified private ZIPs totaling **115.96 MB** (gitignored) | `dist/zips/ENTIU-*.zip` | **VERIFIED (LOCAL)** |
| **Language Engine** | **34** lazy-loaded JSON dictionaries (`locales/*.json`, **246** keys + `_meta` = **247** properties each), RTL CSS (`css/rtl.css` for `ar`/`he`), zero silent English fallback | `js/lang-engine.js`, `locales/manifest.json` | **VERIFIED** |
| **Currency Engine** | **33** currencies anchored to `GBP -> PLN = 5.3497`, all within `±3.0%` parity drift | `js/global-matrix.js`, `docs/ENTIU_CURRENCY_REPORT.md` | **VERIFIED** |
| **SEO & Regional Hubs** | **34** indexable regional hubs (`/en-us/`..`/th/`), clean **104-URL** `sitemap.xml`, **200** legacy `seo/` doorway pages cleaned (`noindex, follow`, 0 `LocalWeb`/0 `11,520`/0 `buy.stripe.com`) | `sitemap.xml`, `robots.txt`, `seo/*/index.html` | **VERIFIED** |
| **Live Backend & DB** | Cloudflare Worker (`entiu-global-api`) + D1 (`entiu-db`, 17 relational tables, Free tier £0/mo) | `backend/entiu-worker/src/index.js`, `schema.sql` | **DEPLOYED LIVE** |
| **Payments (Stripe Live)** | **13** active global payment methods, restricted key `entiu-global-api-checkout`, webhook `we_1UgmrmC7Sbnb9mrSCdMw0NiD` | `docs/ENTIU_OWNER_ACTIONS.md` | **DEPLOYED LIVE** |
| **Inbound Email** | Spaceship `@entiu.store` forwarding (6 aliases) with MX + SPF + DMARC verified | `hello@`, `support@`, `sales@`, `billing@`, `legal@`, `security@entiu.store` | **VERIFIED** |
| **Legal Pages** | **18** draft legal documents in `legal/*.html` + opt-in cookie banner (`js/consent.js`) | `legal/*.html` | **DRAFT — REQUIRES OWNER APPROVAL** |

---

## 3. Master Execution Phases & Governance

| Phase | Scope | Status | Blocker / Gate |
| :--- | :--- | :---: | :--- |
| **Phase 1: Integrity & Cleanup** | Eliminate `LocalWeb UK`, fake `AggregateRating`, `11,520` claims, `.co.uk` hardcodes; clean 200 doorway pages (`noindex, follow`) | **COMPLETE** | None |
| **Phase 2: V4 Reference Catalog** | Build 60 distinct 6-page templates (360 pages, 480 verified assets), 60 private ZIPs, 60 product pages, `reference-gallery.html` | **COMPLETE** | None |
| **Phase 3: Global Localization** | Deploy `js/lang-engine.js` (34 locales), `js/global-matrix.js` (33 currencies, independent country/language/currency/delivery), 34 hreflang hubs, RTL support | **COMPLETE** | Native QA review recommended for Tier 2/3 locales |
| **Phase 4: Backend & Commerce** | Live Cloudflare Worker + D1 auth/RBAC/GDPR/admin + Stripe Live Checkout Sessions + HMAC-SHA256 idempotent webhooks | **COMPLETE** | Private R2 bucket pending owner card |
| **Phase 5: Launch Blockers (Owner)** | Seller Legal Entity details, Cloudflare R2 Free Tier activation + 60-ZIP upload, transactional SMTP/DKIM API provider (e.g. Resend/Postmark), GSC/Bing live submission | **PENDING OWNER** | `REQUIRES OWNER APPROVAL` |
| **Phase 6: Post-Launch Growth** | 365-day white-hat SEO content (100 topic clusters), Search Console / CrUX telemetry, multi-currency Stripe settlement, catalog scaling past 60 templates | **PLANNED** | Gated on Phase 5 completion |

---

## 4. Non-Negotiable Operational Rules (Sections 39–61)

1. **Zero Fabricated Metrics:** Never publish invented Google search volumes, keyword difficulty scores, unmeasured Lighthouse/CrUX metrics, fake reviews, or guaranteed search rankings.
2. **Honest Catalog Counting:** Localized builds (`tools/localize_template.py`) set `counts_as_new_layout: false` and never inflate the 60-template count.
3. **Zero Silent Language Leakage:** Missing translation keys log to `window.__ENTIU_MISSING_KEYS__` and render `[key]` rather than silently falling back to English.
4. **Least-Privilege Security:** Stripe uses restricted live key `entiu-global-api-checkout`; webhooks enforce HMAC-SHA256 + 300-second replay protection + D1 `stripe_events` idempotency; passwords use 100,000-iteration PBKDF2-SHA256.
5. **No Paid Subscriptions Without Approval:** Current live stack runs at **£0/mo** (GitHub Pages + Cloudflare Workers/D1 Free Tier + Spaceship Forwarding). Any paid tier (R2 overage, transactional email paid plan, Stripe Tax, registrar API deposit) `REQUIRES OWNER APPROVAL`.
