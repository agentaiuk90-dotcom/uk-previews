# ENTIU GLOBAL 4.2 — Dokumentacja Zrzutów Ekranu Selektora Regionu i Wersji Lokalnych

- **Skrypt wykonawczy:** `tests/e2e_global_42/capture_screenshots.py --strict` (Playwright Chromium)
- **Rozdzielczości:**
  - `desktop`: `1440 × 900`
  - `tablet`: `768 × 1024`
  - `mobile`: `375 × 812`
- **Data dokumentacji:** `2026-12-23`

---

## 1. Zrzuty lokalne (zweryfikowane przed publikacją — `18 / 18 PNG`)

Wykonane polecenie:
```powershell
python.exe tests/e2e_global_42/capture_screenshots.py --out-dir docs/screenshots/global_42 --strict
```
- **Manifest:** `docs/screenshots/global_42/screenshots_manifest.json` (`generated_at: 2026-12-23T09:51:26.060161+00:00`)
- **Wynik:** `ok: true`, `total_targets: 18`, `captured_count: 18`, `incomplete_count: 0`, wszystkie sceny `HTTP 200`, `overflow_px: 0` na wszystkich 18 zrzutach.

| Scena | Sprawdzany element DOM | `dir` | Desktop (`1440×900`) | Tablet (`768×1024`) | Mobile (`375×812`) |
|---|---|---|---|---|---|
| `geo_banner` (`/`, kraj `PL`) | `#entiuGeoBanner` | `ltr` | `docs/screenshots/global_42/geo_banner_desktop.png` | `docs/screenshots/global_42/geo_banner_tablet.png` | `docs/screenshots/global_42/geo_banner_mobile.png` |
| `header_flag` (`/`, poza `#mobileNavDrawer`) | `#entiuFlagBtn` | `ltr` | `docs/screenshots/global_42/header_flag_desktop.png` | `docs/screenshots/global_42/header_flag_tablet.png` | `docs/screenshots/global_42/header_flag_mobile.png` |
| `region_modal_open` (`/` + klik `#entiuFlagBtn`) | `#entiuRegionModal.open` | `ltr` | `docs/screenshots/global_42/region_modal_open_desktop.png` | `docs/screenshots/global_42/region_modal_open_tablet.png` | `docs/screenshots/global_42/region_modal_open_mobile.png` |
| `region_modal_search` (filtr `"Pol"`) | `.er-card[data-country='PL']` | `ltr` | `docs/screenshots/global_42/region_modal_search_desktop.png` | `docs/screenshots/global_42/region_modal_search_tablet.png` | `docs/screenshots/global_42/region_modal_search_mobile.png` |
| `localized_pl_cart` (`/pl/` + koszyk `ENTIU-AUTO-001`) | `#orderDrawer` | `ltr` | `docs/screenshots/global_42/localized_pl_cart_desktop.png` | `docs/screenshots/global_42/localized_pl_cart_tablet.png` | `docs/screenshots/global_42/localized_pl_cart_mobile.png` |
| `localized_ar_rtl_cart` (`/ar/` + RTL + koszyk) | `#orderDrawer` | **`rtl`** | `docs/screenshots/global_42/localized_ar_rtl_cart_desktop.png` | `docs/screenshots/global_42/localized_ar_rtl_cart_tablet.png` | `docs/screenshots/global_42/localized_ar_rtl_cart_mobile.png` |

---

## 2. Zrzuty produkcyjne na żywo (`https://entiu.store/` + `entiu-global-api`)

- **Docelowy katalog:** `docs/screenshots/global_42_live/`
- **Wykonane polecenie (`2026-12-23`, commit `e8c3d186`):**
  ```powershell
  python.exe tests/e2e_global_42/capture_screenshots.py --base-url https://entiu.store --api-url https://entiu-global-api.agentaiuk90.workers.dev --out-dir docs/screenshots/global_42_live --strict
  ```
- **Manifest:** `docs/screenshots/global_42_live/screenshots_manifest.json` (`generated_at: 2026-12-23T10:17:13.699833+00:00`)
- **Wynik:** **`ok: true`**, `total_targets: 18`, `captured_count: 18`, `incomplete_count: 0`, wszystkie 18 zrzutów **`HTTP 200`**, **`overflow_px: 0`**, RTL (`dir="rtl"`) na 3 zrzutach `/ar/`.

| Scena | Sprawdzany element DOM | `dir` | Desktop (`1440×900`) | Tablet (`768×1024`) | Mobile (`375×812`) |
|---|---|---|---|---|---|
| `geo_banner` (`https://entiu.store/`, Edge `PL`) | `#entiuGeoBanner` | `ltr` | `docs/screenshots/global_42_live/geo_banner_desktop.png` | `docs/screenshots/global_42_live/geo_banner_tablet.png` | `docs/screenshots/global_42_live/geo_banner_mobile.png` |
| `header_flag` (`https://entiu.store/`, poza `#mobileNavDrawer`) | `#entiuFlagBtn` | `ltr` | `docs/screenshots/global_42_live/header_flag_desktop.png` | `docs/screenshots/global_42_live/header_flag_tablet.png` | `docs/screenshots/global_42_live/header_flag_mobile.png` |
| `region_modal_open` (`https://entiu.store/` + klik `#entiuFlagBtn`) | `#entiuRegionModal.open` | `ltr` | `docs/screenshots/global_42_live/region_modal_open_desktop.png` | `docs/screenshots/global_42_live/region_modal_open_tablet.png` | `docs/screenshots/global_42_live/region_modal_open_mobile.png` |
| `region_modal_search` (filtr `"Pol"`) | `.er-card[data-country='PL']` | `ltr` | `docs/screenshots/global_42_live/region_modal_search_desktop.png` | `docs/screenshots/global_42_live/region_modal_search_tablet.png` | `docs/screenshots/global_42_live/region_modal_search_mobile.png` |
| `localized_pl_cart` (`https://entiu.store/pl/` + `ENTIU-AUTO-001`) | `#orderDrawer` | `ltr` | `docs/screenshots/global_42_live/localized_pl_cart_desktop.png` | `docs/screenshots/global_42_live/localized_pl_cart_tablet.png` | `docs/screenshots/global_42_live/localized_pl_cart_mobile.png` |
| `localized_ar_rtl_cart` (`https://entiu.store/ar/` + RTL + koszyk) | `#orderDrawer` | **`rtl`** | `docs/screenshots/global_42_live/localized_ar_rtl_cart_desktop.png` | `docs/screenshots/global_42_live/localized_ar_rtl_cart_tablet.png` | `docs/screenshots/global_42_live/localized_ar_rtl_cart_mobile.png` |

---

## 3. Odniesienie do historycznych zrzutów 34 wersji językowych (`docs/screenshots/i18n/`)

W repozytorium zachowano również **74** referencyjne zrzuty `docs/screenshots/i18n/` dokumentujące desktop (`1440px`) i mobile (`375px`) dla wszystkich 34 języków bazowych oraz weryfikacji Live Demo szablonów (niezmienione z fazy bazowej).
