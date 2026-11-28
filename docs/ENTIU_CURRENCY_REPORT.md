# ENTIU GLOBAL 4.2 — 33-CURRENCY PARITY & PRICING ENGINE REPORT (SECTION 29)

**FX Reference Date:** 2026-11-28 | **GBP → PLN Reference Rate:** `5.3497` | **Alert Threshold:** `> ±3.0%`
**GBP Authoritative Baseline:** Template ZIP = `£15.00` (`80.25 PLN`) | Turnkey = `£60.00/yr` (`320.98 PLN`)
**Pricing Engine:** `js/global-matrix.js` (`ENTIU GLOBAL PRICING ENGINE` — single source of truth across storefront, marketplace, 60 product pages, 34 hubs, cart & portal).
**Display vs Settlement Disclosure:** Prices are displayed in the customer's selected currency (33 currencies). Authoritative server-side Stripe Checkout Sessions currently settle on GBP baseline until multi-currency Stripe Price IDs are approved by the owner.

| # | Currency | FX Rate (1 GBP) | Zero-Dec | ZIP Display | ZIP in PLN | ZIP Drift | Turnkey Display | Turnkey in PLN | Turnkey Drift | Status |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `GBP` | `1.0000` | `false` | `£15` | `80.25 zł` | `+0.00%` | `£60` | `320.98 zł` | `+0.00%` | **PASS** |
| 2 | `PLN` | `5.3497` | `false` | `80 zł` | `80.00 zł` | `-0.31%` | `321 zł` | `321.00 zł` | `+0.01%` | **PASS** |
| 3 | `USD` | `1.2680` | `false` | `$19` | `80.16 zł` | `-0.11%` | `$76` | `320.64 zł` | `-0.11%` | **PASS** |
| 4 | `EUR` | `1.2010` | `false` | `€18` | `80.18 zł` | `-0.08%` | `€72` | `320.71 zł` | `-0.08%` | **PASS** |
| 5 | `CHF` | `1.1210` | `false` | `CHF 17` | `81.13 zł` | `+1.10%` | `CHF 67` | `319.74 zł` | `-0.39%` | **PASS** |
| 6 | `CAD` | `1.7780` | `false` | `C$27` | `81.24 zł` | `+1.24%` | `C$107` | `321.94 zł` | `+0.30%` | **PASS** |
| 7 | `AUD` | `1.9480` | `false` | `A$29` | `79.64 zł` | `-0.75%` | `A$117` | `321.31 zł` | `+0.10%` | **PASS** |
| 8 | `NZD` | `2.1420` | `false` | `NZ$32` | `79.92 zł` | `-0.40%` | `NZ$129` | `322.18 zł` | `+0.37%` | **PASS** |
| 9 | `JPY` | `193.5000` | `true` | `¥2,902` | `80.23 zł` | `-0.02%` | `¥11,610` | `320.98 zł` | `+0.00%` | **PASS** |
| 10 | `KRW` | `1768.0000` | `true` | `₩26,520` | `80.25 zł` | `+0.00%` | `₩106,080` | `320.98 zł` | `+0.00%` | **PASS** |
| 11 | `CNY` | `9.1850` | `false` | `¥138` | `80.38 zł` | `+0.16%` | `¥551` | `320.92 zł` | `-0.02%` | **PASS** |
| 12 | `INR` | `107.2000` | `false` | `₹1,608` | `80.25 zł` | `+0.00%` | `₹6,432` | `320.98 zł` | `+0.00%` | **PASS** |
| 13 | `BRL` | `7.3600` | `false` | `R$ 110` | `79.95 zł` | `-0.36%` | `R$ 442` | `321.27 zł` | `+0.09%` | **PASS** |
| 14 | `MXN` | `25.7500` | `false` | `MX$386` | `80.19 zł` | `-0.06%` | `MX$1,545` | `320.98 zł` | `+0.00%` | **PASS** |
| 15 | `SEK` | `13.8500` | `false` | `208 kr` | `80.34 zł` | `+0.12%` | `831 kr` | `320.98 zł` | `+0.00%` | **PASS** |
| 16 | `NOK` | `14.0800` | `false` | `211 kr` | `80.17 zł` | `-0.09%` | `845 kr` | `321.06 zł` | `+0.02%` | **PASS** |
| 17 | `DKK` | `8.9580` | `false` | `134 kr` | `80.02 zł` | `-0.28%` | `537 kr` | `320.70 zł` | `-0.09%` | **PASS** |
| 18 | `CZK` | `30.3500` | `false` | `455 Kč` | `80.20 zł` | `-0.05%` | `1,821 Kč` | `320.98 zł` | `+0.00%` | **PASS** |
| 19 | `HUF` | `493.0000` | `true` | `7,395 Ft` | `80.25 zł` | `+0.00%` | `29,580 Ft` | `320.98 zł` | `+0.00%` | **PASS** |
| 20 | `RON` | `5.9780` | `false` | `90 lei` | `80.54 zł` | `+0.37%` | `359 lei` | `321.27 zł` | `+0.09%` | **PASS** |
| 21 | `TRY` | `43.9500` | `false` | `659 ₺` | `80.22 zł` | `-0.04%` | `2,637 ₺` | `320.98 zł` | `-0.00%` | **PASS** |
| 22 | `AED` | `4.6580` | `false` | `70 AED` | `80.39 zł` | `+0.19%` | `279 AED` | `320.43 zł` | `-0.17%` | **PASS** |
| 23 | `SAR` | `4.7560` | `false` | `71 SAR` | `79.86 zł` | `-0.48%` | `285 SAR` | `320.58 zł` | `-0.13%` | **PASS** |
| 24 | `ZAR` | `22.9500` | `false` | `R 344` | `80.19 zł` | `-0.07%` | `R 1,377` | `320.98 zł` | `+0.00%` | **PASS** |
| 25 | `SGD` | `1.7020` | `false` | `S$26` | `81.72 zł` | `+1.84%` | `S$102` | `320.60 zł` | `-0.12%` | **PASS** |
| 26 | `HKD` | `9.8650` | `false` | `HK$148` | `80.26 zł` | `+0.02%` | `HK$592` | `321.04 zł` | `+0.02%` | **PASS** |
| 27 | `THB` | `43.7500` | `false` | `฿656` | `80.21 zł` | `-0.04%` | `฿2,625` | `320.98 zł` | `+0.00%` | **PASS** |
| 28 | `IDR` | `20150.0000` | `true` | `Rp 302,250` | `80.25 zł` | `+0.00%` | `Rp 1,209,000` | `320.98 zł` | `+0.00%` | **PASS** |
| 29 | `MYR` | `5.6450` | `false` | `RM 85` | `80.55 zł` | `+0.38%` | `RM 339` | `321.27 zł` | `+0.09%` | **PASS** |
| 30 | `PHP` | `74.3500` | `false` | `₱1,115` | `80.23 zł` | `-0.02%` | `₱4,461` | `320.98 zł` | `+0.00%` | **PASS** |
| 31 | `VND` | `32220.0000` | `true` | `483,300 ₫` | `80.25 zł` | `+0.00%` | `1,933,200 ₫` | `320.98 zł` | `+0.00%` | **PASS** |
| 32 | `ILS` | `4.6950` | `false` | `₪70` | `79.76 zł` | `-0.60%` | `₪282` | `321.32 zł` | `+0.11%` | **PASS** |
| 33 | `UAH` | `52.6500` | `false` | `790 ₴` | `80.27 zł` | `+0.03%` | `3,159 ₴` | `320.98 zł` | `+0.00%` | **PASS** |

**Audit Result:** `33/33` currencies verified. **`0`** currencies exceed `±3.0%` drift threshold (previous `75 PLN / 299 PLN` `-6.5%` anomaly fixed to `80 zł / 321 zł`, drift `-0.31% / +0.01%`).
