# ENTIU-CLINIC-002 — Alignia Smile Studio (Sample)

## 1. Overview
**ENTIU-CLINIC-002** is a 6-page static HTML5 + Tailwind CSS business template crafted for **Alignia Smile Studio (Sample)**, an illustrative **Orthodontics & Smile Studio** concept featuring a Pearl (`#F7FAFC`), Deep Teal (`#0F766E`), and Coral (`#F97316`) visual system paired with `Lexend` and `Nunito` typography.

Included pages:
- `index.html` — Studio Home, 3-Stage Aligner Timeline, Insurance & 0% EMI Summary, Specialist Note, and Quick Smile Assessment Form
- `aligners.html` — Clear Aligners & Braces Pathways with Interactive Case Filtering
- `diagnostics.html` — 3D Digital Scans & Imaging with Accessible FAQ Accordion
- `specialists.html` — Orthodontists & Care Team Profiles and Clinical Governance Table
- `pricing.html` — Transparent Fee Schedule and Interactive 0% EMI Payment Calculator
- `assessment.html` — Full Smile Assessment Booking Form & Studio Location Details

## 2. Installation & Deployment
1. Extract the template package while keeping `assets/` in the same directory as the six `.html` files.
2. Preview locally over HTTP (recommended so all relative assets resolve cleanly):
   ```bash
   python -m http.server 8080
   ```
   Then open `http://localhost:8080/index.html`.
3. Deploy as-is to **Cloudflare Pages**, **Netlify**, **Vercel**, **GitHub Pages**, or any static web host—no build step or Node.js bundler required.

## 3. Customization Guide
- **Palette & CSS Tokens:** Update the `:root` variables inside the `<style>` block (`--clinic-pearl: #F7FAFC`, `--clinic-ink: #0F172A`, `--clinic-teal: #0F766E`, `--clinic-accent: #0D9488`, `--clinic-coral: #F97316`) while preserving WCAG 2.2 AA text contrast (`#FFFFFF` on `#0F766E`; `#0F172A` on `#F97316`).
- **Typography:** Replace the Google Fonts `<link>` in `<head>` and `.f-head` / `.f-body` definitions if switching away from `Lexend` + `Nunito`.
- **Demo Content & SEO:** Replace all `(Sample)` brand references, illustrative clinician profiles, and the reserved demo phone `+44 20 7946 0000` (`hello@alignia-smile.example`) with your real clinic details. Remove `<meta name="robots" content="noindex, nofollow" />` and the top demo banner before going live in production.

## 4. Form Setup & Interactive Features
- Both `index.html` and `assessment.html` use native HTML5 form validation (`required`, `type="email"`) with client-side demo confirmation handlers (`checkValidity()`).
- To receive real patient inquiries in production, connect `<form action="YOUR_ENDPOINT" method="POST">` to **Formspree**, **Formsubmit**, **Netlify Forms** (`data-netlify="true"`), or your clinic's HIPAA/GDPR-compliant booking API.
- Interactive client-side modules (`aligners.html` case filter, `diagnostics.html` FAQ accordion, `pricing.html` 0% EMI calculator, `index.html` 3-stage aligner timeline) run locally with zero external dependencies.

## 5. Commercial License & Image Attribution
This template code is licensed for commercial and client deployment under the ENTIU 4.0 template license. All 8 local photography assets in `assets/` are sourced from Wikimedia Commons under commercial-friendly open licenses (`CC0`, `Public domain`, `CC BY 4.0`, and `CC BY-SA 4.0`). Retain attribution notices for `CC BY 4.0` and `CC BY-SA 4.0` images in your published credits or documentation.

| Slot | File | Title | Author | License | Source URL |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | Dentist (Unsplash) | Daniel Frank fr3nks | `CC0` | https://commons.wikimedia.org/wiki/File:Dentist_(Unsplash).jpg |
| 2 | `assets/img_02.jpg` | Dental Clinic Workstation | Rakoon | `CC0` | https://commons.wikimedia.org/wiki/File:20180101-123256-dental-clinic-ramat-gan-israel-2018.jpg |
| 3 | `assets/img_03.jpg` | Dental Examination | stepper123 | `Public domain` | https://commons.wikimedia.org/wiki/File:Zahnarztbesuch.jpg |
| 4 | `assets/img_04.jpg` | Dental Chair Suite | Harrison Keely | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:A_dental_chair_in_a_dentist_clinic_in_North_Carolina,_United_States.jpg |
| 5 | `assets/img_05.jpg` | Dental X-Rays | Vyacheslav Argenberg | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:Teeth,_Dentistry,_Endodontology,_Teeth_dental_X-rays,_Rostov-on-Don,_Russia.jpg |
| 6 | `assets/img_06.jpg` | Portable Dental X-Ray Unit | Infrogmation | `CC BY-SA 4.0` | https://commons.wikimedia.org/wiki/File:In_a_dental_clinic,_New_Orleans,_2_April_2026_-_1.jpg |
| 7 | `assets/img_07.jpg` | Dental Clinic Exterior | Dmitry Ivanov . | `CC BY-SA 4.0` | https://commons.wikimedia.org/wiki/File:Korolyov_Dental_Clinic.jpg |
| 8 | `assets/img_08.jpg` | Clinic Architectural Facade | Tom Ackroyd | `CC BY-SA 4.0` | https://commons.wikimedia.org/wiki/File:Children%27s_Dental_Clinic_2.jpg |
