# ENTIU GLOBAL 4.2 — Stripe Live Payments, Multi-Currency & Tax/Invoice Report (Pkt 25, 26, 30)

- **Live Backend:** `https://entiu-global-api.agentaiuk90.workers.dev` (`Version ID: 80973285-138f-4b60-a35b-d4740e8b78f1`)
- **Test Verification:** `backend/entiu-worker` (`npm test`): **49/49 PASS (`0` failed)**
- **Date:** 2026-11-28

## 1. Live Stripe Production Configuration
- **API Key:** Least-privilege Restricted Live Key `entiu-global-api-checkout` (`rk_live_***`, encrypted Cloudflare Worker secret).
- **Webhook:** Live endpoint `we_1UgmrmC7Sbnb9mrSCdMw0NiD` (`POST /api/webhooks/stripe`) verified with constant-time HMAC-SHA256, exact 300-second replay window, and D1 `stripe_events` idempotency.
- **Authoritative Server-Side Pricing:** Client-submitted amounts are strictly ignored; base prices (`£15.00` ZIP / `£60.00` Turnkey) and `WELCOME10` (-10% first-order-only) are computed exclusively on the Cloudflare Worker.

## 2. 33-Currency Presentment & Local Payment Methods (Pkt 26)
- Upgraded `/api/checkout` (Worker v4.2.1) now converts authoritative GBP base prices into the buyer's selected display currency across all **33 parity-verified currencies** (using exact 2026-11-28 FX cross-rates matching `js/global-matrix.js`, e.g. `PLN = 5.3497` → `80 zł` ZIP / `321 zł` Turnkey; zero-decimal handling for `JPY`, `KRW`, `VND`).
- Paying in **PLN** automatically unlocks Polish local payment rails (including **BLIK** where enabled in Stripe Dashboard) alongside Cards, Apple Pay, Google Pay, Link, Revolut Pay, Klarna, and other eligible methods among the 13 active live methods.
- **Stripe UI Localization & Return URL Continuity (Section 5 & 7):**
  - Buyer's storefront locale maps directly to Stripe Checkout's native `locale` parameter (`pl`, `de`, `fr`, `fr-CA`, `es`, `es-419`, `it`, `pt`, `pt-BR`, `nl`, `cs`, `sk`, `ro`, `hu`, `sv`, `nb`, `da`, `fi`, `el`, `tr`, `ru`, `zh`, `zh-TW`, `ja`, `ko`, `id`, `vi`, `th`, or `auto` for `uk`/`ar`/`he`/`hi`).
  - `success_url` (`https://entiu.store/portal.html?order=...&status=paid&lang=<locale>`) and `cancel_url` (`https://entiu.store/marketplace.html?status=cancelled&lang=<locale>`) preserve the buyer's exact language on return from Stripe.
  - `metadata[template_locale]` persists the buyer's chosen Website Delivery Language onto the Stripe session and D1 `orders.business_brief_json`.

## 3. Billing Addresses, Tax IDs (NIP/VAT) & Automated Invoices (Pkt 30)
- Every Checkout Session now enables:
  - `billing_address_collection=auto`
  - `tax_id_collection[enabled]=true` (collects EU VAT / Polish NIP / UK VAT / corporate Tax IDs directly at checkout)
  - `invoice_creation[enabled]=true` (automatically generates official downloadable Stripe PDF invoices & receipts per paid order)
- **Owner Action Remaining (Pkt 30/32):** Configure Stripe Tax registrations and insert official Seller Legal Entity details (company name, address, NIP/VAT) inside Stripe Business Settings + `legal/*.html`.
