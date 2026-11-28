# ENTIU-SOLAR-001 — Helios Roof & Storage (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Helios Roof & Storage (Sample)** is a 6-page static HTML5 business template crafted for residential rooftop solar PV, home battery storage, and EV smart charging.

- **Template ID:** `ENTIU-SOLAR-001`
- **Creative Direction:** Crisp Daylight Ivory, Deep Cobalt & Amber
- **Palette:** Background `#F8FAFC`, Surface `#FFFFFF`, Accent `#1250B5`, Primary Ink `#0C1D36`
- **Typography:** Space Grotesk (headings) + Inter (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Homepage with roof-kWp postcode estimator, hardware pillars, yield table, and MCS credentials
  2. `rooftop-pv.html` — All-black monocrystalline arrays, microinverters, bird-proofing, and slate/tile mounting
  3. `home-batteries.html` — LFP home storage specifications, backup gateway standards, and depth-of-discharge lookup
  4. `ev-chargers.html` — Interactive installation showcase across solar-diverting wallboxes and residential arrays
  5. `yield-calculator.html` — System sizing packages, annual generation table, and tariff export guidance
  6. `book-survey.html` — Validated residential solar roof survey request form and Bristol office schedule

## 2. Quick Start & Deployment
1. Preview locally by running a static HTTP server inside this directory:
   ```bash
   python -m http.server 8000
   ```
   Then open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build step. Keep the `assets/` folder beside all `.html` files so relative paths (`assets/img_01.jpg`..`img_08.jpg`) resolve reliably.

## 3. Customization Guide
- **Colors & CSS Variables:** Edit the `:root` custom properties in each page's `<style>` block (`--solar-bg`, `--solar-surface`, `--solar-alt`, `--solar-border`, `--solar-text`, `--solar-muted`, `--solar-accent`, `--solar-accent-fg`, `--solar-footer-bg`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and `.f-disp` / `body` font-family declarations.
- **Brand Copy & Contact Details:** Replace `Helios Roof & Storage (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the illustrative contact details (`+44 20 7946 0511`, `surveys@heliosroof-sample.example`, `74 Meridian Way, Bristol`).
- **SEO Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Backend / FormSubmit Setup
- Both `index.html` and `book-survey.html` include client-side validated `<form>` elements using HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback containers with zero page reload.
- To connect real email or webhook delivery, configure `action="https://formsubmit.co/your@domain.com"` or `action="https://formspree.io/f/your-id"` with `method="POST"` or submit asynchronously with `fetch()` inside the form's submit listener.

## 5. Commercial License & Wikimedia Commons Attributions
This template package is licensed for commercial use under the ENTIU 4.0 template license. All 8 local photographs in `assets/` originate from Wikimedia Commons under commercial-compatible licenses (`Public domain`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Photovoltaik-NK | Markus Braun | Public domain | https://commons.wikimedia.org/wiki/File:Photovoltaik-NK.jpg |
| `assets/img_02.jpg` | Solar panels on a roof | Pujanak | Public domain | https://commons.wikimedia.org/wiki/File:Solar_panels_on_a_roof.jpg |
| `assets/img_03.jpg` | Solar Panel Warehouse | Bonvallite | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Solar_Panel_Warehouse.JPG |
| `assets/img_04.jpg` | Rooftop Photovoltaic Array | Lucas Braun | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Rooftop_Photovoltaic_Array.jpg |
| `assets/img_05.jpg` | Roof with solar panel | Demeester | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Roof_with_solar_panel.jpg |
| `assets/img_06.jpg` | Solar panels installed | Gentry George, U.S. Fish and Wildlife Service | Public domain | https://commons.wikimedia.org/wiki/File:Solar_panels_installed.jpg |
| `assets/img_07.jpg` | Rooftop Photovoltaic Array Construction | Lucas Braun | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Rooftop_Photovoltaic_Array_Construction.jpg |
| `assets/img_08.jpg` | Thatch roof solar panels | Demeester | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Thatch_roof_solar_panels.JPG |
