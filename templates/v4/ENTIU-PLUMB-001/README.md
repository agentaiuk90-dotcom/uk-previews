# ENTIU-PLUMB-001 — Thames & Iron Heating (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Thames & Iron Heating (Sample)** is a 6-page static HTML5 business template tailored for emergency plumbing & boiler heating firms.

- **Template ID:** `ENTIU-PLUMB-001`
- **Creative Direction:** Emergency Brass, Slate & Steel Utility (`#F4F6F8`, `#FFFFFF`, `#B43E1A`, `#0F1B2B`)
- **Typography:** Barlow Condensed (display) + Public Sans (body) + JetBrains Mono (telemetry) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Split utility hero, live callback form, 3 service pillars, SLA response table, and Gas Safe summary
  2. `emergency-callouts.html` — Burst mains isolation, zero-heat boiler triage, gas leak protocol, and winter freeze response
  3. `boiler-repairs.html` — Condensing boiler fault matrix, flue gas analysis specs, and interactive fault-code lookup
  4. `pipework-diagnostics.html` — Thermal imaging, acoustic leak tracing, and copper repiping visual showcase with category filters
  5. `service-plans.html` — Annual landlord CP12 safety checks, 3-tier boiler care plans, and transparent SLA tariff comparison
  6. `dispatch.html` — Validated emergency and scheduled engineer booking form with depot response hours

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
- **Brand Replacement:** Replace `Thames & Iron Heating (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, swap the reserved demo contact details (`+44 20 7946 0411`, `dispatch@thamesiron-sample.example`, `18 Wharfside Lane, Deptford, London`), and change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before launch.

## 4. Form & Interactive Setup
- Both `index.html` and `dispatch.html` include HTML5-validated `<form>` elements using `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` DOM status feedback without page reload.
- To connect live email delivery, add `action="https://formspree.io/f/your-form-id" method="POST"` or wire a `fetch()` POST to your FormSubmit / Worker endpoint inside the submit listener.

## 5. Commercial License & Wikimedia Commons Image Attribution
All 8 local photographs in `assets/` were sourced from Wikimedia Commons under commercial-compatible licenses (`CC0`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Viessmann Vertomat Condensing Boiler | Dunnd74 at English Wikipedia | CC BY 2.5 | https://commons.wikimedia.org/wiki/File:Viessmann_Vertomat_Condensing_Boiler.JPG |
| `assets/img_02.jpg` | Copper pipes with and without fibreglass insulation asj | Achim Hering | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:Copper_pipes_with_and_without_fibreglass_insulation_asj.jpg |
| `assets/img_03.jpg` | Pipe wrench | Altoscroll | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Pipe_wrench.JPG |
| `assets/img_04.jpg` | Water heater  | Mulkh Singh | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Water_heater_.jpg |
| `assets/img_05.jpg` | Copper water pipes | Santeri Viinamäki | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Copper_water_pipes.jpg |
| `assets/img_06.jpg` | Ruang Boiler I Rumah Atsiri Indonesia | Candramawa99 | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Ruang_Boiler_I_Rumah_Atsiri_Indonesia.jpg |
| `assets/img_07.jpg` | Wrench, nipple (AM 1965.78.365-3) | Unknown author Unknown author | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Wrench,_nipple_(AM_1965.78.365-3).jpg |
| `assets/img_08.jpg` | Wall mounted boiler in kitchen | Turbojet | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Wall_mounted_boiler_in_kitchen.jpg |
