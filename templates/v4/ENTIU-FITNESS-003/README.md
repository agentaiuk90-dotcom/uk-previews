# ENTIU-FITNESS-003 — Pulsewave Endurance Lab (Sample)

**Template ID:** `ENTIU-FITNESS-003`  
**Version:** `4.0.0`  
**Industry:** HIIT Conditioning & Endurance Fitness Lab  
**Creative Direction:** Pure Chalk White (`#FFFFFF`), Cobalt Electric (`#1D4ED8`), Deep Ink (`#0B1220`)  
**Typography:** `Sora` (Display) + `Manrope` (Body/UI)

> **Demo Notice:** `Pulsewave Endurance Lab (Sample)`, sample GBP packs, VO2 test protocols, and `+44 161 496 0335` / `lab@pulsewave-demo.example` are illustrative placeholders only.

---

## 1. Overview & Included Pages (6)

1. `index.html` — Lab hero with Heart-Rate Zone Estimator form, 5 conditioning modalities strip, interactive zone selector, and pack comparison table
2. `classes.html` — Filterable boxing and ergometer/spin conditioning classes
3. `vo2-testing.html` — 5-stage sub-max VO2 & lactate ramp protocol
4. `recovery.html` — 6-tile conditioning & recovery bay gallery and flush table
5. `packs.html` — Filterable session packs and rolling monthly plans plus FAQ
6. `trial-pass.html` — Full 7-day trial booking form, intake windows, and checklist

---

## 2. Installation & Deployment

1. Preview locally using any static server:
   ```bash
   python -m http.server 8000
   ```
2. Deploy directly to Cloudflare Pages, Netlify, Vercel, or GitHub Pages. Keep `assets/img_01.jpg`..`img_08.jpg` alongside all `.html` files.
3. Update `<meta name="robots" content="noindex, nofollow" />` to `index, follow` prior to launch.

---

## 3. Customization Guide

- **Palette:** Edit `:root` CSS variables (`--bg`, `--surf`, `--surf2`, `--ink`, `--muted`, `--accent`, `--foot`). All color combinations meet WCAG 2.2 AA contrast.
- **Typography:** Swap the Google Fonts `<link>` in `<head>` and `--f-disp` / `--f-body` definitions.
- **Contacts & Pricing:** Replace `(Sample)` labels, Manchester address, `+44 161 496 0335`, and `lab@pulsewave-demo.example`.

---

## 4. Forms & Interactive UI Setup

- Forms on `index.html` and `trial-pass.html` enforce HTML5 validation (`required`, `type="email"`, `pattern=".*\S.*"`) with `aria-live="polite"` feedback.
- Hook up FormSubmit, Formspree, or a custom backend webhook by adding `action`/`method="POST"` or `fetch()`.
- Zone tabs and pack/class filters run purely in vanilla JavaScript.

---

## 5. Commercial License & Image Attributions

Template HTML/CSS/JS is licensed under the ENTIU 4.0 Commercial Template License. Bundled photography originates from Wikimedia Commons under commercial-compatible licenses:

| Slot | File | Dimensions | License | Author | Title | Source URL |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 1 | `assets/img_01.jpg` | 832×1120 | `Public domain` | Larry Spitzer | Muhammad Ali training for Fight of the Century (1) | https://commons.wikimedia.org/wiki/File:Muhammad_Ali_training_for_Fight_of_the_Century_(1).jpg |
| 2 | `assets/img_02.jpg` | 1200×1800 | `Public domain` | Sgt. Daniel Schneider | USD-C Soldier doubles as boxing coach while serving in Iraq DVIDS284633 | https://commons.wikimedia.org/wiki/File:USD-C_Soldier_doubles_as_boxing_coach_while_serving_in_Iraq_DVIDS284633.jpg |
| 3 | `assets/img_03.jpg` | 1280×853 | `Public domain` | U.S. Air Force photo by Staff Sgt. Spencer Tobler | Gambatte! Yokota Airman extends warrior ethos to the ring (9410543) | https://commons.wikimedia.org/wiki/File:Gambatte!_Yokota_Airman_extends_warrior_ethos_to_the_ring_(9410543).jpg |
| 4 | `assets/img_04.jpg` | 1280×835 | `Public domain` | U.S. Department of Defense Current Photos | 2nd - TSgt Andy Kin, USAF (4) (14505267054) | https://commons.wikimedia.org/wiki/File:2nd_-_TSgt_Andy_Kin,_USAF_(4)_(14505267054).jpg |
| 5 | `assets/img_05.jpg` | 1280×853 | `Public domain` | Wikimedia Commons Contributor | RowPerfect Indoor Rower | https://commons.wikimedia.org/wiki/File:RowPerfect_Indoor_Rower.JPG |
| 6 | `assets/img_06.jpg` | 1280×854 | `Public domain` | Wikimedia Commons Contributor | Concept 2 Indoor Rowers | https://commons.wikimedia.org/wiki/File:Concept_2_Indoor_Rowers.JPG |
| 7 | `assets/img_07.jpg` | 1080×720 | `CC BY-SA 4.0` | Holger2130 | Cyberith VidMill Video Production Treadmill used for Volumetric Capture | https://commons.wikimedia.org/wiki/File:Cyberith_VidMill_Video_Production_Treadmill_used_for_Volumetric_Capture.jpg |
| 8 | `assets/img_08.jpg` | 1280×1029 | `CC BY-SA 4.0` | CNEcija12345 | Red Exercise bike2 | https://commons.wikimedia.org/wiki/File:Red_Exercise_bike2.jpg |
