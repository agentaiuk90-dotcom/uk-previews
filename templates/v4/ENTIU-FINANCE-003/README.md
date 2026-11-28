# ENTIU-FINANCE-003 — Vistula & Crown Cross-Border Tax (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Vistula & Crown Cross-Border Tax (Sample)** is a 6-page static HTML5 business template designed for international tax & cross-border structuring practices.

- **Template ID:** `ENTIU-FINANCE-003`
- **Creative Direction:** Continental Obsidian-Emerald, Warm Ivory & Brass
- **Palette:** Background `#FAF8F4`, Surface `#FFFFFF`, Alt Surface `#ECEAE1`, Text `#14221C`, Accent `#175942`, Footer `#14221C`
- **Typography:** `Spectral` (Display) + `Karla` (Body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Continental hero, multi-currency desk aside, 3 treaty/payroll articles, bilateral tax treaty table, and cross-border intake form
  2. `cross-border-tax.html` — Four permanent-establishment, transfer pricing, WHT relief, and VAT fiscal-rep practice modules
  3. `eu-uk-payroll.html` — A1/social-security coordination table, interactive dual-currency payroll calculator, and compliance aside
  4. `wealth-structuring.html` — Filterable cross-border holding, IP-box, and family-office structuring case studies
  5. `jurisdictions.html` — Three regional advisory tiers, European & UK corporate tax summary table, and scope notes
  6. `advisory-intake.html` — Validated cross-border advisory intake form and Warsaw desk schedule

## 2. Quick Start & Deployment
1. Preview locally using any static HTTP server from this directory:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html` in your browser.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build step. Keep `assets/` alongside the `.html` files so `assets/img_01.jpg`..`img_08.jpg` resolve cleanly.

## 3. Customization Guide
- **Palette & CSS Variables:** Edit the `:root` custom properties inside each page's `<style>` block (`--bg`, `--surface`, `--alt`, `--border`, `--text`, `--muted`, `--accent`, `--footer-bg`).
- **Typography:** Update the Google Fonts `<link>` in `<head>` and `.f-disp` / `body` / `.f-mono` font-family declarations.
- **Brand Copy & Contact:** Replace `Vistula & Crown Cross-Border Tax (Sample)`, remove the top ENTIU 4.0 Reference Demo banner, and replace the reserved sample phone (`+48 22 000 00 00`), email (`desk@vistulacrown-sample.example`), and address (`ul. Mokotowska 49, Warsaw`).
- **Search Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Interactive UI Setup
- Every `<form>` uses native HTML5 constraints (`required`, `<input type="email" required>`), `checkValidity()` / `reportValidity()`, and an `aria-live="polite"` status region without page reload.
- To connect live submissions, point `action="https://formspree.io/f/your-id"` (`method="POST"`) or wire `fetch()` inside the submit event listener.
- All interactive filters, estimators, and calculators run in vanilla ES5/ES6 JavaScript with zero external dependencies.

## 5. Commercial License & Image Attributions
This template package is licensed for commercial deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercial-compatible licenses:

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Boston Financial District skyline | Nelson48 at English Wikipedia | Public domain | https://commons.wikimedia.org/wiki/File:Boston_Financial_District_skyline.jpg |
| `assets/img_02.jpg` | AUS Perth, Central Business District, Elizabeth Quay 074 | -wuppertaler | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:AUS_Perth%2C_Central_Business_District%2C_Elizabeth_Quay_074.jpg |
| `assets/img_03.jpg` | 7. Philips Headquarters Office Building, Addis Abeba. View of Verenda showing the bush-hammered concrete columns and aluminium framed clear glass curtain wall | The Chroniclers | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:7._Philips_Headquarters_Office_Building%2C_Addis_Abeba._View_of_Verenda_showing_the_bush-hammered_concrete_columns_and_aluminium_framed_clear_glass_curtain_wall.jpg |
| `assets/img_04.jpg` | Buildings in Financial District, Manhattan | Julian Lupyan | CC0 | https://commons.wikimedia.org/wiki/File:Buildings_in_Financial_District%2C_Manhattan.jpg |
| `assets/img_05.jpg` | AUS Sydney, Central Business District, George Street 044 | -wuppertaler | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:AUS_Sydney%2C_Central_Business_District%2C_George_Street_044.jpg |
| `assets/img_06.jpg` | Bonn, Post-Tower -- 2017 -- 2128 (bw) | Dietmar Rabich | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Bonn%2C_Post-Tower_--_2017_--_2128_(bw).jpg |
| `assets/img_07.jpg` | Chrissy Field - view towards the Financial district | Kritzolina | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Chrissy_Field_-_view_towards_the_Financial_district.jpg |
| `assets/img_08.jpg` | Docomo Sumida (219903655) | Andrew Currie | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Docomo_Sumida_(219903655).jpeg |

*Note: CC BY / CC BY-SA assets (6) require attribution as listed above; CC0 / Public domain assets (2) require no attribution.*
