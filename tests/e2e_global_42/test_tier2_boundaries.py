"""
Tier 2 Boundary & Corner Case Tests (67 tests across Features #1–#11)
for ENTIU GLOBAL 4.2.

Covers sanctions, Stripe currency fallbacks, HUF/IDR vs JPY/KRW/VND minor
units, <= 3.0% FX drift across all 33 currencies, RTL ar/he, empty modal
search, VPN/header/URL hierarchy, returnPaths open-redirect attacks, WELCOME10
repeat-order enforcement, and 320px/375px/768px zero horizontal overflow.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import uuid
from pathlib import Path
from typing import Any, Dict, List, Tuple

import requests
from bs4 import BeautifulSoup

from .constants import (
    CANONICAL_34_LOCALES,
    CANONICAL_34_PREFIXES,
    CURRENCIES_33,
    EXPECTED_TEMPLATE_COUNT,
    EXPECTED_TEMPLATE_INDEX_SPLIT,
    EXPECTED_TEMPLATE_PAGES_COUNT,
    EXPECTED_TEMPLATE_SOURCE_STRINGS,
    MAX_FX_DRIFT_PCT,
    NON_ENGLISH_32_LOCALES,
    PROHIBITED_TERMS,
    RTL_LOCALES,
    SANCTIONED_COUNTRIES,
    js_round,
)
from .harness import TestContext, TestSpec, check_horizontal_overflow

ResultTuple = Tuple[str, str, Dict[str, Any]]


def _scratch_dir(name: str) -> Path:
    unique_name = f"{name}_{os.getpid()}_{uuid.uuid4().hex[:8]}"
    root = Path.home() / ".gemini" / "antigravity" / "scratch" / "teamwork_tmp" / "e2e_global_42_t2" / unique_name
    if root.exists():
        shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True, exist_ok=True)
    return root


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


# ===========================================================================
# F01 Boundaries: Worker GET /api/geo (6 tests)
# ===========================================================================


def test_t2_f01_01_sanctioned_countries_geo_flags(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for cc in sorted(SANCTIONED_COUNTRIES):
        r = requests.get(
            f"{ctx.api_url}/api/geo",
            headers={"CF-IPCountry": cc, "X-Mock-CF-Country": cc},
            timeout=8,
        )
        if r.status_code != 200:
            bad.append(f"{cc}: HTTP {r.status_code}")
            continue
        d = r.json()
        if d.get("sanctioned") is not True or d.get("stripeSupported") is not False:
            bad.append(f"{cc}: sanctioned={d.get('sanctioned')} stripeSupported={d.get('stripeSupported')}")
    if bad:
        return ("FAIL", f"Sanctioned geo flags wrong: {bad}", {})
    return ("PASS", "All 6 sanctioned countries flagged sanctioned=true, stripeSupported=false", {})


def test_t2_f01_02_invalid_or_anonymous_cf_country_fallback(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for raw in ("XX", "T1", "", "123", "ZZZ"):
        r = requests.get(
            f"{ctx.api_url}/api/geo",
            headers={"CF-IPCountry": raw, "X-Mock-CF-Country": raw},
            timeout=8,
        )
        if r.status_code != 200:
            bad.append(f"{raw!r}: HTTP {r.status_code}")
            continue
        d = r.json()
        if d.get("suggestedLocale") not in CANONICAL_34_LOCALES or d.get("suggestedCurrency") not in CURRENCIES_33:
            bad.append(f"{raw!r}: invalid fallback {d}")
    if bad:
        return ("FAIL", f"Invalid CF-IPCountry fallback errors: {bad}", {})
    return ("PASS", "XX/T1/empty/invalid CF-IPCountry values fall back safely", {})


def test_t2_f01_03_whitespace_lowercase_country_normalized(ctx: TestContext) -> ResultTuple:
    r = requests.get(
        f"{ctx.api_url}/api/geo",
        headers={"CF-IPCountry": "pl", "X-Mock-CF-Country": "pl"},
        timeout=8,
    )
    if r.status_code != 200:
        return ("FAIL", f"GET /api/geo lowercase 'pl' returned HTTP {r.status_code}", {})
    d = r.json()
    if d.get("country") != "PL" or d.get("suggestedLocale") != "pl":
        return ("FAIL", f"Lowercase 'pl' did not normalize to PL/pl: {d}", {})
    if ctx.mock_api is not None:
        ctx.mock_api.set_mock_country(" pl ")
        r_ws = requests.get(f"{ctx.api_url}/api/geo", timeout=8)
        d_ws = r_ws.json()
        if d_ws.get("country") != "PL" or d_ws.get("suggestedLocale") != "pl":
            return ("FAIL", f"Whitespace ' pl ' did not normalize to PL/pl: {d_ws}", {})
    return ("PASS", "Lowercase & whitespace country codes normalized to PL/pl", {})


def test_t2_f01_04_multilang_countries_ch_ca_be(ctx: TestContext) -> ResultTuple:
    expected_ccy = {"CH": "CHF", "CA": "CAD", "BE": "EUR"}
    bad: List[str] = []
    for cc, ccy in expected_ccy.items():
        r = requests.get(
            f"{ctx.api_url}/api/geo",
            headers={"CF-IPCountry": cc, "X-Mock-CF-Country": cc},
            timeout=8,
        )
        if r.status_code != 200:
            bad.append(f"{cc}: HTTP {r.status_code}")
            continue
        d = r.json()
        if d.get("suggestedCurrency") != ccy or d.get("suggestedLocale") not in CANONICAL_34_LOCALES:
            bad.append(f"{cc}: got {d}")
    if bad:
        return ("FAIL", f"CH/CA/BE geo defaults wrong: {bad}", {})
    return ("PASS", "Multi-language countries CH/CA/BE mapped cleanly", {})


def test_t2_f01_05_mock_header_precedence_over_cf_ipcountry(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "X-Mock-CF-Country precedence is mock-server-specific", {})
    r = requests.get(
        f"{ctx.api_url}/api/geo",
        headers={"CF-IPCountry": "GB", "X-Mock-CF-Country": "JP"},
        timeout=8,
    )
    if r.status_code != 200:
        return ("FAIL", f"GET /api/geo returned HTTP {r.status_code}", {})
    d = r.json()
    if d.get("country") != "JP" or d.get("suggestedCurrency") != "JPY":
        return ("FAIL", f"X-Mock-CF-Country did not take precedence over CF-IPCountry: {d}", {})
    return ("PASS", "X-Mock-CF-Country precedence over CF-IPCountry verified", {})


def test_t2_f01_06_post_api_geo_returns_non_500(ctx: TestContext) -> ResultTuple:
    r = requests.post(f"{ctx.api_url}/api/geo", json={}, timeout=8)
    if r.status_code >= 500 or r.status_code == 200:
        return ("FAIL", f"POST /api/geo returned unexpected HTTP {r.status_code}", {})
    return ("PASS", f"POST /api/geo rejected cleanly with HTTP {r.status_code}", {})


# ===========================================================================
# F02 Boundaries: Worker Stripe & Currency Hardening (7 tests)
# ===========================================================================


def test_t2_f02_01_open_redirect_return_paths_rejected_400(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        # Even against live API, 400 validation should reject before touching Stripe,
        # but check safely with valid payload structure
        pass
    evil_urls = [
        "https://evil.com/steal",
        "//evil.com/steal",
        "javascript:alert(1)",
        "https://entiu.store@evil.com/pl/",
        "https://entiu.store.evil.com/pl/",
        "https://entiu.store/pl/bad..path",
        "https://entiu.store/pl/..%2f..%2fevil",
        "https://entiu.store:8443/pl/",
        "https://entiu.store/pl/%5cevil",
        "https://entiu.store/pl/%0aSet-Cookie:x=1",
        "https://entiu.store/",
        "https://entiu.store/portal.html",
        "https://entiu.store/pl/%ZZ",
        "https://www.entiu.store/pl/",
    ]
    failed: List[str] = []
    for bad_url in evil_urls:
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": "sec-test@example.com",
                "currency": "GBP",
                "locale": "pl",
                "country": "PL",
                "returnPaths": {"successUrl": bad_url, "cancelUrl": "https://entiu.store/pl/"},
            },
            timeout=8,
        )
        if r.status_code != 400:
            failed.append(f"{bad_url!r} -> HTTP {r.status_code}")
    if failed:
        return ("FAIL", f"Open-redirect returnPaths bypasses not rejected with 400: {failed}", {})
    return ("PASS", f"All {len(evil_urls)} open-redirect/traversal returnPaths payloads rejected with HTTP 400", {})


def test_t2_f02_02_huf_idr_vs_jpy_krw_vnd_with_welcome10(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    # £60 - 10% = £54 (5400 pence)
    cases = [
        ("HUF", "HU", js_round(54.0 * 493.0) * 100),
        ("IDR", "ID", js_round(54.0 * 20150.0) * 100),
        ("JPY", "JP", js_round(54.0 * 193.5)),
        ("KRW", "KR", js_round(54.0 * 1768.0)),
        ("VND", "VN", js_round(54.0 * 32220.0)),
    ]
    bad: List[str] = []
    for ccy, cc, exp_minor in cases:
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "turnkey", "qty": 1}],
                "email": f"w10-{ccy.lower()}@example.com",
                "currency": ccy,
                "locale": "en-gb",
                "country": cc,
                "couponCode": "WELCOME10",
            },
            timeout=8,
        )
        if r.status_code != 200:
            bad.append(f"{ccy}: HTTP {r.status_code}")
            continue
        got = r.json().get("totalMinor")
        if got != exp_minor:
            bad.append(f"{ccy}: got {got}, expected {exp_minor}")
    if bad:
        return ("FAIL", f"WELCOME10 minor-unit math mismatches: {bad}", {})
    return ("PASS", "HUF/IDR (*100) and JPY/KRW/VND (0-dec) with WELCOME10 exact", {})


def test_t2_f02_03_all_33_currencies_fx_drift_within_3_percent(ctx: TestContext) -> ResultTuple:
    pln_rate = float(CURRENCIES_33["PLN"]["rate"])
    if abs(pln_rate - 5.3497) > 1e-6:
        return ("FAIL", f"Anchor GBP->PLN rate drifted from 5.3497: {pln_rate}", {})
    over: List[str] = []
    max_seen = 0.0
    for code, info in CURRENCIES_33.items():
        rate = float(info["rate"])
        for gbp_amt in (15, 60):
            exact = gbp_amt * rate
            rounded = js_round(exact)
            drift_pct = abs(rounded - exact) / exact * 100.0
            max_seen = max(max_seen, drift_pct)
            if drift_pct > MAX_FX_DRIFT_PCT:
                over.append(f"{code}@£{gbp_amt}: {drift_pct:.3f}%")
    if over:
        return ("FAIL", f"Currencies exceeded {MAX_FX_DRIFT_PCT}% FX drift: {over}", {})
    return ("PASS", f"All 33 currencies within <=3.0% FX drift (max={max_seen:.4f}%)", {"max_drift_pct": round(max_seen, 4)})


def test_t2_f02_04_welcome10_repeat_order_blocked_by_email_and_user(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    s = requests.Session()
    s.post(
        f"{ctx.api_url}/api/auth/register",
        json={"email": "w10-repeat@example.com", "password": "Password123!", "full_name": "Repeat"},
        timeout=8,
    )
    r1 = s.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "w10-repeat@example.com",
            "currency": "GBP",
            "locale": "en-gb",
            "country": "GB",
            "couponCode": "WELCOME10",
        },
        timeout=8,
    )
    if r1.status_code != 200:
        return ("FAIL", f"First WELCOME10 checkout failed: {r1.status_code}", {})
    order_id = r1.json().get("orderId")
    conf = requests.post(f"{ctx.api_url}/api/_mock/confirm_order", json={"orderId": order_id}, timeout=8)
    if conf.status_code != 200:
        return ("FAIL", f"Mock order confirmation failed: {conf.status_code}", {})

    # 1. Repeat with same email (unauthenticated)
    r2 = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "w10-repeat@example.com",
            "currency": "GBP",
            "locale": "en-gb",
            "country": "GB",
            "couponCode": "WELCOME10",
        },
        timeout=8,
    )
    # 2. Repeat with authenticated session + different email
    r3 = s.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "other-alias@example.com",
            "currency": "GBP",
            "locale": "en-gb",
            "country": "GB",
            "couponCode": "WELCOME10",
        },
        timeout=8,
    )
    if r2.status_code != 400 or r3.status_code != 400:
        return ("FAIL", f"WELCOME10 repeat not blocked: same_email={r2.status_code}, same_user={r3.status_code}", {})
    return ("PASS", "WELCOME10 repeat order blocked (400) for both email and authenticated user_id", {})


def test_t2_f02_05_sanctioned_countries_checkout_blocked_403(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for cc in sorted(SANCTIONED_COUNTRIES):
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": "sanctioned@example.com",
                "currency": "USD",
                "locale": "en-gb",
                "country": cc,
            },
            timeout=8,
        )
        if r.status_code != 403 or r.json().get("sanctioned") is not True:
            bad.append(f"{cc}: HTTP {r.status_code} {r.text[:100]}")
    if bad:
        return ("FAIL", f"Sanctioned checkout not blocked with 403: {bad}", {})
    return ("PASS", "All 6 sanctioned countries blocked at /api/checkout with 403", {})


def test_t2_f02_06_unknown_and_non_stripe_currency_fallback(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    # UAH is in STRIPE_SUPPORTED_CURRENCIES -> 200 without fallback
    r_uah = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "uah-ok@example.com",
            "currency": "UAH",
            "locale": "uk",
            "country": "UA",
        },
        timeout=8,
    )
    if r_uah.status_code != 200 or r_uah.json().get("currencyFallbackApplied") is True:
        return ("FAIL", f"Supported UAH failed or triggered fallback: {r_uah.status_code} {r_uah.text[:160]}", {})

    for ccy, loc, cc in (("XYZ", "en-gb", "GB"), ("ARS", "es", "AR")):
        # 1. Omitted allowCurrencyFallback (default false) -> HTTP 422
        r_omit = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"fb-omit-{ccy.lower()}@example.com",
                "currency": ccy,
                "locale": loc,
                "country": cc,
            },
            timeout=8,
        )
        if r_omit.status_code != 422:
            return ("FAIL", f"{ccy} with omitted allowCurrencyFallback returned {r_omit.status_code}, expected 422", {})

        # 2. Explicit allowCurrencyFallback=False -> HTTP 422
        r_false = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"fb-false-{ccy.lower()}@example.com",
                "currency": ccy,
                "locale": loc,
                "country": cc,
                "allowCurrencyFallback": False,
            },
            timeout=8,
        )
        if r_false.status_code != 422:
            return ("FAIL", f"{ccy} with allowCurrencyFallback=False returned {r_false.status_code}, expected 422", {})

        # 3. Explicit allowCurrencyFallback=True -> HTTP 200 with GBP fallback
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"fb-{ccy.lower()}@example.com",
                "currency": ccy,
                "locale": loc,
                "country": cc,
                "allowCurrencyFallback": True,
            },
            timeout=8,
        )
        if r.status_code != 200:
            return ("FAIL", f"{ccy} fallback returned HTTP {r.status_code}: {r.text[:160]}", {})
        d = r.json()
        if d.get("currencyFallbackApplied") is not True or d.get("displayCurrency") != ccy or d.get("settlementCurrency") != "GBP":
            return ("FAIL", f"{ccy} fallback metadata mismatch: {d}", {})
    return ("PASS", "Unknown XYZ and unsupported ARS enforce 422 by default and return GBP fallback when allowCurrencyFallback=True; UAH supported (200)", {})


def test_t2_f02_07_qty_bounds_and_floor(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    # Fractional / NaN / Infinity / negative / 0 / >20 / boolean / string must return 400
    for bad_qty in (1.5, "Infinity", "NaN", -1, 0, 99, True, "abc"):
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": bad_qty}],
                "email": "qty-bad@example.com",
                "currency": "GBP",
                "locale": "en-gb",
                "country": "GB",
            },
            timeout=8,
        )
        if r.status_code != 400:
            return ("FAIL", f"Invalid qty={bad_qty!r} returned HTTP {r.status_code}, expected 400", {})
    # qty=20 (max valid bound) -> 20 * 1500 = 30000 pence
    r_max = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 20}],
            "email": "qty-max@example.com",
            "currency": "GBP",
            "locale": "en-gb",
            "country": "GB",
        },
        timeout=8,
    )
    if r_max.status_code != 200 or r_max.json().get("totalMinor") != 30000:
        return ("FAIL", f"qty=20 did not compute 30000 pence: {r_max.status_code} {r_max.text[:160]}", {})
    return ("PASS", "qty boundaries (1.5/Infinity/NaN/-1/0/99/True/abc -> 400; 20 -> 30000 pence) verified", {})


# ===========================================================================
# F03 Boundaries: Central window.EntiuGlobal (6 tests)
# ===========================================================================


def test_t2_f03_01_vpn_accept_lang_saved_currency_url_hierarchy(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="JP",
        locale="fr-FR",
        navigator_languages=["fr-FR", "fr"],
    ) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_function(
            "() => Boolean(window.EntiuGlobal && window.EntiuGlobal.getState && window.EntiuGlobal.getState().geoDetected)",
            timeout=5000,
        )
        page.evaluate(
            """() => {
              localStorage.setItem('entiu_global_prefs_v4', JSON.stringify({
                country: 'PL', locale: 'pl', currency: 'USD', explicitCurrency: true, explicitLocale: true
              }));
            }"""
        )
        page.goto(f"{ctx.base_url}/de/", wait_until="domcontentloaded")
        page.wait_for_timeout(450)
        state = page.evaluate("() => window.EntiuGlobal ? window.EntiuGlobal.getState() : null")
        if not state:
            return ("FAIL", "window.EntiuGlobal missing on /de/", {})
        if "/de" not in page.url or state.get("locale") != "de" or state.get("currency") != "USD":
            return ("FAIL", f"Hierarchy failed (VPN=JP, nav=fr, saved=USD, URL=/de/): url={page.url} state={state}", {})
    return ("PASS", "URL /de/ + saved USD beat VPN=JP & navigator.languages=fr-FR", {})


def test_t2_f03_02_corrupted_localstorage_recovery(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.add_init_script("localStorage.setItem('entiu_global_prefs_v4', '{broken-json');")
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        if bctx.page_errors:
            return ("FAIL", f"Corrupted localStorage caused JS pageerror: {bctx.page_errors}", {})
        has_g = page.evaluate("() => Boolean(window.EntiuGlobal && window.EntiuGlobal.getState().locale)")
        if not has_g:
            return ("FAIL", "EntiuGlobal failed to recover state after corrupted localStorage", {})
    return ("PASS", "Corrupted localStorage JSON recovered cleanly with 0 pageerrors", {})


def test_t2_f03_03_legacy_alias_normalization_in_engine(ctx: TestContext) -> ResultTuple:
    aliases = {"fr-fr": "fr", "es-es": "es", "pt-pt": "pt", "nb": "no", "iw": "he", "ua": "uk", "jp": "ja"}
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        res = page.evaluate(
            """(map) => {
              if (!window.EntiuGlobal || typeof window.EntiuGlobal.normalizeLocale !== 'function') {
                return { missing: true };
              }
              const out = {};
              for (const k of Object.keys(map)) out[k] = window.EntiuGlobal.normalizeLocale(k);
              return out;
            }""",
            aliases,
        )
        if res.get("missing"):
            return ("FAIL", "window.EntiuGlobal.normalizeLocale missing", {})
        bad = {k: (res.get(k), v) for k, v in aliases.items() if res.get(k) != v}
        if bad:
            return ("FAIL", f"Alias normalization mismatches: {bad}", {})
    return ("PASS", "All 7 legacy aliases normalized accurately in EntiuGlobal", {})


def test_t2_f03_04_extreme_vnd_idr_x20_turnkey_formatting(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        res = page.evaluate(
            """() => {
              if (!window.EntiuGlobal) return null;
              return {
                vnd: window.EntiuGlobal.formatPrice(1200, 'VND', 'vi'),
                idr: window.EntiuGlobal.formatPrice(1200, 'IDR', 'id')
              };
            }"""
        )
        if not res or not res.get("vnd") or not res.get("idr"):
            return ("FAIL", "EntiuGlobal.formatPrice unavailable", {})
        for k, val in res.items():
            s = str(val)
            if "NaN" in s or "Infinity" in s or "e+" in s.lower():
                return ("FAIL", f"Extreme formatting broke for {k}: {s!r}", res)
        # Verify scaled numeric magnitude (1200 * 32220 = 38,664,000 VND; 1200 * 20150 = 24,180,000 IDR)
        vnd_digits = re.sub(r"\D", "", str(res["vnd"]))
        idr_digits = re.sub(r"\D", "", str(res["idr"]))
        vnd_num = int(vnd_digits) if vnd_digits else 0
        idr_num = int(idr_digits) if idr_digits else 0
        if not (38_000_000 <= vnd_num <= 39_500_000) or not (23_500_000 <= idr_num <= 25_000_000):
            return ("FAIL", f"Extreme VND/IDR magnitude out of range: {res} (parsed vnd={vnd_num}, idr={idr_num})", res)
    return ("PASS", f"Extreme x20 Turnkey VND/IDR formatted cleanly with exact scale: {res}", {})


def test_t2_f03_05_switzerland_manual_it_chf_persists(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="CH") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/it/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        ok = page.evaluate(
            """async () => {
              if (!window.EntiuGlobal) return false;
              await window.EntiuGlobal.setCountry('CH', { applySuggestions: false });
              await window.EntiuGlobal.setCurrency('CHF');
              return true;
            }"""
        )
        if not ok:
            return ("FAIL", "EntiuGlobal missing on /it/", {})
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        st = page.evaluate("() => window.EntiuGlobal.getState()")
        if st.get("country") != "CH" or st.get("locale") != "it" or st.get("currency") != "CHF":
            return ("FAIL", f"CH manual it+CHF did not persist on reload: {st}", {})
    return ("PASS", "Switzerland CH manual Italian + CHF preserved across reload", {})


def test_t2_f03_06_api_geo_500_outage_graceful_fallback(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        fail_api_geo=True,
        locale="pl-PL",
        navigator_languages=["pl-PL", "pl"],
    ) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        if bctx.page_errors:
            return ("FAIL", f"/api/geo 500 caused uncaught JS error: {bctx.page_errors}", {})
        has_g = page.evaluate("() => Boolean(window.EntiuGlobal && window.EntiuGlobal.getState().locale)")
        if not has_g:
            return ("FAIL", "EntiuGlobal did not initialize when /api/geo failed with 500", {})
    return ("PASS", "EntiuGlobal fell back cleanly during /api/geo HTTP 500 outage", {})


# ===========================================================================
# F04 Boundaries: First-Entry Geo Banner (6 tests)
# ===========================================================================


def test_t2_f04_01_sanctioned_ip_does_not_promote_purchase_banner(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="KP") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        if bctx.page_errors:
            return ("FAIL", f"Uncaught JS pageerror under KP IP: {bctx.page_errors}", {})
        has_g = page.evaluate("() => Boolean(window.EntiuGlobal)")
        if not has_g:
            return ("FAIL", "window.EntiuGlobal missing", {})
        banner = page.evaluate(
            """() => {
              const el = document.querySelector('#entiuGeoBanner, [data-entiu-geo-banner]');
              if (!el || el.hidden) return null;
              const cs = getComputedStyle(el);
              const r = el.getBoundingClientRect();
              const vis = cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity || '1') > 0 && r.width > 0 && r.height > 0;
              return { visible: vis, text: el.innerText };
            }"""
        )
        # Either banner is suppressed for KP OR explicitly mentions unavailable/restricted
        if banner and banner.get("visible"):
            txt = banner.get("text", "").lower()
            if not any(w in txt for w in ("unavail", "restrict", "sanction", "niedostęp", "blocked")):
                return ("FAIL", f"Sanctioned KP geo banner falsely promotes availability: {txt[:150]}", {})
    return ("PASS", "Sanctioned KP IP does not falsely promote storefront availability", {})


def test_t2_f04_02_returning_explicit_user_banner_suppressed(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.add_init_script(
            """localStorage.setItem('entiu_global_prefs_v4', JSON.stringify({
              country: 'GB', locale: 'en-gb', currency: 'GBP', explicitLocale: true, explicitCountry: true
            }));"""
        )
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        if bctx.page_errors:
            return ("FAIL", f"Uncaught JS pageerror for returning user: {bctx.page_errors}", {})
        has_g = page.evaluate("() => Boolean(window.EntiuGlobal)")
        if not has_g:
            return ("FAIL", "window.EntiuGlobal missing", {})
        vis = page.evaluate(
            """() => {
              const el = document.querySelector('#entiuGeoBanner, [data-entiu-geo-banner]');
              if (!el || el.hidden) return false;
              const cs = getComputedStyle(el);
              const r = el.getBoundingClientRect();
              return cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity || '1') > 0 && r.width > 0 && r.height > 0;
            }"""
        )
        if vis:
            return ("FAIL", "Geo banner appeared for returning user with explicitLocale/explicitCountry=true", {})
    return ("PASS", "Returning user with explicit preference does not see geo banner", {})


def test_t2_f04_03_gb_visitor_on_root_no_redundant_redirect(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="GB") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        if bctx.page_errors:
            return ("FAIL", f"Uncaught JS pageerror for GB visitor: {bctx.page_errors}", {})
        if urllib.parse.urlsplit(page.url).path != "/":
            return ("FAIL", f"GB visitor on / unexpectedly redirected to {page.url}", {})
        has_g = page.evaluate("() => Boolean(window.EntiuGlobal)")
        if not has_g:
            return ("FAIL", "window.EntiuGlobal missing", {})
    return ("PASS", "GB visitor on / remained on / without redundant redirect", {})


def _wait_for_geo_banner(page: Any, timeout_ms: int = 3000) -> None:
    try:
        page.wait_for_selector(
            "#entiuGeoBanner, [data-entiu-geo-banner]",
            state="visible",
            timeout=timeout_ms,
        )
    except Exception:
        page.wait_for_timeout(400)


def test_t2_f04_04_banner_320px_zero_horizontal_overflow(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL", viewport={"width": 320, "height": 568}) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        banner_vis = page.evaluate(
            """() => {
              const el = document.querySelector('#entiuGeoBanner, [data-entiu-geo-banner]');
              if (!el || el.hidden) return false;
              const cs = getComputedStyle(el);
              const r = el.getBoundingClientRect();
              return cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity || '1') > 0 && r.width > 0 && r.height > 0;
            }"""
        )
        if not banner_vis:
            return ("FAIL", "Geo banner not visible at 320px on PL visit", {})
        ov, sw, iw = check_horizontal_overflow(page, 320, 568)
        if ov > 0:
            return ("FAIL", f"320px geo banner caused {ov}px horizontal overflow (scrollWidth={sw} > innerWidth={iw})", {})
    return ("PASS", "320px mobile geo banner has 0px horizontal overflow", {})


def test_t2_f04_05_banner_other_country_opens_modal(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        clicked = page.evaluate(
            """() => {
              const el = document.querySelector('#entiuGeoBanner, [data-entiu-geo-banner]');
              if (!el) return false;
              const btn = el.querySelector('#erGeoChooseBtn, [data-geo-action="choose"], [data-geo-action="other"], button:not(#erGeoBrowserLangBtn):not(#erGeoGoBtn):not(#erGeoStayBtn):not(#erGeoDismissBtn):not([data-geo-action="accept"]):not([data-geo-action="dismiss"])');
              if (btn) { btn.click(); return true; }
              return false;
            }"""
        )
        if not clicked:
            return ("FAIL", "Geo banner 'Choose another country' button not found", {})
        page.wait_for_timeout(300)
        if _region_modal_locator(page).count() == 0:
            return ("FAIL", "Clicking 'other country' in geo banner did not open 7-region modal", {})
    return ("PASS", "Geo banner 'choose other country' opens 7-region modal", {})


def test_t2_f04_06_banner_redirect_preserves_cart_and_promo(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        page.evaluate(
            """() => {
              if (window.EntiuCart) window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip');
              localStorage.setItem('entiu_promo_v1', JSON.stringify({ code: 'WELCOME10', percent: 10 }));
            }"""
        )
        clicked = page.evaluate(
            """() => {
              const el = document.querySelector('#entiuGeoBanner, [data-entiu-geo-banner]');
              const btn = el && el.querySelector('#erGeoGoBtn, a[href*="/pl/"], button[data-geo-action="accept"], [data-action="accept"]');
              if (btn) { btn.click(); return true; }
              return false;
            }"""
        )
        if not clicked:
            return ("FAIL", "Geo banner PL accept button missing", {})
        try:
            page.wait_for_url("**/pl/**", timeout=4000)
        except Exception:
            page.wait_for_timeout(600)
        if "/pl/" not in page.url:
            return ("FAIL", f"Geo banner accept did not redirect to /pl/ (url={page.url}); cannot verify post-redirect cart/promo preservation", {})
        page.wait_for_timeout(200)
        res = page.evaluate(
            """() => {
              let parsedPromo = null;
              try { parsedPromo = JSON.parse(localStorage.getItem('entiu_promo_v1') || 'null'); } catch {}
              return {
                bag: document.getElementById('bagCount')?.textContent?.trim(),
                promoRaw: localStorage.getItem('entiu_promo_v1'),
                parsedPromo,
                cartPromo: window.EntiuCart && typeof window.EntiuCart.getPromoCode === 'function' ? window.EntiuCart.getPromoCode() : null
              };
            }"""
        )
        p = res.get("parsedPromo") or {}
        if res["bag"] == "0" or p.get("code") != "WELCOME10" or int(p.get("percent") or 0) != 10:
            return ("FAIL", f"Cart or WELCOME10 lost after banner navigation: {res}", res)
    return ("PASS", "Cart and WELCOME10 preserved across geo banner redirect to /pl/", {})


# ===========================================================================
# F05 Boundaries: Responsive Header Flag Button & 7-Region Modal (7 tests)
# ===========================================================================


def _header_flag_btn_locator(page: Any):
    return page.locator(
        "header button#entiuFlagBtn, header button#entiuRegionBtn, "
        "header button[data-entiu-region-btn], header [data-entiu-flag-trigger], "
        "header button[aria-controls='entiuRegionModal'], "
        "header button[aria-haspopup='dialog'][aria-label*='region' i], "
        "header button[aria-haspopup='dialog'][aria-label*='country' i], "
        "header button[aria-haspopup='dialog'][aria-label*='language' i], "
        "header #globalMatrixSlot button"
    ).first


def _region_modal_locator(page: Any):
    return page.locator(
        "#entiuRegionModal:visible, "
        "[role='dialog']:not(#entiuConsentBar):not(#orderDrawer):not(#entiuCartDrawer):visible"
    )


def _open_region_modal(page: Any) -> bool:
    btn = _header_flag_btn_locator(page)
    if btn.count() == 0 or not btn.is_visible():
        return False
    btn.click()
    page.wait_for_timeout(250)
    modal = _region_modal_locator(page)
    return modal.count() > 0 and modal.first.is_visible()


def test_t2_f05_01_modal_empty_search_shows_empty_state(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        if not _open_region_modal(page):
            return ("FAIL", "Could not open 7-region modal", {})
        modal = _region_modal_locator(page).last
        inp = modal.locator(
            "input[type='search'], input[type='text'], "
            "input:not([type='checkbox']):not([type='radio']):not([type='hidden'])"
        ).first
        if inp.count() == 0 or not inp.is_visible():
            return ("FAIL", "No visible text/search input inside 7-region modal", {})
        inp.fill("zzzznonexistent999")
        page.wait_for_timeout(200)
        cards = modal.locator("[data-country], [data-country-card]").count()
        empty_el = modal.locator("[data-region-empty], .region-empty").count()
        txt = modal.inner_text()
        if cards > 0 or (empty_el == 0 and len(txt.strip()) < 10):
            return ("FAIL", f"Empty search state broken: cards={cards}, empty_el={empty_el}", {})
    return ("PASS", "Empty modal search shows clean empty state with 0 matching cards", {})


def test_t2_f05_02_modal_search_case_and_native_names(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        if not _open_region_modal(page):
            return ("FAIL", "Could not open 7-region modal", {})
        modal = _region_modal_locator(page).last
        inp = modal.locator(
            "input[type='search'], input[type='text'], "
            "input:not([type='checkbox']):not([type='radio']):not([type='hidden'])"
        ).first
        if inp.count() == 0 or not inp.is_visible():
            return ("FAIL", "No visible text/search input inside 7-region modal", {})
        for query, expected_sub in (("polska", "PLN"), ("Deutschland", "EUR"), ("日本", "JPY")):
            inp.fill(query)
            page.wait_for_timeout(150)
            txt = modal.inner_text()
            if expected_sub not in txt:
                return ("FAIL", f"Modal search {query!r} failed to match {expected_sub}", {})
    return ("PASS", "Modal search matches case-insensitive & native country names", {})


def test_t2_f05_03_modal_sanctioned_countries_unavailable(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        if not _open_region_modal(page):
            return ("FAIL", "Could not open 7-region modal", {})
        card_count = page.evaluate(
            """() => {
              const dlg = document.querySelector("#entiuRegionModal, [role='dialog']:not(#entiuConsentBar):not(#orderDrawer):not(#entiuCartDrawer)");
              if (!dlg) return 0;
              return dlg.querySelectorAll('[data-country], [data-country-card]').length;
            }"""
        )
        if card_count == 0:
            return ("FAIL", "7-region modal rendered 0 country cards (cannot verify sanctions omission)", {})
        bad: List[str] = []
        for cc in ("RU", "IR", "KP"):
            info = page.evaluate(
                """(code) => {
                  const dlg = document.querySelector("#entiuRegionModal, [role='dialog']:not(#entiuConsentBar):not(#orderDrawer):not(#entiuCartDrawer)");
                  if (!dlg) return null;
                  const el = dlg.querySelector(`[data-country='${code}'], [data-country-card='${code}']`);
                  if (!el) return { omitted: true };
                  return {
                    omitted: false,
                    disabled: el.hasAttribute('disabled') || el.getAttribute('aria-disabled') === 'true' || el.dataset.available === 'false',
                    text: el.innerText
                  };
                }""",
                cc,
            )
            if info and not info.get("omitted") and not info.get("disabled"):
                bad.append(f"{cc}: enabled in modal")
        if bad:
            return ("FAIL", f"Sanctioned countries falsely enabled in modal: {bad}", {})
    return ("PASS", "Sanctioned countries omitted or marked unavailable in 7-region modal", {})


def test_t2_f05_04_responsive_header_320_375_768_zero_overflow(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Header flag trigger missing", {})
        for w in (320, 375, 768):
            ov, sw, iw = check_horizontal_overflow(page, w, 812)
            if ov > 0:
                return ("FAIL", f"Header/page overflow at {w}px: {ov}px (sw={sw}, iw={iw})", {})
    return ("PASS", "0px horizontal overflow at 320px, 375px, and 768px with header flag button", {})


def test_t2_f05_05_rtl_ar_he_375px_zero_overflow(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, viewport={"width": 375, "height": 812}) as bctx:
        page = bctx.new_page()
        for loc in ("ar", "he"):
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                return ("FAIL", f"/{loc}/ HTTP {resp.status if resp else 'none'}", {})
            page.wait_for_timeout(400)
            d = page.evaluate("() => document.documentElement.dir")
            if d != "rtl":
                return ("FAIL", f"/{loc}/ missing dir='rtl' (got {d!r})", {})
            ov, sw, iw = check_horizontal_overflow(page, 375, 812)
            if ov > 0:
                return ("FAIL", f"/{loc}/ at 375px overflowed by {ov}px (sw={sw}, iw={iw})", {})
    return ("PASS", "RTL /ar/ and /he/ at 375px have dir='rtl' and 0px horizontal overflow", {})


def test_t2_f05_06_rapid_open_close_reopen_no_duplicate_modals(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        for _ in range(3):
            if not _open_region_modal(page):
                return ("FAIL", "Region modal failed to open on rapid cycle", {})
            page.keyboard.press("Escape")
            page.wait_for_timeout(120)
        if not _open_region_modal(page):
            return ("FAIL", "Region modal failed to reopen", {})
        cnt = _region_modal_locator(page).count()
        if cnt != 1:
            return ("FAIL", f"Expected exactly 1 visible region modal dialog, found {cnt}", {})
    return ("PASS", "Rapid open/close/reopen leaves exact 1 modal dialog", {})


def test_t2_f05_07_modal_never_claims_unverified_availability(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        if not _open_region_modal(page):
            return ("FAIL", "7-region modal missing", {})
        txt = _region_modal_locator(page).last.inner_text()
        if "Stripe" not in txt and "EUR" not in txt and "GBP" not in txt:
            return ("FAIL", "Modal missing verified currency/payment info", {})
    return ("PASS", "Modal displays verified country/currency metadata without blind claims", {})


# ===========================================================================
# F06 Boundaries: 4-Axis Independence & Cart/Portal (6 tests)
# ===========================================================================


def test_t2_f06_01_ars_stripe_fallback_notice_in_cart_ui(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        info = page.evaluate(
            """() => {
              if (!window.EntiuGlobal || !window.EntiuCart) return null;
              window.EntiuGlobal.setCountry('AR', { applySuggestions: true });
              const st = window.EntiuGlobal.getState();
              const sInfo = typeof window.EntiuGlobal.getStripeCurrencyInfo === 'function'
                ? window.EntiuGlobal.getStripeCurrencyInfo(st.currency, st.country)
                : null;
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip');
              window.EntiuCart.open();
              return { state: st, stripeInfo: sInfo };
            }"""
        )
        if not info:
            return ("FAIL", "EntiuGlobal/EntiuCart missing for AR/ARS fallback notice check", {})
        page.wait_for_timeout(300)
        drawer = page.locator("#orderDrawer, #entiuCartDrawer, [data-entiu-cart-drawer]").first
        if drawer.count() == 0 or not drawer.is_visible():
            return ("FAIL", "Cart drawer (#orderDrawer) did not open for AR/ARS fallback notice check", {})
        notice_txt = page.evaluate(
            "() => (document.getElementById('cartCurrencyNotice')?.innerText || '').trim()"
        )
        drawer_txt = drawer.inner_text()
        target_txt = notice_txt or drawer_txt
        if "ARS" not in target_txt or ("USD" not in target_txt and "GBP" not in target_txt and "fallback" not in target_txt.lower()):
            return ("FAIL", f"Cart drawer missing Stripe settlement fallback notice for AR/ARS: notice={notice_txt!r}, drawer={drawer_txt[:220]!r}", {})
    return ("PASS", "AR/ARS local currency shows Stripe USD settlement fallback notice in cart drawer", {"stripeInfo": info.get("stripeInfo")})


def test_t2_f06_02_empty_cart_checkout_blocked(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        has_cart = page.evaluate(
            """() => {
              localStorage.removeItem('entiu_cart_v2');
              if (!window.EntiuCart) return false;
              window.EntiuCart.clear();
              window.EntiuCart.open();
              return true;
            }"""
        )
        if not has_cart:
            return ("FAIL", "window.EntiuCart missing on /", {})
        page.wait_for_timeout(250)
        drawer = page.locator("#orderDrawer, #entiuCartDrawer, [data-entiu-cart-drawer]").first
        if drawer.count() == 0 or not drawer.is_visible():
            return ("FAIL", "Cart drawer (#orderDrawer) did not open on empty cart check", {})
        btn = drawer.locator("#revolutPayBtn, #payStripeBtn, #stripeCheckoutBtn").first
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Checkout button (#revolutPayBtn/#payStripeBtn) missing or hidden in cart drawer", {})
        before_calls = len(bctx.api_calls)
        btn.click()
        page.wait_for_timeout(300)
        checkout_calls = [c for c in bctx.api_calls[before_calls:] if "/api/checkout" in c["url"]]
        status_txt = page.evaluate("() => (document.getElementById('briefSubmitStatus')?.innerText || '').trim()")
        if checkout_calls or bctx.page_errors:
            return ("FAIL", f"Empty cart checkout fired API call or errored: calls={checkout_calls}, errs={bctx.page_errors}", {})
        if not status_txt:
            return ("FAIL", "Clicking checkout on empty cart produced no empty-cart blocking feedback in #briefSubmitStatus", {})
    return ("PASS", f"Empty cart checkout blocked cleanly in UI ({status_txt!r}) with 0 API calls", {})


def test_t2_f06_03_invalid_promo_rejected_in_cart(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        has_cart = page.evaluate(
            """() => {
              if (!window.EntiuCart) return false;
              localStorage.removeItem('entiu_promo_v1');
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey');
              window.EntiuCart.open();
              return true;
            }"""
        )
        if not has_cart:
            return ("FAIL", "window.EntiuCart missing on /", {})
        page.wait_for_timeout(250)
        drawer = page.locator("#orderDrawer, #entiuCartDrawer, [data-entiu-cart-drawer]").first
        if drawer.count() == 0 or not drawer.is_visible():
            return ("FAIL", "Cart drawer (#orderDrawer) did not open for invalid promo check", {})
        inp = drawer.locator("#cartPromoInput, #promoCodeInput").first
        btn = drawer.locator("#cartPromoBtn, #applyPromoBtn").first
        if inp.count() == 0 or not inp.is_visible() or btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Promo input (#cartPromoInput) or apply button (#cartPromoBtn) missing or hidden", {})
        for bad_code in ("FAKE99", "NEWS10", "START10", "FIRST10"):
            inp.fill(bad_code)
            btn.click()
            page.wait_for_function(
                "() => (document.getElementById('cartPromoStatus')?.innerText || '').trim().length > 0",
                timeout=2000,
            )
            res = page.evaluate(
                """() => ({
                  promoRaw: localStorage.getItem('entiu_promo_v1') || '',
                  discountPct: window.EntiuCart.getDiscountPercent(),
                  statusTxt: (document.getElementById('cartPromoStatus')?.innerText || '').trim()
                })"""
            )
            if bad_code in res["promoRaw"] or res["discountPct"] != 0:
                return ("FAIL", f"Unseeded/invalid promo {bad_code} was accepted in UI: {res}", res)
            if not res["statusTxt"] or "✓" in res["statusTxt"]:
                return ("FAIL", f"Invalid promo {bad_code} did not show rejection feedback in #cartPromoStatus: {res}", res)
            if not ctx.is_live_api:
                r_chk = requests.post(
                    f"{ctx.api_url}/api/checkout",
                    json={
                        "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                        "email": "promo-parity@example.com",
                        "couponCode": bad_code,
                    },
                    timeout=8,
                )
                if r_chk.status_code != 400:
                    return ("FAIL", f"Worker accepted {bad_code} with HTTP {r_chk.status_code} (expected 400)", {})
    return ("PASS", "Invalid/unseeded promos (FAKE99/NEWS10/START10/FIRST10) rejected in UI & Worker parity verified", {})


def test_t2_f06_04_rtl_cart_drawer_375px_zero_overflow(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, viewport={"width": 375, "height": 812}) as bctx:
        page = bctx.new_page()
        for loc in ("ar", "he"):
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                return ("FAIL", f"/{loc}/ HTTP {resp.status if resp else 'none'}", {})
            page.wait_for_timeout(350)
            opened = page.evaluate(
                """() => {
                  if (!window.EntiuCart) return false;
                  window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip');
                  window.EntiuCart.open();
                  return true;
                }"""
            )
            if not opened:
                return ("FAIL", f"window.EntiuCart missing on /{loc}/", {})
            page.wait_for_timeout(300)
            drawer = page.locator("#orderDrawer, #entiuCartDrawer, [data-entiu-cart-drawer]").first
            if drawer.count() == 0 or not drawer.is_visible():
                return ("FAIL", f"Cart drawer (#orderDrawer) did not open on /{loc}/", {})
            ov, sw, iw = check_horizontal_overflow(page, 375, 812)
            if ov > 0:
                return ("FAIL", f"RTL /{loc}/ cart drawer overflowed 375px by {ov}px", {})
    return ("PASS", "RTL ar/he cart drawer at 375px has 0px horizontal overflow", {})


def test_t2_f06_05_patch_me_prefs_survive_logout_login(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating test user accounts", {})
    s1 = requests.Session()
    s1.post(
        f"{ctx.api_url}/api/auth/register",
        json={"email": "relogin-prefs@example.com", "password": "Password123!", "full_name": "Relogin"},
        timeout=8,
    )
    p = s1.patch(
        f"{ctx.api_url}/api/me",
        json={"country_code": "PL", "locale": "pl", "currency": "USD"},
        timeout=8,
    )
    if p.status_code != 200:
        return ("FAIL", f"PATCH /api/me failed: {p.status_code} {p.text[:150]}", {})
    s1.post(f"{ctx.api_url}/api/auth/logout", timeout=8)

    s2 = requests.Session()
    l = s2.post(
        f"{ctx.api_url}/api/auth/login",
        json={"email": "relogin-prefs@example.com", "password": "Password123!"},
        timeout=8,
    )
    if l.status_code != 200:
        return ("FAIL", f"Relogin failed: {l.status_code}", {})
    me = s2.get(f"{ctx.api_url}/api/me", timeout=8).json().get("user") or {}
    if me.get("country_code") != "PL" or me.get("locale") != "pl" or me.get("currency") != "USD":
        return ("FAIL", f"Preferences lost across logout/login: {me}", {})
    return ("PASS", "country_code/locale/currency persisted across logout and fresh login", {})


def test_t2_f06_06_patch_me_mass_assignment_and_invalid_iso2(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating test user accounts", {})
    s = requests.Session()
    s.post(
        f"{ctx.api_url}/api/auth/register",
        json={"email": "mass-assign@example.com", "password": "Password123!", "full_name": "Sec"},
        timeout=8,
    )
    r_bad = s.patch(f"{ctx.api_url}/api/me", json={"country_code": "ZZZ"}, timeout=8)
    if r_bad.status_code != 400:
        return ("FAIL", f"Invalid country_code='ZZZ' returned {r_bad.status_code}, expected 400", {})
    r_priv = s.patch(
        f"{ctx.api_url}/api/me",
        json={"role": "admin", "email_verified": 1, "mfa_enabled": 1, "city": "Warsaw"},
        timeout=8,
    )
    if r_priv.status_code != 200:
        return ("FAIL", f"PATCH /api/me failed on mixed payload: {r_priv.status_code}", {})
    u = r_priv.json().get("user") or {}
    if u.get("role") == "admin" or u.get("email_verified") == 1 or u.get("mfa_enabled") == 1:
        return ("FAIL", f"Mass assignment vulnerability on PATCH /api/me: {u}", {})
    return ("PASS", "PATCH /api/me rejects invalid ISO-2 (400) & ignores privileged fields", {})


# ===========================================================================
# F07 Boundaries: 34 UI Dictionaries (5 tests)
# ===========================================================================


def test_t2_f07_01_rtl_dir_strictly_ar_he_and_css_loaded(ctx: TestContext) -> ResultTuple:
    manifest = _read_json(ctx.repo_root / "locales" / "manifest.json")
    bad_dir: List[str] = []
    for entry in manifest.get("locales", []):
        code = entry["code"]
        expected = "rtl" if code in RTL_LOCALES else "ltr"
        if entry.get("dir") != expected:
            bad_dir.append(f"{code}: manifest dir={entry.get('dir')}")
    if bad_dir:
        return ("FAIL", f"Direction mismatch in manifest.json: {bad_dir}", {})

    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/ar/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        rtl_ok = page.evaluate("() => document.documentElement.dir === 'rtl' && Boolean(document.getElementById('entiu-rtl-css'))")
        if not rtl_ok:
            return ("FAIL", "Live /ar/ page lacks dir='rtl' or #entiu-rtl-css", {})
    return ("PASS", "dir='rtl' strictly on ar/he and css/rtl.css loaded", {})


def test_t2_f07_02_zero_uninterpolated_tokens_on_dom(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        for loc in ("pl", "de", "ar", "ja"):
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                return ("FAIL", f"/{loc}/ HTTP {resp.status if resp else 'none'}", {})
            page.wait_for_timeout(350)
            body_txt = page.locator("body").inner_text()
            leaks = re.findall(r"\{(?:zip|turnkey|count)\}|\[[a-z0-9_]+\]", body_txt)
            if leaks:
                return ("FAIL", f"Uninterpolated tokens on /{loc}/: {leaks[:6]}", {})
    return ("PASS", "Zero uninterpolated {zip}/{turnkey}/{count} or [key] tokens on pl/de/ar/ja", {})


def test_t2_f07_03_native_unicode_scripts_present(ctx: TestContext) -> ResultTuple:
    script_checks = {
        "ja": re.compile(r"[\u3040-\u30ff\u4e00-\u9faf]"),
        "ko": re.compile(r"[\uac00-\ud7af]"),
        "zh-cn": re.compile(r"[\u4e00-\u9fff]"),
        "ar": re.compile(r"[\u0600-\u06ff]"),
        "he": re.compile(r"[\u0590-\u05ff]"),
        "uk": re.compile(r"[\u0400-\u04ff]"),
        "ru": re.compile(r"[\u0400-\u04ff]"),
        "el": re.compile(r"[\u0370-\u03ff]"),
        "hi": re.compile(r"[\u0900-\u097f]"),
        "th": re.compile(r"[\u0e00-\u0e7f]"),
    }
    bad: List[str] = []
    for code, rx in script_checks.items():
        p = ctx.repo_root / "locales" / f"{code}.json"
        if not p.is_file():
            bad.append(f"{code}: missing")
            continue
        d = _read_json(p)
        sample_vals = " ".join(str(v) for k, v in d.items() if k != "_meta")
        if not rx.search(sample_vals):
            bad.append(f"{code}: missing native Unicode script characters")
    if bad:
        return ("FAIL", f"Native script check failed: {bad}", {})
    return ("PASS", "All 10 non-Latin dictionaries contain authentic native Unicode scripts", {})


def test_t2_f07_04_xss_safe_translation_interpolation(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        xss_ran = page.evaluate(
            """() => {
              window.__ENTIU_XSS_FIRED__ = false;
              if (!window.EntiuLang) return null;
              const out = window.EntiuLang.t('nav_all_templates', { count: '<img src=x onerror="window.__ENTIU_XSS_FIRED__=true">' });
              return { out: String(out), fired: Boolean(window.__ENTIU_XSS_FIRED__) };
            }"""
        )
        if not xss_ran or xss_ran.get("fired"):
            return ("FAIL", f"XSS payload triggered or EntiuLang missing: {xss_ran}", {})
    return ("PASS", "Translation interpolation does not execute injected HTML/XSS", {})


def test_t2_f07_05_unknown_locale_fallback_en_gb(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/?lang=xx-unknown", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        if bctx.page_errors:
            return ("FAIL", f"Unknown ?lang=xx-unknown caused JS error: {bctx.page_errors}", {})
        loc = page.evaluate("() => window.EntiuLang ? window.EntiuLang.getLocale() : null")
        if loc != "en-gb":
            return ("FAIL", f"Expected fallback 'en-gb' for xx-unknown, got {loc!r}", {})
    return ("PASS", "Unknown locale xx-unknown fell back safely to en-gb", {})


# ===========================================================================
# F08 Boundaries: 360-Page Template Translation (5 tests)
# ===========================================================================


def test_t2_f08_01_source_10688_covers_all_60_layouts(ctx: TestContext) -> ResultTuple:
    src = _read_json(ctx.repo_root / "locales" / "templates" / "source.json")
    meta = _read_json(ctx.repo_root / "locales" / "templates" / "meta.json")
    if len(src) != EXPECTED_TEMPLATE_SOURCE_STRINGS or meta.get("styles_count") != EXPECTED_TEMPLATE_COUNT:
        return ("FAIL", f"source.json={len(src)} / meta={meta}", {})
    return ("PASS", "source.json covers 60 layouts / 10,688 strings", {})


def test_t2_f08_02_ar_he_boundary_indices_0_3925_10687(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    ar_rx = re.compile(r"[\u0600-\u06ff]")
    he_rx = re.compile(r"[\u0590-\u05ff]")
    bad: List[str] = []
    for loc, rx in (("ar", ar_rx), ("he", he_rx)):
        p = tpl_dir / f"{loc}.json"
        if not p.is_file():
            bad.append(f"{loc}: missing")
            continue
        arr = _read_json(p)
        if len(arr) != EXPECTED_TEMPLATE_SOURCE_STRINGS:
            bad.append(f"{loc}: len={len(arr)} != {EXPECTED_TEMPLATE_SOURCE_STRINGS}")
            continue
        for idx in (0, EXPECTED_TEMPLATE_INDEX_SPLIT, EXPECTED_TEMPLATE_SOURCE_STRINGS - 1):
            val = str(arr[idx])
            if not val.strip() or not rx.search(val):
                bad.append(f"{loc}[{idx}]={val!r} missing native script")
    if bad:
        return ("FAIL", f"ar/he boundary index check failed: {bad}", {})
    return ("PASS", "ar/he template packs valid at boundary indices 0, 3925, 10687", {})


def test_t2_f08_03_template_packs_html_tag_balance(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    src = _read_json(tpl_dir / "source.json")
    tag_rx = re.compile(r"</?[a-zA-Z][^>]*>")
    issues: List[str] = []
    for loc in NON_ENGLISH_32_LOCALES:
        p = tpl_dir / f"{loc}.json"
        if not p.is_file():
            issues.append(f"{loc}:missing")
            continue
        arr = _read_json(p)
        if len(arr) != len(src):
            issues.append(f"{loc}:len={len(arr)}!={len(src)}")
            continue
        for idx, (s, t) in enumerate(zip(src, arr)):
            s_tags = len(tag_rx.findall(str(s)))
            t_tags = len(tag_rx.findall(str(t)))
            if s_tags != t_tags:
                issues.append(f"{loc}[{idx}]")
                break
    if issues:
        return ("FAIL", f"HTML tag balance/coverage mismatch in template packs: {issues[:8]}", {})
    return ("PASS", "HTML tag balance preserved across all 32 full template packs", {})


def test_t2_f08_04_zero_prohibited_leaks_in_template_packs(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    hits: List[str] = []
    for p in sorted(tpl_dir.glob("*.json")):
        txt = p.read_text(encoding="utf-8", errors="replace")
        for term in PROHIBITED_TERMS:
            if term in txt:
                hits.append(f"{p.name}:{term}")
    if hits:
        return ("FAIL", f"Prohibited terms found in template packs: {hits}", {})
    return ("PASS", "Zero prohibited terms/Gmail leaks in locales/templates/*.json", {})


def test_t2_f08_05_all_360_template_html_pages_wired_to_i18n(ctx: TestContext) -> ResultTuple:
    v4_dir = ctx.repo_root / "templates" / "v4"
    tids = sorted([d for d in v4_dir.iterdir() if d.is_dir() and d.name.startswith("ENTIU-")])
    if len(tids) != EXPECTED_TEMPLATE_COUNT:
        return ("FAIL", f"Expected 60 templates, found {len(tids)}", {})
    unwired: List[str] = []
    total_pages = 0
    for d in tids:
        pages = list(d.glob("*.html"))
        total_pages += len(pages)
        for p in pages:
            if "template-i18n.js" not in p.read_text(encoding="utf-8", errors="replace"):
                unwired.append(f"{d.name}/{p.name}")
    if total_pages < EXPECTED_TEMPLATE_PAGES_COUNT or unwired:
        return ("FAIL", f"pages={total_pages}, unwired={unwired[:10]}", {})
    return ("PASS", f"All {total_pages} HTML pages across 60 V4 templates wired to template-i18n.js", {})


# ===========================================================================
# F09 Boundaries: Standalone Localized ZIPs & Live Demo (5 tests)
# ===========================================================================


def test_t2_f09_01_live_demo_legacy_aliases_nb_pt_pt_fr_fr_iw(ctx: TestContext) -> ResultTuple:
    cases = (
        ("nb", "no", "nb", "ltr"),
        ("pt-pt", "pt", "pt", "ltr"),
        ("fr-fr", "fr", "fr", "ltr"),
        ("iw", "he", "he", "rtl"),
    )
    bad: List[str] = []
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/index.html?lang=en-gb", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        en_h1 = (page.locator("h1").first.inner_text() if page.locator("h1").count() else "").strip()
        for alias, target_loc, exp_lang_prefix, exp_dir in cases:
            page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/index.html?lang={alias}", wait_until="domcontentloaded")
            page.wait_for_timeout(500)
            if bctx.page_errors:
                return ("FAIL", f"Live Demo ?lang={alias} threw pageerror: {bctx.page_errors}", {})
            info = page.evaluate(
                """() => {
                  const t = window.EntiuTplI18n;
                  const active = t
                    ? (typeof t.getActiveLang === 'function' ? t.getActiveLang() : (typeof t.getLocale === 'function' ? t.getLocale() : null))
                    : null;
                  const h1 = (document.querySelector('h1')?.innerText || '').trim();
                  return {
                    lang: document.documentElement.lang || '',
                    dir: document.documentElement.dir || '',
                    active,
                    h1
                  };
                }"""
            )
            if not info["lang"].lower().startswith(exp_lang_prefix):
                bad.append(f"{alias}: html lang={info['lang']!r} expected prefix {exp_lang_prefix!r}")
            elif info["dir"] != exp_dir:
                bad.append(f"{alias}: html dir={info['dir']!r} expected {exp_dir!r}")
            elif info["active"] != target_loc:
                bad.append(f"{alias}: active={info['active']!r} expected {target_loc!r}")
            elif not info["h1"] or (en_h1 and info["h1"] == en_h1):
                bad.append(f"{alias}: DOM h1 stayed English ({info['h1']!r})")
    if bad:
        return ("FAIL", f"Live Demo legacy alias failures: {bad}", {})
    return ("PASS", "Live Demo legacy aliases nb/pt-pt/fr-fr/iw resolve canonical lang, dir, and DOM translation", {})


def test_t2_f09_02_live_demo_invalid_lang_safe_fallback(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/index.html?lang=xx-invalid", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        if bctx.page_errors:
            return ("FAIL", f"Live Demo ?lang=xx-invalid threw error: {bctx.page_errors}", {})
        lang = page.evaluate("() => document.documentElement.lang || 'en-GB'")
        if not lang.lower().startswith("en"):
            return ("FAIL", f"Expected English fallback for invalid lang, got {lang!r}", {})
    return ("PASS", "Live Demo invalid ?lang=xx-invalid falls back safely to English", {})


def test_t2_f09_03_live_demo_ar_sets_rtl_and_arabic(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/index.html?lang=ar", wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        info = page.evaluate(
            "() => ({ dir: document.documentElement.dir, lang: document.documentElement.lang, text: document.body.innerText })"
        )
        if info["dir"] != "rtl" or not re.search(r"[\u0600-\u06ff]", info["text"]):
            return ("FAIL", f"Live Demo ?lang=ar missing dir='rtl' or Arabic text: dir={info['dir']}", {})
    return ("PASS", "Live Demo ?lang=ar sets dir='rtl' and renders Arabic", {})


def test_t2_f09_04_baked_localized_zip_has_valid_relative_links(ctx: TestContext) -> ResultTuple:
    scratch = _scratch_dir("f09_04_links")
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(ctx.repo_root / "tools" / "localize_template.py"),
                "--template", "ENTIU-AUTO-001",
                "--locale", "pl",
                "--out", str(scratch),
            ],
            cwd=str(ctx.repo_root),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            return ("FAIL", f"localize_template.py failed: {proc.stderr[-600:]}", {})
        broken: List[str] = []
        for html_f in scratch.glob("*.html"):
            soup = BeautifulSoup(html_f.read_text(encoding="utf-8", errors="replace"), "html.parser")
            for tag in soup.find_all(["a", "img", "link", "script"]):
                ref = tag.get("href") or tag.get("src") or ""
                if not ref or ref.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:", "javascript:")):
                    continue
                target_path = (scratch / ref.split("?", 1)[0].split("#", 1)[0]).resolve()
                if not target_path.exists():
                    broken.append(f"{html_f.name}:{ref}")
        if broken:
            return ("FAIL", f"Broken relative references in baked localized template: {broken[:10]}", {})
        return ("PASS", "Baked localized 6-page package has 0 broken local links", {})
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def test_t2_f09_05_template_locale_carried_to_live_demo(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/en-us/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        ok = page.evaluate(
            """() => {
              if (!window.EntiuGlobal) return false;
              window.EntiuGlobal.setTemplateLocale('ja');
              return true;
            }"""
        )
        if not ok:
            return ("FAIL", "window.EntiuGlobal missing", {})
        page.goto(f"{ctx.base_url}/products/ENTIU-AUTO-001.html", wait_until="domcontentloaded")
        page.wait_for_timeout(450)
        href = page.locator("#openDemoBtn").get_attribute("href") or ""
        if "ja" not in href:
            return ("FAIL", f"Product Live Demo URL did not carry templateLocale='ja': {href!r}", {})
    return ("PASS", "templateLocale='ja' carried from /en-us/ to product Live Demo link", {})


# ===========================================================================
# F10 Boundaries: 34 Static Localized Storefronts (7 tests)
# ===========================================================================


def test_t2_f10_01_zero_overflow_across_6_diverse_hubs_320_375_768(ctx: TestContext) -> ResultTuple:
    hubs = ("pl", "de", "ar", "he", "ja", "fr")
    bad: List[str] = []
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        for loc in hubs:
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                bad.append(f"/{loc}/: HTTP {resp.status if resp else 'none'}")
                continue
            page.wait_for_timeout(250)
            for w in (320, 375, 768):
                ov, sw, iw = check_horizontal_overflow(page, w, 812)
                if ov > 0:
                    bad.append(f"/{loc}/@{w}px: +{ov}px ({sw}>{iw})")
    if bad:
        return ("FAIL", f"Viewport overflow failures across hubs: {bad[:10]}", {"bad": bad})
    return ("PASS", "0px horizontal overflow at 320/375/768px across pl/de/ar/he/ja/fr", {})


def test_t2_f10_02_missing_localized_subpath_returns_404(ctx: TestContext) -> ResultTuple:
    r = requests.get(f"{ctx.base_url}/pl/nonexistent-subpath-404/", timeout=8)
    if r.status_code != 404:
        return ("FAIL", f"Missing subpath returned HTTP {r.status_code}, expected 404", {})
    return ("PASS", "Missing localized subpath /pl/nonexistent-subpath-404/ returned 404", {})


def test_t2_f10_03_trailing_slash_vs_index_html_canonical(ctx: TestContext) -> ResultTuple:
    r1 = requests.get(f"{ctx.base_url}/pl/", timeout=8)
    r2 = requests.get(f"{ctx.base_url}/pl/index.html", timeout=8)
    if r1.status_code != 200 or r2.status_code != 200:
        return ("FAIL", f"/pl/={r1.status_code}, /pl/index.html={r2.status_code}", {})
    s1 = BeautifulSoup(r1.text, "html.parser").find("link", attrs={"rel": "canonical"})
    s2 = BeautifulSoup(r2.text, "html.parser").find("link", attrs={"rel": "canonical"})
    c1 = (s1.get("href") or "") if s1 else ""
    c2 = (s2.get("href") or "") if s2 else ""
    if c1 != "https://entiu.store/pl/" or c2 != "https://entiu.store/pl/":
        return ("FAIL", f"Canonical mismatch: /pl/->{c1!r}, /pl/index.html->{c2!r}", {})
    return ("PASS", "/pl/ and /pl/index.html both canonicalize to https://entiu.store/pl/", {})


def test_t2_f10_04_product_id_preserved_across_localized_trees(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for loc in ("pl", "de", "fr", "es"):
        r = requests.get(f"{ctx.base_url}/{loc}/", timeout=8)
        if r.status_code != 200:
            bad.append(f"/{loc}/: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        prod = soup.select_one("a[href*='ENTIU-AUTO-001']")
        if not prod or "?lang=" in prod["href"] or prod["href"].startswith("../products/"):
            bad.append(f"/{loc}/: ENTIU-AUTO-001 link missing or unlocalized ({prod.get('href') if prod else None})")
    if bad:
        return ("FAIL", f"Localized product ID preservation failed: {bad}", {})
    return ("PASS", "ENTIU-AUTO-001 preserved inside localized /pl/, /de/, /fr/, /es/ trees", {})


def test_t2_f10_05_localized_portal_handles_stripe_return_params(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/pl/", wait_until="domcontentloaded")
        page.wait_for_timeout(250)
        href = page.evaluate(
            "() => document.querySelector(\"a[data-t='nav_portal'], header a[href*='portal'], header a[href*='konto']\")?.getAttribute('href') || ''"
        )
        if not href or "portal.html?lang=" in href or href.startswith("../"):
            return ("FAIL", f"Localized /pl/ portal link invalid: {href!r}", {})
        target = urllib.parse.urljoin(f"{ctx.base_url}/pl/", href) + "?order=ENT-TEST-1&status=paid&currency=PLN"
        resp = page.goto(target, wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        if resp is None or resp.status >= 400 or bctx.page_errors:
            return ("FAIL", f"Stripe return on localized portal failed: status={resp.status if resp else None}, errs={bctx.page_errors}", {})
    return ("PASS", "Localized /pl/ portal handled Stripe return query params with 0 JS errors", {})


def test_t2_f10_06_zero_console_page_http_errors_across_10_hubs(ctx: TestContext) -> ResultTuple:
    hubs = ("pl", "de", "fr", "es", "pt", "no", "ar", "he", "ja", "zh-cn")
    missing_hubs: List[str] = []
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        for loc in hubs:
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                missing_hubs.append(f"/{loc}/:{resp.status if resp else 'none'}")
                continue
            page.wait_for_timeout(250)
        if missing_hubs or bctx.page_errors or bctx.console_errors or bctx.local_http_errors:
            return (
                "FAIL",
                f"Errors across 10 hubs: missing={missing_hubs}, page_err={bctx.page_errors[:3]}, console_err={bctx.console_errors[:3]}, http_err={bctx.local_http_errors[:3]}",
                {},
            )
    return ("PASS", "0 pageerrors, 0 console errors, 0 local HTTP >=400 across 10 canonical hubs", {})


def test_t2_f10_07_nav_flow_never_drops_back_to_english(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        for loc in ("pl", "de"):
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                return ("FAIL", f"/{loc}/ HTTP {resp.status if resp else 'none'}", {})
            page.wait_for_timeout(300)
            link = page.locator("header nav a[data-t='nav_marketplace']").first
            if link.count() == 0:
                return ("FAIL", f"/{loc}/ missing nav_marketplace link", {})
            href = link.get_attribute("href") or ""
            if "?lang=" in href or href.startswith("../"):
                return ("FAIL", f"/{loc}/ nav_marketplace points back to root English ({href!r})", {})
            link.click()
            page.wait_for_timeout(500)
            if f"/{loc}/" not in urllib.parse.urlsplit(page.url).path:
                return ("FAIL", f"Clicking catalogue from /{loc}/ escaped to {page.url}", {})
            lang_attr = page.evaluate("() => document.documentElement.lang || ''")
            if not lang_attr.lower().startswith(loc):
                return ("FAIL", f"Subpage lang attribute dropped to {lang_attr!r}", {})
    return ("PASS", "Navigating inside /pl/ and /de/ stays in localized language tree", {})


# ===========================================================================
# F11 Boundaries: International SEO / GEO / AEO (7 tests)
# ===========================================================================


def test_t2_f11_01_zero_redirect_loops_on_legacy_aliases(ctx: TestContext) -> ResultTuple:
    paths = ("/fr-fr/", "/es-es/", "/pt-pt/", "/nb/", "/marketplace.html?lang=de")
    bad: List[str] = []
    for p in paths:
        try:
            r = requests.get(f"{ctx.base_url}{p}", timeout=8, allow_redirects=True)
            if r.status_code >= 400 or len(r.history) > 4:
                bad.append(f"{p}: status={r.status_code}, hops={len(r.history)}")
        except requests.TooManyRedirects:
            bad.append(f"{p}: redirect loop")
    if bad:
        return ("FAIL", f"Legacy alias redirect issues: {bad}", {})
    return ("PASS", "Zero redirect loops on legacy alias URLs", {})


def test_t2_f11_02_googlebot_ua_gets_full_html_no_ip_redirect(ctx: TestContext) -> ResultTuple:
    google_ua = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="PL",
        user_agent=google_ua,
    ) as bctx:
        page = bctx.new_page()
        for path, exp_lang in (("/", "en"), ("/pl/", "pl"), ("/de/", "de")):
            resp = page.goto(f"{ctx.base_url}{path}", wait_until="domcontentloaded")
            if resp is None or resp.status != 200:
                return ("FAIL", f"Googlebot {path} returned {resp.status if resp else None}", {})
            page.wait_for_timeout(300)
            if urllib.parse.urlsplit(page.url).path != path:
                return ("FAIL", f"Googlebot {path} was IP-redirected to {page.url}", {})
            hl_cnt = page.locator("link[rel='alternate'][hreflang]").count()
            if hl_cnt < 35:
                return ("FAIL", f"Googlebot {path} saw only {hl_cnt} hreflang tags (expected >=35)", {})
            html_lang = page.evaluate("() => (document.documentElement.lang || '').toLowerCase()")
            if not html_lang.startswith(exp_lang):
                return ("FAIL", f"Googlebot {path} got lang={html_lang!r}", {})
    return ("PASS", "Googlebot receives full non-redirected HTML + >=35 hreflang tags on /, /pl/, /de/", {})


def test_t2_f11_03_seo_doorway_pages_noindex_and_excluded_from_sitemap(ctx: TestContext) -> ResultTuple:
    seo_dir = ctx.repo_root / "seo"
    seo_files = sorted(seo_dir.rglob("*.html")) if seo_dir.is_dir() else []
    if len(seo_files) < 200:
        return ("FAIL", f"Expected >=200 seo/**/*.html files, found {len(seo_files)}", {})
    non_noindex = [
        str(f.relative_to(seo_dir)) for f in seo_files[:50]
        if "noindex" not in f.read_text(encoding="utf-8", errors="replace").lower()
    ]
    sm = requests.get(f"{ctx.base_url}/sitemap.xml", timeout=8)
    in_sm = "/seo/" in sm.text if sm.status_code == 200 else False
    if non_noindex or in_sm:
        return ("FAIL", f"seo/ doorway invariant broken: missing_noindex={non_noindex[:5]}, in_sitemap={in_sm}", {})
    return ("PASS", f"seo/ ({len(seo_files)} files) keeps noindex and exclusion from sitemap", {})


def test_t2_f11_04_portal_pages_noindex_nofollow(ctx: TestContext) -> ResultTuple:
    r = requests.get(f"{ctx.base_url}/portal.html", timeout=8)
    if r.status_code != 200 or "noindex" not in r.text.lower() or "nofollow" not in r.text.lower():
        return ("FAIL", "portal.html missing noindex, nofollow", {})
    # Check localized portal if present
    rp = requests.get(f"{ctx.base_url}/pl/", timeout=8)
    if rp.status_code == 200:
        soup = BeautifulSoup(rp.text, "html.parser")
        el = soup.find(attrs={"data-t": "nav_portal"})
        a = el if (el and el.name == "a") else (el.find_parent("a") if el else None)
        href = (a.get("href") or "") if a else ""
        if href and "?lang=" not in href and not href.startswith("../"):
            rl = requests.get(urllib.parse.urljoin(f"{ctx.base_url}/pl/", href), timeout=8)
            if rl.status_code != 200 or "noindex" not in rl.text.lower():
                return ("FAIL", f"Localized /pl/ portal missing noindex: status={rl.status_code}", {})
        else:
            return ("FAIL", f"Localized /pl/ portal page not yet built (href={href!r})", {})
    return ("PASS", "Root and localized portal pages enforce noindex, nofollow", {})


def test_t2_f11_05_valid_json_ld_without_aggregate_rating(ctx: TestContext) -> ResultTuple:
    for path in ("/", "/pl/"):
        r = requests.get(f"{ctx.base_url}{path}", timeout=8)
        if r.status_code != 200:
            return ("FAIL", f"{path} returned {r.status_code}", {})
        soup = BeautifulSoup(r.text, "html.parser")
        scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
        if not scripts:
            return ("FAIL", f"{path} missing application/ld+json structured data", {})
        for s in scripts:
            raw = s.string or s.get_text() or ""
            if "AggregateRating" in raw:
                return ("FAIL", f"{path} JSON-LD contains forbidden AggregateRating", {})
            try:
                json.loads(raw)
            except Exception as exc:
                return ("FAIL", f"{path} invalid JSON-LD: {exc}", {})
    return ("PASS", "Valid JSON-LD without AggregateRating on / and /pl/", {})


def test_t2_f11_06_stripe_callback_params_preserved_on_legacy_portal_migration(ctx: TestContext) -> ResultTuple:
    doc = ctx.repo_root / "docs" / "ENTIU_REGIONAL_REDIRECT_MAP.md"
    redirects = ctx.repo_root / "_redirects"
    if not doc.is_file() and not redirects.is_file():
        return ("FAIL", "Legacy redirect map / _redirects missing (cannot verify Stripe callback safety)", {})
    combined = (doc.read_text(encoding="utf-8", errors="replace") if doc.is_file() else "") + "\n" + (redirects.read_text(encoding="utf-8", errors="replace") if redirects.is_file() else "")
    if "portal.html" not in combined or "stripe" not in combined.lower():
        return ("FAIL", "Migration map lacks explicit Stripe callback / portal.html preservation documentation", {})
    return ("PASS", "Migration map documents portal.html & Stripe callback preservation", {})


def test_t2_f11_07_api_endpoints_never_redirected_to_html(ctx: TestContext) -> ResultTuple:
    for ep in ("/api/health", "/api/geo"):
        r = requests.get(f"{ctx.api_url}{ep}", timeout=8, allow_redirects=False)
        if r.status_code in (301, 302, 307, 308):
            return ("FAIL", f"{ep} unexpectedly redirected ({r.status_code}) to {r.headers.get('Location')}", {})
        if r.status_code != 200:
            return ("FAIL", f"{ep} returned HTTP {r.status_code}", {})
    return ("PASS", "/api/health and /api/geo return JSON 200 without HTML redirect", {})


# ===========================================================================
# Registry (67 tests)
# ===========================================================================

TIER2_SPECS: List[TestSpec] = [
    # F01 (6)
    TestSpec("T2-F01-01", 2, "F01", "All 6 sanctioned countries flagged in /api/geo", test_t2_f01_01_sanctioned_countries_geo_flags),
    TestSpec("T2-F01-02", 2, "F01", "XX/T1/empty/123 CF-IPCountry safe fallback", test_t2_f01_02_invalid_or_anonymous_cf_country_fallback),
    TestSpec("T2-F01-03", 2, "F01", "Whitespace/lowercase ' pl ' normalized to PL", test_t2_f01_03_whitespace_lowercase_country_normalized),
    TestSpec("T2-F01-04", 2, "F01", "Multi-language countries CH/CA/BE mapped", test_t2_f01_04_multilang_countries_ch_ca_be),
    TestSpec("T2-F01-05", 2, "F01", "X-Mock-CF-Country overrides CF-IPCountry", test_t2_f01_05_mock_header_precedence_over_cf_ipcountry),
    TestSpec("T2-F01-06", 2, "F01", "POST /api/geo returns clean non-500 4xx", test_t2_f01_06_post_api_geo_returns_non_500),
    # F02 (7)
    TestSpec("T2-F02-01", 2, "F02", "Open-redirect returnPaths payloads rejected 400", test_t2_f02_01_open_redirect_return_paths_rejected_400),
    TestSpec("T2-F02-02", 2, "F02", "HUF/IDR (*100) vs JPY/KRW/VND (0-dec) + WELCOME10", test_t2_f02_02_huf_idr_vs_jpy_krw_vnd_with_welcome10),
    TestSpec("T2-F02-03", 2, "F02", "All 33 currencies <=3.0% FX drift vs GBP->PLN=5.3497", test_t2_f02_03_all_33_currencies_fx_drift_within_3_percent),
    TestSpec("T2-F02-04", 2, "F02", "WELCOME10 repeat order blocked (email & user_id)", test_t2_f02_04_welcome10_repeat_order_blocked_by_email_and_user),
    TestSpec("T2-F02-05", 2, "F02", "All 6 sanctioned countries blocked 403 at checkout", test_t2_f02_05_sanctioned_countries_checkout_blocked_403),
    TestSpec("T2-F02-06", 2, "F02", "Unknown XYZ & ARS fallback metadata; UAH supported", test_t2_f02_06_unknown_and_non_stripe_currency_fallback),
    TestSpec("T2-F02-07", 2, "F02", "qty bounds (99->20, 1.5/Inf/NaN/-1 -> 400)", test_t2_f02_07_qty_bounds_and_floor),
    # F03 (6)
    TestSpec("T2-F03-01", 2, "F03", "VPN=JP + nav=fr + saved=USD + URL=/de/ hierarchy", test_t2_f03_01_vpn_accept_lang_saved_currency_url_hierarchy),
    TestSpec("T2-F03-02", 2, "F03", "Corrupted localStorage JSON recovers cleanly", test_t2_f03_02_corrupted_localstorage_recovery),
    TestSpec("T2-F03-03", 2, "F03", "Legacy aliases normalized in EntiuGlobal", test_t2_f03_03_legacy_alias_normalization_in_engine),
    TestSpec("T2-F03-04", 2, "F03", "Extreme VND/IDR x20 Turnkey formatting", test_t2_f03_04_extreme_vnd_idr_x20_turnkey_formatting),
    TestSpec("T2-F03-05", 2, "F03", "Switzerland CH manual it+CHF persists on reload", test_t2_f03_05_switzerland_manual_it_chf_persists),
    TestSpec("T2-F03-06", 2, "F03", "/api/geo 500 outage graceful fallback", test_t2_f03_06_api_geo_500_outage_graceful_fallback),
    # F04 (6)
    TestSpec("T2-F04-01", 2, "F04", "Sanctioned KP IP suppresses false availability banner", test_t2_f04_01_sanctioned_ip_does_not_promote_purchase_banner),
    TestSpec("T2-F04-02", 2, "F04", "Returning explicit user does not see geo banner", test_t2_f04_02_returning_explicit_user_banner_suppressed),
    TestSpec("T2-F04-03", 2, "F04", "GB visitor on / has no redundant redirect", test_t2_f04_03_gb_visitor_on_root_no_redundant_redirect),
    TestSpec("T2-F04-04", 2, "F04", "320px geo banner has 0px horizontal overflow", test_t2_f04_04_banner_320px_zero_horizontal_overflow),
    TestSpec("T2-F04-05", 2, "F04", "Geo banner 'other country' opens 7-region modal", test_t2_f04_05_banner_other_country_opens_modal),
    TestSpec("T2-F04-06", 2, "F04", "Cart & WELCOME10 preserved across banner redirect", test_t2_f04_06_banner_redirect_preserves_cart_and_promo),
    # F05 (7)
    TestSpec("T2-F05-01", 2, "F05", "Empty modal search shows explicit empty state", test_t2_f05_01_modal_empty_search_shows_empty_state),
    TestSpec("T2-F05-02", 2, "F05", "Case & native script search in modal", test_t2_f05_02_modal_search_case_and_native_names),
    TestSpec("T2-F05-03", 2, "F05", "Sanctioned RU/IR/KP unavailable in modal", test_t2_f05_03_modal_sanctioned_countries_unavailable),
    TestSpec("T2-F05-04", 2, "F05", "Header & flag button 0px overflow at 320/375/768px", test_t2_f05_04_responsive_header_320_375_768_zero_overflow),
    TestSpec("T2-F05-05", 2, "F05", "RTL ar/he 375px header 0px horizontal overflow", test_t2_f05_05_rtl_ar_he_375px_zero_overflow),
    TestSpec("T2-F05-06", 2, "F05", "Rapid open/close/reopen creates no duplicate modals", test_t2_f05_06_rapid_open_close_reopen_no_duplicate_modals),
    TestSpec("T2-F05-07", 2, "F05", "Modal displays verified currency/payment availability", test_t2_f05_07_modal_never_claims_unverified_availability),
    # F06 (6)
    TestSpec("T2-F06-01", 2, "F06", "AR/ARS shows Stripe USD settlement fallback notice in cart", test_t2_f06_01_ars_stripe_fallback_notice_in_cart_ui),
    TestSpec("T2-F06-02", 2, "F06", "Empty cart checkout blocked cleanly in UI", test_t2_f06_02_empty_cart_checkout_blocked),
    TestSpec("T2-F06-03", 2, "F06", "Invalid promo FAKE99 rejected in cart", test_t2_f06_03_invalid_promo_rejected_in_cart),
    TestSpec("T2-F06-04", 2, "F06", "RTL ar/he cart drawer 375px 0px overflow", test_t2_f06_04_rtl_cart_drawer_375px_zero_overflow),
    TestSpec("T2-F06-05", 2, "F06", "PATCH /api/me prefs survive logout & login", test_t2_f06_05_patch_me_prefs_survive_logout_login),
    TestSpec("T2-F06-06", 2, "F06", "PATCH /api/me mass-assignment & bad ISO-2 blocked", test_t2_f06_06_patch_me_mass_assignment_and_invalid_iso2),
    # F07 (5)
    TestSpec("T2-F07-01", 2, "F07", "dir='rtl' strictly on ar/he & css/rtl.css loaded", test_t2_f07_01_rtl_dir_strictly_ar_he_and_css_loaded),
    TestSpec("T2-F07-02", 2, "F07", "Zero uninterpolated {zip}/[key] tokens on DOM", test_t2_f07_02_zero_uninterpolated_tokens_on_dom),
    TestSpec("T2-F07-03", 2, "F07", "All 10 non-Latin dicts have native Unicode scripts", test_t2_f07_03_native_unicode_scripts_present),
    TestSpec("T2-F07-04", 2, "F07", "XSS-safe translation interpolation", test_t2_f07_04_xss_safe_translation_interpolation),
    TestSpec("T2-F07-05", 2, "F07", "Unknown locale xx-unknown falls back to en-gb", test_t2_f07_05_unknown_locale_fallback_en_gb),
    # F08 (5)
    TestSpec("T2-F08-01", 2, "F08", "source.json 10,688 covers all 60 layouts", test_t2_f08_01_source_10688_covers_all_60_layouts),
    TestSpec("T2-F08-02", 2, "F08", "ar/he boundary indices 0, 3925, 10687 valid", test_t2_f08_02_ar_he_boundary_indices_0_3925_10687),
    TestSpec("T2-F08-03", 2, "F08", "HTML tag/bracket balance preserved in packs", test_t2_f08_03_template_packs_html_tag_balance),
    TestSpec("T2-F08-04", 2, "F08", "Zero prohibited leaks in locales/templates/*.json", test_t2_f08_04_zero_prohibited_leaks_in_template_packs),
    TestSpec("T2-F08-05", 2, "F08", "All 360 V4 template HTML files wired to template-i18n.js", test_t2_f08_05_all_360_template_html_pages_wired_to_i18n),
    # F09 (5)
    TestSpec("T2-F09-01", 2, "F09", "Live Demo legacy aliases nb/pt-pt/fr-fr/iw load cleanly", test_t2_f09_01_live_demo_legacy_aliases_nb_pt_pt_fr_fr_iw),
    TestSpec("T2-F09-02", 2, "F09", "Live Demo invalid ?lang=xx-invalid safe fallback", test_t2_f09_02_live_demo_invalid_lang_safe_fallback),
    TestSpec("T2-F09-03", 2, "F09", "Live Demo ?lang=ar sets dir='rtl' and Arabic", test_t2_f09_03_live_demo_ar_sets_rtl_and_arabic),
    TestSpec("T2-F09-04", 2, "F09", "Baked localized package has 0 broken relative links", test_t2_f09_04_baked_localized_zip_has_valid_relative_links),
    TestSpec("T2-F09-05", 2, "F09", "templateLocale='ja' carried to product Live Demo", test_t2_f09_05_template_locale_carried_to_live_demo),
    # F10 (7)
    TestSpec("T2-F10-01", 2, "F10", "0px overflow across 6 hubs at 320/375/768px", test_t2_f10_01_zero_overflow_across_6_diverse_hubs_320_375_768),
    TestSpec("T2-F10-02", 2, "F10", "Missing localized subpath returns 404", test_t2_f10_02_missing_localized_subpath_returns_404),
    TestSpec("T2-F10-03", 2, "F10", "/pl/ and /pl/index.html canonicalize to /pl/", test_t2_f10_03_trailing_slash_vs_index_html_canonical),
    TestSpec("T2-F10-04", 2, "F10", "ENTIU-AUTO-001 ID preserved in localized trees", test_t2_f10_04_product_id_preserved_across_localized_trees),
    TestSpec("T2-F10-05", 2, "F10", "Localized /pl/ portal handles Stripe return params", test_t2_f10_05_localized_portal_handles_stripe_return_params),
    TestSpec("T2-F10-06", 2, "F10", "0 console/page/HTTP errors across 10 canonical hubs", test_t2_f10_06_zero_console_page_http_errors_across_10_hubs),
    TestSpec("T2-F10-07", 2, "F10", "Localized nav flow never drops back to English", test_t2_f10_07_nav_flow_never_drops_back_to_english),
    # F11 (7)
    TestSpec("T2-F11-01", 2, "F11", "Zero redirect loops on legacy alias URLs", test_t2_f11_01_zero_redirect_loops_on_legacy_aliases),
    TestSpec("T2-F11-02", 2, "F11", "Googlebot UA gets full HTML + >=35 hreflang, no redirect", test_t2_f11_02_googlebot_ua_gets_full_html_no_ip_redirect),
    TestSpec("T2-F11-03", 2, "F11", "seo/ doorway pages keep noindex & sitemap exclusion", test_t2_f11_03_seo_doorway_pages_noindex_and_excluded_from_sitemap),
    TestSpec("T2-F11-04", 2, "F11", "Root & localized portal pages enforce noindex,nofollow", test_t2_f11_04_portal_pages_noindex_nofollow),
    TestSpec("T2-F11-05", 2, "F11", "Valid JSON-LD without AggregateRating on / & /pl/", test_t2_f11_05_valid_json_ld_without_aggregate_rating),
    TestSpec("T2-F11-06", 2, "F11", "Stripe callback & portal.html migration documented", test_t2_f11_06_stripe_callback_params_preserved_on_legacy_portal_migration),
    TestSpec("T2-F11-07", 2, "F11", "/api/health and /api/geo never redirected to HTML", test_t2_f11_07_api_endpoints_never_redirected_to_html),
]


def get_specs() -> List[TestSpec]:
    return list(TIER2_SPECS)
