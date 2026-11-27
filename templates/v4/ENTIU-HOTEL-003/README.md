# ENTIU-HOTEL-003 — The Mercer Quarter Hotel (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**The Mercer Quarter Hotel (Sample)** is a 6-page static HTML5 business template tailored for urban boutique design hotels, art-district residences, and architectural hospitality venues.

- **Template ID:** `ENTIU-HOTEL-003`
- **Creative Direction:** Editorial Ink (`#18181B`), Dusty Rose (`#C08497`), Alabaster (`#FAFAFA`)
- **Typography:** `Instrument Serif` (headings) + `Outfit` (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Minimal two-row header, gallery-style staggered hero (landscape + 3:4 portrait), neighborhood guide aside, 4-room editorial grid, mezzanine lounge feature, concierge form
  2. `rooms.html` — Interactive room category filter (`All`, `Lofts`, `Corner Suites`), 3-row editorial room showcase, amenities & floor comparison table
  3. `neighborhood.html` — Mercer Quarter manifesto, interactive district spot filter (`Galleries`, `Vinyl & Books`, `Espresso`, `Late Dining`), curated cards, walking map & transit aside
  4. `rooftop-bar.html` — Dark ink Rosewater Mezzanine & Drawing Room hero, cocktail & tasting menus, salon hours aside, table reservation form
  5. `experiences.html` — Exhibition hero, upcoming artist residency schedule table, curated private salon experiences
  6. `concierge.html` — Arrival & check-in showcase, bespoke interactive concierge & stay estimator form, direct concierge desk aside

## 2. Quick Start & Deployment
1. Preview locally using any static server:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages**. Keep the `assets/` folder alongside all `.html` files so relative paths remain valid.

## 3. Customization Guide
- **Colors & WCAG AA Contrast Rules:** Edit the CSS custom properties in `<style>` (`--bg-ink`, `--bg-alabaster`, `--accent-rose`, `--rose-on-light`). Keep `#C08497` Dusty Rose text strictly on `#18181B` / `#27272A` dark surfaces (or pair `#C08497` button fills with `#18181B` ink). On light `#FAFAFA` alabaster sections, use `#8A4A60` or `#7D3F55`.
- **Fonts:** Update `Instrument Serif` and `Outfit` in the Google Fonts `<link>` and CSS `.f-ed` / `body` font stacks.
- **Brand Copy & Phone:** Replace `The Mercer Quarter Hotel (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, and swap the reserved phone (`+1 555-0100`) and email (`concierge@mercerquarter.example`).
- **Search Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` for production.

## 4. Forms & Interactive UI Setup
- `index.html`, `rooftop-bar.html`, and `concierge.html` use HTML5 `checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` status confirmations.
- Wire live bookings by attaching Formspree (`action="https://formspree.io/f/your-id"`), Netlify Forms, or a hospitality PMS webhook in each form's submit listener.

## 5. Commercial License & Image Attributions
Licensed for commercial deployment under the ENTIU 4.0 template license. Local photography in `assets/` is sourced from Wikimedia Commons:

### Attribution Required (`CC BY 4.0` / `CC BY-SA 4.0`)
| File | Title | Author | License | Source |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Lobby lounge of Amantaka Suite Amantaka luxury Resort & Hotel Luang Prabang Laos | Basile Morin | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Lobby_lounge_of_Amantaka_Suite_Amantaka_luxury_Resort_%26_Hotel_Luang_Prabang_Laos.jpg |
| `assets/img_03.jpg` | Montien Hotel, Si Lom, Bangkok (2022) - lobby interior | Chainwit. | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Montien_Hotel,_Si_Lom,_Bangkok_(2022)_-_lobby_interior.jpg |
| `assets/img_04.jpg` | Hotel Andaluz Lobby | Kenneth C. Zirkel | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Hotel_Andaluz_Lobby.jpg |
| `assets/img_06.jpg` | MC 澳門金沙 Sands Macao hotel lobby interior 酒店大堂 Nov 2016 Lnv 03 | Gaehjgdhb | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:MC_%E6%BE%B3%E9%96%80%E9%87%91%E6%B2%99_Sands_Macao_hotel_lobby_interior_%E9%85%92%E5%BA%97%E5%A4%A7%E5%A0%82_Nov_2016_Lnv_03.jpg |
| `assets/img_08.jpg` | Fairmont The Norfolk Hotel lobby | Pi3.124 | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Fairmont_The_Norfolk_Hotel_lobby.jpg |

### Public Domain & CC0 Assets (No Attribution Required)
- `assets/img_02.jpg` — *JP 日本 Japan 四條 Shijo 京都 Kyoto black hotel main lobby interior June 2026 N13P 01* by TKdows 2026 (`CC0`, https://commons.wikimedia.org/wiki/File:JP_%E6%97%A5%E6%9C%AC_Japan_%E5%9B%9B%E6%A2%9D_Shijo_%E4%BA%AC%E9%83%BD_Kyoto_black_hotel_main_lobby_interior_June_2026_N13P_01.jpg)
- `assets/img_05.jpg` — *Apartment hotel Nice* by Paikan06 (`CC0`, https://commons.wikimedia.org/wiki/File:Apartment_hotel_Nice.jpg)
- `assets/img_07.jpg` — *Thiranagama Sri Lanka Riff Hotel 5-star resort Suite bedroom* by Xandrium (`CC0`, https://commons.wikimedia.org/wiki/File:Thiranagama_Sri_Lanka_Riff_Hotel_5-star_resort_Suite_bedroom.jpg)
