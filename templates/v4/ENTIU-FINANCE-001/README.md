# ENTIU-FINANCE-001 — Whitmore & Sterling LLP (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Whitmore & Sterling LLP (Sample)** is a 6-page static HTML5 business template designed for accounting, audit & corporate tax advisory practices.

- **Template ID:** `ENTIU-FINANCE-001`
- **Creative Direction:** Institutional Navy, Alabaster & Heritage Slate
- **Palette:** Background `#F6F7F9`, Surface `#FFFFFF`, Alt Surface `#E9ECF2`, Text `#101B2E`, Accent `#1E3A6E`, Footer `#101B2E`
- **Typography:** `Libre Baskerville` (Display) + `Figtree` (Body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Executive hero, statutory filing deadlines table, 3 practice group pillars, ICAEW regulatory aside, and partner engagement form
  2. `audit-assurance.html` — Four statutory audit, internal control, IFRS conversion, and grant assurance service pillars
  3. `corporate-tax.html` — Corporation tax & R&D relief specification matrix, interactive CT estimator, and HMRC compliance aside
  4. `partners.html` — Filterable senior leadership and practice-sector partner directory
  5. `insights-briefs.html` — Three advisory briefings, statutory compliance calendar table, and scope FAQ
  6. `engagement.html` — Validated partner engagement inquiry form and Bishopsgate office details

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
- **Brand Copy & Contact:** Replace `Whitmore & Sterling LLP (Sample)`, remove the top ENTIU 4.0 Reference Demo banner, and replace the reserved sample phone (`+44 20 7946 0811`), email (`audit@whitmoresterling-sample.example`), and address (`60 Bishopsgate Walk, London`).
- **Search Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Interactive UI Setup
- Every `<form>` uses native HTML5 constraints (`required`, `<input type="email" required>`), `checkValidity()` / `reportValidity()`, and an `aria-live="polite"` status region without page reload.
- To connect live submissions, point `action="https://formspree.io/f/your-id"` (`method="POST"`) or wire `fetch()` inside the submit event listener.
- All interactive filters, estimators, and calculators run in vanilla ES5/ES6 JavaScript with zero external dependencies.

## 5. Commercial License & Image Attributions
This template package is licensed for commercial deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercial-compatible licenses:

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Bank of Montreal Building, Walkerville, Windsor, Ontario, 2025-09-01 01 | Chris Woodrich | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Bank_of_Montreal_Building%2C_Walkerville%2C_Windsor%2C_Ontario%2C_2025-09-01_01.jpg |
| `assets/img_02.jpg` | Gg-202515 | ONBag | CC0 | https://commons.wikimedia.org/wiki/File:Gg-202515.jpg |
| `assets/img_03.jpg` | Chicago Stock Exchange Trading Room Reconstruction at the Art Institute of Chicago | Art Institute of Chicago | CC0 | https://commons.wikimedia.org/wiki/File:Chicago_Stock_Exchange_Trading_Room_Reconstruction_at_the_Art_Institute_of_Chicago.jpg |
| `assets/img_04.jpg` | Building of the Savings Bank of Beaune en 2016 | Pierre André Leclercq | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Building_of_the_Savings_Bank_of_Beaune_en_2016.jpg |
| `assets/img_05.jpg` | Workshop Room interactive session (32802493890) | SuSanA Secretariat | CC BY-SA 2.0 | https://commons.wikimedia.org/wiki/File:Workshop_Room_interactive_session_(32802493890).jpg |
| `assets/img_06.jpg` | Frankfurt Stock Exchange (Ank Kumar) 01 | Ank Kumar | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Frankfurt_Stock_Exchange_(Ank_Kumar)_01.jpg |
| `assets/img_07.jpg` | Devonshire Road Bank Building, Windsor, Ontario, 2025-08-29 01 | Chris Woodrich | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Devonshire_Road_Bank_Building%2C_Windsor%2C_Ontario%2C_2025-08-29_01.jpg |
| `assets/img_08.jpg` | Modern Meeting Room | Iveta Manukyan | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Modern_Meeting_Room.jpg |

*Note: CC BY / CC BY-SA assets (6) require attribution as listed above; CC0 / Public domain assets (2) require no attribution.*
