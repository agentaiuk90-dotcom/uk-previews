# ENTIU GLOBAL 4.0 — AUDIT REPORT (SESSION 1)

**Date:** 2026-11-27  
**Branch:** `entiu-global-4.0` (Backup tag: `backup-pre-v4-main`)  
**Repository:** `C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews`  
**Production URL:** `https://entiu.store`  
**Audit Tool:** `tools/audit_repo.py`

---

## 1. Executive Summary (Verified Facts Only)

| Area | Current Production State | Severity | Status |
| :--- | :--- | :---: | :--- |
| **Template Catalog ("11,520")** | Only **6 distinct Hero code branches**, **38 unique Unsplash photos** (reused ~303× each), **1 page per template** (one-page only, 0 real subpages). | **P0 / CRITICAL** | `REBUILD REQUIRED` |
| **Brand Hygiene (`LocalWeb UK`)** | Legacy `LocalWeb UK` strings remain in `index.html` (3×), `preview.html` (1×), `js/engine.js` (1×). | **P0** | `IN PROGRESS` |
| **Fake Social Proof / Schema** | Unverified `AggregateRating` (`4.9`, `142` reviews) in `index.html` JSON-LD (2×) and hardcoded demo reviews without demo disclaimers. | **P0** | `IN PROGRESS` |
| **Legal & Compliance** | Missing `terms`, `privacy`, `cookies`, `refunds`, `license`, `company` pages; missing functional Cookie Consent Manager; missing Seller legal entity details. | **P0** | `IN PROGRESS` / `BLOCKED (Seller Info)` |
| **Email Credibility** | Public Gmail (`agentaiuk90@gmail.com`) hardcoded in 5 files instead of `@entiu.store` domain mailboxes. | **P1** | `BLOCKED (MX/DNS)` |
| **UK / `.co.uk` Restrictions** | `.co.uk` hardcoded 45× across `index.html`, `catalogue.html`, `js/chat-widget.js`, `js/engine.js`. | **P0** | `IN PROGRESS` |
| **SEO Doorway Pages** | `200` near-identical city doorway pages in `seo/` (~10.2 KB each, city-swap only) + `111` outreach folders at root. | **P1** | `AUDIT COMPLETE` |
| **Checkout & Payments** | Static Stripe GBP fallback links (`£15` / `£60`), `UK-00001` hardcoded placeholder, no server-side order ID or webhook fulfillment verified. | **P0** | `BLOCKED (Stripe API Key)` |
| **Client Portal & Accounts** | Local prototype created (`js/portal.js`), no real backend auth/database/protected ZIP downloads yet. | **P1** | `ARCHITECTURE PHASE` |

---

## 2. Detailed Issue Register

| ID | Location | Description | Root Cause | Priority | Business Impact | Remediation | Status |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| **AUD-001** | `js/engine.js` | Claimed 11,520 layouts are procedural combinations of 6 Hero templates and 38 reused Unsplash URLs (303.2× reuse), 1 page each. | Procedural single-page generator built for rapid MVP. | **P0** | Low perceived quality (3/10), violates ZERO DUPLICATES & 6+ pages standard. | Build **ENTIU Creative Engine v4**, **Unique Design Engine**, **Asset Registry**, and 30 Reference Multipage Templates (6+ pages each, unique photography). | `IN PROGRESS` |
| **AUD-002** | `index.html`, `preview.html`, `js/engine.js` | Residual `LocalWeb UK` branding in `<title>`, JSON-LD, OG tags. | Incomplete rebrand from LocalWeb UK to ENTIU. | **P0** | Breaks global tech brand positioning. | Replace all core references with **ENTIU (`entiu.store`)**. | `IN PROGRESS` |
| **AUD-003** | `index.html` | Hardcoded `AggregateRating` (4.9 / 142 reviews) in JSON-LD without verified customer review system. | Legacy SEO snippet. | **P0** | Google Search spam penalty & consumer trust/legal risk. | Remove fake `AggregateRating` immediately. | `IN PROGRESS` |
| **AUD-004** | `legal/*` (missing) | No Terms, Privacy Policy, Cookie Policy, Refund Policy, License, or Company Info pages. | Not created in MVP. | **P0** | Non-compliant with EU/UK/Global e-commerce & GDPR law. | Create clearly marked `DRAFT` legal pages + working Cookie Consent Manager (`js/consent.js`) + list required Seller entity data in `ENTIU_OWNER_ACTIONS.md`. | `IN PROGRESS` |
| **AUD-005** | `index.html`, `catalogue.html`, `js/chat-widget.js` | Forms and domain checker default to `.co.uk` and UK cities/postcodes. | UK-only MVP origin. | **P0** | Excludes global customers (US, EU, PL, DE, JP, BR, UAE, etc.). | Generalize all forms and domain fields to international TLDs (`.com`, `.pl`, `.de`, `.es`, `.fr`, `.co.uk`, etc.). | `IN PROGRESS` |
| **AUD-006** | `seo/*` (200 dirs) | 200 UK city/trade doorway pages (~10.2–10.3 KB each) differing mainly by city name. | Automated local SEO generation. | **P1** | Doorway page risk under Google Helpful Content / Spam policies. | Audit & mark low-value duplicates `noindex` or consolidate into high-value regional hubs. | `TODO` |
| **AUD-007** | `js/cart.js` | Client-side order references (`UK-00001`), static Stripe GBP fallback links, no server-side payment verification or protected ZIP delivery. | Static GitHub Pages hosting without live backend secrets. | **P0** | Manual fulfillment risk, currency mismatch vs Stripe GBP. | Deploy authenticated backend / Cloudflare Worker with Stripe Checkout Sessions, Webhook verification, server-generated unique Order IDs, and expiring ZIP URLs. | `BLOCKED (Stripe Secret)` |
| **AUD-008** | Core HTML/JS | Public `agentaiuk90@gmail.com` used for contact and FormSubmit. | No custom domain MX/SMTP configured yet. | **P1** | Unprofessional appearance for a global brand. | Configure Cloudflare Email Routing / Workspace aliases (`hello@entiu.store`, `support@entiu.store`, `legal@entiu.store`). | `BLOCKED (Owner DNS)` |
