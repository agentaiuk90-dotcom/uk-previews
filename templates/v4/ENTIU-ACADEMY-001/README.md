# ENTIU-ACADEMY-001 — Clarendon Language Institute (Sample) (ENTIU 4.0)

**Template ID:** `ENTIU-ACADEMY-001`  
**Version:** `4.0.0`  
**Industry:** Modern Language School & Exam Academy  
**Creative Direction:** Academic Parchment (`#FDFBF7`), Oxford Crimson (`#8B1E2B`) & Ink (`#1A1816`)  
**Typography:** `Newsreader` (headings) + `Inter` (body) via Google Fonts

> **Demo Disclosure:** `Clarendon Language Institute (Sample)`, illustrative tuition schedules, cohort calendars, and reserved contact details (`+44 20 7946 0419 / registrar@clarendon-demo.example`) are sample placeholders only. Replace all demo content before production deployment.

---

## 1. Overview & Included Pages (6 Business Pages)

1. `index.html` — Institute flagship overview, 3 curricular schools, filterable CEFR intake schedule, immersion preview & prospectus form
2. `languages.html` — Department filter toolbar & CEFR A1–C2 seminar syllabus cards
3. `exam-prep.html` — IELTS, Cambridge, DELF & Goethe exam clinic checklist & 5-stage preparation cadence
4. `faculty.html` — Academic board profiles & weekly tutorial office hours
5. `immersion.html` — Filterable residential & weekend immersion schedule
6. `enrol.html` — Validated multi-field admissions & placement application form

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

- **Palette & CSS Tokens:** Adjust the `:root` variables (`--acad1-bg`, `--acad1-surf`, `--acad1-surf2`, `--acad1-ink`, `--acad1-muted`, `--acad1-accent`, `--acad1-border`) inside each page's `<style>` block. All foreground/background pairs are tuned for WCAG 2.2 AA contrast.
- **Typography:** Update the Google Fonts `<link>` in `<head>` and the display/body `font-family` rules.
- **Copy & Contacts:** Replace `Clarendon Language Institute (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and insert your institution's live phone number and email address.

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
| 1 | `assets/img_01.jpg` | 1280x960 | `CC0` | Garden Sprite | Ohio University Lecture Hall | https://commons.wikimedia.org/wiki/File:Ohio_University_Lecture_Hall.jpg |
| 2 | `assets/img_02.jpg` | 1280x1707 | `CC BY 4.0` | WWELNUR | Innopolis University Lecture Hall | https://commons.wikimedia.org/wiki/File:Innopolis_University_Lecture_Hall.jpg |
| 3 | `assets/img_03.jpg` | 1280x854 | `CC BY-SA 4.0` | Bhullargraphic | Trobe Reading Room State Library of Victoria interior | https://commons.wikimedia.org/wiki/File:Trobe_Reading_Room_State_Library_of_Victoria_interior.jpg |
| 4 | `assets/img_04.jpg` | 1280x1097 | `Public domain` | Unknown author Unknown author | Yellow Oval Room 1886 | https://commons.wikimedia.org/wiki/File:Yellow_Oval_Room_1886.jpg |
| 5 | `assets/img_05.jpg` | 1280x720 | `CC BY-SA 4.0` | Jonashtand | 202311 Studying space inside CUHK's main library | https://commons.wikimedia.org/wiki/File:202311_Studying_space_inside_CUHK%27s_main_library.jpg |
| 6 | `assets/img_06.jpg` | 1280x854 | `Public domain` | Carol M. Highsmith | LOC Main Reading Room Highsmith | https://commons.wikimedia.org/wiki/File:LOC_Main_Reading_Room_Highsmith.jpg |
| 7 | `assets/img_07.jpg` | 1280x720 | `CC BY-SA 4.0` | Afrank4436 | Academic City University library bookshelf aisle interior | https://commons.wikimedia.org/wiki/File:Academic_City_University_library_bookshelf_aisle_interior.jpg |
| 8 | `assets/img_08.jpg` | 1280x960 | `CC0` | Mshuang2 | Library bookshelf | https://commons.wikimedia.org/wiki/File:Library_bookshelf.jpg |
