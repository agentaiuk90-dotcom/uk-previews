# ENTIU GLOBAL 4.2 — Search Console & Bing Webmaster Setup Report

**Date:** 2026-11-28 | **Property:** `https://entiu.store`  
**Live GSC / Bing Traffic, Impressions & Index Coverage:** **`NOT VERIFIED`** *(requires post-deploy verification by owner in live dashboards)*

---

## 1. Verified Repository Readiness (On-Disk Evidence)

| Verification Artifact | Verified Location | Value / Details | Repo Status |
| :--- | :--- | :--- | :---: |
| **Google HTML Meta Verification** | `index.html` (line 10) | `<meta name="google-site-verification" content="N8eJ65HmeZSw7SM4ZZihPMUfAXe3wSKeJMoEYEIn_RQ" />` | **PRESENT** |
| **Google HTML File Verification** | `googledf19aedd5e739935.html` | `google-site-verification: googledf19aedd5e739935.html` | **PRESENT** |
| **Sitemap Declaration** | `robots.txt` (line 3) | `Sitemap: https://entiu.store/sitemap.xml` | **PRESENT** |
| **XML Sitemap** | `sitemap.xml` | **104** clean canonical URLs (4 core + 34 regional hubs + 60 products + 6 blog) | **VERIFIED** |
| **Bing Site Verification** | `index.html` / `BingSiteAuth.xml` | Not yet added | **PENDING OWNER** |

---

## 2. Google Search Console (GSC) Post-Deploy Checklist (`REQUIRES OWNER ACTION`)

Complete immediately after merging ENTIU 4.2 to live `https://entiu.store`:

1. **Verify Domain Property (`sc-domain:entiu.store`):**
   - Confirm TXT DNS verification record in Spaceship DNS (preferred over URL-prefix only, as it captures all protocols/subdomains) in addition to the existing meta tag and HTML verification file.
2. **Submit Updated `sitemap.xml`:**
   - Open *Indexing → Sitemaps* → submit `https://entiu.store/sitemap.xml`.
   - Confirm Google parses **104** discovered URLs with `Success` status and `0` XML errors.
3. **Inspect Key URLs (Live URL Inspection Tool):**
   - Test at least 1 URL per template group: `/`, `/marketplace.html`, `/pl/`, `/de/`, `/ar/`, `/products/ENTIU-AUTO-001.html`, `/blog/index.html`.
   - Verify rendered screenshot matches visual layout and canonical equals selected URL.
4. **Verify Legacy Doorway De-Indexing (`seo/`):**
   - Inspect 2–3 sample URLs under `/seo/*/` to confirm Google detects `<meta name="robots" content="noindex, follow" />` and drops them from the index cleanly over subsequent recrawls.
5. **Validate Structured Data & Enhancements:**
   - Check *Enhancements* for `0` unparseable JSON-LD errors and confirm no legacy `AggregateRating` warnings persist.
6. **Monitor Core Web Vitals & Mobile Usability:**
   - Record real CrUX field metrics once traffic crosses Google's minimum reporting threshold (mark `NOT VERIFIED` until field data populates).

---

## 3. Bing Webmaster Tools Post-Deploy Checklist (`REQUIRES OWNER ACTION`)

1. **Create / Connect Property (`https://entiu.store`):**
   - Option A (Fastest): Import verified property directly from Google Search Console inside Bing Webmaster Tools.
   - Option B: Add `<meta name="msvalidate.01" content="..." />` or `BingSiteAuth.xml` to repository root.
2. **Submit Sitemap:**
   - Submit `https://entiu.store/sitemap.xml` (`104` URLs).
3. **Optional IndexNow Integration (`REQUIRES OWNER APPROVAL`):**
   - Generate a static IndexNow key file at root and ping Bing/Yandex endpoints on major catalog or blog releases to accelerate discovery without crawl waste.
4. **Audit SEO Reports & Crawl Control:**
   - Verify `0` broken internal links, `0` duplicate titles, and clean robots/canonical interpretation across all 34 `/<locale>/` hubs.

---

## 4. Honest Reporting Ledger (Pre-Launch Snapshot)

| Metric | Current Value | Verification Source |
| :--- | :---: | :--- |
| GSC Verified Indexed URLs | `NOT VERIFIED` | Pending live GSC post-deploy |
| GSC 28-Day Impressions / Clicks | `NOT VERIFIED` | Pending live GSC post-deploy |
| Bing Indexed URLs | `NOT VERIFIED` | Pending Bing Webmaster setup |
| CrUX Mobile / Desktop CWV Pass Rate | `NOT VERIFIED` | Insufficient live field sample / pending deploy |
| Manual Actions / Security Issues | `NOT VERIFIED` | Check live GSC Security & Manual Actions tab post-deploy |
