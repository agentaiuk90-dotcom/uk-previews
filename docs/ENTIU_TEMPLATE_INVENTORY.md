# ENTIU GLOBAL 4.0 — TEMPLATE INVENTORY REPORT

**Audit Date:** 2026-11-27  
**Legacy Generator:** `js/engine.js`

## 1. Legacy Catalog Reality Check
| Metric | Claimed (Legacy) | Verified Reality | V4.0 Target |
| :--- | :---: | :---: | :---: |
| Total Templates | 11,520 | 6 structural Hero branches × palettes/fonts/trades | 30 Reference → 500 → 11,520+ truly distinct |
| Pages per Template | "Complete website" | **1 page (One-Page)** | **≥ 6 real HTML pages** (Home + ≥ 5 business subpages) |
| Unique Photographs | Exclusive | **38 Unsplash URLs** (reused **303.2×** each) | **≥ 8–12 exclusive images per template** (0% reuse) |
| Verified Commercial ZIP License | Assumed | Unverified external Unsplash hotlinks | Tracked in `docs/asset_registry.json` & `docs/asset_sources_v4.json` |
| Status | Live on `main` | **`REBUILD REQUIRED` / `LEGACY ARCHIVE`** | Replaced progressively after Owner approval |

## 2. V4.0 Reference Collection Summary
- **Total Templates:** **30** independent templates (`ENTIU-<INDUSTRY>-001`, `-002`, `-003` across **10 core industries**)
- **Total Real Business Pages:** **180** HTML pages (`6` verified business pages per template; `0` utility/404 padding)
- **Total Unique Images:** **240** unique image assets (`8` per template, `0` cross-template duplicates):
  - `80` unique Unsplash URLs across the `10` `-001` templates (`docs/asset_registry.json`)
  - `160` unique commercial-licensed local assets (`CC0` / `Public domain` / `CC BY 4.0` / `CC BY-SA 4.0`) from Wikimedia Commons across the `20` `-002`/`-003` templates (`docs/asset_sources_v4.json` + `docs/asset_registry.json`)
- **Quality Gate Status (`tools/entiu_quality_gate.py`):** **30/30 APPROVED** (`100/100` across all 30 templates; `0` blockers, `0` JS errors, `0` DOM collisions, `0` overflow; see `docs/ENTIU_DESIGN_QUALITY_REPORT.md`)

## 3. V4.0 Catalog Inventory (`templates/v4/`)
*(Verified by `tools/entiu_quality_gate.py` — see `docs/ENTIU_DESIGN_QUALITY_REPORT.md` and `docs/asset_registry.json`)*

| Template ID | Demo Brand | Industry | Creative Direction | Pages (6 each) | Unique Images | Quality Score | Status |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `ENTIU-AUTO-001` | Korsak Performance (Sample) | Automotive Workshop | Motorsport Performance Dark | 6 (`index`, `about`, `services`, `diagnostics`, `pricing`, `booking`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-AUTO-002` | Brooklands Heritage Motors (Sample) | Classic Heritage Auto Restoration | Warm Cream & Oxblood Editorial Atelier | 6 (`index`, `atelier`, `restoration`, `marques`, `commission`, `inquire`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-AUTO-003` | Voltcraft EV & Detailing (Sample) | EV Diagnostics & Precision Detailing | Cool Slate & Electric Cyan Telemetry Lab | 6 (`index`, `lab`, `ceramic`, `charging`, `packages`, `book-slot`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-GASTRO-001` | Maison Verre (Sample) | Fine Dining Restaurant | Warm Ivory Editorial Magazine | 6 (`index`, `about`, `menu`, `drinks`, `events`, `reservations`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-GASTRO-002` | Krog Solvik (Sample) | Nordic Bistro & Natural Wine | Stone, Moss & Burnt Sienna Nordic Editorial | 6 (`index`, `foraging`, `tasting`, `cellar`, `chefs-table`, `reserve`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-GASTRO-003` | Kurohana Ramen Bar (Sample) | Tokyo Ramen & Izakaya Bar | Charcoal, Vermilion & Warm Rice Poster Brutalism | 6 (`index`, `broths`, `izakaya`, `craft`, `seating`, `tickets`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-BUILD-001` | Nordhaus Build (Sample) | Architecture & Construction | Stark Swiss Grid Monochrome | 6 (`index`, `about`, `services`, `projects`, `project-detail`, `quote`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-BUILD-002` | Larch & Beam Architecture (Sample) | Timber Architecture & Eco Homes | Warm Birch, Cedar & Forest Charcoal | 6 (`index`, `passive-systems`, `residences`, `materials`, `process`, `commission`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-BUILD-003` | Foundry Works Contracting (Sample) | Industrial Loft & Commercial Fit-Out | Concrete, Hazard Amber & Carbon | 6 (`index`, `trades`, `projects`, `tender-specs`, `safety`, `site-survey`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-HOTEL-001` | Aurelia Coastal Hotel (Sample) | Boutique Hotel | Warm Coastal Sand & Terracotta | 6 (`index`, `rooms`, `suite-detail`, `spa`, `dining`, `booking`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-HOTEL-002` | Haus Bergblick Lodge (Sample) | Alpine Chalet & Thermal Lodge | Deep Pine, Champagne & Snow | 6 (`index`, `suites`, `suite-detail`, `thermal-spa`, `packages`, `reservations`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-HOTEL-003` | The Mercer Quarter Hotel (Sample) | Urban Boutique Design Hotel | Editorial Ink, Dusty Rose & Alabaster | 6 (`index`, `rooms`, `neighborhood`, `rooftop-bar`, `experiences`, `concierge`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-BEAUTY-001` | Lumière Atelier (Sample) | Beauty & Skincare Salon | Soft Minimalism Powder & Plum | 6 (`index`, `about`, `treatments`, `pricing`, `team`, `booking`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-BEAUTY-002` | Verdant Botanical Spa (Sample) | Botanical Holistic Spa | Warm Botanical Sage, Eucalyptus & Clay | 6 (`index`, `sanctuary`, `rituals`, `apothecary`, `durations`, `reserve`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-BEAUTY-003` | Atelier Voss Hair Studio (Sample) | Editorial Hair & Color Studio | Stark Monochrome & Chrome Editorial | 6 (`index`, `cuts-color`, `lookbook`, `stylists`, `rates`, `appointments`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-ESTATE-001` | Vanguard Prime Estates (Sample) | Luxury Real Estate | Deep Navy & Architectural Gold | 6 (`index`, `properties`, `property-detail`, `agents`, `sell`, `contact`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-ESTATE-002` | Solmar Coastal Properties (Sample) | Luxury Coastal Real Estate | Limestone & Aegean Blue Mediterranean Villas | 6 (`index`, `villas`, `villa-dossier`, `regions`, `residency`, `viewing`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-ESTATE-003` | Meridian Commercial Realty (Sample) | Commercial Real Estate | Graphite, Steel & Bronze Glass Towers | 6 (`index`, `towers`, `floorplates`, `advisory`, `market-report`, `broker-inquiry`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-PHOTO-001` | Soren Lindqvist (Sample) | Editorial Photography | Monochrome Gallery Portfolio | 6 (`index`, `about`, `weddings`, `portraits`, `packages`, `contact`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-PHOTO-002` | Silvergrain Documentary (Sample) | Analog Film & Documentary Studio | Contact-Sheet Paper & Darkroom Red | 6 (`index`, `series`, `darkroom`, `equipment`, `exhibitions`, `commissions`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-PHOTO-003` | Kestrel Architectural Visuals (Sample) | Commercial Architecture & Editorial | Cool Gallery Grid & Cobalt Precision | 6 (`index`, `portfolio`, `sectors`, `studio`, `licensing`, `commission`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-LAW-001` | Alder & Vance (Sample) | Corporate & Commercial Law | Modern Heritage Deep Forest & Ivory | 6 (`index`, `firm`, `practices`, `attorneys`, `insights`, `consultation`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-LAW-002` | Halcyon Legal Partners (Sample) | Corporate M&A & Tech Counsel | Executive Midnight Navy & Steel Slate | 6 (`index`, `practices`, `mandates`, `partners`, `briefings`, `inquiry`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-LAW-003` | Bramwell Chambers (Sample) | Chambers & Civil Litigation | Parchment & Burgundy Chambers Heritage | 6 (`index`, `barristers`, `litigation`, `hearings`, `fees`, `clerks`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-CLINIC-001` | Veridian Dental (Sample) | Dental & Implant Clinic | Modern Medical Crisp White & Arctic | 6 (`index`, `clinic`, `treatments`, `doctors`, `patients`, `appointment`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-CLINIC-002` | Alignia Smile Studio (Sample) | Orthodontics & Smile Studio | Modern Friendly Pearl, Teal & Coral | 6 (`index`, `aligners`, `diagnostics`, `specialists`, `pricing`, `assessment`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-CLINIC-003` | Aureole MedSpa & Derm (Sample) | Aesthetic Dermatology & Longevity | Luxury Clinical Alabaster, Champagne Gold & Espresso | 6 (`index`, `protocols`, `sanctuary`, `physicians`, `preparations`, `concierge`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-AGENCY-001` | KINETIK STUDIO (Sample) | Creative & Digital Agency | Contemporary Brutalist Obsidian & Lime | 6 (`index`, `studio`, `capabilities`, `work`, `case-study`, `contact`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-AGENCY-002` | Monolith Design Co. (Sample) | Creative & Digital Agency | Swiss Minimalist Brand & Product Studio | 6 (`brief`, `index`, `monograph`, `practice`, `sprint-systems`, `work`) | 8 | **100/100** | **APPROVED** |
| `ENTIU-AGENCY-003` | Parallax Interactive Lab (Sample) | Creative & Digital Agency | Digital Art & Interactive Lab (Deep Indigo, Neon Violet & Mint) | 6 (`experiments`, `index`, `installation`, `lab-collective`, `rfp`, `spatial-web`) | 8 | **100/100** | **APPROVED** |
