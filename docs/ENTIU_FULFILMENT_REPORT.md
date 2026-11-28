# ENTIU GLOBAL 4.2 — Order Fulfilment & Delivery Pipeline Report

**Date:** 2026-11-28 | **Order Lifecycle Store:** Cloudflare D1 `entiu-db` (`orders`, `order_items`, `download_tokens`, `domains`, `subscriptions`, `audit_logs`)

---

## 1. End-to-End Fulfilment State Machine (`schema.sql`)

Every order progresses through explicit, auditable D1 states (`fulfillment_status`):
`pending_payment` → `payment_confirmed` → `awaiting_information` *(Turnkey)* → `in_progress` → `quality_check` → `ready` → `published` / `completed` *(or terminal states: `failed`, `cancelled`, `refunded`)*.

---

## 2. Track A: Instant 6-Page Template ZIP Fulfilment (£15 / 80 zł)

| Step | Actor / Component | Action | Current Status |
| :---: | :--- | :--- | :---: |
| **1** | Customer + `js/cart.js` | Selects template(s) (`ENTIU-<IND>-001..003`), `zip` plan, optional `WELCOME10`, submits email to `POST /api/checkout`. | **LIVE** |
| **2** | Worker `/api/checkout` | Validates SKU regex & integer qty, enforces `1500` pence GBP baseline + first-order `WELCOME10`, generates `ENT-YYYYMMDD-<HEX>`, inserts `orders` + `order_items`, creates Stripe Live Checkout Session. | **LIVE** |
| **3** | Stripe Live + Webhook | Customer completes payment → Stripe fires `checkout.session.completed` to `/api/webhooks/stripe` (`we_1UgmrmC7Sbnb9mrSCdMw0NiD`). | **LIVE** |
| **4** | Worker Webhook Handler | Verifies HMAC-SHA256 + 300s replay + `stripe_events` idempotency → marks `payment_status = 'payment_confirmed'`, `fulfillment_status = 'ready'`, generates 48-hex-char `download_tokens` (7-day expiry, `max_downloads = 10`) mapped to `zips/<TID>.zip`, writes `audit_logs`. | **LIVE** |
| **5** | Worker `/api/downloads/:token` | Verifies active non-expired token + `download_count < max_downloads` + `payment_status = 'payment_confirmed'`, streams private ZIP from `env.ZIPS_BUCKET` with `Cache-Control: private, no-store`, increments `download_count`. | **BLOCKED — R2 PENDING OWNER CARD** |
| **6** | Outbound Receipt Email | Sends Order Confirmation + Protected ZIP Link from `billing@entiu.store` in buyer's chosen locale. | **BLOCKED — SMTP/DKIM PENDING OWNER** |

### Packaged Archive Contents (All 60 ZIPs Verified in `dist/zips/`)
- **6** distinct HTML5 business pages (clean relative paths) + `assets/` (`img_01.jpg`..`img_08.jpg` for the 50 Wikimedia templates; documented Unsplash URLs for the 10 `-001` templates)
- `manifest.json` (template metadata)
- `README.md` (deployment & customization instructions)
- `LICENSE.txt` (commercial code license + CC BY-SA & Google Fonts notices)
- `ATTRIBUTIONS.md` (author, source URL, license tag, and SHA-256 for all 8 assets)

---

## 3. Track B: Turnkey Website Launch Fulfilment (£60/yr / 321 zł/yr)

| Stage | Operational Process | Automation State |
| :---: | :--- | :--- |
| **1. Payment & Brief Capture** | Stripe payment confirms `turnkey` order (`6000` pence); `business_brief_json` stores buyer business name, target domain preference, `templateLocale` (any of 34 languages), contact info, and services. | **LIVE (D1 Stored)** |
| **2. Template Localization** | Run `python tools/localize_template.py --template <TID> --locale <LOCALE> --out dist/localized/<ORDER>` to generate the 6-page localized foundation (`counts_as_new_layout: false`, zero image duplication). | **READY (CLI Pipeline)** |
| **3. Copy & Brand Customization** | Insert buyer's real business copy, logo, contact details, legal footer, and replacement brand photos (or preserve verified `ATTRIBUTIONS.md`). | **MANUAL OPS** *(SLA target: 24–48h after complete brief)* |
| **4. Domain Registration & TLS** | Register standard TLD (`.com`, `.co.uk`, `.pl`, `.de` ≤£12/yr wholesale; premium ccTLDs quoted as add-on), configure DNS + Cloudflare/edge HTTPS SSL, record expiry in D1 `domains`. | **MANUAL OPS** *(Registrar API automation planned >100 Turnkey customers; `REQUIRES OWNER APPROVAL`)* |
| **5. QA Gate & Go-Live** | Verify 6/6 pages HTTP 200, HTTPS valid, zero mobile overflow, working contact form, update D1 `fulfillment_status = 'published'`, notify buyer via Portal & email. | **READY** |
| **6. Annual Renewal** | Remind customer 30 days & 7 days before annual expiry (`subscriptions` + `domains` tables); zero surprise charges without clear renewal terms (`legal/auto-renewal.html`). | **SCHEMA READY / EMAIL PENDING OWNER** |

---

## 4. Honest Operational Readiness Summary

- **Automated ZIP Delivery End-to-End:** Code complete & unit-tested; requires **2 owner actions** (Cloudflare R2 card activation + 60-ZIP upload, and transactional SMTP/DKIM provider selection) to remove manual fallback.
- **Turnkey Delivery at Early Scale (1–100 customers):** Safely operable via D1 Portal + CLI localization + manual registrar/Cloudflare Pages deployment with high margin (~80%+ before labor/tax). Automated registrar API provisioning becomes essential beyond ~100–250 annual Turnkey accounts.
