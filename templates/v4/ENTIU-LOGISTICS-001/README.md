# ENTIU-LOGISTICS-001 — Northport Freight Lines (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Northport Freight Lines (Sample)** is a 6-page static HTML5 business template crafted for maritime & container freight forwarding operators, freight forwarders, and supply-chain providers.

- **Template ID:** `ENTIU-LOGISTICS-001`
- **Creative Direction:** Harbor Navy (`#0F2942`), Signal Orange (`#C2410C`), and Manifest White (`#F8FAFC`) operational grid
- **Typography:** `Space Grotesk` (headings), `Inter` (body), `JetBrains Mono` (telemetry/codes) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Freight command overview, inline container rate & transit estimator, 4 service pillars, port schedule table, fleet aside
  2. `ocean-freight.html` — Filterable FCL/LCL container shipping corridors and port-pair transit specifications
  3. `air-charter.html` — Priority air freight, AOG charter workflow, and cargo ULD dimensional table
  4. `customs.html` — Bonded clearance showcase mosaic and UK/EU CDS tariff compliance matrix
  5. `fleet.html` — Filterable Euro-6 tractor and intermodal chassis roster with emission standards
  6. `quote.html` — Full freight forwarding booking form with incoterm selection and dispatch SLA FAQ

## 2. Installation & Deployment
1. Preview locally with any static HTTP server from the template root:
   ```bash
   python -m http.server 8000
   ```
   Then visit `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build tooling. Keep the `assets/` folder alongside all `.html` files so relative paths (`assets/img_01.jpg` through `assets/img_08.jpg`) resolve reliably.

## 3. Customization Guide (Palette & Fonts)
- **CSS Variables & Palette:** Edit the `:root` custom properties inside each page's `<style>` block (`--bg-manifest`, `--surf-card`, `--surf-band`, `--ink-navy`, `--muted-slate`, `--accent-signal`, `--foot-harbor`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and the heading/body `font-family` declarations.
- **Brand Copy & Contact:** Replace `Northport Freight Lines (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the reserved sample contact details (`+44 20 7946 0211`, `desk@northport-demo.example`).
- **SEO Indexing:** Replace `<meta name="robots" content="noindex, nofollow" />` with `index, follow` before production launch.

## 4. Forms & Backend Setup
- All `<form>` elements validate required inputs, email format, and whitespace-only strings client-side using HTML5 `checkValidity()`, `pattern=".*\S.*"`, and an `aria-live="polite"` status region with zero page reload.
- To connect a live backend or FormSubmit / Formspree endpoint, add `action="https://formsubmit.co/your-desk@example.com"` with `method="POST"` or submit JSON via `fetch()` inside the form submit handler.
- Interactive controls: Inline container transit estimator (`index.html`), corridor filter buttons (`ocean-freight.html`), fleet class filter (`fleet.html`), and validated quote forms (`index.html`, `quote.html`).

## 5. Commercial License & Wikimedia Commons Image Attributions
Licensed for commercial deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercially permitted licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Wikimedia Commons Source |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280x760 | CC BY-SA 4.0 | Infrogmation | Airline Highway with freight train, Metaire Louisiana June 2026 | https://commons.wikimedia.org/wiki/File:Airline_Highway_with_freight_train,_Metaire_Louisiana_June_2026.jpg |
| 2 | `assets/img_02.jpg` | 1280x882 | CC BY-SA 4.0 | Sneha G Gupta | Freight transportation by road on open truck | https://commons.wikimedia.org/wiki/File:Freight_transportation_by_road_on_open_truck.jpg |
| 3 | `assets/img_03.jpg` | 1280x857 | CC BY-SA 4.0 | Soulful sunshine | Freight truck as seen on highway | https://commons.wikimedia.org/wiki/File:Freight_truck_as_seen_on_highway.jpg |
| 4 | `assets/img_04.jpg` | 1280x960 | CC BY 4.0 | lostplanetcomics1 | 1984 Peterbilt Tractor at the National Museum of American History - 54821299715 | https://commons.wikimedia.org/wiki/File:1984_Peterbilt_Tractor_at_the_National_Museum_of_American_History_-_54821299715.jpg |
| 5 | `assets/img_05.jpg` | 1280x853 | CC BY-SA 4.0 | Windmemories | 20221014 Delivery van of Zhengzhou Taikoo Coca-Cola Beverage Co. ltd | https://commons.wikimedia.org/wiki/File:20221014_Delivery_van_of_Zhengzhou_Taikoo_Coca-Cola_Beverage_Co._ltd.jpg |
| 6 | `assets/img_06.jpg` | 1280x853 | CC0 | 玄史生 | Mitsubishi Delica of Kerry TJ Logistics 558-9A right side in front of Sunrise Zhongxiao Building in Taipei, Taiwan 20160422 | https://commons.wikimedia.org/wiki/File:Mitsubishi_Delica_of_Kerry_TJ_Logistics_558-9A_right_side_in_front_of_Sunrise_Zhongxiao_Building_in_Taipei,_Taiwan_20160422.jpg |
| 7 | `assets/img_07.jpg` | 1280x853 | Public domain | U.S. Department of Agriculture | UPS delivery van on gravel road | https://commons.wikimedia.org/wiki/File:UPS_delivery_van_on_gravel_road.jpg |
| 8 | `assets/img_08.jpg` | 1280x960 | Public domain | U.S. Department of Agriculture | UPS driver in delivery van | https://commons.wikimedia.org/wiki/File:UPS_driver_in_delivery_van.jpg |
