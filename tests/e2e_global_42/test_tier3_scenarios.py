"""
Tier 3 Combinatorial Pairwise + All 22 Mandatory Sekcja 21 Scenarios
for ENTIU GLOBAL 4.2.

Part A (T3-PW-01 .. T3-PW-10): 4-axis Pairwise Combinatorial Matrix
  (Country x Store Language x Currency x templateLocale).
Part B (T3-S01 .. T3-S22): All 22 Mandatory Sekcja 21 Scenarios.

All checks are opaque-box against ORIGINAL_REQUEST.md (R1-R7, Sekcja 21),
PROJECT.md Interface Contracts, and TEST_INFRA.md. Unbuilt M3/M4 features
MUST honestly report FAIL with clear diagnostics (0 ERRORs, never fake PASS).
"""

from __future__ import annotations

import json
import re
import urllib.parse
import uuid
from typing import Any, Dict, List, Optional, Tuple

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import Error as PlaywrightError, Page

from .constants import (
    CANONICAL_34_LOCALES,
    CANONICAL_34_PREFIXES,
    CURRENCIES_33,
    PROHIBITED_TERMS,
    REGIONS_7,
    RTL_LOCALES,
    SANCTIONED_COUNTRIES,
    SEKCJA_21_SCENARIOS,
    compute_expected_stripe_minor,
)
from .harness import ManagedBrowserContext, TestContext, TestSpec, check_horizontal_overflow

ResultTuple = Tuple[str, str, Dict[str, Any]]

# ---------------------------------------------------------------------------
# Helpers (safe against missing elements / pre-M4 gaps -> FAIL, never ERROR)
# ---------------------------------------------------------------------------


def _safe_goto(page: Page, url: str) -> Tuple[Optional[int], Optional[str]]:
    try:
        resp = page.goto(url, wait_until="domcontentloaded")
        return (resp.status if resp else None, None)
    except PlaywrightError as exc:
        return (None, str(exc))


def _wait_for_global_engine(page: Page, timeout_ms: int = 3500) -> bool:
    try:
        page.wait_for_function(
            "() => Boolean(window.EntiuGlobal && window.EntiuGlobalMatrix && window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady())",
            timeout=timeout_ms,
        )
        return True
    except PlaywrightError:
        return False


def _wait_for_selector_visible(page: Page, selector: str, timeout_ms: int = 3000) -> bool:
    try:
        page.locator(selector).first.wait_for(state="visible", timeout=timeout_ms)
        return True
    except PlaywrightError:
        return False


def _dismiss_geo_banner_ui(page: Page, timeout_ms: int = 2500) -> None:
    try:
        page.locator("#entiuGeoBanner").first.wait_for(state="visible", timeout=timeout_ms)
    except PlaywrightError:
        return
    for sel in ("#erGeoStayBtn", "#erGeoDismissBtn", "#erGeoCloseBtn"):
        loc = page.locator(sel).first
        if loc.count() > 0 and loc.is_visible():
            loc.click()
            break
    try:
        page.locator("#entiuGeoBanner").first.wait_for(state="detached", timeout=1500)
    except PlaywrightError:
        pass


def _post_checkout(
    ctx: TestContext,
    *,
    template_id: str = "ENTIU-AUTO-001",
    tier: str = "zip",
    currency: str = "GBP",
    locale: str = "en-gb",
    template_locale: str = "en-gb",
    country: str = "GB",
    coupon: Optional[str] = None,
    email: Optional[str] = None,
    return_paths: Optional[Dict[str, str]] = None,
    headers: Optional[Dict[str, str]] = None,
) -> requests.Response:
    payload: Dict[str, Any] = {
        "items": [{"templateId": template_id, "tier": tier, "qty": 1, "templateLocale": template_locale}],
        "email": email or f"e2e-t3-{uuid.uuid4().hex[:8]}@example.test",
        "currency": currency,
        "locale": locale,
        "templateLocale": template_locale,
        "country": country,
    }
    if coupon:
        payload["couponCode"] = coupon
    if return_paths is not None:
        payload["returnPaths"] = return_paths
    return requests.post(
        f"{ctx.api_url}/api/checkout",
        json=payload,
        headers=headers or {},
        timeout=10,
    )


def _rewrite_origin(url: str, target_base_url: str) -> str:
    parsed_target = urllib.parse.urlsplit(target_base_url)
    parsed_src = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit(
        (parsed_target.scheme, parsed_target.netloc, parsed_src.path, parsed_src.query, parsed_src.fragment)
    )


# ===========================================================================
# Part A: 4-Axis Pairwise Combinatorial Matrix (T3-PW-01 .. T3-PW-10)
# ===========================================================================

PAIRWISE_4_AXIS_CASES: List[Tuple[str, str, str, str, str, str]] = [
    # (test_id, country, store_locale, currency, template_locale, description)
    ("T3-PW-01", "DE", "pl", "EUR", "fr", "DE + pl + EUR + fr"),
    ("T3-PW-02", "PL", "en-us", "USD", "ja", "PL + en-us + USD + ja"),
    ("T3-PW-03", "CH", "fr", "CHF", "it", "CH + fr + CHF + it"),
    ("T3-PW-04", "CA", "fr-ca", "CAD", "es", "CA + fr-ca + CAD + es"),
    ("T3-PW-05", "JP", "ja", "JPY", "de", "JP + ja + JPY + de"),
    ("T3-PW-06", "BR", "pt-br", "BRL", "en-gb", "BR + pt-br + BRL + en-gb"),
    ("T3-PW-07", "AE", "ar", "AED", "he", "AE + ar + AED + he (RTL)"),
    ("T3-PW-08", "HU", "hu", "HUF", "uk", "HU + hu + HUF + uk (0-dec display vs *100 Stripe)"),
    ("T3-PW-09", "ID", "id", "IDR", "ko", "ID + id + IDR + ko (0-dec display vs *100 Stripe)"),
    ("T3-PW-10", "UA", "uk", "UAH", "pl", "UA + uk + UAH + pl (Stripe auto locale)"),
]


def _make_pairwise_fn(
    country: str, store_locale: str, currency: str, tpl_locale: str
):
    def _fn(ctx: TestContext) -> ResultTuple:
        expected_dir = "rtl" if store_locale in RTL_LOCALES else "ltr"
        with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country=country) as bctx:
            page = bctx.new_page()
            status, err = _safe_goto(page, f"{ctx.base_url}/")
            if err or status != 200:
                return ("FAIL", f"GET / failed: status={status}, err={err}", {})
            if not _wait_for_global_engine(page):
                return ("FAIL", "window.EntiuGlobal / EntiuLang failed to initialize on /", {})

            state = page.evaluate(
                """async ([c, l, ccy, tpl]) => {
                  await window.EntiuGlobal.setCountry(c, { applySuggestions: false });
                  await window.EntiuGlobal.setLocale(l, { navigate: false });
                  window.EntiuGlobal.setCurrency(ccy);
                  window.EntiuGlobal.setTemplateLocale(tpl);
                  return {
                    state: window.EntiuGlobal.getState(),
                    dir: document.documentElement.dir,
                    lang: document.documentElement.lang,
                    price15: window.EntiuGlobal.formatPrice(15, ccy, l),
                    price60: window.EntiuGlobal.formatPrice(60, ccy, l),
                  };
                }""",
                [country, store_locale, currency, tpl_locale],
            )
            st = state.get("state") or {}
            if (
                st.get("country") != country
                or st.get("locale") != store_locale
                or st.get("currency") != currency
                or st.get("templateLocale") != tpl_locale
            ):
                return ("FAIL", f"4-axis state mismatch before reload: {st}", {"state": state})
            if state.get("dir") != expected_dir:
                return ("FAIL", f"Expected dir={expected_dir!r} for {store_locale}, got {state.get('dir')!r}", {})
            for p_key in ("price15", "price60"):
                val = str(state.get(p_key) or "")
                if not val or any(bad in val for bad in ("NaN", "Infinity", "undefined")):
                    return ("FAIL", f"Invalid formatted {p_key}={val!r}", {"state": state})

            # Reload and verify persistence from entiu_global_prefs_v4
            try:
                page.reload(wait_until="domcontentloaded")
            except PlaywrightError as exc:
                return ("FAIL", f"Reload failed: {exc}", {})
            if not _wait_for_global_engine(page):
                return ("FAIL", "EntiuGlobal failed to re-boot after reload", {})

            reloaded = page.evaluate(
                """() => ({
                  state: window.EntiuGlobal.getState(),
                  dir: document.documentElement.dir,
                  raw: localStorage.getItem('entiu_global_prefs_v4'),
                })"""
            )
            rst = reloaded.get("state") or {}
            if (
                rst.get("country") != country
                or rst.get("locale") != store_locale
                or rst.get("currency") != currency
                or rst.get("templateLocale") != tpl_locale
                or reloaded.get("dir") != expected_dir
            ):
                return (
                    "FAIL",
                    f"4-axis preferences lost on reload: got {rst}, dir={reloaded.get('dir')}",
                    {"reloaded": reloaded},
                )

            if bctx.page_errors or bctx.console_errors or bctx.local_http_errors:
                return (
                    "FAIL",
                    f"Runtime errors during pairwise check: page={bctx.page_errors}, console={bctx.console_errors}, http={bctx.local_http_errors}",
                    {},
                )

        # API checkout verification (skipped only against live production Stripe)
        checkout_ev: Dict[str, Any] = {}
        if not ctx.is_live_api:
            r = _post_checkout(
                ctx,
                template_id="ENTIU-AUTO-001",
                tier="zip",
                currency=currency,
                locale=store_locale,
                template_locale=tpl_locale,
                country=country,
                headers={"CF-IPCountry": country, "X-Mock-CF-Country": country},
            )
            if r.status_code != 200:
                return ("FAIL", f"POST /api/checkout returned {r.status_code}: {r.text[:200]}", {})
            d = r.json()
            exp_minor = compute_expected_stripe_minor(15, currency)
            exp_stripe_loc = CANONICAL_34_LOCALES[store_locale]["stripe_locale"]
            items = d.get("items") or []
            meta = d.get("metadata") or {}
            email_spec = d.get("emailSpec") or {}
            got_email_dir = email_spec.get("dir") if email_spec else meta.get("email_dir")
            if (
                d.get("buyerLocale") != store_locale
                or d.get("templateLocale") != tpl_locale
                or d.get("buyerCountry") != country
                or d.get("totalMinor") != exp_minor
                or d.get("locale") != exp_stripe_loc
                or not items
                or items[0].get("project_locale") != tpl_locale
                or meta.get("buyer_locale") != store_locale
                or meta.get("template_locale") != tpl_locale
                or meta.get("buyer_country") != country
                or got_email_dir != expected_dir
            ):
                return (
                    "FAIL",
                    f"Checkout 4-axis payload mismatch (exp minor={exp_minor}, stripe={exp_stripe_loc}): {d}",
                    {"checkout": d},
                )
            checkout_ev = {"orderId": d.get("orderId"), "totalMinor": d.get("totalMinor"), "stripeLocale": d.get("locale")}

        return (
            "PASS",
            f"Pairwise {country}/{store_locale}/{currency}/{tpl_locale} persisted & verified",
            {"price15": state.get("price15"), "checkout": checkout_ev},
        )

    return _fn


# ===========================================================================
# Part B: All 22 Mandatory Sekcja 21 Scenarios (T3-S01 .. T3-S22)
# ===========================================================================


def _run_first_entry_redirect_scenario(
    ctx: TestContext,
    *,
    country: str,
    expected_prefix: str,
    expected_lang_prefix: str,
    expected_currency: str,
    banner_must_mention: Tuple[str, ...],
) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country=country,
        navigator_languages=[CANONICAL_34_LOCALES[expected_prefix]["bcp47"], expected_prefix.split("-")[0]],
    ) as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or status != 200:
            return ("FAIL", f"GET / failed: status={status}, err={err}", {})
        if not _wait_for_global_engine(page):
            return ("FAIL", "EntiuGlobal failed to initialize on /", {})
        if not _wait_for_selector_visible(page, "#entiuGeoBanner", timeout_ms=3500):
            return ("FAIL", f"#entiuGeoBanner did not appear for first-entry {country}", {})

        banner_txt = page.locator("#entiuGeoBanner").inner_text()
        if not any(tok.lower() in banner_txt.lower() for tok in banner_must_mention) or expected_currency not in banner_txt:
            return ("FAIL", f"Geo banner missing expected {banner_must_mention}/{expected_currency}: {banner_txt!r}", {})

        if page.locator("#erGeoGoBtn").count() == 0:
            return ("FAIL", "#erGeoGoBtn missing from geo banner", {})

        try:
            with page.expect_navigation(timeout=4000):
                page.locator("#erGeoGoBtn").click()
        except PlaywrightError:
            page.wait_for_timeout(400)

        cur_path = urllib.parse.urlsplit(page.url).path
        expected_path = f"/{expected_prefix}/"
        if not cur_path.startswith(expected_path):
            return ("FAIL", f"Expected navigation to {expected_path}, landed on {page.url}", {})

        info = page.evaluate(
            """() => ({
              lang: document.documentElement.lang || '',
              hasGlobal: Boolean(window.EntiuGlobal),
              prefsRaw: localStorage.getItem('entiu_global_prefs_v4'),
            })"""
        )
        if not info["lang"].lower().startswith(expected_lang_prefix.lower()):
            return ("FAIL", f"Expected html[lang] starting with {expected_lang_prefix!r} on {expected_path}, got {info['lang']!r}", {})
        try:
            prefs = json.loads(info["prefsRaw"] or "{}")
        except Exception:
            prefs = {}
        if prefs.get("country") != country or prefs.get("locale") != expected_prefix or prefs.get("currency") != expected_currency:
            return ("FAIL", f"Stored prefs mismatch after accepting {country} banner: {prefs}", {})
        if not info["hasGlobal"]:
            return (
                "FAIL",
                f"Localized storefront {expected_path} does not load window.EntiuGlobal (pre-M4 localized tree gap)",
                {"url": page.url, "prefs": prefs},
            )
    return ("PASS", f"First entry {country} -> {expected_prefix}/{expected_currency} verified end-to-end", {})


def test_t3_s01_first_entry_pl(ctx: TestContext) -> ResultTuple:
    return _run_first_entry_redirect_scenario(
        ctx,
        country="PL",
        expected_prefix="pl",
        expected_lang_prefix="pl",
        expected_currency="PLN",
        banner_must_mention=("Polsk", "Poland"),
    )


def test_t3_s02_first_entry_de(ctx: TestContext) -> ResultTuple:
    return _run_first_entry_redirect_scenario(
        ctx,
        country="DE",
        expected_prefix="de",
        expected_lang_prefix="de",
        expected_currency="EUR",
        banner_must_mention=("Deutsch", "Niemcy", "Germany"),
    )


def test_t3_s03_first_entry_es(ctx: TestContext) -> ResultTuple:
    return _run_first_entry_redirect_scenario(
        ctx,
        country="ES",
        expected_prefix="es",
        expected_lang_prefix="es",
        expected_currency="EUR",
        banner_must_mention=("Espa", "Hiszpan", "Spain"),
    )


def test_t3_s04_first_entry_gb(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="GB",
        navigator_languages=["en-GB", "en"],
    ) as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or status != 200:
            return ("FAIL", f"GET / failed: status={status}, err={err}", {})
        if not _wait_for_global_engine(page):
            return ("FAIL", "EntiuGlobal failed to initialize on / for GB", {})
        page.wait_for_timeout(350)
        cur_path = urllib.parse.urlsplit(page.url).path
        if cur_path not in ("/", "/index.html"):
            return ("FAIL", f"GB visitor unexpectedly redirected from / to {page.url}", {})
        info = page.evaluate(
            """() => ({
              state: window.EntiuGlobal.getState(),
              flagTxt: document.getElementById('entiuFlagBtn')?.innerText || '',
              price15: window.EntiuGlobal.formatPrice(15, 'GBP', 'en-gb'),
            })"""
        )
        st = info["state"]
        if st.get("country") != "GB" or st.get("locale") != "en-gb" or st.get("currency") != "GBP":
            return ("FAIL", f"GB state mismatch on /: {st}", {})
        if "GBP" not in info["flagTxt"] or "£15" not in info["price15"]:
            return ("FAIL", f"GB header flag / price mismatch: {info}", {})
    return ("PASS", "GB first entry stays on / with GB / en-gb / GBP (£15)", {})


def test_t3_s05_first_entry_us(ctx: TestContext) -> ResultTuple:
    return _run_first_entry_redirect_scenario(
        ctx,
        country="US",
        expected_prefix="en-us",
        expected_lang_prefix="en-US",
        expected_currency="USD",
        banner_must_mention=("United States", "Stany", "English"),
    )


def test_t3_s06_polish_expat_in_germany_pl_eur(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="DE") as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or status != 200:
            return ("FAIL", f"GET / failed: status={status}, err={err}", {})
        if not _wait_for_global_engine(page):
            return ("FAIL", "EntiuGlobal missing on /", {})
        # Dismiss banner via real UI click if shown
        _dismiss_geo_banner_ui(page)
        page.locator("#entiuFlagBtn").click()
        if not _wait_for_selector_visible(page, "#entiuRegionModal.open"):
            return ("FAIL", "Region modal did not open", {})
        page.evaluate("() => window.EntiuGlobal.setCountry('DE', { applySuggestions: false })")
        page.locator("#erCurrencySelect").select_option("EUR")
        page.locator("#erLocaleSelect").select_option("pl")
        page.wait_for_function(
            "() => { const s = window.EntiuGlobal?.getState(); return s && s.country === 'DE' && s.locale === 'pl' && s.currency === 'EUR'; }",
            timeout=3000,
        )

        st = page.evaluate("() => window.EntiuGlobal.getState()")
        if st.get("country") != "DE" or st.get("locale") != "pl" or st.get("currency") != "EUR":
            return ("FAIL", f"Expat DE+pl+EUR state lost on /: {st}", {})

        # Verify /pl/ storefront renders with EntiuGlobal & EUR
        st_pl, err_pl = _safe_goto(page, f"{ctx.base_url}/pl/")
        if err_pl or st_pl != 200:
            return ("FAIL", f"/pl/ failed: status={st_pl}, err={err_pl}", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "/pl/ does not load window.EntiuGlobal (pre-M4 localized tree gap)", {})
        pl_info = page.evaluate(
            """() => ({
              state: window.EntiuGlobal.getState(),
              body: document.body.innerText,
            })"""
        )
        pst = pl_info["state"]
        if pst.get("currency") != "EUR" or pst.get("locale") != "pl":
            return ("FAIL", f"/pl/ did not preserve EUR/pl for Polish expat in DE: {pst}", {})
        if "18" not in pl_info["body"] and "72" not in pl_info["body"]:
            return ("FAIL", "EUR prices (€18/€72) not rendered on /pl/", {})
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            return ("FAIL", f"Runtime errors in T3-S06: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}", {})
    return ("PASS", "Polish expat in DE (DE + pl + EUR) preserved across modal and /pl/", {})


def _run_independent_combo_scenario(
    ctx: TestContext, *, country: str, locale: str, currency: str, expected_price_tokens: Tuple[str, ...], expected_minor: int
) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country=country) as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or status != 200:
            return ("FAIL", f"GET / failed: status={status}, err={err}", {})
        if not _wait_for_global_engine(page):
            return ("FAIL", "EntiuGlobal missing on /", {})
        page.evaluate(
            """async ([c, l, ccy]) => {
              await window.EntiuGlobal.setCountry(c, { applySuggestions: false });
              await window.EntiuGlobal.setLocale(l, { navigate: false });
              window.EntiuGlobal.setCurrency(ccy);
            }""",
            [country, locale, currency],
        )
        st_loc, err_loc = _safe_goto(page, f"{ctx.base_url}/{locale}/")
        if err_loc or st_loc != 200:
            return ("FAIL", f"/{locale}/ failed: status={st_loc}, err={err_loc}", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", f"/{locale}/ does not load window.EntiuGlobal (pre-M4 gap)", {})
        dom = page.evaluate(
            """() => ({
              state: window.EntiuGlobal.getState(),
              body: document.body.innerText,
              p15: window.EntiuGlobal.formatPrice(15, window.EntiuGlobal.getState().currency, window.EntiuGlobal.getState().locale),
            })"""
        )
        st = dom["state"]
        if st.get("country") != country or st.get("locale") != locale or st.get("currency") != currency:
            return ("FAIL", f"/{locale}/ lost {country}+{locale}+{currency} state: {st}", {})
        if not any(tok in dom["body"] for tok in expected_price_tokens):
            return ("FAIL", f"Expected currency tokens {expected_price_tokens} not rendered in /{locale}/ UI", {})

    if not ctx.is_live_api:
        r = _post_checkout(
            ctx,
            template_id="ENTIU-AUTO-001",
            tier="zip",
            currency=currency,
            locale=locale,
            template_locale=locale,
            country=country,
            headers={"CF-IPCountry": country, "X-Mock-CF-Country": country},
        )
        if r.status_code != 200:
            return ("FAIL", f"POST /api/checkout returned {r.status_code}: {r.text[:200]}", {})
        d = r.json()
        if d.get("totalMinor") != expected_minor or d.get("buyerLocale") != locale or d.get("buyerCountry") != country:
            return ("FAIL", f"Checkout mismatch for {country}+{locale}+{currency}: {d}", {})
    return ("PASS", f"Independent combo {country} + {locale} + {currency} verified", {})


def test_t3_s07_independent_de_pln(ctx: TestContext) -> ResultTuple:
    return _run_independent_combo_scenario(
        ctx, country="DE", locale="de", currency="PLN", expected_price_tokens=("80", "321"), expected_minor=8000
    )


def test_t3_s08_independent_pl_usd(ctx: TestContext) -> ResultTuple:
    return _run_independent_combo_scenario(
        ctx, country="PL", locale="pl", currency="USD", expected_price_tokens=("$19", "$76"), expected_minor=1900
    )


def test_t3_s09_independent_es_gbp(ctx: TestContext) -> ResultTuple:
    return _run_independent_combo_scenario(
        ctx, country="ES", locale="es", currency="GBP", expected_price_tokens=("£15", "£60"), expected_minor=1500
    )


def test_t3_s10_language_switch_with_product_in_cart(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/pl/")
        if err or status != 200:
            return ("FAIL", f"GET /pl/ failed: status={status}, err={err}", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "/pl/ does not load window.EntiuGlobal (pre-M4 localized tree gap)", {})
        has_cart = page.evaluate("() => Boolean(window.EntiuCart && document.getElementById('entiuFlagBtn'))")
        if not has_cart:
            return ("FAIL", "/pl/ missing EntiuCart or #entiuFlagBtn", {})

        page.evaluate(
            """() => {
              window.EntiuGlobal.setCurrency('USD');
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', false, { templateLocale: 'pl' });
            }"""
        )
        page.locator("#entiuFlagBtn").click()
        if not _wait_for_selector_visible(page, "#erLocaleSelect"):
            return ("FAIL", "#erLocaleSelect not visible in modal", {})

        try:
            with page.expect_navigation(timeout=4000):
                page.locator("#erLocaleSelect").select_option("de")
        except PlaywrightError:
            page.wait_for_timeout(400)

        if "/de/" not in urllib.parse.urlsplit(page.url).path:
            return ("FAIL", f"Switching #erLocaleSelect to 'de' on /pl/ did not navigate to /de/ (url={page.url})", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "/de/ failed to boot EntiuGlobal after switch", {})

        after = page.evaluate(
            """() => ({
              state: window.EntiuGlobal.getState(),
              bag: document.getElementById('bagCount')?.textContent?.trim() || '',
              cart: JSON.parse(localStorage.getItem('entiu_cart_v2') || '[]'),
            })"""
        )
        if after["bag"] != "1" or not after["cart"] or after["state"].get("currency") != "USD":
            return ("FAIL", f"Cart or USD currency lost across pl->de switch: {after}", {})
    return ("PASS", "Language switch /pl/ -> /de/ preserved cart item and USD currency", {})


def test_t3_s11_currency_change_during_shopping(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="GB") as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/marketplace.html")
        if err or status != 200:
            return ("FAIL", f"GET /marketplace.html failed: status={status}, err={err}", {})
        if not _wait_for_global_engine(page):
            return ("FAIL", "EntiuGlobal failed on /marketplace.html", {})

        initial_path = urllib.parse.urlsplit(page.url).path
        page.evaluate(
            """() => {
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', false);
              window.EntiuCart.open();
            }"""
        )
        if not _wait_for_selector_visible(page, "#orderDrawer #drawerPriceLabel"):
            return ("FAIL", "#orderDrawer #drawerPriceLabel not visible", {})

        readings: Dict[str, Any] = {}
        for ccy in ("GBP", "PLN", "EUR"):
            page.evaluate("(c) => window.EntiuGlobal.setCurrency(c)", ccy)
            page.wait_for_timeout(150)
            readings[ccy] = page.evaluate(
                """() => ({
                  path: window.location.pathname,
                  state: window.EntiuGlobal.getState(),
                  priceLabel: document.getElementById('drawerPriceLabel')?.textContent || '',
                  bag: document.getElementById('bagCount')?.textContent?.trim() || '',
                })"""
            )
            r_ccy = readings[ccy]
            if r_ccy["path"] != initial_path:
                return ("FAIL", f"Currency change {ccy} changed URL path {initial_path} -> {r_ccy['path']}", {})
            if r_ccy["state"].get("locale") != "en-gb" or r_ccy["state"].get("country") != "GB" or r_ccy["bag"] != "1":
                return ("FAIL", f"Currency change {ccy} mutated locale/country/cart: {r_ccy}", {})

        if "60" not in readings["GBP"]["priceLabel"]:
            return ("FAIL", f"GBP price label invalid: {readings['GBP']['priceLabel']!r}", {})
        if "321" not in readings["PLN"]["priceLabel"]:
            return ("FAIL", f"PLN price label missing 321: {readings['PLN']['priceLabel']!r}", {})
        if "72" not in readings["EUR"]["priceLabel"]:
            return ("FAIL", f"EUR price label missing 72: {readings['EUR']['priceLabel']!r}", {})
    return ("PASS", "Currency switch GBP->PLN->EUR updated drawer prices in place without changing URL/locale/country/cart", {})


def test_t3_s12_login_after_language_change_syncs_account(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Account registration & global sync check skipped against live production D1", {})

    email = f"e2e-s12-{uuid.uuid4().hex[:8]}@example.test"
    password = "TestPassword!2026"

    # Context 1: set pl / EUR / PL and register on /portal.html (calls PATCH /api/me)
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="GB") as bctx1:
        page1 = bctx1.new_page()
        st1, err1 = _safe_goto(page1, f"{ctx.base_url}/portal.html")
        if err1 or st1 != 200:
            return ("FAIL", f"GET /portal.html failed: status={st1}, err={err1}", {})
        if not _wait_for_global_engine(page1):
            return ("FAIL", "EntiuGlobal failed on /portal.html", {})

        page1.evaluate(
            """async () => {
              await window.EntiuGlobal.setCountry('PL', { applySuggestions: false });
              await window.EntiuGlobal.setLocale('pl', { navigate: false });
              window.EntiuGlobal.setCurrency('EUR');
            }"""
        )
        page1.locator("#authTabRegister").click()
        page1.locator("#regName").fill("Anna Kowalska")
        page1.locator("#regEmail").fill(email)
        page1.locator("#regPassword").fill(password)
        page1.locator("#registerForm button[type='submit']").click()

        if not _wait_for_selector_visible(page1, "#portalAppView", timeout_ms=5000):
            fb = page1.locator("#authFeedback").inner_text() if page1.locator("#authFeedback").count() else ""
            return ("FAIL", f"Registration did not open #portalAppView (feedback={fb!r})", {})

    # Context 2: completely fresh browser context (no cookies, no localStorage) -> login on /portal.html
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="GB") as bctx2:
        page2 = bctx2.new_page()
        st2, err2 = _safe_goto(page2, f"{ctx.base_url}/portal.html")
        if err2 or st2 != 200:
            return ("FAIL", f"Second context GET /portal.html failed: status={st2}, err={err2}", {})
        if not _wait_for_global_engine(page2):
            return ("FAIL", "EntiuGlobal failed on /portal.html (ctx2)", {})

        page2.locator("#authTabLogin").click()
        page2.locator("#loginEmail").fill(email)
        page2.locator("#loginPassword").fill(password)
        page2.locator("#loginForm button[type='submit']").click()

        if not _wait_for_selector_visible(page2, "#portalAppView", timeout_ms=5000):
            fb = page2.locator("#authFeedback").inner_text() if page2.locator("#authFeedback").count() else ""
            return ("FAIL", f"Login did not open #portalAppView (feedback={fb!r})", {})

        page2.wait_for_timeout(300)
        synced = page2.evaluate("() => window.EntiuGlobal.getState()")
        if synced.get("locale") != "pl" or synced.get("currency") != "EUR" or synced.get("country") != "PL":
            return ("FAIL", f"Account login did not sync global prefs pl/EUR/PL: {synced}", {"synced": synced})
    return ("PASS", "Account login on /portal.html synced global preferences pl / EUR / PL", {})


def test_t3_s13_return_from_stripe_preserves_locale_currency_country(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Checkout creation skipped against live Stripe", {})

    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="PL") as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or status != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"Failed to boot EntiuGlobal on /: status={status}, err={err}", {})

        ret_urls = page.evaluate(
            """async () => {
              await window.EntiuGlobal.setCountry('PL', { applySuggestions: false });
              await window.EntiuGlobal.setLocale('pl', { navigate: false });
              window.EntiuGlobal.setCurrency('PLN');
              return window.EntiuGlobal.getCheckoutReturnUrls('pl');
            }"""
        )
        if "/pl/" not in ret_urls.get("successUrl", "") or "currency=PLN" not in ret_urls.get("successUrl", ""):
            return ("FAIL", f"getCheckoutReturnUrls('pl') invalid: {ret_urls}", {})

        r = _post_checkout(
            ctx,
            template_id="ENTIU-AUTO-001",
            tier="zip",
            currency="PLN",
            locale="pl",
            template_locale="pl",
            country="PL",
            return_paths=ret_urls,
            headers={"CF-IPCountry": "PL", "X-Mock-CF-Country": "PL"},
        )
        if r.status_code != 200:
            return ("FAIL", f"POST /api/checkout returned {r.status_code}: {r.text[:200]}", {})
        data = r.json()
        succ_url = data.get("successUrl") or ret_urls["successUrl"]
        local_succ = _rewrite_origin(succ_url, ctx.base_url)

        st_ret, err_ret = _safe_goto(page, local_succ)
        if err_ret or st_ret != 200:
            return ("FAIL", f"Return from Stripe URL {local_succ} returned status={st_ret}, err={err_ret}", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", f"Stripe return page {local_succ} lacks window.EntiuGlobal (pre-M4 localized tree gap)", {})

        after = page.evaluate("() => window.EntiuGlobal.getState()")
        if after.get("locale") != "pl" or after.get("currency") != "PLN" or after.get("country") != "PL":
            return ("FAIL", f"Stripe return lost locale/currency/country: {after}", {})
    return ("PASS", "Return from Stripe preserved /pl/, PLN, and PL with EntiuGlobal active", {})


def test_t3_s14_close_and_reopen_storefront_persistence(ctx: TestContext) -> ResultTuple:
    saved_state: Dict[str, Any] = {}
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="GB") as bctx1:
        page1 = bctx1.new_page()
        st1, err1 = _safe_goto(page1, f"{ctx.base_url}/")
        if err1 or st1 != 200 or not _wait_for_global_engine(page1):
            return ("FAIL", f"GET / failed: status={st1}, err={err1}", {})
        page1.evaluate(
            """async () => {
              await window.EntiuGlobal.setCountry('CH', { applySuggestions: false });
              await window.EntiuGlobal.setLocale('fr', { navigate: false });
              window.EntiuGlobal.setCurrency('CHF');
              window.EntiuGlobal.setTemplateLocale('it');
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false, { templateLocale: 'it' });
              window.EntiuCart.applyPromo('WELCOME10');
            }"""
        )
        page1.wait_for_timeout(150)
        saved_state = bctx1.context.storage_state()

    raw_browser = ctx.browser._browser
    if raw_browser is None:
        return ("FAIL", "Browser instance unavailable for storage_state reopen test", {})

    raw_ctx2 = raw_browser.new_context(
        locale="en-GB",
        viewport={"width": 1440, "height": 900},
        ignore_https_errors=True,
        storage_state=saved_state,
    )
    with ManagedBrowserContext(raw_ctx2, ctx.base_url, ctx.api_url, timeout_ms=ctx.timeout_ms) as bctx2:
        page2 = bctx2.new_page()
        st2, err2 = _safe_goto(page2, f"{ctx.base_url}/")
        if err2 or st2 != 200 or not _wait_for_global_engine(page2):
            return ("FAIL", f"Reopened browser GET / failed: status={st2}, err={err2}", {})
        res = page2.evaluate(
            """() => ({
              state: window.EntiuGlobal.getState(),
              bag: document.getElementById('bagCount')?.textContent?.trim() || '',
              promo: window.EntiuCart ? window.EntiuCart.getPromoCode() : '',
            })"""
        )
        st = res["state"]
        if (
            st.get("country") != "CH"
            or st.get("locale") != "fr"
            or st.get("currency") != "CHF"
            or st.get("templateLocale") != "it"
            or res["bag"] != "1"
            or res["promo"] != "WELCOME10"
        ):
            return ("FAIL", f"State lost after closing & reopening browser: {res}", {})
    return ("PASS", "Closing and reopening storefront restored CH/fr/CHF/it, cart=1, and WELCOME10", {})


def test_t3_s15_direct_de_url_no_forced_ip_redirect(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="PL",
        navigator_languages=["pl-PL", "pl"],
    ) as bctx:
        page = bctx.new_page()
        status, err = _safe_goto(page, f"{ctx.base_url}/de/")
        if err or status != 200:
            return ("FAIL", f"GET /de/ failed: status={status}, err={err}", {})
        page.wait_for_timeout(400)
        cur_path = urllib.parse.urlsplit(page.url).path
        if cur_path != "/de/":
            return ("FAIL", f"Direct /de/ visit under PL IP was redirected to {page.url}", {})
        info = page.evaluate(
            """() => ({
              lang: document.documentElement.lang || '',
              hasBanner: Boolean(document.getElementById('entiuGeoBanner')),
              hasGlobal: Boolean(window.EntiuGlobal),
              badLinks: Array.from(document.querySelectorAll('header nav a[href]'))
                .map(a => a.getAttribute('href') || '')
                .filter(h => h.includes('?lang=') || h.startsWith('../marketplace') || h.startsWith('../portal')),
            })"""
        )
        if not info["lang"].lower().startswith("de"):
            return ("FAIL", f"/de/ html[lang]={info['lang']!r}", {})
        if info["hasBanner"]:
            return ("FAIL", "/de/ showed root first-entry geo banner on regional URL", {})
        if not info["hasGlobal"]:
            return ("FAIL", "/de/ does not load window.EntiuGlobal (pre-M4 gap)", {})
        if info["badLinks"]:
            return ("FAIL", f"/de/ nav contains English-return/query links: {info['badLinks']}", {})
    return ("PASS", "Direct /de/ visit under PL IP stayed on /de/ with EntiuGlobal and localized nav", {})


def test_t3_s16_vpn_explicit_hierarchy(ctx: TestContext) -> ResultTuple:
    # (a) Clean visit from JP IP with Polish browser language -> banner offers browser lang button
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="JP",
        navigator_languages=["pl-PL", "pl"],
    ) as bctx1:
        page1 = bctx1.new_page()
        st1, err1 = _safe_goto(page1, f"{ctx.base_url}/")
        if err1 or st1 != 200 or not _wait_for_global_engine(page1):
            return ("FAIL", f"GET / failed: status={st1}, err={err1}", {})
        if not _wait_for_selector_visible(page1, "#entiuGeoBanner", timeout_ms=3500):
            return ("FAIL", "Geo banner missing for JP IP + pl-PL browser", {})
        if page1.locator("#erGeoBrowserLangBtn").count() == 0 or page1.locator("#erGeoGoBtn").count() == 0:
            return ("FAIL", "VPN banner missing #erGeoBrowserLangBtn or #erGeoGoBtn", {})
        try:
            with page1.expect_navigation(timeout=4000):
                page1.locator("#erGeoBrowserLangBtn").click()
        except PlaywrightError:
            page1.wait_for_timeout(350)
        if "/pl/" not in urllib.parse.urlsplit(page1.url).path:
            return ("FAIL", f"Clicking #erGeoBrowserLangBtn did not navigate to /pl/ (got {page1.url})", {})

    # (b) Saved explicitLocale + explicitCurrency suppresses banner & survives JP IP
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="JP",
        navigator_languages=["ja-JP", "ja"],
    ) as bctx2:
        page2 = bctx2.new_page()
        page2.add_init_script(
            """localStorage.setItem('entiu_global_prefs_v4', JSON.stringify({
              country: 'PL', region: 'europe', locale: 'pl', currency: 'PLN',
              templateLocale: 'pl', explicitCountry: true, explicitLocale: true,
              explicitCurrency: true, explicitTemplateLocale: true, bannerDismissed: true
            }));"""
        )
        st2, err2 = _safe_goto(page2, f"{ctx.base_url}/")
        if err2 or st2 != 200 or not _wait_for_global_engine(page2):
            return ("FAIL", f"GET / (saved explicit prefs) failed: status={st2}, err={err2}", {})
        page2.wait_for_timeout(400)
        res2 = page2.evaluate(
            """() => ({
              state: window.EntiuGlobal.getState(),
              banner: Boolean(document.getElementById('entiuGeoBanner')),
            })"""
        )
        if res2["banner"]:
            return ("FAIL", "Geo banner reappeared despite saved explicit preferences under JP VPN", {})
        if res2["state"].get("locale") != "pl" or res2["state"].get("currency") != "PLN":
            return ("FAIL", f"VPN JP IP overrode explicit pl/PLN prefs: {res2['state']}", {})
    return ("PASS", "VPN user (JP IP + pl-PL / explicit pl+PLN) respected hierarchy cleanly", {})


def test_t3_s17_mobile_375_responsive(ctx: TestContext) -> ResultTuple:
    issues: List[str] = []
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        viewport={"width": 375, "height": 812},
        mock_cf_country="GB",
    ) as bctx:
        page = bctx.new_page()
        for path in ("/", "/pl/", "/ar/"):
            st, err = _safe_goto(page, f"{ctx.base_url}{path}")
            if err or st != 200:
                issues.append(f"{path}: HTTP {st} err={err}")
                continue
            if not _wait_for_global_engine(page, timeout_ms=2500):
                issues.append(f"{path}: EntiuGlobal missing")
                continue
            flag_ok = page.evaluate(
                """() => {
                  const btn = document.getElementById('entiuFlagBtn');
                  if (!btn) return false;
                  const r = btn.getBoundingClientRect();
                  const drawer = document.getElementById('mobileNavDrawer');
                  const inDrawer = drawer ? drawer.contains(btn) : false;
                  return r.width > 0 && r.height > 0 && !inDrawer;
                }"""
            )
            if not flag_ok:
                issues.append(f"{path}: #entiuFlagBtn hidden or inside #mobileNavDrawer")
            ov, sw, iw = check_horizontal_overflow(page, 375, 812)
            if ov > 0:
                issues.append(f"{path}: overflow +{ov}px ({sw}>{iw})")

        # Open modal and cart drawer on / at 375px while #entiuGeoBanner is visible (first visit)
        _safe_goto(page, f"{ctx.base_url}/")
        if _wait_for_global_engine(page, timeout_ms=2500):
            if not _wait_for_selector_visible(page, "#entiuGeoBanner", timeout_ms=3500):
                issues.append("/: #entiuGeoBanner did not appear on first visit at 375px")
            else:
                ov_banner = page.evaluate(
                    """() => {
                      const banner = document.getElementById('entiuGeoBanner');
                      const hdr = document.querySelector('header');
                      const flag = document.getElementById('entiuFlagBtn');
                      if (!banner || !hdr || !flag) return { ok: false, reason: 'missing element' };
                      const br = banner.getBoundingClientRect();
                      const hr = hdr.getBoundingClientRect();
                      const fr = flag.getBoundingClientRect();
                      const rectOverlap = (a, b) => {
                        const x = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
                        const y = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
                        return Math.round(x * y * 100) / 100;
                      };
                      return {
                        ok: true,
                        hdrOverlap: rectOverlap(br, hr),
                        flagOverlap: rectOverlap(br, fr),
                        bannerTop: br.top,
                        hdrBottom: hr.bottom,
                      };
                    }"""
                )
                if not ov_banner.get("ok") or ov_banner.get("hdrOverlap", 1) > 0 or ov_banner.get("flagOverlap", 1) > 0:
                    issues.append(f"/: #entiuGeoBanner overlaps header/#entiuFlagBtn at 375px: {ov_banner}")
            try:
                page.locator("#entiuFlagBtn").click(timeout=4000)
            except PlaywrightError as exc:
                issues.append(f"/: #entiuFlagBtn click failed at 375px: {exc}")
            else:
                if not _wait_for_selector_visible(page, "#entiuRegionModal.open"):
                    issues.append("/: modal did not open at 375px")
                else:
                    ov_m, sw_m, iw_m = check_horizontal_overflow(page, 375, 812)
                    if ov_m > 0:
                        issues.append(f"/: modal overflow +{ov_m}px ({sw_m}>{iw_m})")
                    page.keyboard.press("Escape")
            page.evaluate("() => { if (window.EntiuCart) { window.EntiuCart.addItem('ENTIU-AUTO-001','zip',false); window.EntiuCart.open(); } }")
            if not _wait_for_selector_visible(page, "#orderDrawer"):
                issues.append("/: #orderDrawer did not open at 375px")
            else:
                ov_c, sw_c, iw_c = check_horizontal_overflow(page, 375, 812)
                if ov_c > 0:
                    issues.append(f"/: cart drawer overflow +{ov_c}px ({sw_c}>{iw_c})")
    if issues:
        return ("FAIL", f"Mobile 375px responsive failures: {issues}", {"issues": issues})
    return ("PASS", "Mobile 375px selector, modal, cart drawer & 0px overflow verified on /, /pl/, /ar/", {})


def test_t3_s18_tablet_768_responsive(ctx: TestContext) -> ResultTuple:
    issues: List[str] = []
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        viewport={"width": 768, "height": 1024},
        mock_cf_country="GB",
    ) as bctx:
        page = bctx.new_page()
        for path in ("/", "/pl/", "/de/"):
            st, err = _safe_goto(page, f"{ctx.base_url}{path}")
            if err or st != 200:
                issues.append(f"{path}: HTTP {st} err={err}")
                continue
            if not _wait_for_global_engine(page, timeout_ms=2500):
                issues.append(f"{path}: EntiuGlobal missing")
                continue
            if not _wait_for_selector_visible(page, "#entiuFlagBtn"):
                issues.append(f"{path}: #entiuFlagBtn not visible at 768px")
                continue
            ov, sw, iw = check_horizontal_overflow(page, 768, 1024)
            if ov > 0:
                issues.append(f"{path}: overflow +{ov}px ({sw}>{iw})")
        _safe_goto(page, f"{ctx.base_url}/")
        if _wait_for_global_engine(page, timeout_ms=2500) and page.locator("#entiuFlagBtn").count():
            if not _wait_for_selector_visible(page, "#entiuGeoBanner", timeout_ms=3500):
                issues.append("/: #entiuGeoBanner did not appear on first visit at 768px")
            else:
                ov_banner = page.evaluate(
                    """() => {
                      const banner = document.getElementById('entiuGeoBanner');
                      const hdr = document.querySelector('header');
                      const flag = document.getElementById('entiuFlagBtn');
                      if (!banner || !hdr || !flag) return { ok: false, reason: 'missing element' };
                      const br = banner.getBoundingClientRect();
                      const hr = hdr.getBoundingClientRect();
                      const fr = flag.getBoundingClientRect();
                      const rectOverlap = (a, b) => {
                        const x = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
                        const y = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
                        return Math.round(x * y * 100) / 100;
                      };
                      return {
                        ok: true,
                        hdrOverlap: rectOverlap(br, hr),
                        flagOverlap: rectOverlap(br, fr),
                        bannerTop: br.top,
                        hdrBottom: hr.bottom,
                      };
                    }"""
                )
                if not ov_banner.get("ok") or ov_banner.get("hdrOverlap", 1) > 0 or ov_banner.get("flagOverlap", 1) > 0:
                    issues.append(f"/: #entiuGeoBanner overlaps header/#entiuFlagBtn at 768px: {ov_banner}")
            try:
                page.locator("#entiuFlagBtn").click(timeout=4000)
                if not _wait_for_selector_visible(page, "#entiuRegionModal.open"):
                    issues.append("/: modal failed to open at 768px")
            except PlaywrightError as exc:
                issues.append(f"/: #entiuFlagBtn click failed at 768px: {exc}")
    if issues:
        return ("FAIL", f"Tablet 768px responsive failures: {issues}", {"issues": issues})
    return ("PASS", "Tablet 768px selector, modal & 0px overflow verified on /, /pl/, /de/", {})


def test_t3_s19_desktop_1440_responsive(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        viewport={"width": 1440, "height": 900},
        mock_cf_country="GB",
    ) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200:
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})
        if not _wait_for_global_engine(page):
            return ("FAIL", "EntiuGlobal failed to initialize on /", {})
        if not _wait_for_selector_visible(page, "#entiuFlagBtn"):
            return ("FAIL", "#entiuFlagBtn not visible at 1440px", {})

        btn_txt = page.locator("#entiuFlagBtn").inner_text()
        if "GB" not in btn_txt or "GBP" not in btn_txt:
            return ("FAIL", f"Desktop flag button missing ISO/currency: {btn_txt!r}", {})

        _dismiss_geo_banner_ui(page)
        try:
            page.locator("#entiuFlagBtn").click(timeout=4000)
        except PlaywrightError as exc:
            return ("FAIL", f"#entiuFlagBtn click failed at 1440px: {exc}", {})
        if not _wait_for_selector_visible(page, "#entiuRegionModal.open"):
            return ("FAIL", "#entiuRegionModal did not open at 1440px", {})

        modal_info = page.evaluate(
            """() => ({
              regionIds: Array.from(document.querySelectorAll('#erRegionTabs button[data-region]')).map(b => b.getAttribute('data-region')),
              hasSearch: Boolean(document.getElementById('erCountrySearch')),
              hasMetaBox: Boolean(document.querySelector('.er-meta-box')),
              cards: document.querySelectorAll('#erCountryGrid .er-card').length,
            })"""
        )
        expected_region_ids = {"europe", "north_america", "south_america", "asia", "middle_east", "africa", "oceania"}
        missing_regions = sorted(expected_region_ids - set(modal_info["regionIds"]))
        if missing_regions or not modal_info["hasSearch"] or not modal_info["hasMetaBox"] or modal_info["cards"] < 30:
            return ("FAIL", f"Desktop 7-region modal incomplete: missing_regions={missing_regions}, info={modal_info}", {})

        ov, sw, iw = check_horizontal_overflow(page, 1440, 900)
        if ov > 0:
            return ("FAIL", f"Desktop 1440px horizontal overflow +{ov}px ({sw}>{iw})", {})
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            return ("FAIL", f"Runtime errors in T3-S19: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}", {})
    return ("PASS", f"Desktop 1440px flag selector & 7-region modal ({modal_info['cards']} countries, 0px overflow) verified", {})


def test_t3_s20_googlebot_all_34_regional_urls(ctx: TestContext) -> ResultTuple:
    google_ua = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
    hdrs = {"User-Agent": google_ua, "CF-IPCountry": "PL", "X-Mock-CF-Country": "PL"}
    sess = requests.Session()
    sess.headers.update(hdrs)

    failures: List[str] = []
    # Check sitemap_index.xml, robots.txt, llms.txt
    rb = sess.get(f"{ctx.base_url}/robots.txt", timeout=8, allow_redirects=False)
    llms = sess.get(f"{ctx.base_url}/llms.txt", timeout=8, allow_redirects=False)
    sm_idx = sess.get(f"{ctx.base_url}/sitemap_index.xml", timeout=8, allow_redirects=False)
    if rb.status_code != 200 or llms.status_code != 200 or sm_idx.status_code != 200:
        failures.append(f"crawl files: robots={rb.status_code}, llms={llms.status_code}, sitemap_index={sm_idx.status_code}")
    else:
        missing_in_sm = [c for c in CANONICAL_34_PREFIXES if f"/{c}/" not in sm_idx.text and f"sitemap-{c}.xml" not in sm_idx.text]
        if missing_in_sm:
            failures.append(f"sitemap_index missing locales: {missing_in_sm[:6]}")

    # Check / + all 34 canonical prefixes
    urls_to_check = [("/", "en", "https://entiu.store/")] + [
        (f"/{c}/", CANONICAL_34_LOCALES[c]["bcp47"].split("-")[0].lower(), f"https://entiu.store/{c}/")
        for c in CANONICAL_34_PREFIXES
    ]
    for path, exp_lang, exp_canon in urls_to_check:
        r = sess.get(f"{ctx.base_url}{path}", timeout=8, allow_redirects=False)
        if r.status_code != 200:
            failures.append(f"{path}: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        canon = soup.find("link", attrs={"rel": "canonical"})
        canon_href = (canon.get("href") or "") if canon else ""
        if canon_href != exp_canon:
            failures.append(f"{path}: canonical={canon_href!r}!={exp_canon!r}")
            continue
        hl_tags = soup.find_all("link", attrs={"rel": "alternate"})
        hl_vals = [str(l.get("href") or "") for l in hl_tags if l.get("hreflang")]
        if len(hl_vals) < 35:
            failures.append(f"{path}: only {len(hl_vals)} hreflang tags (<35)")
            continue
        if any(f"/{leg}/" in h for h in hl_vals for leg in ("fr-fr", "es-es", "pt-pt", "nb")):
            failures.append(f"{path}: legacy hreflang URL found")
            continue
        for s in soup.find_all("script", attrs={"type": "application/ld+json"}):
            raw = s.string or s.get_text() or ""
            if "AggregateRating" in raw:
                failures.append(f"{path}: forbidden AggregateRating in JSON-LD")
                break
        if any(term in r.text for term in PROHIBITED_TERMS):
            failures.append(f"{path}: prohibited term in HTML")

    if failures:
        return ("FAIL", f"Googlebot 34-URL SEO audit failed ({len(failures)} issues): {failures[:8]}", {"failures": failures[:20]})
    return ("PASS", "Googlebot verified across / and all 34 canonical URLs + sitemap_index/robots/llms.txt", {})


def test_t3_s21_purchase_project_different_template_locale(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="US") as bctx:
        page = bctx.new_page()
        st1, err1 = _safe_goto(page, f"{ctx.base_url}/")
        if err1 or st1 != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st1}, err={err1}", {})
        page.evaluate(
            """async () => {
              await window.EntiuGlobal.setCountry('US', { applySuggestions: false });
              await window.EntiuGlobal.setLocale('en-us', { navigate: false });
              window.EntiuGlobal.setCurrency('USD');
              window.EntiuGlobal.setTemplateLocale('fr');
            }"""
        )

        # Check product page ENTIU-GASTRO-002.html
        st_prod, err_prod = _safe_goto(page, f"{ctx.base_url}/products/ENTIU-GASTRO-002.html")
        if err_prod or st_prod != 200:
            return ("FAIL", f"GET /products/ENTIU-GASTRO-002.html failed: status={st_prod}, err={err_prod}", {})
        _wait_for_global_engine(page, timeout_ms=2500)

        prod_info = page.evaluate(
            """() => ({
              hasGlobal: Boolean(window.EntiuGlobal),
              tplVal: document.getElementById('tplLangSelect')?.value || '',
              demoHref: document.getElementById('openDemoBtn')?.getAttribute('href') || '',
              state: window.EntiuGlobal ? window.EntiuGlobal.getState() : null,
            })"""
        )
        if not prod_info["hasGlobal"]:
            return ("FAIL", "products/ENTIU-GASTRO-002.html does not load window.EntiuGlobal", {"prod_info": prod_info})
        if prod_info["tplVal"] != "fr" or "tpl_lang=fr" not in prod_info["demoHref"]:
            return ("FAIL", f"Product page did not preserve templateLocale=fr: {prod_info}", {})

        # Verify subpage (index > 3925) translates to French via ?tpl_lang=fr
        st_sub, err_sub = _safe_goto(page, f"{ctx.base_url}/templates/v4/ENTIU-GASTRO-002/foraging.html?tpl_lang=fr")
        if err_sub or st_sub != 200:
            return ("FAIL", f"Template subpage foraging.html?tpl_lang=fr failed: {st_sub}", {})
        page.wait_for_function(
            "() => (document.documentElement.lang || '').toLowerCase().startsWith('fr') && !document.title.includes('Larder & Local Growers')",
            timeout=3000,
        )
        sub_txt = page.evaluate("() => ({ lang: document.documentElement.lang, title: document.title, h1: document.querySelector('h1')?.innerText || '' })")
        if not sub_txt["lang"].lower().startswith("fr") or "Larder & Local Growers" in sub_txt["title"] or not sub_txt["h1"].strip():
            return ("FAIL", f"ENTIU-GASTRO-002/foraging.html?tpl_lang=fr not translated: {sub_txt}", {})
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            return ("FAIL", f"Runtime errors in T3-S21: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}", {})

    if not ctx.is_live_api:
        r = _post_checkout(
            ctx,
            template_id="ENTIU-GASTRO-002",
            tier="zip",
            currency="USD",
            locale="en-us",
            template_locale="fr",
            country="US",
            headers={"CF-IPCountry": "US", "X-Mock-CF-Country": "US"},
        )
        if r.status_code != 200:
            return ("FAIL", f"POST /api/checkout returned {r.status_code}", {})
        d = r.json()
        items = d.get("items") or []
        if d.get("buyerLocale") != "en-us" or d.get("templateLocale") != "fr" or not items or items[0].get("project_locale") != "fr":
            return ("FAIL", f"Checkout did not preserve independent project_locale=fr: {d}", {})

    return ("PASS", "Independent templateLocale=fr vs en-us store verified on product, subpage, and checkout", {})


def test_t3_s22_transactional_metadata_and_email_locale(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Checkout transactional metadata check skipped against live Stripe", {})

    cases = [
        ("PL", "pl", "PLN", "de", "ltr", "pl-PL", "pl"),
        ("AE", "ar", "AED", "fr", "rtl", "ar-AE", "auto"),
    ]
    for country, locale, currency, tpl_locale, exp_dir, exp_bcp47, exp_stripe_loc in cases:
        r = _post_checkout(
            ctx,
            template_id="ENTIU-AGENCY-001",
            tier="turnkey",
            currency=currency,
            locale=locale,
            template_locale=tpl_locale,
            country=country,
            headers={"CF-IPCountry": country, "X-Mock-CF-Country": country},
        )
        if r.status_code != 200:
            return ("FAIL", f"POST /api/checkout ({locale}) returned {r.status_code}: {r.text[:200]}", {})
        d = r.json()
        meta = d.get("metadata") or {}
        email_spec = d.get("emailSpec") or {}
        got_email_loc = email_spec.get("locale") if email_spec else meta.get("email_locale")
        got_email_bcp47 = email_spec.get("bcp47") if email_spec else meta.get("email_bcp47")
        got_email_dir = email_spec.get("dir") if email_spec else meta.get("email_dir")
        got_email_tpl = email_spec.get("template_locale") if email_spec else meta.get("template_locale")
        if (
            d.get("buyerLocale") != locale
            or d.get("templateLocale") != tpl_locale
            or d.get("locale") != exp_stripe_loc
            or meta.get("buyer_locale") != locale
            or meta.get("email_locale") != locale
            or meta.get("template_locale") != tpl_locale
            or got_email_loc != locale
            or got_email_bcp47 != exp_bcp47
            or got_email_dir != exp_dir
            or got_email_tpl != tpl_locale
        ):
            return ("FAIL", f"Transactional locale/dir/metadata mismatch for {locale}: {d}", {"response": d})

    return ("PASS", "Transactional emailSpec & Stripe metadata parity verified for pl(ltr) and ar(rtl)", {})


# ===========================================================================
# Registry (10 Pairwise + 22 Sekcja 21 Scenarios = 32 tests)
# ===========================================================================

TIER3_SPECS: List[TestSpec] = [
    TestSpec(
        tid,
        3,
        "Pairwise",
        f"4-Axis Pairwise: {desc}",
        _make_pairwise_fn(cc, loc, ccy, tpl),
    )
    for (tid, cc, loc, ccy, tpl, desc) in PAIRWISE_4_AXIS_CASES
] + [
    TestSpec("T3-S01", 3, "S01", SEKCJA_21_SCENARIOS["S01"], test_t3_s01_first_entry_pl),
    TestSpec("T3-S02", 3, "S02", SEKCJA_21_SCENARIOS["S02"], test_t3_s02_first_entry_de),
    TestSpec("T3-S03", 3, "S03", SEKCJA_21_SCENARIOS["S03"], test_t3_s03_first_entry_es),
    TestSpec("T3-S04", 3, "S04", SEKCJA_21_SCENARIOS["S04"], test_t3_s04_first_entry_gb),
    TestSpec("T3-S05", 3, "S05", SEKCJA_21_SCENARIOS["S05"], test_t3_s05_first_entry_us),
    TestSpec("T3-S06", 3, "S06", SEKCJA_21_SCENARIOS["S06"], test_t3_s06_polish_expat_in_germany_pl_eur),
    TestSpec("T3-S07", 3, "S07", SEKCJA_21_SCENARIOS["S07"], test_t3_s07_independent_de_pln),
    TestSpec("T3-S08", 3, "S08", SEKCJA_21_SCENARIOS["S08"], test_t3_s08_independent_pl_usd),
    TestSpec("T3-S09", 3, "S09", SEKCJA_21_SCENARIOS["S09"], test_t3_s09_independent_es_gbp),
    TestSpec("T3-S10", 3, "S10", SEKCJA_21_SCENARIOS["S10"], test_t3_s10_language_switch_with_product_in_cart),
    TestSpec("T3-S11", 3, "S11", SEKCJA_21_SCENARIOS["S11"], test_t3_s11_currency_change_during_shopping),
    TestSpec("T3-S12", 3, "S12", SEKCJA_21_SCENARIOS["S12"], test_t3_s12_login_after_language_change_syncs_account),
    TestSpec("T3-S13", 3, "S13", SEKCJA_21_SCENARIOS["S13"], test_t3_s13_return_from_stripe_preserves_locale_currency_country),
    TestSpec("T3-S14", 3, "S14", SEKCJA_21_SCENARIOS["S14"], test_t3_s14_close_and_reopen_storefront_persistence),
    TestSpec("T3-S15", 3, "S15", SEKCJA_21_SCENARIOS["S15"], test_t3_s15_direct_de_url_no_forced_ip_redirect),
    TestSpec("T3-S16", 3, "S16", SEKCJA_21_SCENARIOS["S16"], test_t3_s16_vpn_explicit_hierarchy),
    TestSpec("T3-S17", 3, "S17", SEKCJA_21_SCENARIOS["S17"], test_t3_s17_mobile_375_responsive),
    TestSpec("T3-S18", 3, "S18", SEKCJA_21_SCENARIOS["S18"], test_t3_s18_tablet_768_responsive),
    TestSpec("T3-S19", 3, "S19", SEKCJA_21_SCENARIOS["S19"], test_t3_s19_desktop_1440_responsive),
    TestSpec("T3-S20", 3, "S20", SEKCJA_21_SCENARIOS["S20"], test_t3_s20_googlebot_all_34_regional_urls),
    TestSpec("T3-S21", 3, "S21", SEKCJA_21_SCENARIOS["S21"], test_t3_s21_purchase_project_different_template_locale),
    TestSpec("T3-S22", 3, "S22", SEKCJA_21_SCENARIOS["S22"], test_t3_s22_transactional_metadata_and_email_locale),
]


def get_specs() -> List[TestSpec]:
    return list(TIER3_SPECS)
