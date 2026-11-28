# ENTIU GLOBAL 4.2 — Scalable Template Localization Pipeline Report

## 1. Purpose & Architecture

`tools/localize_template.py` provides a repeatable, CLI-driven localization pipeline that transforms any of the **60 ENTIU V4 multipage templates** (`templates/v4/ENTIU-*`) into a verified 6-page localized copy for any of the **34 target locales** registered in `locales/manifest.json` — **without duplicating image binaries or inflating the catalog's 60 unique layout count**.

### CLI Interface

```bash
python tools/localize_template.py \
  --template ENTIU-AUTO-001 \
  --locale pl \
  --out dist/localized/ENTIU-AUTO-001-pl
```

## 2. What the Pipeline Translates & Verifies

For every localized build, `tools/localize_template.py` performs deterministic transformation and automated post-build verification:

1. **HTML Language & Text Direction (`lang` / `dir`):**
   - Rewrites `<html lang="...">` to the canonical BCP-47 tag from `locales/manifest.json` (e.g., `pl-PL`, `ar-AE`, `he-IL`).
   - Sets explicit `dir="rtl"` for right-to-left locales (`ar`, `he`) and `dir="ltr"` for left-to-right locales.
2. **Script Typography & RTL CSS Injection:**
   - Automatically injects the appropriate non-Latin Google Fonts stylesheet (`Noto Sans Arabic`, `Noto Sans Hebrew`, `Noto Sans JP`, `Noto Sans SC`, `Noto Sans TC`, `Noto Sans KR`, `Noto Sans Devanagari`, `Noto Sans Thai`, `Noto Sans`) from `locales/manifest.json` when required.
   - Injects a scoped `<style data-entiu-rtl="true">` block for `dir="rtl"` outputs so body copy, display headings, and pricing tables align right-to-left cleanly.
3. **SEO Head Metadata (`<title>` & `<meta name="description">`):**
   - Translates page titles, demo title suffix, and `<meta name="description">` using `locales/<locale>.json` (when present) combined with built-in industry and UI glossaries.
4. **Demo Disclaimer Banner:**
   - Translates both `-001` banner markup and `-002`/`-003` `.demo-strip` banners while preserving the exact `ENTIU-*` template identifier.
5. **Navigation Chrome, Footer Chrome & Form Controls:**
   - Translates top/mobile `<nav>` links, header/footer CTAs, footer section headings (`Pages`, `Workshop Hours`, `Template Metadata`), form `<label>` tags, `placeholder="..."` attributes, `<option>` labels, submit buttons, and demo form validation messages.
6. **Localized Documentation & Honest Catalog Metadata:**
   - Generates a localized `README.md` covering installation, customization, form backend wiring, and photo licensing (`LICENSE.txt` + `ATTRIBUTIONS.md`).
   - Copies `LICENSE.txt` and `ATTRIBUTIONS.md` directly from the source template.
   - Adds a `localization` block to the output `manifest.json` explicitly setting `"base_template_id": "<TID>"` and `"counts_as_new_layout": false` so localized derivatives are never miscounted as extra templates.
7. **Zero Image Duplication:**
   - For the 10 `-001` templates referencing Unsplash CDN URLs, `assets_mode` is `remote_cdn` (0 bytes copied).
   - For the 50 templates with local `assets/img_01.jpg`..`img_08.jpg`, `tools/localize_template.py` creates OS hardlinks (`assets_mode: "hardlink"`, 0 extra disk blocks on the same volume, with copy fallback only across filesystems).

## 3. Verification Test Runs (Executed & Passed)

| Test Case | Source Template | Target Locale | BCP-47 | `dir` | Pages Verified | Chrome / Form Hits | Assets Mode | `counts_as_new_layout` | Status |
|---|---|---|---|---|---:|---:|---|---|---|
| Polish LTR | `ENTIU-AUTO-001` | `pl` | `pl-PL` | `ltr` | **6 / 6** | 174 chrome + 4 placeholders | `remote_cdn` | `false` | **PASS** |
| Arabic RTL | `ENTIU-AUTO-001` | `ar` | `ar-AE` | `rtl` | **6 / 6** | 174 chrome + 4 placeholders | `remote_cdn` | `false` | **PASS** |
| Local-Asset Hardlink | `ENTIU-AUTO-002` | `pl` | `pl-PL` | `ltr` | **6 / 6** | 20 chrome | `hardlink` | `false` | **PASS** |

### Sample Verified Output Excerpts

- **`ENTIU-AUTO-001` (`pl`, `pl-PL`, `dir="ltr"`):**
  - `<title>`: `Precyzyjna inżynieria pojazdów — Korsak Performance (Demo ENTIU)`
  - `booking.html` labels: `Imię i nazwisko`, `Adres e-mail`, `Marka i model pojazdu`, `Rodzaj usługi`, `Objawy / uwagi`
  - `booking.html` placeholders: `Jan Kowalski`, `kontakt@twojafirma.pl`, `np. BMW M340i (2022)`, `Opisz zakres potrzebnego serwisu lub objawy...`
- **`ENTIU-AUTO-001` (`ar`, `ar-AE`, `dir="rtl"`):**
  - `<html>`: `<html lang="ar-AE" dir="rtl">` across all 6 pages + `Noto Sans Arabic` + `<style data-entiu-rtl="true">`
  - `<title>`: `هندسة وصيانة السيارات بدقة — Korsak Performance (عرض ENTIU)`
  - `booking.html` labels: `الاسم الكامل`, `البريد الإلكتروني`, `نوع وطراز السيارة`, `نوع الخدمة`, `الملاحظات / الأعطال`
  - `booking.html` placeholders: `أحمد المنصور`, `contact@yourbusiness.ae`, `مثال: BMW M340i (2022)`, `صف متطلبات الصيانة أو الأعطال الملاحظة...`

All temporary test builds under `dist/localized/` were deleted after verification to keep the workspace clean.

## 4. Honest Scope & Current Limitations

- **What Is Translated Automatically Today:** HTML `lang`/`dir`, RTL layout/font rules, `<title>`, `<meta name="description">`, demo disclaimer banner, navigation/footer chrome, common form labels/placeholders/options, and `README.md`.
- **What Remains Demo Placeholder Copy (By Design):** Long-form body marketing paragraphs, sample service descriptions, and fictional business brand names (e.g., `Korsak Performance (Sample)`) remain in English unless extended with per-template translation catalogs or replaced by the buyer's real business copy during turnkey onboarding.
- **Locale Dictionary Coverage:** `tools/localize_template.py` automatically loads `locales/<locale>.json` whenever present (`en-gb.json`, `en-us.json`, `pl.json`, plus any additional locale JSON added to `locales/`) and pairs it with built-in template glossaries (`pl`, `ar`, `he`, `de`, `fr-fr`, `es-es`) with safe English fallback for remaining locales in `locales/manifest.json`.
- **Catalog Integrity:** Localized outputs are generated on demand (for buyer delivery or turnkey setup) and are **never committed** as new base templates, preserving ENTIU's honest count of **60 architecturally distinct 6-page templates** and **480 unique image assets**.
