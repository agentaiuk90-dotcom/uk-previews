# ENTIU GLOBAL 4.2 — 365-Day SEO & Organic Growth Roadmap

**Date:** 2026-11-28 | **Baseline Live Traffic:** `NOT VERIFIED` (Pre-Launch)

> [!NOTE]
> **Zero Ranking or Traffic Guarantees:** All milestones below are **operational deliverables and measurable diagnostic KPIs**, never guaranteed search rankings or fabricated traffic promises. Execution priorities adapt quarterly based on verified Google Search Console, Bing Webmaster Tools, and D1 conversion data.

---

## Phase 1: Days 1–30 — Indexing Hygiene, Launch Telemetry & Technical Polish

### Operational Deliverables
- Complete owner launch actions: deploy final ENTIU 4.2 to `https://entiu.store`, finalize Seller Legal Entity in `legal/*.html`, activate R2 private ZIPs, approve outbound SMTP/DKIM provider.
- Fix the **2** technical SEO polish items logged in `docs/ENTIU_TECHNICAL_SEO_REPORT.md`:
  1. Add the remaining 22 `hreflang` alternates to root `index.html` for 100% symmetry with all 34 hubs.
  2. Add localized Open Graph / Twitter tags and `WebPage` JSON-LD to all 34 regional hub pages, plus `<lastmod>` dates in `sitemap.xml`.
- Replace Tailwind Play CDN (`cdn.tailwindcss.com`) with a precompiled minified CSS bundle across storefront & hubs to improve mobile FCP/LCP/INP.
- Submit `sitemap.xml` (104 URLs) to Google Search Console and Bing Webmaster Tools; verify de-indexing progress on the 200 `noindex, follow` legacy `seo/` pages.
- Run and record first **verified** live Lighthouse Mobile + Desktop audits across 5 representative URLs.

### Day-30 Measurable KPIs (Engineering & Crawl Health)
- `100%` of 104 sitemap URLs returning HTTP 200 with zero soft-404 or server errors.
- `0` `hreflang` return-tag errors reported in GSC / technical crawl.
- `0` JSON-LD syntax errors in Google Rich Results Test.
- Verified baseline Lighthouse lab report saved to `docs/ENTIU_PERFORMANCE_REPORT.md`.

---

## Phase 2: Days 31–90 — First-Wave Editorial Execution & Demand Validation

### Operational Deliverables
- Analyze first 30–60 days of real GSC queries & impressions to validate which of the 20 industries and 34 hubs show early organic demand.
- Publish **10–15** high-intent guides from `docs/ENTIU_CONTENT_PLAN.md` (prioritizing Pillar A/B technical credibility guides + top-impression Pillar C industry playbooks).
- Enrich the top 20 `/products/ENTIU-*.html` pages with expanded FAQ blocks, technical deployment details, and bidirectional internal links to matching `/blog/` guides.
- Audit and resolve the `111` legacy root outreach folders (`REQUIRES OWNER APPROVAL`) to ensure pristine crawl hygiene.
- Execute initial white-hat maker/developer launches (GitHub open guides, curated static-web directories, entity profiles).

### Day-90 Measurable KPIs
- GSC index coverage rate for submitted 104+ URLs tracked and documented (target: clean indexing without `Crawled - currently not indexed` bloat).
- First real keyword volume & impression dataset replacing `NOT VERIFIED` placeholders in `docs/ENTIU_KEYWORD_MAP.md`.
- Baseline funnel telemetry: organic landing → live template demo click → cart add → Stripe Checkout Session started.

---

## Phase 3: Days 91–180 — Tier-1 Multilingual Expansion & Authority Building

### Operational Deliverables
- Based on verified GSC country/language impressions, create localized editorial guides for top-performing Tier-1 markets (`pl`, `de`, `en-gb`, `en-us`, `fr-fr`, `es-es`, `nl`, `it`).
- Publish **15–20** additional guides (bringing total blog library to 30–40 original guides), including native-reviewed Tier-1 market launch playbooks (Pillar D).
- Conduct native speaker QA audit on Tier-1 & Tier-2 `locales/*.json` dictionaries and update any idiomatic friction via D1 `translation_overrides` / repo commits.
- Publish 1–2 verifiable data/benchmark resources (e.g., static HTML5 performance study across 60 templates) for white-hat PR outreach.
- Evaluate owner approval for multi-currency Stripe Price IDs on top-converting non-GBP currencies (`PLN`, `EUR`, `USD`).

### Day-180 Measurable KPIs
- Real CrUX field Core Web Vitals status recorded (if traffic reaches CrUX reporting threshold).
- Growth in non-branded organic clicks across `/products/` and `/<locale>/` tracked strictly against Day-90 verified baseline.
- Verified organic-attributed completed Stripe orders in D1 `orders`.

---

## Phase 4: Days 181–365 — Catalog Scaling & Compounding Global Footprint

### Operational Deliverables
- Expand editorial library toward **60–100** topic clusters (covering all 20 current industries + developer implementation tutorials).
- Scale V4 template catalog beyond 60 templates only into verticals validated by GSC demand & sales conversion (guided by `docs/ENTIU_100_INDUSTRIES_TAXONOMY.md`, maintaining strict 6-page + 8-unique-asset + 100/100 Quality Gate standards).
- Evaluate static localized product subpaths (`/<locale>/products/<TID>.html`) strictly for Tier-1 locales with proven conversion demand—never mass-generating thin translated pages.
- Run annual technical SEO, broken-link, image-license, FX parity, and accessibility re-audit.

### Day-365 Measurable KPIs
- Full 12-month honest GSC + Bing + D1 attribution report (zero vanity metrics).
- Documented organic customer acquisition cost (content/engineering hours ÷ verified organic orders) and renewal retention rate on Year-1 Turnkey customers.
