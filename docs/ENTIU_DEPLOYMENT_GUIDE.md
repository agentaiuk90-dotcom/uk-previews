# ENTIU GLOBAL 4.0 — DATABASE SCHEMA & DEPLOYMENT GUIDE

## 1. Authoritative Database Schema (`backend/entiu-worker/schema.sql`)
13 normalized relational tables verified against SQLite/Cloudflare D1:
- `users`, `sessions` (PBKDF2-SHA256 + HTTPOnly cookies + 11 RBAC roles)
- `coupons` (pre-seeded with `WELCOME10` -10% first-order discount)
- `orders`, `order_items`, `stripe_events` (idempotent webhook log)
- `download_tokens` (7-day expiring tokens pointing to private Cloudflare R2 ZIP objects)
- `subscriptions`, `domains`
- `tickets`, `legal_acceptances`, `affiliates`, `audit_logs`

## 2. Backend Unit Verification (Pre-Deploy)
Run the zero-dependency Cloudflare Worker automated test suite (`32` tests across `5` suites covering PBKDF2-SHA256 auth, Stripe HMAC-SHA256 webhook signature & replay window, D1 idempotency, 11-role RBAC, and server-side `WELCOME10` `-10%` pricing):
```powershell
Set-Location C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews\backend\entiu-worker
npm.cmd test
```

## 3. Production Deployment Steps (Cloudflare Free/Low-Cost Stack)
```powershell
cd C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews\backend\entiu-worker
npx wrangler d1 create entiu-db
npx wrangler d1 execute entiu-db --file=./schema.sql --remote
npx wrangler r2 bucket create entiu-private-zips
# Upload the 60 verified private ZIPs to R2:
Get-ChildItem ..\..\dist\zips\*.zip | ForEach-Object { npx wrangler r2 object put "entiu-private-zips/zips/$($_.Name)" --file $_.FullName }
# Set Stripe secrets (never commit to Git):
npx wrangler secret put STRIPE_SECRET_KEY
npx wrangler secret put STRIPE_WEBHOOK_SECRET
npx wrangler deploy
```

## 4. Transactional Email Templates (18 Multilingual Templates — Section 93)
All transactional emails send from verified `@entiu.store` identities (`hello@entiu.store`, `support@entiu.store`, `billing@entiu.store`, `legal@entiu.store`):
1. Welcome & Account Created (`WELCOME10`), 2. Email Verification, 3. Password Reset, 4. Order Confirmation, 5. Payment Confirmed, 6. Payment Failed Retry, 7. Fulfillment Status Update, 8. Request for Business Brief Info, 9. Protected ZIP Delivery Link, 10. Live Website Published, 11. Invoice Issued, 12. Credit Note / Correction, 13. Refund Processed, 14. Subscription Renewal Reminder (30d/7d), 15. Domain Expiry Notice, 16. Hosting Expiry Notice, 17. Support Ticket Reply, 18. Subscription Cancelled Confirmation.
