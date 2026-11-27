# ENTIU-ESTATE-003 — Meridian Commercial Realty (Sample)

A 6-page static HTML5 + Tailwind CSS prime commercial real estate & institutional brokerage template built for ENTIU GLOBAL 4.0. Features a dark graphite, steel, and bronze glass palette, `Sora` & `Public Sans` typography, an interactive lease specification sorter, asset class & green-rating tower filtering, a live `sq ft ↔ m²` floorplate occupancy & headline rent calculator, and native HTML5 broker mandate form validation.

## Pages & Assets Included
- `index.html` — Corporate ticker header, architectural split hero, 4-asset-class KPI strip, sortable lease specification table, capital advisory aside with vertical tower frame, and broker inquiry form
- `towers.html` — Grade-A commercial tower portfolio with interactive asset class and LEED/BREEAM certification filters
- `floorplates.html` — Technical floorplate comparison table and live `sq ft ↔ m²`, workstation density, and annual rent estimator
- `advisory.html` — Headquarters leasing, sale-leaseback structuring, and ESG retrofit capital pillars plus transaction desk aside
- `market-report.html` — Illustrative Q4 CBD office yield, absorption, and prime rent benchmark report
- `broker-inquiry.html` — Structured institutional space requirement & mandate form with regional desks (`+44 20 7946 0880`, `+1 555-0148`)
- `assets/img_01.jpg` .. `assets/img_08.jpg` — 8 local verified commercial glass tower & financial district photographs

## Installation & Deployment
1. Unzip the package and upload all files directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or any static web server.
2. No build tools are required; all 6 HTML pages reference local `assets/` files via relative paths.
3. Replace all `(Sample)` disclosures, illustrative rent/yield metrics, and sample phone/email contacts (`+44 20 7946 0880`, `+1 555-0148`, `desk@meridian-cre.example`) before launch, and remove `<meta name="robots" content="noindex, nofollow" />`.

## Customization Guide
- **Color Palette (WCAG 2.2 AA Compliant)**:
  - Primary Graphite Background: `#1E242B` | Elevated Surface: `#13171C` | Secondary Surface: `#262E37`
  - Primary Text: `#F1F5F9` / `#FFFFFF` | Secondary Muted Text: `#94A3B8` (do NOT use `#64748B` as small text on `#1E242B`; reserve `#64748B` for 1px borders, dividers, or pill badges with `#FFFFFF` text)
  - Bronze Primary CTA Fill: `#B08D57` (pair with `#13171C` dark text) | Champagne Bronze Links/Kickers: `#D4B47C`
- **Typography**: `Sora` for `.f-head` architectural display titles and `Public Sans` for tabular metrics and UI copy via Google Fonts.
- **Portrait Assets**: `assets/img_03.jpg` (`1280x1707`) and `assets/img_04.jpg` (`1280x1920`) are portrait images framed inside `aspect-[3/4]` / `aspect-[2/3]` vertical containers.

## Commercial License & Image Attribution
Template code is licensed for commercial client websites under the ENTIU GLOBAL 4.0 Commercial Template License. Bundled Wikimedia Commons images are licensed under `CC0`, `CC BY 4.0`, and `CC BY-SA 4.0`. Attribution is required for slots `4, 5, 6, 7, 8` below:

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Modern Skyscrapers (or Buildings)made with glass | Hands off my tags! Michael Gaida | CC0 | https://commons.wikimedia.org/wiki/File:Modern_Skyscrapers_(or_Buildings)made_with_glass.jpg |
| `assets/img_02.jpg` | Clouds in a tall glass facade (Unsplash) | Samuel Zeller samuelzeller | CC0 | https://commons.wikimedia.org/wiki/File:Clouds_in_a_tall_glass_facade_(Unsplash).jpg |
| `assets/img_03.jpg` | Oakland Skyscraper Mirroring Reflection Facade | TheMue | CC0 | https://commons.wikimedia.org/wiki/File:Oakland_Skyscraper_Mirroring_Reflection_Facade.jpg |
| `assets/img_04.jpg` | A skyscraper in Sosnowiec called Żyleta, the tallest academic building in Poland | Krzysztof Popławski | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:A_skyscraper_in_Sosnowiec_called_%C5%BByleta,_the_tallest_academic_building_in_Poland.jpg |
| `assets/img_05.jpg` | Sunlight on the curved honeycomb glass façade of the hotel Andaz mixed with interior lighting at sunset in Singapore | Basile Morin | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Sunlight_on_the_curved_honeycomb_glass_fa%C3%A7ade_of_the_hotel_Andaz_mixed_with_interior_lighting_at_sunset_in_Singapore.jpg |
| `assets/img_06.jpg` | Ayuntamiento y Shard, Londres, Inglaterra, 2014-08-11, DD 076 | Diego Delso | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Ayuntamiento_y_Shard,_Londres,_Inglaterra,_2014-08-11,_DD_076.JPG |
| `assets/img_07.jpg` | Cosmopolitan on the Park with podium base, Pearl District, Portland, Oregon (2026) | PortlandAppraisalBlog | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Cosmopolitan_on_the_Park_with_podium_base,_Pearl_District,_Portland,_Oregon_(2026).jpg |
| `assets/img_08.jpg` | Skyscraper Baltimore 110-21 | Mozzihh | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Skyscraper_Baltimore_110-21.jpg |

## Form Backend Setup Note
The broker inquiry forms on `broker-inquiry.html` and `index.html` enforce native HTML5 validation and display a client-side confirmation message. Connect `action="..."` to **Formspree**, **FormSubmit**, or your institutional CRM / Salesforce webhook before production deployment.
