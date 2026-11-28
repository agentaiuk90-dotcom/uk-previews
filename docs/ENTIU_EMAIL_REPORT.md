# ENTIU GLOBAL 4.2 — Email Infrastructure & 18-Template Transactional Spec

**Date:** 2026-11-28 | **Domain:** `entiu.store`  
**Inbound Routing Status:** **VERIFIED LIVE (Spaceship Free Forwarding)**  
**Outbound Transactional SMTP / DKIM API Status:** **`REQUIRES OWNER APPROVAL` (Provider Selection Pending)**

---

## 1. Verified Inbound Email Architecture (`@entiu.store`)

All public Gmail addresses (`agentaiuk90@gmail.com`) were removed from customer-facing storefront surfaces and replaced with role-based `@entiu.store` domain mailboxes routed via Spaceship Free Email Forwarding:

| Address | Function | Forwarding Target | DNS / Routing Status |
| :--- | :--- | :--- | :---: |
| `hello@entiu.store` | General inquiries & brand contact (`Organization` JSON-LD) | `agentaiuk90@gmail.com` | **VERIFIED LIVE** |
| `support@entiu.store` | Customer technical support & ticket follow-ups | `agentaiuk90@gmail.com` | **VERIFIED LIVE** |
| `sales@entiu.store` | Agency & commercial inquiries | `agentaiuk90@gmail.com` | **VERIFIED LIVE** |
| `billing@entiu.store` | Invoices, receipts, refunds & Stripe correspondence | `agentaiuk90@gmail.com` | **VERIFIED LIVE** |
| `legal@entiu.store` | GDPR/RODO requests, DMCA, licensing & compliance | `agentaiuk90@gmail.com` | **VERIFIED LIVE** |
| `security@entiu.store` | Responsible disclosure & account security reports | `agentaiuk90@gmail.com` | **VERIFIED LIVE** |

### DNS Authentication Records (Current State)
- **MX Records:** Active on Spaceship Email Forwarding.
- **SPF Record:** `v=spf1 include:spf.efwd.spaceship.net ~all` — **ACTIVE**.
- **DMARC Record:** `v=DMARC1; p=none;` — **ACTIVE** *(monitoring policy; recommend tightening to `p=quarantine` with `rua=mailto:security@entiu.store` only after outbound DKIM is live and verified)*.
- **DKIM (Outbound Transactional):** **NOT YET CONFIGURED** — requires owner selection of an outbound transactional API provider.

---

## 2. Outbound Transactional Email Gap & Provider Options (`REQUIRES OWNER APPROVAL`)

Spaceship Email Forwarding handles **inbound** mail only; it does not provide an authenticated REST API or DKIM-signed SMTP relay for automated Worker emails (email verification, password resets, ZIP download delivery, order receipts).

| Provider Option | Free Tier Allowance | Worker Compatibility | DNS Setup Required | Estimated Paid Tier (At Scale) |
| :--- | :--- | :---: | :--- | :--- |
| **Resend (Recommended)** | 3,000 emails/mo (100/day), 1 domain | Native `fetch()` REST API (zero SMTP sockets needed in Workers) | 1 SPF include + 3 DKIM CNAMEs | $20/mo (50k emails) |
| **Postmark** | 100 emails/mo (Developer test) | Native `fetch()` REST API, industry-leading transactional deliverability | DKIM TXT + Return-Path CNAME | $15/mo (10k emails) |
| **Brevo / Mailgun** | 300 emails/day (Brevo) | Native `fetch()` REST API | SPF + DKIM TXT | ~$9–$35/mo |

### Activation Steps Once Owner Approves Provider
1. Verify `entiu.store` (or dedicated subdomain `mail.entiu.store` to isolate sender reputation) with provider DKIM + SPF records in Spaceship DNS.
2. Store API key via `npx wrangler secret put EMAIL_API_KEY` (never committed to Git).
3. Wire Worker `sendTransactionalEmail(env, templateId, locale, to, vars)` inside `/api/auth/register`, `/api/auth/request-reset`, `/api/auth/verify-email`, `/api/webhooks/stripe`, and `/api/tickets`.
4. Verify live inbox placement + SPF/DKIM/DMARC `PASS` headers on Gmail, Outlook, and Apple iCloud before moving DMARC from `p=none` to `p=quarantine`.

---

## 3. Complete 18 Multilingual Transactional Email Templates Specification

All 18 transactional emails must dispatch in the customer's `users.locale` (34 locales supported via `locales/*.json` keys + RTL `<html dir="rtl">` wrapper for `ar` and `he`), with `ltr-keep` isolation around order IDs, amounts, URLs, and dates:

| # | Template ID | Trigger Event | Sender Identity | Required Dynamic Variables |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `welcome_account` | `POST /api/auth/register` | `hello@entiu.store` | `full_name`, `promo_code` (`WELCOME10`), `portal_url` |
| 2 | `email_verification` | Register / resend (`email_verifications`, 24h TTL) | `security@entiu.store` | `verify_url`, `expires_hours` (`24`) |
| 3 | `password_reset` | `POST /api/auth/request-reset` (`password_resets`, 1h TTL) | `security@entiu.store` | `reset_url`, `expires_minutes` (`60`), `ip_hint` |
| 4 | `order_confirmation` | Checkout session created / order logged | `billing@entiu.store` | `order_id`, `items_list`, `total_formatted`, `currency` |
| 5 | `payment_confirmed` | Stripe `checkout.session.completed` | `billing@entiu.store` | `order_id`, `amount_paid_gbp`, `payment_date`, `portal_url` |
| 6 | `payment_failed_retry` | Stripe `payment_intent.payment_failed` | `billing@entiu.store` | `order_id`, `retry_checkout_url`, `support_email` |
| 7 | `fulfillment_status_update` | Admin/system updates `orders.fulfillment_status` | `support@entiu.store` | `order_id`, `new_status`, `notes`, `portal_url` |
| 8 | `business_brief_request` | Turnkey order missing logo/copy/domain brief | `support@entiu.store` | `order_id`, `template_id`, `brief_form_url` |
| 9 | `zip_delivery_link` | `download_tokens` issued after payment confirmed | `billing@entiu.store` | `order_id`, `template_id`, `download_url`, `expires_at` (7d), `max_downloads` (10) |
| 10 | `website_published` | Turnkey site passes QA & goes live on HTTPS | `hello@entiu.store` | `order_id`, `live_domain_url`, `ssl_status`, `portal_url` |
| 11 | `invoice_issued` | Invoice generated (after Seller Entity finalized) | `billing@entiu.store` | `invoice_number`, `order_id`, `tax_breakdown`, `pdf_url` |
| 12 | `credit_note_issued` | Invoice correction / partial or full reversal | `billing@entiu.store` | `credit_note_number`, `original_invoice`, `amount` |
| 13 | `refund_processed` | Stripe `charge.refunded` webhook | `billing@entiu.store` | `order_id`, `refund_amount`, `expected_bank_days` |
| 14 | `subscription_renewal_reminder` | 30 days & 7 days before Turnkey `current_period_end` | `billing@entiu.store` | `domain_name`, `renewal_date`, `renewal_price`, `manage_url` |
| 15 | `domain_expiry_notice` | 30d / 14d / 3d before `domains.expires_at` | `support@entiu.store` | `domain_name`, `expires_at`, `renewal_action_url` |
| 16 | `hosting_expiry_notice` | Turnkey hosting entering `grace_period` | `support@entiu.store` | `domain_name`, `grace_end_date`, `reactivate_url` |
| 17 | `support_ticket_reply` | Support agent responds to D1 `tickets` record | `support@entiu.store` | `ticket_id`, `subject`, `reply_excerpt`, `portal_ticket_url` |
| 18 | `subscription_cancelled` | Customer cancels Turnkey auto-renewal | `billing@entiu.store` | `order_id`, `domain_name`, `service_end_date`, `export_zip_info` |
