# ENTIU-PHOTO-002 — Silvergrain Documentary (Sample)

A 6-page static HTML5 business template crafted for analog film photographers, documentary collectives, and silver gelatin darkroom labs. Built with a warm archival paper palette (`#F4F1EA`), sepia charcoal ink (`#231F1D`), safelight crimson accents (`#A63A3A`), `Newsreader` editorial serif headings, and `Space Mono` contact-sheet metadata.

## Installation & Deployment
1. Unzip the package so `index.html`, the five subpage `.html` files, and the `assets/` directory remain at the same root level.
2. Upload all files to any static host (Netlify, Cloudflare Pages, Vercel, GitHub Pages, S3, or Nginx/Apache).
3. No build step or Node.js runtime is required; Tailwind CSS is loaded via CDN alongside Google Fonts.

## Customization Guide
- **Color Palette**: Update the inline `<style>` tokens in each HTML file (`--paper: #F4F1EA`, `--surface: #EAE4D7`, `--ink: #231F1D`, `--muted: #4E4743`, `--accent: #A63A3A`).
- **Typography**: Replace the Google Fonts `<link>` (`Newsreader` and `Space Mono`) and `.f-head` / `.f-mono` utility rules if pairing alternative serif and monospace typefaces.
- **Copy & Demo Placeholders**: Replace `Silvergrain Documentary (Sample)`, `+44 20 7946 0182`, `darkroom@silvergrain-demo.example`, and the Clerkenwell demo address across all 6 HTML pages before publishing.
- **Metadata**: Update `<title>`, `<meta name="description">`, and remove `<meta name="robots" content="noindex, nofollow" />` when launching a live production site.

## Form Setup
All forms (`index.html`, `darkroom.html`, `commissions.html`) ship with client-side HTML5 constraint validation (`required`, `type="email"`, `checkValidity()`) and an illustrative demo confirmation message. To receive real submissions:
1. Point the `<form>` `action` attribute to your form endpoint (such as Formspree, Basin, Formsubmit, or a serverless worker) with `method="POST"`.
2. Remove or adapt the inline `event.preventDefault()` handler so validated submissions post to your live endpoint.

## Commercial License & Image Attributions
This ENTIU GLOBAL 4.0 template package is licensed for commercial client and agency deployment upon purchase.

### Image Attributions (Wikimedia Commons)
The following local assets in `assets/` require attribution under Creative Commons licenses:
- **`assets/img_05.jpg`** — *"Clyde Butcher Darkroom Profile Photograph"* by **Tlziegler38**, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source: https://commons.wikimedia.org/wiki/File:Clyde_Butcher_Darkroom_Profile_Photograph.jpg
- **`assets/img_07.jpg`** — *"Nikon FE Heinz-Vale"* by **Heinz-Vale**, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Source: https://commons.wikimedia.org/wiki/File:Nikon_FE_Heinz-Vale.jpg
- **`assets/img_08.jpg`** — *"Nikon Series FE with 50 mm lens 1982"* by **Mathieu Landretti**, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Source: https://commons.wikimedia.org/wiki/File:Nikon_Series_FE_with_50_mm_lens_1982.jpg

Remaining assets (`img_01.jpg`, `img_02.jpg`, `img_03.jpg`, `img_04.jpg`, `img_06.jpg`) are `CC0` (Public Domain Dedication) via Wikimedia Commons.
