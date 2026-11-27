# ENTIU-AGENCY-002 — Monolith Design Co. (Sample)

## 1. Overview
**ENTIU-AGENCY-002** is a 6-page Swiss-grid static HTML5 + Tailwind CSS business template built for **Monolith Design Co. (Sample)**, an illustrative **Minimalist Brand & Product Studio** featuring Warm Off-White (`#F5F5F4`), Carbon (`#171717`), and Vermilion (`#EA580C`) paired with `Instrument Sans` and `JetBrains Mono`.

Included pages:
- `index.html` — Swiss Typographic Manifesto Hero, 4 Selected Case Rows, Sprint Deliverables Table, Studio Manifesto Aside, and Quick Project Brief Form
- `work.html` — Selected Work Index with Interactive Category Filter (`All`, `Brand Identity`, `Design System`, `Product UI`) and Metric Matrix
- `sprint-systems.html` — Fixed-Scope Sprint Tiers and Interactive Sprint Scope & Timeline Configurator
- `monograph.html` — Kestrel Cloud OS Monograph (Deep-Dive Enterprise Design System Case Study)
- `practice.html` — Studio Practice, Principals & Craft Standards
- `brief.html` — Full Project Brief Form (supports `?track=` pre-fill from `sprint-systems.html`)

## 2. Installation & Deployment
1. Extract the package keeping `assets/` in the same directory as the six `.html` files.
2. Preview locally over HTTP:
   ```bash
   python -m http.server 8080
   ```
   Open `http://localhost:8080/index.html`.
3. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build step.

## 3. Customization Guide
- **Palette & CSS Tokens:** Update `:root` variables in `<style>` (`--swiss-paper: #F5F5F4`, `--swiss-ink: #171717`, `--swiss-stone: #E7E5E4`, `--swiss-vermilion: #EA580C`, `--swiss-link: #C2410C`). Keep `#171717` text on `#EA580C` backgrounds and `#C2410C` for small text links on `#F5F5F4`/`#FFFFFF` to preserve WCAG 2.2 AA contrast.
- **Typography:** Swap the Google Fonts `<link>` (`Instrument Sans` + `JetBrains Mono`) in `<head>` if customizing typefaces.
- **Demo Copy & SEO:** Replace all `(Sample)` references, illustrative studio names, and reserved phone `+44 20 7946 0142` (`studio@monolith-design.example`). Remove `<meta name="robots" content="noindex, nofollow" />` and the top demo banner before production launch.

## 4. Form Setup & Backend Integration
- Both `index.html` and `brief.html` enforce native HTML5 validation (`required`, `type="email"`, `checkValidity()`) and display an inline confirmation banner (`#briefConfirm`) on valid submission.
- For production lead capture, add `action="YOUR_ENDPOINT" method="POST"` to the `<form>` tags and integrate **Formspree**, **Formsubmit**, **Netlify Forms**, or a custom webhook.

## 5. Commercial License & Image Attribution
Template code is licensed for commercial and client deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under **`CC0` (Public Domain Dedication)**—no attribution is legally required, though full provenance is documented below.

| Slot | File | Title | Author | License | Source URL |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | Workspace (Unsplash) | Damian Patkowski damianpatkowski | `CC0` | https://commons.wikimedia.org/wiki/File:Workspace_(Unsplash).jpg |
| 2 | `assets/img_02.jpg` | Minimalistic workspace with tablet | Spnq | `CC0` | https://commons.wikimedia.org/wiki/File:Minimalistic_workspace_with_tablet.jpg |
| 3 | `assets/img_03.jpg` | Top Workspace Office | Kristin Hardwick | `CC0` | https://commons.wikimedia.org/wiki/File:Top_Workspace_Office.jpg |
| 4 | `assets/img_04.jpg` | Desk Setup (Unsplash) | Luke Chesser lukechesser | `CC0` | https://commons.wikimedia.org/wiki/File:Desk_Setup_(Unsplash).jpg |
| 5 | `assets/img_05.jpg` | Future Systems office desk, V&A London | 14GTR | `CC0` | https://commons.wikimedia.org/wiki/File:Future_Systems_office_desk,_V%26A_London.jpg |
| 6 | `assets/img_06.jpg` | Creative-apple-desk-office (24244073051) | www.Pixel.la Free Stock Photos | `CC0` | https://commons.wikimedia.org/wiki/File:Creative-apple-desk-office_(24244073051).jpg |
| 7 | `assets/img_07.jpg` | Laptop on a desk (Unsplash) | Aleksi Tappura a | `CC0` | https://commons.wikimedia.org/wiki/File:Laptop_on_a_desk_(Unsplash).jpg |
| 8 | `assets/img_08.jpg` | Desktop Workspace (Unsplash) | Carl Heyerdahl carlheyerdahl | `CC0` | https://commons.wikimedia.org/wiki/File:Desktop_Workspace_(Unsplash).jpg |
