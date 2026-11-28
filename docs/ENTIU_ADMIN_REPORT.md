# ENTIU GLOBAL 4.2 — Admin Operations Console Report

**Date:** 2026-11-28  
**Component:** `admin.html` + `backend/entiu-worker/src/index.js`  
**Indexing Policy:** `<meta name="robots" content="noindex, nofollow" />`  
**Scripts Wired:** `js/v4-catalog-data.js`, `js/lang-engine.js?v=4.2`, `js/global-matrix.js?v=4.2`, `js/consent.js?v=4.2`

---

## 1. Security & Zero-Fake-Metrics Controls

- **Server-Side Admin Login Gate:** `admin.html` includes a dedicated server-side sign-in form (`POST /api/auth/login`) and Sign Out action (`POST /api/auth/logout`).
- **MFA Status & Header Support:** Displays live account MFA enrollment status (`mfa_enabled`) and supports passing a 6-digit `X-MFA-Code` header on protected admin requests. Accounts with `mfa_enabled = 1` are blocked with HTTP `403` by the Worker if MFA verification is missing.
- **No Unauthenticated PII Exposure:** Live D1 orders, users, tickets, and audit logs remain strictly locked behind Worker RBAC (`403 Forbidden` for customers and unauthenticated visitors). KPI cards honestly report `0 / Awaiting live Stripe Worker` until live authenticated D1 stats load.
- **Password Hash Redaction:** `GET /api/admin/users` explicitly projects safe columns only and never returns `password_hash` or `password_salt`.

---

## 2. Admin Console Modules

1. **Catalog & Quality Gate Inventory (`#adminTable` / `#admCatalogBody`):**
   - Renders all `60/60` approved V4 templates (non-PII catalog metadata from `js/v4-catalog-data.js`) with template ID, industry, demo brand, 6-page count, 8 unique verified images, and Quality Gate status.
2. **Translations Manager (34 Locales):**
   - Allows `owner`, `super_admin`, `admin`, and `content_manager` roles to inspect (`GET /api/admin/translations/:locale`) and upsert (`PUT /api/admin/translations/:locale`) live translation overrides in Cloudflare D1 `translation_overrides`, with full audit logging (`admin.translation_updated`).
   - Supports immediate client-side preview via `window.EntiuLang.setLocalOverride(locale, key, value)`.
3. **Live D1 Operations (RBAC Protected):**
   - Connects authenticated admin sessions (`owner`, `super_admin`, `admin`, `support`, `finance`) to live `/api/admin/overview`, `/api/admin/orders`, `/api/admin/users`, and `/api/admin/tickets` endpoints.

---

## 3. Honest Remaining Production Tasks

- Provision the initial `owner` admin user in live Cloudflare D1 (`entiu-db`) via a controlled one-time bootstrap script or `wrangler d1 execute` (never hardcoded credentials in Git).
- Enable `mfa_enabled = 1` on owner/super_admin accounts and pair with Cloudflare Access (Zero Trust) on `/admin.html` for defense-in-depth.
- Wire runtime frontend loading of server D1 `translation_overrides` (optional edge cache endpoint) once Worker is mapped to `api.entiu.store`.
