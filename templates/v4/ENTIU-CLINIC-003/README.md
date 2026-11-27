# ENTIU-CLINIC-003 — Aureole MedSpa & Derm (Sample)

## 1. Overview
**ENTIU-CLINIC-003** is a 6-page editorial static HTML5 + Tailwind CSS template designed for **Aureole MedSpa & Derm (Sample)**, an illustrative **Aesthetic Dermatology & Longevity** maison featuring an Alabaster (`#FBF8F6`), Champagne Gold (`#C5A059`), and Espresso (`#2C221E`) palette paired with `Marcellus` and `Jost` typography.

Included pages:
- `index.html` — Maison Home, 4-Protocol Signature Menu, Medical Governance Aside, Interactive Pre-Consultation Prep Checklist, and Private Booking Form
- `protocols.html` — Dermatology & Laser Protocols with Category Filter, Accessible Clinical Dossier Modal, and Downtime Reference Table
- `sanctuary.html` — Private Suites & Sanctuary Architecture
- `physicians.html` — Board-Certified Physicians & Clinical Audit Standards
- `preparations.html` — Pre-Care & Apothecary Tabbed Guide and Active Ingredient Pause Schedule
- `concierge.html` — Discreet Private Concierge Booking Form & Visit Standards

## 2. Installation & Deployment
1. Extract the ZIP archive keeping `assets/` alongside all six `.html` files.
2. Run a local static HTTP server to preview all assets and interactive scripts:
   ```bash
   python -m http.server 8080
   ```
   Open `http://localhost:8080/index.html`.
3. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** without any build pipeline.

## 3. Customization Guide
- **Palette & CSS Tokens:** Edit the `:root` variables in `<style>` (`--maison-alabaster: #FBF8F6`, `--maison-blush: #F4ECE6`, `--maison-espresso: #2C221E`, `--maison-gold: #C5A059`, `--maison-gold-ink: #7A5B1C`). Maintain `#2C221E` text on `#C5A059` gold surfaces and `#7A5B1C` for small gold text on light backgrounds to preserve WCAG 2.2 AA contrast.
- **Typography:** Update the Google Fonts `<link>` (`Marcellus` + `Jost`) in `<head>` if replacing the display or body typefaces.
- **Demo Content & SEO:** Replace `(Sample)` brand notices, illustrative physician profiles, and the reserved demo line `+44 20 7946 0000` (`concierge@aureole-derm.example`). Remove `<meta name="robots" content="noindex, nofollow" />` and the top reference banner prior to production launch.

## 4. Form Setup & Interactive Features
- Forms in `index.html` and `concierge.html` implement native HTML5 validation (`required`, `type="email"`, `checkValidity()`) and client-side confirmation messages.
- Wire `<form action="YOUR_ENDPOINT" method="POST">` to **Formspree**, **Netlify Forms**, or an encrypted clinical intake webhook before accepting live patient inquiries.
- Interactive client-side components include the `index.html` consultation preparation checklist, `protocols.html` category filter and clinical dossier modal, and `preparations.html` accessible tabbed guide.

## 5. Commercial License & Image Attribution
Template HTML, CSS, and JavaScript are licensed for commercial deployment under the ENTIU 4.0 license. All 8 local assets in `assets/` originate from Wikimedia Commons under `CC0`, `CC BY 4.0`, or `CC BY-SA 4.0`. Retain attribution for `CC BY 4.0` and `CC BY-SA 4.0` assets (`#1`, `#3`, `#6`, `#7`, `#8`) in your site credits.

| Slot | File | Title | Author | License | Source URL |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | Dermatology Clinic Directors | Linhuaclinic | `CC BY-SA 4.0` | https://commons.wikimedia.org/wiki/File:%E6%9D%8E%E5%BF%97%E6%9D%B0%E9%99%A2%E9%95%B7_%E6%9D%8E%E6%B7%91%E8%8F%AF%E9%86%AB%E5%B8%AB_%E8%93%AE%E8%8F%AF%E7%9A%AE%E8%86%9A%E7%A7%91_%E8%93%AE%E5%BA%B7%E4%B8%AD%E9%86%AB%E8%A8%BA%E6%89%80_%E5%8F%B0%E4%B8%AD_%E5%8F%B0%E7%81%A3_(1).jpg |
| 2 | `assets/img_02.jpg` | Facial Massage | Hotel Costa Calero - Talaso & Spa | `CC0` | https://commons.wikimedia.org/wiki/File:MASAJE_FACIAL.jpg |
| 3 | `assets/img_03.jpg` | Spa Treatment Suite | Missvain | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:Little_River_Inn_-_November_2016_-_Sarah_Stierch_04.jpg |
| 4 | `assets/img_04.jpg` | Facial Skin Care Prep | Keyfwellness | `CC0` | https://commons.wikimedia.org/wiki/File:SPA_SKIN_CARE.jpg |
| 5 | `assets/img_05.jpg` | Aesthetic Clinic Evening Signage | BasilRussoTO | `CC0` | https://commons.wikimedia.org/wiki/File:Bar_Beauty_Medical_exterior_signage_at_night_-_Toronto.jpg |
| 6 | `assets/img_06.jpg` | Blemish Clinic (Exterior Facade) | Blemish Clinic | `CC BY-SA 4.0` | https://commons.wikimedia.org/wiki/File:Blemish_Clinic.jpg |
| 7 | `assets/img_07.jpg` | Facial Treatment Under Ring Lamp | Alvinategyeka | `CC BY-SA 4.0` | https://commons.wikimedia.org/wiki/File:Emotions_spa_Face_massage.jpg |
| 8 | `assets/img_08.jpg` | Volcanic Ash Facial Formulation | Sarah Stierch | `CC BY 4.0` | https://commons.wikimedia.org/wiki/File:Indian_Springs_Resort_and_Spa_-_Stierch_18.jpg |
