# ENTIU-FINANCE-002 — LedgerPulse Advisory (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**LedgerPulse Advisory (Sample)** is a 6-page static HTML5 business template designed for fractional cfo & saas accounting practices.

- **Template ID:** `ENTIU-FINANCE-002`
- **Creative Direction:** Modern Fintech Chalk, Deep Slate & Indigo
- **Palette:** Background `#F8FAFC`, Surface `#FFFFFF`, Alt Surface `#EEF2FF`, Text `#111827`, Accent `#4338CA`, Footer `#111827`
- **Typography:** `Sora` (Display) + `Instrument Sans` (Body) + `Fira Code` (Mono) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Fintech hero, live runway & burn estimator form, 2 SaaS service pillars, retainer comparison table, and SOC 2 compliance aside
  2. `fractional-cfo.html` — Four board-reporting, cash-flow forecasting, fundraising, and unit-economics CFO deliverables
  3. `saas-bookkeeping.html` — ASC 606 close matrix, interactive ARR/net-retention calculator, and automated ERP controls aside
  4. `runway-planner.html` — Filterable growth, bridge-round, and profitability scenario models
  5. `retainer-tiers.html` — Three growth-stage CFO retainer cards, SLA comparison table, and onboarding FAQ
  6. `book-discovery.html` — Validated CFO discovery intake form and San Francisco desk details

## 2. Quick Start & Deployment
1. Preview locally using any static HTTP server from this directory:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html` in your browser.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build step. Keep `assets/` alongside the `.html` files so `assets/img_01.jpg`..`img_08.jpg` resolve cleanly.

## 3. Customization Guide
- **Palette & CSS Variables:** Edit the `:root` custom properties inside each page's `<style>` block (`--bg`, `--surface`, `--alt`, `--border`, `--text`, `--muted`, `--accent`, `--footer-bg`).
- **Typography:** Update the Google Fonts `<link>` in `<head>` and `.f-disp` / `body` / `.f-mono` font-family declarations.
- **Brand Copy & Contact:** Replace `LedgerPulse Advisory (Sample)`, remove the top ENTIU 4.0 Reference Demo banner, and replace the reserved sample phone (`+1 555-0182`), email (`cfo@ledgerpulse-sample.example`), and address (`350 Howard Street, Suite 400, San Francisco, CA`).
- **Search Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to production launch.

## 4. Forms & Interactive UI Setup
- Every `<form>` uses native HTML5 constraints (`required`, `<input type="email" required>`), `checkValidity()` / `reportValidity()`, and an `aria-live="polite"` status region without page reload.
- To connect live submissions, point `action="https://formspree.io/f/your-id"` (`method="POST"`) or wire `fetch()` inside the submit event listener.
- All interactive filters, estimators, and calculators run in vanilla ES5/ES6 JavaScript with zero external dependencies.

## 5. Commercial License & Image Attributions
This template package is licensed for commercial deployment under the ENTIU 4.0 template license. All 8 local photographs in `assets/` are sourced from Wikimedia Commons under commercial-compatible licenses:

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | BlueWhite Coworking Brainstorming room | Mohkermani | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:BlueWhite_Coworking_Brainstorming_room.jpg |
| `assets/img_02.jpg` | Business professional engages in note-taking during a meeting at a modern office desk | Shixart1985 | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Business_professional_engages_in_note-taking_during_a_meeting_at_a_modern_office_desk.jpg |
| `assets/img_03.jpg` | Coworkers in Bangalore Coworking Hub | MonamiThakur | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Coworkers_in_Bangalore_Coworking_Hub.JPG |
| `assets/img_04.jpg` | CM Deep Ellum 12122018-28 (1) | Thecommondesk | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:CM_Deep_Ellum_12122018-28_(1).jpg |
| `assets/img_05.jpg` | Coworking Audiovisual NOLICH | Espacio Nolich | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Coworking_Audiovisual_NOLICH.jpg |
| `assets/img_06.jpg` | Cowork Videmonte | Hipersyl | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Cowork_Videmonte.jpg |
| `assets/img_07.jpg` | Coworking Space Garage Bilk Duesseldorf - panoramio | silentdan | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Coworking_Space_Garage_Bilk_Duesseldorf_-_panoramio.jpg |
| `assets/img_08.jpg` | Businessman prepares for a meeting with a laptop and drinks present on the table | Shixart1985 | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Businessman_prepares_for_a_meeting_with_a_laptop_and_drinks_present_on_the_table.jpg |
