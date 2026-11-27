# ENTIU-AUTO-002 — Brooklands Heritage Motors (Sample)

**Template ID:** `ENTIU-AUTO-002`  
**Version:** `1.0.0`  
**Industry:** Classic Heritage Auto Restoration  
**Creative Direction:** Warm Cream (`#F6F2E9`), Oxblood (`#6E1E1E`) & Heritage Brass (`#B58938`) Editorial Atelier  
**Typography:** `Cormorant Garamond` (Display) & `Work Sans` (Body/UI)

> **Demo Disclosure:** All brand names (`Brooklands Heritage Motors (Sample)`), commission estimates, workshop bays, and telephone numbers (`+44 20 7946 0142`) are illustrative sample placeholders for demonstration only. Replace them with your real business details prior to publishing.

---

## Pages Included (6 Business Pages)

1. `index.html` — Heritage Atelier Overview, Asymmetric Split Hero, Stage Selector, Heritage Timeline & Quick Estimate Form
2. `atelier.html` — The Atelier & Master Craftsmen Profiles
3. `restoration.html` — Restoration Disciplines, Interactive Bay Checklist & Benchmark Schedule
4. `marques.html` — Completed Marques Archive with Era Filtering
5. `commission.html` — Preservation, Mechanical & Concours Commission Tiers + Timeline Estimator
6. `inquire.html` — Chassis Assessment Booking Form & Transport Guide

---

## Installation & Deployment

1. Unzip the `ENTIU-AUTO-002` package into your web root or static hosting folder (`public_html/`, `dist/`, Netlify Drop, Vercel, Cloudflare Pages, or GitHub Pages).
2. Keep `assets/` alongside the `.html` files so `assets/img_01.jpg` through `assets/img_08.jpg` resolve via relative paths.
3. No build step, bundler, or Node.js runtime is required — every page is self-contained static HTML5 with inline CSS and vanilla JavaScript.
4. Before going live, update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` if you want search engines to index your production site.

---

## Customization Guide

- **Color Palette:** Edit the `:root` CSS custom properties inside `<style>` (`--bg: #F6F2E9`, `--surface: #EFE9DC`, `--ink: #1F1A17`, `--oxblood: #6E1E1E`, `--brass: #B58938`, `--dark-bar: #241715`). Contrast ratios are tuned for WCAG 2.2 AA compliance.
- **Typography:** Swap the Google Fonts `<link>` in `<head>` and update `--font-display` / `--font-body` in `:root`.
- **Copy & Pricing:** Replace `(Sample)` brand markers, sample commission hours/pricing, and the reserved Ofcom demo phone number (`+44 20 7946 0142`) across the 6 HTML files.
- **Photography:** Replace `assets/img_01.jpg`..`img_08.jpg` with your workshop photography and update `width`, `height`, and `alt` attributes accordingly.

---

## Form Setup

The quote and booking `<form>` elements on `index.html` and `inquire.html` currently use native HTML5 constraint validation (`required`, `type="email"`) paired with a client-side demo confirmation script (`event.preventDefault()`).

To connect forms to a live email or CRM backend on deployment:
1. Set `action="https://formsubmit.co/your-email@example.com"` (or Formspree / Netlify Forms / your custom API endpoint) and `method="POST"`.
2. Remove or adapt the `event.preventDefault()` demo handler once your server endpoint is configured, or submit via `fetch()` and show the server response in the `#form-status` live region.

---

## Commercial License & Image Attribution

Template code and layout structure are licensed under the ENTIU Standard Commercial Template License (per `entiu.store` terms). All 8 bundled local images (`assets/img_01.jpg`–`assets/img_08.jpg`) are sourced from Wikimedia Commons under commercial-safe `CC0` / `Public domain` licenses:

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×853 | `CC0` | Sean DuBois seandubois | Vintage car interior (Unsplash) | https://commons.wikimedia.org/wiki/File:Vintage_car_interior_(Unsplash).jpg |
| 2 | `assets/img_02.jpg` | 1280×960 | `CC0` | Ryan Tauss ryantauss | Interior vintage car. (Unsplash VhZwLM6DIdw) | https://commons.wikimedia.org/wiki/File:Interior_vintage_car._(Unsplash_VhZwLM6DIdw).jpg |
| 3 | `assets/img_03.jpg` | 1280×853 | `CC0` | Pietro De Grandi peter_mc_greats | Leather car interior (Unsplash) | https://commons.wikimedia.org/wiki/File:Leather_car_interior_(Unsplash).jpg |
| 4 | `assets/img_04.jpg` | 1280×960 | `CC0` | CZmarlin — Christopher Ziemnowicz | 1982 AMC Spirit liftback in Vintage Red metallic at PA meet 8of8 | https://commons.wikimedia.org/wiki/File:1982_AMC_Spirit_liftback_in_Vintage_Red_metallic_at_PA_meet_8of8.jpg |
| 5 | `assets/img_05.jpg` | 1280×853 | `CC0` | 先従隗始 | Toyota UP15 Sports 800 (23052111214) | https://commons.wikimedia.org/wiki/File:Toyota_UP15_Sports_800_(23052111214).jpg |
| 6 | `assets/img_06.jpg` | 1280×1280 | `CC0` | Edward Bowden edwardbowden | Orange sports classic car (Unsplash) | https://commons.wikimedia.org/wiki/File:Orange_sports_classic_car_(Unsplash).jpg |
| 7 | `assets/img_07.jpg` | 1280×894 | `Public domain` | Bull-Doser at English Wikipedia | BMW 5-Series E39 Sedan (Toronto Spring '12 Classic Car Auction) | https://commons.wikimedia.org/wiki/File:BMW_5-Series_E39_Sedan_(Toronto_Spring_%2712_Classic_Car_Auction).jpg |
| 8 | `assets/img_08.jpg` | 1280×960 | `Public domain` | Rudolph.A.furtado | 'Vintage Austin' at 'Mumbai Vintage car Rally-2010' | https://commons.wikimedia.org/wiki/File:%27Vintage_Austin%27_at_%27Mumbai_Vintage_car_Rally-2010%27.jpg |
