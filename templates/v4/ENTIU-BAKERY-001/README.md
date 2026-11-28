# ENTIU-BAKERY-001 — Hearth & Crumb Bakehouse (Sample)

**Template ID:** `ENTIU-BAKERY-001`  
**Version:** `4.0.0`  
**Industry:** Stone-Milled Sourdough & Artisan Bakery  
**Creative Direction:** Flour Cream (`#FBF7F0`), Crust Sienna (`#9C4221`) & Espresso (`#291D14`) Warm Rustic Bakehouse  
**Typography:** `Fraunces` (Display/Headings) & `Work Sans` (Body/UI)

> **Demo Disclosure:** `Hearth & Crumb Bakehouse (Sample)`, daily oven pull schedules, GBP loaf pricing, and the reserved UK Ofcom drama phone number (`+44 20 7946 0531`) are illustrative placeholders only. Replace all demo contact details prior to publishing.

---

## Pages Included (6 Business Pages)

1. `index.html` — Hearth Hero, Today's Hearth Pulls Ledger, 4 Signature Loaf Cards, Filterable Oven Timetable, Stone Mill & Baguette Features, and Counter Loaf Pre-Order Form
2. `sourdough.html` — Interactive Grain-Profile Filterable Sourdough Catalogue (`Heritage Wheat` / `Rye & Seeded`)
3. `viennoiserie.html` — Morning Viennoiserie, Poolish Baguettes & Filled Market Ficelles
4. `flour-mill.html` — Organic Single-Estate Grain Sourcing & Stone-Milled Extraction Table
5. `bake-schedule.html` — Weekly Oven Timetable Filter, Counter Notes & Cross-Contact Allergen FAQ
6. `pre-order.html` — Full Loaf & Weekend Box Reservation Form, Collection Checklist & Trade Lead-Time Table

---

## Installation & Deployment

1. Unzip the `ENTIU-BAKERY-001` package onto any static host (`public_html/`, Cloudflare Pages, Netlify, Vercel, or GitHub Pages).
2. Keep `assets/` alongside the `.html` files so `assets/img_01.jpg`..`img_08.jpg` resolve cleanly.
3. Zero build step or external CSS/JS framework is required — all styling and interactive filtering/form logic are self-contained inside each HTML document.
4. Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` when launching live.

---

## Customization Guide

- **Palette:** Edit `:root` CSS custom properties (`--hc-bg: #FBF7F0`, `--hc-surf: #FFFFFF`, `--hc-surf2: #F1E8DA`, `--hc-ink: #291D14`, `--hc-accent: #9C4221`). All foreground/background pairs exceed WCAG 2.2 AA contrast (`>= 6.12:1`).
- **Typography:** Swap the Google Fonts `<link>` in `<head>` and update `--hc-disp` / `--hc-body`. Display headings use `clamp()` scaling to prevent overflow down to `320px`.
- **Copy & Pricing:** Replace `(Sample)` titles, oven pull times, GBP rates, and `+44 20 7946 0531`.

---

## Form Setup

The loaf pre-order `<form>` elements on `index.html` and `pre-order.html` enforce HTML5 constraint validation (`required`, `type="email"`, `pattern=".*\S.*"`) with an `aria-live="polite"` client-side demo confirmation message.

To connect forms to a live email inbox or bakery POS backend:
1. Add `action="https://formsubmit.co/your-email@example.com"` and `method="POST"` (or submit JSON via `fetch()` to your order endpoint).
2. Replace the `e.preventDefault()` demo handler with your live submission handler and render the server confirmation inside `.form-status`.

---

## Commercial License & Image Attribution

Template markup, CSS, and interactive scripts are licensed under the ENTIU Commercial Template License. All 8 bundled photographs are sourced from Wikimedia Commons under commercial-compatible licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×826 | `CC BY-SA 4.0` | Tomascastelazo | Home made sour dough bread | https://commons.wikimedia.org/wiki/File:Home_made_sour_dough_bread.jpg |
| 2 | `assets/img_02.jpg` | 1280×854 | `CC BY-SA 4.0` | Virtual-Pano | 6312 sourdough bread | https://commons.wikimedia.org/wiki/File:6312_sourdough_bread.jpg |
| 3 | `assets/img_03.jpg` | 1280×1707 | `CC BY-SA 4.0` | Kylakh | Homemade Sourdough Bread with Oil | https://commons.wikimedia.org/wiki/File:Homemade_Sourdough_Bread_with_Oil.jpg |
| 4 | `assets/img_04.jpg` | 864×576 | `Public domain` | Own work | Chocolate-coloured sourdough bread | https://commons.wikimedia.org/wiki/File:Chocolate-coloured_sourdough_bread.jpeg |
| 5 | `assets/img_05.jpg` | 1280×853 | `CC BY 4.0` | AIDEPCUL | Tandir nonlarini ko‘rsatayotgan novvoy | https://commons.wikimedia.org/wiki/File:Tandir_nonlarini_ko%E2%80%98rsatayotgan_novvoy.jpg |
| 6 | `assets/img_06.jpg` | 1280×960 | `CC BY-SA 4.0` | Pierre.hamelin | Pâtons de baguettes | https://commons.wikimedia.org/wiki/File:P%C3%A2tons_de_baguettes.jpg |
| 7 | `assets/img_07.jpg` | 1280×853 | `CC BY-SA 4.0` | Boulanger: Nat / Photographer: Nat | Sandwichs classiques | https://commons.wikimedia.org/wiki/File:Sandwichs_classiques.jpg |
| 8 | `assets/img_08.jpg` | 1280×827 | `CC BY-SA 4.0` | Aeroceanaute | Pain de campagne graines | https://commons.wikimedia.org/wiki/File:Pain_de_campagne_graines.jpg |
