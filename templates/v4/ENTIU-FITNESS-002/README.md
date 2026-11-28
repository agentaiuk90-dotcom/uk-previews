# ENTIU-FITNESS-002 — Solstice Reformer Pilates (Sample)

**Template ID:** `ENTIU-FITNESS-002`  
**Version:** `4.0.0`  
**Industry:** Reformer Pilates & Movement Fitness Studio  
**Creative Direction:** Warm Oat Linen (`#FAF6F0`), Terracotta Clay (`#9A4A35`), Espresso (`#2B211B`)  
**Typography:** `Cormorant Garamond` (Headings) + `Outfit` (Body/UI)

> **Demo Notice:** `Solstice Reformer Pilates (Sample)`, sample USD packages, class schedule, and `+1 555-0154` / `studio@solstice-demo.example` are illustrative placeholders only.

---

## 1. Overview & Included Pages (6)

1. `index.html` — Studio hero & apparatus aside, interactive level filter, weekly schedule table, and intro booking form
2. `reformer.html` — Filterable reformer class tracks and spring calibration overview
3. `instructors.html` — Faculty standards and 5 core movement principles
4. `mat-mobility.html` — 6-tile studio & mat sanctuary gallery plus equipment matrix
5. `schedule.html` — Interactive time-window schedule filter and studio etiquette FAQ
6. `book-session.html` — Full intro booking form, first-visit prep, and package table

---

## 2. Installation & Deployment

1. Preview locally by starting a static HTTP server:
   ```bash
   python -m http.server 8000
   ```
2. Deploy to Cloudflare Pages, Netlify, Vercel, or GitHub Pages. Keep `assets/img_01.jpg`..`img_08.jpg` alongside all `.html` files.
3. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` for production launch.

---

## 3. Customization Guide

- **Palette:** Update CSS custom properties in `:root` (`--bg`, `--surf`, `--surf2`, `--ink`, `--muted`, `--accent`, `--foot`). All text combinations meet WCAG 2.2 AA contrast.
- **Typography:** Swap Google Fonts `<link>` in `<head>` and `--f-disp` / `--f-body` definitions.
- **Demo Details:** Replace `(Sample)` titles, Portland address, `+1 555-0154`, and `studio@solstice-demo.example`.

---

## 4. Forms & Interactive UI Setup

- Forms on `index.html` and `book-session.html` use HTML5 constraint validation (`required`, `type="email"`, `pattern=".*\S.*"`) and display `aria-live="polite"` confirmation copy.
- Connect a live booking API or FormSubmit/Formspree endpoint by updating the form `action` or posting JSON via `fetch()`.
- Reformer level toggles and timetable filters operate in vanilla JavaScript.

---

## 5. Commercial License & Image Attributions

Template HTML/CSS/JS is licensed under the ENTIU 4.0 Commercial Template License. Bundled photography originates from Wikimedia Commons under commercial-compatible licenses:

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×853 | `CC BY-SA 4.0` | Greatmats | Platinum Yoga | https://commons.wikimedia.org/wiki/File:Platinum_Yoga.jpg |
| 2 | `assets/img_02.jpg` | 1280×960 | `CC BY 4.0` | Clubpilatesbrest | Club Pilates Brest kergaradec studio pilates reformer salon | https://commons.wikimedia.org/wiki/File:Club_Pilates_Brest_kergaradec_studio_pilates_reformer_salon.jpg |
| 3 | `assets/img_03.jpg` | 960×1280 | `CC BY-SA 4.0` | Rattanaprasit | Yoga class in the hotel yoga studio | https://commons.wikimedia.org/wiki/File:Yoga_class_in_the_hotel_yoga_studio.jpg |
| 4 | `assets/img_04.jpg` | 1280×1907 | `CC BY 4.0` | Femivaco | Yoga mat and water bottle in a living room | https://commons.wikimedia.org/wiki/File:Yoga_mat_and_water_bottle_in_a_living_room.jpg |
| 5 | `assets/img_05.jpg` | 1280×720 | `CC BY 4.0` | Clubpilatesbrest | Studio club pilates brest kergaradec | https://commons.wikimedia.org/wiki/File:Studio_club_pilates_brest_kergaradec.jpg |
| 6 | `assets/img_06.jpg` | 1280×1707 | `CC BY-SA 4.0` | Lauramarni1 | Reformer apparatus pilates london | https://commons.wikimedia.org/wiki/File:Reformer_apparatus_pilates_london.jpg |
| 7 | `assets/img_07.jpg` | 1280×853 | `Public domain` | Travis Jones | LRMC Yoga Class (8727547) | https://commons.wikimedia.org/wiki/File:LRMC_Yoga_Class_(8727547).jpg |
| 8 | `assets/img_08.jpg` | 1280×853 | `Public domain` | Wikimedia Commons Contributor | USMC-120113-M-IY869-004 | https://commons.wikimedia.org/wiki/File:USMC-120113-M-IY869-004.jpg |
