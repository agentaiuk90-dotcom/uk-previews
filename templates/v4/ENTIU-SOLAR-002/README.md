# ENTIU-SOLAR-002 — Gridline Array Systems (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Gridline Array Systems (Sample)** is a 6-page static HTML5 business template crafted for commercial rooftop solar PV, utility-scale arrays, and industrial BESS microgrids.

- **Template ID:** `ENTIU-SOLAR-002`
- **Creative Direction:** Industrial Obsidian, Graphite & Emerald Telemetry
- **Palette:** Background `#0B1114`, Surface `#131D22`, Accent `#2DD4BF`, Primary Ink `#ECF4F0`
- **Typography:** Syne (headings) + IBM Plex Sans (body) + IBM Plex Mono (telemetry) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Commercial EPC overview with grid KPI telemetry, PPA/ROI table, BESS highlights, and RFP intake
  2. `commercial-arrays.html` — Warehouse ballasted flat-roof systems, carport canopies, and high-voltage string inverters
  3. `bess-microgrids.html` — Containerized LFP battery banks, peak-shaving telemetry, and black-start switchgear specs
  4. `om-monitoring.html` — Filterable fleet operations gallery covering SCADA inspection, thermal drones, and preventive O&M
  5. `fleet-electrification.html` — Commercial CapEx vs PPA sizing tiers, depot DC fast charging, and load-balancing matrix
  6. `rfp-intake.html` — Validated engineering RFP submission form for commercial roofs, brownfield sites, and fleets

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
- **Brand Copy & Contact Details:** Replace `Gridline Array Systems (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the illustrative contact details (`+1 555-0142`, `engineering@gridlinearray-sample.example`, `210 Industrial Parkway, Austin, TX`).
- **SEO Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Backend / FormSubmit Setup
- Both `index.html` and `rfp-intake.html` include client-side validated `<form>` elements using HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback containers with zero page reload.
- To connect real email or webhook delivery, configure `action="https://formsubmit.co/your@domain.com"` or `action="https://formspree.io/f/your-id"` with `method="POST"` or submit asynchronously with `fetch()` inside the form's submit listener.

## 5. Commercial License & Wikimedia Commons Attributions
This template package is licensed for commercial use under the ENTIU 4.0 template license. All 8 local photographs in `assets/` originate from Wikimedia Commons under commercial-compatible licenses (`Public domain`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Adlershof photovoltaic power station (3) | Chmee2 | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Adlershof_photovoltaic_power_station_%283%29.jpg |
| `assets/img_02.jpg` | RDECOM solar panels, Djibouti, May 2011 (5729620060) | US Army Africa from Vicenza, Italy | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:RDECOM_solar_panels%2C_Djibouti%2C_May_2011_%285729620060%29.jpg |
| `assets/img_03.jpg` | Biogas Photovoltaik Wind | Florian Gerlach (Nawaro) | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Biogas_Photovoltaik_Wind.jpg |
| `assets/img_04.jpg` | Adlershof photovoltaic power station (1) | Chmee2 | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Adlershof_photovoltaic_power_station_%281%29.jpg |
| `assets/img_05.jpg` | RDECOM solar panels, Djibouti, May 2011 (5729619892) | US Army Africa from Vicenza, Italy | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:RDECOM_solar_panels%2C_Djibouti%2C_May_2011_%285729619892%29.jpg |
| `assets/img_06.jpg` | Solar and wind energy lamp, Ma On Shan Waterfront Promenade (Hong Kong) | Mk2010 | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Solar_and_wind_energy_lamp%2C_Ma_On_Shan_Waterfront_Promenade_%28Hong_Kong%29.jpg |
| `assets/img_07.jpg` | Adlershof photovoltaic power station (2) | Chmee2 | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Adlershof_photovoltaic_power_station_%282%29.jpg |
| `assets/img_08.jpg` | RDECOM solar panels, Djibouti, May 2011 (5729070957) | US Army Africa from Vicenza, Italy | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:RDECOM_solar_panels%2C_Djibouti%2C_May_2011_%285729070957%29.jpg |
