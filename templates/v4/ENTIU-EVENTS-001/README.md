# ENTIU-EVENTS-001 — Marquee & Co. Weddings (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Marquee & Co. Weddings (Sample)** is a self-contained 6-page static HTML5 business template crafted for **Architectural Weddings & Private Events**.

- **Template ID:** `ENTIU-EVENTS-001`
- **Creative Direction:** Silk Ivory, Sage Moss & Deep Charcoal (Romantic Editorial Light)
- **Typography:** Instrument Serif (display) + DM Sans (body) via Google Fonts
- **Demo Contact (Reserved Fictional):** `+44 20 7946 0644` · `atelier@marqueeco-demo.example`
- **Included Pages (6):**
  1. `index.html` — Home overview, estate capacities, and quick consultation form
  2. `weddings.html` — Filterable seasonal wedding formats and full-weekend production
  3. `florals-tablescape.html` — Botanical tablescapes, linen curation, and five-stage design process
  4. `venues.html` — Estate glasshouses, historic halls, and structural capacity matrix
  5. `portfolio.html` — Recent celebrations, seasonal guest logistics, and planner Q&A
  6. `consultation.html` — Direct consultation booking brief and planning checklist

## 2. Installation & Deployment
1. Preview locally with any static HTTP server from the template root:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy or host directly on **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages**. Keep the `assets/` directory alongside all `.html` files so relative paths remain intact.

## 3. Customization Guide
- **Palette & WCAG AA Contrast:** All color tokens are defined in `:root` inside each page's `<style>` block (`--bg`, `--surf`, `--surf2`, `--ink`, `--muted`, `--accent`, `--accent-ink`, `--foot`, `--foot-ink`, `--foot-muted`). Maintain `>= 4.5:1` text contrast when customizing colors.
- **Fonts:** Update the Google Fonts `<link>` and CSS `font-family` rules (`--font-display`, `--font-body`) to customize typography.
- **Brand Copy & Contacts:** Replace `Marquee & Co. Weddings (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and swap `+44 20 7946 0644` and `atelier@marqueeco-demo.example` for your live business details. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Interactive Setup
- Forms validate required fields via HTML5 `checkValidity()`, `pattern=".*\S.*"`, and `aria-live="polite"` confirmation panels without page reloads.
- Connect your live inquiry backend by wiring **FormSubmit**, **Formspree**, Netlify Forms, or a custom Cloudflare Worker endpoint inside each page's form submit handler.

## 5. Commercial License & Image Attributions
Licensed for commercial use under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercially permitted licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280x960 | CC BY-SA 4.0 | Александровы АГ | 0113Ha. St. Petersburg. Vladimir Palace (interior) | https://commons.wikimedia.org/wiki/File:0113Ha._St._Petersburg._Vladimir_Palace_(interior).jpg |
| 2 | `assets/img_02.jpg` | 1280x854 | CC BY-SA 4.0 | Bhullargraphic | Legant table setting with white floral centerpiece | https://commons.wikimedia.org/wiki/File:Legant_table_setting_with_white_floral_centerpiece.jpg |
| 3 | `assets/img_03.jpg` | 1280x960 | CC BY-SA 4.0 | Sean Glossop | Conservatory Welsh Botanical Gardens | https://commons.wikimedia.org/wiki/File:Conservatory_Welsh_Botanical_Gardens.jpg |
| 4 | `assets/img_04.jpg` | 1280x856 | CC BY-SA 4.0 | AndyScott | Great Chalfield Manor 01 | https://commons.wikimedia.org/wiki/File:Great_Chalfield_Manor_01.jpg |
| 5 | `assets/img_05.jpg` | 1000x670 | CC BY-SA 4.0 | LadyRaeburn | Wedding pavilion | https://commons.wikimedia.org/wiki/File:Wedding_pavilion.jpg |
| 6 | `assets/img_06.jpg` | 1280x1203 | Public domain | Didier Descouens | (Venice) Neoclassical rooms - The round room - Ceiling and chandelier - Correr Museum | https://commons.wikimedia.org/wiki/File:(Venice)_Neoclassical_rooms_-_The_round_room_-_Ceiling_and_chandelier_-_Correr_Museum.jpg |
| 7 | `assets/img_07.jpg` | 1280x1707 | CC0 | Warren LeMay from Cincinnati, OH, United States | Banquet Hall, Biltmore House, Biltmore Estate, Asheville, NC (45812655515) | https://commons.wikimedia.org/wiki/File:Banquet_Hall,_Biltmore_House,_Biltmore_Estate,_Asheville,_NC_(45812655515).jpg |
| 8 | `assets/img_08.jpg` | 1280x960 | CC0 | Warren LeMay from Cincinnati, OH, United States | Banquet Hall, Biltmore House, Biltmore Estate, Asheville, NC (46003613804) | https://commons.wikimedia.org/wiki/File:Banquet_Hall,_Biltmore_House,_Biltmore_Estate,_Asheville,_NC_(46003613804).jpg |
