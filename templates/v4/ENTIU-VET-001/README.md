# ENTIU-VET-001 — Cloverfield Veterinary Practice (Sample) (ENTIU 4.0)

## 1. Overview & Creative Direction
**Cloverfield Veterinary Practice (Sample)** is a 6-page static HTML5 veterinary clinic template built for veterinary clinics & companion animal care.

- **Template ID:** `ENTIU-VET-001`
- **Creative Direction:** Warm Meadow Sage, Linen & Slate (`#F5F8F5` background, `#236B43` accent, `#16261C` primary ink)
- **Typography:** 'Merriweather', Georgia, serif (headings) + 'Nunito Sans', system-ui, sans-serif (body) via Google Fonts
- **Included Pages (6):**
  1. `index.html` — Practice
  2. `clinical-services.html` — Services
  3. `preventive-care.html` — Preventive
  4. `our-vets.html` — Our Vets
  5. `pet-plans.html` — Pet Plans
  6. `register-pet.html` — Register Pet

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
- **Brand Copy & Contacts:** Replace `Cloverfield Veterinary Practice (Sample)`, remove the top ENTIU 4.0 Reference Demo bar, and replace the reserved fictional contact details (`+44 20 7946 0711`, `reception@cloverfieldvet-sample.example`, `24 Meadowbrook Road, Guildford`).
- **SEO Indexing:** Change `<meta name="robots" content="noindex, nofollow" />` to `index, follow` when launching live.

## 4. Forms & Interactive Setup
- Both `index.html` and `register-pet.html` include HTML5-validated `<form>` workflows (`checkValidity()`, `<input type="email" required>`, and `aria-live="polite"` feedback without page reload).
- To connect real email or clinic-desk delivery, configure `action="https://formsubmit.co/your-clinic-email"` or `https://formspree.io/f/your-id` with `method="POST"` or submit via `fetch()` to your backend endpoint.

## 5. Commercial License & Wikimedia Commons Image Attributions
All 8 local photographs in `assets/` were harvested from Wikimedia Commons under verified commercial-compatible licenses (`CC0`, `Public domain`, `CC BY`, `CC BY-SA`):

| File | Title | Author | License | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| `assets/img_01.jpg` | Close-up of a veterinarian examining a maltese dog with a stethoscope. (51687314898) | Nenad Stojkovic | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Close-up_of_a_veterinarian_examining_a_maltese_dog_with_a_stethoscope._(51687314898).jpg |
| `assets/img_02.jpg` | Dog portrait with a veterinarian in blue uniform holding a stethoscope - 51647083727 | Nenad Stojkovic | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Dog_portrait_with_a_veterinarian_in_blue_uniform_holding_a_stethoscope_-_51647083727.jpg |
| `assets/img_03.jpg` | Big dog gets a veterinary exam at Guantanamo -b | Maddelin Angebrand | Public domain | https://commons.wikimedia.org/wiki/File:Big_dog_gets_a_veterinary_exam_at_Guantanamo_-b.jpg |
| `assets/img_04.jpg` | Big dog gets a veterinary exam at Guantanamo -c | Maddelin Angebrand | Public domain | https://commons.wikimedia.org/wiki/File:Big_dog_gets_a_veterinary_exam_at_Guantanamo_-c.jpg |
| `assets/img_05.jpg` | Military Working Dogs Physical Examination (5296476) | U.S. Army photo by Pierre Courtejoie | Public domain | https://commons.wikimedia.org/wiki/File:Military_Working_Dogs_Physical_Examination_(5296476).jpg |
| `assets/img_06.jpg` | US Navy 110401-N-AT101-019 Staff Sgt. Jamie Jackson, left, draws blood from Master-at-Arms 2nd Class Olga Olivo's dog, Gino, while Army Pvt. Kersti | Maddelin Angebrand | Public domain | https://commons.wikimedia.org/wiki/File:US_Navy_110401-N-AT101-019_Staff_Sgt._Jamie_Jackson,_left,_draws_blood_from_Master-at-Arms_2nd_Class_Olga_Olivo's_dog,_Gino,_while_Army_Pvt._Kersti.jpg |
| `assets/img_07.jpg` | More than the average veterinarian- U S Army vets ensure safety and security (8943587) | U.S. Air Force photo by Senior Airman Julian Atkins | Public domain | https://commons.wikimedia.org/wiki/File:More_than_the_average_veterinarian-_U_S_Army_vets_ensure_safety_and_security_(8943587).jpg |
| `assets/img_08.jpg` | 2014 Dog relaxing on a hot summer day | Kreuzschnabel | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:2014_Dog_relaxing_on_a_hot_summer_day.jpg |
