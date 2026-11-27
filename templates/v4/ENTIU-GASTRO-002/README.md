# ENTIU-GASTRO-002 — Krog Solvik (Sample)

**Template ID:** `ENTIU-GASTRO-002`  
**Version:** `1.0.0`  
**Industry:** Nordic Bistro & Natural Wine  
**Creative Direction:** Stone (`#ECEAE4`), Deep Moss (`#2F4236`) & Burnt Sienna (`#B4532A` / `#9A421E`) Split-Rail Editorial  
**Typography:** `Fraunces` (Display) & `Plus Jakarta Sans` (Body/UI)

> **Demo Disclosure:** `Krog Solvik (Sample)`, sample tasting menu rates, cellar allocations, and the reserved UK drama telephone (`+44 20 7946 0288`) are illustrative placeholders only. Replace all sample copy before launch.

---

## Pages Included (6 Business Pages)

1. `index.html` — Split Sticky Sidebar Shell, Seasonal Tasting Hero, Filterable Tasting Cards, Cellar Pairing Spotlight & Chef's Table Quick Reservation Form
2. `foraging.html` — Nordic Larder, Local Growers & Harvest Calendar Table
3. `tasting.html` — Interactive Dietary Tasting Menu (`Standard / Pescatarian / Botanical`)
4. `cellar.html` — Natural Wine Cellar, Filterable Bottle Ledger & Allocation Inquiry Form
5. `chefs-table.html` — Chef's Table, Garden Courtyard & Private Salon Formats
6. `reserve.html` — Table Reservation Form, Seating Policy & Opening Hours

---

## Installation & Deployment

1. Unzip the `ENTIU-GASTRO-002` archive directly onto any static web host (Netlify, Cloudflare Pages, Vercel, GitHub Pages, or Apache/Nginx).
2. Keep the `assets/` folder beside the HTML files so `assets/img_01.jpg`..`img_08.jpg` resolve cleanly.
3. No CSS preprocessor or JavaScript build step is needed; all styles and vanilla JS scripts are inline in each HTML file.
4. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before publishing.

---

## Customization Guide

- **Palette:** Edit `:root` CSS custom properties (`--bg: #ECEAE4`, `--moss: #2F4236`, `--sienna-text: #9A421E`, `--sienna-accent: #B4532A`, `--ink: #1A241E`). Small sienna text and button backgrounds are calibrated for WCAG 2.2 AA contrast.
- **Typography:** Swap the Google Fonts `<link>` in `<head>` and update `--font-display` / `--font-body`.
- **Copy & Menu Prices:** Update seasonal courses, cellar bottles, `(Sample)` brand markers, and `+44 20 7946 0288`.

---

## Form Setup

Reservation and cellar inquiry `<form>` elements on `index.html`, `cellar.html`, and `reserve.html` use HTML5 constraint validation (`required`, `type="email"`) with a client-side demo confirmation message.

To connect forms to your reservation system or email inbox:
1. Add `action="https://formsubmit.co/your-email@example.com"` and `method="POST"` (or connect to Resy/OpenTable/custom API via `fetch()`).
2. Remove the `event.preventDefault()` demo handler or display the server response inside the `.form-status` live region.

---

## Commercial License & Image Attribution

Template code and layout structure are licensed under the ENTIU Commercial Template License. Bundled photographs are sourced from Wikimedia Commons under commercial-compatible licenses; **attribution is required for `CC BY 4.0` and `CC BY-SA 4.0` assets (slots 5 and 8)**:

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×960 | `CC0` | Gerda Arendt | Lunch table on a balcony, Mainz | https://commons.wikimedia.org/wiki/File:Lunch_table_on_a_balcony,_Mainz.jpg |
| 2 | `assets/img_02.jpg` | 1280×853 | `CC0` | Brooke Lark brookelark | Classy meal for two (Unsplash) | https://commons.wikimedia.org/wiki/File:Classy_meal_for_two_(Unsplash).jpg |
| 3 | `assets/img_03.jpg` | 1280×853 | `CC0` | Jay Wennington jaywennington | Gourmet meal and white wine (Unsplash) | https://commons.wikimedia.org/wiki/File:Gourmet_meal_and_white_wine_(Unsplash).jpg |
| 4 | `assets/img_04.jpg` | 1280×960 | `Public domain` | Mattes | Table setting in a restaurant | https://commons.wikimedia.org/wiki/File:Table_setting_in_a_restaurant.JPG |
| 5 | `assets/img_05.jpg` | 1280×960 | **`CC BY 4.0`** | Vyacheslav Argenberg | Massandra Winery Cellars, Wine, Massandra, Crimea | https://commons.wikimedia.org/wiki/File:Massandra_Winery_Cellars,_Wine,_Massandra,_Crimea.jpg |
| 6 | `assets/img_06.jpg` | 1280×809 | `CC0` | Todd Diemer todd_diemer | In a vintage tavern (Unsplash) | https://commons.wikimedia.org/wiki/File:In_a_vintage_tavern_(Unsplash).jpg |
| 7 | `assets/img_07.jpg` | 1280×853 | `CC0` | Guillermo Nolasco guillermo_fn | After Work Drink (Unsplash) | https://commons.wikimedia.org/wiki/File:After_Work_Drink_(Unsplash).jpg |
| 8 | `assets/img_08.jpg` | 1280×964 | **`CC BY-SA 4.0`** | Sdkb | Crème brûlée at Babette's Fine Dining Restaurant | https://commons.wikimedia.org/wiki/File:Cr%C3%A8me_br%C3%BBl%C3%A9e_at_Babette%27s_Fine_Dining_Restaurant.jpg |
