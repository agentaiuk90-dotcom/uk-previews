# ENTIU GLOBAL 4.0 — SYSTEM ARCHITECTURE

## 1. Modular Platform Architecture
ENTIU 4.0 separates concerns into independent, scalable modules so traffic and catalog growth (up to 11,520+ multipage templates, 34+ locales, 100k+ users) never require a full rewrite:

| Module | Current State (`entiu-global-4.0`) | Target Production Architecture (Cloudflare Stack) |
| :--- | :--- | :--- |
| **Marketplace & Storefront** | Static HTML5/Tailwind (`index.html`, `marketplace.html`, `products/*.html` 60 pages, `blog/` hub + 5 guides, `11` hreflang hubs `/en-us/`..`/ar/`) + `js/global-matrix.js` (`34` locales × `33` currencies) + `js/i18n.js` (`20` legacy regions) | Cloudflare Pages (global edge CDN, Brotli/HTTP3, `/pl/`, `/de/`, `/en-us/` routes + `hreflang`) |
| **Creative & Unique Design Engine** | `tools/entiu_quality_gate.py` + `templates/v4/` (**60** templates, **360** business pages across **20** industries, ≥6 pages each) | Queued batch builder + Playwright Quality Gate + Visual/DOM fingerprinting |
| **Global Asset Registry** | `docs/asset_registry.json` (**480** unique assets: `80` Unsplash + `400` local Wikimedia JPEGs in `docs/asset_sources_v4.json`, SHA-256 zero-reuse enforcement) | Cloudflare R2 (public WebP/AVIF demo assets) + D1 asset license table |
| **Protected Digital Delivery (ZIP)** | `tools/package_v4_zips.py` (**60** verified gitignored ZIPs in `dist/zips/`) + R2 signed download handler in `backend/entiu-worker/src/index.js` (pending live secret `T-010`) | Private Cloudflare R2 bucket + signed expiring download URLs tied to verified Order ID |
| **Client Portal & Auth** | Frontend UX & promo state (`js/portal.js`) + Cloudflare Worker PBKDF2-SHA256 / 11-role RBAC (`backend/entiu-worker/`, `32/32` `node --test` verified) | Cloudflare Workers + D1 SQLite (Argon2/PBKDF2 auth, email verification, sessions, MFA for admins) |
| **Payments & Subscriptions** | Static Stripe links + `-10%` cart math (`js/cart.js` V4 + legacy) + Worker server-side `1500`/`6000` pence `WELCOME10` & HMAC-SHA256 webhook handler (`backend/entiu-worker/tests/`) | Stripe Checkout Sessions + Webhook signature verification + Stripe Customer Portal + Stripe Tax |
| **Domains & Hosting** | Informational checker | Registrar API (Namecheap/Cloudflare Registrar) + automated DNS/SSL provisioning queue |
| **Compliance & Privacy** | `legal/*.html` (`DRAFT`) + `js/consent.js` | Versioned legal acceptance log in D1 + GDPR data export/deletion endpoints |
