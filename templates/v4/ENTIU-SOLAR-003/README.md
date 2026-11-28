# ENTIU-SOLAR-003 — Solstice Off-Grid Engineering (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Solstice Off-Grid Engineering (Sample)** is a 6-page static HTML5 business template crafted for rural off-grid solar-plus-storage, solar thermal collectors, and heat pump integration.

- **Template ID:** `ENTIU-SOLAR-003`
- **Creative Direction:** Sunlit Terracotta, Sage & Sand
- **Palette:** Background `#FAF6EE`, Surface `#FFFFFF`, Accent `#255E44`, Primary Ink `#23201A`
- **Typography:** Bitter (headings) + Work Sans (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Pastoral off-grid engineering overview, standalone kits, heat-pump pairing, autonomy table, and site form
  2. `off-grid-kits.html` — Pre-wired 48V inverter racks, ground-mount arrays, and backup generator auto-start packages
  3. `heat-pump-pairing.html` — PVT hybrid collectors, air-source heat pump buffer specs, and interactive COP thermal estimator
  4. `rural-installations.html` — Filterable farmstead, eco-cabin, and remote barn off-grid case archive
  5. `sizing-guide.html` — 3-day winter autonomy packages, battery bank comparison table, and load audit checklist
  6. `site-assessment.html` — Validated rural off-grid site assessment request form and Herefordshire engineering desk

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
- **Brand Copy & Contact Details:** Replace `Solstice Off-Grid Engineering (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the illustrative contact details (`+44 20 7946 0533`, `offgrid@solsticeeng-sample.example`, `5 Orchard Barn, Hereford`).
- **SEO Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Backend / FormSubmit Setup
- Both `index.html` and `site-assessment.html` include client-side validated `<form>` elements using HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback containers with zero page reload.
- To connect real email or webhook delivery, configure `action="https://formsubmit.co/your@domain.com"` or `action="https://formspree.io/f/your-id"` with `method="POST"` or submit asynchronously with `fetch()` inside the form's submit listener.

## 5. Commercial License & Wikimedia Commons Attributions
This template package is licensed for commercial use under the ENTIU 4.0 template license. All 8 local photographs in `assets/` originate from Wikimedia Commons under commercial-compatible licenses (`Public domain`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | McCownGordonGreenTrailer | Barchawk | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:McCownGordonGreenTrailer.jpg |
| `assets/img_02.jpg` | Photovoltaic system - lightning equipotential bonding-01ASD | Asurnipal | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Photovoltaic_system_-_lightning_equipotential_bonding-01ASD.jpg |
| `assets/img_03.jpg` | Zwickau Solar Panel Installation | André Karwath aka Aka | CC BY-SA 2.5 | https://commons.wikimedia.org/wiki/File:Zwickau_Solar_Panel_Installation.jpg |
| `assets/img_04.jpg` | FRONT VIEW OF THE SOLAR PATRIOT HOUSE | ENERGY.GOV | Public domain | https://commons.wikimedia.org/wiki/File:FRONT_VIEW_OF_THE_SOLAR_PATRIOT_HOUSE.jpg |
| `assets/img_05.jpg` | Dornbirn-Im Forach 7-Schnee-Photovoltaik-03ASD | Asurnipal | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Dornbirn-Im_Forach_7-Schnee-Photovoltaik-03ASD.jpg |
| `assets/img_06.jpg` | Solar hot water panels, Santorini | Stan Zurek | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Solar_hot_water_panels%2C_Santorini.jpg |
| `assets/img_07.jpg` | SAHP - PVT Panels | Rich Skiz | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:SAHP_-_PVT_Panels.jpg |
| `assets/img_08.jpg` | Dornbirn-Montfortstrasse 19-Schnee-Photovoltaik-08ASD | Asurnipal | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Dornbirn-Montfortstrasse_19-Schnee-Photovoltaik-08ASD.jpg |
