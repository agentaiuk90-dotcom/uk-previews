# ENTIU GLOBAL 4.2 — Legal Requirements & 18-Document Draft Inventory (Section 31)

**Date:** 2026-11-28  
**Generator:** `tools/build_legal_drafts.py`  
**Output Directory:** `legal/` (`18` distinct HTML draft documents)  
**Legal Status:** `DRAFT — PENDING OWNER LEGAL REVIEW` (NOT final legal advice)

---

## 1. Inventory of All 18 Distinct Legal Drafts

All 18 documents are individually authored (zero copy-paste boilerplate duplication), carry prominent `DRAFT — PENDING OWNER LEGAL REVIEW` banners, use `<meta name="robots" content="noindex, follow" />`, and load `../js/lang-engine.js?v=4.2`, `../js/global-matrix.js?v=4.2`, and `../js/consent.js?v=4.2` with `data-t` localized navigation and footer controls.

| # | File | Code | Scope |
| :-: | :--- | :--- | :--- |
| 1 | `legal/terms.html` | `ENTIU-LEG-01` | Core Terms & Conditions (ZIP vs Turnkey, GBP baseline pricing, liability) |
| 2 | `legal/privacy.html` | `ENTIU-LEG-02` | Privacy Policy (GDPR / UK GDPR lawful bases, Stripe/Cloudflare sub-processors, DSAR/erasure) |
| 3 | `legal/cookies.html` | `ENTIU-LEG-03` | Cookie & Local Storage Policy (`entiu_sid`, cart/prefs, default blocking of optional scripts) |
| 4 | `legal/refunds.html` | `ENTIU-LEG-04` | Refund Policy (digital ZIP consent exception, Turnkey proration, domain fee rules) |
| 5 | `legal/complaints.html` | `ENTIU-LEG-05` | Complaints & Dispute Resolution Procedure (response SLAs, escalation, audit logs) |
| 6 | `legal/license.html` | `ENTIU-LEG-06` | Digital Product Licence Agreement (single-site commercial rights, no template resale, media attribution) |
| 7 | `legal/hosting-terms.html` | `ENTIU-LEG-07` | Managed Static Hosting Terms (Cloudflare CDN/TLS scope, fair use, zero lock-in portability) |
| 8 | `legal/domain-terms.html` | `ENTIU-LEG-08` | Domain Registration & Transfer Terms (eligible standard TLDs, ICANN/registry accuracy, EPP transfer-out) |
| 9 | `legal/auto-renewal.html` | `ENTIU-LEG-09` | Subscription & Auto-Renewal Disclosure (one-time ZIP vs annual Turnkey, 30d/7d reminders) |
| 10 | `legal/customization-terms.html` | `ENTIU-LEG-10` | Turnkey Customisation & Brief Terms (24h turnaround clock, 1 revision round, scope boundaries) |
| 11 | `legal/acceptable-use.html` | `ENTIU-LEG-11` | Acceptable Use Policy (anti-phishing, anti-malware, API integrity, enforcement) |
| 12 | `legal/company.html` | `ENTIU-LEG-12` | Company Information & Seller Identification (imprint fields awaiting owner input + official emails) |
| 13 | `legal/consumer-rights.html` | `ENTIU-LEG-13` | Statutory Consumer Rights Notice (UK CRA 2015, EU CRD 2011/83/EU, DCD 2019/770) |
| 14 | `legal/cancellation.html` | `ENTIU-LEG-14` | Cancellation & Withdrawal Instructions (model withdrawal wording, renewal stop vs account closure) |
| 15 | `legal/digital-delivery.html` | `ENTIU-LEG-15` | Digital Content & ZIP Delivery Terms (Stripe webhook confirmation, 7-day R2 tokens, 10-download cap) |
| 16 | `legal/sla.html` | `ENTIU-LEG-16` | Service Availability & Support Targets (honest best-effort targets, zero fabricated uptime guarantees) |
| 17 | `legal/dpa.html` | `ENTIU-LEG-17` | Data Processing Addendum (B2B GDPR Article 28 processor terms, TOMs, breach notification) |
| 18 | `legal/accessibility.html` | `ENTIU-LEG-18` | Accessibility Statement (WCAG 2.2 AA target, RTL support, 320px reflow, feedback channel) |

---

## 2. Mandatory Owner Actions Before Live Commercial Launch

1. **Populate Seller Legal Entity Details:** Fill in Legal Entity Name, Registered Office Address, Company Registration Number, and VAT/Tax ID across `legal/company.html` and `legal/terms.html`.
2. **Qualified Legal Counsel Review:** Have a qualified solicitor/attorney review all 18 drafts for UK, EU, and target international consumer/tax compliance before removing `DRAFT — PENDING OWNER LEGAL REVIEW` banners and switching robots meta tags.
3. **Checkout Legal Acceptance Logging:** Persist explicit checkbox acceptance timestamps (Terms, Digital Withdrawal Waiver for immediate ZIP downloads, and Privacy Policy) to the `legal_acceptances` table in D1 on every Stripe Checkout submission.
4. **Localised Legal Translations:** After counsel approves the English master versions, commission reviewed legal translations for primary EU/global markets (automated UI translation of binding contracts is intentionally avoided).
