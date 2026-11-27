# ENTIU-BUILD-002 — Larch & Beam Architecture (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Larch & Beam Architecture (Sample)** is a 6-page static HTML5 business template crafted for passive-house timber architecture practices, eco-home studios, and custom mass-timber builders.

- **Template ID:** `ENTIU-BUILD-002`
- **Creative Direction:** Warm Birch (`#F8F5F0`), Cedar (`#8C5A3C`), Forest Charcoal (`#1F2924`)
- **Typography:** `DM Serif Display` (headings) + `Inter` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Studio overview, blueprint hero, 3-pillar passive-house metrics, U-value estimator, material preview, RIBA phases table
  2. `passive-systems.html` — CLT, post-and-beam larch, wood-fibre envelope, and MVHR assembly specifications
  3. `residences.html` — Interactive typology filter and completed timber residence portfolio
  4. `materials.html` — Interactive timber species inspector and structural grade specification matrix
  5. `process.html` — 5-stage architectural delivery timeline and joinery craft detail
  6. `commission.html` — Validated architectural commission brief form and consultation guide

## 2. Quick Start & Deployment
1. Preview locally by running a static HTTP server in this folder:
   ```bash
   python -m http.server 8000
   ```
   Then open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** without any build step. Keep the `assets/` folder alongside all `.html` files so relative image paths (`assets/img_01.jpg`..`img_08.jpg`) remain intact.

## 3. Customization Guide
- **Colors & CSS Variables:** Edit the `:root` custom properties inside each page's `<style>` block (`--bg-birch`, `--ink-forest`, `--accent-cedar`, `--muted-sage`, `--border-warm`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and `.f-disp` / `body` font-family declarations.
- **Brand Copy & Phone:** Replace `Larch & Beam Architecture (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the reserved demo contact details (`+44 20 7946 0184`, `studio@larchbeam-demo.example`).
- **SEO Indexing:** Replace `<meta name="robots" content="noindex, nofollow" />` with `index, follow` before publishing live.

## 4. Forms & Interactive UI Setup
- `commission.html` includes a client-side validated `<form id="commissionForm">` using HTML5 `checkValidity()`, `<input type="email" required>`, and an `aria-live="polite"` status banner.
- To connect real submissions, set `action="https://formspree.io/f/your-id"` with `method="POST"` or add `data-netlify="true"` and submit via `fetch()` inside the form's submit handler.
- The Passive-House U-Value Estimator (`index.html`), Typology Filter (`residences.html`), and Timber Species Inspector (`materials.html`) run purely in vanilla JavaScript with zero external dependencies.

## 5. Commercial License & Image Attributions
This template package is licensed for commercial deployment under the ENTIU 4.0 template license. Local photography in `assets/` originates from Wikimedia Commons under commercial-compatible licenses:

### Attribution Required (`CC BY 4.0` / `CC BY-SA 4.0`)
| File | Title | Author | License | Source |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_04.jpg` | Staircase modern | Nikolai Twin | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Staircase_modern.jpg |
| `assets/img_05.jpg` | Bahay ni Cabel Heritage Restaurant 2026-06-15Interior floors 09 | P1898 | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Bahay_ni_Cabel_Heritage_Restaurant_2026-06-15Interior_floors_09.jpg |
| `assets/img_08.jpg` | Vainiotie Ylä-Malmi | Kotivalo | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Vainiotie_Yl%C3%A4-Malmi.jpg |

### Public Domain & CC0 Assets (No Attribution Required)
- `assets/img_01.jpg` — *Timber lined house interior - Tasmanian House II* by PhotoArch1 (`CC0`, https://commons.wikimedia.org/wiki/File:Timber_lined_house_interior_-_Tasmanian_House_II.jpg)
- `assets/img_02.jpg` — *Snowy cabin in the woods (Unsplash)* by Ales Krivec aleskrivec (`CC0`, https://commons.wikimedia.org/wiki/File:Snowy_cabin_in_the_woods_(Unsplash).jpg)
- `assets/img_03.jpg` — *Modern Timber House Germany* by Ingolfson (`Public domain`, https://commons.wikimedia.org/wiki/File:Modern_Timber_House_Germany.jpg)
- `assets/img_06.jpg` — *Zelfbouwers raadplegen handleiding houtskeletbouw* by Zelfbouwer (`CC0`, https://commons.wikimedia.org/wiki/File:Zelfbouwers_raadplegen_handleiding_houtskeletbouw.jpg)
- `assets/img_07.jpg` — *Centre for Wooden Architecture, May 2026, interior, type of wood* by Bdx (`CC0`, https://commons.wikimedia.org/wiki/File:Centre_for_Wooden_Architecture,_May_2026,_interior,_type_of_wood.jpg)
