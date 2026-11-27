# ENTIU PREMIUM DESIGN STANDARD 1.0

**Applies to:** All new templates produced under **ENTIU GLOBAL 4.0** (`templates/v4/`).

## 1. Mandatory Structural Requirements (Hard Gates)
Every independent ENTIU 4.0 template **MUST** satisfy ALL criteria below. Failure on any single item triggers an automatic `REJECTED` verdict in `tools/entiu_quality_gate.py`:

1. **Multipage Architecture (≥ 6 Real Pages):**
   - `index.html` (Home) + **minimum 5 dedicated business subpages** (e.g. `about.html`, `services.html`, `service-detail.html`, `gallery.html` or `pricing.html`, `booking.html`, `contact.html`).
   - Anchor links (`#section`), modals, tabs, 404, login, and legal pages **do NOT count** toward the 6-page minimum.
   - Each subpage must have its own unique `<title>`, `<meta name="description">`, `<h1>`, purposeful layout hierarchy, and working navigation to/from every other page.
2. **Zero Duplicate Layouts (`ENTIU UNIQUE DESIGN ENGINE`):**
   - Changing colors, fonts, logos, photos, or copy does **NOT** create a new template.
   - Every independent template must have a distinct normalized DOM skeleton, header/nav pattern, Hero composition, service/product grid architecture, and visual rhythm.
3. **Zero Reused Photography (`ENTIU GLOBAL ASSET REGISTRY`):**
   - Every independent template has its own exclusive set of images (minimum **8–12 unique images** per standard template).
   - Every image is tracked in `docs/asset_registry.json` by `asset_id`, `template_id`, `sha256`, `perceptual_hash`, `source`, and `commercial_zip_license`.
   - Zero duplicate SHA-256 or perceptual-hash collisions across independent templates.
4. **Honest Demo Labeling:**
   - Zero `Lorem Ipsum`.
   - Fictional demo brands, prices, team names, and sample testimonials are clearly marked as illustrative demo placeholders (`Demo Brand — Replace with your business details`).
   - No real trademarks, real private phone numbers (use reserved ranges like `+44 20 7946 0000` / `+1 555-0100` / `+48 22 000 00 00`), or fake third-party awards.
5. **Technical, Mobile & Accessibility Excellence:**
   - Zero JS console/page errors.
   - Zero broken images (`naturalWidth > 0`) and zero broken internal links.
   - Zero horizontal overflow across `320px`, `375px`, `768px`, `1280px`, `1440px`, `1920px`.
   - Respects `prefers-reduced-motion`, semantic HTML5 landmarks, WCAG 2.2 AA contrast.
6. **Complete ZIP & Documentation:**
   - Every template ships with `manifest.json`, `README.md` (installation, customization, license, form setup), and verified clean-environment preview.

## 2. Quality Gate Scoring Matrix (0–100, Minimum Pass: 90/100)

| Criterion | Max Points | Automated / Hybrid Verification |
| :--- | :---: | :--- |
| Layout Uniqueness (DOM & Visual Fingerprint) | 15 | `entiu_quality_gate.py` normalized DOM & layout hash |
| Visual Craft & Art Direction | 15 | Playwright desktop + mobile screenshots + visual review |
| Photography Quality & Zero Reuse | 15 | SHA-256 + dHash check against `asset_registry.json` |
| Typography & Color System | 10 | Font hierarchy, contrast, readability check |
| UX & Navigation | 10 | All internal links verified HTTP 200, active nav states |
| Subpage Depth & Variety (≥ 5 business subpages) | 10 | Distinct subpage DOM fingerprints & content depth |
| Mobile & Multi-Viewport Responsiveness | 10 | `320px`–`1920px` zero horizontal overflow check |
| Industry-Specific Functionality | 5 | Working quote/booking/menu/filter UI with clear demo state |
| Performance & Clean Assets | 5 | Fast load, lazy images, explicit dimensions |
| SEO & Accessibility | 5 | Unique `<title>`, `<meta>`, `<h1>`, `alt`, semantic landmarks |
| **TOTAL** | **100** | **Pass ≥ 90 / Flagship Collection ≥ 95** |
