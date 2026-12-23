# ENTIU GLOBAL 4.2 — Independent Opaque-Box E2E Test Suite (`tests/e2e_global_42/`)

Requirement-driven Playwright + HTTP/JSON verification suite for **ENTIU GLOBAL 4.2** (`ORIGINAL_REQUEST.md`, `PROJECT.md § Interface Contracts`, `TEST_INFRA.md`). Runs standalone on **Python 3.12** using `sync_playwright`, `requests`, and `beautifulsoup4` (no `pytest` installation required).

---

## Directory Layout (Milestones E2E-M1 & E2E-M2)

| File | Purpose |
|---|---|
| `__init__.py` | Package marker (`4.2.0`) |
| `constants.py` | 34 canonical R5 locales + aliases, 33 currencies + parity rates (`GBP->PLN = 5.3497`), `js_round()`, 7 Polish region labels, 6 sanctioned ISO-2 codes, 22 Sekcja 21 scenarios, 10 Sekcja 22 areas, prohibited terms |
| `local_servers.py` | `StaticStorefrontServer` (clean URLs + MIME types) and thread-safe `MockWorkerApiServer` (`/api/health`, `/api/geo`, `/api/currencies`, `/api/auth/*`, `/api/me`, `/api/checkout` with edge-sanction parity, `/api/tickets`, `/api/_mock/confirm_order`) |
| `harness.py` | `BrowserHarness`, `ManagedBrowserContext` (Playwright `context.route` proxy to `--api-url`, `navigator.languages` injection, console/page/HTTP error collectors, horizontal overflow helper), `TestResult`, `SuiteRunner` |
| `test_tier1_features.py` | **72 Tier 1 Feature Coverage tests** (`T1-F01-01`..`T1-F11-07`) across Features #1–#11 |
| `test_tier2_boundaries.py` | **67 Tier 2 Boundary & Corner Case tests** (`T2-F01-01`..`T2-F11-07`) across Features #1–#11 |
| `test_tier3_scenarios.py` | **32 Tier 3 tests**: 10 4-axis Pairwise cases (`T3-PW-01`..`T3-PW-10`) + all **22 Mandatory Sekcja 21 Scenarios** (`T3-S01`..`T3-S22`) |
| `test_tier4_journeys_matrix.py` | **8 Tier 4 suites**: 6 Real-World End-to-End Journeys (`T4-J01`..`T4-J06`), exhaustive **34×33 (`1,122`-cell) currency×locale matrix** + `/api/currencies` parity (`T4-M01`), and **34 static localized storefront audits** (`T4-M02`) |
| `scorer_96.py` | Independent **10-area `>= 96/100` Sekcja 22 rubric evaluator** (`A01`..`A10`) with 5 zero-tolerance hard defect gates (`G01`..`G05`) and tier coverage enforcement |
| `capture_screenshots.py` | Automated Desktop (`1440×900`), Tablet (`768×1024`), and Mobile (`375×812`) screenshot capture helper (`6` scenes × `3` viewports = `18` targets) emitting `screenshots_manifest.json` |
| `run_e2e.py` | Unified standalone CLI runner (`--tier`, `--base-url`, `--api-url`, `--dry-run`, `--score`, `--screenshots-dir`, `--report-json`, `--report-md`, `--timeout-ms`) |
| `README.md` | This guide |

**Total Discovered Suite:** `179` specs (`72` Tier 1 + `67` Tier 2 + `32` Tier 3 + `8` Tier 4, including `1,122` matrix cells and `34` storefront audits).

---

## Running the Suite

### 1. Dry-Run Discovery (Syntax, Imports & Test Count)
```powershell
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/run_e2e.py --tier all --dry-run --score
```
Discovers all **179 tests** across Tiers 1–4, emits `NOT_RUN` (and `0.0/100` rubric diagnostic), and exits `0`.

### 2. Full Local Run with 96/100 Rubric Scoring & Screenshots
Omitting `--base-url` and `--api-url` automatically starts an ephemeral `StaticStorefrontServer` serving the repo root and a `MockWorkerApiServer` on `127.0.0.1:0` with Playwright route interception for `https://entiu-global-api.agentaiuk90.workers.dev/**`:
```powershell
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/run_e2e.py --tier all --score --screenshots-dir docs/screenshots --report-json report_all.json --report-md report_all.md
```

Individual tiers or standalone helpers:
```powershell
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/run_e2e.py --tier 1 2 --report-json report_t12.json
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/run_e2e.py --tier 3 --report-json report_t3.json
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/run_e2e.py --tier 4 --score --report-json report_t4.json
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/scorer_96.py --input report_all.json --out-json score_96.json --out-md score_96.md
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/capture_screenshots.py --out-dir docs/screenshots
```

### 3. Live Production Verification (Read-Only Safe Mode)
```powershell
C:\Users\Agatka\AppData\Local\Programs\Python\Python312\python.exe tests/e2e_global_42/run_e2e.py --tier all --score --base-url https://entiu.store --api-url https://entiu-global-api.agentaiuk90.workers.dev
```
When `--api-url` targets the live Cloudflare Worker, mutating checkout/ticket/account-creation tests automatically guard production D1/Stripe with `SKIP` while read-only `/api/geo`, `/api/currencies`, `/api/health`, SEO, dictionary, and storefront checks execute against live production.

---

## Sekcja 22 `>= 96/100` Rubric (`scorer_96.py`)

- **10 Quality Areas (`A01`..`A10`):** Country Selection, Language Selection, Currency Selection, Auto Region Detection, Regional URLs, Preference Persistence, Selector Responsiveness, International SEO, All 34 Language Versions, Checkout Localization.
- **Tier Weights:** Tier 1 = `1.0`, Tier 2 = `1.0`, Tier 3 = `1.5`, Tier 4 = `2.0`.
- **5 Zero-Tolerance Hard Defect Gates (`<= 85.0` cap on affected areas):**
  - `G01_no_uncontrolled_changes`
  - `G02_no_english_fallbacks`
  - `G03_no_broken_urls`
  - `G04_no_lost_carts`
  - `G05_no_critical_errors_or_leaks` (also trips on any `ERROR` status anywhere)
- **Tier Coverage Gate:** Missing any of Tiers 1–4 caps all areas at `25.0 * len(tiers_present)` (`0.0/100` on `--dry-run`, `<= 25/100` for single-tier runs).

---

## Honest Exit-Code & Baseline Semantics (R7)

- Unbuilt M3/M4 features (e.g., canonical `/pt/`, `/no/`, localized `/pl/`..`/th/` subpaths, `region-engine.js` & `cart.js` wiring on regional trees and `products/*.html`, `sitemap_index.xml`, `llms.txt`, `_redirects`) **honestly report `FAIL`** (and `captured: false` in `screenshots_manifest.json`) with `0` `ERROR`s.
- `run_e2e.py` exits `0` **only** when:
  1. `--dry-run` succeeds (emitting `NOT_RUN` for suite discovery health), OR
  2. Every executed test in the selected tier(s) passes (`0` `FAIL`, `0` `ERROR`, `0` `NOT_RUN`, and `0` `SKIP` in local mode), AND `--score` (if requested) has `overall_passed == True` (`>= 96/100` across all 10 areas with all 4 tiers present and 0 hard gates tripped), AND `--screenshots-dir` (if requested) captures all 18 targets cleanly.
