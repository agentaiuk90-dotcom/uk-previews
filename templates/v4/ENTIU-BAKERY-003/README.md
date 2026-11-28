# ENTIU-BAKERY-003 — Korn & Rye Nordisk Bageri (Sample)

**Template ID:** `ENTIU-BAKERY-003`  
**Version:** `4.0.0`  
**Industry:** Nordic Rye Bakery & Fika Patisserie  
**Creative Direction:** Birch Paper (`#F4F5F7`), Nordic Blueberry (`#2B4C7E`) & Deep Slate (`#18202C`) Minimalist Scandi Bakery  
**Typography:** `DM Serif Display` (Headings) & `Karla` (Body/UI)

> **Demo Disclosure:** `Korn & Rye Nordisk Bageri (Sample)`, GBP counter prices, espresso calibrations, and the reserved UK Ofcom phone number (`+44 121 496 0540`) are illustrative placeholders only. Replace all demo details before live deployment.

---

## Pages Included (6 Business Pages)

1. `index.html` — Nordic Diptych Hero, Filterable Counter Menu Table, 3 Morning Bake Cards, Coffee Bar Calibration Aside & Wholesale Fika Form
2. `rye-loaves.html` — Filterable 100% Rye Rugbrød & Wheat-Rye Hybrid Loaves
3. `fika-buns.html` — Cinnamon Knots, Cardamom Buns, Pecan Swirls & Cake Counter
4. `coffee-bar.html` — Light-Roast Espresso Machine Craft & Coffee-Bake Pairing Table
5. `wholesale.html` — Café & Hospitality Wholesale Tiers + Trade FAQ
6. `catering.html` — Office Fika Tray & Filter Coffee Flask Booking Form + Allergen Reference

---

## Installation & Deployment

1. Unzip the `ENTIU-BAKERY-003` package into any static web server (`public_html/`, Cloudflare Pages, Netlify, Vercel, or GitHub Pages).
2. Keep `assets/` alongside the `.html` files so `assets/img_01.jpg`..`img_08.jpg` load properly.
3. No build tools or external CSS frameworks are required — styling, menu filtering, and form validation are self-contained.
4. Switch `<meta name="robots" content="noindex, nofollow" />` to `index, follow` when publishing live.

---

## Customization Guide

- **Palette:** Edit `:root` CSS tokens (`--kr-bg: #F4F5F7`, `--kr-surf: #FFFFFF`, `--kr-ink: #18202C`, `--kr-accent: #2B4C7E`). Every text/surface pair achieves `>= 6.32:1` WCAG 2.2 AA contrast.
- **Typography:** Swap the Google Fonts `<link>` in `<head>` and update `--kr-disp` / `--kr-body`.
- **Copy & Pricing:** Replace `(Sample)` titles, GBP rates, and `+44 121 496 0540`.

---

## Form Setup

The wholesale and fika catering `<form>` elements on `index.html` and `catering.html` validate required fields (`required`, `type="email"`, `pattern=".*\S.*"`) and display an `aria-live="polite"` client-side demo confirmation.

To connect forms to a live inbox or catering system:
1. Add `action="https://formsubmit.co/your-email@example.com"` and `method="POST"` (or submit JSON via `fetch()`).
2. Replace the `e.preventDefault()` demo handler with your live submission callback and update `.form-status`.

---

## Commercial License & Image Attribution

Template layout, CSS, and interactive scripts are licensed under the ENTIU Commercial Template License. All 8 bundled images are sourced from Wikimedia Commons under commercial-compatible licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×853 | `CC0` | Wilfredor | Espresso machine and counter of a coffee bar in Rome | https://commons.wikimedia.org/wiki/File:Espresso_machine_and_counter_of_a_coffee_bar_in_Rome.jpg |
| 2 | `assets/img_02.jpg` | 1280×853 | `CC0` | Nathan Dumlao nate_dumlao | Passion Pour (Unsplash) | https://commons.wikimedia.org/wiki/File:Passion_Pour_(Unsplash).jpg |
| 3 | `assets/img_03.jpg` | 1280×853 | `CC BY-SA 4.0` | Abdulrohmatt | Cup of coffee with latte art 2016 | https://commons.wikimedia.org/wiki/File:Cup_of_coffee_with_latte_art_2016.jpg |
| 4 | `assets/img_04.jpg` | 1080×1080 | `CC BY-SA 4.0` | Jackiegeorges92321 | Compass Coffee Lattes | https://commons.wikimedia.org/wiki/File:Compass_Coffee_Lattes.jpg |
| 5 | `assets/img_05.jpg` | 1280×960 | `CC0` | Andy Li | Cinnamon bun - Black Mocha 2024-01-08 | https://commons.wikimedia.org/wiki/File:Cinnamon_bun_-_Black_Mocha_2024-01-08.jpg |
| 6 | `assets/img_06.jpg` | 1280×964 | `CC0` | Andy Li | Pecan & Caramel Cinnamon Bun and Kinder Bueno Cinnamon Bun - Swedish Baking Studio 2026-07-12 | https://commons.wikimedia.org/wiki/File:Pecan_%26_Caramel_Cinnamon_Bun_and_Kinder_Bueno_Cinnamon_Bun_-_Swedish_Baking_Studio_2026-07-12.jpg |
| 7 | `assets/img_07.jpg` | 1280×1112 | `CC BY-SA 4.0` | Tarasna0922 | A loaf of wheat and rye bread | https://commons.wikimedia.org/wiki/File:A_loaf_of_wheat_and_rye_bread.jpg |
| 8 | `assets/img_08.jpg` | 1280×964 | `CC0` | Andy Li | Baileys Chocolate Cake - Cafe Coho 2026-01-08 | https://commons.wikimedia.org/wiki/File:Baileys_Chocolate_Cake_-_Cafe_Coho_2026-01-08.jpg |
