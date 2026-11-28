# ENTIU GLOBAL 4.2 — Stripe Live Payments & Security Report

**Date:** 2026-11-28 | **Mode:** **Stripe Live Mode (Active)**  
**Checkout Endpoint:** `POST https://entiu-global-api.agentaiuk90.workers.dev/api/checkout`  
**Webhook Endpoint:** `POST https://entiu-global-api.agentaiuk90.workers.dev/api/webhooks/stripe` (`we_1UgmrmC7Sbnb9mrSCdMw0NiD`)

---

## 1. Live Configuration & Least-Privilege Security

| Component | Verified Configuration | Security Property |
| :--- | :--- | :--- |
| **API Key** | Least-privilege Restricted Key `entiu-global-api-checkout` (`rk_live_***`), stored strictly as encrypted Cloudflare Worker Secret `STRIPE_SECRET_KEY` | Scoped only to Checkout Sessions (Write), Customers (Write), PaymentIntents (Read); never committed to Git; cannot issue arbitrary payouts or alter account settings. |
| **Webhook Endpoint** | `we_1UgmrmC7Sbnb9mrSCdMw0NiD` listening to `checkout.session.completed`, `checkout.session.expired`, `payment_intent.payment_failed`, `charge.refunded`; secret stored as `STRIPE_WEBHOOK_SECRET` | Verified via constant-time **HMAC-SHA256** (`verifyStripeSignature`) with strict **300-second replay window** (`ageSec > 300` rejected with HTTP `400`). |
| **Webhook Idempotency** | D1 table `stripe_events (event_id PRIMARY KEY)` | Duplicate Stripe event deliveries return `{ received: true, duplicate: true }` (`200`) without double-issuing download tokens or corrupting order status. |
| **Authoritative Pricing** | Hardcoded server-side in `backend/entiu-worker/src/index.js`: `zip = 1500` pence (`£15.00`), `turnkey = 6000` pence (`£60.00`) | Client-supplied prices are completely ignored; quantities validated as finite integers (`1..20`); template codes regex-validated (`^(?:ENTIU-[A-Z0-9]+-00[1-3]|UK-\d{5})$`). |
| **Coupon Enforcement** | D1 `coupons` table pre-seeded with `WELCOME10` (`10%`, `first_order_only = 1`) | Server verifies no prior `payment_confirmed` / `paid` order exists for the email or authenticated `user_id` before applying `-10%`. |
| **Order Identifiers** | Server-generated `ENT-YYYYMMDD-<6-HEX>` passed as Stripe `client_reference_id` | Eliminates legacy client-side `UK-00001` placeholder collisions. |

---

## 2. Active Payment Methods (13 Live Methods Verified)

| # | Payment Method | Regional Reach | Live Account Status |
| :---: | :--- | :--- | :---: |
| 1 | **Cards** (Visa, Mastercard, Amex, etc.) | Global | **ACTIVE** |
| 2 | **Apple Pay** | Global (iOS / Safari) | **ACTIVE** |
| 3 | **Google Pay** | Global (Android / Chrome) | **ACTIVE** |
| 4 | **Link** | Global (Stripe 1-click checkout) | **ACTIVE** |
| 5 | **Revolut Pay** | UK / EEA | **ACTIVE** |
| 6 | **Klarna** | UK / US / EU / Nordics / AU | **ACTIVE** |
| 7 | **BLIK** | Poland (`PL`) | **ACTIVE** |
| 8 | **iDEAL \| Wero** | Netherlands (`NL`) / EU | **ACTIVE** |
| 9 | **Bancontact** | Belgium (`BE`) | **ACTIVE** |
| 10 | **EPS** | Austria (`AT`) | **ACTIVE** |
| 11 | **MB WAY** | Portugal (`PT`) | **ACTIVE** |
| 12 | **Satispay** | Italy (`IT`) | **ACTIVE** |
| 13 | **Pix** | Brazil (`BR`, subject to currency eligibility) | **ACTIVE** |
| — | *Przelewy24 (P24)* | Poland | *Ineligible per Stripe account policy* |
| — | *SEPA Direct Debit* | Eurozone | *Ineligible per Stripe account policy* |

---

## 3. Settlement Currency & Future Multi-Currency Path

- **Current Live Settlement:** Authoritative Worker Checkout Sessions currently settle in **`GBP`** (`1500` / `6000` pence), while the storefront transparently displays 33 FX-aligned currencies (`js/global-matrix.js`, `GBP -> PLN = 5.3497`, all within `±3.0%` drift) with explicit GBP settlement disclosure.
- **Note on Local Payment Methods & Currency Matching:** Several local payment methods (e.g., **BLIK** requires `PLN`; **iDEAL**, **Bancontact**, **EPS**, **MB WAY**, **Satispay** require `EUR`; **Pix** requires `BRL`) only appear inside Stripe Checkout when the session currency matches that payment method's supported currency.
- **Recommended Next Upgrade (`REQUIRES OWNER APPROVAL`):** Enable server-side currency-validated Stripe Checkout Sessions for `PLN`, `EUR`, `USD` (using authoritative minor-unit price tables synchronized with `GBP -> PLN = 5.3497`) so Polish buyers see **BLIK** and Eurozone buyers see **iDEAL / Bancontact / EPS / MB WAY / Satispay** natively at Stripe Checkout.

---

## 4. Automated Test Coverage & Remaining Webhook Handlers

- **Verified Tests (`backend/entiu-worker/tests/`):** `checkout-pricing.test.js`, `webhook-signature.test.js`, `webhook-idempotency.test.js`, and `adversarial-security.test.js` verify malformed payloads, price tampering attempts, replay timestamps (`>300s`), bad signatures, duplicate events, and first-order coupon abuse.
- **Honest Implementation Note:** Currently `backend/entiu-worker/src/index.js` processes `checkout.session.completed` to update `orders` (`payment_confirmed`, `fulfillment_status = 'ready'`) and issue `download_tokens`. While `checkout.session.expired`, `payment_intent.payment_failed`, and `charge.refunded` are registered on Stripe endpoint `we_1UgmrmC7Sbnb9mrSCdMw0NiD` and logged into `stripe_events`, explicit D1 status transitions for `charge.refunded` (revoking active `download_tokens` and marking `payment_status = 'refunded'`) and `payment_intent.payment_failed` should be wired into the Worker handler in the next backend release.
- **Legacy Fallback Note:** `js/cart.js` still holds static fallback URLs (`PAY_LINKS`) if the Worker API is unreachable; once production checkout telemetry confirms 100% Worker stability, static fallback links should be retired completely.
