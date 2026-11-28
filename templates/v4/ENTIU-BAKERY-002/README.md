# ENTIU-BAKERY-002 — Maison Éclair Patisserie (Sample)

**Template ID:** `ENTIU-BAKERY-002`  
**Version:** `4.0.0`  
**Industry:** French Patisserie, Entremets & Fine Bakery  
**Creative Direction:** Velvet Plum (`#1A1118`), Champagne Ivory (`#FAF4F6`) & Gold Leaf (`#E6B88A`) Nocturnal Luxury Patisserie  
**Typography:** `Playfair Display` (Headings) & `Lato` (Body/UI)

> **Demo Disclosure:** `Maison Éclair Patisserie (Sample)`, USD patisserie prices, tasting windows, and the reserved US phone number (`+1 555-0177`) are illustrative placeholders only. Replace all sample details before publishing.

---

## Pages Included (6 Business Pages)

1. `index.html` — Salon Hero Diptych, Filterable 5-Creation Vitrine, Interactive Celebration Tier Estimator, Salon Service Table & Tasting Box Form
2. `patisserie.html` — Filterable Viennoiserie, Éclairs & Chocolate Tart Catalogue
3. `bespoke-cakes.html` — Tiered Entremets & Wedding Cake Architectures
4. `macarons.html` — Macaron d'Amiens Gift Coffrets & Seasonal Flavour Allergen Matrix
5. `atelier.html` — Lamination, Choux Baking & Chocolate Tempering Disciplines
6. `commissions.html` — Full Bespoke Cake & Gift Box Commission Form + Lead-Time Table

---

## Installation & Deployment

1. Unzip the `ENTIU-BAKERY-002` archive into any static web host (`public_html/`, Cloudflare Pages, Netlify, Vercel, or GitHub Pages).
2. Keep `assets/` next to the `.html` files so `assets/img_01.jpg`..`img_08.jpg` load locally.
3. No build pipeline or external CSS framework is needed — all dark-salon styling, filters, and estimators are embedded cleanly.
4. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` upon production launch.

---

## Customization Guide

- **Palette:** Edit `:root` CSS variables (`--me-bg: #1A1118`, `--me-surf: #261923`, `--me-ink: #FAF4F6`, `--me-accent: #E6B88A`). Every foreground/background pair exceeds WCAG 2.2 AA (`>= 8.80:1`).
- **Typography:** Swap the Google Fonts `<link>` in `<head>` and update `--me-disp` / `--me-body`.
- **Copy & Pricing:** Replace `(Sample)` titles, USD prices, and `+1 555-0177`.

---

## Form Setup

The tasting box and bespoke commission `<form>` elements on `index.html` and `commissions.html` validate required fields (`required`, `type="email"`, `pattern=".*\S.*"`) and display an `aria-live="polite"` demo confirmation.

To connect forms to a live salon inbox or order desk:
1. Add `action="https://formsubmit.co/your-email@example.com"` and `method="POST"` (or submit JSON via `fetch()`).
2. Replace the `e.preventDefault()` demo callback with your live submission handler and update `.form-status`.

---

## Commercial License & Image Attribution

Template layout, CSS, and interactive JavaScript are licensed under the ENTIU Commercial Template License. All 8 bundled images are sourced from Wikimedia Commons under commercial-compatible licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1200×1600 | `CC0` | Herry Wibisono ( herryway ) | Croissants au beurre (18953292873) | https://commons.wikimedia.org/wiki/File:Croissants_au_beurre_(18953292873).jpg |
| 2 | `assets/img_02.jpg` | 1280×697 | `Public domain` | Eedo Bee at en.wikipedia | Croissant rising | https://commons.wikimedia.org/wiki/File:Croissant_rising.jpg |
| 3 | `assets/img_03.jpg` | 1222×1218 | `CC BY-SA 4.0` | Jeancatteau2017 | Macaron d'Amiens | https://commons.wikimedia.org/wiki/File:Macaron_d%27Amiens.jpg |
| 4 | `assets/img_04.jpg` | 960×720 | `CC BY-SA 4.0` | Macaron le petit français | Magasin Le Petit Francais | https://commons.wikimedia.org/wiki/File:Magasin_Le_Petit_Francais.jpg |
| 5 | `assets/img_05.jpg` | 1280×853 | `CC BY-SA 4.0` | PattayaPatrol | DFC 4093 Assorted mini cream-topped pastries drizzled with fruit sauce and chocolate ready to tempt at the bakery counter | https://commons.wikimedia.org/wiki/File:DFC_4093_Assorted_mini_cream-topped_pastries_drizzled_with_fruit_sauce_and_chocolate_ready_to_tempt_at_the_bakery_counter.jpg |
| 6 | `assets/img_06.jpg` | 1280×1792 | `CC BY 4.0` | Clement Lupu | Tarta cu ciocolata si capsuni - Student Fest USVT Timisoara 2026 | https://commons.wikimedia.org/wiki/File:Tarta_cu_ciocolata_si_capsuni_-_Student_Fest_USVT_Timisoara_2026.jpg |
| 7 | `assets/img_07.jpg` | 1280×960 | `CC BY-SA 4.0` | Thomon | Éclairs et gâteaux | https://commons.wikimedia.org/wiki/File:%C3%89clairs_et_g%C3%A2teaux.jpg |
| 8 | `assets/img_08.jpg` | 1280×960 | `CC0` | Syced | Éclair au marron à Tokyo | https://commons.wikimedia.org/wiki/File:%C3%89clair_au_marron_%C3%A0_Tokyo.jpg |
