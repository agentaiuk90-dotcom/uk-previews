# ENTIU GLOBAL 4.0 — OWNER ACTIONS & BLOCKERS

This document lists ONLY the items that strictly require owner credentials, legal entity details, DNS changes, or financial approval. All other engineering, design, QA, and documentation tasks continue uninterrupted.

## 1. Seller Legal Entity Details (Required Before Global Legal Launch)
To finalize the `DRAFT` legal documents (`legal/terms.html`, `legal/privacy.html`, `legal/refunds.html`, `legal/company.html`), please provide:
- [ ] Full Legal Company / Sole Trader Name
- [ ] Registered Business Address & Country of Registration
- [ ] Company Registration Number (e.g. KRS / CEIDG / Companies House)
- [ ] Tax ID / VAT / NIP Number (if applicable)
- [ ] Legal review sign-off for target markets (EU/PL/DE/UK/US)

## 2. Professional Domain Email (`@entiu.store`) — `BLOCKED (DNS/MX)`
Currently `agentaiuk90@gmail.com` is used publicly. Recommended £0/month solution:
- [ ] Enable **Cloudflare Email Routing** (free) on `entiu.store` DNS to create aliases forwarding to your inbox:
  - `hello@entiu.store`
  - `support@entiu.store`
  - `billing@entiu.store`
  - `legal@entiu.store`
  - `security@entiu.store`
- [ ] Add SPF, DKIM, and DMARC records (and SMTP sender such as Resend/Postmark free tier for automated transactional emails).

## 3. Stripe Server-Side Checkout & Webhooks — `BLOCKED (API Secret)`
- [ ] Provide/set `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` in Cloudflare Workers (or chosen backend) so payments use **Stripe Checkout Sessions** (with server-generated Order IDs, real multi-currency support, promo codes, and webhook-verified fulfillment) instead of static GBP payment links.
- [ ] Confirm which local payment methods are enabled in your Stripe Dashboard (BLIK, Przelewy24, Apple Pay, Google Pay, SEPA, iDEAL).

## 4. Reference Collection Approval (Gate Before Mass Scaling)
- [ ] Review **Batch 1 (3 multipage 6+ page templates)** built in Session 1, then approve expansion to the full **30-template Reference Collection** before any scaling to 100 / 500 / 11,520 templates.

## 5. Backend & Storage Stack Approval (For Client Portal + Protected ZIPs)
- [ ] Confirm preferred low-cost scalable backend stack (Recommendation: **Cloudflare Pages + Workers + D1 SQLite + R2 Object Storage** — $0/month free tier up to thousands of users, private signed URLs for ZIP downloads, zero idle server cost).
