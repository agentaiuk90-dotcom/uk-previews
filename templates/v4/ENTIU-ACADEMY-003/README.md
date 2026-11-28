# ENTIU-ACADEMY-003 — LinguaBridge Studio (Sample) (ENTIU 4.0)

**Template ID:** `ENTIU-ACADEMY-003`  
**Version:** `4.0.0`  
**Industry:** Conversational Fluency & Business Language Academy  
**Creative Direction:** Studio Alabaster (`#F6F9F8`), Emerald Teal (`#0F766E`) & Charcoal (`#111C18`)  
**Typography:** `Lexend` (headings) + `Nunito Sans` (body) via Google Fonts

> **Demo Disclosure:** `LinguaBridge Studio (Sample)`, illustrative tuition schedules, cohort calendars, and reserved contact details (`+44 131 496 0422 / hello@linguabridge-demo.example`) are sample placeholders only. Replace all demo content before production deployment.

---

## 1. Overview & Included Pages (6 Business Pages)

1. `index.html` — Studio hero with quick placement form, 3 sprint tracks, lab pedagogy aside & filterable weekly sprint calendar
2. `bootcamps.html` — Filterable 6-week engineering & commercial fluency sprints
3. `corporate-training.html` — Team rollout framework & enterprise glossary options
4. `methodology.html` — 6-pillar studio pedagogy & acoustic tooling matrix
5. `calendar.html` — Filterable intake cohorts & open lab hours
6. `placement-test.html` — Multi-field placement diagnostic booking form & rubric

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

- **Palette & CSS Tokens:** Adjust the `:root` variables (`--acad3-bg`, `--acad3-surf`, `--acad3-surf2`, `--acad3-ink`, `--acad3-muted`, `--acad3-accent`, `--acad3-border`) inside each page's `<style>` block. All foreground/background pairs are tuned for WCAG 2.2 AA contrast.
- **Typography:** Update the Google Fonts `<link>` in `<head>` and the display/body `font-family` rules.
- **Copy & Contacts:** Replace `LinguaBridge Studio (Sample)`, remove the top ENTIU 4.0 Reference Demo notice bar, and insert your institution's live phone number and email address.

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
| 1 | `assets/img_01.jpg` | 1280x964 | `CC0` | UndueMarmot | De La Salle University – Dasmariñas (DLSU–D) Information and Communications Technology Center (ICTC) laboratory room 203 (ICT203) — normal view | https://commons.wikimedia.org/wiki/File:De_La_Salle_University_%E2%80%93_Dasmari%C3%B1as_(DLSU%E2%80%93D)_Information_and_Communications_Technology_Center_(ICTC)_laboratory_room_203_(ICT203)_%E2%80%94_normal_view.jpg |
| 2 | `assets/img_02.jpg` | 1280x1707 | `CC BY-SA 4.0` | Khanahmedsam | Chemical Engineering Computer Lab, Chemical Engineering Department, Aligarh Muslim University | https://commons.wikimedia.org/wiki/File:Chemical_Engineering_Computer_Lab,_Chemical_Engineering_Department,_Aligarh_Muslim_University.jpg |
| 3 | `assets/img_03.jpg` | 1280x851 | `CC BY-SA 4.0` | Moheen Reeyad | Dean's building, Department of Computer Science and Engineering, University of Chittagong (02) | https://commons.wikimedia.org/wiki/File:Dean%27s_building,_Department_of_Computer_Science_and_Engineering,_University_of_Chittagong_(02).jpg |
| 4 | `assets/img_04.jpg` | 1280x960 | `CC BY-SA 4.0` | Jpbowen | Wolfson Building, Department of Computer Science, University of Oxford - DSC02802 | https://commons.wikimedia.org/wiki/File:Wolfson_Building,_Department_of_Computer_Science,_University_of_Oxford_-_DSC02802.jpg |
| 5 | `assets/img_05.jpg` | 1280x950 | `CC0` | Pastelitodepapa | BYU Engineering Computer Lab | https://commons.wikimedia.org/wiki/File:BYU_Engineering_Computer_Lab.JPG |
| 6 | `assets/img_06.jpg` | 1280x1707 | `CC BY-SA 4.0` | Hmartil | Keyboard in a college computer lab | https://commons.wikimedia.org/wiki/File:Keyboard_in_a_college_computer_lab.jpg |
| 7 | `assets/img_07.jpg` | 841x557 | `CC BY-SA 4.0` | Anant 69 | Electronics Lab of SRMS Engineering College Lucknow | https://commons.wikimedia.org/wiki/File:Electronics_Lab_of_SRMS_Engineering_College_Lucknow.jpg |
| 8 | `assets/img_08.jpg` | 1280x960 | `CC BY-SA 4.0` | Smuconlaw | Seminar Room, School of Law, Singapore Management University - 20170106 | https://commons.wikimedia.org/wiki/File:Seminar_Room,_School_of_Law,_Singapore_Management_University_-_20170106.jpg |
