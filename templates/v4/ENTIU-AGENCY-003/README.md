# ENTIU-AGENCY-003 — Parallax Interactive Lab (Sample)

## 1. Overview
**ENTIU-AGENCY-003** is a 6-page dark-mode static HTML5 + Tailwind CSS template crafted for **Parallax Interactive Lab (Sample)**, an illustrative **Digital Art, WebGL & Spatial Computing Lab** featuring Deep Indigo (`#0B0914`), Neon Violet (`#A855F7`), and Mint (`#34D399`) paired with `Unbounded`, `Manrope`, and `JetBrains Mono`.

Included pages:
- `index.html` — Dark-Canvas Interactive Wave Field Hero (respecting `prefers-reduced-motion`), 3 R&D Experiment Cards, Lab Workstation Aside, Live Stack Benchmark Toggle Table, and Lab Inquiry Form
- `experiments.html` — R&D Shader Experiments with Interactive Category Filter (`All`, `Shaders`, `Spatial`, `Audio-Reactive`)
- `spatial-web.html` — Spatial Web & Architectural LED Facades
- `installation.html` — Lumina Pavilion 04 Commission Case Study
- `lab-collective.html` — Creative Technologists Collective & Studio Practice
- `rfp.html` — Commission RFP Form & Interactive Budget / FPS Estimator

## 2. Installation & Deployment
1. Extract the package while preserving the `assets/` folder beside the six `.html` files.
2. Preview locally over HTTP:
   ```bash
   python -m http.server 8080
   ```
   Open `http://localhost:8080/index.html`.
3. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build tools.

## 3. Customization Guide
- **Palette & CSS Tokens:** Update `:root` variables in `<style>` (`--lab-bg: #0B0914`, `--lab-surface: #151226`, `--lab-ink: #F8FAFC`, `--lab-violet: #A855F7`, `--lab-lavender: #C084FC`, `--lab-mint: #34D399`). Keep `#0B0914` dark ink on `#A855F7` and `#34D399` button/badge surfaces for WCAG 2.2 AA compliance.
- **Typography:** Edit the Google Fonts `<link>` (`Unbounded` + `Manrope` + `JetBrains Mono`) in `<head>`. Keep `clamp(...)` sizing on `Unbounded` display headlines to prevent narrow-viewport wrapping issues.
- **Demo Content & SEO:** Replace all `(Sample)` brand markers, illustrative commissions, and reserved demo phone `+44 20 7946 0188` (`lab@parallax-interactive.example`). Remove `<meta name="robots" content="noindex, nofollow" />` and the top demo banner before production launch.

## 4. Form Setup & Interactive Features
- Both `index.html` and `rfp.html` use native HTML5 validation (`required`, `type="email"`, `checkValidity()`) and render inline confirmation notices only when valid.
- Connect `<form action="YOUR_ENDPOINT" method="POST">` to **Formspree**, **Netlify Forms**, or a custom commission intake API before deploying live.
- The `index.html` `<canvas>` particle wave field automatically pauses animation loops when `prefers-reduced-motion: reduce` is enabled.

## 5. Commercial License & Image Attribution
Template code is licensed for commercial and client deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under `CC0` and `CC BY 4.0`. Retain attribution notices for the four `CC BY 4.0` images (`#3`, `#5`, `#6`, `#7`) in your published credits.

| Slot | File | Title | Author | License | Source URL |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | Stylised flower as light installation in public park Rudaki, Dushanbe, Tajikistan | Stesso | `CC0` | https://commons.wikimedia.org/wiki/File:Stylised_flower_as_light_installation_in_public_park_Rudaki,_Dushanbe,_Tajikistan.jpg |
| 2 | `assets/img_02.jpg` | Juan Kasari light installation artist | Kuvat25 | `CC0` | https://commons.wikimedia.org/wiki/File:Juan_Kasari_light_installation_artist.jpg |
| 3 | `assets/img_03.jpg` | Ars Electronica Center in Linz, Austria | Ars Electronica Center | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:Ars_Electronica_Center_in_Linz,_Austria.jpg |
| 4 | `assets/img_04.jpg` | Neon light trails in Munich (Unsplash) | Emre Karatas emrekaratas | `CC0` | https://commons.wikimedia.org/wiki/File:Neon_light_trails_in_Munich_(Unsplash).jpg |
| 5 | `assets/img_05.jpg` | Grimanesa-Amoros-Bronx-Museum-of-the-Arts | Grimanesa Amoros | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:Grimanesa-Amoros-Bronx-Museum-of-the-Arts.jpg |
| 6 | `assets/img_06.jpg` | Light projection installation on the former Tuckabox Hotel, Andamooka, South Australia, 2024 | Horace57 | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:Light_projection_installation_on_the_former_Tuckabox_Hotel,_Andamooka,_South_Australia,_2024.jpg |
| 7 | `assets/img_07.jpg` | Speculative Evolution, Kunsthalle Schaffhausen | Einsgoeins | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:Speculative_Evolution,_Kunsthalle_Schaffhausen.jpg |
| 8 | `assets/img_08.jpg` | Desktop purple neon light (Unsplash) | Redd Angelo reddangelo16 | `CC0` | https://commons.wikimedia.org/wiki/File:Desktop_purple_neon_light_(Unsplash).jpg |
