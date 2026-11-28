# ENTIU-EVENTS-002 — Stagecraft Live Production (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Stagecraft Live Production (Sample)** is a self-contained 6-page static HTML5 business template crafted for **Corporate Summits, AV & Event Management**.

- **Template ID:** `ENTIU-EVENTS-002`
- **Creative Direction:** Backstage Obsidian, Laser Violet & Cool Silver (Technical Dark)
- **Typography:** Unbounded (display) + Inter (body) + JetBrains Mono (technical specs) via Google Fonts
- **Demo Contact (Reserved Fictional):** `+1 555-0189` · `prod@stagecraft-demo.example`
- **Included Pages (6):**
  1. `index.html` — Summit hero with live AV spec estimator, SLA matrix, and case logs
  2. `summits.html` — Keynote plenary, multi-track breakout, and hybrid broadcast tiers
  3. `av-rigging.html` — Truss load specs, mixing consoles, and 5-step show-call workflow
  4. `exhibitions.html` — Modular expo pavilion gallery and floor power/rigging schedule
  5. `case-logs.html` — Filterable production run-sheets and technical FAQ matrix
  6. `rfp.html` — Technical production RFP brief and pre-production checklist

## 2. Installation & Deployment
1. Preview locally with any static HTTP server from the template root:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy or host directly on **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages**. Keep the `assets/` directory alongside all `.html` files so relative paths remain intact.

## 3. Customization Guide
- **Palette & WCAG AA Contrast:** All color tokens are defined in `:root` inside each page's `<style>` block (`--bg`, `--surf`, `--surf2`, `--ink`, `--muted`, `--accent`, `--accent-ink`, `--foot`, `--foot-ink`, `--foot-muted`). Maintain `>= 4.5:1` text contrast when customizing colors.
- **Fonts:** Update the Google Fonts `<link>` and CSS `font-family` rules (`--font-display`, `--font-body`) to customize typography.
- **Brand Copy & Contacts:** Replace `Stagecraft Live Production (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and swap `+1 555-0189` and `prod@stagecraft-demo.example` for your live business details. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Interactive Setup
- Forms validate required fields via HTML5 `checkValidity()`, `pattern=".*\S.*"`, and `aria-live="polite"` confirmation panels without page reloads.
- Connect your live inquiry backend by wiring **FormSubmit**, **Formspree**, Netlify Forms, or a custom Cloudflare Worker endpoint inside each page's form submit handler.

## 5. Commercial License & Image Attributions
Licensed for commercial use under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercially permitted licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280x960 | CC BY 4.0 | Chelsea Chiovelli (WMCA) | Andrew Leung presenting at WCNA 2024 | https://commons.wikimedia.org/wiki/File:Andrew_Leung_presenting_at_WCNA_2024.jpg |
| 2 | `assets/img_02.jpg` | 1280x1796 | Public domain | USDAgov | 2014 Veterans Day Celebration (20141104-OSEC-LSC-0768) | https://commons.wikimedia.org/wiki/File:2014_Veterans_Day_Celebration_(20141104-OSEC-LSC-0768).jpg |
| 3 | `assets/img_03.jpg` | 1280x960 | CC BY-SA 4.0 | Michał Sulik | Auditorium of Conference and Cultural Centre "Jordanki", Toruń, Poland | https://commons.wikimedia.org/wiki/File:Auditorium_of_Conference_and_Cultural_Centre_%22Jordanki%22,_Toru%C5%84,_Poland.jpg |
| 4 | `assets/img_04.jpg` | 1280x956 | CC BY-SA 4.0 | Prof. Pod | ADT Mixing Console | https://commons.wikimedia.org/wiki/File:ADT_Mixing_Console.jpg |
| 5 | `assets/img_05.jpg` | 1280x769 | CC BY 4.0 | Web Summit | Filomena Cautela - Web Summit 2026 (10) | https://commons.wikimedia.org/wiki/File:Filomena_Cautela_-_Web_Summit_2026_(10).jpg |
| 6 | `assets/img_06.jpg` | 1280x964 | CC BY-SA 4.0 | Ralff Nestor Nacor | Baguio Convention Center Lobby Mural, July 2025 | https://commons.wikimedia.org/wiki/File:Baguio_Convention_Center_Lobby_Mural,_July_2025.jpg |
| 7 | `assets/img_07.jpg` | 1280x852 | CC BY-SA 4.0 | PattayaPatrol | DZ6 0468 Spacious elegantly lit banquet hall set up with rows of white-covered chairs facing a stage ready for a large conference or formal event | https://commons.wikimedia.org/wiki/File:DZ6_0468_Spacious_elegantly_lit_banquet_hall_set_up_with_rows_of_white-covered_chairs_facing_a_stage_ready_for_a_large_conference_or_formal_event.jpg |
| 8 | `assets/img_08.jpg` | 960x720 | CC BY-SA 4.0 | Mdransom1627 | 0x1 Jay | https://commons.wikimedia.org/wiki/File:0x1_Jay.jpg |
