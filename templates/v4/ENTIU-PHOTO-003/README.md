# ENTIU-PHOTO-003 — Kestrel Architectural Visuals (Sample)

A 6-page static HTML5 business template tailored for architectural photographers, spatial visual studios, and commercial built-environment practices. Built with a cool gallery surface (`#F8FAFC`), crisp architectural slate ink (`#0F172A`), cobalt technical accents (`#2563EB`), `Bricolage Grotesque` display headings, and `Inter` body typography.

## Installation & Deployment
1. Extract the ZIP archive keeping `index.html`, the five subpage `.html` files, and the `assets/` directory in the same root folder.
2. Deploy directly to Netlify, Cloudflare Pages, Vercel, GitHub Pages, AWS S3, or any static web server.
3. No bundler or server-side runtime is needed; Tailwind CSS and Google Fonts load via standard CDN links.

## Customization Guide
- **Color Palette**: Edit the CSS custom properties in `<style>` (`--bg: #F8FAFC`, `--surface: #FFFFFF`, `--band: #EFF4F9`, `--ink: #0F172A`, `--muted: #475569`, `--accent: #2563EB`).
- **Typography**: Update the Google Fonts `<link>` (`Bricolage Grotesque` and `Inter`) and `.f-head` rules in each page `<head>`.
- **Demo Details**: Replace `Kestrel Architectural Visuals (Sample)`, `+44 20 7946 0419`, `studio@kestrel-visuals-demo.example`, and the Barbican demo address across all 6 HTML files.
- **SEO & Indexing**: Customize `<title>` and `<meta name="description">`, and remove `<meta name="robots" content="noindex, nofollow" />` prior to production launch.

## Form Setup
Both `licensing.html` (Multi-Party Cost-Share Estimator & Quote Form) and `commission.html` (Commission Brief & Sun-Path Booking Form) include native HTML5 `required` / `type="email"` constraint validation (`checkValidity()`) and local demo confirmation banners. Connect `action="..."` and `method="POST"` to your preferred form backend (Formspree, Basin, or custom API) before going live.

## Commercial License & Image Licensing
This ENTIU GLOBAL 4.0 template package is licensed for commercial client and agency deployment upon purchase.

### Image Licensing (Wikimedia Commons)
All 8 local assets (`assets/img_01.jpg` through `assets/img_08.jpg`) are `CC0` (Public Domain Dedication) sourced via Wikimedia Commons (no attribution legally required, commercial use permitted). See `docs/asset_sources_v4.json` for individual source URLs and authors.
