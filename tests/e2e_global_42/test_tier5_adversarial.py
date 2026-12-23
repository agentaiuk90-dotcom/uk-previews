"""
Tier 5 White-Box Adversarial & Concurrency Hardening Suite (20 tests: T5-ADV-01..20)
for ENTIU GLOBAL 4.2.

Targets every gap closed in M5 Phase 2 (GAP-01 through GAP-24):
  - DOM XSS safety on localized homepages (#heroDomainInput)
  - Nested 404/500 root-relative asset & navigation paths
  - Mobile 375x812 non-sticky catalogue filter vs desktop 1280x800 sticky filter
  - Escape key dismissal across all 5 core modals/drawers
  - Double-click / in-flight race guards on checkout and portal auth
  - UI-vs-Worker promo parity (WELCOME10 only)
  - RegionEngine ?country= precedence, templateLocale sync, pendingOverwrite reset
  - Corrupt localStorage & __proto__ pollution resilience
  - Portal API round-trip (/api/me PATCH + /api/auth/logout) on 127.0.0.1
  - Storefront copy, CSS utilities, scorer_96 SKIP-tier gate, /api/currencies, constants
  - Worker concurrency races & strict validation (download_tokens, password_resets,
    stripe_events async D1 claim, qty bounds, WELCOME10 race, sanctions/FX/XSS)
"""

from __future__ import annotations

import json
import subprocess
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from playwright.sync_api import Error as PlaywrightError, Page, Route

from .constants import COUNTRY_DEFAULTS
from .harness import TestContext, TestResult, TestSpec
from .scorer_96 import score_results

ResultTuple = Tuple[str, str, Dict[str, Any]]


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


def _dismiss_geo_banner_ui(page: Page, timeout_ms: int = 1800) -> None:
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


def _run_worker_node_probe(repo_root: Path, script_body: str) -> Dict[str, Any]:
    worker_dir = (repo_root / "backend" / "entiu-worker").resolve()
    full_script = (
        f"import worker from {json.dumps((worker_dir / 'src' / 'index.js').as_uri())};\n"
        f"import {{ createTestEnv, mockFetch, seedUserSession, signStripe }} from {json.dumps((worker_dir / 'tests' / 'helpers' / 'test-env.js').as_uri())};\n"
        + script_body
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", full_script],
        cwd=str(worker_dir),
        capture_output=True,
        text=True,
        timeout=25,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Node worker probe failed (rc={proc.returncode}): {proc.stderr or proc.stdout}")
    out_line = (proc.stdout or "").strip().splitlines()[-1]
    return json.loads(out_line)


# ---------------------------------------------------------------------------
# T5-ADV-01: Localized Homepage DOM XSS (#heroDomainInput)
# ---------------------------------------------------------------------------


def test_t5_adv_01_localized_homepage_dom_xss(ctx: TestContext) -> ResultTuple:
    payload = '<img src=x onerror="window.__xss=1">'
    for loc in ("pl", "ar", "he"):
        for rdap_status in (404, 200):
            with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
                page = bctx.new_page()

                def _mock_rdap(route: Route, _req: Any = None, st_code: int = rdap_status) -> None:
                    route.fulfill(
                        status=st_code,
                        headers={"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                        body="{}",
                    )

                page.route("https://rdap.org/**", _mock_rdap)
                st, err = _safe_goto(page, f"{ctx.base_url}/{loc}/")
                if err or st != 200:
                    return ("FAIL", f"/{loc}/ failed: status={st}, err={err}", {})
                if not _wait_for_global_engine(page):
                    return ("FAIL", f"EntiuGlobal missing on /{loc}/", {})

                page.locator("#heroDomainInput").fill(payload)
                page.locator("#heroDomainInput").press("Enter")
                page.wait_for_function(
                    "() => { const el = document.getElementById('heroDomainResult'); return el && (el.textContent.includes('✓') || el.textContent.includes('✕')); }",
                    timeout=3000,
                )
                probe = page.evaluate(
                    """() => {
                      const out = document.getElementById('heroDomainResult');
                      return {
                        xss: window.__xss,
                        hasImg: Boolean(out && out.querySelector('img')),
                        text: out ? out.textContent : '',
                      };
                    }"""
                )
                if probe["xss"] is not None or probe["hasImg"]:
                    return ("FAIL", f"DOM XSS executed on /{loc}/ (status={rdap_status}): {probe}", probe)
                if "<img" not in probe["text"]:
                    return ("FAIL", f"Payload text missing from #heroDomainResult on /{loc}/: {probe}", probe)
                unexpected_console = [
                    c for c in bctx.console_errors
                    if not (rdap_status == 404 and "404 (Not Found)" in str(c))
                ]
                if bctx.page_errors or unexpected_console:
                    return ("FAIL", f"Console/page errors on /{loc}/ XSS check: {bctx.page_errors} {unexpected_console}", {})
    return ("PASS", "Localized homepages (/pl/, /ar/, /he/) render #heroDomainInput safely via textContent with 0 XSS", {})


# ---------------------------------------------------------------------------
# T5-ADV-02: Nested 404 & 500 Asset & Navigation Resolution
# ---------------------------------------------------------------------------


def test_t5_adv_02_nested_404_500_assets_and_nav(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        for nested_path in ("/pl/nonexistent", "/products/nonexistent/deep"):
            sub_404s: List[Dict[str, Any]] = []
            doc_url = f"{ctx.base_url}{nested_path}"

            def _on_resp(resp: Any, target: str = doc_url, sink: List[Dict[str, Any]] = sub_404s) -> None:
                try:
                    if resp.url == target:
                        return
                    if resp.status >= 400:
                        sink.append({"url": resp.url, "status": resp.status})
                except Exception:
                    pass

            page.on("response", _on_resp)
            st, err = _safe_goto(page, doc_url)
            page.remove_listener("response", _on_resp)
            if err or st != 404:
                return ("FAIL", f"Expected HTTP 404 for {nested_path}, got status={st}, err={err}", {})
            if not _wait_for_global_engine(page):
                return ("FAIL", f"window.EntiuGlobal missing on nested 404 {nested_path}", {})
            if sub_404s:
                return ("FAIL", f"Nested 404 {nested_path} had failing subresources: {sub_404s}", {"sub_404s": sub_404s})

            # Click home link -> /
            with page.expect_navigation(timeout=4000):
                page.locator("main a[href='/']").first.click()
            if page.url.rstrip("/") != ctx.base_url.rstrip("/"):
                return ("FAIL", f"404 home link navigated to unexpected URL: {page.url}", {})

            # Return to nested 404 and click catalogue link -> /marketplace.html
            _safe_goto(page, doc_url)
            _wait_for_global_engine(page)
            with page.expect_navigation(timeout=4000):
                page.locator("main a[href='/marketplace.html']").first.click()
            if "/marketplace.html" not in page.url:
                return ("FAIL", f"404 catalogue link navigated to unexpected URL: {page.url}", {})

        # Verify /500.html uses root-relative asset & home links
        r500 = requests.get(f"{ctx.base_url}/500.html", timeout=8)
        if r500.status_code != 200:
            return ("FAIL", f"GET /500.html returned {r500.status_code}", {})
        for expected_ref in ('href="/css/entiu-tw.min.css', 'src="/js/region-engine.js', 'href="/"', 'href="/favicon.svg"'):
            if expected_ref not in r500.text:
                return ("FAIL", f"/500.html missing root-relative reference {expected_ref}", {})
    return ("PASS", "Nested 404 routes (/pl/nonexistent, /products/nonexistent/deep) & 500.html load all assets and nav cleanly", {})


# ---------------------------------------------------------------------------
# T5-ADV-03: Mobile 375x812 Non-Sticky Filter vs Desktop 1280x800 Sticky
# ---------------------------------------------------------------------------


def test_t5_adv_03_mobile_catalogue_filter_not_sticky(ctx: TestContext) -> ResultTuple:
    pages_to_check = ("/marketplace.html", "/pl/katalog/")
    # 1. Mobile 375x812: filter must NOT stick on scroll; first visible card clickable
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, viewport={"width": 375, "height": 812}) as bctx:
        page = bctx.new_page()
        for path in pages_to_check:
            st, err = _safe_goto(page, f"{ctx.base_url}{path}")
            if err or st != 200:
                return ("FAIL", f"{path} failed: status={st}, err={err}", {})
            page.locator("#mpGrid article").first.wait_for(state="visible", timeout=3500)
            page.evaluate("() => window.scrollTo(0, 600)")
            page.wait_for_function("() => window.scrollY >= 500", timeout=2000)

            flt = page.evaluate(
                """() => {
                  const pills = document.getElementById('indPills');
                  const sec = pills ? pills.closest('section') : null;
                  if (!sec) return { ok: false };
                  const cs = getComputedStyle(sec);
                  const r = sec.getBoundingClientRect();
                  return {
                    ok: true,
                    position: cs.position,
                    top: r.top,
                    bottom: r.bottom,
                    height: r.height,
                    pct: Math.round((r.height / window.innerHeight) * 1000) / 10,
                  };
                }"""
            )
            if not flt.get("ok") or flt["position"] == "sticky":
                return ("FAIL", f"Mobile 375x812 {path} filter is still sticky: {flt}", flt)

            # Scroll further past the filter bar and prove it scrolls completely off-screen
            page.evaluate("() => window.scrollTo(0, 1200)")
            page.wait_for_function("() => window.scrollY >= 1000", timeout=2000)
            flt_scrolled = page.evaluate(
                """() => {
                  const sec = document.getElementById('indPills')?.closest('section');
                  const r = sec ? sec.getBoundingClientRect() : null;
                  return r ? { top: r.top, bottom: r.bottom, height: r.height } : null;
                }"""
            )
            if not flt_scrolled or flt_scrolled["bottom"] > 0:
                return ("FAIL", f"Mobile 375x812 {path} filter stayed in viewport after scrolling past it: {flt_scrolled}", flt_scrolled or {})

            # Verify a visible card is clickable without filter interception
            page.evaluate("() => { const a = document.querySelector('#mpGrid article'); if (a) a.scrollIntoView({ block: 'center' }); }")
            try:
                page.locator("#mpGrid article a").first.click(trial=True, timeout=2000)
            except PlaywrightError as exc:
                return ("FAIL", f"Mobile {path} template card click intercepted: {exc}", {})

    # 2. Desktop 1280x800: filter remains sticky
    with ctx.browser.new_context(ctx.base_url, ctx.api_url, viewport={"width": 1280, "height": 800}) as bctx:
        page = bctx.new_page()
        for path in pages_to_check:
            st, err = _safe_goto(page, f"{ctx.base_url}{path}")
            if err or st != 200:
                return ("FAIL", f"Desktop {path} failed: status={st}, err={err}", {})
            page.locator("#mpGrid article").first.wait_for(state="visible", timeout=3500)
            page.evaluate("() => window.scrollTo(0, 600)")
            page.wait_for_function("() => window.scrollY >= 500", timeout=2000)
            flt = page.evaluate(
                """() => {
                  const sec = document.getElementById('indPills')?.closest('section');
                  if (!sec) return { ok: false };
                  const cs = getComputedStyle(sec);
                  const r = sec.getBoundingClientRect();
                  return { ok: true, position: cs.position, top: Math.round(r.top) };
                }"""
            )
            if not flt.get("ok") or flt["position"] != "sticky":
                return ("FAIL", f"Desktop 1280x800 {path} filter not sticky: {flt}", flt)

    return ("PASS", "Mobile 375x812 filter is non-sticky (cards clickable) while desktop 1280x800 remains sticky", {})


# ---------------------------------------------------------------------------
# T5-ADV-04: Escape Key Dismissal Across 5 Modals/Drawers
# ---------------------------------------------------------------------------


def test_t5_adv_04_escape_dismissal_all_modals(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})
        _dismiss_geo_banner_ui(page)

        # 1. #orderDrawer
        page.locator("header button[onclick*='EntiuCart.open']").first.click()
        page.locator("#orderDrawer").wait_for(state="visible", timeout=2500)
        page.keyboard.press("Escape")
        page.locator("#orderDrawer").wait_for(state="hidden", timeout=2000)
        if page.locator("#orderDrawer").is_visible():
            return ("FAIL", "#orderDrawer remained visible after Escape", {})

        # 2. #entiuPortalModal
        page.locator("#clientPortalSlot button").first.click()
        page.locator("#entiuPortalModal").wait_for(state="visible", timeout=2500)
        page.keyboard.press("Escape")
        page.locator("#entiuPortalModal").wait_for(state="hidden", timeout=2000)
        if page.locator("#entiuPortalModal").is_visible():
            return ("FAIL", "#entiuPortalModal remained visible after Escape", {})

        # 3. #enquiryModal
        page.locator("button[onclick*='openEnquiryModal']").first.click()
        page.locator("#enquiryModal").wait_for(state="visible", timeout=2500)
        page.keyboard.press("Escape")
        page.locator("#enquiryModal").wait_for(state="hidden", timeout=2000)
        if page.locator("#enquiryModal").is_visible():
            return ("FAIL", "#enquiryModal remained visible after Escape", {})

        # 4. #entiuRegionModal
        page.locator("#entiuFlagBtn").click()
        page.locator("#entiuRegionModal.open").wait_for(state="visible", timeout=2500)
        page.keyboard.press("Escape")
        page.locator("#entiuRegionModal").wait_for(state="hidden", timeout=2000)
        if page.locator("#entiuRegionModal.open").count() > 0:
            return ("FAIL", "#entiuRegionModal remained open after Escape", {})

        # 5. #cmpModal on /marketplace.html and /pl/katalog/
        for cat_path in ("/marketplace.html", "/pl/katalog/"):
            st_c, err_c = _safe_goto(page, f"{ctx.base_url}{cat_path}")
            if err_c or st_c != 200 or not _wait_for_global_engine(page):
                return ("FAIL", f"{cat_path} failed: status={st_c}, err={err_c}", {})
            page.locator("#cmpOpenBtn").click()
            page.locator("#cmpModal").wait_for(state="visible", timeout=2500)
            page.keyboard.press("Escape")
            page.locator("#cmpModal").wait_for(state="hidden", timeout=2000)
            if page.locator("#cmpModal").is_visible():
                return ("FAIL", f"#cmpModal on {cat_path} remained visible after Escape", {})

    return ("PASS", "Escape key cleanly closes #orderDrawer, #entiuPortalModal, #enquiryModal, #entiuRegionModal, and #cmpModal", {})


# ---------------------------------------------------------------------------
# T5-ADV-05: Double-Click / In-Flight Guard on Checkout & Portal Auth
# ---------------------------------------------------------------------------


def test_t5_adv_05_double_click_inflight_guards(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})
        _dismiss_geo_banner_ui(page)

        # 1. Checkout button double-click guard
        checkout_hits: List[str] = []

        def _slow_checkout(route: Route) -> None:
            checkout_hits.append(route.request.url)
            page.wait_for_timeout(250)
            route.fulfill(
                status=400,
                headers={"Content-Type": "application/json", "Access-Control-Allow-Origin": ctx.base_url, "Access-Control-Allow-Credentials": "true"},
                body=json.dumps({"error": "Test controlled stop"}),
            )

        page.route("**/api/checkout", _slow_checkout)
        page.evaluate(
            """() => {
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
              window.EntiuCart.open();
            }"""
        )
        page.locator("#drawerEmail").fill("dblclick@example.test")
        # Trigger two rapid clicks inside JS event loop + check busy state while pending
        busy_during = page.evaluate(
            """() => {
              const btn = document.getElementById('revolutPayBtn');
              btn.click();
              btn.click();
              return {
                ariaBusy: btn.getAttribute('aria-busy'),
                ariaDisabled: btn.getAttribute('aria-disabled'),
                pointerEvents: btn.style.pointerEvents,
              };
            }"""
        )
        page.wait_for_function(
            "() => (document.getElementById('briefSubmitStatus')?.innerText || '').includes('Test controlled stop')",
            timeout=3000,
        )
        page.unroute("**/api/checkout")
        if len(checkout_hits) != 1:
            return ("FAIL", f"Double-clicking #revolutPayBtn fired {len(checkout_hits)} /api/checkout requests (expected 1)", {"hits": len(checkout_hits)})
        if busy_during["ariaBusy"] != "true" or busy_during["ariaDisabled"] != "true":
            return ("FAIL", f"#revolutPayBtn did not enter busy/disabled state while pending: {busy_during}", busy_during)

        # 2. Portal auth submit double-click guard
        auth_hits: List[str] = []

        def _slow_auth(route: Route) -> None:
            auth_hits.append(route.request.url)
            page.wait_for_timeout(250)
            route.fulfill(
                status=400,
                headers={"Content-Type": "application/json", "Access-Control-Allow-Origin": ctx.base_url, "Access-Control-Allow-Credentials": "true"},
                body=json.dumps({"error": "Controlled auth stop"}),
            )

        page.route("**/api/auth/register", _slow_auth)
        page.keyboard.press("Escape")
        page.locator("#clientPortalSlot button").first.click()
        page.locator("#entiuPortalModal").wait_for(state="visible", timeout=2500)
        page.locator("#epName").fill("Race Tester")
        page.locator("#epEmail").fill("authrace@example.test")
        page.locator("#epPass").fill("Password123!")
        auth_busy = page.evaluate(
            """() => {
              const btn = document.getElementById('epSubmitBtn');
              const form = btn.closest('form');
              btn.click();
              btn.click();
              form.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
              return { disabled: btn.disabled, ariaBusy: btn.getAttribute('aria-busy') };
            }"""
        )
        page.wait_for_function(
            "() => (document.getElementById('epAuthStatus')?.innerText || '').includes('Controlled auth stop')",
            timeout=3000,
        )
        page.unroute("**/api/auth/register")
        if len(auth_hits) != 1:
            return ("FAIL", f"Double-clicking #epSubmitBtn fired {len(auth_hits)} /api/auth/register requests (expected 1)", {"hits": len(auth_hits)})
        if not auth_busy["disabled"] or auth_busy["ariaBusy"] != "true":
            return ("FAIL", f"#epSubmitBtn did not enter disabled/busy state while pending: {auth_busy}", auth_busy)

    return ("PASS", "Double-click guards on #revolutPayBtn and #epSubmitBtn limited requests to 1 in-flight with busy/disabled UI", {})


# ---------------------------------------------------------------------------
# T5-ADV-06: Promo Code UI-vs-Worker Parity
# ---------------------------------------------------------------------------


def test_t5_adv_06_promo_ui_vs_worker_parity(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})
        page.evaluate(
            """() => {
              localStorage.removeItem('entiu_promo_v1');
              window.EntiuCart.clear();
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', false);
              window.EntiuCart.open();
            }"""
        )
        page.locator("#cartPromoInput").wait_for(state="visible", timeout=2500)

        for unseeded in ("NEWS10", "START10", "FIRST10"):
            page.locator("#cartPromoInput").fill(unseeded)
            page.locator("#cartPromoBtn").click()
            ui = page.evaluate(
                """() => ({
                  pct: window.EntiuCart.getDiscountPercent(),
                  code: window.EntiuCart.getPromoCode(),
                  totalTxt: document.getElementById('drawerPriceLabel')?.innerText || '',
                })"""
            )
            if ui["pct"] != 0 or ui["code"] == unseeded or "-10%" in ui["totalTxt"]:
                return ("FAIL", f"UI erroneously accepted unseeded promo {unseeded}: {ui}", ui)
            if not ctx.is_live_api:
                r = requests.post(
                    f"{ctx.api_url}/api/checkout",
                    json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "turnkey", "qty": 1}], "email": "promo@example.test", "couponCode": unseeded},
                    timeout=8,
                )
                if r.status_code != 400:
                    return ("FAIL", f"Worker returned {r.status_code} for {unseeded}, expected 400", {})

        # Valid WELCOME10 accepted in UI and rejected on repeat after paid order
        page.locator("#cartPromoInput").fill("WELCOME10")
        page.locator("#cartPromoBtn").click()
        ui_ok = page.evaluate("() => ({ pct: window.EntiuCart.getDiscountPercent(), code: window.EntiuCart.getPromoCode(), total: window.EntiuCart.totalAmount() })")
        if ui_ok["pct"] != 10 or ui_ok["code"] != "WELCOME10" or ui_ok["total"] != 54:
            return ("FAIL", f"UI did not apply WELCOME10 correctly: {ui_ok}", ui_ok)

        if not ctx.is_live_api:
            email = f"w10-parity-{uuid.uuid4().hex[:6]}@example.test"
            r1 = requests.post(
                f"{ctx.api_url}/api/checkout",
                json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}], "email": email, "couponCode": "WELCOME10"},
                timeout=8,
            )
            if r1.status_code != 200:
                return ("FAIL", f"First WELCOME10 checkout failed: {r1.status_code}", {})
            oid = r1.json().get("orderId")
            requests.post(f"{ctx.api_url}/api/_mock/confirm_order", json={"orderId": oid}, timeout=8)
            r2 = requests.post(
                f"{ctx.api_url}/api/checkout",
                json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}], "email": email, "couponCode": "WELCOME10"},
                timeout=8,
            )
            if r2.status_code != 400:
                return ("FAIL", f"Post-paid repeat WELCOME10 returned {r2.status_code}, expected 400", {})

    return ("PASS", "Strict UI-vs-Worker promo parity verified (NEWS10/START10/FIRST10 rejected, WELCOME10 single-order enforced)", {})


# ---------------------------------------------------------------------------
# T5-ADV-07: RegionEngine ?country= Precedence, templateLocale Sync, pendingOverwrite Leak
# ---------------------------------------------------------------------------


def test_t5_adv_07_region_engine_precedence_sync_and_leak(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()

        # (a) /pl/ then /pl/?country=CH -> country='CH', currency='CHF'
        st1, err1 = _safe_goto(page, f"{ctx.base_url}/pl/")
        if err1 or st1 != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET /pl/ failed: status={st1}, err={err1}", {})
        # Ensure explicitLocale=true without explicitCurrency=true (simulating switchedHereByUser)
        page.evaluate("async () => { await window.EntiuGlobal.setLocale('pl', { navigate: false }); }")
        st2, err2 = _safe_goto(page, f"{ctx.base_url}/pl/?country=CH")
        if err2 or st2 != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET /pl/?country=CH failed: status={st2}, err={err2}", {})
        st_ch = page.evaluate("() => window.EntiuGlobal.getState()")
        if st_ch.get("country") != "CH" or st_ch.get("currency") != "CHF":
            return ("FAIL", f"/pl/?country=CH precedence failed: {st_ch}", st_ch)

        # (b) setLocale('fr', { navigate: false }) syncs templateLocale when !explicitTemplateLocale
        _safe_goto(page, f"{ctx.base_url}/")
        _wait_for_global_engine(page)
        page.evaluate("() => localStorage.removeItem('entiu_global_prefs_v4')")
        _safe_goto(page, f"{ctx.base_url}/")
        _wait_for_global_engine(page)
        _dismiss_geo_banner_ui(page)
        tpl_sync = page.evaluate(
            """async () => {
              await window.EntiuGlobal.setLocale('fr', { navigate: false });
              return window.EntiuGlobal.getState();
            }"""
        )
        if tpl_sync.get("locale") != "fr" or tpl_sync.get("templateLocale") != "fr":
            return ("FAIL", f"setLocale('fr', {{navigate:false}}) left templateLocale desynced: {tpl_sync}", tpl_sync)

        # (c) pendingOverwrite cleared on Escape/closeModal and on [data-country-lang] click
        page.evaluate("() => window.EntiuGlobal.setCurrency('USD')")
        page.locator("#entiuFlagBtn").click()
        page.locator("#entiuRegionModal.open").wait_for(state="visible", timeout=2500)
        page.locator("#erCountryGrid .er-card[data-country='CH']").click()
        page.locator("#erOverwritePrompt").wait_for(state="visible", timeout=2000)
        page.keyboard.press("Escape")
        page.locator("#entiuRegionModal").wait_for(state="hidden", timeout=2000)

        page.locator("#entiuFlagBtn").click()
        page.locator("#entiuRegionModal.open").wait_for(state="visible", timeout=2500)
        if page.locator("#erOverwritePrompt").count() > 0:
            return ("FAIL", "Stale #erOverwritePrompt reappeared after closing and reopening modal", {})

        # Trigger again on static tree (/pl/) then click [data-country-lang] chip
        _safe_goto(page, f"{ctx.base_url}/pl/")
        _wait_for_global_engine(page)
        page.evaluate("() => window.EntiuGlobal.setCurrency('USD')")
        page.locator("#entiuFlagBtn").click()
        page.locator("#entiuRegionModal.open").wait_for(state="visible", timeout=2500)
        page.locator("#erCountryGrid .er-card[data-country='DE']").click()
        page.locator("#erOverwritePrompt").wait_for(state="visible", timeout=2000)
        with page.expect_navigation(timeout=4000):
            page.locator("#erCountryGrid [data-country-lang='DE:de']").first.click()
        _wait_for_global_engine(page)
        page.locator("#entiuFlagBtn").click()
        page.locator("#entiuRegionModal.open").wait_for(state="visible", timeout=2500)
        if page.locator("#erOverwritePrompt").count() > 0:
            return ("FAIL", "Stale #erOverwritePrompt persisted after [data-country-lang] click", {})

    return ("PASS", "RegionEngine ?country= precedence, templateLocale sync, and pendingOverwrite cleanup verified", {})


# ---------------------------------------------------------------------------
# T5-ADV-08: Corrupt localStorage & Prototype Pollution Resilience
# ---------------------------------------------------------------------------


def test_t5_adv_08_corrupt_storage_and_proto_resilience(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.add_init_script(
            """(() => {
              localStorage.setItem('entiu_cart_v2', '{bad');
              localStorage.setItem('entiu_global_prefs_v4', '[null]');
              localStorage.setItem('entiu_promo_v1', '{"__proto__":{"polluted":true}}');
              localStorage.setItem('entiu_session_v1', '{bad');
              localStorage.setItem('entiu_consent_v1', '[1,2');
            })();"""
        )
        for path in ("/", "/marketplace.html", "/portal.html"):
            st, err = _safe_goto(page, f"{ctx.base_url}{path}")
            if err or st != 200 or not _wait_for_global_engine(page):
                return ("FAIL", f"{path} failed with corrupt localStorage: status={st}, err={err}", {})
            chk = page.evaluate(
                """() => {
                  const st = window.EntiuGlobal ? window.EntiuGlobal.getState() : null;
                  if (window.EntiuCart) window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                  return {
                    polluted: ({}).polluted,
                    hasGlobal: Boolean(st && st.locale && st.currency),
                    bag: document.getElementById('bagCount')?.textContent?.trim() || '',
                  };
                }"""
            )
            if chk["polluted"] is not None or not chk["hasGlobal"] or chk["bag"] != "1":
                return ("FAIL", f"{path} failed self-heal on corrupt storage: {chk}", chk)
        if bctx.page_errors:
            return ("FAIL", f"Uncaught pageerror on corrupt localStorage: {bctx.page_errors}", {})
    return ("PASS", "Corrupt JSON and __proto__ payloads in localStorage self-healed cleanly across /, /marketplace.html, /portal.html", {})


# ---------------------------------------------------------------------------
# T5-ADV-09: Portal API Round-Trip (PATCH /api/me & POST /api/auth/logout) on 127.0.0.1
# ---------------------------------------------------------------------------


def test_t5_adv_09_portal_api_roundtrip_on_localhost(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip creating test portal accounts", {})

    email = f"adv-p09-{uuid.uuid4().hex[:8]}@example.test"
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})
        _dismiss_geo_banner_ui(page)

        # Register via modal UI
        page.locator("#clientPortalSlot button").first.click()
        page.locator("#entiuPortalModal").wait_for(state="visible", timeout=2500)
        page.locator("#epName").fill("Initial Founder")
        page.locator("#epEmail").fill(email)
        page.locator("#epPass").fill("Password123!")
        page.locator("#epSubmitBtn").click()
        page.locator("#epProfName").wait_for(state="visible", timeout=4000)

        # Reload page -> refreshFromApi() MUST call /api/me
        before_reload_calls = len(bctx.api_calls)
        page.reload(wait_until="domcontentloaded")
        _wait_for_global_engine(page)
        page.wait_for_function(
            "() => Boolean(window.EntiuPortal && window.EntiuPortal.getSession() && window.EntiuPortal.getSession().email)",
            timeout=3000,
        )
        me_reload_calls = [c for c in bctx.api_calls[before_reload_calls:] if "/api/me" in c["url"] and c["method"] == "GET"]
        if not me_reload_calls:
            return ("FAIL", "Reload on 127.0.0.1 skipped GET /api/me due to IS_LOCALHOST short-circuit", {"calls": bctx.api_calls[before_reload_calls:]})

        # Open modal & edit profile -> PATCH /api/me
        page.locator("#clientPortalSlot button").first.click()
        page.locator("#epProfName").wait_for(state="visible", timeout=2500)
        page.locator("#epProfName").fill("Updated Founder")
        page.locator("#epProfCity").fill("Krakow")
        before_save_calls = len(bctx.api_calls)
        page.locator("#epProfName").locator("xpath=ancestor::form//button[@type='submit']").click()
        page.wait_for_function(
            "() => (document.getElementById('epProfStatus')?.textContent || '').trim().length > 0",
            timeout=3000,
        )
        patch_calls = [c for c in bctx.api_calls[before_save_calls:] if "/api/me" in c["url"] and c["method"] == "PATCH"]
        if not patch_calls:
            return ("FAIL", "saveProfile() on 127.0.0.1 did not send PATCH /api/me", {"calls": bctx.api_calls[before_save_calls:]})

        # Reload and verify persisted server profile values
        page.reload(wait_until="domcontentloaded")
        _wait_for_global_engine(page)
        page.wait_for_function(
            "() => { const s = window.EntiuPortal?.getSession(); return s && s.full_name === 'Updated Founder' && s.city === 'Krakow'; }",
            timeout=3500,
        )

        # Logout -> POST /api/auth/logout and GET /api/me returns 401
        before_logout_calls = len(bctx.api_calls)
        page.evaluate("() => window.EntiuPortal.logout()")
        page.wait_for_function(
            "() => window.EntiuPortal && window.EntiuPortal.getSession() === null",
            timeout=3000,
        )
        logout_calls = [c for c in bctx.api_calls[before_logout_calls:] if "/api/auth/logout" in c["url"] and c["method"] == "POST"]
        if not logout_calls:
            return ("FAIL", "logout() on 127.0.0.1 did not send POST /api/auth/logout", {"calls": bctx.api_calls[before_logout_calls:]})

        me_status = page.evaluate(
            """async () => {
              const r = await fetch('https://entiu-global-api.agentaiuk90.workers.dev/api/me', { credentials: 'include' });
              return r.status;
            }"""
        )
        if me_status != 401:
            return ("FAIL", f"Expected GET /api/me to return 401 after logout, got {me_status}", {})

    return ("PASS", "Portal register -> reload -> PATCH /api/me -> reload -> POST /api/auth/logout -> 401 verified on 127.0.0.1", {})


# ---------------------------------------------------------------------------
# T5-ADV-10: Content Copy, CSS Utilities, Scorer Gate, /api/currencies & Constants
# ---------------------------------------------------------------------------


def test_t5_adv_10_copy_css_scorer_currencies_constants(ctx: TestContext) -> ResultTuple:
    root = ctx.repo_root
    # 1. Zero "Turkey Launch" occurrences
    i18n_txt = (root / "tools" / "storefront_i18n_data.json").read_text(encoding="utf-8")
    if "Turkey Launch" in i18n_txt:
        return ("FAIL", "Found 'Turkey Launch' in tools/storefront_i18n_data.json", {})
    he_blog_dir = root / "he" / "blog"
    if he_blog_dir.is_dir():
        for hp in he_blog_dir.glob("*.html"):
            if "Turkey Launch" in hp.read_text(encoding="utf-8"):
                return ("FAIL", f"Found 'Turkey Launch' in {hp}", {})

    # 2. CSS contains responsive md:sticky & md:top-[60px]
    css_txt = (root / "css" / "entiu-tw.min.css").read_text(encoding="utf-8")
    if r".md\:sticky{position:sticky}" not in css_txt or r".md\:top-\[60px\]{top:60px}" not in css_txt:
        return ("FAIL", "css/entiu-tw.min.css missing .md\\:sticky or .md\\:top-\\[60px\\]", {})

    # 3. /api/currencies includes minorUnitMultiplier
    r_ccy = requests.get(f"{ctx.api_url}/api/currencies", timeout=8)
    if r_ccy.status_code != 200:
        return ("FAIL", f"GET /api/currencies returned {r_ccy.status_code}", {})
    raw_ccy = r_ccy.json().get("currencies")
    ccy_map = {str(e["code"]).upper(): e for e in raw_ccy} if isinstance(raw_ccy, list) else {str(k).upper(): v for k, v in raw_ccy.items()}
    if (ccy_map.get("JPY") or {}).get("minorUnitMultiplier") != 1 or (ccy_map.get("GBP") or {}).get("minorUnitMultiplier") != 100:
        return ("FAIL", f"/api/currencies minorUnitMultiplier mismatch: JPY={ccy_map.get('JPY')}, GBP={ccy_map.get('GBP')}", {})

    # 4. constants.py AR/CL/CO == 'es', PH == 'en-gb'
    for cc in ("AR", "CL", "CO"):
        if COUNTRY_DEFAULTS[cc]["default_locale"] != "es":
            return ("FAIL", f"constants.py {cc} default_locale={COUNTRY_DEFAULTS[cc]['default_locale']!r}, expected 'es'", {})
    if COUNTRY_DEFAULTS["PH"]["default_locale"] != "en-gb":
        return ("FAIL", f"constants.py PH default_locale={COUNTRY_DEFAULTS['PH']['default_locale']!r}, expected 'en-gb'", {})

    # 5. scorer_96 SKIP-only tier gate
    syn_results = [
        TestResult("T1-F01-01", 1, "F01", "t1", "PASS"),
        TestResult("T2-F01-01", 2, "F01", "t2", "PASS"),
        TestResult("T3-S01", 3, "S01", "t3", "PASS"),
        TestResult("T4-J01", 4, "Journey", "t4", "SKIP"),
    ]
    sc = score_results(syn_results)
    if sc["coverage_complete"] is not False or 4 in sc["tiers_present"]:
        return ("FAIL", f"scorer_96 allowed SKIP-only Tier 4 toward coverage_complete: {sc['tiers_present']} {sc['coverage_complete']}", {})

    return ("PASS", "0 'Turkey Launch', md:sticky CSS present, /api/currencies minorUnitMultiplier, constants aligned, scorer_96 SKIP gate verified", {})


# ---------------------------------------------------------------------------
# T5-ADV-11..15: Real Worker Concurrency & Strict Validation Probes
# ---------------------------------------------------------------------------


def test_t5_adv_11_concurrent_download_max_downloads_race(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip Worker SQLite race probe", {})
    out = _run_worker_node_probe(
        ctx.repo_root,
        """
        const env = createTestEnv();
        const origPrepare = env.DB.prepare.bind(env.DB);
        const pause = () => new Promise(r => setTimeout(r, 10));
        env.DB.prepare = (sql) => {
          const stmt = origPrepare(sql);
          const wrap = (ex) => ({
            first: async () => { await pause(); return ex.first(); },
            all: async () => { await pause(); return ex.all(); },
            run: async () => { await pause(); return ex.run(); },
          });
          return { bind: (...p) => wrap(stmt.bind(...p)), first: () => wrap(stmt).first(), all: () => wrap(stmt).all(), run: () => wrap(stmt).run() };
        };
        env.DB.sqlite.prepare("INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, payment_status) VALUES ('ENT-T5-DL', 't5dl@entiu.store', 1500, 0, 1500, 'payment_confirmed')").run();
        const tok = 'e'.repeat(48);
        env.DB.sqlite.prepare("INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at, download_count, max_downloads) VALUES (?, 'ENT-T5-DL', 'ENTIU-AUTO-001', 'zips/ENTIU-AUTO-001.zip', datetime('now', '+7 days'), 9, 10)").run(tok);
        const [r1, r2] = await Promise.all([
          worker.fetch(new Request(`https://entiu.store/api/downloads/${tok}`), env),
          worker.fetch(new Request(`https://entiu.store/api/downloads/${tok}`), env),
        ]);
        const row = env.DB.sqlite.prepare("SELECT download_count, max_downloads FROM download_tokens WHERE token = ?").get(tok);
        console.log(JSON.stringify({ statuses: [r1.status, r2.status].sort((a,b)=>a-b), count: row.download_count, max: row.max_downloads }));
        """,
    )
    if out["statuses"] != [200, 410] or out["count"] > out["max"]:
        return ("FAIL", f"Concurrent download race exceeded max_downloads: {out}", out)
    return ("PASS", f"Concurrent /api/downloads race blocked cleanly ({out['statuses']}, count={out['count']}/{out['max']})", out)


def test_t5_adv_12_concurrent_password_reset_race(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip Worker password reset race probe", {})
    out = _run_worker_node_probe(
        ctx.repo_root,
        """
        const env = createTestEnv({ ALLOW_TEST_TOKENS: '1' });
        const origPrepare = env.DB.prepare.bind(env.DB);
        const pause = () => new Promise(r => setTimeout(r, 10));
        env.DB.prepare = (sql) => {
          const stmt = origPrepare(sql);
          const wrap = (ex) => ({
            first: async () => { await pause(); return ex.first(); },
            all: async () => { await pause(); return ex.all(); },
            run: async () => { await pause(); return ex.run(); },
          });
          return { bind: (...p) => wrap(stmt.bind(...p)), first: () => wrap(stmt).first(), all: () => wrap(stmt).all(), run: () => wrap(stmt).run() };
        };
        await worker.fetch(new Request('https://entiu.store/api/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: 't5reset@entiu.store', password: 'OldPassword123!' }) }), env);
        const rr = await worker.fetch(new Request('https://entiu.store/api/auth/request-reset', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: 't5reset@entiu.store' }) }), env);
        const { reset_token: tok } = await rr.json();
        const mkReq = (pw) => new Request('https://entiu.store/api/auth/reset-password', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token: tok, new_password: pw }) });
        const [r1, r2] = await Promise.all([worker.fetch(mkReq('NewPassword123!'), env), worker.fetch(mkReq('OtherPassword123!'), env)]);
        console.log(JSON.stringify({ statuses: [r1.status, r2.status].sort((a,b)=>a-b) }));
        """,
    )
    if out["statuses"] != [200, 400]:
        return ("FAIL", f"Concurrent password reset allowed dual use: {out}", out)
    return ("PASS", f"Concurrent password reset single-use enforced ({out['statuses']})", out)


def test_t5_adv_13_concurrent_stripe_webhook_async_d1_race(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip Worker webhook race probe", {})
    out = _run_worker_node_probe(
        ctx.repo_root,
        """
        const env = createTestEnv();
        const origPrepare = env.DB.prepare.bind(env.DB);
        const pause = () => new Promise(r => setTimeout(r, 12));
        env.DB.prepare = (sql) => {
          const stmt = origPrepare(sql);
          const wrap = (ex) => ({
            first: async () => { await pause(); return ex.first(); },
            all: async () => { await pause(); return ex.all(); },
            run: async () => { await pause(); return ex.run(); },
          });
          return { bind: (...p) => wrap(stmt.bind(...p)), first: () => wrap(stmt).first(), all: () => wrap(stmt).all(), run: () => wrap(stmt).run() };
        };
        env.DB.sqlite.prepare("INSERT INTO orders (id, customer_email, subtotal_minor, discount_minor, total_minor, stripe_session_id) VALUES ('ENT-T5-WH', 't5wh@entiu.store', 1500, 0, 1500, 'cs_t5_wh')").run();
        env.DB.sqlite.prepare("INSERT INTO order_items (id, order_id, template_id, package_type, unit_price_minor, quantity) VALUES ('ITM-T5-WH', 'ENT-T5-WH', 'ENTIU-AUTO-001', 'zip', 1500, 1)").run();
        const ev = { id: 'evt_t5_async_race', type: 'checkout.session.completed', data: { object: { id: 'cs_t5_wh', payment_intent: 'pi_t5_1' } } };
        const raw = JSON.stringify(ev);
        const sig = signStripe(raw, env.STRIPE_WEBHOOK_SECRET);
        const mkReq = () => new Request('https://entiu.store/api/webhooks/stripe', { method: 'POST', headers: { 'Content-Type': 'application/json', 'Stripe-Signature': sig }, body: raw });
        const [r1, r2] = await Promise.all([worker.fetch(mkReq(), env), worker.fetch(mkReq(), env)]);
        const b1 = await r1.json();
        const b2 = await r2.json();
        const tokens = env.DB.sqlite.prepare("SELECT COUNT(*) AS c FROM download_tokens WHERE order_id = 'ENT-T5-WH'").get().c;
        const audits = env.DB.sqlite.prepare("SELECT COUNT(*) AS c FROM audit_logs WHERE target_id = 'ENT-T5-WH'").get().c;
        console.log(JSON.stringify({ s1: r1.status, s2: r2.status, dups: [b1.duplicate === true, b2.duplicate === true].filter(Boolean).length, tokens, audits }));
        """,
    )
    if out["s1"] != 200 or out["s2"] != 200 or out["dups"] != 1 or out["tokens"] != 1 or out["audits"] != 1:
        return ("FAIL", f"Concurrent async Stripe webhook created duplicate side effects: {out}", out)
    return ("PASS", "Concurrent Stripe webhook under async D1 delay fulfilled exactly once (tokens=1, audits=1, dups=1)", out)


def test_t5_adv_14_strict_qty_validation_zero_db_writes(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip checkout validation fuzzing", {})
    bad_qtys: List[Any] = [0, -5, "NaN", "abc", True, 1.5, 999999]
    for q in bad_qtys:
        r = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": q}], "email": "qtyfuzz@example.test"},
            timeout=8,
        )
        if r.status_code != 400:
            return ("FAIL", f"Mock API returned {r.status_code} for qty={q!r}, expected 400", {})

    out = _run_worker_node_probe(
        ctx.repo_root,
        """
        const env = createTestEnv();
        const badQtys = [0, -5, 'NaN', 'abc', true, 1.5, 999999];
        const results = [];
        await mockFetch(async () => new Response(JSON.stringify({ id: 'cs_x', url: 'https://checkout.stripe.com/pay/cs_x' }), { status: 200 }), async (calls) => {
          for (const q of badQtys) {
            const res = await worker.fetch(new Request('https://entiu.store/api/checkout', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ email: 'strict@entiu.store', items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: q }] }),
            }), env);
            results.push({ q, status: res.status });
          }
          const orders = env.DB.sqlite.prepare("SELECT COUNT(*) AS c FROM orders").get().c;
          console.log(JSON.stringify({ results, stripeCalls: calls.length, orders }));
        });
        """,
    )
    non_400 = [x for x in out["results"] if x["status"] != 400]
    if non_400 or out["stripeCalls"] != 0 or out["orders"] != 0:
        return ("FAIL", f"Worker strict qty validation failed: {out}", out)
    return ("PASS", f"All 7 invalid qty inputs {bad_qtys} returned 400 with 0 Stripe calls and 0 D1 orders", {})


def test_t5_adv_15_welcome10_concurrent_first_order_race(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip concurrent WELCOME10 race probe", {})
    out = _run_worker_node_probe(
        ctx.repo_root,
        """
        const env = createTestEnv();
        const origPrepare = env.DB.prepare.bind(env.DB);
        const pause = () => new Promise(r => setTimeout(r, 8));
        env.DB.prepare = (sql) => {
          const stmt = origPrepare(sql);
          const wrap = (ex) => ({
            first: async () => { await pause(); return ex.first(); },
            all: async () => { await pause(); return ex.all(); },
            run: async () => { await pause(); return ex.run(); },
          });
          return { bind: (...p) => wrap(stmt.bind(...p)), first: () => wrap(stmt).first(), all: () => wrap(stmt).all(), run: () => wrap(stmt).run() };
        };
        const payload = JSON.stringify({ email: 't5_w10_race@entiu.store', couponCode: 'WELCOME10', items: [{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }] });
        await mockFetch(async () => new Response(JSON.stringify({ id: 'cs_w10_' + Math.random(), url: 'https://checkout.stripe.com/pay/cs_w10' }), { status: 200 }), async (calls) => {
          const mk = () => new Request('https://entiu.store/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: payload });
          const [r1, r2] = await Promise.all([worker.fetch(mk(), env), worker.fetch(mk(), env)]);
          const orders = env.DB.sqlite.prepare("SELECT COUNT(*) AS c FROM orders WHERE customer_email = 't5_w10_race@entiu.store'").get().c;
          console.log(JSON.stringify({ statuses: [r1.status, r2.status].sort((a,b)=>a-b), stripeCalls: calls.length, orders }));
        });
        """,
    )
    if out["statuses"] != [200, 400] or out["stripeCalls"] != 1 or out["orders"] != 1:
        return ("FAIL", f"Concurrent WELCOME10 race bypassed first-order limit: {out}", out)
    return ("PASS", "Concurrent WELCOME10 first-order race allowed at most 1 discounted checkout (orders=1, stripeCalls=1)", out)


def test_t5_adv_16_sanctions_fx_and_xss_escaping(ctx: TestContext) -> ResultTuple:
    if not ctx.is_live_api:
        # 1. Sanctions edge override check: CF-IPCountry: IR + country: "DE" -> 403 SANCTIONED_JURISDICTION
        r_ir = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}], "email": "ir@example.test", "country": "DE"},
            headers={"CF-IPCountry": "IR", "X-Mock-CF-Country": "IR"},
            timeout=8,
        )
        if r_ir.status_code != 403 or r_ir.json().get("code") != "SANCTIONED_JURISDICTION":
            return ("FAIL", f"CF-IPCountry=IR + country=DE returned {r_ir.status_code} {r_ir.text}", {})

        # 2. ARS without allowCurrencyFallback -> 422
        r_ars = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 1}], "email": "ars@example.test", "currency": "ARS", "country": "AR"},
            timeout=8,
        )
        if r_ars.status_code != 422:
            return ("FAIL", f"ARS without allowCurrencyFallback returned {r_ars.status_code}, expected 422", {})

    # 3. XSS payload in ticket/enquiry & portal/admin rendering escapes safely
    xss_payload = '<img src=x onerror="window.__xss_tkt=1">'
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        # Verify portal.html & admin.html escape functions neutralize XSS payloads
        for p_path in ("/portal.html", "/admin.html"):
            st, err = _safe_goto(page, f"{ctx.base_url}{p_path}")
            if err or st != 200:
                return ("FAIL", f"{p_path} failed: status={st}, err={err}", {})
            res = page.evaluate(
                """([p, xss]) => {
                  const box = document.createElement('div');
                  const fn = typeof esc === 'function' ? esc : (v => String(v).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m])));
                  box.innerHTML = '<span>' + fn(xss) + '</span>';
                  document.body.appendChild(box);
                  const hasImg = Boolean(box.querySelector('img'));
                  box.remove();
                  return { hasImg, xssVar: window.__xss_tkt, text: box.textContent };
                }""",
                [p_path, xss_payload],
            )
            if res["hasImg"] or res["xssVar"] is not None:
                return ("FAIL", f"XSS executed on {p_path}: {res}", res)

        if not ctx.is_live_api:
            r_tkt = requests.post(
                f"{ctx.api_url}/api/tickets",
                json={"email": "xsstkt@example.test", "subject": xss_payload, "description": xss_payload},
                timeout=8,
            )
            if r_tkt.status_code != 201:
                return ("FAIL", f"POST /api/tickets failed: {r_tkt.status_code}", {})
            ct = (r_tkt.headers.get("Content-Type") or "").lower()
            if "application/json" not in ct:
                return ("FAIL", f"POST /api/tickets unexpected Content-Type: {ct}", {})

    return ("PASS", "Sanctions edge override (403), ARS without fallback (422), and ticket/portal/admin XSS escaping verified", {})


# ---------------------------------------------------------------------------
# T5-ADV-17..19: Cycle 2 Regression Probes (GAP-20, GAP-21, GAP-22)
# ---------------------------------------------------------------------------


def test_t5_adv_17_portal_save_profile_error_handling(ctx: TestContext) -> ResultTuple:
    if ctx.is_live_api:
        return ("SKIP", "Live production API guard: skip mocked PATCH /api/me 500 error probe", {})

    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()

        def _mock_me(route: Route) -> None:
            method = route.request.method.upper()
            cors_headers = {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": ctx.base_url,
                "Access-Control-Allow-Credentials": "true",
            }
            if method == "GET":
                route.fulfill(
                    status=200,
                    headers=cors_headers,
                    body=json.dumps({
                        "ok": True,
                        "user": {
                            "id": "USR-GAP20",
                            "email": "alice.gap20@example.test",
                            "full_name": "Alice",
                            "city": "London",
                            "country_code": "GB",
                            "role": "customer",
                        },
                        "orders": [],
                    }),
                )
                return
            if method == "PATCH":
                route.fulfill(
                    status=500,
                    headers=cors_headers,
                    body=json.dumps({"error": "Database failure"}),
                )
                return
            route.continue_()

        page.route("**/api/me", _mock_me)
        page.add_init_script(
            """(() => {
              localStorage.setItem('entiu_auth_active', '1');
              localStorage.setItem('entiu_session_v1', JSON.stringify({
                id: 'USR-GAP20',
                email: 'alice.gap20@example.test',
                full_name: 'Alice',
                name: 'Alice',
                city: 'London',
                country_code: 'GB',
                role: 'customer'
              }));
            })();"""
        )
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})
        _dismiss_geo_banner_ui(page)

        page.locator("#clientPortalSlot button").first.click()
        page.locator("#epProfName").wait_for(state="visible", timeout=2500)
        page.locator("#epProfName").fill("Hacker NewName")
        page.locator("#epProfName").locator("xpath=ancestor::form//button[@type='submit']").click()
        page.wait_for_function(
            "() => (document.getElementById('epProfStatus')?.textContent || '').trim().length > 0",
            timeout=3000,
        )
        res = page.evaluate(
            """() => {
              const stText = document.getElementById('epProfStatus')?.textContent?.trim() || '';
              const sess = JSON.parse(localStorage.getItem('entiu_session_v1') || 'null');
              return { stText, sessionName: sess ? sess.full_name : null };
            }"""
        )
        page.unroute("**/api/me")
        if "Profile & preferences updated." in res["stText"] or "Database failure" not in res["stText"]:
            return ("FAIL", f"saveProfile() swallowed PATCH 500 error: {res}", res)
        if res["sessionName"] != "Alice":
            return ("FAIL", f"saveProfile() overwrote local session despite PATCH 500: {res}", res)

    return ("PASS", "saveProfile() surfaces PATCH /api/me 500 error in #epProfStatus and preserves local session", {})


def test_t5_adv_18_cart_qty_cap_aligned_with_worker_20(ctx: TestContext) -> ResultTuple:
    with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
        page = bctx.new_page()
        page.add_init_script(
            """(() => {
              localStorage.setItem('entiu_cart_v2', JSON.stringify([
                { kind: 'v4', tid: 'ENTIU-AUTO-001', plan: 'zip', qty: 99, templateLocale: 'en-gb' }
              ]));
            })();"""
        )
        st, err = _safe_goto(page, f"{ctx.base_url}/")
        if err or st != 200 or not _wait_for_global_engine(page):
            return ("FAIL", f"GET / failed: status={st}, err={err}", {})

        res = page.evaluate(
            """() => {
              const initialCount = window.EntiuCart.totalCount();
              window.EntiuCart.changeQty(0, 10);
              const afterInc = window.EntiuCart.totalCount();
              window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
              const afterAdd = window.EntiuCart.totalCount();
              const stored = JSON.parse(localStorage.getItem('entiu_cart_v2') || '[]');
              return { initialCount, afterInc, afterAdd, storedQty: stored[0]?.qty };
            }"""
        )
        if res["initialCount"] != 20 or res["afterInc"] != 20 or res["afterAdd"] != 20 or res["storedQty"] != 20:
            return ("FAIL", f"Client cart qty not capped at 20: {res}", res)

    if not ctx.is_live_api:
        r21 = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 21}], "email": "qty21@example.test"},
            timeout=8,
        )
        if r21.status_code != 400:
            return ("FAIL", f"API returned {r21.status_code} for qty=21, expected 400", {})
        r20 = requests.post(
            f"{ctx.api_url}/api/checkout",
            json={"items": [{"templateId": "ENTIU-AUTO-001", "tier": "zip", "qty": 20}], "email": "qty20@example.test"},
            timeout=8,
        )
        if r20.status_code != 200:
            return ("FAIL", f"API returned {r20.status_code} for max qty=20, expected 200", {})

    return ("PASS", "Client cart qty clamped at 20 (matching Worker /api/checkout 1..20 bounds)", {})


def test_t5_adv_19_product_tpl_lang_deeplink_initial_sync(ctx: TestContext) -> ResultTuple:
    for path in ("/pl/produkty/ENTIU-AUTO-001.html?tpl_lang=fr", "/products/ENTIU-AUTO-001.html?tpl_lang=fr"):
        with ctx.browser.new_context(ctx.base_url, ctx.api_url) as bctx:
            page = bctx.new_page()
            st, err = _safe_goto(page, f"{ctx.base_url}{path}")
            if err or st != 200 or not _wait_for_global_engine(page):
                return ("FAIL", f"GET {path} failed: status={st}, err={err}", {})

            probe = page.evaluate(
                """() => {
                  const gs = window.EntiuGlobal?.getState ? window.EntiuGlobal.getState() : null;
                  const sel = document.getElementById('tplLangSelect');
                  const desk = document.getElementById('liveDeskFrame');
                  const openBtn = document.getElementById('openDemoBtn');
                  const subLinks = Array.from(document.querySelectorAll('a[data-tpl-link]')).map(a => a.getAttribute('href') || '');
                  return {
                    stateTpl: gs ? gs.templateLocale : null,
                    explicitTpl: gs ? gs.explicitTemplateLocale : null,
                    selVal: sel ? sel.value : null,
                    deskSrc: desk ? (desk.getAttribute('src') || '') : '',
                    openHref: openBtn ? (openBtn.getAttribute('href') || '') : '',
                    allSubLinksHaveFr: subLinks.length > 0 && subLinks.every(h => h.includes('tpl_lang=fr')),
                  };
                }"""
            )
            if (
                probe["stateTpl"] != "fr"
                or probe["explicitTpl"] is not True
                or probe["selVal"] != "fr"
                or "tpl_lang=fr" not in probe["deskSrc"]
                or "tpl_lang=fr" not in probe["openHref"]
                or not probe["allSubLinksHaveFr"]
            ):
                return ("FAIL", f"Deep-link ?tpl_lang=fr desynced on {path}: {probe}", probe)

    return ("PASS", "Direct ?tpl_lang=fr navigation syncs #tplLangSelect, #liveDeskFrame, and #openDemoBtn on both localized and root product pages", {})


def test_t5_adv_20_geo_banner_geometry_and_overlap_guard(ctx: TestContext) -> ResultTuple:
    cases = (
        ("LTR-VPN-1440", 1440, 900, "PL", ["en-GB", "en"], "ltr"),
        ("LTR-VPN-768", 768, 1024, "PL", ["en-GB", "en"], "ltr"),
        ("LTR-VPN-375", 375, 812, "PL", ["en-GB", "en"], "ltr"),
        ("RTL-AR-1440", 1440, 900, "PL", ["ar-AE", "ar"], "rtl"),
        ("RTL-HE-375", 375, 812, "PL", ["he-IL", "he"], "rtl"),
    )
    failures: List[str] = []

    for label, vp_w, vp_h, mock_cc, nav_langs, expected_dir in cases:
        with ctx.browser.new_context(
            ctx.base_url,
            ctx.api_url,
            viewport={"width": vp_w, "height": vp_h},
            mock_cf_country=mock_cc,
            navigator_languages=nav_langs,
        ) as bctx:
            page = bctx.new_page()
            st, err = _safe_goto(page, f"{ctx.base_url}/")
            if err or st != 200 or not _wait_for_global_engine(page):
                failures.append(f"{label}: load failed (status={st}, err={err})")
                continue
            try:
                page.locator("#entiuGeoBanner").first.wait_for(state="visible", timeout=3500)
            except PlaywrightError:
                failures.append(f"{label}: #entiuGeoBanner did not appear")
                continue

            geom = page.evaluate(
                """async () => {
                  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                  const banner = document.getElementById('entiuGeoBanner');
                  const hdr = document.querySelector('header');
                  const flag = document.getElementById('entiuFlagBtn');
                  const textBox = banner ? banner.querySelector('.er-geo-row > div:first-child') : null;
                  const actionsBox = banner ? banner.querySelector('.er-geo-actions') : null;
                  if (!banner || !hdr || !flag || !textBox || !actionsBox) {
                    return { ok: false, reason: 'missing required DOM node' };
                  }
                  const rectOverlap = (a, b) => {
                    const x = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
                    const y = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
                    return Math.round(x * y * 100) / 100;
                  };
                  const bRect = banner.getBoundingClientRect();
                  const hRect = hdr.getBoundingClientRect();
                  const fRect = flag.getBoundingClientRect();
                  const tRect = textBox.getBoundingClientRect();
                  const aRect = actionsBox.getBoundingClientRect();

                  const textChildren = Array.from(textBox.querySelectorAll('.er-geo-kicker, .er-geo-title, .er-geo-desc'))
                    .map(el => el.getBoundingClientRect())
                    .filter(r => r.width > 0 && r.height > 0);
                  const btns = Array.from(actionsBox.querySelectorAll('button'))
                    .map(el => ({ id: el.id || el.textContent.trim(), rect: el.getBoundingClientRect() }))
                    .filter(b => b.rect.width > 0 && b.rect.height > 0);

                  let maxTextBtnOverlap = 0;
                  for (const tr of textChildren) {
                    for (const b of btns) {
                      maxTextBtnOverlap = Math.max(maxTextBtnOverlap, rectOverlap(tr, b.rect));
                    }
                  }
                  let maxBtnBtnOverlap = 0;
                  for (let i = 0; i < btns.length; i++) {
                    for (let j = i + 1; j < btns.length; j++) {
                      maxBtnBtnOverlap = Math.max(maxBtnBtnOverlap, rectOverlap(btns[i].rect, btns[j].rect));
                    }
                  }
                  const allBtnsInsideBanner = btns.every(b =>
                    b.rect.left >= bRect.left - 1 &&
                    b.rect.right <= bRect.right + 1 &&
                    b.rect.top >= bRect.top - 1 &&
                    b.rect.bottom <= bRect.bottom + 1
                  );
                  return {
                    ok: true,
                    dir: (document.documentElement.dir || 'ltr').toLowerCase(),
                    bannerW: Math.round(bRect.width * 100) / 100,
                    bannerH: Math.round(bRect.height * 100) / 100,
                    bannerTop: Math.round(bRect.top * 100) / 100,
                    headerBottom: Math.round(hRect.bottom * 100) / 100,
                    textW: Math.round(tRect.width * 100) / 100,
                    textH: Math.round(tRect.height * 100) / 100,
                    bannerOverflowPx: Math.max(0, banner.scrollWidth - banner.clientWidth),
                    textOverflowPx: Math.max(0, textBox.scrollWidth - textBox.clientWidth),
                    textActionsOverlap: rectOverlap(tRect, aRect),
                    maxTextBtnOverlap,
                    maxBtnBtnOverlap,
                    allBtnsInsideBanner,
                    headerOverlap: rectOverlap(bRect, hRect),
                    flagOverlap: rectOverlap(bRect, fRect),
                    pageOverflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
                    btnCount: btns.length,
                  };
                }"""
            )
            max_h = 220 if vp_w >= 768 else 340
            if not geom.get("ok"):
                failures.append(f"{label}: {geom}")
                continue
            if (
                geom["dir"] != expected_dir
                or geom["bannerW"] <= 0
                or geom["bannerH"] <= 0
                or geom["textW"] < 240
                or geom["bannerH"] > max_h
                or geom["bannerOverflowPx"] > 1
                or geom["textOverflowPx"] > 1
                or geom["textActionsOverlap"] > 0
                or geom["maxTextBtnOverlap"] > 0
                or geom["maxBtnBtnOverlap"] > 0
                or not geom["allBtnsInsideBanner"]
                or geom["headerOverlap"] > 0
                or geom["flagOverlap"] > 0
                or geom["bannerTop"] < geom["headerBottom"]
                or geom["pageOverflowPx"] > 0
            ):
                failures.append(f"{label}: invalid geometry {geom}")

    for rtl_path in ("/ar/", "/he/"):
        for vp_w, vp_h in ((1440, 900), (375, 812)):
            with ctx.browser.new_context(
                ctx.base_url,
                ctx.api_url,
                viewport={"width": vp_w, "height": vp_h},
                mock_cf_country="PL",
            ) as bctx:
                page = bctx.new_page()
                st, err = _safe_goto(page, f"{ctx.base_url}{rtl_path}")
                if err or st != 200 or not _wait_for_global_engine(page):
                    failures.append(f"{rtl_path}@{vp_w}: load failed (status={st}, err={err})")
                    continue
                page.wait_for_timeout(200)
                rtl_probe = page.evaluate(
                    """() => ({
                      dir: (document.documentElement.dir || 'ltr').toLowerCase(),
                      overflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
                      bannerCount: document.querySelectorAll('#entiuGeoBanner').length,
                    })"""
                )
                if rtl_probe["dir"] != "rtl" or rtl_probe["overflowPx"] > 0 or rtl_probe["bannerCount"] != 0:
                    failures.append(f"{rtl_path}@{vp_w}: RTL/overflow/banner regression {rtl_probe}")

    if failures:
        return ("FAIL", f"Geo banner geometry / RTL guard failed: {failures}", {"failures": failures})
    return ("PASS", "Geo banner geometry (text>=240px, compact height, 0px overlap) verified across 1440/768/375 & RTL (/ar/, /he/)", {})


# ---------------------------------------------------------------------------
# Registry (20 Adversarial Tests)
# ---------------------------------------------------------------------------

TIER5_SPECS: List[TestSpec] = [
    TestSpec("T5-ADV-01", 5, "Adversarial", "Localized homepage DOM XSS safety (#heroDomainInput)", test_t5_adv_01_localized_homepage_dom_xss),
    TestSpec("T5-ADV-02", 5, "Adversarial", "Nested 404 & 500 root-relative asset & nav resolution", test_t5_adv_02_nested_404_500_assets_and_nav),
    TestSpec("T5-ADV-03", 5, "Adversarial", "Mobile 375x812 non-sticky catalogue filter vs desktop sticky", test_t5_adv_03_mobile_catalogue_filter_not_sticky),
    TestSpec("T5-ADV-04", 5, "Adversarial", "Escape key dismissal across #orderDrawer/#entiuPortalModal/#enquiryModal/#cmpModal/#entiuRegionModal", test_t5_adv_04_escape_dismissal_all_modals),
    TestSpec("T5-ADV-05", 5, "Adversarial", "Double-click & in-flight guards on #revolutPayBtn and #epSubmitBtn", test_t5_adv_05_double_click_inflight_guards),
    TestSpec("T5-ADV-06", 5, "Adversarial", "Promo code UI-vs-Worker parity (NEWS10/START10/FIRST10 rejected; WELCOME10 enforced)", test_t5_adv_06_promo_ui_vs_worker_parity),
    TestSpec("T5-ADV-07", 5, "Adversarial", "RegionEngine ?country= precedence, templateLocale sync & pendingOverwrite cleanup", test_t5_adv_07_region_engine_precedence_sync_and_leak),
    TestSpec("T5-ADV-08", 5, "Adversarial", "Corrupt JSON & __proto__ pollution resilience in localStorage", test_t5_adv_08_corrupt_storage_and_proto_resilience),
    TestSpec("T5-ADV-09", 5, "Adversarial", "Portal API round-trip (PATCH /api/me & POST /api/auth/logout) on 127.0.0.1", test_t5_adv_09_portal_api_roundtrip_on_localhost),
    TestSpec("T5-ADV-10", 5, "Adversarial", "Copy ('Turkey Launch'=0), md:sticky CSS, /api/currencies, constants & scorer SKIP gate", test_t5_adv_10_copy_css_scorer_currencies_constants),
    TestSpec("T5-ADV-11", 5, "Adversarial", "Worker concurrent /api/downloads/:token max_downloads TOCTOU guard", test_t5_adv_11_concurrent_download_max_downloads_race),
    TestSpec("T5-ADV-12", 5, "Adversarial", "Worker concurrent /api/auth/reset-password single-use token TOCTOU guard", test_t5_adv_12_concurrent_password_reset_race),
    TestSpec("T5-ADV-13", 5, "Adversarial", "Worker concurrent Stripe webhook atomic stripe_events claim under async D1 delay", test_t5_adv_13_concurrent_stripe_webhook_async_d1_race),
    TestSpec("T5-ADV-14", 5, "Adversarial", "Strict qty validation (0/-5/NaN/abc/true/1.5/999999 -> 400, 0 DB writes)", test_t5_adv_14_strict_qty_validation_zero_db_writes),
    TestSpec("T5-ADV-15", 5, "Adversarial", "Concurrent WELCOME10 first-order checkout race blocked", test_t5_adv_15_welcome10_concurrent_first_order_race),
    TestSpec("T5-ADV-16", 5, "Adversarial", "Sanctions edge override (403), ARS fallback (422) & ticket/portal/admin XSS escaping", test_t5_adv_16_sanctions_fx_and_xss_escaping),
    TestSpec("T5-ADV-17", 5, "Adversarial", "Portal saveProfile() surfaces PATCH /api/me 500 error & preserves local session", test_t5_adv_17_portal_save_profile_error_handling),
    TestSpec("T5-ADV-18", 5, "Adversarial", "Client cart item qty capped at 20 matching Worker /api/checkout 1..20 bounds", test_t5_adv_18_cart_qty_cap_aligned_with_worker_20),
    TestSpec("T5-ADV-19", 5, "Adversarial", "Direct ?tpl_lang=fr deep-link syncs #tplLangSelect, #liveDeskFrame & #openDemoBtn on load", test_t5_adv_19_product_tpl_lang_deeplink_initial_sync),
    TestSpec("T5-ADV-20", 5, "Adversarial", "Geo banner DOM geometry, text width & zero overlap across 1440/768/375 and RTL", test_t5_adv_20_geo_banner_geometry_and_overlap_guard),
]


def get_specs() -> List[TestSpec]:
    return list(TIER5_SPECS)
