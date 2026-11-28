# ENTIU-BARBER-003 — Sovereign Shave Lounge (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Sovereign Shave Lounge (Sample)** is a 6-page static HTML5 business template designed for luxury shave lounge & private grooming brands, independent studios, and traditional barbering houses.

- **Template ID:** `ENTIU-BARBER-003`
- **Creative Direction:** Deep Espresso, Champagne Linen & Forest (`#181411`, `#231D18`, `#D4AF6A`)
- **Typography:** `'Cinzel', Georgia, serif` (headings) + `'Lato', system-ui, sans-serif` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — St James's Private Shave Suites & Botanical Grooming
  2. `rituals.html` — Signature Straight-Razor Shaves, Facials & Scalp Care
  3. `private-suites.html` — Soundproof Timber Suites, Group Bookings & Concierge
  4. `tonics-blades.html` — German Steel Razors, Badger Brushes & Jermyn Colognes
  5. `etiquette.html` — House Dress Code, Arrival Timing & Lounge Protocol
  6. `reserve.html` — Private Suite & Master Barber Concierge Request

## 2. Install & Deploy
1. Preview locally using any static HTTP server from this template root:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build step. Keep the `assets/` folder intact alongside all `.html` files.

## 3. Customize Palette, Fonts & Brand Copy
- **Color Palette & CSS Variables:** Adjust `:root` custom properties inside `<style>` on each page (`#181411`, `#231D18`, `#2F2720`, `#F5EFE6`, `#CBBFA9`, `#D4AF6A`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and `font-family` declarations in `<style>`.
- **Demo Notice & Contacts:** Replace `Sovereign Shave Lounge (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the reserved sample contacts (`+44 20 7946 0633`, `concierge@sovereignshave-sample.example`, `3 Jermyn Arcade, St James's, London`).
- **Search Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before production launch.

## 4. Form & FormSubmit Setup
- `index.html` and `reserve.html` include client-side validated `<form>` elements using HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback without page reload.
- To connect real email notifications, add `action="https://formsubmit.co/your@email.com"` or `action="https://formspree.io/f/your-id"` with `method="POST"` and submit via `fetch()` inside the form submit listener.

## 5. Commercial License & Wikimedia Commons Attributions
Local photography in `assets/` originates from Wikimedia Commons under commercial-compatible open licenses (`CC0`, `Public domain`, `CC BY`, `CC BY-SA`).

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | The Shave | David Weekly | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:The_Shave.jpg |
| `assets/img_02.jpg` | Wacker Jungmeister Rasiermesser mit Pinsel und Schale | Frank Schulenburg | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Wacker_Jungmeister_Rasiermesser_mit_Pinsel_und_Schale.jpg |
| `assets/img_03.jpg` | Jorj barbershop In iran mashhad City Canon Photography Mostafa Meraji 06 | Mostafameraji | CC0 | https://commons.wikimedia.org/wiki/File:Jorj_barbershop_In_iran_mashhad_City_Canon_Photography_Mostafa_Meraji_06.jpg |
| `assets/img_04.jpg` | Barbershop Ritual 07 Beard Trimming | Alvinategyeka | CC0 | https://commons.wikimedia.org/wiki/File:Barbershop_Ritual_07_Beard_Trimming.jpg |
| `assets/img_05.jpg` | Afeitado tradicional | CoffeeAddict | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:Afeitado_tradicional.JPG |
| `assets/img_06.jpg` | Taylor of Old Bond Street products | Sarah G... | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Taylor_of_Old_Bond_Street_products.jpg |
| `assets/img_07.jpg` | Truefitt & Hill products | psd (Paul Downey) | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Truefitt_%26_Hill_products.jpg |
| `assets/img_08.jpg` | A Ghanaian Barber trims a beard | Gkbediako | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:A_Ghanaian_Barber_trims_a_beard.jpg |
