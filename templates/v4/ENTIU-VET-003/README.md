# ENTIU-VET-003 — Beacon 24/7 Animal Hospital (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Beacon 24/7 Animal Hospital (Sample)** is a 6-page static HTML5 veterinary clinic template built for 24/7 emergency veterinary hospital & critical care.

- **Template ID:** `ENTIU-VET-003`
- **Creative Direction:** High-Contrast Triage Teal, Crisp White & Crimson (`#FFFFFF` background, `#0B6B74` accent, `#0D2329` primary ink)
- **Typography:** 'Lexend', system-ui, sans-serif (headings) + 'Roboto', system-ui, sans-serif (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Hospital
  2. `emergency-triage.html` — Triage
  3. `exotic-medicine.html` — Exotics
  4. `icu-surgery.html` — ICU & Surgery
  5. `visiting-hours.html` — Visiting
  6. `triage-intake.html` — Pre-Arrival

## 2. Quick Start & Deployment
1. Preview locally using any static HTTP server from this template folder:
   ```bash
   python -m http.server 8000
   ```
   Open `http://127.0.0.1:8000/index.html`.
2. Deploy directly to **Cloudflare Pages**, **Netlify**, **Vercel**, or **GitHub Pages** with no build pipeline. Keep the `assets/` folder alongside all `.html` files so `assets/img_01.jpg`..`img_08.jpg` load properly.

## 3. Customization Guide
- **Colors & Palette:** Edit the `:root` CSS variables (`--vet-bg`, `--vet-surface`, `--vet-alt`, `--vet-border`, `--vet-text`, `--vet-muted`, `--vet-accent`) and Tailwind colour tokens across the 6 `.html` files.
- **Fonts:** Update the Google Fonts `<link>` in `<head>` and `--vet` font-family rules.
- **Brand Copy & Contacts:** Replace `Beacon 24/7 Animal Hospital (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, and replace the reserved fictional contact details (`+44 20 7946 0733`, `triage@beaconvet-sample.example`, `109 Station Approach, Reading`).
- **SEO Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` when launching live.

## 4. Forms & Interactive Setup
- Both `index.html` and `triage-intake.html` include HTML5-validated `<form>` workflows (`checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback without page reload).
- To connect real email or clinic-desk delivery, configure `action="https://formsubmit.co/your-clinic-email"` or `https://formspree.io/f/your-id` with `method="POST"` or submit via `fetch()` to your backend endpoint.

## 5. Commercial License & Wikimedia Commons Image Attributions
All 8 local photographs in `assets/` were harvested from Wikimedia Commons under verified commercial-compatible licenses (`CC0`, `Public domain`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | University of Glasgow School of Veterinary Medicine, Small Animal Hospital 01 | Vojtěch Dostál | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:University_of_Glasgow_School_of_Veterinary_Medicine,_Small_Animal_Hospital_01.jpg |
| `assets/img_02.jpg` | Greenfield August 2024 21 (Midwest Veterinary Specialists and Frontier Veterinary Urgent Care) | Michael Barera | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Greenfield_August_2024_21_(Midwest_Veterinary_Specialists_and_Frontier_Veterinary_Urgent_Care).jpg |
| `assets/img_03.jpg` | Surgical Excellence (8318274) | U.S. Army photo by Sgt. Maria Tsukino | Public domain | https://commons.wikimedia.org/wiki/File:Surgical_Excellence_(8318274).jpg |
| `assets/img_04.jpg` | Procedure room at a veterinary clinic in Newark, New Jersey | Veterinarian Pet Alliance | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Procedure_room_at_a_veterinary_clinic_in_Newark,_New_Jersey.jpg |
| `assets/img_05.jpg` | Marina Animal Hospital, Toronto 2026 | Chicken4War | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Marina_Animal_Hospital,_Toronto_2026.jpg |
| `assets/img_06.jpg` | Doggie doctor, Cherry Point veterinary clinic provides animal care services DVIDS334180 | Cpl. Samuel A. Nasso | Public domain | https://commons.wikimedia.org/wiki/File:Doggie_doctor,_Cherry_Point_veterinary_clinic_provides_animal_care_services_DVIDS334180.jpg |
| `assets/img_07.jpg` | Veterinary Surgery (8318275) | U.S. Army photo by Sgt. Maria Tsukino | Public domain | https://commons.wikimedia.org/wiki/File:Veterinary_Surgery_(8318275).jpg |
| `assets/img_08.jpg` | Veterinary Clinic GPS DVIDS282251 | Petty Officer 3rd Class Joshua Nistas | Public domain | https://commons.wikimedia.org/wiki/File:Veterinary_Clinic_GPS_DVIDS282251.jpg |
