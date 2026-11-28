# ENTIU-EVENTS-003 — Atelier Gala & Cultural Events (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Atelier Gala & Cultural Events (Sample)** is a self-contained 6-page static HTML5 business template crafted for **Cultural Galas, Launches & Event Production**.

- **Template ID:** `ENTIU-EVENTS-003`
- **Creative Direction:** Gallery Limestone, Deep Bordeaux & Matte Ink (Editorial Gallery Light)
- **Typography:** Bricolage Grotesque (display) + Outfit (body) via Google Fonts
- **Demo Contact (Reserved Fictional):** `+44 117 496 0652` · `curate@ateliergala-demo.example`
- **Included Pages (6):**
  1. `index.html` — Cultural production overview, format filter, run-of-show, and brief form
  2. `galas.html` — Patron dinners, museum after-hours receptions, and orchestral evenings
  3. `brand-launches.html` — Architectural product reveals and five-phase curatorial production
  4. `scenography.html` — Lighting rigs, acoustic staging, and venue compatibility table
  5. `partners.html` — Institutional venue roster, technical riders, and production FAQs
  6. `brief.html` — Curatorial event brief submission and production readiness guide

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
- **Brand Copy & Contacts:** Replace `Atelier Gala & Cultural Events (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and swap `+44 117 496 0652` and `curate@ateliergala-demo.example` for your live business details. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Interactive Setup
- Forms validate required fields via HTML5 `checkValidity()`, `pattern=".*\S.*"`, and `aria-live="polite"` confirmation panels without page reloads.
- Connect your live inquiry backend by wiring **FormSubmit**, **Formspree**, Netlify Forms, or a custom Cloudflare Worker endpoint inside each page's form submit handler.

## 5. Commercial License & Image Attributions
Licensed for commercial use under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercially permitted licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280x1707 | CC BY 4.0 | Rafał Siciński | Inauguracja Sosnowieckiego Dziedzińca Sztuki | https://commons.wikimedia.org/wiki/File:Inauguracja_Sosnowieckiego_Dziedzi%C5%84ca_Sztuki.jpg |
| 2 | `assets/img_02.jpg` | 1280x871 | Public domain | U.S. Army photo by Pfc. Michelle Lessard-Terry | 24-2 ROK-U S Alliance Veterans Conference and Gala Dinner (8736772) | https://commons.wikimedia.org/wiki/File:24-2_ROK-U_S_Alliance_Veterans_Conference_and_Gala_Dinner_(8736772).jpg |
| 3 | `assets/img_03.jpg` | 1280x853 | CC BY-SA 4.0 | PattayaPatrol | DFC 3524 A singer performs on a brightly lit stage with colorful spotlights and a large illuminated backdrop displaying stylized Thai script | https://commons.wikimedia.org/wiki/File:DFC_3524_A_singer_performs_on_a_brightly_lit_stage_with_colorful_spotlights_and_a_large_illuminated_backdrop_displaying_stylized_Thai_script.jpg |
| 4 | `assets/img_04.jpg` | 1280x960 | CC BY-SA 4.0 | Rhododendrites | Concert Hall (60128) | https://commons.wikimedia.org/wiki/File:Concert_Hall_(60128).jpg |
| 5 | `assets/img_05.jpg` | 1280x702 | CC BY-SA 4.0 | Lamiot | Ambiance Hall en soirée Palais des Beaux-Arts de Lille Octobre 2016 WikiMuseum 3 | https://commons.wikimedia.org/wiki/File:Ambiance_Hall_en_soir%C3%A9e_Palais_des_Beaux-Arts_de_Lille_Octobre_2016_WikiMuseum_3.jpg |
| 6 | `assets/img_06.jpg` | 1280x853 | CC0 | Mostafameraji | "Khanom" theater in Qom-Stage lighting-2016- Mustafa Meraji 01 | https://commons.wikimedia.org/wiki/File:%22Khanom%22_theater_in_Qom-Stage_lighting-2016-_Mustafa_Meraji_01.jpg |
| 7 | `assets/img_07.jpg` | 1280x1707 | Public domain | Ted Potters | 2024-09-24 London Royal Albert Hall interior - 01 | https://commons.wikimedia.org/wiki/File:2024-09-24_London_Royal_Albert_Hall_interior_-_01.jpg |
| 8 | `assets/img_08.jpg` | 1280x1707 | CC0 | Rose Musyoki | Exhibition opening 1 | https://commons.wikimedia.org/wiki/File:Exhibition_opening_1.jpg |
