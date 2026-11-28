# ENTIU GLOBAL 4.2 — Authentication, Session Security & Isolation Report

**Date:** 2026-11-28  
**Component:** `backend/entiu-worker/src/index.js`, `backend/entiu-worker/schema.sql`  
**Verification Status:** `48/48` automated `node --test` checks passing (`0` failed)

---

## 1. Implemented Authentication Architecture

| Control | Implementation | Verification |
| :--- | :--- | :---: |
| **Password Hashing** | PBKDF2-SHA256 (`100,000` iterations, `256`-bit derived key) with unique `16`-byte cryptographically random hex salt per user | `PASS` |
| **Session Storage** | `32`-byte random hex session token; only `SHA-256(token)` is persisted in Cloudflare D1 `sessions` table (`14`-day expiry, `ip_hint`, `user_agent`) | `PASS` |
| **Session Cookies** | `entiu_sid=<64-hex>; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=1209600`; cleared with `Max-Age=0` on logout & password reset | `PASS` |
| **Logout Invalidation** | `POST /api/auth/logout` deletes current session hash from D1 immediately and clears `entiu_sid` cookie; subsequent `/api/me` returns `401` | `PASS` |
| **Session Management** | `GET /api/auth/sessions` returns sanitized `12`-char hash prefixes only (never raw token or full hash); `DELETE /api/auth/sessions/:prefix` scopes strictly to `WHERE user_id = ?` | `PASS` |
| **Password Reset Lifecycle** | `POST /api/auth/request-reset` writes `SHA-256` token hash to `password_resets` (`1`-hour expiry, single-use); `POST /api/auth/reset-password` re-hashes password with fresh salt, marks token `used = 1`, and invalidates all active sessions for that user | `PASS` |
| **Email Verification** | Registration seeds `email_verifications` (`24`-hour expiry); `POST /api/auth/verify-email` validates token hash, marks `users.email_verified = 1`, and prevents token reuse | `PASS` |
| **Two-Account Isolation** | All user-scoped endpoints (`/api/me`, `/api/gdpr/export`, `/api/auth/sessions`, `DELETE /api/auth/sessions/:prefix`, `/api/gdpr/delete-request`) bind strictly to authenticated `user.id` | `PASS` |
| **Mass-Assignment Protection** | `PATCH /api/me` allows only `full_name`, `company_name`, `city`, `country_code`, `locale`, `currency` with strict string/ISO validation; `role`, `email`, `email_verified`, and `mfa_enabled` are never writable by customers | `PASS` |
| **Admin RBAC & MFA Gate** | 11-role D1 `CHECK` constraint; 5 roles (`owner`, `super_admin`, `admin`, `support`, `finance`) on `/api/admin/{overview,orders,users,tickets}`; 4 roles (`owner`, `super_admin`, `admin`, `content_manager`) on `/api/admin/translations/:locale`; accounts with `mfa_enabled = 1` enforce MFA header verification (`X-MFA-Verified` / `X-MFA-Code`) | `PASS` |

---

## 2. Database Schema Extensions (`schema.sql`)

Four new D1 tables were added (`CREATE TABLE IF NOT EXISTS`) bringing the schema to **17 authoritative tables**:
1. `password_resets (token_hash, user_id, expires_at, used, created_at)`
2. `email_verifications (token_hash, user_id, expires_at, used, created_at)`
3. `translation_overrides (locale, key, value, updated_by, updated_at)`
4. `gdpr_requests (id, user_id, request_type, status, created_at)`

---

## 3. Honest Limitations & Pending Production Actions

- **Live D1 Migration & Worker Redeploy:** Updated `schema.sql` and `src/index.js` are verified locally via Node SQLite D1 harness (`48/48` tests pass). Applying the 4 new `CREATE TABLE IF NOT EXISTS` statements and redeploying the Worker to Cloudflare (`wrangler d1 execute` + `wrangler deploy`) requires owner Cloudflare credentials.
- **Transactional Email Delivery:** `request-reset` and `verify-email` persist hashed single-use tokens in D1 and audit logs. Production outbound email dispatch (e.g., Cloudflare Email Workers / Resend / Postmark) is intentionally not mocked and must be connected before public launch.
- **TOTP Secret Enrollment:** MFA enforcement checks `users.mfa_enabled = 1` and validates the MFA verification header on protected Admin endpoints. Full RFC 6238 TOTP secret enrollment + recovery code generation is recommended prior to onboarding multi-staff admin teams.
- **Rate Limiting:** Cloudflare WAF / Turnstile rate limiting on `/api/auth/login` and `/api/auth/request-reset` should be enabled at the Cloudflare edge zone level.
