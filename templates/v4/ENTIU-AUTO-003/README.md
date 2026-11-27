# ENTIU-AUTO-003 — Voltcraft EV & Detailing (Sample)

**Template ID:** `ENTIU-AUTO-003`  
**Version:** `1.0.0`  
**Industry:** EV Diagnostics & Precision Detailing  
**Creative Direction:** Cool Slate (`#0E141B`), Electric Cyan (`#00D1FF`) & Silver (`#CBD5E1`) Telemetry Lab  
**Typography:** `Space Grotesk` (Headings/UI) & `IBM Plex Mono` (Telemetry Labels, Tables & Readouts)

> **Demo Disclosure:** `Voltcraft EV & Detailing (Sample)`, sample pricing figures, SoH diagnostic readouts, and the reserved US phone number (`+1 555-0142`) are illustrative demonstration placeholders only.

---

## Pages Included (6 Business Pages)

1. `index.html` — Telemetry Hero with Inline Diagnostic Calculator Form, 4-Tile Ceramic Matrix, Spec Comparison Table, Interactive FAQ Accordion & Cleanroom Certification Aside
2. `lab.html` — High-Voltage Battery Diagnostics & Cell-Balance Lab
3. `ceramic.html` — Ceramic Coating, Satin PPF & EV Charge-Port Protection
4. `charging.html` — Thermal & Charging Systems + Interactive kW Charge-Time Estimator
5. `packages.html` — Filterable Service Matrix & Bundle Pricing
6. `book-slot.html` — Cleanroom Bay Reservation Form & Pre-Dropoff Checklist

---

## Installation & Deployment

1. Extract the `ENTIU-AUTO-003` archive to your static web server or CDN host (Cloudflare Pages, Netlify, Vercel, S3, or Nginx).
2. Keep `assets/` in the same directory as the `.html` files so `assets/img_01.jpg`..`img_08.jpg` load reliably.
3. No build pipeline or external JavaScript framework is needed; CSS and JavaScript are self-contained inside each HTML page.
4. Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` when launching your live site.

---

## Customization Guide

- **Palette Tokens:** Modify `:root` CSS variables (`--bg: #0E141B`, `--surface: #151E28`, `--cyan: #00D1FF`, `--silver: #CBD5E1`). Buttons with `--cyan` fill intentionally pair with `#0E141B` dark text for high WCAG 2.2 AA contrast.
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and `--font-sans` / `--font-mono` tokens.
- **Copy & Telemetry Metrics:** Replace `(Sample)` titles, USD sample prices, and `+1 555-0142` phone references.

---

## Form Setup

Interactive `<form>` elements on `index.html`, `charging.html`, and `book-slot.html` use HTML5 constraint validation (`required`, `type="email"`) with a client-side demo confirmation script.

To wire forms to a real backend email or booking webhook:
1. Add `action="https://formsubmit.co/your-email@example.com"` and `method="POST"` (or submit via `fetch()` to your API).
2. Remove `event.preventDefault()` or replace the simulated status message with your live server response.

---

## Commercial License & Image Attribution

Template layout and code are licensed under the ENTIU Commercial Template License. Bundled photographs are sourced from Wikimedia Commons under commercial-compatible licenses; **attribution is required for `CC BY 4.0` and `CC BY-SA 4.0` assets (slots 6, 7, and 8)**:

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×964 | `CC0` | Syced | Honda electric car charging on private parking lot in Tokyo | https://commons.wikimedia.org/wiki/File:Honda_electric_car_charging_on_private_parking_lot_in_Tokyo.jpg |
| 2 | `assets/img_02.jpg` | 1280×703 | `CC0` | Fortunate4now | Electric car charging station | https://commons.wikimedia.org/wiki/File:Electric_car_charging_station.jpg |
| 3 | `assets/img_03.jpg` | 1280×960 | `CC0` | Ank Kumar | Zurich Tesla Supercharger (Ank Kumar Infosys Limited) 23 | https://commons.wikimedia.org/wiki/File:Zurich_Tesla_Supercharger_(Ank_Kumar_Infosys_Limited)_23.jpg |
| 4 | `assets/img_04.jpg` | 1280×853 | `CC0` | Paul Sladen | Tesla-type-2-supercharger-outlet-1005 | https://commons.wikimedia.org/wiki/File:Tesla-type-2-supercharger-outlet-1005.jpg |
| 5 | `assets/img_05.jpg` | 1280×720 | `Public domain` | WrS.tm.pl | Tesla 3 charging at the electric car charging station in Tomaszów Mazowiecki, Kościuszki 11 Square. October 24, 2024 | https://commons.wikimedia.org/wiki/File:Tesla_3_charging_at_the_electric_car_charging_station_in_Tomasz%C3%B3w_Mazowiecki,_Ko%C5%9Bciuszki_11_Square._October_24,_2024.jpg |
| 6 | `assets/img_06.jpg` | 1280×879 | **`CC BY 4.0`** | Mutney | Electric car charging points, Trenwith Car Park, St Ives, Cornwall - May 2025 | https://commons.wikimedia.org/wiki/File:Electric_car_charging_points,_Trenwith_Car_Park,_St_Ives,_Cornwall_-_May_2025.jpg |
| 7 | `assets/img_07.jpg` | 1280×1024 | **`CC BY 4.0`** | OWS Photography | Porsche Taycan 4S Washington DC Metro Area, USA | https://commons.wikimedia.org/wiki/File:Porsche_Taycan_4S_Washington_DC_Metro_Area,_USA.jpg |
| 8 | `assets/img_08.jpg` | 1280×953 | **`CC BY-SA 4.0`** | Tiia Monto | Jyväskylä - electric car charging station | https://commons.wikimedia.org/wiki/File:Jyv%C3%A4skyl%C3%A4_-_electric_car_charging_station.jpg |
