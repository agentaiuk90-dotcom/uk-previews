# ENTIU-LAW-003 — Bramwell Chambers (Sample)

A 6-page static HTML5 business template crafted for barristers' chambers, appellate advocacy practices, civil litigation sets, and public access legal counsel. Built with a warm parchment palette (`#FBF9F5`), burgundy chambers accents (`#5B1B24`), charcoal ink (`#27272A`), `EB Garamond` serif display headings, and `Karla` body typography.

## Installation & Deployment
1. Extract the ZIP archive keeping `index.html`, the five subpage `.html` files, and the `assets/` directory in the same root folder.
2. Deploy directly to Netlify, Cloudflare Pages, Vercel, GitHub Pages, AWS S3, or any standard static web server.
3. No build step or package manager is required; Tailwind CSS and Google Fonts load via CDN.

## Customization Guide
- **Color Palette**: Edit CSS custom properties in `<style>` (`--parchment: #FBF9F5`, `--surface: #F3EFE6`, `--ink: #27272A`, `--muted: #52525B`, `--burgundy: #5B1B24`).
- **Typography**: Update the Google Fonts `<link>` (`EB Garamond` and `Karla`) and `.f-head` rules in each page `<head>`.
- **Demo Brand & Contacts**: Replace `Bramwell Chambers (Sample)`, `+44 20 7946 0724`, `clerks@bramwell-chambers-demo.example`, and fictional barrister biographies across all 6 HTML files.
- **SEO & Indexing**: Customize `<title>` and `<meta name="description">`, and remove `<meta name="robots" content="noindex, nofollow" />` prior to live launch.

## Form Setup
Clerk instruction and fee estimation forms (`index.html`, `fees.html`, `clerks.html`) enforce HTML5 `required` / `type="email"` constraint validation (`checkValidity()`) and render local demo confirmation notices. Connect `<form action="..." method="POST">` to your clerks' room intake endpoint, Formspree, or Basin before going live.

## Commercial License & Image Licensing
This ENTIU GLOBAL 4.0 template package is licensed for commercial client and agency deployment upon purchase.

### Image Licensing (Wikimedia Commons)
All 8 local assets (`assets/img_01.jpg` through `assets/img_08.jpg`) are `CC0` (Public Domain Dedication) sourced via Wikimedia Commons (no attribution legally required, commercial use permitted). See `docs/asset_sources_v4.json` for individual source URLs and authors.
