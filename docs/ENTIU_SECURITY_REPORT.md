# ENTIU GLOBAL 4.0 — SECURITY & OWASP AUDIT REPORT

## 1. Current Security Posture (`entiu-global-4.0`)
| Control | Status | Findings & Required Remediation |
| :--- | :---: | :--- |
| **HTTPS / TLS** | `PASS` | Enforced via GitHub Pages / Cloudflare TLS. |
| **No Secrets in Repo** | `PASS` | Verified zero Stripe secret keys, passwords, or private API tokens in repository. |
| **Payment Verification** | `BLOCKED (T-010)` | Static Stripe links cannot verify fulfillment server-side. Must deploy Cloudflare Worker with Stripe Webhook HMAC signature verification & idempotency keys. |
| **Protected ZIP Downloads** | `BLOCKED (T-010)` | Never place paid ZIPs in public GitHub Pages folders. Store exclusively in private Cloudflare R2 bucket served via short-lived (15-min) signed URLs after verified payment. |
| **Client Portal Auth** | `PROTOTYPE` | Current `js/portal.js` is client-side UX state only (localStorage). Do NOT store sensitive PII or paid downloads behind localStorage; migrate to server-side HTTPOnly Secure SameSite cookies + Argon2/PBKDF2 in D1. |
| **Cookie Consent** | `PASS` | `js/consent.js` enforces opt-in before optional analytics/marketing scripts load. |
| **Security Headers** | `RECOMMENDED` | Deploy `_headers` on Cloudflare Pages: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, and strict `Content-Security-Policy`. |
| **Backup & Recovery** | `PASS (Code)` | Immutable Git tag `backup-pre-v4-main` verified (`docs/ENTIU_ROLLBACK_GUIDE.md`). Database backup policy will be added upon D1 deployment. |
