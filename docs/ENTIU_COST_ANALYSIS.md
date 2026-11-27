# ENTIU GLOBAL 4.0 — COST & UNIT ECONOMICS ANALYSIS

**Important:** All projections below are explicit modeling assumptions — not guaranteed sales figures. No paid services are activated without owner approval.

## 1. Unit Economics (Current Baseline Pricing)
- **ZIP Template (£15 / ~75 PLN one-time):**
  - Stripe fee (~2.9% + £0.20): **~£0.64**
  - Marginal hosting/R2 transfer cost: **<£0.01**
  - **Gross Margin before tax/CAC:** **~£14.35 (~95.7%)**
- **Turnkey Annual Package (£60/yr / ~299 PLN/yr):**
  - Stripe fee (~2.9% + £0.20): **~£1.94**
  - Wholesale domain registration (`.com` / `.co.uk` / `.pl` / `.de`): **£5.50 – £9.50/yr** *(Note: premium/expensive ccTLDs >£12/yr must be excluded from £60/yr base tier or priced with add-on!)*
  - Static edge hosting (Cloudflare Pages / Workers): **~£0.00 – £0.20/site/yr**
  - **Gross Margin before labor/support/tax/CAC:** **~£48.50 – £52.30 (~81%–87%)**

## 2. Infrastructure Scaling Scenarios (Cloudflare Pages + Workers + D1 + R2)

| Active Customers | Est. Monthly Infra Cost | Est. Annual Domain Renewal Cost (Turnkey) | Key Bottleneck / Action Needed |
| :---: | :---: | :---: | :--- |
| **100** | **$0 – $5 / mo** | £650 – £900 / yr | Free tier covers traffic, D1 & R2 easily |
| **1,000** | **$15 – $35 / mo** | £6,500 – £9,000 / yr | Automated Registrar API & Stripe Billing renewals required |
| **10,000** | **$120 – $300 / mo** | £65,000 – £90,000 / yr | Dedicated support ticketing + automated provisioning queues |
| **100,000** | **$1,200 – $2,800 / mo** | £650,000 – £900,000 / yr | Multi-region DB sharding, enterprise Cloudflare WAF & SRE |

## 3. Catalog Generation Cost Modeling (Multipage 6+ Pages, 8 Exclusive Photos)

| Batch Size | Real Pages | Exclusive Photos | Est. AI Image Cost ($0.02–$0.04/img) | Storage (WebP ~150KB/img) |
| :---: | :---: | :---: | :---: | :---: |
| **30 Reference** | 180 | 240 | $0 (licensed stock) – $9.60 | ~36 MB |
| **100 Templates** | 600 | 800 | $16 – $32 | ~120 MB |
| **500 Templates** | 3,000 | 4,000 | $80 – $160 | ~600 MB |
| **1,000 Templates** | 6,000 | 8,000 | $160 – $320 | ~1.2 GB |
| **5,000 Templates** | 30,000 | 40,000 | $800 – $1,600 | ~6.0 GB |
| **11,520 Templates** | 69,120 | 92,160 | $1,840 – $3,680 | ~13.8 GB (R2 <$0.25/mo) |
