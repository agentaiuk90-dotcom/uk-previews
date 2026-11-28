# ENTIU GLOBAL 4.2 — 60-Template Quality & Integrity Audit Report

**Date:** 2026-11-28 | **Catalog Scope:** **60** V4 Templates × **6** Pages = **360** Real HTML Pages | **480** Verified Image Assets  
**Quality Gate Script:** `tools/entiu_quality_gate.py` | **Packaging Script:** `tools/package_v4_zips.py`

---

## 1. Verified Quantitative Audit Summary

| Quality Dimension | Verified Measurement | Target Standard | Audit Result |
| :--- | :---: | :---: | :---: |
| **Architecturally Distinct Templates** | **60 / 60** (`ENTIU-<INDUSTRY>-001..003`) | 60 Reference Collection | **PASS** |
| **Industries Covered** | **20** verticals (3 distinct creative concepts each) | 20 global SMB verticals | **PASS** |
| **Real Business HTML Pages** | **360** (`6` pages per template; `0` 404/utility padding) | `>= 6` real business pages | **PASS** |
| **Unique Image Assets (SHA-256)** | **480 / 480** unique (`0` cross-template duplicates) | 8 unique images / template | **PASS** |
| **Automated Quality Gate Score** | **60 / 60 APPROVED** at **100/100** (`0` JS errors, `0` mobile/desktop overflow) | `>= 90/100`, `0` blockers | **PASS** |
| **Per-Template Compliance Files** | `LICENSE.txt` (**60/60**) + `ATTRIBUTIONS.md` (**60/60**) | Bundled in every ZIP | **PASS** |
| **Private Delivery ZIPs (`dist/zips/`)** | **60 / 60** verified archives (**115.96 MB** total) | Clean, self-contained ZIPs | **PASS** |

---

## 2. Industry Distribution (20 Industries × 3 Concepts = 60 Templates)

| # | Industry | Template IDs | Pages | Assets | Distinct Creative Directions |
| :---: | :--- | :--- | :---: | :---: | :--- |
| 1 | **Automotive** | `ENTIU-AUTO-001..003` | 18 | 24 | Motorsport Dark · Classic Heritage Editorial · EV Telemetry Lab |
| 2 | **Gastronomy** | `ENTIU-GASTRO-001..003` | 18 | 24 | Fine Dining Ivory · Nordic Natural Wine · Tokyo Ramen Brutalism |
| 3 | **Architecture & Build** | `ENTIU-BUILD-001..003` | 18 | 24 | Swiss Grid Monochrome · Eco Timber Architecture · Industrial Fit-Out |
| 4 | **Hotels & Resorts** | `ENTIU-HOTEL-001..003` | 18 | 24 | Coastal Terracotta · Alpine Thermal Lodge · Urban Boutique Design |
| 5 | **Beauty & Spa** | `ENTIU-BEAUTY-001..003` | 18 | 24 | Soft Minimalism Skincare · Botanical Holistic Spa · Editorial Hair Studio |
| 6 | **Real Estate** | `ENTIU-ESTATE-001..003` | 18 | 24 | Luxury Prime Navy/Gold · Mediterranean Villas · Commercial Glass Towers |
| 7 | **Photography** | `ENTIU-PHOTO-001..003` | 18 | 24 | Monochrome Gallery · Analog Darkroom Documentary · Architectural Cobalt |
| 8 | **Law Firms** | `ENTIU-LAW-001..003` | 18 | 24 | Heritage Forest/Ivory · Corporate M&A Navy · Civil Litigation Chambers |
| 9 | **Clinics & Dental** | `ENTIU-CLINIC-001..003` | 18 | 24 | Crisp Dental Implant · Friendly Orthodontics · Aesthetic Dermatology MedSpa |
| 10 | **Creative Agencies** | `ENTIU-AGENCY-001..003` | 18 | 24 | Brutalist Obsidian/Lime · Swiss Product Studio · Interactive Lab |
| 11 | **Plumbing & Heating** | `ENTIU-PLUMB-001..003` | 18 | 24 | Emergency Boiler Dispatch · Nordic Hydronic Heat Pumps · Architectural Bathworks |
| 12 | **Solar & Energy** | `ENTIU-SOLAR-001..003` | 18 | 24 | Residential PV/Battery · Commercial Microgrid · Off-Grid Rural Energy |
| 13 | **Barbershops** | `ENTIU-BARBER-001..003` | 18 | 24 | Heritage Mahogany Wet Shave · Urban Fade Studio · Luxury Private Lounge |
| 14 | **Veterinary** | `ENTIU-VET-001..003` | 18 | 24 | Companion Care Sage · Rehab & Imaging Lab · 24/7 Emergency Triage Hospital |
| 15 | **Finance & Tax** | `ENTIU-FINANCE-001..003` | 18 | 24 | Audit & Corporate Tax · Fractional CFO Fintech · Cross-Border EU/UK Tax |
| 16 | **Logistics & Freight** | `ENTIU-LOGISTICS-001..003` | 18 | 24 | Maritime Container Freight · Cold-Chain Pharma · European Road Haulage |
| 17 | **Fitness & Pilates** | `ENTIU-FITNESS-001..003` | 18 | 24 | Strength Barbell Club · Reformer Pilates Linen · HIIT Endurance Lab |
| 18 | **Academies & Training** | `ENTIU-ACADEMY-001..003` | 18 | 24 | Language & Exam Institute · Executive Leadership · Business Fluency Studio |
| 19 | **Bakeries & Patisserie** | `ENTIU-BAKERY-001..003` | 18 | 24 | Sourdough Bakehouse · Nocturnal French Patisserie · Nordic Rye & Fika |
| 20 | **Events & Weddings** | `ENTIU-EVENTS-001..003` | 18 | 24 | Architectural Weddings · Corporate Summit AV · Cultural Gala Production |

---

## 3. Honest Observations & Known Edge Nuances (Full Transparency)

1. **Asset Hosting Split (`400` Local Wikimedia vs `80` Remote Unsplash):**
   - **50** templates bundle all 8 local Wikimedia Commons JPEGs directly inside `assets/img_01.jpg`..`img_08.jpg` (100% offline/self-contained).
   - **10** first-wave `-001` templates (`AGENCY-001`, `AUTO-001`, `BEAUTY-001`, `BUILD-001`, `CLINIC-001`, `ESTATE-001`, `GASTRO-001`, `HOTEL-001`, `LAW-001`, `PHOTO-001`) reference **80** unique Unsplash CDN URLs (`https://images.unsplash.com/...`). All 80 are documented in `ATTRIBUTIONS.md` and `docs/asset_registry.json`, with clear instructions allowing buyers to replace them with local brand photos.
2. **CC BY-SA ShareAlike Notice (`143` Assets across `43` Templates):**
   - `143` Wikimedia assets carry `CC BY-SA` licenses (`4.0`/`3.0`/`2.5`/`2.0`). Every ZIP includes `LICENSE.txt` and `ATTRIBUTIONS.md` advising buyers to preserve attribution (and ShareAlike on any derivative photo edits) or swap demo photos for their own photography.
3. **Subpage Structural Distinctness (`ENTIU-AGENCY-001` & `ENTIU-GASTRO-001`):**
   - Per `docs/ENTIU_DESIGN_QUALITY_REPORT.md`, **58/60** templates score **6/6** distinct subpage DOM skeletons; **2** first-wave templates (`ENTIU-AGENCY-001` and `ENTIU-GASTRO-001`) have **5/6** distinct subpage DOM fingerprints (two subpages share a similar section cadence while serving different content). Both pass all 6-page functional, visual, contrast, and zero-overflow checks (`100/100`).
4. **Demo Forms & Sample Brands:**
   - All template brand names are explicitly labeled `(Sample)` and contact/booking forms display client-side demo validation until the buyer wires a real form endpoint or purchases Turnkey launch.
5. **Template Localization Scope (`tools/localize_template.py`):**
   - Automated localization converts HTML `lang`/`dir`, RTL CSS/fonts, `<title>`, `<meta description>`, demo banners, nav/footer chrome, form labels/placeholders, and `README.md`. Long-form demo marketing paragraphs remain sample copy meant to be replaced by real buyer content.
