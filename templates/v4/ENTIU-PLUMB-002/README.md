# ENTIU-PLUMB-002 — Kaldor Hydronics (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Kaldor Hydronics (Sample)** is a 6-page static HTML5 business template tailored for hydronic underfloor heating & heat pumps firms.

- **Template ID:** `ENTIU-PLUMB-002`
- **Creative Direction:** Nordic Warm Limestone, Copper & Pine (`#F7F4EF`, `#FFFFFF`, `#9A4D26`, `#1B2622`)
- **Typography:** Fraunces (display) + Plus Jakarta Sans (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Editorial hydronic hero, case article, heat-loss specification table, and BTU loop estimator
  2. `underfloor-heating.html` — Screed, suspended timber, and low-profile retrofit hydronic loop architectures
  3. `heat-pumps.html` — Air-to-water SCOP performance specifications, buffer vessel sizing, and flow-temp calculator
  4. `case-studies.html` — Completed residential and heritage hydronic projects with interactive system filter
  5. `manifolds-controls.html` — Zone actuator packages, balancing valves, and 3 commissioning tiers
  6. `survey-quote.html` — Validated hydronic heat-loss survey request form and Leeds engineering desk hours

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
- **Brand Replacement:** Replace `Kaldor Hydronics (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, swap the reserved demo contact details (`+44 20 7946 0422`, `hello@kaldorhydronics-sample.example`, `9 Timber Mill Court, Leeds`), and change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before launch.

## 4. Form & Interactive Setup
- Both `index.html` and `survey-quote.html` include HTML5-validated `<form>` elements using `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` DOM status feedback without page reload.
- To connect live email delivery, add `action="https://formspree.io/f/your-form-id" method="POST"` or wire a `fetch()` POST to your FormSubmit / Worker endpoint inside the submit listener.

## 5. Commercial License & Wikimedia Commons Image Attribution
All 8 local photographs in `assets/` were sourced from Wikimedia Commons under commercial-compatible licenses (`CC0`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Underfloor heating pipes 1 | Viii23dawari | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Underfloor_heating_pipes_1.jpg |
| `assets/img_02.jpg` | Sunvic thermostat | SpicyPhoto | CC0 | https://commons.wikimedia.org/wiki/File:Sunvic_thermostat.jpg |
| `assets/img_03.jpg` | Thermostatic Radiator Valve | T.Voekler | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Thermostatic_Radiator_Valve.jpg |
| `assets/img_04.jpg` | Businesswoman turns valve in a mechanical room during a maintenance task in an industrial setting | Shixart1985 | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Businesswoman_turns_valve_in_a_mechanical_room_during_a_maintenance_task_in_an_industrial_setting.jpg |
| `assets/img_05.jpg` | Dornbirn-Ebnit-underfloor heating-system-01ASD | Asurnipal | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Dornbirn-Ebnit-underfloor_heating-system-01ASD.jpg |
| `assets/img_06.jpg` | Dornbirn-Montfortstraße-Thermometer-Thermostat-sensor-01ASD | Asurnipal | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Dornbirn-Montfortstra%C3%9Fe-Thermometer-Thermostat-sensor-01ASD.jpg |
| `assets/img_07.jpg` | Dornbirn-Sparkasse Haselstauden-Thermostatic radiator valves-01ASD | Asurnipal | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Dornbirn-Sparkasse_Haselstauden-Thermostatic_radiator_valves-01ASD.jpg |
| `assets/img_08.jpg` | Waste incineration boiler in Iru Thermal Power Plant | Lauri Veerde | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Waste_incineration_boiler_in_Iru_Thermal_Power_Plant.jpg |
