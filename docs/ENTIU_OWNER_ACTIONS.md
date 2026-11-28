# ENTIU GLOBAL 4.0 — OWNER ACTIONS & BLOCKERS

This document lists ONLY the items that strictly require owner credentials, legal entity details, DNS changes, or financial approval. All other engineering, design, QA, and documentation tasks continue uninterrupted.

## 1. Seller Legal Entity Details (Required Before Global Legal Launch)
To finalize the `DRAFT` legal documents (`legal/terms.html`, `legal/privacy.html`, `legal/refunds.html`, `legal/company.html`), please provide:
- [ ] Full Legal Company / Sole Trader Name
- [ ] Registered Business Address & Country of Registration
- [ ] Company Registration Number (e.g. KRS / CEIDG / Companies House)
- [ ] Tax ID / VAT / NIP Number (if applicable)
- [ ] Legal review sign-off for target markets (EU/PL/DE/UK/US)

## 2. Professional Domain Email (`@entiu.store`) — `COMPLETED`
Configured FREE Email Forwarding in Spaceship (`entiu.store`, MX + SPF + DMARC verified Online):
- [x] `hello@entiu.store` → `agentaiuk90@gmail.com`
- [x] `support@entiu.store` → `agentaiuk90@gmail.com`
- [x] `sales@entiu.store` → `agentaiuk90@gmail.com`
- [x] `billing@entiu.store` → `agentaiuk90@gmail.com`
- [x] `legal@entiu.store` → `agentaiuk90@gmail.com`
- [x] `security@entiu.store` → `agentaiuk90@gmail.com`
- [x] SPF (`v=spf1 include:spf.efwd.spaceship.net ~all`) & DMARC (`v=DMARC1; p=none;`) active.

## 3. Stripe Server-Side Checkout & Webhooks — `COMPLETED`
- [x] Created Live Mode least-privilege restricted key `entiu-global-api-checkout` (`rk_live_***`: Checkout Sessions Write, Customers Write, PaymentIntents Read) and saved as encrypted Cloudflare Worker Secret `STRIPE_SECRET_KEY`.
- [x] Created Live Mode Webhook Endpoint `we_1UgmrmC7Sbnb9mrSCdMw0NiD` (`https://entiu-global-api.agentaiuk90.workers.dev/api/webhooks/stripe`) for `checkout.session.completed`, `checkout.session.expired`, `payment_intent.payment_failed`, `charge.refunded` and saved as encrypted Cloudflare Worker Secret `STRIPE_WEBHOOK_SECRET`.
- [x] Enabled **13 global payment methods** in Stripe Live Mode: Cards, Apple Pay, Google Pay, Revolut Pay, iDEAL | Wero, BLIK, Klarna, Link, Bancontact, EPS, MB WAY, Satispay, Pix (Przelewy24 and SEPA Direct Debit marked Ineligible by Stripe policy).

## 4. Reference Collection & Catalog Scaling — `COMPLETED (60/60 APPROVED)`
- [x] 60 independent 6-page V4 templates across 20 global industries (360 real pages, 480 exclusive assets, 60 verified private ZIPs in `dist/zips/`).

## 5. Backend & Storage Stack — `DEPLOYED LIVE (Workers + D1 @ £0/mo)`
- [x] Deployed `entiu-global-api` (`https://entiu-global-api.agentaiuk90.workers.dev`) on Cloudflare Workers Free Tier + D1 SQLite `entiu-db` (`023bf764-258c-44d7-a0b7-5cf939da0cdd`, 13 tables + `WELCOME10` seeded).
- [ ] Optional: Activate Cloudflare R2 Free Tier (requires payment card on file on Cloudflare) and run the bulk upload command in `docs/ENTIU_DEPLOYMENT_GUIDE.md` to host the 60 private ZIPs from `dist/zips/`.
