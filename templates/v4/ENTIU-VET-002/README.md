# ENTIU-VET-002 — Pawsitive Motion Rehab & Diagnostics (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Pawsitive Motion Rehab & Diagnostics (Sample)** is a 6-page static HTML5 veterinary clinic template built for veterinary rehabilitation & diagnostic imaging.

- **Template ID:** `ENTIU-VET-002`
- **Creative Direction:** Clean Nordic Sky, Soft Slate & Cobalt (`#F7F9FC` background, `#0E6BA8` accent, `#13233A` primary ink)
- **Typography:** 'Outfit', system-ui, sans-serif (headings) + 'Open Sans', system-ui, sans-serif (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Center
  2. `hydrotherapy.html` — Hydrotherapy
  3. `imaging-lab.html` — Imaging Lab
  4. `mobility-programs.html` — Mobility
  5. `patient-stories.html` — Patients
  6. `referral-form.html` — Referrals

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
- **Brand Copy & Contacts:** Replace `Pawsitive Motion Rehab & Diagnostics (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, and replace the reserved fictional contact details (`+1 555-0172`, `referrals@pawsitivemotion-sample.example`, `412 Oakridge Blvd, Portland, OR`).
- **SEO Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` when launching live.

## 4. Forms & Interactive Setup
- Both `index.html` and `referral-form.html` include HTML5-validated `<form>` workflows (`checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback without page reload).
- To connect real email or clinic-desk delivery, configure `action="https://formsubmit.co/your-clinic-email"` or `https://formspree.io/f/your-id` with `method="POST"` or submit via `fetch()` to your backend endpoint.

## 5. Commercial License & Wikimedia Commons Image Attributions
All 8 local photographs in `assets/` were harvested from Wikimedia Commons under verified commercial-compatible licenses (`CC0`, `Public domain`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | KAF surgeons cure contract working dog 120312-A-ZZ999-006 | From left to right | Public domain | https://commons.wikimedia.org/wiki/File:KAF_surgeons_cure_contract_working_dog_120312-A-ZZ999-006.jpg |
| `assets/img_02.jpg` | Heartbeat and Healing (8318266) | U.S. Army photo by Sgt. Maria Tsukino | Public domain | https://commons.wikimedia.org/wiki/File:Heartbeat_and_Healing_(8318266).jpg |
| `assets/img_03.jpg` | Two veterinarians from Public Health Command Europe conducting an ultrasound exam (8772603) | U.S. Army PHCE by Michelle Thum | Public domain | https://commons.wikimedia.org/wiki/File:Two_veterinarians_from_Public_Health_Command_Europe_conducting_an_ultrasound_exam_(8772603).jpg |
| `assets/img_04.jpg` | Ultrasonido Piometra  | Dakiny | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Ultrasonido_Piometra_.jpg |
| `assets/img_05.jpg` | Kentucky Celebration Harrodsburg-APHIS-15-16 September 2023 (20230916-CDP-APHIS-0015) | USDAgov | Public domain | https://commons.wikimedia.org/wiki/File:Kentucky_Celebration_Harrodsburg-APHIS-15-16_September_2023_(20230916-CDP-APHIS-0015).jpg |
| `assets/img_06.jpg` | Cat gets checkup at Guantanamo -a | Elisha Dawkins | Public domain | https://commons.wikimedia.org/wiki/File:Cat_gets_checkup_at_Guantanamo_-a.jpg |
| `assets/img_07.jpg` | Veterinary Surgeon | Andrew Dunn | CC BY-SA 2.0 | https://commons.wikimedia.org/wiki/File:Veterinary_Surgeon.jpg |
| `assets/img_08.jpg` | Team U S Invictus Games - Holli (8012204) | Cpl. Oneg Plisner | Public domain | https://commons.wikimedia.org/wiki/File:Team_U_S_Invictus_Games_-_Holli_(8012204).jpg |
