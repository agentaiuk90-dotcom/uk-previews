# ENTIU GLOBAL 4.2 — Central Language Engine Specification

**Module:** `js/lang-engine.js` (`window.EntiuLang`, v`4.2.0`)  
**Manifest:** `locales/manifest.json` | **Dictionaries:** `locales/<locale>.json` (**34** files, **246** translation keys + `_meta` = **247** JSON properties each) | **RTL Stylesheet:** `css/rtl.css`

---

## 1. Architectural Goals

1. **Lazy Per-Locale Loading:** Only the active locale JSON (~13.9 KB–28.4 KB raw, ~4–7 KB Brotli/gzip) is fetched over HTTP, eliminating the bloat of monolithic multi-language bundles.
2. **Zero Silent English Fallback:** If a translation key is missing or empty in the active dictionary, `EntiuLang.t(key)` **never** silently substitutes English prose. Instead it logs `"{locale}:{key}"` to `window.__ENTIU_MISSING_KEYS__` and returns `"[key]"` so QA gates catch defects immediately.
3. **Full Script & RTL Fidelity:** Dynamically injects Google Noto script fonts (`Noto Sans Arabic`, `Noto Sans Hebrew`, `Noto Sans SC/TC/JP/KR`, `Noto Sans Devanagari`, `Noto Sans Thai`, `Noto Sans` for Greek/Cyrillic) and `css/rtl.css` for Arabic (`ar`) and Hebrew (`he`).
4. **Strict Separation from Currency:** Switching UI language never alters an explicitly chosen currency (`js/global-matrix.js`).

---

## 2. Locale Resolution Priority Rules (`detectInitialLocale()`)

On page boot, `js/lang-engine.js` resolves the initial locale deterministically in strict descending priority:

| Priority | Source | Example | Normalization |
| :---: | :--- | :--- | :--- |
| **1** | Explicit URL query parameter `?lang=` | `?lang=pl`, `?lang=es-mx`, `?lang=jp` | `normalizeLocale()` maps aliases (`jp -> ja`, `ua -> uk`, `no -> nb`, `iw -> he`, `zh -> zh-cn`, `en -> en-gb`, `fr -> fr-fr`, `es -> es-es`, `pt -> pt-br`) |
| **2** | Regional hub URL path `/<locale>/` | `/de/`, `/ar/`, `/zh-tw/` | Regex `^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)` matched against `LOCALE_META` / `ALIASES` |
| **3** | Saved user preference in `localStorage` | `entiu_global_prefs_v4.locale` | Persisted across visits when user chooses a language |
| **4** | Browser `navigator.languages` / `navigator.language` | `["fr-CA", "fr", "en"]` | Checks exact match, alias match, then base language subtag |
| **5** | Platform fallback default | `"en-gb"` | Only used if priorities 1–4 yield no supported locale |

---

## 3. Caching, Override Layer & Race Safety

- **Layer 1 — In-Memory Cache (`memCache[code]`):** Instant switching back to previously loaded locales within the tab.
- **Layer 2 — `sessionStorage` Cache (`entiu_dict_v42_<locale>`):** Version-checked against `_meta.version === "4.2.0"` so stale dictionaries auto-invalidate on release bumps.
- **Layer 3 — Network Fetch:** `resolveRootPrefix() + "locales/" + code + ".json?v=4.2.0"` — works identically at root (`/index.html`) and nested paths (`/products/*.html`, `/blog/*.html`, `/<locale>/index.html`).
- **Layer 4 — Local Admin Overrides (`entiu_dict_override_v42_<locale>`):** Merges live overrides via `setLocalOverride(locale, key, value)` alongside D1 `translation_overrides` API (`GET/PUT /api/admin/translations/:locale`).
- **Race-Condition Guard (`loadSeq`):** Monotonic sequence counter guarantees an earlier slow network response cannot overwrite a newer `setLocale()` call.

---

## 4. Interpolation, Pluralization, Numbers & Dates

| Helper API | Implementation | Notes |
| :--- | :--- | :--- |
| `t(key, vars)` | Replaces `{varName}` tokens; automatically injects live currency-formatted `{zip}`, `{turnkey}`, `{currency}`, `{count}` from `EntiuGlobalMatrix` | Re-runs automatically on `entiu:prefs` currency change events |
| `pluralRule(count)` | `new Intl.PluralRules(meta.bcp47).select(Number(count))` | Native CLDR categories (`zero`, `one`, `two`, `few`, `many`, `other`) for Polish, Arabic, Russian, Ukrainian, Czech, etc. |
| `formatNumber(num, opts)` | `new Intl.NumberFormat(meta.bcp47, opts)` | Locale-accurate grouping and decimal separators |
| `formatDate(dateVal, opts)` | `new Intl.DateTimeFormat(meta.bcp47, opts)` | Locale-accurate calendar formatting |

### DOM Binding Attributes (`applyDom(root)`)
- `data-t="key"` — Updates `textContent` (supports `data-t-vars='{"k":"v"}'` and `data-t-price-gbp="15"`).
- `data-t-placeholder="key"` — Updates form input `placeholder`.
- `data-t-aria="key"` — Updates `aria-label` for screen readers.
- `data-t-title="key"` — Updates `title` tooltip.
- `a[data-preserve-lang]` — Appends `?lang=<activeLocale>` to internal links so language context persists across navigation.

---

## 5. RTL Architecture (`css/rtl.css`)

Triggered dynamically when `meta.dir === "rtl"` (`ar`, `he`):
- Sets `<html lang="ar-AE" dir="rtl">` or `<html lang="he-IL" dir="rtl">` and loads `css/rtl.css?v=4.2.0` (removed cleanly when switching back to an LTR locale).
- Applies `direction: ltr; unicode-bidi: isolate;` to `[data-price-gbp]`, `code`, `.font-mono`, `mailto:` links, `input[type="email"|"url"|"tel"]`, and `.ltr-keep` so prices, SKUs (`ENTIU-AUTO-001`), URLs, and emails never reverse visually inside Arabic/Hebrew prose.
- Mirrors directional arrows (`.rtl-flip`, `svg[data-directional="true"]`), tables, fixed cookie consent bar (`#entiuConsentBar`), and floating cart drawer (`#entiuCartDrawerPanel`).

---

## 6. Supported 34 Locales & Dictionary Footprint

All **34** JSON files reside in `locales/` (sizes verified on disk: **13.9 KB** for `en-us.json`/`en-gb.json` up to **28.4 KB** for `th.json` due to UTF-8 multi-byte Thai encoding). `locales/manifest.json` registers `allowedBrandTerms` (brand names, payment logos, ISO currency codes, `@entiu.store` addresses) so automated translation QA gates distinguish intentional brand terms from untranslated English leakage.
