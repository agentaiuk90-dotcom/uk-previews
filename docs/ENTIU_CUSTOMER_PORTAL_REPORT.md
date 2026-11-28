# ENTIU GLOBAL 4.2 — Customer Portal Report

**Date:** 2026-11-28  
**Component:** `portal.html`  
**Scripts Wired:** `js/lang-engine.js?v=4.2`, `js/global-matrix.js?v=4.2`, `js/consent.js?v=4.2`

---

## 1. Authentication-First Portal Flow

- **Unauthenticated Gate:** Visitors without an active server session see a localized **Sign In / Register / Forgot Password & Reset** card wired directly to `https://entiu-global-api.agentaiuk90.workers.dev/api/auth/*` (`credentials: "include"`).
- **Localhost Offline Fallback:** Only when accessed from `localhost` / `127.0.0.1` and the live Worker API is unreachable does the portal offer a clearly labeled **Offline Demo Preview** button (displaying zero fabricated orders, domains, or PII). Production `https://entiu.store` never shows offline demo fallback.
- **Authenticated Workspace (7 Localized Tabs):**
  1. **Dashboard (`portal_dashboard`):** Live counts for websites, orders, saved templates, and support tickets + independent 33-currency preview.
  2. **My Websites (`portal_my_websites`):** Reflects confirmed server-side orders (`0` until paid order exists).
  3. **Orders & Downloads (`portal_orders`):** Displays live D1 order history from `GET /api/me`; paid ZIPs remain gated behind expiring `/api/downloads/:token` links issued after Stripe webhook confirmation.
  4. **Domains & Hosting (`portal_domains`):** Displays attached domains and SSL statuses from D1 (`0` until provisioned).
  5. **Billing (`portal_billing`):** Explains Stripe Checkout billing and subscription lifecycle transparently.
  6. **Support Tickets (`portal_support`):** Submits live tickets via `POST /api/tickets` and renders user-scoped ticket history.
  7. **Settings & GDPR (`portal_settings`):**
     - Profile update form wired to `PATCH /api/me` (`full_name`, `company_name`, `city`, `country_code`, `locale`, `currency`)
     - Email verification token form wired to `POST /api/auth/verify-email`
     - **Active Sessions** list (`GET /api/auth/sessions`) with per-session **Revoke** (`DELETE /api/auth/sessions/:prefix`)
     - **Export My Data (JSON)** (`GET /api/gdpr/export` with local fallback `exportLocalGdpr()`)
     - **Request Account Deletion** (`POST /api/gdpr/delete-request`)
     - **Cookie Settings** trigger (`window.EntiuConsent.open()`)

---

## 2. 34-Language & 33-Currency Independence

- Both `#ptLocale` (34 locales including RTL `ar` and `he`) and `#ptCurrency` (33 currencies) operate strictly independently.
- All navigation, auth tabs, sidebar items, GDPR controls, and legal footer links carry `data-t="..."` keys resolved dynamically by `js/lang-engine.js?v=4.2`.
- Backward-compatible E2E hooks (`#ptLocale`, `#ptCurrency`, `#livePricePreview`, `#statSaved`, `exportLocalGdpr()`) and WCAG AA text contrast are preserved.

---

## 3. Honest Gaps / Next Steps

- **Cross-Origin Cookie Deployment:** For `SameSite=Lax` HttpOnly cookies to work seamlessly between `https://entiu.store` and the API, routing the Worker under a first-party subdomain (e.g. `https://api.entiu.store`) is strongly recommended over `*.workers.dev` (where third-party cookie restrictions in Safari/Firefox can block cookies unless `SameSite=None; Secure` is used).
- **Private R2 ZIP Storage:** Download links become live once the Cloudflare R2 bucket `entiu-private-zips` is enabled and populated with the 60 private template ZIPs from `dist/zips/`.
