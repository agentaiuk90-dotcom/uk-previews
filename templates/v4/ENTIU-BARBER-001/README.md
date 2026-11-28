# ENTIU-BARBER-001 — Barrow & Blade Barbers (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Barrow & Blade Barbers (Sample)** is a 6-page static HTML5 business template designed for heritage barbershop & wet shave brands, independent studios, and traditional barbering houses.

- **Template ID:** `ENTIU-BARBER-001`
- **Creative Direction:** Heritage Mahogany, Cream & Brass (`#F6F1E9`, `#FFFDF9`, `#7D2020`)
- **Typography:** `'Playfair Display', Georgia, serif` (headings) + `'Source Sans 3', system-ui, sans-serif` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Traditional Soho Barbershop & Straight-Razor Shaves
  2. `cuts-shaves.html` — Scissor Cuts, Hot-Towel Shaves & Beard Conditioning
  3. `master-barbers.html` — Senior Barbers, Chair Roster & Craft Standards
  4. `grooming-apothecary.html` — Small-Batch Shaving Soaps, Pomades & Badger Brushes
  5. `gallery.html` — Savile Passage Shopfront, Vintage Chairs & Heritage Archive
  6. `book-chair.html` — Reserve a Chair or Walk-In Waitlist Slot in Soho

## 2. Install & Deploy
1. Preview locally using any static HTTP server from this template root:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build step. Keep the `assets/` folder intact alongside all `.html` files.

## 3. Customize Palette, Fonts & Brand Copy
- **Color Palette & CSS Variables:** Adjust `:root` custom properties inside `<style>` on each page (`#F6F1E9`, `#FFFDF9`, `#EAE0D0`, `#261812`, `#5B4338`, `#7D2020`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and `font-family` declarations in `<style>`.
- **Demo Notice & Contacts:** Replace `Barrow & Blade Barbers (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the reserved sample contacts (`+44 20 7946 0611`, `chair@barrowblade-sample.example`, `11 Savile Passage, Soho, London`).
- **Search Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before production launch.

## 4. Form & FormSubmit Setup
- `index.html` and `book-chair.html` include client-side validated `<form>` elements using HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback without page reload.
- To connect real email notifications, add `action="https://formsubmit.co/your@email.com"` or `action="https://formspree.io/f/your-id"` with `method="POST"` and submit via `fetch()` inside the form submit listener.

## 5. Commercial License & Wikimedia Commons Attributions
Local photography in `assets/` originates from Wikimedia Commons under commercial-compatible open licenses (`CC0`, `Public domain`, `CC BY`, `CC BY-SA`).

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Barber shop, Quebec city, Canada | Wilfredor | CC0 | https://commons.wikimedia.org/wiki/File:Barber_shop,_Quebec_city,_Canada.jpg |
| `assets/img_02.jpg` | Barberpole of Floyd's Barbershop, Irvine | Zeta Puppis (Naos) | CC0 | https://commons.wikimedia.org/wiki/File:Barberpole_of_Floyd's_Barbershop,_Irvine.jpg |
| `assets/img_03.jpg` | Barber Bros Co, Isle of Capri, Queensland 02 | Kgbo | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Barber_Bros_Co,_Isle_of_Capri,_Queensland_02.jpg |
| `assets/img_04.jpg` | The Barber Shop, Devonport | Bjankuloski06 | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:The_Barber_Shop,_Devonport.jpg |
| `assets/img_05.jpg` | Barber Pole At Gino's, Murray Avenue (Pittsburgh, PA) (329736861) | takomabibelot | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Barber_Pole_At_Gino's,_Murray_Avenue_(Pittsburgh,_PA)_(329736861).jpg |
| `assets/img_06.jpg` | Barber Bros Co, Isle of Capri, Queensland 07 | Kgbo | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Barber_Bros_Co,_Isle_of_Capri,_Queensland_07.jpg |
| `assets/img_07.jpg` | Old School Barber Shop Micklegate York Jun26 | Malcolmxl5 | CC0 | https://commons.wikimedia.org/wiki/File:Old_School_Barber_Shop_Micklegate_York_Jun26.jpg |
| `assets/img_08.jpg` | The barber chairs gn | Gnangcomapp | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:The_barber_chairs_gn.jpg |
