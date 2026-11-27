# ENTIU-LAW-002 — Halcyon Legal Partners (Sample)

A 6-page static HTML5 business template engineered for corporate law firms, cross-border M&A boutiques, venture counsel, and technology regulatory practices. Built with an executive midnight navy palette (`#0B132B`), elevated slate surfaces (`#14203F`), steel blue accents (`#3A506B`), `Libre Baskerville` serif headings, and `Plus Jakarta Sans` UI typography.

## Installation & Deployment
1. Extract the ZIP archive keeping `index.html`, the five subpage `.html` files, and the `assets/` directory in the same root folder.
2. Upload directly to Netlify, Cloudflare Pages, Vercel, GitHub Pages, AWS S3, or any standard static web server.
3. No build pipeline is required; Tailwind CSS and Google Fonts are referenced via CDN.

## Customization Guide
- **Color Palette**: Update the CSS tokens in `<style>` (`--bg: #0B132B`, `--card: #14203F`, `--ink: #E2E8F0`, `--muted: #B8C5D6`, `--accent: #3A506B`, `--ice: #93C5FD`).
- **Typography**: Edit the Google Fonts `<link>` (`Libre Baskerville` and `Plus Jakarta Sans`) and `.f-head` rules in each HTML `<head>`.
- **Demo Brand & Contacts**: Replace `Halcyon Legal Partners (Sample)`, `+44 20 7946 0310`, `+1 555-0148`, `counsel@halcyon-legal-demo.example`, and fictional partner bios across all 6 HTML pages before live deployment.
- **Search Indexing**: Update `<title>` and `<meta name="description">`, and remove `<meta name="robots" content="noindex, nofollow" />` when publishing.

## Form Setup
The counsel inquiry forms on `index.html`, `briefings.html`, and `inquiry.html` implement native HTML5 `required` / `type="email"` constraint validation (`checkValidity()`) and an inline demo status region. To connect a live intake desk, configure the `<form>` `action` and `method="POST"` to point to your encrypted client-intake API, Formspree, or Basin endpoint and remove `event.preventDefault()`.

## Commercial License & Image Attributions
This ENTIU GLOBAL 4.0 template package is licensed for commercial client and agency deployment upon purchase.

### Image Attributions (Wikimedia Commons)
The following local assets in `assets/` require attribution under Creative Commons licenses:
- **`assets/img_01.jpg`** — *"WilmerHale's conference room in DC office"* by **Arhamilton123**, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Source: https://commons.wikimedia.org/wiki/File:WilmerHale%27s_conference_room_in_DC_office_.jpg
- **`assets/img_07.jpg`** — *"Conference Room I, 10th River Management Office interior 20220525"* by **Allenwang6212a**, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Source: https://commons.wikimedia.org/wiki/File:Conference_Room_I,_10th_River_Management_Office_interior_20220525.jpg

Remaining assets (`img_02.jpg`, `img_03.jpg`, `img_04.jpg`, `img_05.jpg`, `img_06.jpg`, `img_08.jpg`) are `CC0` (Public Domain Dedication) via Wikimedia Commons.
