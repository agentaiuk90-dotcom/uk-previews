# ENTIU GLOBAL 4.2 — Unit Economics, Cost Structure & Scaling Analysis

**Date:** 2026-11-28 | **Authoritative Pricing Baseline:** GBP (`£15.00` Template ZIP / `£60.00/yr` Turnkey; `GBP -> PLN = 5.3497` → `80 zł` / `321 zł`)

> [!IMPORTANT]
> **Explicit Modeling Disclaimer:** All customer-volume tables below (100 / 1,000 / 10,000 / 100,000 customers) are **cost & margin modeling assumptions**, NOT sales forecasts or revenue guarantees. Current live operating cost is **£0/mo** (Cloudflare Workers Free Tier + D1 Free Tier + GitHub Pages + Spaceship Email Forwarding). No paid service tier is activated without explicit owner approval (`REQUIRES OWNER APPROVAL`).

---

## 1. Per-Unit Economics (GBP Baseline — Full Price & `WELCOME10` -10%)

### Assumptions Used
- **Stripe Processing Fee (UK/EEA & Cross-Border Blended Estimate):** UK/EEA cards ~1.5%–2.5% + £0.20; International/currency-conversion cards ~3.25%–4.5% + £0.20. Modeled conservatively at **3.0% + £0.20** blended (plus ~1.0%–2.0% FX spread if customer pays non-GBP card into GBP settlement).
- **Wholesale Standard Domain Registration / Annual Renewal:** **£8.00 – £12.00 / yr** across `.com`, `.co.uk`, `.pl`, `.de` *(any premium/expensive ccTLD >£12/yr wholesale MUST be excluded from the £60/yr base tier and billed as an explicit add-on)*.
- **Refund / Chargeback Reserve:** Modeled at **3%** of gross revenue (digital ZIPs require explicit EU/UK statutory withdrawal waiver at checkout; Stripe dispute fee £15/case if uncontested).
- **VAT / Sales Tax:** Modeled **ex-VAT** below. Once turnover crosses UK VAT (£90k), EU OSS (€10k EU cross-border B2C threshold — **note: low threshold!**), or regional GST thresholds, tax must either be **added on top** of £15/£60 or **absorbed** (~16.7%–20% margin reduction if VAT-inclusive). **`REQUIRES OWNER / CPA REVIEW`**.

### Unit Margin Table (Before VAT, Income Tax, Marketing CAC & Owner Labor)

| Line Item | ZIP Full (£15.00) | ZIP `WELCOME10` (£13.50) | Turnkey Full (£60.00/yr) | Turnkey `WELCOME10` (£54.00/yr) |
| :--- | :---: | :---: | :---: | :---: |
| **Gross Customer Payment** | **£15.00** | **£13.50** | **£60.00** | **£54.00** |
| Stripe Blended Fee (~3.0% + £0.20) | -£0.65 | -£0.61 | -£2.00 | -£1.82 |
| Domain Registration / Renewal (£8–£12/yr) | £0.00 | £0.00 | -£8.00 to -£12.00 | -£8.00 to -£12.00 |
| Edge Hosting / R2 Download / Transactional Email | -£0.02 | -£0.02 | -£0.20 | -£0.20 |
| Refund / Dispute Reserve (3% modeled) | -£0.45 | -£0.41 | -£1.80 | -£1.62 |
| **Contribution Margin (Ex-Labor & Ex-Tax)** | **£13.88 (92.5%)** | **£12.46 (92.3%)** | **£44.00–£48.00 (73%–80%)** | **£38.36–£42.36 (71%–78%)** |
| *Est. Turnkey Setup/Support Labor (0.5–1.5h @ £20/h)* | *£0.00* | *£0.00* | *-£10.00 to -£30.00* | *-£10.00 to -£30.00* |
| **Net Unit Margin After Modeled Support Labor** | **~£13.88** | **~£12.46** | **£14.00–£38.00** *(Yr 2 renewal higher: £44–£48)* | **£8.36–£32.36** |

> **Key Commercial Takeaway:** Turnkey Year-1 profitability is highly sensitive to **customization time** and **domain wholesale cap (£8–£12/yr)**. Standardizing intake briefs and keeping Turnkey strictly scoped to template swap + standard domain + automated static deploy protects Year-1 margin and unlocks high-margin Year-2 renewals (**~75%–80%** contribution margin).

---

## 2. Scaling Cost Model: 100 / 1,000 / 10,000 / 100,000 Active Customers

*Illustrative Mix Assumption: 50% Template ZIP buyers (£15 one-time) + 50% Turnkey Annual subscribers (£60/yr; avg £10/yr domain renewal). Figures are annual run-rate estimates in GBP (`1 USD ≈ 0.79 GBP`).*

| Cost Category (Annualized) | **100 Customers** (50 ZIP / 50 Turnkey) | **1,000 Customers** (500 ZIP / 500 Turnkey) | **10,000 Customers** (5k ZIP / 5k Turnkey) | **100,000 Customers** (50k ZIP / 50k Turnkey) |
| :--- | :---: | :---: | :---: | :---: |
| **Illustrative Gross Annual Revenue** | **£3,750** | **£37,500** | **£375,000** | **£3,750,000** |
| **Stripe Fees** (~3.0% + £0.20/tx) | ~£133 | ~£1,325 | ~£13,250 | ~£132,500 |
| **Domain Reg / Renewal** (Turnkey @ £8–£12/yr) | £400 – £600 | £4,000 – £6,000 | £40,000 – £60,000 | £400,000 – £600,000 |
| **Cloudflare Workers + D1 + Pages** | **£0** (Free Tier) | £48 – £120 ($5–$12/mo) | £480 – £1,500 | £6,000 – £18,000 (Enterprise/sharded) |
| **Cloudflare R2 Private ZIPs** (60–5k ZIPs, $0 egress) | **£0** (Free Tier <10 GB) | **£0** (Free Tier) | £0 – £50 | £100 – £600 |
| **Transactional Email API** (Resend / Postmark) | **£0** (Free Tier <3k/mo) | £0 – £190 | £400 – £1,200 | £3,600 – £9,600 |
| **Stripe Tax / VAT Compliance Tooling** *(0.5% or SaaS)* | £0 – £100 *(threshold review)* | £200 – £600 | £2,500 – £6,000 | £20,000 – £45,000 |
| **Refunds & Disputes Reserve** (3%) | ~£113 | ~£1,125 | ~£11,250 | ~£112,500 |
| **Support & Turnkey Ops Staffing** | Founder-operated (0 payroll) | Part-time ops (~£6k–£12k/yr) | Small ops/support team (~£60k–£110k/yr) | Automated provisioning + dedicated team (~£450k–£800k/yr) |
| **Total Non-Marketing Operating Costs** | **~£646 – £946** | **~£11,373 – £21,360** | **~£127,880 – £193,250** | **~£1,124,700 – £1,718,200** |
| **Operating Margin Before Marketing CAC & Tax** | **~£2,804 – £3,104 (75%–83%)** | **~£16,140 – £26,127 (43%–70%)** | **~£181,750 – £247,120 (48%–66%)** | **~£2,031,800 – £2,625,300 (54%–70%)** |

---

## 3. Critical Financial Risks & Controls

1. **Domain Renewal Exposure:** Turnkey domain renewals scale linearly (£40k–£60k/yr at 5,000 Turnkey sites). **Control:** Restrict base £60/yr tier strictly to standard TLDs (`<= £12/yr` wholesale) and tie domain renewal strictly to verified Stripe payment renewal.
2. **VAT / EU OSS Threshold Trap:** EU cross-border B2C digital sales trigger OSS VAT registration at just **€10,000/yr** across all EU member states combined (for EU-established sellers; zero threshold for non-EU sellers supplying EU consumers). **Control:** Obtain qualified CPA advice before commercial marketing launch and enable Stripe Tax (`REQUIRES OWNER APPROVAL`) when required.
3. **Support Cost Explosion at Scale:** Manual Turnkey customization does not scale past ~250–500 active sites without automation. **Control:** Keep Turnkey setup strictly template-driven (using `tools/localize_template.py` + structured intake JSON + registrar API automation funded from revenue once >100 Turnkey customers).
4. **Zero Surprise Infrastructure Bills:** Cloudflare Workers, D1, Pages, R2 (10 GB / 1M Class A / 10M Class B free, $0 egress), and Spaceship forwarding keep fixed monthly burn at **£0/mo** at launch.
