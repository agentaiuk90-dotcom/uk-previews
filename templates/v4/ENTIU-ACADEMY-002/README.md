# ENTIU-ACADEMY-002 — Aethelgard Executive Academy (Sample) (ENTIU 4.0)

**Template ID:** `ENTIU-ACADEMY-002`  
**Version:** `4.0.0`  
**Industry:** Corporate Leadership & Executive Training Academy  
**Creative Direction:** Deep Prussian Blue (`#0C1A2E`), Warm Gold (`#E5B95C`) & Ivory (`#F4F6F9`)  
**Typography:** `Libre Baskerville` (headings) + `Plus Jakarta Sans` (body) via Google Fonts

> **Demo Disclosure:** `Aethelgard Executive Academy (Sample)`, illustrative tuition schedules, cohort calendars, and reserved contact details (`+1 555-0168 / admissions@aethelgard-demo.example`) are sample placeholders only. Replace all demo content before production deployment.

---

## 1. Overview & Included Pages (6 Business Pages)

1. `index.html` — Executive academy flagship, filterable 4-track conservatory grid, syllabus matrix & dossier form
2. `tracks.html` — Filterable executive tracks & corporate sponsorship guide
3. `workshops.html` — Acoustic recording lab & 5-step studio cadence
4. `mentors.html` — Visiting conservatory masters & masterclass calendar
5. `outcomes.html` — Filterable capstone rubric & governance outcomes
6. `admissions.html` — Full validated executive nomination form & admissions FAQ

---

## 2. Installation & Deployment

1. Preview locally with any static HTTP server from this directory:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** without a build step. Keep `assets/` alongside the `.html` files so `assets/img_01.jpg`..`img_08.jpg` resolve cleanly.
3. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to public launch.

---

## 3. Customization Guide

- **Palette & CSS Tokens:** Adjust the `:root` variables (`--acad2-bg`, `--acad2-surf`, `--acad2-surf2`, `--acad2-ink`, `--acad2-muted`, `--acad2-accent`, `--acad2-border`) inside each page's `<style>` block. All foreground/background pairs are tuned for WCAG 2.2 AA contrast.
- **Typography:** Update the Google Fonts `<link>` in `<head>` and the display/body `font-family` rules.
- **Copy & Contacts:** Replace `Aethelgard Executive Academy (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and insert your institution's live phone number and email address.

---

## 4. Forms & Interactive UI Setup

- Inquiry, prospectus, and placement `<form>` elements use native HTML5 constraint validation (`required`, `pattern=".*\S.*"`, `type="email"`) with `aria-live="polite"` status feedback and zero page reload in demo mode.
- To wire live submissions, add `action="https://formsubmit.co/your-email@example.com"` and `method="POST"` or post JSON via `fetch()` to your admissions CRM / Formspree endpoint.
- Track/cohort filters and mobile drawer navigation run in vanilla JavaScript with zero external dependencies.

---

## 5. Commercial License & Image Attributions

Template code and layouts are licensed under the ENTIU 4.0 Template License. Bundled local photography originates from Wikimedia Commons under commercial-compatible licenses (`CC0`, `Public domain`, `CC BY 4.0`, `CC BY-SA 4.0`):

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 1280x960 | `Public domain` | Daderot | Kulas Recital Hall, Oberlin Conservatory | https://commons.wikimedia.org/wiki/File:Kulas_Recital_Hall,_Oberlin_Conservatory.JPG |
| 2 | `assets/img_02.jpg` | 1280x1017 | `CC BY 4.0` | Mariusz Kubik | 2026.06.07 Lü Tianyao Tianyao Liu in Zelazowa Wola, Poland Photo Mariusz Kubik 07 | https://commons.wikimedia.org/wiki/File:2026.06.07_L%C3%BC_Tianyao_Tianyao_Liu_in_Zelazowa_Wola,_Poland_Photo_Mariusz_Kubik_07.JPG |
| 3 | `assets/img_03.jpg` | 1280x961 | `CC BY 4.0` | JAMBATI eu | Studio acoustic recording setup for hand-forged Nepalese singing bowls in Bratislava | https://commons.wikimedia.org/wiki/File:Studio_acoustic_recording_setup_for_hand-forged_Nepalese_singing_bowls_in_Bratislava.jpg |
| 4 | `assets/img_04.jpg` | 1280x853 | `CC BY-SA 4.0` | Xalo Mustafa | Diversity Sounds recording studio in Ratingen, Germany | https://commons.wikimedia.org/wiki/File:Diversity_Sounds_recording_studio_in_Ratingen,_Germany.jpg |
| 5 | `assets/img_05.jpg` | 1280x1051 | `Public domain` | Johann Christoph Erhard | Johann Christoph Erhard - The Painter Johann Adam Klein at the easel in his studio in the Palais Chotek in Vienna | https://commons.wikimedia.org/wiki/File:Johann_Christoph_Erhard_-_The_Painter_Johann_Adam_Klein_at_the_easel_in_his_studio_in_the_Palais_Chotek_in_Vienna_-_Google_Art_Project.jpg |
| 6 | `assets/img_06.jpg` | 1280x1016 | `Public domain` | Max Yavno | Archives of American Art - Yasuo Kuniyoshi in his studio - 2585 | https://commons.wikimedia.org/wiki/File:Archives_of_American_Art_-_Yasuo_Kuniyoshi_in_his_studio_-_2585.jpg |
| 7 | `assets/img_07.jpg` | 1280x853 | `CC BY-SA 4.0` | Roman Boldyrev | Polina-Osetinskaya-Baroque-Concert | https://commons.wikimedia.org/wiki/File:Polina-Osetinskaya-Baroque-Concert.jpg |
| 8 | `assets/img_08.jpg` | 1252x1669 | `Public domain` | Fw09puc | FERNANDO LATORRE (Barítono-Bajo) | https://commons.wikimedia.org/wiki/File:FERNANDO_LATORRE_(Bar%C3%ADtono-Bajo).jpg |
