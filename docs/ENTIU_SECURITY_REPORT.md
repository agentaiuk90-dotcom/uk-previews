# ENTIU GLOBAL 4.0 — SECURITY & OWASP AUDIT REPORT

## 1. Current Security Posture (`entiu-global-4.0`)
| Control | Status | Findings & Required Remediation |
| :--- | :---: | :--- |
| **HTTPS / TLS** | `PASS` | Enforced via GitHub Pages / Cloudflare TLS. |
| **No Secrets in Repo** | `PASS` | Verified zero Stripe secret keys, passwords, or private API tokens in repository. |
| **Payment Verification** | `HARDENED / READY (T-010)` | Static Stripe links on GitHub Pages cannot verify fulfillment server-side; `backend/entiu-worker/src/index.js` implements constant-time Stripe Webhook HMAC-SHA256 verification (300s replay window, multi-`=` suffix rejection), `stripe_events` idempotency, pre-Stripe coupon/quantity validation, and server-side GBP minor-unit `WELCOME10` math (`32/32` `node --test` unit checks pass). Deploy once live secrets are provisioned (`T-010`). |
| **Protected ZIP Downloads** | `READY / GITIGNORED (T-010)` | All `60` verified private template ZIPs live strictly in gitignored `dist/zips/` (`0` tracked in Git) for upload to private Cloudflare R2; Worker enforces paid order status, 7-day token expiry, and `max_downloads` limits before streaming R2 objects. |
| **Client Portal Auth & RBAC** | `BACKEND TESTED / STATIC UX` | Frontend `js/portal.js` remains non-sensitive UX state; `backend/entiu-worker/src/index.js` implements 100k-iteration PBKDF2-SHA256 password hashing with random 16-byte salts, HTTPOnly Secure SameSite cookies, 11-role D1 schema constraint, and 5-role `ADMIN_ROLES` gate (`32/32` `node --test` unit checks pass). |
| **Cookie Consent** | `PASS` | `js/consent.js` enforces opt-in before optional analytics/marketing scripts load. |
| **Security Headers** | `RECOMMENDED` | Deploy `_headers` on Cloudflare Pages: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, and strict `Content-Security-Policy`. |
| **Backup & Recovery** | `PASS (Code)` | Immutable Git tag `backup-pre-v4-main` verified (`docs/ENTIU_ROLLBACK_GUIDE.md`). Database backup policy will be added upon D1 deployment. |
