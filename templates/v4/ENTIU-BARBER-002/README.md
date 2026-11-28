# ENTIU-BARBER-002 — Fade District Studio (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Fade District Studio (Sample)** is a 6-page static HTML5 business template designed for modern fade studio & urban barbering brands, independent studios, and traditional barbering houses.

- **Template ID:** `ENTIU-BARBER-002`
- **Creative Direction:** Brutalist Monochrome, Asphalt & Signal Amber (`#121214`, `#1B1B1F`, `#F59E0B`)
- **Typography:** `'Bebas Neue', sans-serif` (headings) + `'Manrope', system-ui, sans-serif` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Brooklyn Skin Fades, Textured Crops & Precision Grooming
  2. `fade-menu.html` — Zero-Gap Skin Fades, Burst Fades & Scissor Crops
  3. `lookbook.html` — Filtered Cut Archive — Fades, Crops & Lineups
  4. `barber-crew.html` — Brooklyn Cutters, Shift Schedule & Guard Calibration
  5. `membership.html` — Monthly Cut Passes, Priority Slots & Crew Perks
  6. `appointments.html` — Book a Chair Slot at Mercer Alley, Brooklyn

## 2. Install & Deploy
1. Preview locally using any static HTTP server from this template root:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with zero build step. Keep the `assets/` folder intact alongside all `.html` files.

## 3. Customize Palette, Fonts & Brand Copy
- **Color Palette & CSS Variables:** Adjust `:root` custom properties inside `<style>` on each page (`#121214`, `#1B1B1F`, `#25252B`, `#F4F4F5`, `#B4B4BE`, `#F59E0B`).
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and `font-family` declarations in `<style>`.
- **Demo Notice & Contacts:** Replace `Fade District Studio (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and replace the reserved sample contacts (`+1 555-0162`, `cuts@fadedistrict-sample.example`, `88 Mercer Alley, Brooklyn, NY`).
- **Search Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before production launch.

## 4. Form & FormSubmit Setup
- `index.html` and `appointments.html` include client-side validated `<form>` elements using HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback without page reload.
- To connect real email notifications, add `action="https://formsubmit.co/your@email.com"` or `action="https://formspree.io/f/your-id"` with `method="POST"` and submit via `fetch()` inside the form submit listener.

## 5. Commercial License & Wikimedia Commons Attributions
Local photography in `assets/` originates from Wikimedia Commons under commercial-compatible open licenses (`CC0`, `Public domain`, `CC BY`, `CC BY-SA`).

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Barber cutting hair with comb. Back view of man in barber shop | Nenad Stojkovic | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Barber_cutting_hair_with_comb._Back_view_of_man_in_barber_shop.jpg |
| `assets/img_02.jpg` | Barber shop haircutting session (51210342653) | Hair Spies from US | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Barber_shop_haircutting_session_(51210342653).jpg |
| `assets/img_03.jpg` | Standard-type haircutting shears for hairdressers | Pittigrilli | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Standard-type_haircutting_shears_for_hairdressers.jpg |
| `assets/img_04.jpg` | Haircut or hair Salon From Iran- Canon Photography- Mostafa Meraji- fashion Photo 02 | Mostafameraji | CC0 | https://commons.wikimedia.org/wiki/File:Haircut_or_hair_Salon_From_Iran-_Canon_Photography-_Mostafa_Meraji-_fashion_Photo_02.jpg |
| `assets/img_05.jpg` | Barbershop haircutting session (51209426512) | Hair Spies from US | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Barbershop_haircutting_session_(51209426512).jpg |
| `assets/img_06.jpg` | Thinning shears from Japanese company Mizutani | Pittigrilli | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Thinning_shears_from_Japanese_company_Mizutani.jpg |
| `assets/img_07.jpg` | Young men with trendy haircut at barber shop | Nenad Stojkovic | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Young_men_with_trendy_haircut_at_barber_shop.jpg |
| `assets/img_08.jpg` | Men's haircut (51210139991) | Hair Spies from US | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Men's_haircut_(51210139991).jpg |
