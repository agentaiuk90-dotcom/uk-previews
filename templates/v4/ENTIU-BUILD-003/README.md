# ENTIU-BUILD-003 — Foundry Works Contracting (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Foundry Works Contracting (Sample)** is a 6-page static HTML5 business template designed for commercial fit-out contractors, industrial warehouse loft conversions, structural steel specialists, and CAT-A/CAT-B interior builders.

- **Template ID:** `ENTIU-BUILD-003`
- **Creative Direction:** Concrete (`#E5E7EB`), Hazard Amber (`#D97706`), Carbon (`#111827`)
- **Typography:** `Archivo Black` (display headings) + `Roboto` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Industrial overview, safety KPI hero, 6-trade capability grid, fit-out scope estimator, tender table, inline site survey form, featured loft conversion
  2. `trades.html` — Detailed 6-trade commercial contracting breakdown and rigging logistics
  3. `projects.html` — Interactive sector filter and industrial conversion case portfolio
  4. `tender-specs.html` — Interactive trade package filter and NBS-style specification table
  5. `safety.html` — CDM 2015 compliance, crane/rigging protocols, and site audit ledger
  6. `site-survey.html` — Full commercial site survey booking form and pre-survey checklist

## 2. Quick Start & Deployment
1. Preview locally using any static server:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages**. Keep the `assets/` folder intact alongside all HTML pages.

## 3. Customization Guide
- **Colors & Contrast Guardrails:** Edit CSS custom properties in `<style>` (`--bg-concrete`, `--bg-carbon`, `--accent-amber`, `--amber-on-light`). Note: always pair `#D97706` button/badge backgrounds with `#111827` dark text for WCAG 2.2 AA compliance, and use `#92400E` on light `#E5E7EB` / `#FFFFFF` backgrounds.
- **Typography:** Swap `Archivo Black` / `Roboto` in the Google Fonts `<link>` and `.f-ind` / `body` CSS rules.
- **Brand Copy & Phone:** Replace `Foundry Works Contracting (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, and update the reserved demo phone (`+44 20 7946 0392`) and email (`tenders@foundryworks-demo.example`).
- **Robots Meta:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` upon going live.

## 4. Forms & Interactive UI Setup
- Both `index.html` (`#quickSurveyForm`) and `site-survey.html` (`#fullSurveyForm`) use HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` status confirmations.
- To wire live tender submissions, set `action="https://formspree.io/f/your-id"` with `method="POST"` or integrate your CRM/procurement webhook inside the submit event listener.

## 5. Commercial License & Image Attributions
This template package is licensed for commercial use under the ENTIU 4.0 template license. Local images under `assets/` are sourced from Wikimedia Commons under commercial-friendly licenses:

### Attribution Required (`CC BY 4.0`)
| File | Title | Author | License | Source |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_06.jpg` | Pioneer Warehouse Lofts Gaslamp Quarter, San Diego, California | Redideo | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Pioneer_Warehouse_Lofts_Gaslamp_Quarter,_San_Diego,_California.jpg |
| `assets/img_07.jpg` | 20230107 Construction Site Nuremberg | Flocci Nivis | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:20230107_Construction_Site_Nuremberg.jpg |
| `assets/img_08.jpg` | Cranes at construction site, Tresawls Road, Truro, Cornwall - December 2025 | Mutney | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Cranes_at_construction_site,_Tresawls_Road,_Truro,_Cornwall_-_December_2025.jpg |

### Public Domain & CC0 Assets (No Attribution Required)
- `assets/img_01.jpg` — *2005, Amsterdam photo of a view over the construction site Oosterdokseiland* by Fons Heijnsbroek (`CC0`, https://commons.wikimedia.org/wiki/File:2005,_Amsterdam_photo_of_a_view_over_the_construction_site_Oosterdokseiland,_seen_from_the_CS_Post_building._To_the_left_the_curving_river_IJ._City_photography_of_The_Netherlands_by_Fons_Heijnsbroek_-_free_download_photo.jpg)
- `assets/img_02.jpg` — *Construction site with crane parts on a truck in Ebisu, Shibuya, Tokyo* by Syced (`CC0`, https://commons.wikimedia.org/wiki/File:Construction_site_with_crane_parts_on_a_truck_in_Ebisu,_Shibuya,_Tokyo.jpg)
- `assets/img_03.jpg` — *Southern Cranes Liebherr mobile crane within the Mountbatten House construction site at Chatham Waterfront (3)* by Sunolafjagtenben-hur (`CC0`, https://commons.wikimedia.org/wiki/File:Southern_Cranes_Liebherr_mobile_crane_within_the_Mountbatten_House_construction_site_at_Chatham_Waterfront_(3).jpg)
- `assets/img_04.jpg` — *2006.10 - 'Building construction site & many scaffold tubes'* by Fons Heijnsbroek (`CC0`, https://commons.wikimedia.org/wiki/File:2006.10_-_%27Building_construction_site_%26_many_scaffold_tubes%27_-_Amsterdam_photos_and_pictures,_ath_the_construction_site,_at_the_Oosterdok_Docklands;_Dutch_city_%2B_geotag,_Fons_Heijnsbroek,_The_Netherlands_(27572224141).jpg)
- `assets/img_05.jpg` — *Tel aviv landscape crane construction site public domain 14* by Equalhuman (`CC0`, https://commons.wikimedia.org/wiki/File:Tel_aviv_landscape_crane_construction_site_public_domain_14.jpg)
