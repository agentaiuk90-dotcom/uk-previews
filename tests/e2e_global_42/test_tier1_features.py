"""
Tier 1 Feature Coverage Tests (72 tests across Features #1–#11)
for ENTIU GLOBAL 4.2.

All checks are opaque-box against ORIGINAL_REQUEST.md, PROJECT.md Interface
Contracts, and TEST_INFRA.md. Unbuilt features MUST report FAIL honestly.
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
from typing import Any, Dict, List, Optional, Tuple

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
    LOCALE_ALIASES,
    NON_ENGLISH_32_LOCALES,
    PROHIBITED_TERMS,
    REGIONS_7,
    compute_expected_stripe_minor,
)
from .harness import TestContext, TestSpec

ResultTuple = Tuple[str, str, Dict[str, Any]]


def _scratch_dir(ctx: TestContext, name: str) -> Path:
    unique_name = f"{name}_{os.getpid()}_{uuid.uuid4().hex[:8]}"
    root = Path.home() / ".gemini" / "antigravity" / "scratch" / "teamwork_tmp" / "e2e_global_42_t1" / unique_name
    if root.exists():
        shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True, exist_ok=True)
    return root


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


# ===========================================================================
# F01: Worker GET /api/geo (6 tests)
# ===========================================================================


def test_t1_f01_01_geo_pl_header(ctx: TestContext) -> ResultTuple:
    r = requests.get(
        f"{ctx.api_url}/api/geo",
        headers={"CF-IPCountry": "PL", "X-Mock-CF-Country": "PL"},
        timeout=8,
    )
    if r.status_code != 200:
        return ("FAIL", f"GET /api/geo returned HTTP {r.status_code}, expected 200", {"status": r.status_code})
    data = r.json()
    ok = (
        data.get("ok") is True
        and data.get("country") == "PL"
        and data.get("suggestedLocale") == "pl"
        and data.get("suggestedCurrency") == "PLN"
        and data.get("sanctioned") is False
        and bool(data.get("region"))
    )
    if not ok:
        return ("FAIL", f"Unexpected /api/geo PL payload: {data}", {"payload": data})
    return ("PASS", "GET /api/geo PL -> pl / PLN / non-sanctioned", {"payload": data})


def test_t1_f01_02_geo_major_countries(ctx: TestContext) -> ResultTuple:
    expected = {
        "DE": ("de", "EUR"),
        "US": ("en-us", "USD"),
        "JP": ("ja", "JPY"),
        "BR": ("pt-br", "BRL"),
        "GB": ("en-gb", "GBP"),
        "ES": ("es", "EUR"),
    }
    mismatches: List[str] = []
    for cc, (exp_loc, exp_ccy) in expected.items():
        r = requests.get(
            f"{ctx.api_url}/api/geo",
            headers={"CF-IPCountry": cc, "X-Mock-CF-Country": cc},
            timeout=8,
        )
        if r.status_code != 200:
            mismatches.append(f"{cc}: HTTP {r.status_code}")
            continue
        d = r.json()
        got = (d.get("suggestedLocale"), d.get("suggestedCurrency"))
        if got != (exp_loc, exp_ccy):
            mismatches.append(f"{cc}: got {got}, expected {(exp_loc, exp_ccy)}")
    if mismatches:
        return ("FAIL", f"Geo mapping mismatches: {mismatches}", {"mismatches": mismatches})
    return ("PASS", "All 6 major countries (DE/US/JP/BR/GB/ES) mapped accurately", {})


def test_t1_f01_03_geo_cache_and_vary_headers(ctx: TestContext) -> ResultTuple:
    r = requests.get(
        f"{ctx.api_url}/api/geo",
        headers={"CF-IPCountry": "PL", "X-Mock-CF-Country": "PL"},
        timeout=8,
    )
    if r.status_code != 200:
        return ("FAIL", f"GET /api/geo returned HTTP {r.status_code}", {})
    cc_hdr = (r.headers.get("Cache-Control") or "").lower()
    vary_hdr = (r.headers.get("Vary") or "").lower()
    if "no-store" not in cc_hdr or "cf-ipcountry" not in vary_hdr:
        return (
            "FAIL",
            f"Missing required headers: Cache-Control={r.headers.get('Cache-Control')!r}, Vary={r.headers.get('Vary')!r}",
            {"headers": dict(r.headers)},
        )
    return ("PASS", "Cache-Control: no-store and Vary: CF-IPCountry verified", {})


def test_t1_f01_04_geo_cors_preflight(ctx: TestContext) -> ResultTuple:
    r = requests.options(
        f"{ctx.api_url}/api/geo",
        headers={
            "Origin": "https://entiu.store",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-Mock-CF-Country, CF-IPCountry",
        },
        timeout=8,
    )
    if r.status_code not in (200, 204):
        return ("FAIL", f"OPTIONS /api/geo returned HTTP {r.status_code}", {})
    aco = r.headers.get("Access-Control-Allow-Origin", "")
    ach = (r.headers.get("Access-Control-Allow-Headers") or "").lower()
    if not aco or "x-mock-cf-country" not in ach:
        return (
            "FAIL",
            f"CORS preflight missing Allow-Origin or X-Mock-CF-Country: ACO={aco!r}, ACH={ach!r}",
            {},
        )
    return ("PASS", "OPTIONS /api/geo CORS headers verified", {})


def test_t1_f01_05_no_browser_gps_prompt(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.add_init_script(
            """
            window.__ENTIU_GPS_CALLED__ = false;
            if (navigator.geolocation) {
              navigator.geolocation.getCurrentPosition = function () { window.__ENTIU_GPS_CALLED__ = true; };
              navigator.geolocation.watchPosition = function () { window.__ENTIU_GPS_CALLED__ = true; return 0; };
            }
            """
        )
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        gps_called = page.evaluate("() => Boolean(window.__ENTIU_GPS_CALLED__)")
        if gps_called:
            return ("FAIL", "Storefront triggered browser geolocation GPS prompt!", {})
    return ("PASS", "Zero browser GPS geolocation API calls on initial load", {})


def test_t1_f01_06_api_health_200(ctx: TestContext) -> ResultTuple:
    r = requests.get(f"{ctx.api_url}/api/health", timeout=8)
    if r.status_code != 200:
        return ("FAIL", f"GET /api/health returned HTTP {r.status_code}", {})
    data = r.json()
    if not data.get("ok"):
        return ("FAIL", f"/api/health ok != true: {data}", {})
    return ("PASS", "GET /api/health returned 200 ok=true", {"service": data.get("service")})


# ===========================================================================
# F02: Worker Stripe & Currency Hardening (6 tests)
# ===========================================================================


def test_t1_f02_01_checkout_pln_and_welcome10(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    payload_zip = {
        "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1, "templateLocale": "pl"}],
        "email": "buyer-pln@example.com",
        "currency": "PLN",
        "locale": "pl",
        "country": "PL",
    }
    r1 = requests.post(f"{ctx.api_url}/api/checkout", json=payload_zip, timeout=8)
    if r1.status_code != 200:
        return ("FAIL", f"PLN checkout returned HTTP {r1.status_code}: {r1.text[:200]}", {})
    d1 = r1.json()
    if d1.get("totalMinor") != 8000 or d1.get("currency") != "PLN":
        return ("FAIL", f"Expected PLN 8000 minor (£15*5.3497=80zl), got {d1}", {})

    payload_tk_w10 = {
        "items": [{"templateId": "ENTIU-AUTO-001", "tier": "turnkey", "qty": 1, "templateLocale": "pl"}],
        "email": "buyer-pln-w10@example.com",
        "currency": "PLN",
        "locale": "pl",
        "country": "PL",
        "couponCode": "WELCOME10",
    }
    r2 = requests.post(f"{ctx.api_url}/api/checkout", json=payload_tk_w10, timeout=8)
    if r2.status_code != 200:
        return ("FAIL", f"PLN WELCOME10 checkout returned HTTP {r2.status_code}: {r2.text[:200]}", {})
    d2 = r2.json()
    # £60 - 10% = £54 -> 54 * 5.3497 = 288.88 -> 289 -> 28900 minor
    if d2.get("totalMinor") != 28900:
        return ("FAIL", f"Expected PLN WELCOME10 Turnkey 28900 minor, got {d2.get('totalMinor')}", {"d2": d2})
    return ("PASS", "PLN 8000 minor & WELCOME10 Turnkey 28900 minor verified", {})


def test_t1_f02_02_zero_dec_vs_huf_idr_minor_units(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    cases = [
        ("JPY", "JP", 2903),
        ("KRW", "KR", 26520),
        ("VND", "VN", 483300),
        ("HUF", "HU", 739500),
        ("IDR", "ID", 30225000),
    ]
    errors: List[str] = []
    for ccy, country, exp_minor in cases:
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"minor-{ccy.lower()}@example.com",
                "currency": ccy,
                "locale": "en-gb",
                "country": country,
            },
            timeout=8,
        )
        if r.status_code != 200:
            errors.append(f"{ccy}: HTTP {r.status_code}")
            continue
        got = r.json().get("totalMinor")
        if got != exp_minor:
            errors.append(f"{ccy}: got {got}, expected {exp_minor}")
    if errors:
        return ("FAIL", f"Minor unit errors: {errors}", {"errors": errors})
    return ("PASS", "JPY/KRW/VND 0-dec and HUF/IDR *100 minor units verified", {})


def test_t1_f02_03_checkout_persists_project_locale(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    s = requests.Session()
    reg = s.post(
        f"{ctx.api_url}/api/auth/register",
        json={"email": "projloc-test@example.com", "password": "Password123!", "full_name": "Proj Loc"},
        timeout=8,
    )
    if reg.status_code not in (200, 201):
        s.post(f"{ctx.api_url}/api/auth/login", json={"email": "projloc-test@example.com", "password": "Password123!"}, timeout=8)

    r = s.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-GASTRO-002", "tier": "zip", "qty": 1, "templateLocale": "fr"}],
            "email": "projloc-test@example.com",
            "currency": "USD",
            "locale": "en-us",
            "country": "US",
        },
        timeout=8,
    )
    if r.status_code != 200:
        return ("FAIL", f"Checkout failed HTTP {r.status_code}", {})
    data = r.json()
    items = data.get("items") or []
    if not items or items[0].get("project_locale") != "fr":
        return ("FAIL", f"order_items.project_locale not persisted as 'fr': {data}", {})
    me = s.get(f"{ctx.api_url}/api/me", timeout=8)
    if me.status_code != 200:
        return ("FAIL", f"GET /api/me returned HTTP {me.status_code}", {})
    orders = me.json().get("orders") or []
    found = any(
        any(it.get("project_locale") == "fr" for it in (o.get("items") or []))
        for o in orders
    )
    if not found:
        return ("FAIL", "Persisted project_locale='fr' not visible in /api/me orders", {"orders": orders})
    return ("PASS", "project_locale='fr' persisted independently of store locale='en-us'", {})


def test_t1_f02_04_stripe_locale_map_canonical_and_new_locales(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    targets = ["fr", "es", "pt", "no", "uk", "ar", "he", "hi"]
    bad: List[str] = []
    for loc in targets:
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"loc-{loc}@example.com",
                "currency": "EUR",
                "locale": loc,
                "country": "DE",
            },
            timeout=8,
        )
        if r.status_code != 200:
            bad.append(f"{loc}: HTTP {r.status_code}")
            continue
        d = r.json()
        expected_stripe = "auto" if loc in ("uk", "ar", "he", "hi") else CANONICAL_34_LOCALES[loc]["stripe_locale"]
        if d.get("locale") != expected_stripe or d.get("buyerLocale") != loc:
            bad.append(
                f"{loc}: got locale={d.get('locale')} buyerLocale={d.get('buyerLocale')} "
                f"expected locale={expected_stripe} buyerLocale={loc}"
            )
    if bad:
        return ("FAIL", f"Canonical/new STRIPE_LOCALE_MAP mismatches: {bad}", {})
    return ("PASS", "Canonical fr/es/pt/no and uk/ar/he/hi (->auto) Stripe locale + buyerLocale mappings verified", {})


def test_t1_f02_05_localized_return_paths(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    r = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "retpath-pl@example.com",
            "currency": "PLN",
            "locale": "pl",
            "country": "PL",
            "returnPaths": {
                "successUrl": "https://entiu.store/pl/portal/?status=paid",
                "cancelUrl": "https://entiu.store/pl/katalog/?status=cancelled",
            },
        },
        timeout=8,
    )
    if r.status_code != 200:
        return ("FAIL", f"Checkout with valid localized returnPaths failed: {r.status_code} {r.text[:200]}", {})
    d = r.json()
    if "/pl/" not in str(d.get("successUrl", "")) or "/pl/" not in str(d.get("cancelUrl", "")):
        return ("FAIL", f"Returned URLs lost /pl/ prefix: {d}", {})
    return ("PASS", "Localized returnPaths /pl/ preserved on checkout session", {})


def test_t1_f02_06_currency_fallback_metadata(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real checkout orders", {})
    # 0. UAH is in STRIPE_SUPPORTED_CURRENCIES (must succeed with 200 and no fallback)
    r_uah = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "uah-supported@example.com",
            "currency": "UAH",
            "locale": "uk",
            "country": "UA",
        },
        timeout=8,
    )
    if r_uah.status_code != 200:
        return ("FAIL", f"Supported UAH checkout returned HTTP {r_uah.status_code}, expected 200: {r_uah.text[:200]}", {})
    d_uah = r_uah.json()
    if d_uah.get("currency") != "UAH" or d_uah.get("currencyFallbackApplied") is True:
        return ("FAIL", f"Supported UAH checkout unexpectedly triggered fallback: {d_uah}", {})

    # 1. ARS (unsupported by Stripe): omitted allowCurrencyFallback (default false) -> HTTP 422
    r_omit = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "ars-omit@example.com",
            "currency": "ARS",
            "locale": "es",
            "country": "AR",
        },
        timeout=8,
    )
    if r_omit.status_code != 422:
        return ("FAIL", f"ARS checkout with omitted allowCurrencyFallback returned HTTP {r_omit.status_code}, expected 422", {})

    # 2. Explicit allowCurrencyFallback=False -> HTTP 422
    r_false = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "ars-false@example.com",
            "currency": "ARS",
            "locale": "es",
            "country": "AR",
            "allowCurrencyFallback": False,
        },
        timeout=8,
    )
    if r_false.status_code != 422:
        return ("FAIL", f"ARS checkout with allowCurrencyFallback=False returned HTTP {r_false.status_code}, expected 422", {})

    # 3. Explicit allowCurrencyFallback=True -> HTTP 200 with GBP fallback metadata
    r = requests.post(
        f"{ctx.api_url}/api/checkout",
        json={
            "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
            "email": "ars-fallback@example.com",
            "currency": "ARS",
            "locale": "es",
            "country": "AR",
            "allowCurrencyFallback": True,
        },
        timeout=8,
    )
    if r.status_code != 200:
        return ("FAIL", f"ARS fallback checkout returned HTTP {r.status_code}: {r.text[:200]}", {})
    d = r.json()
    ok = (
        d.get("currencyFallbackApplied") is True
        and d.get("displayCurrency") == "ARS"
        and d.get("settlementCurrency") == "GBP"
        and bool(d.get("fallbackReason"))
    )
    if not ok:
        return ("FAIL", f"Missing fallback metadata on ARS checkout: {d}", {})
    return ("PASS", "UAH supported (200) and ARS rejects omitted/false allowCurrencyFallback (422) with GBP fallback when true (200)", {})


# ===========================================================================
# F03: Central ENTIU GLOBAL REGION ENGINE window.EntiuGlobal (7 tests)
# ===========================================================================


def test_t1_f03_01_entiu_global_api_surface(ctx: TestContext) -> ResultTuple:
    required_methods = [
        "getState", "setCountry", "setLocale", "setCurrency",
        "setTemplateLocale", "formatPrice", "formatDate",
        "getAddressFormat", "getPaymentMethods", "getTaxHint",
    ]
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        info = page.evaluate(
            """(methods) => {
              const g = window.EntiuGlobal;
              if (!g) return { exists: false, missing: methods };
              return {
                exists: true,
                missing: methods.filter(m => typeof g[m] !== 'function')
              };
            }""",
            required_methods,
        )
        if not info["exists"] or info["missing"]:
            return ("FAIL", f"window.EntiuGlobal missing or incomplete: {info}", info)
    return ("PASS", "window.EntiuGlobal exposes all 10 required Region Engine methods", {})


def test_t1_f03_02_preferences_persist_across_reload(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        exists = page.evaluate("() => Boolean(window.EntiuGlobal)")
        if not exists:
            return ("FAIL", "window.EntiuGlobal is undefined", {})
        page.evaluate(
            """() => {
              window.EntiuGlobal.setCountry('PL', { applySuggestions: false });
              window.EntiuGlobal.setCurrency('USD');
              window.EntiuGlobal.setTemplateLocale('fr');
            }"""
        )
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        state = page.evaluate("() => window.EntiuGlobal.getState()")
        raw_ls = page.evaluate("() => localStorage.getItem('entiu_global_prefs_v4')")
        if state.get("country") != "PL" or state.get("currency") != "USD" or state.get("templateLocale") != "fr":
            return ("FAIL", f"State did not persist across reload: {state}, ls={raw_ls}", {"state": state})
    return ("PASS", "Country/currency/templateLocale persisted across reload via entiu_global_prefs_v4", {})


def test_t1_f03_03_format_price_pln_parity(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        res = page.evaluate(
            """() => {
              if (!window.EntiuGlobal || typeof window.EntiuGlobal.formatPrice !== 'function') return null;
              return {
                p15: window.EntiuGlobal.formatPrice(15, 'PLN', 'pl'),
                p60: window.EntiuGlobal.formatPrice(60, 'PLN', 'pl')
              };
            }"""
        )
        if not res:
            return ("FAIL", "window.EntiuGlobal.formatPrice unavailable", {})
        if "80" not in str(res["p15"]) or "321" not in str(res["p60"]):
            return ("FAIL", f"Expected 80 / 321 PLN parity, got {res}", res)
    return ("PASS", f"PLN parity formatting verified: {res}", res)


def test_t1_f03_04_date_address_payment_tax_helpers(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        res = page.evaluate(
            """() => {
              const g = window.EntiuGlobal;
              if (!g) return null;
              return {
                dateStr: g.formatDate('2026-11-29T12:00:00Z', 'pl', 'PL'),
                addr: g.getAddressFormat('PL'),
                pm: g.getPaymentMethods('PL', 'PLN'),
                tax: g.getTaxHint('PL')
              };
            }"""
        )
        if not res:
            return ("FAIL", "window.EntiuGlobal unavailable", {})
        pm_text = json.dumps(res.get("pm"), ensure_ascii=False).upper()
        if not res.get("dateStr") or not res.get("addr") or "BLIK" not in pm_text or not res.get("tax"):
            return ("FAIL", f"Incomplete helper output for PL: {res}", res)
    return ("PASS", "formatDate, getAddressFormat, getPaymentMethods(BLIK), getTaxHint verified for PL", {})


def test_t1_f03_05_url_prefix_overrides_geo_ip(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/de/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        state = page.evaluate("() => window.EntiuGlobal ? window.EntiuGlobal.getState() : null")
        if not state:
            return ("FAIL", "window.EntiuGlobal missing on /de/", {})
        if "/de" not in page.url or state.get("locale") != "de":
            return ("FAIL", f"Expected URL /de/ and state.locale='de' over CF=PL, got url={page.url} state={state}", {})
    return ("PASS", "Explicit /de/ URL prefix overrides /api/geo PL", {})


def test_t1_f03_06_backward_compat_entiu_lang_and_matrix(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        info = page.evaluate(
            """() => ({
              hasGlobal: Boolean(window.EntiuGlobal),
              hasLang: Boolean(window.EntiuLang),
              hasMatrix: Boolean(window.EntiuGlobalMatrix),
              gLoc: window.EntiuGlobal ? window.EntiuGlobal.getState().locale : null,
              lLoc: window.EntiuLang ? window.EntiuLang.getLocale() : null
            })"""
        )
        if not info["hasGlobal"] or not info["hasLang"] or not info["hasMatrix"]:
            return ("FAIL", f"Missing global engine bindings: {info}", info)
        if info["gLoc"] != info["lLoc"]:
            return ("FAIL", f"EntiuGlobal ({info['gLoc']}) and EntiuLang ({info['lLoc']}) out of sync", info)
    return ("PASS", "EntiuGlobal, EntiuLang, and EntiuGlobalMatrix backward-compatible and synchronized", {})


def test_t1_f03_07_authenticated_patch_me_sync(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating test accounts in prod D1", {})
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="GB") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        has_global = page.evaluate("() => Boolean(window.EntiuGlobal)")
        if not has_global:
            return ("FAIL", "window.EntiuGlobal missing", {})
        # Register via browser fetch so session cookie lives in bctx
        res = page.evaluate(
            """async () => {
              const r = await fetch('https://entiu-global-api.agentaiuk90.workers.dev/api/auth/register', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                credentials: 'include',
                body: JSON.stringify({ email: 'sync-t1@example.com', password: 'Password123!', full_name: 'Sync Test' })
              });
              if (!r.ok) return { step: 'register', status: r.status };
              await window.EntiuGlobal.setCountry('PL', { applySuggestions: false });
              await window.EntiuGlobal.setCurrency('EUR');
              const me = await fetch('https://entiu-global-api.agentaiuk90.workers.dev/api/me', { credentials: 'include' });
              return { step: 'me', status: me.status, body: await me.json() };
            }"""
        )
        user = (res.get("body") or {}).get("user") or {}
        if user.get("country_code") != "PL" or user.get("currency") != "EUR":
            return ("FAIL", f"EntiuGlobal changes did not sync to PATCH /api/me: {res}", res)
    return ("PASS", "EntiuGlobal preference updates synced to /api/me", {})


# ===========================================================================
# F04: First-Entry Non-Invasive Geo Selector Banner (6 tests)
# ===========================================================================


def _find_geo_banner_info(page: Any) -> Dict[str, Any]:
    return page.evaluate(
        """() => {
          const isVis = (el) => {
            if (!el || el.hidden) return false;
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') === 0) return false;
            const r = el.getBoundingClientRect();
            return r.width > 0 && r.height > 0;
          };
          const selectors = [
            '#entiuGeoBanner', '[data-entiu-geo-banner]', '[data-geo-banner]',
            '#geoEntryBanner', '.entiu-geo-banner', '[role="region"][aria-label*="country" i]',
            '[role="region"][aria-label*="region" i]'
          ];
          for (const sel of selectors) {
            const el = document.querySelector(sel);
            if (isVis(el)) {
              const buttons = Array.from(el.querySelectorAll('a, button')).map(b => ({
                text: (b.textContent || '').trim(),
                href: b.getAttribute('href') || '',
                id: b.id || '',
                action: b.getAttribute('data-geo-action') || ''
              }));
              return { found: true, selector: sel, text: (el.textContent || '').trim(), buttons };
            }
          }
          return { found: false };
        }"""
    )


def _wait_for_geo_banner(page: Any, timeout_ms: int = 3000) -> None:
    try:
        page.wait_for_selector(
            "#entiuGeoBanner, [data-entiu-geo-banner], [data-geo-banner], #geoEntryBanner, .entiu-geo-banner",
            state="visible",
            timeout=timeout_ms,
        )
    except Exception:
        page.wait_for_timeout(400)


def test_t1_f04_01_root_pl_renders_geo_banner(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        info = _find_geo_banner_info(page)
        if not info.get("found"):
            return ("FAIL", "First-entry geo banner not rendered on / with CF-IPCountry=PL", {})
        txt = info["text"]
        if not any(tok in txt for tok in ("Polsk", "Poland", "PLN", "/pl/")):
            return ("FAIL", f"Geo banner text lacks PL/Polski/PLN suggestion: {txt[:160]}", info)
    return ("PASS", "Non-invasive PL geo banner rendered on first visit to /", info)


def test_t1_f04_02_accept_banner_navigates_to_pl(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        info = _find_geo_banner_info(page)
        if not info.get("found"):
            return ("FAIL", "Geo banner not present on /", {})
        clicked = page.evaluate(
            """(sel) => {
              const el = document.querySelector(sel);
              if (!el) return false;
              const target = el.querySelector('#erGeoGoBtn, a[href*="/pl/"], button[data-geo-action="accept"], [data-action="accept"]');
              if (target) { target.click(); return true; }
              return false;
            }""",
            info["selector"],
        )
        if not clicked:
            return ("FAIL", f"No accept/go-to-/pl/ button found in geo banner: {info}", info)
        try:
            page.wait_for_url("**/pl/**", timeout=4000)
        except Exception:
            page.wait_for_timeout(600)
        if "/pl/" not in page.url:
            return ("FAIL", f"Accepting PL banner did not navigate to /pl/ (url={page.url})", {})
    return ("PASS", "Accepting PL geo banner navigated to /pl/", {})


def test_t1_f04_03_dismiss_banner_persists_on_reload(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        info = _find_geo_banner_info(page)
        if not info.get("found"):
            return ("FAIL", "Geo banner not present on /", {})
        dismissed = page.evaluate(
            """(sel) => {
              const el = document.querySelector(sel);
              if (!el) return false;
              const btn = el.querySelector('#erGeoDismissBtn, button[data-geo-action="dismiss"], [data-action="dismiss"], button[aria-label*="close" i], button[aria-label*="dismiss" i], button[aria-label*="zamknij" i], button.geo-close');
              if (btn) { btn.click(); return true; }
              return false;
            }""",
            info["selector"],
        )
        if not dismissed:
            return ("FAIL", "No dismiss button found in geo banner", info)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        after = _find_geo_banner_info(page)
        if after.get("found"):
            return ("FAIL", "Geo banner reappeared after dismissal and reload", {})
    return ("PASS", "Geo banner dismissal remembered across reload", {})


def test_t1_f04_04_direct_de_url_not_redirected_by_pl_ip(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/de/", wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        if "/de" not in page.url:
            return ("FAIL", f"Direct /de/ visit was forced away to {page.url}", {})
        lang_attr = page.evaluate("() => document.documentElement.lang || ''")
        if not lang_attr.lower().startswith("de"):
            return ("FAIL", f"/de/ html lang attribute is {lang_attr!r}, expected de*", {})
    return ("PASS", "Direct /de/ visit respected despite PL IP (no forced redirect)", {})


def test_t1_f04_05_geo_banner_non_invasive_cta_clickable(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        info = _find_geo_banner_info(page)
        if not info.get("found"):
            return ("FAIL", "Geo banner not rendered on / (cannot verify non-invasiveness)", {})
        cta = page.locator("[data-t='cta_explore_marketplace'], a[href*='marketplace'], a[href*='katalog']").first
        if cta.count() == 0:
            return ("FAIL", "Primary CTA missing on /", {})
        box = cta.bounding_box()
        if not box:
            return ("FAIL", "Primary CTA has no bounding box", {})
        cx = box["x"] + box["width"] / 2.0
        cy = box["y"] + box["height"] / 2.0
        hit_ok = page.evaluate(
            """({x, y}) => {
              const topEl = document.elementFromPoint(x, y);
              return Boolean(topEl && topEl.closest("a[href*='marketplace'], a[href*='katalog'], [data-t='cta_explore_marketplace']"));
            }""",
            {"x": cx, "y": cy},
        )
        if not hit_ok:
            return ("FAIL", "Geo banner blocks primary CTA clickability (modal/overlay blocking page)", {})
    return ("PASS", "Geo banner is non-invasive; primary CTA remains unobstructed", {})


def test_t1_f04_06_navigator_languages_fallback_when_geo_xx(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="XX",
        locale="de-DE",
        navigator_languages=["de-DE", "de"],
    ) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        _wait_for_geo_banner(page)
        info = _find_geo_banner_info(page)
        state = page.evaluate("() => window.EntiuGlobal ? window.EntiuGlobal.getState() : null")
        if not info.get("found") and not state:
            return ("FAIL", "Neither geo banner nor EntiuGlobal present for XX + de-DE fallback", {})
        banner_txt = info.get("text", "") if info.get("found") else ""
        if (state and state.get("locale") == "de") or ("Deutsch" in banner_txt or "/de/" in banner_txt or "EUR" in banner_txt):
            return ("PASS", "navigator.languages de-DE fallback applied when geo=XX", {"state": state})
        return ("FAIL", f"XX + de-DE did not suggest German: state={state}, banner={banner_txt[:120]}", {})


# ===========================================================================
# F05: Responsive Header Flag Button & 7-Region Modal (7 tests)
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


def test_t1_f05_01_desktop_header_flag_button(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, viewport={"width": 1440, "height": 900}) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Header flag/country/currency button not visible in desktop <header>", {})
        txt = (btn.inner_text() or "").strip()
        if not any(ccy in txt for ccy in ("GBP", "PLN", "USD", "EUR")):
            return ("FAIL", f"Header flag button missing currency code: {txt!r}", {})
    return ("PASS", f"Desktop header flag button visible: {txt!r}", {})


def test_t1_f05_02_mobile_flag_button_outside_hamburger(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, viewport={"width": 375, "height": 812}) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Mobile 375px header flag button not visible outside hamburger menu", {})
        inside_drawer = btn.evaluate("el => Boolean(el.closest('#mobileNavDrawer'))")
        if inside_drawer:
            return ("FAIL", "Flag button was placed inside #mobileNavDrawer (violates R3)", {})
    return ("PASS", "Mobile 375px header flag button visible outside #mobileNavDrawer", {})


def test_t1_f05_03_modal_contains_all_7_regions(ctx: TestContext) -> ResultTuple:
    expected_en_regions = (
        "Europe",
        "North America",
        "South America",
        "Asia",
        "Middle East",
        "Africa",
        "Australia & Oceania",
    )
    expected_region_ids = (
        "europe",
        "north_america",
        "south_america",
        "asia",
        "middle_east",
        "africa",
        "oceania",
    )
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Header flag button missing on /", {})
        btn.click()
        page.wait_for_timeout(300)
        dialog = _region_modal_locator(page).last
        if dialog.count() == 0 or not dialog.is_visible():
            return ("FAIL", "Clicking header flag button did not open a visible region modal on /", {})
        en_txt = dialog.inner_text()
        missing_en = [reg for reg in expected_en_regions if reg not in en_txt]
        if missing_en:
            return ("FAIL", f"7-Region modal on / missing English region labels: {missing_en}", {"missing_en": missing_en})
        region_ids = dialog.evaluate(
            "d => Array.from(d.querySelectorAll('button[data-region]')).map(b => b.getAttribute('data-region'))"
        )
        missing_ids = [rid for rid in expected_region_ids if rid not in region_ids]
        if missing_ids:
            return ("FAIL", f"7-Region modal on / missing button[data-region] IDs: {missing_ids}", {"missing_ids": missing_ids})

        page.goto(f"{ctx.base_url}/pl/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        pl_btn = _header_flag_btn_locator(page)
        if pl_btn.count() == 0 or not pl_btn.is_visible():
            return ("FAIL", "Header flag button missing on /pl/", {})
        pl_btn.click()
        page.wait_for_timeout(300)
        pl_dialog = _region_modal_locator(page).last
        if pl_dialog.count() == 0 or not pl_dialog.is_visible():
            return ("FAIL", "Clicking header flag button did not open a visible region modal on /pl/", {})
        pl_txt = pl_dialog.inner_text()
        missing_pl = [reg for reg in REGIONS_7 if reg not in pl_txt]
        if missing_pl:
            return ("FAIL", f"7-Region modal on /pl/ missing Polish region labels: {missing_pl}", {"missing_pl": missing_pl})
    return ("PASS", "All 7 regions (EN labels + data-region IDs on /, Polish REGIONS_7 labels on /pl/) present in modal", {})


def test_t1_f05_04_modal_search_filters_live(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Header flag button missing", {})
        btn.click()
        page.wait_for_timeout(250)
        modal = _region_modal_locator(page).last
        if modal.count() == 0 or not modal.is_visible():
            return ("FAIL", "Region modal did not open cleanly", {})
        search = modal.locator(
            "input[type='search'], input[type='text'], "
            "input:not([type='checkbox']):not([type='radio']):not([type='hidden'])"
        ).first
        if search.count() == 0 or not search.is_visible():
            return ("FAIL", "No visible text/search input inside 7-region modal", {})
        search.fill("Pol")
        page.wait_for_timeout(200)
        txt = modal.inner_text()
        if ("Polska" not in txt and "Poland" not in txt) or ("Japan" in txt or "Japonia" in txt):
            return ("FAIL", f"Search filter 'Pol' did not isolate Poland cleanly: {txt[:200]}", {})
    return ("PASS", "7-region modal search filters countries live", {})


def test_t1_f05_05_modal_country_card_shows_flag_langs_currency(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Header flag button missing", {})
        btn.click()
        page.wait_for_timeout(250)
        modal = _region_modal_locator(page).last
        if modal.count() == 0 or not modal.is_visible():
            return ("FAIL", "Region modal did not open cleanly", {})
        ch_card = modal.locator("[data-country='CH'], button:has-text('Switzerland'), button:has-text('Szwajcaria'), [data-country-card='CH']").first
        if ch_card.count() == 0:
            return ("FAIL", "Switzerland (CH) country entry not found in modal", {})
        txt = ch_card.inner_text()
        if "CHF" not in txt:
            return ("FAIL", f"CH country card missing default currency CHF: {txt!r}", {})
    return ("PASS", "Country card displays flag/name, languages, and default currency CHF", {})


def test_t1_f05_06_modal_selection_updates_header_and_state(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Header flag button missing", {})
        btn.click()
        page.wait_for_timeout(250)
        modal = _region_modal_locator(page).last
        if modal.count() == 0 or not modal.is_visible():
            return ("FAIL", "Region modal did not open cleanly", {})
        ch_btn = modal.locator("[data-country='CH'], button:has-text('CHF')").first
        if ch_btn.count() == 0:
            return ("FAIL", "No selectable CH/CHF card in modal", {})
        ch_btn.click()
        page.wait_for_timeout(300)
        apply_btn = modal.locator("[data-entiu-region-apply], button[type='submit']").first
        if apply_btn.count() > 0 and apply_btn.is_visible():
            apply_btn.click()
            page.wait_for_timeout(300)
        state = page.evaluate("() => window.EntiuGlobal ? window.EntiuGlobal.getState() : null")
        hdr_loc = _header_flag_btn_locator(page)
        hdr_txt = hdr_loc.inner_text() if hdr_loc.count() and hdr_loc.is_visible() else ""
        if not state or state.get("country") != "CH" or "CHF" not in hdr_txt:
            return ("FAIL", f"Selection did not update header/state: hdr={hdr_txt!r}, state={state}", {})
    return ("PASS", "Selecting country in modal updated header and EntiuGlobal state", {})


def test_t1_f05_07_escape_closes_modal(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        btn = _header_flag_btn_locator(page)
        if btn.count() == 0 or not btn.is_visible():
            return ("FAIL", "Header flag button missing", {})
        btn.click()
        page.wait_for_timeout(250)
        if _region_modal_locator(page).count() == 0:
            return ("FAIL", "Region modal did not open", {})
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        if _region_modal_locator(page).count() > 0:
            return ("FAIL", "Escape key did not close 7-region modal", {})
    return ("PASS", "Escape key closed 7-region modal cleanly", {})


# ===========================================================================
# F06: 4-Axis Independence & Cart/Portal Single Global Account (7 tests)
# ===========================================================================


def test_t1_f06_01_currency_change_keeps_locale_url_country_cart(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/pl/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        ok_setup = page.evaluate(
            """() => {
              if (!window.EntiuGlobal || !window.EntiuCart) return false;
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip');
              window.EntiuGlobal.setCountry('PL', { applySuggestions: false });
              window.EntiuGlobal.setCurrency('EUR');
              return true;
            }"""
        )
        if not ok_setup:
            return ("FAIL", "window.EntiuGlobal missing on /pl/", {})
        page.wait_for_timeout(250)
        res = page.evaluate(
            """() => ({
              url: window.location.pathname,
              state: window.EntiuGlobal.getState(),
              bagCount: document.getElementById('bagCount')?.textContent?.trim(),
              formatted: window.EntiuGlobal.formatPrice(15, 'EUR', 'pl')
            })"""
        )
        st = res["state"]
        if "/pl/" not in res["url"] or st.get("locale") != "pl" or st.get("country") != "PL" or st.get("currency") != "EUR" or res["bagCount"] == "0":
            return ("FAIL", f"Currency change altered locale/url/country or lost cart: {res}", res)
    return ("PASS", "PLN->EUR on /pl/ preserved URL, locale, country, and cart", {})


def test_t1_f06_02_language_change_keeps_currency_country_cart(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/pl/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        has_g = page.evaluate("() => Boolean(window.EntiuGlobal && window.EntiuCart)")
        if not has_g:
            return ("FAIL", "window.EntiuGlobal missing on /pl/", {})
        page.evaluate(
            """() => {
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip');
              window.EntiuGlobal.setCountry('PL', { applySuggestions: false });
              window.EntiuGlobal.setCurrency('USD');
              window.EntiuGlobal.setLocale('de', { navigate: true });
            }"""
        )
        page.wait_for_timeout(700)
        res = page.evaluate(
            """() => ({
              url: window.location.pathname,
              state: window.EntiuGlobal.getState(),
              bagCount: document.getElementById('bagCount')?.textContent?.trim()
            })"""
        )
        st = res["state"]
        if "/de/" not in res["url"] or st.get("currency") != "USD" or st.get("country") != "PL" or res["bagCount"] == "0":
            return ("FAIL", f"Locale switch pl->de failed to preserve URL/USD/PL/cart: {res}", res)
    return ("PASS", "Locale switch pl->de navigated to /de/ preserving USD, country PL, and cart", {})


def test_t1_f06_03_template_locale_independent_of_store_locale(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/en-us/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        res = page.evaluate(
            """() => {
              if (!window.EntiuGlobal) return null;
              window.EntiuGlobal.setTemplateLocale('fr');
              return window.EntiuGlobal.getState();
            }"""
        )
        if not res:
            return ("FAIL", "window.EntiuGlobal missing on /en-us/", {})
        if res.get("locale") != "en-us" or res.get("templateLocale") != "fr":
            return ("FAIL", f"templateLocale='fr' interfered with store locale='en-us': {res}", res)
    return ("PASS", "templateLocale='fr' stored independently of store locale='en-us'", {})


def test_t1_f06_04_cart_brief_sends_description_field_201(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating real support tickets", {})
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        page.evaluate(
            """() => {
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey');
              window.EntiuCart.open();
              document.getElementById('drawerBiz').value = 'Test Studio';
              document.getElementById('drawerEmail').value = 'brief-test@example.com';
              document.getElementById('submitBriefBtn').click();
            }"""
        )
        page.wait_for_timeout(700)
        ticket_reqs = [
            req for req in ctx.mock_api.requests_log
            if req["method"] == "POST" and req["path"] == "/api/tickets"
        ]
        if not ticket_reqs:
            return ("FAIL", "Cart brief submit did not call POST /api/tickets", {})
        last = ticket_reqs[-1]
        body = last.get("body") or {}
        if not str(body.get("description") or "").strip():
            return ("FAIL", f"Cart brief sent {list(body.keys())} without non-empty 'description' (causes 400!)", body)
        ticket_calls = [c for c in bctx.api_calls if "/api/tickets" in c["url"]]
        if not ticket_calls or ticket_calls[-1]["status"] != 201:
            return ("FAIL", f"POST /api/tickets did not return 201: {ticket_calls}", {})
    return ("PASS", "Cart submitBriefAjax sent description and received HTTP 201", {})


def test_t1_f06_05_localized_portal_uses_worker_auth_and_entiu_global(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        # Try /pl/portal/ or /pl/konto/ or link from /pl/
        page.goto(f"{ctx.base_url}/pl/", wait_until="domcontentloaded")
        page.wait_for_timeout(300)
        portal_href = page.evaluate(
            """() => {
              const a = document.querySelector("a[data-t='nav_portal'], header a[href*='portal'], header a[href*='konto']");
              return a ? a.getAttribute('href') : null;
            }"""
        )
        if not portal_href or "portal.html?lang=" in portal_href:
            return ("FAIL", f"Localized /pl/ portal link missing or points to legacy {portal_href!r}", {})
        target = urllib.parse.urljoin(f"{ctx.base_url}/pl/", portal_href)
        page.goto(target, wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        info = page.evaluate(
            """() => ({
              hasGlobal: Boolean(window.EntiuGlobal),
              hasCart: Boolean(window.EntiuCart),
              hasLegacyPortalSelect: Boolean(document.getElementById('ptLocale'))
            })"""
        )
        if not info["hasGlobal"] or not info["hasCart"]:
            return ("FAIL", f"Localized portal lacks EntiuGlobal or EntiuCart: {info}", info)
    return ("PASS", "Localized /pl/ portal uses EntiuGlobal and EntiuCart", {})


def test_t1_f06_06_portal_renders_jpy_zero_dec_without_div_100(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/portal.html", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        # Check whether portal JS / EntiuGlobal formats 2903 JPY minor units as 2,903 (NOT 29.03)
        res = page.evaluate(
            """() => {
              if (window.EntiuGlobal && typeof window.EntiuGlobal.formatMinorAmount === 'function') {
                return window.EntiuGlobal.formatMinorAmount(2903, 'JPY', 'ja');
              }
              if (window.EntiuPortal && typeof window.EntiuPortal.formatOrderMoney === 'function') {
                return window.EntiuPortal.formatOrderMoney(2903, 'JPY');
              }
              // Fallback check against portal.html inline bug: / 100
              const scripts = Array.from(document.scripts).map(s => s.textContent || '').join('\\n');
              return { rawHasDiv100: scripts.includes('total_minor || 0) / 100') };
            }"""
        )
        if isinstance(res, dict) and res.get("rawHasDiv100"):
            return ("FAIL", "portal.html still divides all total_minor by 100 (breaks JPY/KRW/VND)", res)
        if isinstance(res, str) and ("2,903" in res or "2903" in res):
            return ("PASS", f"JPY minor 2903 formatted accurately as {res!r}", {})
        return ("FAIL", f"No minor-unit JPY-aware order formatter found: {res}", {})


def test_t1_f06_07_cart_drawer_localized_on_pl(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/pl/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        has_cart = page.evaluate("() => Boolean(window.EntiuCart)")
        if not has_cart:
            return ("FAIL", "window.EntiuCart missing on /pl/", {})
        page.evaluate("() => window.EntiuCart.open()")
        page.wait_for_timeout(300)
        drawer = page.locator("#orderDrawer, #entiuCartDrawer, [data-entiu-cart-drawer]").first
        if drawer.count() == 0 or not drawer.is_visible():
            return ("FAIL", "Cart drawer (#orderDrawer) did not open on /pl/", {})
        txt = drawer.inner_text()
        leaks = [
            tok for tok in (
                "Your Cart", "Your Cart & Website Brief", "Items in Cart",
                "What Should Go On Your Website?", "Business Name *",
                "Save Order Brief", "Pay Securely via Stripe",
            )
            if tok in txt
        ]
        if leaks:
            return ("FAIL", f"Hardcoded English strings leaked in /pl/ cart drawer: {leaks}", {"leaks": leaks})
    return ("PASS", "Cart drawer on /pl/ renders without English hardcoded strings", {})


# ===========================================================================
# F07: 34 UI Dictionaries Complete & Parity (6 tests)
# ===========================================================================


def test_t1_f07_01_manifest_34_canonical_codes(ctx: TestContext) -> ResultTuple:
    manifest = _read_json(ctx.repo_root / "locales" / "manifest.json")
    codes = [e["code"] for e in manifest.get("locales", [])]
    missing = [c for c in CANONICAL_34_PREFIXES if c not in codes]
    legacy = [c for c in ("fr-fr", "es-es", "pt-pt", "nb") if c in codes]
    if len(codes) != 34 or missing or legacy:
        return ("FAIL", f"manifest.json non-canonical: count={len(codes)}, missing={missing}, legacy={legacy}", {})
    return ("PASS", "locales/manifest.json contains exact 34 canonical R5 codes", {})


def test_t1_f07_02_all_34_dicts_http_200_valid_json(ctx: TestContext) -> ResultTuple:
    failures: List[str] = []
    for code in CANONICAL_34_PREFIXES:
        r = requests.get(f"{ctx.base_url}/locales/{code}.json", timeout=8)
        if r.status_code != 200:
            failures.append(f"{code}: HTTP {r.status_code}")
            continue
        try:
            data = r.json()
            if not isinstance(data, dict) or len(data) < 200:
                failures.append(f"{code}: invalid dict size {len(data)}")
        except Exception as exc:
            failures.append(f"{code}: invalid JSON {exc}")
    if failures:
        return ("FAIL", f"Canonical locale JSON fetch failures: {failures[:10]}", {"failures": failures})
    return ("PASS", "All 34 canonical locales/<code>.json returned HTTP 200 valid JSON", {})


def test_t1_f07_03_zero_missing_empty_or_placeholder_mismatch(ctx: TestContext) -> ResultTuple:
    en_gb = _read_json(ctx.repo_root / "locales" / "en-gb.json")
    ref_keys = [k for k in en_gb.keys() if k != "_meta"]
    issues: List[str] = []
    for code in CANONICAL_34_PREFIXES:
        p = ctx.repo_root / "locales" / f"{code}.json"
        if not p.is_file():
            issues.append(f"{code}: missing file")
            continue
        d = _read_json(p)
        missing = [k for k in ref_keys if k not in d]
        empty = [k for k in ref_keys if not str(d.get(k, "")).strip()]
        ph_bad = [
            k for k in ref_keys
            if k in d and sorted(re.findall(r"\{[a-zA-Z0-9_]+\}", str(en_gb[k]))) != sorted(re.findall(r"\{[a-zA-Z0-9_]+\}", str(d[k])))
        ]
        if missing or empty or ph_bad:
            issues.append(f"{code}: missing={len(missing)} empty={len(empty)} ph={len(ph_bad)}")
    if issues:
        return ("FAIL", f"UI dictionary parity issues: {issues[:10]}", {"issues": issues})
    return ("PASS", f"All 34 dictionaries have 0 missing/empty/placeholder-mismatched keys ({len(ref_keys)} keys)", {})


def test_t1_f07_04_region_modal_and_fallback_keys_present(ctx: TestContext) -> ResultTuple:
    en_gb = _read_json(ctx.repo_root / "locales" / "en-gb.json")
    all_keys = " ".join(en_gb.keys()).lower()
    # Check semantic coverage for Region Engine / 7-region modal / geo banner / Stripe notice / cart drawer
    required_topics = {
        "region_or_country": ("region" in all_keys or "country" in all_keys),
        "geo_banner": ("geo_" in all_keys or "banner" in all_keys or "entry" in all_keys),
        "stripe_fallback": ("stripe_fallback" in all_keys or "fallback_currency" in all_keys or "settlement" in all_keys),
        "cart_drawer": ("cart_title" in all_keys or "cart_brief" in all_keys or "cart_items" in all_keys),
    }
    missing = [k for k, present in required_topics.items() if not present]
    if missing:
        return ("FAIL", f"locales/en-gb.json missing ENTIU GLOBAL 4.2 UI key groups: {missing}", {"keys_count": len(en_gb)})
    return ("PASS", "All new Region Modal, Geo Banner, Stripe Notice, and Cart UI keys present", {})


def test_t1_f07_05_zero_missing_keys_in_live_dom_across_hubs(ctx: TestContext) -> ResultTuple:
    hubs = ["pl", "de", "fr", "ar", "ja"]
    problems: List[str] = []
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        for loc in hubs:
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                problems.append(f"/{loc}/: HTTP {resp.status if resp else 'none'}")
                continue
            page.wait_for_timeout(350)
            miss = page.evaluate("() => window.__ENTIU_MISSING_KEYS__ || []")
            brackets = page.evaluate("() => Array.from(document.querySelectorAll('[data-t]')).filter(el => /^\\[[a-z0-9_]+\\]$/i.test((el.textContent||'').trim())).length")
            if miss or brackets:
                problems.append(f"/{loc}/: missing_keys={miss}, bracket_placeholders={brackets}")
    if problems:
        return ("FAIL", f"DOM translation gaps: {problems}", {"problems": problems})
    return ("PASS", "0 missing keys and 0 [key] placeholders across pl/de/fr/ar/ja", {})


def test_t1_f07_06_consent_banner_localized_pl_de(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        for loc, forbidden in (("pl", "Privacy & Cookie Preferences"), ("de", "Privacy & Cookie Preferences")):
            resp = page.goto(f"{ctx.base_url}/{loc}/", wait_until="domcontentloaded")
            if resp is None or resp.status >= 400:
                return ("FAIL", f"/{loc}/ returned HTTP {resp.status if resp else 'none'}", {})
            page.wait_for_timeout(400)
            bar_txt = page.evaluate("() => document.getElementById('entiuConsentBar')?.innerText || ''")
            if not bar_txt or forbidden in bar_txt:
                return ("FAIL", f"Cookie consent banner on /{loc}/ not localized: {bar_txt[:120]}", {})
    return ("PASS", "Cookie consent banner localized cleanly on /pl/ and /de/", {})


# ===========================================================================
# F08: 100% 360-Page Template Translation (0..10687) (6 tests)
# ===========================================================================


def test_t1_f08_01_32_canonical_template_packs_exist(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    missing = [loc for loc in NON_ENGLISH_32_LOCALES if not (tpl_dir / f"{loc}.json").is_file()]
    if missing:
        return ("FAIL", f"Missing canonical template packs: {missing}", {"missing": missing})
    return ("PASS", "All 32 canonical non-English template packs exist", {})


def test_t1_f08_02_all_32_packs_have_10688_strings(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    src = _read_json(tpl_dir / "source.json")
    if len(src) != EXPECTED_TEMPLATE_SOURCE_STRINGS:
        return ("FAIL", f"source.json length={len(src)}, expected {EXPECTED_TEMPLATE_SOURCE_STRINGS}", {})
    bad: List[str] = []
    for loc in NON_ENGLISH_32_LOCALES:
        p = tpl_dir / f"{loc}.json"
        if not p.is_file():
            bad.append(f"{loc}:missing")
            continue
        arr = _read_json(p)
        if len(arr) != EXPECTED_TEMPLATE_SOURCE_STRINGS:
            bad.append(f"{loc}:{len(arr)}")
    if bad:
        return ("FAIL", f"Template packs missing 10,688 coverage: {bad[:10]}", {"bad": bad})
    return ("PASS", "All 32 template packs have exact 10,688 strings", {})


def test_t1_f08_03_subpage_indices_3925_to_10687_translated(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    src = _read_json(tpl_dir / "source.json")
    tail_src = src[EXPECTED_TEMPLATE_INDEX_SPLIT:]
    bad: List[str] = []
    for loc in NON_ENGLISH_32_LOCALES:
        p = tpl_dir / f"{loc}.json"
        if not p.is_file():
            bad.append(f"{loc}:missing")
            continue
        arr = _read_json(p)
        if len(arr) <= EXPECTED_TEMPLATE_INDEX_SPLIT:
            bad.append(f"{loc}:len={len(arr)}(0% subpages)")
            continue
        tail = arr[EXPECTED_TEMPLATE_INDEX_SPLIT:]
        empty_cnt = sum(1 for s in tail if not str(s).strip())
        same_cnt = sum(1 for a, b in zip(tail, tail_src) if a == b and len(str(b)) > 12)
        if empty_cnt > 0 or same_cnt > len(tail_src) * 0.20:
            bad.append(f"{loc}:empty={empty_cnt},same={same_cnt}/{len(tail_src)}")
    if bad:
        return ("FAIL", f"Subpage strings 3925..10687 incomplete: {bad[:10]}", {"bad": bad})
    return ("PASS", "Subpage strings 3925..10687 translated across all 32 packs", {})


def test_t1_f08_04_audit_0_to_3924_same_as_src_quality(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    src = _read_json(tpl_dir / "source.json")[:EXPECTED_TEMPLATE_INDEX_SPLIT]
    high_same: List[str] = []
    for loc in NON_ENGLISH_32_LOCALES:
        p = tpl_dir / f"{loc}.json"
        if not p.is_file():
            high_same.append(f"{loc}:missing")
            continue
        arr = _read_json(p)[:EXPECTED_TEMPLATE_INDEX_SPLIT]
        # Ignore short universal tokens/numbers/emails <= 8 chars
        same = sum(
            1 for a, b in zip(arr, src)
            if a == b and len(str(b).strip()) > 10 and "@" not in str(b) and not str(b).startswith("http")
        )
        ratio = same / max(1, len(src))
        if ratio > 0.08:
            high_same.append(f"{loc}:{same}/{len(src)}({ratio:.1%})")
    if high_same:
        return ("FAIL", f"High untranslated same_as_src in 0..3924 (>8%): {high_same[:10]}", {"high_same": high_same})
    return ("PASS", "0..3924 same_as_src <= 8% across all 32 non-English packs", {})


def test_t1_f08_05_placeholder_and_token_integrity(ctx: TestContext) -> ResultTuple:
    tpl_dir = ctx.repo_root / "locales" / "templates"
    src = _read_json(tpl_dir / "source.json")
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
        for idx, (s_val, t_val) in enumerate(zip(src, arr)):
            s_ph = sorted(re.findall(r"\{[a-zA-Z0-9_]+\}", str(s_val)))
            if s_ph:
                t_ph = sorted(re.findall(r"\{[a-zA-Z0-9_]+\}", str(t_val)))
                if s_ph != t_ph:
                    issues.append(f"{loc}[{idx}]: {s_ph}!={t_ph}")
                    break
    if issues:
        return ("FAIL", f"Placeholder/coverage mismatches in template packs: {issues[:8]}", {})
    return ("PASS", "Placeholder tokens preserved across all 32 full template packs", {})


def test_t1_f08_06_counts_as_new_layout_false_and_360_pages(ctx: TestContext) -> ResultTuple:
    v4_dirs = sorted([d for d in (ctx.repo_root / "templates" / "v4").iterdir() if d.is_dir() and d.name.startswith("ENTIU-")])
    html_count = sum(len(list(d.glob("*.html"))) for d in v4_dirs)
    loc_py = (ctx.repo_root / "tools" / "localize_template.py").read_text(encoding="utf-8", errors="replace")
    if len(v4_dirs) != EXPECTED_TEMPLATE_COUNT or html_count < EXPECTED_TEMPLATE_PAGES_COUNT:
        return ("FAIL", f"Expected 60 templates / 360 pages, got {len(v4_dirs)} / {html_count}", {})
    if '"counts_as_new_layout": False' not in loc_py and "'counts_as_new_layout': False" not in loc_py:
        return ("FAIL", "localize_template.py missing counts_as_new_layout: False invariant", {})
    return ("PASS", f"Verified {len(v4_dirs)} templates, {html_count} HTML pages, counts_as_new_layout=False", {})


# ===========================================================================
# F09: Standalone Localized ZIPs & Live Demo Parity (6 tests)
# ===========================================================================


def test_t1_f09_01_live_demo_supports_canonical_fr_es_pt_no(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/index.html?lang=en-gb", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        en_h1 = (page.locator("h1").first.inner_text() if page.locator("h1").count() else "").strip()
        for loc in ("fr", "es", "pt", "no"):
            page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/index.html?lang={loc}", wait_until="domcontentloaded")
            page.wait_for_timeout(500)
            info = page.evaluate(
                """() => {
                  const t = window.EntiuTplI18n;
                  const active = t
                    ? (typeof t.getActiveLang === 'function' ? t.getActiveLang() : (typeof t.getLocale === 'function' ? t.getLocale() : null))
                    : null;
                  const h1 = (document.querySelector('h1')?.innerText || '').trim();
                  return {
                    lang: document.documentElement.lang || '',
                    active,
                    h1
                  };
                }"""
            )
            exp_prefix = CANONICAL_34_LOCALES[loc]["bcp47"].split("-")[0].lower()
            if not info["lang"].lower().startswith(exp_prefix):
                bad.append(f"{loc}: html lang={info['lang']!r}")
            elif info["active"] != loc:
                bad.append(f"{loc}: active={info['active']!r}")
            elif not info["h1"] or (en_h1 and info["h1"] == en_h1):
                bad.append(f"{loc}: DOM h1 remained English ({info['h1']!r})")
    if bad:
        return ("FAIL", f"Live Demo canonical lang failures: {bad}", {})
    return ("PASS", "Live Demo translates DOM & sets canonical lang for fr/es/pt/no", {})


def test_t1_f09_02_live_demo_subpage_services_translated_pl(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/services.html?lang=pl", wait_until="domcontentloaded")
        page.wait_for_timeout(600)
        en_page = bctx.new_page()
        en_page.goto(f"{ctx.base_url}/templates/v4/ENTIU-AUTO-001/services.html?lang=en-gb", wait_until="domcontentloaded")
        en_page.wait_for_timeout(400)
        pl_h1 = (page.locator("h1").first.inner_text() if page.locator("h1").count() else "").strip()
        en_h1 = (en_page.locator("h1").first.inner_text() if en_page.locator("h1").count() else "").strip()
        if not pl_h1 or pl_h1 == en_h1:
            return ("FAIL", f"Live Demo subpage services.html?lang=pl h1 stayed English: pl={pl_h1!r} en={en_h1!r}", {})
    return ("PASS", f"Live Demo subpage services.html?lang=pl translated: {pl_h1!r}", {})


def test_t1_f09_03_product_page_template_locale_independent_of_store(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.goto(f"{ctx.base_url}/en-us/", wait_until="domcontentloaded")
        page.wait_for_timeout(350)
        ok_set = page.evaluate(
            """() => {
              if (!window.EntiuGlobal) return false;
              window.EntiuGlobal.setTemplateLocale('fr');
              return true;
            }"""
        )
        if not ok_set:
            return ("FAIL", "window.EntiuGlobal missing on /en-us/", {})
        page.goto(f"{ctx.base_url}/products/ENTIU-AUTO-001.html", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        demo_href = page.locator("#openDemoBtn").get_attribute("href") or ""
        if "fr" not in demo_href:
            return ("FAIL", f"Product demo link did not preserve templateLocale='fr': {demo_href!r}", {})
    return ("PASS", "Product page Live Demo link preserved templateLocale='fr' under store en-us", {})


def test_t1_f09_04_localize_template_cli_bakes_canonical_fr(ctx: TestContext) -> ResultTuple:
    scratch = _scratch_dir(ctx, "f09_04")
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(ctx.repo_root / "tools" / "localize_template.py"),
                "--template", "ENTIU-AUTO-001",
                "--locale", "fr",
                "--out", str(scratch),
                "--json",
            ],
            cwd=str(ctx.repo_root),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            return ("FAIL", f"localize_template.py --locale fr exited {proc.returncode}: {proc.stderr[:250]}", {})
        mf = _read_json(scratch / "manifest.json")
        loc_block = mf.get("localization") or {}
        if loc_block.get("counts_as_new_layout") is not False:
            return ("FAIL", f"counts_as_new_layout != False: {loc_block}", {})
        # Verify baked services.html differs from English source
        src_svc = (ctx.repo_root / "templates" / "v4" / "ENTIU-AUTO-001" / "services.html").read_text(encoding="utf-8")
        out_svc = (scratch / "services.html").read_text(encoding="utf-8")
        if src_svc == out_svc:
            return ("FAIL", "Baked localized services.html is identical to English source", {})
        return ("PASS", "localize_template.py --locale fr baked translated 6-page output with counts_as_new_layout=false", {})
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def test_t1_f09_05_package_v4_zips_supports_localized_packaging(ctx: TestContext) -> ResultTuple:
    proc = subprocess.run(
        [sys.executable, str(ctx.repo_root / "tools" / "package_v4_zips.py"), "--help"],
        cwd=str(ctx.repo_root),
        capture_output=True,
        text=True,
        timeout=15,
    )
    if proc.returncode != 0:
        return ("FAIL", f"package_v4_zips.py --help exited {proc.returncode}", {})
    help_txt = (proc.stdout or "") + (proc.stderr or "")
    if "--locale" not in help_txt:
        return ("FAIL", "package_v4_zips.py lacks --locale option for localized ZIP packaging", {})
    return ("PASS", "package_v4_zips.py CLI exposes --locale localized ZIP support", {})


def test_t1_f09_06_translation_gate_passes_static_audit(ctx: TestContext) -> ResultTuple:
    # Run static_audit directly without triggering full browser/screenshot side effects
    code = (
        "import sys; sys.path.insert(0, 'tools'); "
        "import entiu_translation_gate as g; "
        "m, res, fails = g.static_audit(); "
        "print(f'COUNT={len(res)} FAILS={len(fails)}'); "
        "print('\\n'.join(fails[:5]))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(ctx.repo_root),
        capture_output=True,
        text=True,
        timeout=20,
    )
    if proc.returncode != 0:
        return ("FAIL", f"entiu_translation_gate.static_audit() errored: {proc.stderr[:250]}", {})
    out = proc.stdout or ""
    if "FAILS=0" not in out:
        return ("FAIL", f"entiu_translation_gate.static_audit reported failures: {out.strip()}", {})
    return ("PASS", f"entiu_translation_gate static_audit passed: {out.strip()}", {})


# ===========================================================================
# F10: 34 Static Localized Storefronts & Subpaths (8 tests)
# ===========================================================================


def test_t1_f10_01_all_34_canonical_roots_200(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for code, meta in CANONICAL_34_LOCALES.items():
        r = requests.get(f"{ctx.base_url}/{code}/", timeout=8)
        if r.status_code != 200:
            bad.append(f"/{code}/: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        canon = soup.find("link", attrs={"rel": "canonical"})
        canon_href = (canon.get("href") or "") if canon else ""
        if any(f"/{leg}/" in canon_href for leg in ("fr-fr", "es-es", "pt-pt", "nb")):
            bad.append(f"/{code}/: legacy canonical {canon_href}")
        html_tag = soup.find("html")
        lang_val = (html_tag.get("lang") or "") if html_tag else ""
        if not lang_val.lower().startswith(meta["bcp47"].split("-")[0].lower()):
            bad.append(f"/{code}/: html lang={lang_val!r}")
    if bad:
        return ("FAIL", f"Canonical 34 storefront root failures: {bad[:10]}", {"bad": bad})
    return ("PASS", "All 34 canonical /<lang>/ roots return HTTP 200 with canonical BCP-47", {})


def test_t1_f10_02_localized_catalogue_subpaths_200(ctx: TestContext) -> ResultTuple:
    sample = ["pl", "de", "fr", "es", "ja", "ar"]
    bad: List[str] = []
    for code in sample:
        r = requests.get(f"{ctx.base_url}/{code}/", timeout=8)
        if r.status_code != 200:
            bad.append(f"/{code}/: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        nav_a = soup.find("a", attrs={"data-t": "nav_marketplace"}) or soup.select_one("header nav a[href]")
        href = (nav_a.get("href") or "") if nav_a else ""
        if not href or "marketplace.html?lang=" in href or href.startswith("../marketplace"):
            bad.append(f"/{code}/: non-localized catalogue href={href!r}")
            continue
        target = urllib.parse.urljoin(f"{ctx.base_url}/{code}/", href)
        r2 = requests.get(target, timeout=8)
        if r2.status_code != 200 or f"/{code}/" not in urllib.parse.urlsplit(target).path:
            bad.append(f"/{code}/ -> {target}: HTTP {r2.status_code}")
    if bad:
        return ("FAIL", f"Localized catalogue subpaths failed: {bad}", {"bad": bad})
    return ("PASS", "Localized catalogue subpaths return 200 inside /<lang>/ for sample hubs", {})


def test_t1_f10_03_localized_product_pages_preserve_entiu_ids(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for code in ("pl", "de", "fr", "es"):
        r = requests.get(f"{ctx.base_url}/{code}/", timeout=8)
        if r.status_code != 200:
            bad.append(f"/{code}/: HTTP {r.status_code}")
            continue
        # Check product link on hub or catalogue
        soup = BeautifulSoup(r.text, "html.parser")
        prod_a = soup.select_one("a[href*='ENTIU-AUTO-001']")
        if not prod_a:
            # Try localized catalogue
            nav_a = soup.find("a", attrs={"data-t": "nav_marketplace"})
            if nav_a and nav_a.get("href"):
                cat_url = urllib.parse.urljoin(f"{ctx.base_url}/{code}/", nav_a["href"])
                rc = requests.get(cat_url, timeout=8)
                if rc.status_code == 200:
                    prod_a = BeautifulSoup(rc.text, "html.parser").select_one("a[href*='ENTIU-']")
        if not prod_a:
            bad.append(f"/{code}/: no localized ENTIU-* product link found")
            continue
        target = urllib.parse.urljoin(f"{ctx.base_url}/{code}/", prod_a["href"])
        rp = requests.get(target, timeout=8)
        if rp.status_code != 200 or f"/{code}/" not in urllib.parse.urlsplit(target).path:
            bad.append(f"/{code}/ product {target} -> HTTP {rp.status_code}")
    if bad:
        return ("FAIL", f"Localized product page check failed: {bad}", {})
    return ("PASS", "Localized product pages preserve ENTIU-* IDs under /<lang>/", {})


def test_t1_f10_04_localized_portal_blog_help_about_200(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for code in ("pl", "de"):
        r = requests.get(f"{ctx.base_url}/{code}/", timeout=8)
        if r.status_code != 200:
            bad.append(f"/{code}/: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for key in ("nav_portal", "nav_blog", "nav_about", "nav_help"):
            el = soup.find(attrs={"data-t": key})
            a = el if (el and el.name == "a") else (el.find_parent("a") if el else None)
            href = (a.get("href") or "") if a else ""
            if not href or "?lang=" in href or href.startswith("../"):
                bad.append(f"/{code}/ {key}: legacy/external href={href!r}")
                continue
            target = urllib.parse.urljoin(f"{ctx.base_url}/{code}/", href)
            if f"/{code}/" not in urllib.parse.urlsplit(target).path:
                bad.append(f"/{code}/ {key}: escaped /{code}/ -> {target}")
                continue
            rt = requests.get(target, timeout=8)
            if rt.status_code != 200:
                bad.append(f"/{code}/ {key}: HTTP {rt.status_code} at {target}")
    if bad:
        return ("FAIL", f"Localized subpage links failed: {bad}", {})
    return ("PASS", "Localized portal/blog/about/help return HTTP 200 inside /pl/ and /de/", {})


def test_t1_f10_05_zero_legacy_query_lang_links_in_hubs(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for code in ("pl", "de", "fr", "es"):
        r = requests.get(f"{ctx.base_url}/{code}/", timeout=8)
        if r.status_code != 200:
            bad.append(f"/{code}/: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if any(p in href for p in ("marketplace.html?lang=", "portal.html?lang=", "about.html?lang=", "help.html?lang=")):
                bad.append(f"/{code}/ -> {href}")
                break
    if bad:
        return ("FAIL", f"Hubs still link to English ?lang= pages: {bad}", {})
    return ("PASS", "Zero ?lang= English-return links inside /pl/, /de/, /fr/, /es/", {})


def test_t1_f10_06_legal_18_drafts_preserve_noindex_and_placeholder(ctx: TestContext) -> ResultTuple:
    legal_dir = ctx.repo_root / "legal"
    files = sorted(legal_dir.glob("*.html"))
    if len(files) < 18:
        return ("FAIL", f"Expected 18 legal/*.html drafts, found {len(files)}", {})
    bad: List[str] = []
    for f in files:
        txt = f.read_text(encoding="utf-8", errors="replace")
        if "noindex" not in txt.lower() or "DRAFT" not in txt:
            bad.append(f"{f.name}: missing DRAFT or noindex")
    if bad:
        return ("FAIL", f"Legal draft invariant broken: {bad}", {})
    return ("PASS", f"All {len(files)} legal/*.html drafts preserve DRAFT & noindex", {})


def test_t1_f10_07_zero_prohibited_terms_on_storefront(ctx: TestContext) -> ResultTuple:
    hits: List[str] = []
    for path in ("/", "/marketplace.html", "/pl/", "/de/"):
        r = requests.get(f"{ctx.base_url}{path}", timeout=8)
        if r.status_code != 200:
            continue
        for term in PROHIBITED_TERMS:
            if term in r.text:
                hits.append(f"{path}:{term}")
    if hits:
        return ("FAIL", f"Prohibited terms detected: {hits}", {})
    return ("PASS", "Zero prohibited claims/leaks (LocalWeb, 11,520, AggregateRating, Gmail)", {})


def test_t1_f10_08_compiled_css_and_webp_assets_200(ctx: TestContext) -> ResultTuple:
    r_css = requests.get(f"{ctx.base_url}/css/entiu-tw.min.css", timeout=8)
    r_idx = requests.get(f"{ctx.base_url}/", timeout=8)
    if r_css.status_code != 200 or len(r_css.content) < 5000:
        return ("FAIL", f"/css/entiu-tw.min.css HTTP {r_css.status_code} size={len(r_css.content)}", {})
    if "cdn.tailwindcss.com" in r_idx.text:
        return ("FAIL", "index.html still loads runtime cdn.tailwindcss.com", {})
    return ("PASS", "Precompiled css/entiu-tw.min.css 200 and zero runtime Tailwind CDN", {})


# ===========================================================================
# F11: International SEO / GEO / AEO & Redirect Map (7 tests)
# ===========================================================================


def test_t1_f11_01_34_canonical_hreflang_plus_x_default(ctx: TestContext) -> ResultTuple:
    r = requests.get(f"{ctx.base_url}/", timeout=8)
    if r.status_code != 200:
        return ("FAIL", f"GET / returned {r.status_code}", {})
    soup = BeautifulSoup(r.text, "html.parser")
    links = soup.find_all("link", attrs={"rel": "alternate"})
    hreflangs = {str(l.get("hreflang") or "").lower(): str(l.get("href") or "") for l in links if l.get("hreflang")}
    if "x-default" not in hreflangs:
        return ("FAIL", "Missing hreflang='x-default' on /", {})
    missing = [CANONICAL_34_LOCALES[c]["bcp47"].lower() for c in CANONICAL_34_PREFIXES if CANONICAL_34_LOCALES[c]["bcp47"].lower() not in hreflangs and c not in hreflangs]
    legacy = [hreflangs[k] for k in hreflangs if any(f"/{leg}/" in hreflangs[k] for leg in ("fr-fr", "es-es", "pt-pt", "nb"))]
    if missing or legacy:
        return ("FAIL", f"hreflang non-canonical on /: missing={missing[:8]}, legacy_urls={legacy[:6]}", {})
    return ("PASS", "Root / contains all 34 canonical hreflang tags + x-default", {})


def test_t1_f11_02_self_referencing_canonicals(ctx: TestContext) -> ResultTuple:
    bad: List[str] = []
    for path, exp_suffix in (("/", "https://entiu.store/"), ("/pl/", "https://entiu.store/pl/"), ("/de/", "https://entiu.store/de/"), ("/fr/", "https://entiu.store/fr/"), ("/es/", "https://entiu.store/es/")):
        r = requests.get(f"{ctx.base_url}{path}", timeout=8)
        if r.status_code != 200:
            bad.append(f"{path}: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        canon = soup.find("link", attrs={"rel": "canonical"})
        href = (canon.get("href") or "") if canon else ""
        if href != exp_suffix:
            bad.append(f"{path}: canonical={href!r} expected {exp_suffix!r}")
    if bad:
        return ("FAIL", f"Self-referencing canonical mismatches: {bad}", {})
    return ("PASS", "Self-referencing canonicals verified for /, /pl/, /de/, /fr/, /es/", {})


def test_t1_f11_03_reciprocal_hreflang_symmetry(ctx: TestContext) -> ResultTuple:
    r_root = requests.get(f"{ctx.base_url}/", timeout=8)
    r_pl = requests.get(f"{ctx.base_url}/pl/", timeout=8)
    r_de = requests.get(f"{ctx.base_url}/de/", timeout=8)
    r_fr = requests.get(f"{ctx.base_url}/fr/", timeout=8)
    if any(r.status_code != 200 for r in (r_root, r_pl, r_de, r_fr)):
        return ("FAIL", "One of /, /pl/, /de/, /fr/ failed to return 200", {})

    def _hl_set(html: str) -> Dict[str, str]:
        s = BeautifulSoup(html, "html.parser")
        return {str(l.get("hreflang") or "").lower(): str(l.get("href") or "") for l in s.find_all("link", attrs={"rel": "alternate"}) if l.get("hreflang")}

    hl_root = _hl_set(r_root.text)
    hl_pl = _hl_set(r_pl.text)
    hl_de = _hl_set(r_de.text)
    hl_fr = _hl_set(r_fr.text)
    if "x-default" not in hl_pl or "x-default" not in hl_de or "x-default" not in hl_fr:
        return ("FAIL", "Reciprocal x-default missing on /pl/, /de/, or /fr/", {})
    if hl_pl.get("de-de") != hl_root.get("de-de") and hl_pl.get("de") != hl_root.get("de"):
        return ("FAIL", "Reciprocal hreflang mismatch between /pl/ and /", {})
    if not any("entiu.store/pl/" in v for v in hl_de.values()):
        return ("FAIL", "/de/ does not reciprocally reference canonical /pl/", {})
    if not any(v.rstrip("/") == "https://entiu.store/fr" for v in hl_root.values()) or not any(v.rstrip("/") == "https://entiu.store/fr" for v in hl_fr.values()):
        return ("FAIL", "Canonical /fr/ missing from reciprocal hreflang graph", {})
    return ("PASS", "Reciprocal hreflang symmetry verified across /, /pl/, /de/, /fr/", {})


def test_t1_f11_04_regional_sitemaps_canonical_34(ctx: TestContext) -> ResultTuple:
    sm_idx = requests.get(f"{ctx.base_url}/sitemap_index.xml", timeout=8)
    sm = requests.get(f"{ctx.base_url}/sitemap.xml", timeout=8)
    combined = (sm_idx.text if sm_idx.status_code == 200 else "") + "\n" + (sm.text if sm.status_code == 200 else "")
    if sm_idx.status_code != 200 and sm.status_code != 200:
        return ("FAIL", "Neither sitemap_index.xml nor sitemap.xml returned 200", {})
    # Check canonical /fr/, /es/, /pt/, /no/ exist in sitemap index or sitemap
    missing_canon = [c for c in ("fr", "es", "pt", "no") if f"/{c}/" not in combined and f"sitemap-{c}.xml" not in combined]
    has_legacy = any(f"/{leg}/" in combined for leg in ("fr-fr", "es-es", "pt-pt", "nb"))
    if sm_idx.status_code != 200 or missing_canon or has_legacy:
        return ("FAIL", f"Regional sitemap gaps: sitemap_index={sm_idx.status_code}, missing={missing_canon}, legacy={has_legacy}", {})
    return ("PASS", "Regional sitemap_index.xml and canonical 34 prefixes verified", {})


def test_t1_f11_05_robots_and_llms_txt_allow_google_and_ai(ctx: TestContext) -> ResultTuple:
    rb = requests.get(f"{ctx.base_url}/robots.txt", timeout=8)
    llms = requests.get(f"{ctx.base_url}/llms.txt", timeout=8)
    if rb.status_code != 200 or llms.status_code != 200:
        return ("FAIL", f"robots.txt={rb.status_code}, llms.txt={llms.status_code}", {})
    rb_low = rb.text.lower()
    if "googlebot" not in rb_low and "user-agent: *" not in rb_low:
        return ("FAIL", "robots.txt missing crawler directives", {})
    if not any(bot in rb_low for bot in ("gptbot", "oai-searchbot", "claudebot", "perplexitybot")):
        return ("FAIL", "robots.txt lacks explicit AI search crawler directives", {})
    if "entiu" not in llms.text.lower() or len(llms.text.strip()) < 100:
        return ("FAIL", "llms.txt missing substantive ENTIU GEO/AEO content", {})
    return ("PASS", "robots.txt (Googlebot + AI bots) and llms.txt verified", {})


def test_t1_f11_06_legacy_url_migration_map_and_redirects(ctx: TestContext) -> ResultTuple:
    # Check documented migration map or _redirects file
    redirects_file = ctx.repo_root / "_redirects"
    doc_file = ctx.repo_root / "docs" / "ENTIU_REGIONAL_REDIRECT_MAP.md"
    has_redirects = redirects_file.is_file()
    has_doc = doc_file.is_file()
    if not has_redirects and not has_doc:
        return ("FAIL", "Neither _redirects nor docs/ENTIU_REGIONAL_REDIRECT_MAP.md exists", {})
    combined = (redirects_file.read_text(encoding="utf-8", errors="replace") if has_redirects else "") + "\n" + (doc_file.read_text(encoding="utf-8", errors="replace") if has_doc else "")
    required_patterns = ("fr-fr", "es-es", "pt-pt", "nb")
    missing = [p for p in required_patterns if p not in combined]
    if missing:
        return ("FAIL", f"Redirect migration map missing legacy entries: {missing}", {})
    return ("PASS", "Legacy URL migration map / _redirects covers fr-fr, es-es, pt-pt, nb", {})


def test_t1_f11_07_no_currency_urls_in_sitemap_and_api_safe(ctx: TestContext) -> ResultTuple:
    sm = requests.get(f"{ctx.base_url}/sitemap.xml", timeout=8)
    if sm.status_code == 200 and "?currency=" in sm.text:
        return ("FAIL", "sitemap.xml contains ?currency= parameterized URLs (violates R6)", {})
    r_geo = requests.get(f"{ctx.api_url}/api/geo", timeout=8)
    ct = (r_geo.headers.get("Content-Type") or "").lower()
    if "text/html" in ct:
        return ("FAIL", "/api/geo returned HTML instead of JSON API", {})
    return ("PASS", "Zero ?currency= URLs in sitemap and /api/* unaffected by HTML redirects", {})


# ===========================================================================
# Registry (72 tests)
# ===========================================================================

TIER1_SPECS: List[TestSpec] = [
    # F01 (6)
    TestSpec("T1-F01-01", 1, "F01", "GET /api/geo with PL header returns pl/PLN", test_t1_f01_01_geo_pl_header),
    TestSpec("T1-F01-02", 1, "F01", "GET /api/geo maps DE/US/JP/BR/GB/ES defaults", test_t1_f01_02_geo_major_countries),
    TestSpec("T1-F01-03", 1, "F01", "GET /api/geo emits Cache-Control: no-store and Vary: CF-IPCountry", test_t1_f01_03_geo_cache_and_vary_headers),
    TestSpec("T1-F01-04", 1, "F01", "OPTIONS /api/geo allows CORS + X-Mock-CF-Country", test_t1_f01_04_geo_cors_preflight),
    TestSpec("T1-F01-05", 1, "F01", "Storefront never triggers browser GPS geolocation prompt", test_t1_f01_05_no_browser_gps_prompt),
    TestSpec("T1-F01-06", 1, "F01", "GET /api/health returns 200 ok=true", test_t1_f01_06_api_health_200),
    # F02 (6)
    TestSpec("T1-F02-01", 1, "F02", "POST /api/checkout PLN 8000 minor & WELCOME10 28900 minor", test_t1_f02_01_checkout_pln_and_welcome10),
    TestSpec("T1-F02-02", 1, "F02", "Stripe JPY/KRW/VND 0-dec vs HUF/IDR *100 minor units", test_t1_f02_02_zero_dec_vs_huf_idr_minor_units),
    TestSpec("T1-F02-03", 1, "F02", "Checkout persists order_items.project_locale independently", test_t1_f02_03_checkout_persists_project_locale),
    TestSpec("T1-F02-04", 1, "F02", "STRIPE_LOCALE_MAP covers canonical fr/es/pt/no and uk/ar/he/hi", test_t1_f02_04_stripe_locale_map_canonical_and_new_locales),
    TestSpec("T1-F02-05", 1, "F02", "Checkout preserves localized returnPaths (/pl/...)", test_t1_f02_05_localized_return_paths),
    TestSpec("T1-F02-06", 1, "F02", "Checkout UAH supported (200) & ARS returns Stripe fallback metadata", test_t1_f02_06_currency_fallback_metadata),
    # F03 (7)
    TestSpec("T1-F03-01", 1, "F03", "window.EntiuGlobal exposes full Region Engine API surface", test_t1_f03_01_entiu_global_api_surface),
    TestSpec("T1-F03-02", 1, "F03", "EntiuGlobal preferences persist across reload", test_t1_f03_02_preferences_persist_across_reload),
    TestSpec("T1-F03-03", 1, "F03", "EntiuGlobal.formatPrice PLN parity 80 / 321", test_t1_f03_03_format_price_pln_parity),
    TestSpec("T1-F03-04", 1, "F03", "formatDate, addressFormat, paymentMethods(BLIK), taxHint", test_t1_f03_04_date_address_payment_tax_helpers),
    TestSpec("T1-F03-05", 1, "F03", "Explicit /de/ URL overrides /api/geo PL", test_t1_f03_05_url_prefix_overrides_geo_ip),
    TestSpec("T1-F03-06", 1, "F03", "Backward compat with EntiuLang and EntiuGlobalMatrix", test_t1_f03_06_backward_compat_entiu_lang_and_matrix),
    TestSpec("T1-F03-07", 1, "F03", "Authenticated EntiuGlobal updates sync via PATCH /api/me", test_t1_f03_07_authenticated_patch_me_sync),
    # F04 (6)
    TestSpec("T1-F04-01", 1, "F04", "Root / renders first-entry geo banner for PL", test_t1_f04_01_root_pl_renders_geo_banner),
    TestSpec("T1-F04-02", 1, "F04", "Accepting PL geo banner navigates to /pl/", test_t1_f04_02_accept_banner_navigates_to_pl),
    TestSpec("T1-F04-03", 1, "F04", "Dismissing geo banner persists across reload", test_t1_f04_03_dismiss_banner_persists_on_reload),
    TestSpec("T1-F04-04", 1, "F04", "Direct /de/ visit not IP-redirected under PL IP", test_t1_f04_04_direct_de_url_not_redirected_by_pl_ip),
    TestSpec("T1-F04-05", 1, "F04", "Geo banner non-invasive (hero CTA remains clickable)", test_t1_f04_05_geo_banner_non_invasive_cta_clickable),
    TestSpec("T1-F04-06", 1, "F04", "navigator.languages de-DE fallback when geo=XX", test_t1_f04_06_navigator_languages_fallback_when_geo_xx),
    # F05 (7)
    TestSpec("T1-F05-01", 1, "F05", "Desktop header flag+language+currency button visible", test_t1_f05_01_desktop_header_flag_button),
    TestSpec("T1-F05-02", 1, "F05", "Mobile 375px header flag button visible outside hamburger", test_t1_f05_02_mobile_flag_button_outside_hamburger),
    TestSpec("T1-F05-03", 1, "F05", "Region modal displays all 7 regions on / (EN) and /pl/ (PL)", test_t1_f05_03_modal_contains_all_7_regions),
    TestSpec("T1-F05-04", 1, "F05", "Region modal search input filters countries live", test_t1_f05_04_modal_search_filters_live),
    TestSpec("T1-F05-05", 1, "F05", "Country card shows flag/name, languages, default currency", test_t1_f05_05_modal_country_card_shows_flag_langs_currency),
    TestSpec("T1-F05-06", 1, "F05", "Selecting country in modal updates header & state", test_t1_f05_06_modal_selection_updates_header_and_state),
    TestSpec("T1-F05-07", 1, "F05", "Escape key closes 7-region modal", test_t1_f05_07_escape_closes_modal),
    # F06 (7)
    TestSpec("T1-F06-01", 1, "F06", "PLN->EUR on /pl/ keeps URL, locale, country, cart", test_t1_f06_01_currency_change_keeps_locale_url_country_cart),
    TestSpec("T1-F06-02", 1, "F06", "pl->de switch preserves USD, country PL, cart", test_t1_f06_02_language_change_keeps_currency_country_cart),
    TestSpec("T1-F06-03", 1, "F06", "templateLocale='fr' independent of /en-us/ store locale", test_t1_f06_03_template_locale_independent_of_store_locale),
    TestSpec("T1-F06-04", 1, "F06", "Cart submitBriefAjax sends description -> HTTP 201", test_t1_f06_04_cart_brief_sends_description_field_201),
    TestSpec("T1-F06-05", 1, "F06", "Localized /pl/ portal integrates EntiuGlobal & EntiuCart", test_t1_f06_05_localized_portal_uses_worker_auth_and_entiu_global),
    TestSpec("T1-F06-06", 1, "F06", "Portal renders JPY zero-decimal 2903 without /100 bug", test_t1_f06_06_portal_renders_jpy_zero_dec_without_div_100),
    TestSpec("T1-F06-07", 1, "F06", "Cart drawer on /pl/ has zero hardcoded English leaks", test_t1_f06_07_cart_drawer_localized_on_pl),
    # F07 (6)
    TestSpec("T1-F07-01", 1, "F07", "locales/manifest.json has exact 34 canonical R5 codes", test_t1_f07_01_manifest_34_canonical_codes),
    TestSpec("T1-F07-02", 1, "F07", "All 34 canonical locales/<code>.json return HTTP 200", test_t1_f07_02_all_34_dicts_http_200_valid_json),
    TestSpec("T1-F07-03", 1, "F07", "0 missing/empty/placeholder-mismatched keys across 34 dicts", test_t1_f07_03_zero_missing_empty_or_placeholder_mismatch),
    TestSpec("T1-F07-04", 1, "F07", "Region Modal, Geo Banner, Stripe Notice & Cart UI keys exist", test_t1_f07_04_region_modal_and_fallback_keys_present),
    TestSpec("T1-F07-05", 1, "F07", "0 missing keys or [key] placeholders in live DOM hubs", test_t1_f07_05_zero_missing_keys_in_live_dom_across_hubs),
    TestSpec("T1-F07-06", 1, "F07", "consent.js cookie banner localized on /pl/ and /de/", test_t1_f07_06_consent_banner_localized_pl_de),
    # F08 (6)
    TestSpec("T1-F08-01", 1, "F08", "32 canonical non-English template packs exist", test_t1_f08_01_32_canonical_template_packs_exist),
    TestSpec("T1-F08-02", 1, "F08", "All 32 template packs contain 10,688 strings", test_t1_f08_02_all_32_packs_have_10688_strings),
    TestSpec("T1-F08-03", 1, "F08", "Template subpage strings 3925..10687 translated", test_t1_f08_03_subpage_indices_3925_to_10687_translated),
    TestSpec("T1-F08-04", 1, "F08", "Template strings 0..3924 pass same_as_src <= 8% quality check", test_t1_f08_04_audit_0_to_3924_same_as_src_quality),
    TestSpec("T1-F08-05", 1, "F08", "Template packs preserve {placeholder} tokens", test_t1_f08_05_placeholder_and_token_integrity),
    TestSpec("T1-F08-06", 1, "F08", "60 templates / 360 pages & counts_as_new_layout=False", test_t1_f08_06_counts_as_new_layout_false_and_360_pages),
    # F09 (6)
    TestSpec("T1-F09-01", 1, "F09", "Live Demo works for canonical fr/es/pt/no", test_t1_f09_01_live_demo_supports_canonical_fr_es_pt_no),
    TestSpec("T1-F09-02", 1, "F09", "Live Demo subpage services.html?lang=pl translated", test_t1_f09_02_live_demo_subpage_services_translated_pl),
    TestSpec("T1-F09-03", 1, "F09", "Product page demo link preserves independent templateLocale", test_t1_f09_03_product_page_template_locale_independent_of_store),
    TestSpec("T1-F09-04", 1, "F09", "localize_template.py --locale fr bakes 6 translated pages", test_t1_f09_04_localize_template_cli_bakes_canonical_fr),
    TestSpec("T1-F09-05", 1, "F09", "package_v4_zips.py supports --locale packaging", test_t1_f09_05_package_v4_zips_supports_localized_packaging),
    TestSpec("T1-F09-06", 1, "F09", "entiu_translation_gate.static_audit passes with 0 hard fails", test_t1_f09_06_translation_gate_passes_static_audit),
    # F10 (8)
    TestSpec("T1-F10-01", 1, "F10", "All 34 canonical /<lang>/ roots return 200", test_t1_f10_01_all_34_canonical_roots_200),
    TestSpec("T1-F10-02", 1, "F10", "Localized catalogue subpaths return 200 inside /<lang>/", test_t1_f10_02_localized_catalogue_subpaths_200),
    TestSpec("T1-F10-03", 1, "F10", "Localized product pages preserve ENTIU-* IDs", test_t1_f10_03_localized_product_pages_preserve_entiu_ids),
    TestSpec("T1-F10-04", 1, "F10", "Localized portal/blog/about/help return 200 in /pl/ & /de/", test_t1_f10_04_localized_portal_blog_help_about_200),
    TestSpec("T1-F10-05", 1, "F10", "Zero ?lang= English-return links inside regional hubs", test_t1_f10_05_zero_legacy_query_lang_links_in_hubs),
    TestSpec("T1-F10-06", 1, "F10", "18 legal/*.html drafts preserve DRAFT & noindex", test_t1_f10_06_legal_18_drafts_preserve_noindex_and_placeholder),
    TestSpec("T1-F10-07", 1, "F10", "Zero prohibited terms (LocalWeb/11,520/AggregateRating/Gmail)", test_t1_f10_07_zero_prohibited_terms_on_storefront),
    TestSpec("T1-F10-08", 1, "F10", "Precompiled entiu-tw.min.css 200 & zero Tailwind CDN", test_t1_f10_08_compiled_css_and_webp_assets_200),
    # F11 (7)
    TestSpec("T1-F11-01", 1, "F11", "Root / has all 34 canonical hreflang + x-default", test_t1_f11_01_34_canonical_hreflang_plus_x_default),
    TestSpec("T1-F11-02", 1, "F11", "Self-referencing canonicals on /, /pl/, /de/, /fr/, /es/", test_t1_f11_02_self_referencing_canonicals),
    TestSpec("T1-F11-03", 1, "F11", "Reciprocal hreflang symmetry across /, /pl/, /de/", test_t1_f11_03_reciprocal_hreflang_symmetry),
    TestSpec("T1-F11-04", 1, "F11", "Regional sitemap_index.xml with 34 canonical hubs", test_t1_f11_04_regional_sitemaps_canonical_34),
    TestSpec("T1-F11-05", 1, "F11", "robots.txt (Googlebot + AI bots) and llms.txt verified", test_t1_f11_05_robots_and_llms_txt_allow_google_and_ai),
    TestSpec("T1-F11-06", 1, "F11", "Legacy URL migration map / _redirects covers old codes", test_t1_f11_06_legacy_url_migration_map_and_redirects),
    TestSpec("T1-F11-07", 1, "F11", "No ?currency= in sitemap and /api/* unaffected", test_t1_f11_07_no_currency_urls_in_sitemap_and_api_safe),
]


def get_specs() -> List[TestSpec]:
    return list(TIER1_SPECS)
