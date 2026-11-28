# ENTIU-PLUMB-003 — Mercer & Brass Bathworks (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Mercer & Brass Bathworks (Sample)** is a 6-page static HTML5 business template tailored for architectural bathrooms & brassware plumbing firms.

- **Template ID:** `ENTIU-PLUMB-003`
- **Creative Direction:** Architectural Charcoal, Porcelain & Brushed Bronze (`#FAF9F7`, `#FFFFFF`, `#7C5824`, `#1C1917`)
- **Typography:** Cormorant Garamond (display) + DM Sans (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Architectural gallery hero, 4-card brassware showcase, stonework feature, showroom aside, and consultation form
  2. `wetrooms.html` — Flush linear drainage, acoustic waterproofing membranes, and bespoke steam enclosures
  3. `brassware-catalogue.html` — Concealed thermostatic valve pressure specs, flow-rate calculator, and PVD finish guide
  4. `portfolio.html` — Completed townhouse and loft bathroom installations with interactive room typology filter
  5. `tiling-stonework.html` — Honed limestone & porcelain specification tiers and full turn-key installation schedule
  6. `consultation.html` — Validated Clerkenwell showroom appointment form with architectural brief intake

## 2. Install & Deploy
1. Preview locally using any static HTTP server from this template directory:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or any static web host with zero build step. Keep the `assets/` folder beside the `.html` files so `assets/img_01.jpg`..`img_08.jpg` load properly.

## 3. Customize Palette, Fonts & Brand Copy
- **Palette & CSS Variables:** Adjust `--bg`, `--surface`, `--alt`, `--border`, `--text`, `--muted`, `--accent`, and `--footer-bg` in the `<style>` `:root` block of each HTML file.
- **Typography:** Update the Google Fonts `<link>` in `<head>` and `h1, h2, .f-disp` / `body` font-family declarations.
- **Brand Replacement:** Replace `Mercer & Brass Bathworks (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, swap the reserved demo contact details (`+44 20 7946 0433`, `studio@mercerbrass-sample.example`, `42 Clerkenwell Green, London`), and change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before launch.

## 4. Form & Interactive Setup
- Both `index.html` and `consultation.html` include HTML5-validated `<form>` elements using `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` DOM status feedback without page reload.
- To connect live email delivery, add `action="https://formspree.io/f/your-form-id" method="POST"` or wire a `fetch()` POST to your FormSubmit / Worker endpoint inside the submit listener.

## 5. Commercial License & Wikimedia Commons Image Attribution
All 8 local photographs in `assets/` were sourced from Wikimedia Commons under commercial-compatible licenses (`CC0`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Bathroom of Khan Pool Suite in Amantaka luxury Resort & Hotel in Luang Prabang Laos | Basile Morin | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Bathroom_of_Khan_Pool_Suite_in_Amantaka_luxury_Resort_%26_Hotel_in_Luang_Prabang_Laos.jpg |
| `assets/img_02.jpg` | Modern Bathroom Countertop | XanderL | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Modern_Bathroom_Countertop.jpg |
| `assets/img_03.jpg` | Private bathtub at Ryonggang Hot Spring Spa House (10073070755) | Uri Tours | CC BY-SA 2.0 | https://commons.wikimedia.org/wiki/File:Private_bathtub_at_Ryonggang_Hot_Spring_Spa_House_(10073070755).jpg |
| `assets/img_04.jpg` | Red modern bathroom interior. (51528276166) | Nenad Stojkovic | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Red_modern_bathroom_interior._(51528276166).jpg |
| `assets/img_05.jpg` | Toilet, shower, etc. in a bathroom in small hotel in Tysnes, Hordaland, Norway 2018-03-18 A. Also wall and floor tiles | Wolfmann | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Toilet,_shower,_etc._in_a_bathroom_in_small_hotel_in_Tysnes,_Hordaland,_Norway_2018-03-18_A._Also_wall_and_floor_tiles.jpg |
| `assets/img_06.jpg` | Modern bathroom design featuring shower enclosure, circular mirror, and stylish decor in a small space renovation | Shixart1985 | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Modern_bathroom_design_featuring_shower_enclosure,_circular_mirror,_and_stylish_decor_in_a_small_space_renovation.jpg |
| `assets/img_07.jpg` | Bathroom Faucet | Stilfehler | CC0 | https://commons.wikimedia.org/wiki/File:Bathroom_Faucet.jpg |
| `assets/img_08.jpg` | Luxury sink | Amin | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Luxury_sink.jpg |
