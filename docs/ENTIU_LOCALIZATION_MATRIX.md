# ENTIU GLOBAL 4.2 — 4-Axis Global Localization Matrix

**Engine:** `js/global-matrix.js` (`window.EntiuGlobalMatrix`) + `js/lang-engine.js` (`window.EntiuLang`)  
**FX Reference Date:** 2026-11-28 (`GBP -> PLN = 5.3497`, ECB / NBP Reference Cross-Rates)

---

## 1. Four-Way Independence Model

ENTIU GLOBAL 4.2 decouples four user choices that legacy e-commerce platforms wrongly couple together:

| Axis | Storage Key (`entiu_global_prefs_v4`) | Options | Independence Guarantee |
| :--- | :--- | :---: | :--- |
| **1. Storefront UI Language** | `locale` | **34** locales (`locales/*.json`) | Changing `locale` never overwrites an explicitly selected `currency` (`explicitCurrency: true`). |
| **2. Display Currency** | `currency` | **33** currencies (`CURRENCIES_33`) | Changing `currency` updates `[data-price-gbp]` & cart totals without altering UI language. |
| **3. Billing / Operating Country** | `country` | ISO-3166-1 alpha-2 (40+ active/display markets) | Drives tax/VAT jurisdiction, domain TLD eligibility, and Stripe payment method availability. |
| **4. Website Delivery Language** | `templateLocale` | Any of **34** target locales (`tools/localize_template.py`) | A buyer browsing in English (`en-gb`) paying in `EUR` from Germany (`DE`) can order a Polish (`pl`) or Arabic (`ar`, RTL) website. |

> **Settlement Transparency:** Display prices convert deterministically from the authoritative GBP baseline (`£15` ZIP / `£60` Turnkey). Authoritative Cloudflare Worker Stripe Checkout Sessions currently settle in **GBP** (`1500` / `6000` pence) until multi-currency Stripe Price IDs are approved by the owner.

---

## 2. Complete 34-Locale Mapping Table

| # | Locale Code | BCP-47 | Native Label | Dir | Script / Dynamic Font | Hub Path | Default Currency | ZIP Display | Turnkey Display |
| :---: | :--- | :--- | :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | `en-us` | `en-US` | English (United States) | LTR | Latin (base) | `/en-us/` | `USD` | `$19` | `$76` |
| 2 | `en-gb` | `en-GB` | English (United Kingdom) | LTR | Latin (base) | `/en-gb/` | `GBP` | `£15` | `£60` |
| 3 | `pl` | `pl-PL` | Polski | LTR | Latin (base) | `/pl/` | `PLN` | `80 zł` | `321 zł` |
| 4 | `de` | `de-DE` | Deutsch | LTR | Latin (base) | `/de/` | `EUR` | `€18` | `€72` |
| 5 | `fr-fr` | `fr-FR` | Français (France) | LTR | Latin (base) | `/fr-fr/` | `EUR` | `€18` | `€72` |
| 6 | `es-es` | `es-ES` | Español (España) | LTR | Latin (base) | `/es-es/` | `EUR` | `€18` | `€72` |
| 7 | `es-mx` | `es-MX` | Español (México) | LTR | Latin (base) | `/es-mx/` | `MXN` | `MX$386` | `MX$1,545` |
| 8 | `it` | `it-IT` | Italiano | LTR | Latin (base) | `/it/` | `EUR` | `€18` | `€72` |
| 9 | `pt-pt` | `pt-PT` | Português (Portugal) | LTR | Latin (base) | `/pt-pt/` | `EUR` | `€18` | `€72` |
| 10 | `pt-br` | `pt-BR` | Português (Brasil) | LTR | Latin (base) | `/pt-br/` | `BRL` | `R$ 110` | `R$ 442` |
| 11 | `nl` | `nl-NL` | Nederlands | LTR | Latin (base) | `/nl/` | `EUR` | `€18` | `€72` |
| 12 | `fr-ca` | `fr-CA` | Français (Canada) | LTR | Latin (base) | `/fr-ca/` | `CAD` | `C$27` | `C$107` |
| 13 | `cs` | `cs-CZ` | Čeština | LTR | Latin (base) | `/cs/` | `CZK` | `455 Kč` | `1,821 Kč` |
| 14 | `sk` | `sk-SK` | Slovenčina | LTR | Latin (base) | `/sk/` | `EUR` | `€18` | `€72` |
| 15 | `ro` | `ro-RO` | Română | LTR | Latin (base) | `/ro/` | `RON` | `90 lei` | `359 lei` |
| 16 | `hu` | `hu-HU` | Magyar | LTR | Latin (base) | `/hu/` | `HUF` | `7,395 Ft` | `29,580 Ft` |
| 17 | `sv` | `sv-SE` | Svenska | LTR | Latin (base) | `/sv/` | `SEK` | `208 kr` | `831 kr` |
| 18 | `nb` | `nb-NO` | Norsk | LTR | Latin (base) | `/nb/` | `NOK` | `211 kr` | `845 kr` |
| 19 | `da` | `da-DK` | Dansk | LTR | Latin (base) | `/da/` | `DKK` | `134 kr` | `537 kr` |
| 20 | `fi` | `fi-FI` | Suomi | LTR | Latin (base) | `/fi/` | `EUR` | `€18` | `€72` |
| 21 | `el` | `el-GR` | Ελληνικά | LTR | Greek (`Noto Sans`) | `/el/` | `EUR` | `€18` | `€72` |
| 22 | `tr` | `tr-TR` | Türkçe | LTR | Latin (base) | `/tr/` | `TRY` | `659 ₺` | `2,637 ₺` |
| 23 | `uk` | `uk-UA` | Українська | LTR | Cyrillic (`Noto Sans`) | `/uk/` | `UAH` | `790 ₴` | `3,159 ₴` |
| 24 | `ru` | `ru-RU` | Русский | LTR | Cyrillic (`Noto Sans`) | `/ru/` | `USD` | `$19` | `$76` |
| 25 | `ar` | `ar-AE` | العربية | **RTL** | Arabic (`Noto Sans Arabic` + `rtl.css`) | `/ar/` | `AED` | `70 AED` | `279 AED` |
| 26 | `he` | `he-IL` | עברית | **RTL** | Hebrew (`Noto Sans Hebrew` + `rtl.css`) | `/he/` | `ILS` | `₪70` | `₪282` |
| 27 | `hi` | `hi-IN` | हिन्दी | LTR | Devanagari (`Noto Sans Devanagari`) | `/hi/` | `INR` | `₹1,608` | `₹6,432` |
| 28 | `zh-cn` | `zh-CN` | 中文简体 | LTR | Simplified CJK (`Noto Sans SC`) | `/zh-cn/` | `CNY` | `¥138` | `¥551` |
| 29 | `zh-tw` | `zh-TW` | 中文繁體 | LTR | Traditional CJK (`Noto Sans TC`) | `/zh-tw/` | `HKD` | `HK$148` | `HK$592` |
| 30 | `ja` | `ja-JP` | 日本語 | LTR | Japanese (`Noto Sans JP`) | `/ja/` | `JPY` | `¥2,902` | `¥11,610` |
| 31 | `ko` | `ko-KR` | 한국어 | LTR | Korean (`Noto Sans KR`) | `/ko/` | `KRW` | `₩26,520` | `₩106,080` |
| 32 | `id` | `id-ID` | Bahasa Indonesia | LTR | Latin (base) | `/id/` | `IDR` | `Rp 302,250` | `Rp 1,209,000` |
| 33 | `vi` | `vi-VN` | Tiếng Việt | LTR | Latin (base) | `/vi/` | `VND` | `483,300 ₫` | `1,933,200 ₫` |
| 34 | `th` | `th-TH` | ไทย | LTR | Thai (`Noto Sans Thai`) | `/th/` | `THB` | `฿656` | `฿2,625` |

---

## 3. Additional Standalone Currencies (Beyond Locale Defaults)

In addition to the 25 currencies mapped as locale defaults above, `CURRENCIES_33` includes **8** extra regional currencies so customers in Switzerland, Australia, New Zealand, Saudi Arabia, South Africa, Singapore, Malaysia, and the Philippines can browse in their home currency regardless of UI language:
- `CHF` (`CHF 17` / `CHF 67`), `AUD` (`A$29` / `A$117`), `NZD` (`NZ$32` / `NZ$129`), `SAR` (`71 SAR` / `285 SAR`), `ZAR` (`R 344` / `R 1,377`), `SGD` (`S$26` / `S$102`), `MYR` (`RM 85` / `RM 339`), `PHP` (`₱1,115` / `₱4,461`).
- **Zero-decimal currencies** (`zeroDec: true`): `JPY`, `KRW`, `HUF`, `IDR`, `VND`.
- **Full Parity Audit:** See `docs/ENTIU_CURRENCY_REPORT.md` (`33/33 PASS`, max drift `+1.84%` on `SGD`, well under `±3.0%`).

---

## 4. Template Delivery Localization (`templateLocale`)

- `tools/localize_template.py` generates localized 6-page copies of any of the 60 V4 templates on demand into `dist/localized/` with localized `<html lang dir>`, `<title>`, `<meta description>`, nav/footer chrome, form labels/placeholders, RTL CSS/fonts, and localized `README.md`.
- Local image assets use OS hardlinks (`0` extra disk blocks), and `manifest.json` explicitly flags `"counts_as_new_layout": false` (see `docs/ENTIU_TEMPLATE_TRANSLATION_REPORT.md`).
