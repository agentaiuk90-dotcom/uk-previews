# ENTIU-HOTEL-002 — Haus Bergblick Lodge (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Haus Bergblick Lodge (Sample)** is a 6-page static HTML5 business template tailored for luxury alpine chalets, mountain thermal lodges, and ski-in boutique retreats.

- **Template ID:** `ENTIU-HOTEL-002`
- **Creative Direction:** Deep Pine (`#14221D`), Champagne (`#E8D8B9`), Snow (`#F9FAF8`)
- **Typography:** `Playfair Display` (headings) + `Lato` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Centered monogram header, panoramic chalet hero with inline date-range availability estimator form, 3-suite showcase, thermal spa aside, seasonal packages
  2. `suites.html` — Interactive suite filter (`All`, `Ski-In`, `Private Sauna`, `Family`), 4-chalet catalog, rate comparison table
  3. `suite-detail.html` — Bergblick Ridge Loft split detail with interactive gallery switcher, rate breakdown table, direct suite inquiry form
  4. `thermal-spa.html` — Dark pine thermal sanctuary, 3 hydrotherapy circuit rituals, treatment duration table, day-pass aside
  5. `packages.html` — Seasonal Winter Ski / Summer Alpine toggle, 4 retreat packages, half-board alpine dining aside
  6. `reservations.html` — Two-column interactive stay booking & live currency/rate calculator form with alpine transfer schedule table

## 2. Quick Start & Deployment
1. Preview locally with any static web server:
   ```bash
   python -m http.server 8000
   ```
   Visit `http://127.0.0.1:8000/index.html`.
2. Deploy statically to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** while preserving the `assets/` folder next to all `.html` files.

## 3. Customization Guide
- **Palette & Contrast Rules:** Edit the `:root` variables inside `<style>` (`--bg-pine`, `--card-pine`, `--bg-snow`, `--accent-champagne`). Always keep `#E8D8B9` Champagne text on dark `#14221D` / `#1C3029` backgrounds (or pair `#E8D8B9` button fills with `#14221D` text). Never place `#E8D8B9` text on light `#F9FAF8` snow sections.
- **Typography:** Swap `Playfair Display` and `Lato` in the Google Fonts `<link>` and `.f-serif` / `body` CSS declarations.
- **Brand Copy & Contact:** Replace `Haus Bergblick Lodge (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, and update the reserved demo phone (`+44 20 7946 0000`) and email (`reservations@hausbergblick.example`).
- **Search Indexing:** Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before launch.

## 4. Forms & Interactive UI Setup
- `index.html`, `suite-detail.html`, and `reservations.html` use HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` confirmation banners.
- Connect forms to a PMS booking engine, Formspree (`action="https://formspree.io/f/your-id"`), or Netlify Forms inside each form's submit listener.

## 5. Commercial License & Image Attributions
Licensed for commercial deployment under the ENTIU 4.0 template license. Local photography in `assets/` is sourced from Wikimedia Commons:

### Attribution Required (`CC BY-SA 4.0`)
| File | Title | Author | License | Source |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Lech-Oberlech-Chalet N-11ASD | Asurnipal | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Lech-Oberlech-Chalet_N-11ASD.jpg |
| `assets/img_04.jpg` | Chalet Beuil bois | Aeroceanaute | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Chalet_Beuil_bois.jpg |
| `assets/img_05.jpg` | Chalet d'alpage "Le Crot" | Cdamond | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Chalet_d%27alpage_%22Le_Crot%22.jpg |
| `assets/img_07.jpg` | Saulcy-sur-Meurthe-Chalet Saint-Hubert | Ji-Elle | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Saulcy-sur-Meurthe-Chalet_Saint-Hubert.jpg |

### Public Domain & CC0 Assets (No Attribution Required)
- `assets/img_02.jpg` — *Vršič 2014 (4)* by Aleš Krivec (`CC0`, https://commons.wikimedia.org/wiki/File:Vr%C5%A1i%C4%8D_2014_(4).jpg)
- `assets/img_03.jpg` — *Chalets and ski lifts near Montfrais, Vaujany, 2026* by DimiTalen (`CC0`, https://commons.wikimedia.org/wiki/File:Chalets_and_ski_lifts_near_Montfrais,_Vaujany,_2026.jpg)
- `assets/img_06.jpg` — *Marmolada, Italy* by Marco Bonomo (`CC0`, https://commons.wikimedia.org/wiki/File:Marmolada,_Italy.jpg)
- `assets/img_08.jpg` — *View from a resort in the Alps (Unsplash)* by Milada Vigerova mili_vigerova (`CC0`, https://commons.wikimedia.org/wiki/File:View_from_a_resort_in_the_Alps_(Unsplash).jpg)
