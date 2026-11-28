# ENTIU-LOGISTICS-003 — Albion Express Haulage (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Albion Express Haulage (Sample)** is a 6-page static HTML5 business template crafted for european road haulage & pallet logistics operators, freight forwarders, and supply-chain providers.

- **Template ID:** `ENTIU-LOGISTICS-003`
- **Creative Direction:** Warm Kraft Stone (`#F5F1EA`), Racing Green (`#1B4332`), and Espresso Ink (`#1C241E`) industrial editorial light
- **Typography:** `Barlow Condensed` (headings) + `Work Sans` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Pallet haulage overview, interactive pallet tier estimator, 3 warehousing & fulfillment pillars, depot coverage filter + SLA table, collection form
  2. `pallet-network.html` — Filterable UK & European pallet dimensions (Quarter, Half, Full, Oversize) and hub-and-spoke sortation
  3. `dedicated-vans.html` — Same-day express courier vans, 5-step chain-of-custody flow, and payload specification table
  4. `depots.html` — 6-tile regional warehouse and cross-dock showcase plus fulfillment capacity matrix
  5. `sustainability.html` — Filterable low-carbon fleet roadmap, HVO/EV traction breakdown, and pallet consolidation FAQ
  6. `book-collection.html` — Validated collection dispatch booking form with vehicle/pallet fields and cut-off SLA table

## 2. Installation & Deployment
1. Preview locally with any static HTTP server from the template root:
   ```bash
   python -m http.server 8000
   ```
   Then visit `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build tooling. Keep the `assets/` folder alongside all `.html` files so relative paths (`assets/img_01.jpg` through `assets/img_08.jpg`) resolve reliably.

## 3. Customization Guide (Palette & Fonts)
- **CSS Variables & Palette:** Edit the `:root` custom properties inside each page's `<style>` block (`--kraft-bg`, `--kraft-surf`, `--kraft-band`, `--kraft-ink`, `--kraft-muted`, `--racing-green`, `--kraft-foot`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and the heading/body `font-family` declarations.
- **Brand Copy & Contact:** Replace `Albion Express Haulage (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the reserved sample contact details (`+44 113 496 0218`, `traffic@albion-demo.example`).
- **SEO Indexing:** Replace `<meta name="robots" content="noindex, nofollow" />` with `index, follow` before production launch.

## 4. Forms & Backend Setup
- All `<form>` elements validate required inputs, email format, and whitespace-only strings client-side using HTML5 `checkValidity()`, `pattern=".*\S.*"`, and an `aria-live="polite"` status region with zero page reload.
- To connect a live backend or FormSubmit / Formspree endpoint, add `action="https://formsubmit.co/your-desk@example.com"` with `method="POST"` or submit JSON via `fetch()` inside the form submit handler.
- Interactive controls: Pallet tier calculator (`index.html`), depot region filter (`index.html`), pallet footprint filter (`pallet-network.html`), emissions filter (`sustainability.html`), and validated collection forms (`index.html`, `book-collection.html`).

## 5. Commercial License & Wikimedia Commons Image Attributions
Licensed for commercial deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercially permitted licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Wikimedia Commons Source |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280x1707 | CC BY 4.0 | Goterrestrial | Container loading with forklift at warehouse in Thailand | https://commons.wikimedia.org/wiki/File:Container_loading_with_forklift_at_warehouse_in_Thailand.jpg |
| 2 | `assets/img_02.jpg` | 1024x768 | Public domain | Marketing Team | Forklift | https://commons.wikimedia.org/wiki/File:Forklift.JPG |
| 3 | `assets/img_03.jpg` | 1280x960 | CC BY-SA 4.0 | Mdornseif | Forklift | https://commons.wikimedia.org/wiki/File:Forklift.jpeg |
| 4 | `assets/img_04.jpg` | 1280x853 | Public domain | GlacierNPS | Lifting Park Supplies with Forklift (51966479517) | https://commons.wikimedia.org/wiki/File:Lifting_Park_Supplies_with_Forklift_(51966479517).jpg |
| 5 | `assets/img_05.jpg` | 1280x944 | Public domain | U.S. Department of Agriculture | Workers drive Forklifts laden with USAID goods inside a large warehouse - 20110826-FS-LSC-0138 - Flickr - USDAgov | https://commons.wikimedia.org/wiki/File:Workers_drive_Forklifts_laden_with_USAID_goods_inside_a_large_warehouse_-_20110826-FS-LSC-0138_-_Flickr_-_USDAgov.jpg |
| 6 | `assets/img_06.jpg` | 1280x857 | Public domain | Liz Roll | FEMA - 24316 - Photograph by Liz Roll taken on 05-11-2006 in Texas | https://commons.wikimedia.org/wiki/File:FEMA_-_24316_-_Photograph_by_Liz_Roll_taken_on_05-11-2006_in_Texas.jpg |
| 7 | `assets/img_07.jpg` | 1280x720 | CC BY 4.0 | QmcBeQ3G7DZCmY84uPgT | Automated Storage and Retrieval System | https://commons.wikimedia.org/wiki/File:Automated_Storage_and_Retrieval_System.jpg |
| 8 | `assets/img_08.jpg` | 1280x851 | Public domain | Leo 'Jace' Anderson | FEMA - 44999 - Pallets of water in Iowa | https://commons.wikimedia.org/wiki/File:FEMA_-_44999_-_Pallets_of_water_in_Iowa.jpg |
