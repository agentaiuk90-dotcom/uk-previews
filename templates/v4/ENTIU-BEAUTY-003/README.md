# ENTIU-BEAUTY-003 — Atelier Voss Hair Studio (Sample)

A 6-page static HTML5 + Tailwind CSS editorial hair & color studio template built for ENTIU GLOBAL 4.0. Designed around stark white, jet black, and chrome hairline geometry with `Bodoni Moda` & `Montserrat` typography, interactive service discipline tabs, lookbook filters, a live stylist tier rate calculator, and native HTML5 appointment form validation.

## Pages & Assets Included
- `index.html` — Oversized monochrome editorial wordmark, split lookbook hero, stylist tier rate matrix, 3-column studio showcase, salon hours aside, and appointment inquiry strip
- `cuts-color.html` — Interactive service discipline filter (`Precision Cut`, `Editorial Color`, `Bond & Scalp`) and ammonia-free color chemistry notes
- `lookbook.html` — Interactive architectural lookbook gallery and art direction notes
- `stylists.html` — Stylist roster across Junior, Senior, and Art Director tiers with consultation protocol table
- `rates.html` — Live Stylist Tier & Service Calculator plus full sample rate card and patch-test guidance
- `appointments.html` — Validated appointment booking form with 48-hour policy and sample reception desk (`+44 20 7946 0303`)
- `assets/img_01.jpg` .. `assets/img_08.jpg` — 8 local verified salon & hair studio photographs

## Installation & Deployment
1. Unzip the package into your static host directory or deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages**.
2. No build pipeline is needed; all 6 HTML pages load local `assets/img_01..08.jpg` via relative URLs.
3. Replace `(Sample)` brand markers, sample contact details (`+44 20 7946 0303`, `studio@ateliervoss-demo.example`), and illustrative GBP rates before going live. Remove `<meta name="robots" content="noindex, nofollow" />` when ready for search indexing.

## Customization Guide
- **Color Palette** (defined in `<style>` CSS rules and inline Tailwind styles):
  - Background: `#FFFFFF` (Stark White)
  - Primary Ink & Dark Strips: `#0A0A0A` (Jet Black)
  - Chrome Borders & Dividers: `#E4E4E7`
  - Secondary Muted Ink on White: `#52525B` (meets WCAG AA 7.73:1)
  - Light Text on Jet Black: `#FFFFFF` / `#D4D4D8`
- **Typography**: `Bodoni Moda` (`.f-head`) paired with `Montserrat` UI typography via Google Fonts, using `clamp()` fluid sizing to protect narrow `320px` mobile viewports.

## Commercial License & Image Attribution
Template code is licensed for commercial client websites under the ENTIU GLOBAL 4.0 Commercial Template License. Bundled photography comes from Wikimedia Commons under `CC0`, `CC BY 4.0`, and `CC BY-SA 4.0` commercial-friendly licenses. Attribution is required for the `CC BY 4.0` and `CC BY-SA 4.0` photographs listed below:

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Beauty salon 20211024 171434 | Ka23 13 | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Beauty_salon_20211024_171434.jpg |
| `assets/img_02.jpg` | A beauty salon in Iran, Mashhad, Free Photo Wikipedia, Mostafa Meraji 01 | Mostafameraji | CC0 | https://commons.wikimedia.org/wiki/File:A_beauty_salon_in_Iran,_Mashhad,_Free_Photo_Wikipedia,_Mostafa_Meraji_01.jpg |
| `assets/img_03.jpg` | 2020-04-29 15.27.37 beauty salon in Wonju | Choi Kwang-mo | CC0 | https://commons.wikimedia.org/wiki/File:2020-04-29_15.27.37_beauty_salon_in_Wonju.jpg |
| `assets/img_04.jpg` | Hair salon - Arlington, MA | Daderot | CC0 | https://commons.wikimedia.org/wiki/File:Hair_salon_-_Arlington,_MA.jpg |
| `assets/img_05.jpg` | Salon de Coiffure Le Temps d’une Coupe Estrablin 07 | Jlgay38 | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Salon_de_Coiffure_Le_Temps_d%E2%80%99une_Coupe_Estrablin_07.jpg |
| `assets/img_06.jpg` | African Barber - Cape Town - 2012 - Photo 02 | Pierre F. Lombard | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:African_Barber_-_Cape_Town_-_2012_-_Photo_02.jpg |
| `assets/img_07.jpg` | Hair Today Beauty Today salon | Wikociewie | CC0 | https://commons.wikimedia.org/wiki/File:Hair_Today_Beauty_Today_salon.jpg |
| `assets/img_08.jpg` | Aldo Coppola, beauty salon 2 | К.Артём.1 | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Aldo_Coppola,_beauty_salon_2.jpg |

## Form Backend Setup Note
The appointment inquiry forms on `appointments.html` and `index.html` enforce native HTML5 field validation and display a client-side confirmation message. Connect `action="..."` to **FormSubmit**, **Formspree**, **Fresha/Phorest embed**, or a custom serverless endpoint before launch.
