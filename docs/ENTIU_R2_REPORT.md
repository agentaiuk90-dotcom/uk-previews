# ENTIU GLOBAL 4.2 — Cloudflare R2 Private Storage & Cost Report

**Date:** 2026-11-28 | **Status:** **`REQUIRES OWNER APPROVAL` (Payment Card Required on Cloudflare Account to Activate Free Tier)**  
**Target Bucket:** `entiu-private-zips` (binding: `ZIPS_BUCKET` in `backend/entiu-worker/wrangler.toml`)

---

## 1. Current State & Honest Blocker Disclosure

- **Local Packaged Inventory:** All **60** verified V4 template ZIP packages exist locally in `dist/zips/ENTIU-*.zip` (**115.96 MB** total, average **1.93 MB/ZIP**; `dist/` is gitignored so paid archives are never exposed in public GitHub Pages).
- **Worker Code Ready:** `backend/entiu-worker/src/index.js` (`GET /api/downloads/:token`) already enforces D1 `download_tokens` verification (7-day expiry, max 10 downloads, `payment_status = 'payment_confirmed'`), sanitizes template IDs, streams `zips/<TID>.zip` directly from `env.ZIPS_BUCKET`, sets `Cache-Control: private, no-store`, and increments `download_count`.
- **Current Runtime Behavior:** Until the owner activates R2 on Cloudflare and uncomments `[[r2_buckets]]` in `wrangler.toml`, `GET /api/downloads/:token` fails safely with HTTP `503` (`"Private R2 storage not yet enabled."`) — never leaking paid files publicly.

---

## 2. Cloudflare R2 Free Tier vs ENTIU Footprint

Cloudflare R2 requires a payment method on file to prevent abuse, but includes a generous **Always-Free Tier** with **$0.00 egress bandwidth fees**:

| Resource | Cloudflare R2 Free Tier (Monthly) | ENTIU 4.2 Current Need (60 ZIPs) | Free Tier Utilization | Overage Rate (If Exceeded) |
| :--- | :---: | :---: | :---: | :---: |
| **Storage** | **10 GB / month** | **0.116 GB** (`115.96 MB`) | **1.16%** | $0.015 / GB-month |
| **Class A Ops** (PUT, LIST, multipart) | **1,000,000 / month** | ~60 PUTs per full catalog release | **0.006%** | $4.50 / million |
| **Class B Ops** (GET, HEAD downloads) | **10,000,000 / month** | ~10 GETs per paid ZIP order | **<0.01%** *(up to 1M orders/mo free)* | $0.36 / million |
| **Data Egress (Bandwidth)** | **Unlimited ($0)** | ~1.93 MB / download | **$0.00** | **$0.00** |

### Scaling Headroom Modeling (Storage Only — Assuming ~1.93 MB Average ZIP)
| Catalog Size | Estimated Private ZIP Storage | Est. Monthly R2 Storage Cost |
| :---: | :---: | :---: |
| **60 Templates (Current)** | **0.12 GB** | **$0.00 / mo** (Free Tier) |
| **500 Templates** | ~0.97 GB | **$0.00 / mo** (Free Tier) |
| **1,000 Templates** | ~1.93 GB | **$0.00 / mo** (Free Tier) |
| **5,000 Templates** | ~9.65 GB | **$0.00 / mo** (Within 10 GB Free Tier) |
| **11,520 Templates** | ~22.2 GB | **~$0.18 / mo** *(12.2 GB above free tier × $0.015)* |

---

## 3. Security Architecture for Private ZIPs

1. **Zero Public Bucket Access:** `r2.dev` public subdomain and custom public domains remain **disabled** on `entiu-private-zips`.
2. **Worker-Gated Streaming Only:** All downloads traverse `entiu-global-api` (`/api/downloads/:token`), verifying:
   - Unpredictable 192-bit hex token (`randomHex(24)`)
   - Associated D1 order has `payment_status = 'payment_confirmed'`
   - `expires_at > datetime('now')` (7 days from webhook issuance)
   - `download_count < max_downloads` (`10`)
3. **Path Traversal Prevention:** `sanitizeTemplateId()` strips all characters outside `[A-Za-z0-9_-]` before reading `zips/${safeTid}.zip`.

---

## 4. Exact Owner Activation Runbook (`REQUIRES OWNER APPROVAL`)

1. In Cloudflare Dashboard → **R2 Object Storage**, add billing card to activate the **Free Tier** ($0/mo within 10 GB / 1M Class A / 10M Class B).
2. Create private bucket & upload all 60 ZIPs:
   ```powershell
   cd C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews\backend\entiu-worker
   npx wrangler r2 bucket create entiu-private-zips
   Get-ChildItem ..\..\dist\zips\*.zip | ForEach-Object {
     npx wrangler r2 object put "entiu-private-zips/zips/$($_.Name)" --file $_.FullName
   }
   ```
3. Uncomment `[[r2_buckets]]` (`binding = "ZIPS_BUCKET"`, `bucket_name = "entiu-private-zips"`) in `backend/entiu-worker/wrangler.toml` and run `npx wrangler deploy`.
4. Test end-to-end with one verified Stripe checkout or temporary D1 test token to confirm HTTP `200` ZIP download + `Content-Disposition: attachment` + `download_count` increment.
