# ENTIU-ESTATE-002 — Solmar Coastal Properties (Sample)

A 6-page static HTML5 + Tailwind CSS Mediterranean coastal villa brokerage template built for ENTIU GLOBAL 4.0. Features limestone, Aegean blue, and olive color tokens, `Cinzel` & `Source Sans 3` typography, live villa portfolio filtering with `localStorage` shortlist saving, an interactive gallery lightbox and yield/mortgage estimator, and native HTML5 viewing request validation.

## Pages & Assets Included
- `index.html` — Coastal villa hero, interactive region/bedroom/budget quick-search dock, 3-region portfolio cards, yield & residency aside, and private viewing inquiry form
- `villas.html` — Live villa portfolio filter (region, bedrooms, price ceiling, sea-front toggle) with `localStorage` shortlist toggle and coastal tax/fee notes
- `villa-dossier.html` — Featured *Villa Cala Serena* showcase with interactive gallery lightbox modal, architectural specification table, live rental yield & mortgage calculator, and dossier request form
- `regions.html` — Editorial guides for Costa Blanca, Amalfi & Riviera, and Aegean Cyclades with seasonal yield & connectivity comparison table
- `residency.html` — Cross-border escrow, notary due diligence, and buyer holding tracks
- `viewing.html` — Confidential coastal viewing & transfer request form, regional office directory (`+44 20 7946 0412`), and buyer FAQ
- `assets/img_01.jpg` .. `assets/img_08.jpg` — 8 local verified Mediterranean villa & coastal estate photographs

## Installation & Deployment
1. Extract the package and deploy the directory directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or any static web server.
2. No build step is required; all 6 HTML pages reference local `assets/` images via relative URLs.
3. Replace all `(Sample)` brand markers, illustrative property valuations, and placeholder contact details (`+44 20 7946 0412`, `concierge@solmar-coastal.example`) prior to production launch, and remove `<meta name="robots" content="noindex, nofollow" />`.

## Customization Guide
- **Color Palette**:
  - Background Limestone: `#FAF7F2` | Elevated Surface: `#FFFFFF` | Tinted Strip: `#F1ECE3`
  - Primary Ink / Footer Surface: `#1B2430` (pair with `#FAF7F2` text on dark sections)
  - Primary Accent Aegean Blue: `#1D4E89` (pair with `#FFFFFF` text)
  - Secondary Accent Olive: `#6B705C` (pair with `#FFFFFF` text; use `#4E5342` for olive micro-labels on `#FAF7F2`)
- **Typography**: `Cinzel` for `.f-head` architectural headings and `Source Sans 3` for UI and tabular specs via Google Fonts.

## Commercial License & Image Attribution
Template code is licensed for commercial client websites under the ENTIU GLOBAL 4.0 Commercial Template License. Bundled Wikimedia Commons images are licensed under `CC0`, `Public domain`, and `CC BY-SA 4.0`. Attribution is required for `assets/img_07.jpg` (`CC BY-SA 4.0`) as listed below:

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Infinity pool by the sea (Unsplash) | E C eunicwonders | CC0 | https://commons.wikimedia.org/wiki/File:Infinity_pool_by_the_sea_(Unsplash).jpg |
| `assets/img_02.jpg` | Sea view villa in Benimeit Moraira | Mohansmarty | CC0 | https://commons.wikimedia.org/wiki/File:Sea_view_villa_in_Benimeit_Moraira.jpg |
| `assets/img_03.jpg` | Villa Philmonte | Primeromundo at English Wikipedia | Public domain | https://commons.wikimedia.org/wiki/File:Villa_Philmonte.JPG |
| `assets/img_04.jpg` | Gallery of villa Cypris and coastal path | Tangopaso | Public domain | https://commons.wikimedia.org/wiki/File:Gallery_of_villa_Cypris_and_coastal_path.jpg |
| `assets/img_05.jpg` | Ravello-Villa Cimbrone | Wa at German Wikipedia | Public domain | https://commons.wikimedia.org/wiki/File:Ravello-Villa_Cimbrone.jpg |
| `assets/img_06.jpg` | Villa Cimbrone Ravello II | Jensens | Public domain | https://commons.wikimedia.org/wiki/File:Villa_Cimbrone_Ravello_II.jpg |
| `assets/img_07.jpg` | Livorno, museo di storia naturale del mediterraneo, esterno, lato giardino 01 | Francesco Bini | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Livorno,_museo_di_storia_naturale_del_mediterraneo,_esterno,_lato_giardino_01.jpg |
| `assets/img_08.jpg` | Anthony DELANOIX 2015-05-03 (Unsplash) | Anthony DELANOIX anthonydelanoix | CC0 | https://commons.wikimedia.org/wiki/File:Anthony_DELANOIX_2015-05-03_(Unsplash).jpg |

## Form Backend Setup Note
The viewing and dossier request forms on `index.html`, `villa-dossier.html`, and `viewing.html` use native HTML5 validation and client-side demo confirmation output. Connect `action="..."` to **Formspree**, **FormSubmit**, or your brokerage CRM (e.g., HubSpot/Pipedrive webhook) before launch.
