# ENTIU GLOBAL 4.0 — COUNTRY AVAILABILITY MATRIX

| Market / Region | Status | Language(s) | Currency | Local Payment Methods (via Stripe) | Included Base TLD | Tax Regime (Requires Stripe Tax / CPA) |
| :--- | :---: | :--- | :---: | :--- | :---: | :--- |
| **United Kingdom** | Active | `en-GB` | GBP (£) | Card, Apple/Google Pay, Link | `.co.uk`, `.com` | UK VAT (20% above threshold) |
| **Poland** | Active | `pl` | PLN (zł) | Card, BLIK, Przelewy24, Apple/Google Pay | `.pl`, `.com` | EU VAT / OSS (23% B2C) |
| **Germany / Austria** | Active | `de` | EUR (€) | Card, SEPA, Klarna, Apple/Google Pay | `.de`, `.com` | EU VAT / OSS (19% / 20%) |
| **Spain / France / Italy / NL** | Active | `es, fr, it, nl` | EUR (€) | Card, SEPA, iDEAL (NL), Apple/Google Pay | `.es/.fr/.it/.nl` | EU VAT / OSS |
| **United States** | Active | `en-US` | USD ($) | Card, Apple/Google Pay, Link | `.com` | State Sales Tax (economic nexus) |
| **Australia / Canada** | Active | `en-AU` | AUD / CAD | Card, Apple/Google Pay | `.com` (`.com.au` requires ABN) | GST / HST |
| **UAE / MENA** | Active | `ar` (RTL) | AED | Card, Apple/Google Pay | `.com` (`.ae` premium add-on) | UAE VAT (5%) |
| **Brazil / LATAM** | Display Only* | `pt, es` | BRL / EUR | Card (Pix requires local entity/partner) | `.com` | Local digital tax review |
| **Japan / Korea / India / China** | Display Only* | `ja, ko, hi, zh` | JPY/KRW/INR/CNY | International Cards (Alipay/UPI subject to Stripe region) | `.com` | JCT / GST / Cross-border rules |
| **Sanctioned Jurisdictions** | **BLOCKED** | N/A | N/A | Blocked by Stripe & OFAC/EU/UK sanctions | Blocked | Prohibited |

*\*Display Only until multi-currency Stripe Checkout Sessions (`T-010`) and regional tax compliance are activated.*
