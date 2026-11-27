# ENTIU GLOBAL 4.0 — SYSTEM ARCHITECTURE

## 1. Modular Platform Architecture
ENTIU 4.0 separates concerns into independent, scalable modules so traffic and catalog growth (up to 11,520+ multipage templates, 34+ locales, 100k+ users) never require a full rewrite:

| Module | Current State (`entiu-global-4.0`) | Target Production Architecture (Cloudflare Stack) |
| :--- | :--- | :--- |
| **Marketplace & Storefront** | Static HTML5/Tailwind + `js/i18n.js`, `js/i18n-full.js` (20 regions) | Cloudflare Pages (global edge CDN, Brotli/HTTP3, `/pl/`, `/de/`, `/en-us/` routes + `hreflang`) |
| **Creative & Unique Design Engine** | `tools/entiu_quality_gate.py` + `templates/v4/` (multipage ≥6 pages) | Queued batch builder + Playwright Quality Gate + Visual/DOM fingerprinting |
| **Global Asset Registry** | `docs/asset_registry.json` (SHA-256 zero-reuse enforcement) | Cloudflare R2 (public WebP/AVIF demo assets) + D1 asset license table |
| **Protected Digital Delivery (ZIP)** | Pending backend secret (`T-010`) | Private Cloudflare R2 bucket + signed expiring download URLs tied to verified Order ID |
| **Client Portal & Auth** | Frontend UX & promo state (`js/portal.js`) | Cloudflare Workers + D1 SQLite (Argon2/PBKDF2 auth, email verification, sessions, MFA for admins) |
| **Payments & Subscriptions** | Static Stripe links + `-10%` cart math (`js/cart.js`) | Stripe Checkout Sessions + Webhook signature verification + Stripe Customer Portal + Stripe Tax |
| **Domains & Hosting** | Informational checker | Registrar API (Namecheap/Cloudflare Registrar) + automated DNS/SSL provisioning queue |
| **Compliance & Privacy** | `legal/*.html` (`DRAFT`) + `js/consent.js` | Versioned legal acceptance log in D1 + GDPR data export/deletion endpoints |
