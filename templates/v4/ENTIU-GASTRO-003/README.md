# ENTIU-GASTRO-003 — Kurohana Ramen Bar (Sample)

**Template ID:** `ENTIU-GASTRO-003`  
**Version:** `1.0.0`  
**Industry:** Tokyo Ramen & Izakaya Bar  
**Creative Direction:** Charcoal (`#161412`), Vermilion (`#D9381E` / `#B82912`) & Warm Rice (`#FAF5EB`) Poster Brutalism  
**Typography:** `Syne` (Poster Display) & `DM Sans` (Body/UI)

> **Demo Disclosure:** `Kurohana Ramen Bar (Sample)`, sample menu pricing, counter seating waves, and the reserved US phone number (`+1 555-0188`) are illustrative placeholders only. Replace all demo details prior to publishing.

---

## Pages Included (6 Business Pages)

1. `index.html` — Poster Hero, Interactive Ticket-Booth Bowl Builder, 5-Dish Broth Strip, Filterable Counter Schedule Table & Ramen Club Newsletter Form
2. `broths.html` — 18-Hour Broths, Tare Specifications & Dashi Aging Notes
3. `izakaya.html` — Late-Night Small Plates, Chashu Donburi & Sake/Highball Pour Table
4. `craft.html` — High-Hydration Kansui Noodle Craft & Counter Etiquette
5. `seating.html` — Walk-In Counter Waves, Weekly Hours & Late-Night Last Order Notice
6. `tickets.html` — Interactive Ticket-Booth Pre-Order Form & Allergen Matrix

---

## Installation & Deployment

1. Unzip the `ENTIU-GASTRO-003` package into any static host directory (`public_html/`, Cloudflare Pages, Netlify, Vercel, or GitHub Pages).
2. Keep `assets/` alongside the `.html` files so `assets/img_01.jpg`..`img_08.jpg` load properly.
3. No build step or external CSS/JS runtime is required — all styling and ticket-booth interactivity are self-contained inside each HTML page.
4. Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` when launching live.

---

## Customization Guide

- **Palette:** Edit `:root` CSS variables (`--bg: #161412`, `--surface: #201C18`, `--surface-ticket: #FAF5EB`, `--vermilion-btn: #B82912`, `--vermilion-text: #F25C43`). Button fills and small text colors are tuned to satisfy WCAG 2.2 AA contrast.
- **Typography:** Swap the Google Fonts `<link>` in `<head>` and update `--font-display` / `--font-body`. Notice `clamp()` sizing on `Syne` headings prevents overflow at `320px` and `375px` mobile widths.
- **Copy & Sample Menu:** Replace `(Sample)` titles, USD menu rates, and `+1 555-0188`.

---

## Form Setup

The newsletter and ticket-booth `<form>` elements on `index.html` and `tickets.html` use HTML5 constraint validation (`required`, `type="email"`) with a client-side demo confirmation message.

To connect forms to a real email list or kitchen pre-order backend:
1. Add `action="https://formsubmit.co/your-email@example.com"` and `method="POST"` (or post JSON via `fetch()` to your POS/webhook).
2. Replace the `event.preventDefault()` demo handler with your live submission callback and display server confirmation in `.form-status`.

---

## Commercial License & Image Attribution

Template code and layout structure are licensed under the ENTIU Commercial Template License. Bundled photographs are sourced from Wikimedia Commons under commercial-compatible licenses; **attribution is required for `CC BY 4.0` asset (slot 8)**:

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×960 | `CC0` | Andy Li | Pork Chashu Bowl (M) - Goemon Ramen Bar | https://commons.wikimedia.org/wiki/File:Pork_Chashu_Bowl_(M)_-_Goemon_Ramen_Bar.jpg |
| 2 | `assets/img_02.jpg` | 1280×960 | `CC0` | Miscellaneous contributor | Shoyu Ramen with Sushi and Tempura | https://commons.wikimedia.org/wiki/File:Shoyu_Ramen_with_Sushi_and_Tempura.jpg |
| 3 | `assets/img_03.jpg` | 1280×1280 | `CC0` | Lizette Carrasco lizivonne | Bowl of Ramen (Unsplash 1RyWImEc7K4) | https://commons.wikimedia.org/wiki/File:Bowl_of_Ramen_(Unsplash_1RyWImEc7K4).jpg |
| 4 | `assets/img_04.jpg` | 1280×961 | `CC0` | Douglas Perkins | Bowl of miso ramen | https://commons.wikimedia.org/wiki/File:Bowl_of_miso_ramen.jpg |
| 5 | `assets/img_05.jpg` | 1280×960 | `CC0` | Douglas Paul Perkins | Ramen with eggs | https://commons.wikimedia.org/wiki/File:Ramen_with_eggs.jpg |
| 6 | `assets/img_06.jpg` | 1280×1707 | `CC0` | GiveMeMollusks | Bowl of shio ramen with pork | https://commons.wikimedia.org/wiki/File:Bowl_of_shio_ramen_with_pork.jpg |
| 7 | `assets/img_07.jpg` | 1170×1534 | `CC0` | Redpanda1302 | Ramen in Mexico City | https://commons.wikimedia.org/wiki/File:Ramen_in_Mexico_City.jpg |
| 8 | `assets/img_08.jpg` | 1280×960 | **`CC BY 4.0`** | Shisma | Ramen Bowl 2 | https://commons.wikimedia.org/wiki/File:Ramen_Bowl_2.jpg |
