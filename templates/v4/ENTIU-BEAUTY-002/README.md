# ENTIU-BEAUTY-002 — Verdant Botanical Spa (Sample)

A 6-page static HTML5 + Tailwind CSS botanical wellness & holistic spa template built for ENTIU GLOBAL 4.0. Features warm sage, eucalyptus, and clay color tokens, `Lora` & `Nunito Sans` typography, interactive ritual filtering, apothecary monograph accordions, a live session estimator, and native HTML5 reservation validation.

## Pages & Assets Included
- `index.html` — Conservatory overview, 4 signature sensory rituals, apothecary formulation index, duration guide table, and quick reservation form
- `sanctuary.html` — Botanical glasshouse architecture, wellness ethos, and conservatory microclimate notes
- `rituals.html` — Full sensory ritual directory with interactive category filter tabs and skin suitability guide
- `apothecary.html` — Small-batch botanical extracts and interactive ingredient monograph accordions
- `durations.html` — Interactive session & add-on duration/rate estimator, single/retreat tables, and practitioner profiles
- `reserve.html` — Time-slot selector and validated booking request form with sample sanctuary reception details
- `assets/img_01.jpg` .. `assets/img_08.jpg` — 8 local verified botanical & spa photographs

## Installation & Deployment
1. Unzip the template package into your web root or upload the folder directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or any static web server.
2. No build step or bundler is required; all 6 HTML pages reference local `assets/` via relative paths.
3. Replace all `(Sample)` and demo notices, contact details (`+44 20 7946 0202`, `concierge@verdant-demo.example`), and illustrative rates before publishing to production. Remove `<meta name="robots" content="noindex, nofollow" />` once ready for indexing.

## Customization Guide
- **Color Palette** (defined in `<style>` CSS variables and Tailwind utility classes):
  - Background Sage: `#EDF2ED`
  - Elevated Surface: `#FFFFFF` / Soft Mist `#F7FAF7`
  - Eucalyptus Primary Accent: `#3B5E4C` (pair with `#FFFFFF` text)
  - Clay Secondary Accent: `#C68B6B` (use `#1C2B23` text on clay surfaces, and `#7A4326` for clay-toned text on light backgrounds for WCAG AA contrast)
  - Primary Ink: `#1C2B23`, Secondary Muted Ink: `#2E4739`
- **Typography**: Loaded via Google Fonts (`Lora` for `.f-head` serif headings, `Nunito Sans` for UI and body text).
- **Photography**: Swap `assets/img_01.jpg` .. `assets/img_08.jpg` in place (keep `img_02.jpg` as a `3:4` portrait image or adjust its `aspect-[3/4]` container).

## Commercial License & Image Attribution
Template code and structure are licensed for commercial client deployments under the ENTIU GLOBAL 4.0 Commercial Template License. The 8 bundled Wikimedia Commons photographs are free for commercial use under `CC0`, `CC BY 4.0`, and `CC BY-SA 4.0` licenses. Attribution is required for the `CC BY 4.0` and `CC BY-SA 4.0` images below:

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Longwood Gardens conservatory in June 2022 | Afever | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Longwood_Gardens_conservatory_in_June_2022.jpg |
| `assets/img_02.jpg` | Reed diffuser | Alex Tang | CC0 | https://commons.wikimedia.org/wiki/File:Reed_diffuser.jpg |
| `assets/img_03.jpg` | RO Bucharest Botanical Garden new greenhouse 01 | Whitepixels | CC0 | https://commons.wikimedia.org/wiki/File:RO_Bucharest_Botanical_Garden_new_greenhouse_01.jpg |
| `assets/img_04.jpg` | Phipps Conservatory, 2024-08-24-1 | Cbaile19 | CC0 | https://commons.wikimedia.org/wiki/File:Phipps_Conservatory,_2024-08-24-1.jpg |
| `assets/img_05.jpg` | Entrance to Bicentennial Conservatory in Adelaide Botanic Garden | ProtoKiwi | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Entrance_to_Bicentennial_Conservatory_in_Adelaide_Botanic_Garden.jpg |
| `assets/img_06.jpg` | New stock greenhouse of the Moscow Botanical Garden 01 | MBH | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:New_stock_greenhouse_of_the_Moscow_Botanical_Garden_01.jpg |
| `assets/img_07.jpg` | Emotions Spa Facial Massage Parlour | Alvinategyeka | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Emotions_Spa_Facial_Massage_Parlour.jpg |
| `assets/img_08.jpg` | Foot massage at a spa | Kolobetsoo | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Foot_massage_at_a_spa.jpg |

## Form Backend Setup Note
The booking forms on `index.html` and `reserve.html` use native HTML5 validation and a client-side demo confirmation banner. Before launching for a real spa, set the `<form action="..." method="POST">` attribute to your **Formspree**, **FormSubmit**, **Cloudflare Worker**, or booking CRM endpoint.
