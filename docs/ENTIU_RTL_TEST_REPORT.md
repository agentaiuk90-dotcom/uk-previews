# ENTIU GLOBAL 4.2 — RTL TEST REPORT (ARABIC & HEBREW — SECTION 14)

- **Dedicated RTL Stylesheet:** `css/rtl.css` dynamically mounted on `ar` and `he` (unmounted on LTR locales).
- **Script Typography:** Dynamic Google Fonts `Noto Sans Arabic` & `Noto Sans Hebrew` loaded on demand.
- **Bidirectional Safety:** Prices, SKUs (`ENTIU-*`), emails (`hello@entiu.store`), and URLs isolated with `direction: ltr; unicode-bidi: isolate` (`.ltr-keep`). Directional SVG arrows mirrored via `transform: scaleX(-1)`.

| Locale | Storefront `dir` | Regional Hub `dir` | `css/rtl.css` Loaded | Overflow 1440px | Overflow 375px | Overflow 320px | Verdict |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ar` | `rtl` | `rtl` | `True` | `0px` | `0px` | `0px` | **PASS** |
| `he` | `rtl` | `rtl` | `True` | `0px` | `0px` | `0px` | **PASS** |
