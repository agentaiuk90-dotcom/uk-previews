# ENTIU-LOGISTICS-002 — Vektor Cold-Chain Logistics (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Vektor Cold-Chain Logistics (Sample)** is a 6-page static HTML5 business template crafted for cold-chain pharma & telemetry logistics operators, freight forwarders, and supply-chain providers.

- **Template ID:** `ENTIU-LOGISTICS-002`
- **Creative Direction:** Cryo Slate (`#0D1520`), Ice Mint (`#2DD4BF`), and Telemetry Charcoal (`#152233`) dark telemetry console
- **Typography:** `Syne` (headings), `Plus Jakarta Sans` (body), `IBM Plex Mono` (telemetry/sensor tags) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Telemetry console hero, interactive thermal corridor selector (-70°C / 2–8°C / 15–25°C), 3 maritime cold-chain pillars, GDP lane table, port highlights, dispatch form
  2. `cold-corridors.html` — Filterable maritime reefer & air pharma corridors across Atlantic and Mediterranean hubs
  3. `gdp-compliance.html` — MHRA/EMA GDP audit process, 5-stage excursion response protocol, and calibration table
  4. `warehousing.html` — 6-tile portside cold-storage facility showcase and multi-zone chamber capacity table
  5. `fleet-telemetry.html` — Filterable dual-probe reefer telemetry matrix and cryo-container certification standards
  6. `dispatch.html` — Validated cold-chain dispatch booking form with thermal profile selector and SLA table

## 2. Installation & Deployment
1. Preview locally with any static HTTP server from the template root:
   ```bash
   python -m http.server 8000
   ```
   Then visit `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build tooling. Keep the `assets/` folder alongside all `.html` files so relative paths (`assets/img_01.jpg` through `assets/img_08.jpg`) resolve reliably.

## 3. Customization Guide (Palette & Fonts)
- **CSS Variables & Palette:** Edit the `:root` custom properties inside each page's `<style>` block (`--cryo-bg`, `--cryo-surf`, `--cryo-surf2`, `--cryo-ink`, `--cryo-muted`, `--cryo-mint`, `--cryo-foot`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and the heading/body `font-family` declarations.
- **Brand Copy & Contact:** Replace `Vektor Cold-Chain Logistics (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the reserved sample contact details (`+1 555-0142`, `cryo@vektor-demo.example`).
- **SEO Indexing:** Replace `<meta name="robots" content="noindex, nofollow" />` with `index, follow` before production launch.

## 4. Forms & Backend Setup
- All `<form>` elements validate required inputs, email format, and whitespace-only strings client-side using HTML5 `checkValidity()`, `pattern=".*\S.*"`, and an `aria-live="polite"` status region with zero page reload.
- To connect a live backend or FormSubmit / Formspree endpoint, add `action="https://formsubmit.co/your-desk@example.com"` with `method="POST"` or submit JSON via `fetch()` inside the form submit handler.
- Interactive controls: Thermal corridor telemetry selector (`index.html`), reefer lane filter (`cold-corridors.html`), sensor probe filter (`fleet-telemetry.html`), and validated dispatch forms (`index.html`, `dispatch.html`).

## 5. Commercial License & Wikimedia Commons Image Attributions
Licensed for commercial deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercially permitted licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Wikimedia Commons Source |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280x722 | CC BY-SA 4.0 | Downtowngal | Container ship NYK Themis at the Port of Los Angeles | https://commons.wikimedia.org/wiki/File:Container_ship_NYK_Themis_at_the_Port_of_Los_Angeles.jpg |
| 2 | `assets/img_02.jpg` | 1280x848 | CC BY-SA 4.0 | Florstein ( Telegram: WikiPhoto.Space ) | Container ship in Kronstadt | https://commons.wikimedia.org/wiki/File:Container_ship_in_Kronstadt.jpg |
| 3 | `assets/img_03.jpg` | 1280x853 | CC BY-SA 4.0 | Toatway | Container ship in the Port of Vigo | https://commons.wikimedia.org/wiki/File:Container_ship_in_the_Port_of_Vigo.jpg |
| 4 | `assets/img_04.jpg` | 1280x698 | CC BY-SA 4.0 | Downtowngal | View of Port of Los Angeles with container ships | https://commons.wikimedia.org/wiki/File:View_of_Port_of_Los_Angeles_with_container_ships.jpg |
| 5 | `assets/img_05.jpg` | 1280x845 | Public domain | James R. Tourtellotte | Aerial photograph of the Port of Miami Container Port | https://commons.wikimedia.org/wiki/File:Aerial_photograph_of_the_Port_of_Miami_Container_Port.jpg |
| 6 | `assets/img_06.jpg` | 1280x960 | CC BY-SA 4.0 | Jordiferrer | UASC container ship at Genoa - SECH | https://commons.wikimedia.org/wiki/File:UASC_container_ship_at_Genoa_-_SECH.jpg |
| 7 | `assets/img_07.jpg` | 1280x851 | CC BY-SA 4.0 | Albinfo | Durres harbor container ship | https://commons.wikimedia.org/wiki/File:Durres_harbor_container_ship.jpg |
| 8 | `assets/img_08.jpg` | 1280x928 | CC0 | Melenn14 | Port of Algeciras 2023 and BF CARODA ship | https://commons.wikimedia.org/wiki/File:Port_of_Algeciras_2023_and_BF_CARODA_ship.jpg |
