"""
Tier 4 Real-World E2E Journeys + Exhaustive 34x33 Matrix + 34 Storefront Audits
for ENTIU GLOBAL 4.2.

Part A (T4-J01 .. T4-J06): >= 6 Real-World End-to-End Journeys matching TEST_INFRA.md.
Part B (T4-M01, T4-M02): Exhaustive 34 languages x 33 currencies (1,122 cells) +
  /api/currencies parity, and full 34 static localized storefront DOM/link audits.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import uuid
from typing import Any, Dict, List, Optional, Tuple

import requests
from playwright.sync_api import Error as PlaywrightError, Page

from .constants import (
    CANONICAL_34_LOCALES,
    CANONICAL_34_PREFIXES,
    CURRENCIES_33,
    DISPLAY_ZERO_DEC_CURRENCIES,
    MAX_FX_DRIFT_PCT,
    RTL_LOCALES,
    STRIPE_ZERO_DEC_CURRENCIES,
    js_round,
)
from .harness import TestContext, TestSpec, check_horizontal_overflow

ResultTuple = Tuple[str, str, Dict[str, Any]]


def _safe_goto(page: Page, url: str) -> Tuple[Optional[int], Optional[str]]:
    try:
        resp = page.goto(url, wait_until="domcontentloaded")
        return (resp.status if resp else None, None)
    except PlaywrightError as exc:
        return (None, str(exc))


def _wait_for_global_engine(page: Page, timeout_ms: int = 3000) -> bool:
    try:
        page.wait_for_function(
            "() => Boolean(window.EntiuGlobal && window.EntiuGlobalMatrix && window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady())",
            timeout=timeout_ms,
        )
        return True
    except PlaywrightError:
        return False


def _wait_visible(page: Page, selector: str, timeout_ms: int = 3000) -> bool:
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


def _rewrite_origin(url: str, target_base_url: str) -> str:
    pt = urllib.parse.urlsplit(target_base_url)
    ps = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((pt.scheme, pt.netloc, ps.path, ps.query, ps.fragment))


# ===========================================================================
# Part A: 6 Real-World End-to-End Journeys (T4-J01 .. T4-J06)
# ===========================================================================


def test_t4_j01_warsaw_founder_turnkey_pln_welcome10(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="PL",
        navigator_languages=["pl-PL", "pl"],
    ) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})
        if not _wait_visible(page, "#entiuGeoBanner #erGeoGoBtn"):
            return ("FAIL", "Geo banner / #erGeoGoBtn did not appear for PL first entry", {})

        try:
            with page.expect_navigation(timeout=4000):
                page.locator("#erGeoGoBtn").click()
        except PlaywrightError:
            page.wait_for_timeout(350)

        if "/pl/" not in urllib.parse.urlsplit(page.url).path:
            return ("FAIL", f"Banner did not navigate to /pl/ (url={page.url})", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "/pl/ does not load window.EntiuGlobal (pre-M4 localized tree gap)", {})

        # Navigate to localized catalogue inside /pl/
        cat_link = page.locator("header nav a[data-t='nav_marketplace']").first
        if cat_link.count() == 0:
            return ("FAIL", "/pl/ missing header nav_marketplace link", {})
        cat_href = cat_link.get_attribute("href") or ""
        if "?lang=" in cat_href or cat_href.startswith("../"):
            return ("FAIL", f"/pl/ nav_marketplace points outside /pl/: {cat_href!r}", {})
        try:
            with page.expect_navigation(timeout=4000):
                cat_link.click()
        except PlaywrightError:
            page.wait_for_timeout(350)
        if "/pl/" not in urllib.parse.urlsplit(page.url).path:
            return ("FAIL", f"Catalogue navigation escaped /pl/: {page.url}", {})

        # Open localized ENTIU-AGENCY-001 product page
        prod_loc = page.locator("a[href*='ENTIU-AGENCY-001']").first
        if prod_loc.count() == 0:
            return ("FAIL", "Localized /pl/ catalogue missing ENTIU-AGENCY-001 link", {})
        prod_href = prod_loc.get_attribute("href") or ""
        if "?lang=" in prod_href or prod_href.startswith("../products/"):
            return ("FAIL", f"/pl/ product link not localized: {prod_href!r}", {})
        try:
            with page.expect_navigation(timeout=4000):
                prod_loc.click()
        except PlaywrightError:
            page.wait_for_timeout(350)
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "Localized ENTIU-AGENCY-001 missing EntiuGlobal", {})

        # Choose Polish template pack, add turnkey, apply WELCOME10
        page.evaluate(
            """() => {
              window.EntiuGlobal.setTemplateLocale('pl');
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-AGENCY-001', 'turnkey', false, { templateLocale: 'pl' });
              window.EntiuCart.open();
            }"""
        )
        if not _wait_visible(page, "#orderDrawer #cartPromoInput"):
            return ("FAIL", "#orderDrawer #cartPromoInput not visible", {})
        page.locator("#cartPromoInput").fill("WELCOME10")
        page.locator("#cartPromoBtn").click()
        page.wait_for_function(
            "() => (document.getElementById('drawerPriceLabel')?.innerText || '').includes('289')",
            timeout=2500,
        )
        price_txt = page.locator("#drawerPriceLabel").inner_text()
        if "289" not in price_txt:
            return ("FAIL", f"Expected 289 zł with WELCOME10 in cart drawer, got {price_txt!r}", {})

        # Verify template subpage studio.html?tpl_lang=pl translated
        st_sub, err_sub = _safe_goto(page, f"{ctx.base_url}/templates/v4/ENTIU-AGENCY-001/studio.html?tpl_lang=pl")
        if err_sub or st_sub != 200:
            return ("FAIL", f"ENTIU-AGENCY-001/studio.html?tpl_lang=pl failed: status={st_sub}", {})
        page.wait_for_function(
            "() => { const h1 = document.querySelector('h1')?.innerText || ''; return h1.trim().length > 0 && !h1.includes('Independent by Design'); }",
            timeout=3000,
        )
        sub_h1 = page.evaluate("() => document.querySelector('h1')?.innerText || ''")
        if "Independent by Design" in sub_h1 or not sub_h1.strip():
            return ("FAIL", f"ENTIU-AGENCY-001/studio.html?tpl_lang=pl not translated: h1={sub_h1!r}", {})
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            return ("FAIL", f"Runtime errors in T4-J01: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}", {})

    if not ctx.is_live_api:
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AGENCY-001", "tier": "turnkey", "qty": 1, "templateLocale": "pl"}],
                "email": f"e2e-j01-{uuid.uuid4().hex[:8]}@example.test",
                "currency": "PLN",
                "locale": "pl",
                "templateLocale": "pl",
                "country": "PL",
                "couponCode": "WELCOME10",
            },
            headers={"CF-IPCountry": "PL", "X-Mock-CF-Country": "PL"},
            timeout=10,
        )
        if r.status_code != 200:
            return ("FAIL", f"POST /api/checkout returned {r.status_code}: {r.text[:200]}", {})
        d = r.json()
        if d.get("totalMinor") != 28900 or d.get("currency") != "PLN" or (d.get("items") or [{}])[0].get("project_locale") != "pl":
            return ("FAIL", f"Journey 1 checkout mismatch: {d}", {})
    return ("PASS", "Journey 1 (Warsaw founder PL + PLN + WELCOME10 + Polish template) verified", {})


def test_t4_j02_polish_expat_in_berlin_eur_login_stripe_return(ctx: TestContext) -> ResultTuple:
    email = f"e2e-j02-{uuid.uuid4().hex[:8]}@example.test"
    password = "ExpatPassword!2026"
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="DE",
        navigator_languages=["de-DE", "de"],
    ) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/de/")
        if err or st != 200:
            return ("FAIL", f"GET /de/ failed: status={st}, err={err}", {})
        if urllib.parse.urlsplit(page.url).path != "/de/":
            return ("FAIL", f"Direct /de/ visit redirected to {page.url}", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "/de/ does not load window.EntiuGlobal (pre-M4 localized tree gap)", {})

        page.locator("#entiuFlagBtn").click()
        if not _wait_visible(page, "#erLocaleSelect"):
            return ("FAIL", "#erLocaleSelect not visible in modal on /de/", {})
        try:
            with page.expect_navigation(timeout=4000):
                page.locator("#erLocaleSelect").select_option("pl")
        except PlaywrightError:
            page.wait_for_timeout(350)

        if "/pl/" not in urllib.parse.urlsplit(page.url).path:
            return ("FAIL", f"Switching #erLocaleSelect='pl' on /de/ did not navigate to /pl/ (url={page.url})", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "/pl/ missing EntiuGlobal after switch", {})

        st_pl = page.evaluate("() => window.EntiuGlobal.getState()")
        if st_pl.get("locale") != "pl" or st_pl.get("currency") != "EUR":
            return ("FAIL", f"Expat switch to /pl/ lost EUR currency: {st_pl}", {})

        # Navigate to localized portal from /pl/
        portal_a = page.locator("a[data-t='nav_portal'], header a[href*='portal'], header a[href*='konto']").first
        if portal_a.count() == 0:
            return ("FAIL", "/pl/ missing portal link", {})
        portal_href = portal_a.get_attribute("href") or ""
        if "?lang=" in portal_href or portal_href.startswith("../"):
            return ("FAIL", f"/pl/ portal link unlocalized: {portal_href!r}", {})
        try:
            with page.expect_navigation(timeout=4000):
                portal_a.click()
        except PlaywrightError:
            page.wait_for_timeout(350)

        if not ctx.is_live_api:
            if not _wait_visible(page, "#authTabRegister", timeout_ms=3000):
                return ("FAIL", "Localized portal missing #authTabRegister", {})
            page.locator("#authTabRegister").click()
            page.locator("#regName").fill("Marek Nowak")
            page.locator("#regEmail").fill(email)
            page.locator("#regPassword").fill(password)
            page.locator("#registerForm button[type='submit']").click()
            if not _wait_visible(page, "#portalAppView", timeout_ms=4500):
                return ("FAIL", "Portal registration failed on localized portal", {})

            ret_urls = page.evaluate("() => window.EntiuGlobal.getCheckoutReturnUrls('pl')")
            r = requests.post(
                f"{ctx.api_url}/api/checkout",
                json={
                    "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1, "templateLocale": "pl"}],
                    "email": email,
                    "currency": "EUR",
                    "locale": "pl",
                    "templateLocale": "pl",
                    "country": "DE",
                    "returnPaths": ret_urls,
                },
                headers={"CF-IPCountry": "DE", "X-Mock-CF-Country": "DE"},
                timeout=10,
            )
            if r.status_code != 200:
                return ("FAIL", f"Expat checkout returned {r.status_code}", {})
            local_succ = _rewrite_origin(r.json().get("successUrl") or ret_urls["successUrl"], ctx.base_url)
            st_ret, err_ret = _safe_goto(page, local_succ)
            if err_ret or st_ret != 200 or not _wait_for_global_engine(page, timeout_ms=2500):
                return ("FAIL", f"Stripe return {local_succ} failed: status={st_ret}", {})
            after = page.evaluate("() => window.EntiuGlobal.getState()")
            if after.get("locale") != "pl" or after.get("currency") != "EUR" or after.get("country") != "DE":
                return ("FAIL", f"Stripe return lost DE/pl/EUR: {after}", {})
    return ("PASS", "Journey 2 (Polish expat in Berlin -> /pl/ + EUR + portal + Stripe return) verified", {})


def test_t4_j03_us_agency_usd_buying_french_restaurant_zip_demo(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        mock_cf_country="US",
        navigator_languages=["en-US", "en"],
    ) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/en-us/")
        if err or st != 200:
            return ("FAIL", f"GET /en-us/ failed: status={st}, err={err}", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "/en-us/ does not load window.EntiuGlobal (pre-M4 localized tree gap)", {})

        page.locator("#entiuFlagBtn").click()
        if not _wait_visible(page, "#erTemplateLocaleSelect"):
            return ("FAIL", "#erTemplateLocaleSelect missing in modal on /en-us/", {})
        page.locator("#erTemplateLocaleSelect").select_option("fr")
        page.keyboard.press("Escape")

        # Navigate to localized ENTIU-GASTRO-002 product page
        prod_a = page.locator("a[href*='ENTIU-GASTRO-002']").first
        if prod_a.count() == 0:
            cat_a = page.locator("header nav a[data-t='nav_marketplace']").first
            if cat_a.count():
                try:
                    with page.expect_navigation(timeout=4000):
                        cat_a.click()
                except PlaywrightError:
                    page.wait_for_timeout(300)
                prod_a = page.locator("a[href*='ENTIU-GASTRO-002']").first
        if prod_a.count() == 0:
            return ("FAIL", "Localized /en-us/ tree missing ENTIU-GASTRO-002 product link", {})
        try:
            with page.expect_navigation(timeout=4000):
                prod_a.click()
        except PlaywrightError:
            page.wait_for_timeout(300)

        if "/en-us/" not in urllib.parse.urlsplit(page.url).path:
            return ("FAIL", f"Product link escaped /en-us/ tree: {page.url}", {})
        if not _wait_for_global_engine(page, timeout_ms=2500):
            return ("FAIL", "Localized ENTIU-GASTRO-002 page missing EntiuGlobal", {})

        demo_href = page.locator("#openDemoBtn").get_attribute("href") or ""
        if "tpl_lang=fr" not in demo_href:
            return ("FAIL", f"#openDemoBtn missing tpl_lang=fr: {demo_href!r}", {})

        page.evaluate(
            """() => {
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-GASTRO-002', 'zip', false, { templateLocale: 'fr' });
              window.EntiuCart.open();
            }"""
        )
        if not _wait_visible(page, "#cartTplLangSelect"):
            return ("FAIL", "#cartTplLangSelect missing in cart drawer", {})
        if page.locator("#cartTplLangSelect").input_value() != "fr":
            return ("FAIL", f"Cart #cartTplLangSelect={page.locator('#cartTplLangSelect').input_value()!r}, expected 'fr'", {})

        # Verify Live Demo index & foraging subpage render French
        for tpl_page, en_marker in (("index.html", "Krog Solvik"), ("foraging.html", "Larder & Local Growers")):
            st_t, err_t = _safe_goto(page, f"{ctx.base_url}/templates/v4/ENTIU-GASTRO-002/{tpl_page}?tpl_lang=fr")
            if err_t or st_t != 200:
                return ("FAIL", f"ENTIU-GASTRO-002/{tpl_page}?tpl_lang=fr HTTP {st_t}", {})
            page.wait_for_function(
                """([pg, marker]) => {
                  const langOk = (document.documentElement.lang || '').toLowerCase().startsWith('fr');
                  if (!langOk) return false;
                  if (pg === 'foraging.html' && document.title.includes(marker)) return false;
                  return true;
                }""",
                arg=[tpl_page, en_marker],
                timeout=3000,
            )
            info_t = page.evaluate("() => ({ lang: document.documentElement.lang, title: document.title, h1: document.querySelector('h1')?.innerText || '' })")
            if not info_t["lang"].lower().startswith("fr"):
                return ("FAIL", f"{tpl_page}?tpl_lang=fr html[lang]={info_t['lang']!r}", {})
            if tpl_page == "foraging.html" and en_marker in info_t["title"]:
                return ("FAIL", f"foraging.html?tpl_lang=fr title still English: {info_t['title']!r}", {})
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            return ("FAIL", f"Runtime errors in T4-J03: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}", {})

    if not ctx.is_live_api:
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-GASTRO-002", "tier": "zip", "qty": 1, "templateLocale": "fr"}],
                "email": f"e2e-j03-{uuid.uuid4().hex[:8]}@example.test",
                "currency": "USD",
                "locale": "en-us",
                "templateLocale": "fr",
                "country": "US",
            },
            headers={"CF-IPCountry": "US", "X-Mock-CF-Country": "US"},
            timeout=10,
        )
        if r.status_code != 200:
            return ("FAIL", f"Checkout returned {r.status_code}", {})
        d = r.json()
        if d.get("totalMinor") != 1900 or d.get("currency") != "USD" or d.get("buyerLocale") != "en-us" or (d.get("items") or [{}])[0].get("project_locale") != "fr":
            return ("FAIL", f"Journey 3 checkout mismatch: {d}", {})
    return ("PASS", "Journey 3 (US agency USD + FR restaurant ZIP + Live Demo) verified", {})


def test_t4_j04_swiss_buyer_de_fr_it_chf_fx_and_cart(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="CH") as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})

        ch_info = page.evaluate(
            """async () => {
              await window.EntiuGlobal.setCountry('CH', { applySuggestions: true });
              window.EntiuGlobal.setCurrency('CHF');
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
              return {
                state: window.EntiuGlobal.getState(),
                methods: window.EntiuGlobal.getPaymentMethods('CH', 'CHF'),
                tax: window.EntiuGlobal.getTaxHint('CH'),
                addr: window.EntiuGlobal.getAddressFormat('CH'),
                p15: window.EntiuGlobal.formatPrice(15, 'CHF', 'de'),
                p60: window.EntiuGlobal.formatPrice(60, 'CHF', 'de'),
                conv15: window.EntiuGlobalMatrix.convertFromGbp(15, 'CHF', 'de'),
              };
            }"""
        )
        if ch_info["state"].get("country") != "CH" or ch_info["state"].get("currency") != "CHF":
            return ("FAIL", f"CH/CHF state mismatch: {ch_info['state']}", {})
        if not ch_info["methods"] or not ch_info["tax"] or not (ch_info["addr"] or {}).get("postalExample"):
            return ("FAIL", f"Missing CH payment/tax/address metadata: {ch_info}", {})

        # Verify <= 3% FX drift against CHF reference rate
        expected_15 = js_round(15 * float(CURRENCIES_33["CHF"]["rate"]))
        got_15 = int(round(float((ch_info["conv15"] or {}).get("amount", 0))))
        drift_pct = abs(got_15 - expected_15) / max(1, expected_15) * 100.0
        if drift_pct > MAX_FX_DRIFT_PCT:
            return ("FAIL", f"CHF FX drift {drift_pct:.2f}% > {MAX_FX_DRIFT_PCT}% (got={got_15}, exp={expected_15})", {})

        # Switch DE -> FR -> IT preserving CH, CHF, and cart, and verifying templateLocale sync
        dates: Dict[str, str] = {}
        for loc in ("de", "fr", "it"):
            res_loc = page.evaluate(
                """async (l) => {
                  await window.EntiuGlobal.setLocale(l, { navigate: false });
                  return {
                    state: window.EntiuGlobal.getState(),
                    bag: document.getElementById('bagCount')?.textContent?.trim() || '',
                    date: window.EntiuGlobal.formatDate(new Date('2026-06-15T12:00:00Z'), l, 'CH'),
                  };
                }""",
                loc,
            )
            st_loc = res_loc["state"]
            if (
                st_loc.get("country") != "CH"
                or st_loc.get("currency") != "CHF"
                or st_loc.get("locale") != loc
                or st_loc.get("templateLocale") != loc
                or res_loc["bag"] != "1"
            ):
                return ("FAIL", f"Switching Swiss locale to {loc} broke CH/CHF/templateLocale/cart: {res_loc}", {})
            if not res_loc["date"]:
                return ("FAIL", f"Empty formatDate for {loc}/CH", {})
            dates[loc] = res_loc["date"]

        # Verify ?country=CH overrides default currency on localized path when !explicitCurrency
        _safe_goto(page, f"{ctx.base_url}/pl/")
        _wait_for_global_engine(page, timeout_ms=2500)
        page.evaluate("() => localStorage.removeItem('entiu_global_prefs_v4')")
        _safe_goto(page, f"{ctx.base_url}/pl/?country=CH")
        _wait_for_global_engine(page, timeout_ms=2500)
        ch_q = page.evaluate("() => window.EntiuGlobal.getState()")
        if ch_q.get("country") != "CH" or ch_q.get("currency") != "CHF":
            return ("FAIL", f"/pl/?country=CH did not apply CH/CHF: {ch_q}", {})
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            return ("FAIL", f"Runtime errors in T4-J04: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}", {})

    return ("PASS", f"Journey 4 (Swiss CH+CHF across de/fr/it, FX drift {drift_pct:.2f}%, cart=1) verified", {"dates": dates})


def test_t4_j05_rtl_ar_he_mobile_375_selector_and_cart(ctx: TestContext) -> ResultTuple:
    issues: List[str] = []
    with ctx.browser.new_context(
        ctx.base_url,
        ctx.api_url,
        viewport={"width": 375, "height": 812},
        mock_cf_country="AE",
    ) as bctx:
        page = bctx.new_page()
        for loc in ("ar", "he"):
            st, err = _safe_goto(page, f"{ctx.base_url}/{loc}/")
            if err or st != 200:
                issues.append(f"/{loc}/: HTTP {st} err={err}")
                continue
            if not _wait_for_global_engine(page, timeout_ms=2500):
                issues.append(f"/{loc}/: EntiuGlobal missing (pre-M4 localized tree gap)")
                continue

            rtl_info = page.evaluate(
                """() => {
                  const btn = document.getElementById('entiuFlagBtn');
                  const drawer = document.getElementById('mobileNavDrawer');
                  const rect = btn ? btn.getBoundingClientRect() : null;
                  return {
                    dir: document.documentElement.dir,
                    hasRtlCss: Boolean(document.getElementById('entiu-rtl-css') || document.querySelector('link[href*="rtl.css"]')),
                    flagVisible: Boolean(rect && rect.width > 0 && rect.height > 0 && !(drawer && drawer.contains(btn))),
                  };
                }"""
            )
            if rtl_info["dir"] != "rtl" or not rtl_info["hasRtlCss"] or not rtl_info["flagVisible"]:
                issues.append(f"/{loc}/: RTL/flag check failed {rtl_info}")
                continue

            page.locator("#entiuFlagBtn").click()
            if not _wait_visible(page, "#entiuRegionModal.open #erCountrySearch"):
                issues.append(f"/{loc}/: region modal did not open")
                continue
            modal_dir = page.evaluate("() => document.querySelector('#entiuRegionModal .er-modal')?.getAttribute('dir') || ''")
            if modal_dir != "rtl":
                issues.append(f"/{loc}/: modal dir={modal_dir!r}, expected 'rtl'")
            ov_mod, sw_mod, iw_mod = check_horizontal_overflow(page, 375, 812)
            if ov_mod > 0:
                issues.append(f"/{loc}/: region modal 375px overflow +{ov_mod}px ({sw_mod}>{iw_mod})")
            page.locator("#erCountrySearch").fill("Switz")
            page.wait_for_function(
                "() => document.querySelectorAll('#erCountryGrid .er-card[data-country=\"CH\"]').length > 0",
                timeout=2000,
            )
            if page.locator("#erCountryGrid .er-card[data-country='CH']").count() == 0:
                issues.append(f"/{loc}/: modal search 'Switz' did not match CH")
            page.keyboard.press("Escape")

            # Add item & open RTL cart drawer
            page.evaluate(
                """() => {
                  window.EntiuCart.clear();
                  window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                  window.EntiuCart.open();
                }"""
            )
            if not _wait_visible(page, "#orderDrawer"):
                issues.append(f"/{loc}/: #orderDrawer did not open")
                continue
            drawer_txt = page.locator("#orderDrawer").inner_text()
            if "Proceed to Checkout" in drawer_txt or re.search(r"\[[a-z0-9_]+\]", drawer_txt):
                issues.append(f"/{loc}/: English leak or [key] in RTL cart drawer")
            ov, sw, iw = check_horizontal_overflow(page, 375, 812)
            if ov > 0:
                issues.append(f"/{loc}/: 375px overflow +{ov}px ({sw}>{iw})")
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            issues.append(f"runtime errors: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}")

    if issues:
        return ("FAIL", f"Journey 5 RTL mobile failures: {issues}", {"issues": issues})
    return ("PASS", "Journey 5 (ar/he RTL mobile 375px flag, modal search, RTL cart drawer, 0px overflow) verified", {})


def test_t4_j06_sanctioned_and_non_stripe_fallback_journey(ctx: TestContext) -> ResultTuple:
    # Part 1: Sanctioned RU geo + banner + modal + checkout 403 even with body.country="DE"
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="RU") as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed under RU mock: status={st}, err={err}", {})
        if not _wait_visible(page, "#entiuGeoBanner"):
            return ("FAIL", "Sanctioned RU geo banner did not appear", {})
        if page.locator("#erGeoGoBtn").count() > 0:
            return ("FAIL", "Sanctioned RU geo banner erroneously rendered #erGeoGoBtn", {})

        _dismiss_geo_banner_ui(page)
        page.locator("#entiuFlagBtn").click()
        if not _wait_visible(page, "#entiuRegionModal.open"):
            return ("FAIL", "Region modal did not open", {})
        ru_blocked = page.locator("#erCountryGrid .er-card.blocked[data-country='RU']").count()
        ir_blocked = page.locator("#erCountryGrid .er-card.blocked[data-country='IR']").count()
        if ru_blocked == 0 or ir_blocked == 0:
            return ("FAIL", f"Sanctioned RU/IR cards missing .blocked class (ru={ru_blocked}, ir={ir_blocked})", {})
        page.keyboard.press("Escape")

        # Part 2: Non-Stripe currency ARS -> fallback notice in cart drawer
        ars_info = page.evaluate(
            """async () => {
              await window.EntiuGlobal.setCountry('AR', { applySuggestions: false });
              window.EntiuGlobal.setCurrency('ARS');
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
              window.EntiuCart.open();
              return {
                stripeInfo: window.EntiuGlobal.getStripeCurrencyInfo('ARS', 'AR'),
                notice: document.getElementById('cartCurrencyNotice')?.innerText || '',
              };
            }"""
        )
        s_info = ars_info["stripeInfo"] or {}
        if s_info.get("supported") is not False or s_info.get("settlementCurrency") != "USD" or not ars_info["notice"]:
            return ("FAIL", f"ARS fallback metadata/UI notice invalid: {ars_info}", {})
        if bctx.console_errors or bctx.page_errors or bctx.local_http_errors:
            return ("FAIL", f"Runtime errors in T4-J06: console={bctx.console_errors}, page={bctx.page_errors}, http={bctx.local_http_errors}", {})

    if not ctx.is_live_api:
        # Checkout with RU edge header + DE body override MUST return 403 SANCTIONED_JURISDICTION
        r_sanc = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"e2e-j06-ru-{uuid.uuid4().hex[:6]}@example.test",
                "currency": "EUR",
                "locale": "de",
                "country": "DE",
            },
            headers={"CF-IPCountry": "RU", "X-Mock-CF-Country": "RU"},
            timeout=10,
        )
        if r_sanc.status_code != 403 or r_sanc.json().get("code") != "SANCTIONED_JURISDICTION":
            return ("FAIL", f"RU edge header + DE body override was not blocked 403: {r_sanc.status_code} {r_sanc.text}", {})

        # ARS checkout: 422 without allowCurrencyFallback, 200 with allowCurrencyFallback=true
        r_422 = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"e2e-j06-ars1-{uuid.uuid4().hex[:6]}@example.test",
                "currency": "ARS",
                "locale": "es",
                "country": "AR",
            },
            headers={"CF-IPCountry": "AR", "X-Mock-CF-Country": "AR"},
            timeout=10,
        )
        if r_422.status_code != 422:
            return ("FAIL", f"ARS checkout without allowCurrencyFallback returned {r_422.status_code}, expected 422", {})

        r_200 = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={
                "items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}],
                "email": f"e2e-j06-ars2-{uuid.uuid4().hex[:6]}@example.test",
                "currency": "ARS",
                "locale": "es",
                "country": "AR",
                "allowCurrencyFallback": True,
                "fallbackCurrency": "USD",
            },
            headers={"CF-IPCountry": "AR", "X-Mock-CF-Country": "AR"},
            timeout=10,
        )
        j200 = r_200.json() if r_200.status_code == 200 else {}
        if (
            r_200.status_code != 200
            or not j200.get("currencyFallbackApplied")
            or j200.get("displayCurrency") != "ARS"
            or j200.get("settlementCurrency") != "USD"
        ):
            return ("FAIL", f"ARS checkout with allowCurrencyFallback=true failed: {r_200.status_code} {r_200.text[:200]}", {})

    return ("PASS", "Journey 6 (RU/IR sanctions + edge header override block + ARS fallback 422/200) verified", {})


# ===========================================================================
# Part B: Exhaustive 34x33 Matrix (1,122 cells) & 34 Storefront Audits
# ===========================================================================


def test_t4_m01_34x33_currency_locale_matrix(ctx: TestContext) -> ResultTuple:
    # 1. Verify /api/currencies parity (handling both dict and list response shapes)
    r_ccy = requests.get(f"{ctx.api_url}/api/currencies", timeout=10)
    if r_ccy.status_code != 200:
        return ("FAIL", f"GET /api/currencies returned HTTP {r_ccy.status_code}", {})
    api_raw = r_ccy.json().get("currencies")
    api_map: Dict[str, Dict[str, Any]] = {}
    if isinstance(api_raw, dict):
        api_map = {str(k).upper(): v for k, v in api_raw.items() if isinstance(v, dict)}
    elif isinstance(api_raw, list):
        for entry in api_raw:
            if isinstance(entry, dict) and entry.get("code"):
                api_map[str(entry["code"]).upper()] = entry
    else:
        return ("FAIL", f"Unexpected /api/currencies shape: {type(api_raw).__name__}", {})

    missing_api_ccy = [c for c in CURRENCIES_33 if c not in api_map]
    if missing_api_ccy:
        return ("FAIL", f"/api/currencies missing currencies: {missing_api_ccy}", {})

    api_mismatches: List[str] = []
    for code, ref in CURRENCIES_33.items():
        ent = api_map[code]
        api_rate = float(ent.get("rate") or 0)
        ref_rate = float(ref["rate"])
        drift = abs(api_rate - ref_rate) / ref_rate * 100.0
        if drift > MAX_FX_DRIFT_PCT:
            api_mismatches.append(f"{code}: rate={api_rate} vs {ref_rate} ({drift:.2f}%)")
        mult = ent.get("minorUnitMultiplier")
        exp_mult = 1 if code in STRIPE_ZERO_DEC_CURRENCIES else 100
        if mult is not None and int(mult) != exp_mult:
            api_mismatches.append(f"{code}: minorUnitMultiplier={mult}!={exp_mult}")
    if api_mismatches:
        return ("FAIL", f"/api/currencies parity mismatches: {api_mismatches[:10]}", {"mismatches": api_mismatches})

    # 2. Exhaustive 34 x 33 = 1,122 matrix inside single Playwright page.evaluate
    locales_list = list(CANONICAL_34_PREFIXES)
    currencies_list = list(CURRENCIES_33.keys())
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed for 34x33 matrix: status={st}, err={err}", {})

        matrix_out = page.evaluate(
            """([locales, currencies]) => {
              const failures = [];
              let cells = 0;
              const sample = {};
              for (const loc of locales) {
                for (const ccy of currencies) {
                  cells++;
                  const p15 = window.EntiuGlobal.formatPrice(15, ccy, loc);
                  const p60 = window.EntiuGlobal.formatPrice(60, ccy, loc);
                  const conv15 = window.EntiuGlobalMatrix.convertFromGbp(15, ccy, loc);
                  const sInfo = window.EntiuGlobal.getStripeCurrencyInfo(ccy, 'GB');
                  const badStr = (s) => !s || /NaN|Infinity|undefined|e\\+/i.test(String(s));
                  if (badStr(p15) || badStr(p60)) {
                    failures.push(`${loc}x${ccy}: bad format (${p15}, ${p60})`);
                  }
                  if (!conv15 || !Number.isFinite(Number(conv15.amount)) || Number(conv15.amount) <= 0) {
                    failures.push(`${loc}x${ccy}: invalid convertFromGbp`);
                  }
                  if (!sInfo || typeof sInfo.supported !== 'boolean') {
                    failures.push(`${loc}x${ccy}: invalid getStripeCurrencyInfo`);
                  }
                  if (loc === 'pl' && ccy === 'PLN') {
                    sample.pl_pln_15 = Number(conv15.amount);
                    sample.pl_pln_60 = Number(window.EntiuGlobalMatrix.convertFromGbp(60, 'PLN', 'pl').amount);
                  }
                  if (loc === 'en-gb') {
                    sample[ccy] = {
                      amt15: Number(conv15.amount),
                      zeroDecimal: Boolean(conv15.zeroDecimal),
                      p15,
                    };
                  }
                }
              }
              return { cells, failures: failures.slice(0, 25), failureCount: failures.length, sample };
            }""",
            [locales_list, currencies_list],
        )

    if matrix_out["cells"] != 1122:
        return ("FAIL", f"Expected 1,122 matrix cells, evaluated {matrix_out['cells']}", {})
    if matrix_out["failureCount"] > 0:
        return ("FAIL", f"34x33 matrix failures ({matrix_out['failureCount']}): {matrix_out['failures'][:8]}", matrix_out)

    sample = matrix_out["sample"]
    if sample.get("pl_pln_15") != 80 or sample.get("pl_pln_60") != 321:
        return ("FAIL", f"GBP->PLN parity mismatch: 15->{sample.get('pl_pln_15')}, 60->{sample.get('pl_pln_60')}", {})

    zero_dec_bad = [c for c in DISPLAY_ZERO_DEC_CURRENCIES if not (sample.get(c) or {}).get("zeroDecimal")]
    if zero_dec_bad:
        return ("FAIL", f"Display zeroDecimal=false for {zero_dec_bad}", {})

    drift_bad: List[str] = []
    for c, ref in CURRENCIES_33.items():
        exp15 = js_round(15 * float(ref["rate"]))
        got15 = float((sample.get(c) or {}).get("amt15") or 0)
        drift = abs(got15 - exp15) / max(1, exp15) * 100.0
        if drift > MAX_FX_DRIFT_PCT:
            drift_bad.append(f"{c}:{got15}!={exp15}({drift:.2f}%)")
    if drift_bad:
        return ("FAIL", f"34x33 matrix FX drift > {MAX_FX_DRIFT_PCT}%: {drift_bad}", {})

    return (
        "PASS",
        f"Exhaustive 34 languages x 33 currencies ({matrix_out['cells']} cells) & /api/currencies parity passed",
        {"cells": matrix_out["cells"], "apiCurrencies": len(api_map)},
    )


def test_t4_m02_34_static_storefront_audits(ctx: TestContext) -> ResultTuple:
    failures: List[str] = []
    audited = 0
    sess = requests.Session()
    verified_catalogue_subpaths = 0

    with ctx.browser.new_context(ctx.base_url, ctx.api_url, mock_cf_country="GB") as bctx:
        page = bctx.new_page()
        for code in CANONICAL_34_PREFIXES:
            meta = CANONICAL_34_LOCALES[code]
            exp_lang_prefix = meta["bcp47"].split("-")[0].lower()
            exp_dir = "rtl" if code in RTL_LOCALES else "ltr"
            url = f"{ctx.base_url}/{code}/"

            err_before_c = len(bctx.console_errors)
            err_before_p = len(bctx.page_errors)
            err_before_h = len(bctx.local_http_errors)

            st, err = _safe_goto(page, url)
            if err or st != 200:
                failures.append(f"/{code}/: HTTP {st} err={err}")
                continue

            audited += 1
            try:
                page.wait_for_function(
                    "() => Boolean(window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady())",
                    timeout=1500,
                )
            except PlaywrightError:
                pass

            audit = page.evaluate(
                """() => {
                  const html = document.documentElement;
                  const flagBtn = document.getElementById('entiuFlagBtn');
                  const flagRect = flagBtn ? flagBtn.getBoundingClientRect() : null;
                  const missing = Array.isArray(window.__ENTIU_MISSING_KEYS__) ? window.__ENTIU_MISSING_KEYS__ : [];
                  const brackets = Array.from(document.querySelectorAll('[data-t]'))
                    .filter(el => /^\\[[a-z0-9_]+\\]$/i.test((el.textContent || '').trim())).length;
                  const badLinks = Array.from(document.querySelectorAll('header a[href], footer a[href], main a[href]'))
                    .map(a => a.getAttribute('href') || '')
                    .filter(h => h.includes('?lang=') || /\\.\\.\\/(?:marketplace|portal|about|help|catalogue)\\.html/i.test(h));
                  const navMkt = document.querySelector("header nav a[data-t='nav_marketplace'], a[data-t='nav_marketplace']");
                  return {
                    lang: (html.lang || '').toLowerCase(),
                    dir: (html.dir || 'ltr').toLowerCase(),
                    hasGlobal: Boolean(window.EntiuGlobal),
                    flagVisible: Boolean(flagRect && flagRect.width > 0 && flagRect.height > 0),
                    missingCount: missing.length,
                    brackets,
                    badLinks: badLinks.slice(0, 5),
                    navMktHref: navMkt ? (navMkt.getAttribute('href') || '') : '',
                  };
                }"""
            )

            reasons: List[str] = []
            if not audit["lang"].startswith(exp_lang_prefix):
                reasons.append(f"lang={audit['lang']!r}!={exp_lang_prefix!r}")
            if audit["dir"] != exp_dir:
                reasons.append(f"dir={audit['dir']!r}!={exp_dir!r}")
            if not audit["hasGlobal"] or not audit["flagVisible"]:
                reasons.append(f"EntiuGlobal/flagBtn missing (global={audit['hasGlobal']}, flag={audit['flagVisible']})")
            if audit["missingCount"] > 0 or audit["brackets"] > 0:
                reasons.append(f"i18n gaps (missing={audit['missingCount']}, brackets={audit['brackets']})")
            if audit["badLinks"]:
                reasons.append(f"English-return links={audit['badLinks'][:2]}")
            if (
                len(bctx.console_errors) > err_before_c
                or len(bctx.page_errors) > err_before_p
                or len(bctx.local_http_errors) > err_before_h
            ):
                reasons.append("runtime console/page/HTTP error")

            mkt_href = audit["navMktHref"]
            if not mkt_href or "?lang=" in mkt_href or mkt_href.startswith("../"):
                reasons.append(f"unlocalized nav_marketplace={mkt_href!r}")
            else:
                target = urllib.parse.urljoin(url, mkt_href)
                target_path = urllib.parse.urlsplit(target).path
                if f"/{code}/" not in target_path:
                    reasons.append(f"nav_marketplace escaped /{code}/ -> {target_path}")
                else:
                    try:
                        r_sub = sess.get(target, timeout=6)
                        if r_sub.status_code != 200:
                            reasons.append(f"nav_marketplace {target_path} HTTP {r_sub.status_code}")
                        else:
                            verified_catalogue_subpaths += 1
                    except requests.RequestException as exc:
                        reasons.append(f"nav_marketplace req err: {exc}")

            if reasons:
                failures.append(f"/{code}/: {'; '.join(reasons)}")

    if failures:
        return (
            "FAIL",
            f"34-storefront audit failed on {len(failures)}/{len(CANONICAL_34_PREFIXES)} locales: {failures[:8]}",
            {"audited": audited, "failed_count": len(failures), "failures": failures},
        )
    return (
        "PASS",
        f"All 34 canonical static storefronts & localized catalogue subpaths ({verified_catalogue_subpaths}/34) passed",
        {"audited": audited, "verified_catalogue_subpaths": verified_catalogue_subpaths},
    )


# ===========================================================================
# Registry (6 Journeys + 2 Exhaustive Matrix/Audit Suites = 8 tests)
# ===========================================================================

TIER4_SPECS: List[TestSpec] = [
    TestSpec("T4-J01", 4, "Journey", "Warsaw founder: PL + PLN + Turnkey + Polish template + WELCOME10", test_t4_j01_warsaw_founder_turnkey_pln_welcome10),
    TestSpec("T4-J02", 4, "Journey", "Polish expat in Berlin (/de/): switch to PL + EUR + login + Stripe return", test_t4_j02_polish_expat_in_berlin_eur_login_stripe_return),
    TestSpec("T4-J03", 4, "Journey", "US agency (/en-us/ USD): French restaurant ZIP + Live Demo", test_t4_j03_us_agency_usd_buying_french_restaurant_zip_demo),
    TestSpec("T4-J04", 4, "Journey", "Swiss buyer (CH + CHF): DE/FR/IT switch + <=3% FX + cart", test_t4_j04_swiss_buyer_de_fr_it_chf_fx_and_cart),
    TestSpec("T4-J05", 4, "Journey", "RTL ar/he mobile 375px: flag selector + 7-region search + RTL cart", test_t4_j05_rtl_ar_he_mobile_375_selector_and_cart),
    TestSpec("T4-J06", 4, "Journey", "Sanctioned RU/IR block + ARS Stripe fallback 422/200 journey", test_t4_j06_sanctioned_and_non_stripe_fallback_journey),
    TestSpec("T4-M01", 4, "Matrix", "Exhaustive 34 languages x 33 currencies (1,122 cells) + /api/currencies parity", test_t4_m01_34x33_currency_locale_matrix),
    TestSpec("T4-M02", 4, "Audit34", "All 34 static localized storefronts DOM, i18n, EntiuGlobal & subpath audit", test_t4_m02_34_static_storefront_audits),
]


def get_specs() -> List[TestSpec]:
    return list(TIER4_SPECS)
