# ENTIU GLOBAL 4.2 — 480-Asset Image License & Attribution Audit Report

## 1. Executive Summary

- **Templates Audited:** 60 / 60 (`templates/v4/ENTIU-*`)
- **Total Verified Image Assets:** 480 / 480 (8 per template)
- **Catalog Uniqueness Verification:** **480 / 480 unique SHA-256 entries** (`0` cross-template duplicates within the ENTIU catalog)
- **Honest Exclusivity Statement:** ENTIU enforces **zero reuse within the ENTIU catalog** only. Because all 480 images originate from publicly accessible Wikimedia Commons or Unsplash archives, ENTIU **never claims global exclusivity** over open-licensed stock photography.
- **Per-Template Compliance Artifacts Generated:** `LICENSE.txt` (60/60) and `ATTRIBUTIONS.md` (60/60) generated and packaged into all 60 private delivery ZIPs under `dist/zips/`.

## 2. License Breakdown Across All 480 Assets

### 2.1 Grouped License Families

| License Family | Asset Count | Share of 480 | Commercial Use | Attribution Required | ShareAlike on Derivative Image Edits |
|---|---:|---:|---|---|---|
| **CC0 (No Rights Reserved)** | 123 | 25.6% | Yes | No (credited in `ATTRIBUTIONS.md`) | No |
| **Public Domain** | 65 | 13.5% | Yes | No (credited in `ATTRIBUTIONS.md`) | No |
| **CC BY (4.0 / 3.0 / 2.5 / 2.0)** | 69 | 14.4% | Yes | **Yes** (covered by `ATTRIBUTIONS.md`) | No |
| **CC BY-SA (4.0 / 3.0 / 2.5 / 2.0)** | 143 | 29.8% | Yes | **Yes** (covered by `ATTRIBUTIONS.md`) | **Yes — required on adapted images** |
| **Unsplash License (`-001` legacy CDN set)** | 80 | 16.7% | Yes | Recommended (documented in `ATTRIBUTIONS.md`) | No (no standalone stock resale) |
| **Total** | **480** | **100.0%** | — | — | — |

### 2.2 Exact Upstream License Versions

| Exact License Tag | Count | Source Provider |
|---|---:|---|
| `CC0 1.0` | 123 | Wikimedia Commons |
| `CC BY-SA 4.0` | 120 | Wikimedia Commons |
| `Unsplash License` | 80 | Unsplash CDN |
| `Public Domain` | 65 | Wikimedia Commons |
| `CC BY 4.0` | 47 | Wikimedia Commons |
| `CC BY 2.0` | 19 | Wikimedia Commons |
| `CC BY-SA 3.0` | 19 | Wikimedia Commons |
| `CC BY-SA 2.0` | 3 | Wikimedia Commons |
| `CC BY 3.0` | 2 | Wikimedia Commons |
| `CC BY 2.5` | 1 | Wikimedia Commons |
| `CC BY-SA 2.5` | 1 | Wikimedia Commons |

### 2.3 Asset Storage & SHA-256 Verification Method

- **Local Wikimedia Commons Files (`assets/img_01.jpg`..`img_08.jpg`):** 400 assets across 50 templates — verified via **exact file-byte SHA-256** (`400/400` disk match against both `docs/asset_sources_v4.json` and `docs/asset_registry.json`).
- **Remote Unsplash CDN URLs (`-001` first-wave templates):** 80 assets across 10 templates (`ENTIU-AGENCY-001, ENTIU-AUTO-001, ENTIU-BEAUTY-001, ENTIU-BUILD-001, ENTIU-CLINIC-001, ENTIU-ESTATE-001, ENTIU-GASTRO-001, ENTIU-HOTEL-001, ENTIU-LAW-001, ENTIU-PHOTO-001`) — verified via **canonical URL UTF-8 SHA-256** (`80/80` HTML match against `docs/asset_registry.json`).
- **Transparency Note:** Unlike the 50 self-contained Wikimedia templates, the 10 Unsplash `-001` templates load photography from `https://images.unsplash.com/...`. Buyers can keep those URLs under the Unsplash License or swap them for local business photography.

## 3. Compliance Flags & Mitigation Status

### 3.1 `CC BY-SA` ShareAlike & Attribution Compliance (143 Assets Across 43 Templates)

- **Flagged Scope:** `120` assets carry `CC BY-SA 4.0`, `19` carry `CC BY-SA 3.0`, `1` carries `CC BY-SA 2.5`, and `3` carry `CC BY-SA 2.0`.
- **Legal Obligation:** `CC BY-SA` assets require preserving author name, source URL, and license identifier, and **require ShareAlike license preservation on any derivative edits/adaptations of those specific photographs** (the ShareAlike clause applies to adapted photographs, not to independent HTML/CSS template code).
- **Verification Status:** **COVERED.** Every affected template ZIP in `dist/zips/` now bundles both `ATTRIBUTIONS.md` (with exact author, source URL, license tag, and SHA-256 for all 8 assets) and `LICENSE.txt` (with explicit ShareAlike notice and instructions to replace demo photos if zero attribution is desired).

### 3.2 `CC BY` Attribution Compliance (69 Assets)

- **Verification Status:** **COVERED.** All `CC BY` author credits, titles, source URLs, and license tags are recorded in each template's bundled `ATTRIBUTIONS.md`.

### 3.3 Font Licensing (Google Fonts)

- Every template's `LICENSE.txt` includes an explicit SIL Open Font License 1.1 / Apache 2.0 notice confirming that Google Fonts stylesheets remain governed by their upstream open font licenses.

## 4. Per-Template Audit Matrix (All 60 Templates)

| Template ID | Provider | CC0 | Public Domain | CC BY | CC BY-SA | Unsplash | `LICENSE.txt` & `ATTRIBUTIONS.md` |
|---|---|---:|---:|---:|---:|---:|---|
| `ENTIU-ACADEMY-001` | Wikimedia Commons | 2 | 2 | 1 | 3 | 0 | Generated & Verified |
| `ENTIU-ACADEMY-002` | Wikimedia Commons | 0 | 4 | 2 | 2 | 0 | Generated & Verified |
| `ENTIU-ACADEMY-003` | Wikimedia Commons | 2 | 0 | 0 | 6 | 0 | Generated & Verified |
| `ENTIU-AGENCY-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-AGENCY-002` | Wikimedia Commons | 8 | 0 | 0 | 0 | 0 | Generated & Verified |
| `ENTIU-AGENCY-003` | Wikimedia Commons | 4 | 0 | 4 | 0 | 0 | Generated & Verified |
| `ENTIU-AUTO-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-AUTO-002` | Wikimedia Commons | 6 | 2 | 0 | 0 | 0 | Generated & Verified |
| `ENTIU-AUTO-003` | Wikimedia Commons | 4 | 1 | 2 | 1 | 0 | Generated & Verified |
| `ENTIU-BAKERY-001` | Wikimedia Commons | 0 | 1 | 1 | 6 | 0 | Generated & Verified |
| `ENTIU-BAKERY-002` | Wikimedia Commons | 2 | 1 | 1 | 4 | 0 | Generated & Verified |
| `ENTIU-BAKERY-003` | Wikimedia Commons | 5 | 0 | 0 | 3 | 0 | Generated & Verified |
| `ENTIU-BARBER-001` | Wikimedia Commons | 3 | 0 | 2 | 3 | 0 | Generated & Verified |
| `ENTIU-BARBER-002` | Wikimedia Commons | 1 | 0 | 5 | 2 | 0 | Generated & Verified |
| `ENTIU-BARBER-003` | Wikimedia Commons | 2 | 0 | 4 | 2 | 0 | Generated & Verified |
| `ENTIU-BEAUTY-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-BEAUTY-002` | Wikimedia Commons | 3 | 0 | 3 | 2 | 0 | Generated & Verified |
| `ENTIU-BEAUTY-003` | Wikimedia Commons | 4 | 0 | 1 | 3 | 0 | Generated & Verified |
| `ENTIU-BUILD-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-BUILD-002` | Wikimedia Commons | 4 | 1 | 2 | 1 | 0 | Generated & Verified |
| `ENTIU-BUILD-003` | Wikimedia Commons | 5 | 0 | 3 | 0 | 0 | Generated & Verified |
| `ENTIU-CLINIC-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-CLINIC-002` | Wikimedia Commons | 2 | 1 | 2 | 3 | 0 | Generated & Verified |
| `ENTIU-CLINIC-003` | Wikimedia Commons | 3 | 0 | 2 | 3 | 0 | Generated & Verified |
| `ENTIU-ESTATE-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-ESTATE-002` | Wikimedia Commons | 3 | 4 | 0 | 1 | 0 | Generated & Verified |
| `ENTIU-ESTATE-003` | Wikimedia Commons | 3 | 0 | 1 | 4 | 0 | Generated & Verified |
| `ENTIU-EVENTS-001` | Wikimedia Commons | 2 | 1 | 0 | 5 | 0 | Generated & Verified |
| `ENTIU-EVENTS-002` | Wikimedia Commons | 0 | 1 | 2 | 5 | 0 | Generated & Verified |
| `ENTIU-EVENTS-003` | Wikimedia Commons | 2 | 2 | 1 | 3 | 0 | Generated & Verified |
| `ENTIU-FINANCE-001` | Wikimedia Commons | 2 | 0 | 1 | 5 | 0 | Generated & Verified |
| `ENTIU-FINANCE-002` | Wikimedia Commons | 0 | 0 | 2 | 6 | 0 | Generated & Verified |
| `ENTIU-FINANCE-003` | Wikimedia Commons | 1 | 1 | 2 | 4 | 0 | Generated & Verified |
| `ENTIU-FITNESS-001` | Wikimedia Commons | 0 | 7 | 0 | 1 | 0 | Generated & Verified |
| `ENTIU-FITNESS-002` | Wikimedia Commons | 0 | 2 | 3 | 3 | 0 | Generated & Verified |
| `ENTIU-FITNESS-003` | Wikimedia Commons | 0 | 6 | 0 | 2 | 0 | Generated & Verified |
| `ENTIU-GASTRO-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-GASTRO-002` | Wikimedia Commons | 5 | 1 | 1 | 1 | 0 | Generated & Verified |
| `ENTIU-GASTRO-003` | Wikimedia Commons | 7 | 0 | 1 | 0 | 0 | Generated & Verified |
| `ENTIU-HOTEL-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-HOTEL-002` | Wikimedia Commons | 4 | 0 | 0 | 4 | 0 | Generated & Verified |
| `ENTIU-HOTEL-003` | Wikimedia Commons | 3 | 0 | 2 | 3 | 0 | Generated & Verified |
| `ENTIU-LAW-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-LAW-002` | Wikimedia Commons | 6 | 0 | 0 | 2 | 0 | Generated & Verified |
| `ENTIU-LAW-003` | Wikimedia Commons | 8 | 0 | 0 | 0 | 0 | Generated & Verified |
| `ENTIU-LOGISTICS-001` | Wikimedia Commons | 1 | 2 | 1 | 4 | 0 | Generated & Verified |
| `ENTIU-LOGISTICS-002` | Wikimedia Commons | 1 | 1 | 0 | 6 | 0 | Generated & Verified |
| `ENTIU-LOGISTICS-003` | Wikimedia Commons | 0 | 5 | 2 | 1 | 0 | Generated & Verified |
| `ENTIU-PHOTO-001` | Unsplash CDN | 0 | 0 | 0 | 0 | 8 | Generated & Verified |
| `ENTIU-PHOTO-002` | Wikimedia Commons | 5 | 0 | 1 | 2 | 0 | Generated & Verified |
| `ENTIU-PHOTO-003` | Wikimedia Commons | 8 | 0 | 0 | 0 | 0 | Generated & Verified |
| `ENTIU-PLUMB-001` | Wikimedia Commons | 0 | 0 | 5 | 3 | 0 | Generated & Verified |
| `ENTIU-PLUMB-002` | Wikimedia Commons | 1 | 0 | 1 | 6 | 0 | Generated & Verified |
| `ENTIU-PLUMB-003` | Wikimedia Commons | 1 | 0 | 2 | 5 | 0 | Generated & Verified |
| `ENTIU-SOLAR-001` | Wikimedia Commons | 0 | 3 | 0 | 5 | 0 | Generated & Verified |
| `ENTIU-SOLAR-002` | Wikimedia Commons | 0 | 0 | 3 | 5 | 0 | Generated & Verified |
| `ENTIU-SOLAR-003` | Wikimedia Commons | 0 | 1 | 0 | 7 | 0 | Generated & Verified |
| `ENTIU-VET-001` | Wikimedia Commons | 0 | 5 | 2 | 1 | 0 | Generated & Verified |
| `ENTIU-VET-002` | Wikimedia Commons | 0 | 6 | 0 | 2 | 0 | Generated & Verified |
| `ENTIU-VET-003` | Wikimedia Commons | 0 | 4 | 1 | 3 | 0 | Generated & Verified |
