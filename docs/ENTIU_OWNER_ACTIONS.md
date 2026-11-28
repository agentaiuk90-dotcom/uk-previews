# ENTIU GLOBAL 4.2 — Owner Actions Required (`YELLOW` → `GREEN`)

Updated: `2026-11-28`

Everything engineered in ENTIU Global 4.2 (34-language Engine, 1,122-transition matrix, RTL, 33-currency parity, 60 templates / 360 pages / 480 licenses, live Cloudflare Worker + 17-table D1 Auth/Portal/Admin, 34 regional hubs, 18 legal drafts, cleaned SEO) is **complete and verified**.

To transition commercial launch status from **`YELLOW — OWNER ACTIONS REQUIRED`** to **`GREEN — READY FOR PAID MARKETING`**, complete the following **4 owner-only steps**:

---

## 1. Seller Legal Entity Details (P0 Legal Blocker — Section 32)
The 18 legal pages in `legal/*.html` are intentionally marked **`DRAFT`** until official seller identification is supplied and reviewed by legal counsel:
- [ ] Official legal business name (company or sole trader)
- [ ] Registered office / business street address & country
- [ ] Official registry number (CEIDG / KRS / Companies House)
- [ ] Tax ID / NIP / VAT number (and EU VAT OSS status if applicable)
- [ ] Official legal contact email (recommended: `legal@entiu.store`) & privacy officer / GDPR contact (`privacy@entiu.store`)
- [ ] Governing law jurisdiction (e.g., Poland / UK) & consumer ADR/ODR link confirmation
- [ ] Independent lawyer review of the 18 `legal/*.html` drafts → remove `DRAFT` banners

## 2. Cloudflare R2 Activation & Private ZIP Upload (P0 Fulfilment Blocker)
- All 60 private template ZIPs (`115.96 MB` total, including `LICENSE.txt` & `ATTRIBUTIONS.md`) are already built and verified in gitignored `dist/zips/`.
- Cloudflare R2 Always-Free Tier is **£0/month** up to `10 GB` storage, `1M` Class A ops, `10M` Class B ops, and **$0 egress**, but Cloudflare requires a payment card on file before creating an R2 bucket.
- [ ] Add payment card in Cloudflare Dashboard → enable R2
- [ ] Create bucket `entiu-private-zips`
- [ ] Uncomment `[[r2_buckets]]` in `backend/entiu-worker/wrangler.toml` & redeploy `entiu-global-api`
- [ ] Upload all 60 ZIPs from `dist/zips/` into `entiu-private-zips` and verify `/api/downloads/:token` end-to-end

## 3. Outbound Transactional Email Provider (P1 Operational Blocker)
- Inbound `@entiu.store` forwarding (6 aliases on Spaceship) is already active.
- Automated outbound emails (email verification, password reset, order receipt, download token link) require an authenticated SMTP/API sender with DKIM on `entiu.store`.
- [ ] Choose and approve provider (e.g., **Resend** Free Tier: 3,000 emails/mo, or **Postmark** Free Dev / £12/mo)
- [ ] Add provider DKIM/Return-Path DNS records in Spaceship DNS
- [ ] Store API key as Cloudflare Worker secret (`RESEND_API_KEY` or `POSTMARK_TOKEN`)
- [ ] Send live test receipt, verification, and password reset email

## 4. Post-Deploy Webmaster & Payment Polish (P1 Growth)
- [ ] Open Google Search Console → submit `https://entiu.store/sitemap.xml` (`104` URLs)
- [ ] Open Bing Webmaster Tools → import from GSC and submit `https://entiu.store/sitemap.xml`
- [ ] Decide whether to keep GBP settlement on Stripe (current live default) or enable multi-currency presentment (PLN/EUR/USD) to unlock additional local payment methods (e.g., BLIK/P24 in PLN, iDEAL/Bancontact in EUR)
- [ ] Enroll Owner Admin account in MFA inside `https://entiu.store/admin.html`
- [ ] Do **NOT** start paid ads until Steps 1–3 are complete and status is upgraded to `GREEN`.
