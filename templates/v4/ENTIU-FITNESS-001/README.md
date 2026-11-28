# ENTIU-FITNESS-001 — Ironbark Strength Club (Sample)

**Template ID:** `ENTIU-FITNESS-001`  
**Version:** `4.0.0`  
**Industry:** Strength Training & Barbell Fitness Gym  
**Creative Direction:** Chalk Charcoal (`#141518`), Volt Amber (`#F59E0B`), Obsidian Steel (`#1E2025` / `#282B32`)  
**Typography:** `Bebas Neue` (Display) + `DM Sans` (Body) + `Space Mono` (Data & Metrics)

> **Demo Notice:** `Ironbark Strength Club (Sample)`, sample GBP rates, coaching roster, and `+44 20 7946 0322` / `floor@ironbark-demo.example` are illustrative placeholders only.

---

## 1. Overview & Included Pages (6)

1. `index.html` — Hero showcase, 4 core barbell tracks, interactive 1RM & training split calculator, filterable timetable table, and day-pass form
2. `programs.html` — Filterable barbell, hypertrophy, and powerlifting peaking blocks
3. `coaches.html` — Coaching standards, credentials aside, and 5-pillar platform methodology
4. `facility.html` — 6-tile equipment mosaic and rack/platform inventory table
5. `timetable.html` — Day-filtered weekly lift schedule and floor FAQ
6. `membership.html` — Full day-pass & membership application form, checklist, and tier comparison table

---

## 2. Installation & Deployment

1. Preview locally with any static file server:
   ```bash
   python -m http.server 8000
   ```
2. Deploy directly to Cloudflare Pages, Netlify, Vercel, or any static web host. Keep `assets/img_01.jpg`..`img_08.jpg` alongside the `.html` files.
3. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` before publishing live.

---

## 3. Customization Guide

- **Palette:** Edit CSS custom properties inside `:root` (`--bg`, `--surf`, `--surf2`, `--ink`, `--muted`, `--accent`, `--accent-ink`, `--foot`). All color pairs exceed WCAG 2.2 AA (`>= 4.5:1`).
- **Fonts:** Replace the Google Fonts `<link>` in `<head>` and `--f-disp` / `--f-body` / `--f-mono` variables.
- **Copy & Contacts:** Replace `(Sample)` branding, Sheffield address, `+44 20 7946 0322`, and `floor@ironbark-demo.example`.

---

## 4. Forms & Interactive UI Setup

- Forms on `index.html` and `membership.html` use HTML5 constraint validation (`required`, `type="email"`, `pattern=".*\S.*"`) with `aria-live="polite"` status feedback.
- Connect a live form backend (FormSubmit, Formspree, or custom worker webhook) by setting `action` / `method="POST"` or `fetch()` in the submit listener.
- The 1RM calculator and schedule filter buttons run in zero-dependency vanilla JavaScript.

---

## 5. Commercial License & Image Attributions

Template HTML/CSS/JS is licensed under the ENTIU 4.0 Commercial Template License. Bundled photography originates from Wikimedia Commons under commercial-compatible licenses:

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280×960 | `CC BY-SA 4.0` | Cenboumbe | Dan jones | https://commons.wikimedia.org/wiki/File:Dan_jones.jpg |
| 2 | `assets/img_02.jpg` | 1280×900 | `Public domain` | NASA | William Shepherd exercises | https://commons.wikimedia.org/wiki/File:William_Shepherd_exercises.jpg |
| 3 | `assets/img_03.jpg` | 1280×853 | `Public domain` | U.S. Air Force photo by Airman 1st Class Paden Henry | Two Miles Ahead of the Curve- 86 MXSO Airman embraces new fitness standards (9782534) | https://commons.wikimedia.org/wiki/File:Two_Miles_Ahead_of_the_Curve-_86_MXSO_Airman_embraces_new_fitness_standards_(9782534).jpg |
| 4 | `assets/img_04.jpg` | 1280×853 | `Public domain` | Lance Cpl. Jason Jimenez | Marines' voices echo, prompt new gym hours 150927-M-AI083-067 | https://commons.wikimedia.org/wiki/File:Marines%27_voices_echo,_prompt_new_gym_hours_150927-M-AI083-067.jpg |
| 5 | `assets/img_05.jpg` | 1280×853 | `Public domain` | U.S. Air Force photo by Senior Airman Haiden Morris | 2025 Skelton Gym Powerlifting Competition (9326219) | https://commons.wikimedia.org/wiki/File:2025_Skelton_Gym_Powerlifting_Competition_(9326219).jpg |
| 6 | `assets/img_06.jpg` | 1280×853 | `Public domain` | U.S. Air Force photo by Senior Airman Haiden Morris | 2025 Skelton Gym Powerlifting Competition (9326221) | https://commons.wikimedia.org/wiki/File:2025_Skelton_Gym_Powerlifting_Competition_(9326221).jpg |
| 7 | `assets/img_07.jpg` | 1280×1656 | `Public domain` | U.S. Air Force photo by Airman 1st Class Jordan Gonzalez | Skelton Gym Powerlifting Competition 2023 (7739742) | https://commons.wikimedia.org/wiki/File:Skelton_Gym_Powerlifting_Competition_2023_(7739742).jpg |
| 8 | `assets/img_08.jpg` | 1280×853 | `Public domain` | U.S. Air Force photo by Senior Airman Haiden Morris | 2025 Skelton Gym Powerlifting Competition (9326222) | https://commons.wikimedia.org/wiki/File:2025_Skelton_Gym_Powerlifting_Competition_(9326222).jpg |
