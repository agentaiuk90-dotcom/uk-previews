#!/usr/bin/env python3
"""
Automated Desktop / Tablet / Mobile Screenshot Capture Helper for ENTIU GLOBAL 4.2.

Captures 6 key scenes across 3 viewports (18 targets):
  - desktop (1440x900)
  - tablet  (768x1024)
  - mobile  (375x812)

Scenes:
  1. geo_banner
  2. header_flag
  3. region_modal_open
  4. region_modal_search
  5. localized_pl_cart
  6. localized_ar_rtl_cart

Emits `screenshots_manifest.json` with exact viewport dimensions, overflow_px,
dir, and honest `captured: false` + `reason` whenever pre-M4 selectors/pages
are not yet present (never crashes and never fakes `captured: true`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from playwright.sync_api import Error as PlaywrightError, Page

_THIS_FILE = Path(__file__).resolve()
_REPO_ROOT = _THIS_FILE.parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tests.e2e_global_42.harness import BrowserHarness, TestContext, check_horizontal_overflow
from tests.e2e_global_42.local_servers import MockWorkerApiServer, StaticStorefrontServer

VIEWPORTS: List[Tuple[str, int, int]] = [
    ("desktop", 1440, 900),
    ("tablet", 768, 1024),
    ("mobile", 375, 812),
]

SCENES: Tuple[str, ...] = (
    "geo_banner",
    "header_flag",
    "region_modal_open",
    "region_modal_search",
    "localized_pl_cart",
    "localized_ar_rtl_cart",
)


def _safe_goto(page: Page, url: str) -> Tuple[Optional[int], Optional[str]]:
    try:
        resp = page.goto(url, wait_until="domcontentloaded")
        return (resp.status if resp else None, None)
    except PlaywrightError as exc:
        return (None, str(exc))


def _wait_engine(page: Page, timeout_ms: int = 3000) -> bool:
    try:
        page.wait_for_function(
            "() => Boolean(window.EntiuGlobal && window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady())",
            timeout=timeout_ms,
        )
        return True
    except PlaywrightError:
        return False


def _wait_vis(page: Page, selector: str, timeout_ms: int = 2500) -> bool:
    try:
        page.locator(selector).first.wait_for(state="visible", timeout=timeout_ms)
        return True
    except PlaywrightError:
        return False


def _capture_scene_for_viewport(
    *,
    scene: str,
    vp_name: str,
    width: int,
    height: int,
    base_url: str,
    api_url: str,
    browser: BrowserHarness,
    out_dir: Path,
    mock_country: str,
) -> Dict[str, Any]:
    entry_id = f"{scene}_{vp_name}"
    target_path = "/"
    mock_cc = mock_country if scene == "geo_banner" else "GB"
    selector_checked = "#entiuFlagBtn"

    if scene == "geo_banner":
        target_path = "/"
        selector_checked = "#entiuGeoBanner"
    elif scene == "header_flag":
        target_path = "/"
        selector_checked = "#entiuFlagBtn"
    elif scene == "region_modal_open":
        target_path = "/"
        selector_checked = "#entiuRegionModal.open"
    elif scene == "region_modal_search":
        target_path = "/"
        selector_checked = "#entiuRegionModal.open .er-card[data-country='PL']"
    elif scene == "localized_pl_cart":
        target_path = "/pl/"
        selector_checked = "#orderDrawer"
    elif scene == "localized_ar_rtl_cart":
        target_path = "/ar/"
        selector_checked = "#orderDrawer"

    url = f"{base_url.rstrip('/')}{target_path}"
    entry: Dict[str, Any] = {
        "id": entry_id,
        "scene": scene,
        "viewport": vp_name,
        "width": width,
        "height": height,
        "url": url,
        "status_code": None,
        "captured": False,
        "file": None,
        "debug_file": None,
        "selector_checked": selector_checked,
        "selector_present": False,
        "dir": "ltr",
        "overflow_px": None,
        "reason": "",
    }

    with browser.new_context(
        base_url,
        api_url,
        viewport={"width": width, "height": height},
        mock_cf_country=mock_cc,
    ) as bctx:
        page = bctx.new_page()
        st, err = _safe_goto(page, url)
        entry["status_code"] = st
        if err or st is None or st >= 400:
            entry["reason"] = f"Navigation failed: HTTP {st} ({err or 'error'})"
            return entry

        _wait_engine(page, timeout_ms=2500)
        page.wait_for_timeout(200)
        entry["dir"] = page.evaluate("() => (document.documentElement.dir || 'ltr').toLowerCase()")

        if scene == "geo_banner":
            present = _wait_vis(page, "#entiuGeoBanner", timeout_ms=3000)
            entry["selector_present"] = present
            if not present:
                entry["reason"] = "#entiuGeoBanner not visible on /"
                return entry

        elif scene == "header_flag":
            # Ensure first-entry geo banner is dismissed so header_flag captures a clean header state
            # (both locally and against live /api/geo where Cloudflare ignores X-Mock-CF-Country).
            try:
                page.locator("#entiuGeoBanner").first.wait_for(state="visible", timeout=500)
            except PlaywrightError:
                pass
            dismiss_btn = page.locator("#erGeoDismissBtn").first
            if dismiss_btn.count() > 0 and dismiss_btn.is_visible():
                dismiss_btn.click()
            page.evaluate("() => window.EntiuGlobal?.dismissGeoBanner?.()")
            try:
                page.wait_for_function("() => !document.getElementById('entiuGeoBanner')", timeout=3000)
            except PlaywrightError:
                entry["reason"] = "#entiuGeoBanner remained in DOM after dismissal in header_flag scene"
                return entry
            page.wait_for_timeout(150)
            if page.locator("#entiuGeoBanner").count() != 0:
                entry["reason"] = "#entiuGeoBanner count != 0 after dismissal in header_flag scene"
                return entry

            present = _wait_vis(page, "#entiuFlagBtn", timeout_ms=2500)
            if present and vp_name == "mobile":
                outside_drawer = page.evaluate(
                    """() => {
                      const btn = document.getElementById('entiuFlagBtn');
                      const dr = document.getElementById('mobileNavDrawer');
                      return Boolean(btn && !(dr && dr.contains(btn)));
                    }"""
                )
                present = bool(outside_drawer)
            entry["selector_present"] = present
            if not present:
                entry["reason"] = "#entiuFlagBtn missing or hidden inside mobile hamburger"
                return entry

        elif scene == "region_modal_open":
            if not _wait_vis(page, "#entiuFlagBtn", timeout_ms=2500):
                entry["reason"] = "#entiuFlagBtn not available to open modal"
                return entry
            page.evaluate("() => window.EntiuGlobal?.dismissGeoBanner?.()")
            try:
                page.locator("#entiuFlagBtn").click(timeout=3500)
            except PlaywrightError as exc:
                entry["reason"] = f"Failed clicking #entiuFlagBtn: {exc}"
                return entry
            present = _wait_vis(page, "#entiuRegionModal.open", timeout_ms=2500)
            entry["selector_present"] = present
            if not present:
                entry["reason"] = "#entiuRegionModal.open did not become visible"
                return entry

        elif scene == "region_modal_search":
            if not _wait_vis(page, "#entiuFlagBtn", timeout_ms=2500):
                entry["reason"] = "#entiuFlagBtn not available to open modal"
                return entry
            page.evaluate("() => window.EntiuGlobal?.dismissGeoBanner?.()")
            try:
                page.locator("#entiuFlagBtn").click(timeout=3500)
            except PlaywrightError as exc:
                entry["reason"] = f"Failed clicking #entiuFlagBtn: {exc}"
                return entry
            if not _wait_vis(page, "#entiuRegionModal.open #erCountrySearch", timeout_ms=2500):
                entry["reason"] = "#erCountrySearch not visible"
                return entry
            page.locator("#erCountrySearch").fill("Pol")
            page.wait_for_timeout(150)
            present = page.locator("#entiuRegionModal.open .er-card[data-country='PL']").count() > 0
            entry["selector_present"] = present
            if not present:
                entry["reason"] = "Country search 'Pol' did not render PL card"
                return entry

        elif scene in ("localized_pl_cart", "localized_ar_rtl_cart"):
            has_cart = page.evaluate("() => Boolean(window.EntiuCart && window.EntiuGlobal)")
            if not has_cart:
                ov, _, _ = check_horizontal_overflow(page, width, height)
                entry["overflow_px"] = ov
                dbg_name = f"debug_{entry_id}.png"
                page.screenshot(path=str(out_dir / dbg_name), full_page=False)
                entry["debug_file"] = dbg_name
                entry["selector_present"] = False
                entry["reason"] = f"{target_path} lacks window.EntiuCart / window.EntiuGlobal (pre-M4 localized tree incomplete)"
                return entry

            if scene == "localized_ar_rtl_cart" and entry["dir"] != "rtl":
                ov, _, _ = check_horizontal_overflow(page, width, height)
                entry["overflow_px"] = ov
                dbg_name = f"debug_{entry_id}.png"
                page.screenshot(path=str(out_dir / dbg_name), full_page=False)
                entry["debug_file"] = dbg_name
                entry["selector_present"] = False
                entry["reason"] = f"/ar/ has dir={entry['dir']!r}, expected 'rtl'"
                return entry

            page.evaluate(
                """() => {
                  window.EntiuCart.clear();
                  window.EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                  window.EntiuCart.open();
                }"""
            )
            present = _wait_vis(page, "#orderDrawer", timeout_ms=2500)
            entry["selector_present"] = present
            if not present:
                ov, _, _ = check_horizontal_overflow(page, width, height)
                entry["overflow_px"] = ov
                dbg_name = f"debug_{entry_id}.png"
                page.screenshot(path=str(out_dir / dbg_name), full_page=False)
                entry["debug_file"] = dbg_name
                entry["reason"] = f"#orderDrawer did not open on {target_path}"
                return entry

        ov, _, _ = check_horizontal_overflow(page, width, height)
        entry["overflow_px"] = ov

        filename = f"{entry_id}.png"
        out_file = out_dir / filename
        page.screenshot(path=str(out_file), full_page=False)
        entry["sha256"] = hashlib.sha256(out_file.read_bytes()).hexdigest()
        entry["captured"] = True
        entry["file"] = filename
        entry["reason"] = "OK"
        return entry


def capture_all_screenshots(
    *,
    base_url: Optional[str] = None,
    api_url: Optional[str] = None,
    out_dir: str | Path = "docs/screenshots",
    ctx: Optional[TestContext] = None,
    browser: Optional[BrowserHarness] = None,
    timeout_ms: int = 12000,
    mock_country: str = "PL",
    strict: bool = False,
) -> Dict[str, Any]:
    """Capture all 6 scenes x 3 viewports and write screenshots_manifest.json."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    resolved_base = ctx.base_url if ctx else base_url
    resolved_api = ctx.api_url if ctx else api_url
    resolved_browser = ctx.browser if ctx else browser

    entries: List[Dict[str, Any]] = []
    with ExitStack() as stack:
        if not resolved_base:
            srv = StaticStorefrontServer(_REPO_ROOT)
            resolved_base, _ = stack.enter_context(srv)
        if not resolved_api:
            api_srv = MockWorkerApiServer(allowed_origins=[resolved_base])
            resolved_api, _ = stack.enter_context(api_srv)
        if resolved_browser is None:
            resolved_browser = stack.enter_context(BrowserHarness(timeout_ms=timeout_ms))

        for scene in SCENES:
            for vp_name, w, h in VIEWPORTS:
                entry = _capture_scene_for_viewport(
                    scene=scene,
                    vp_name=vp_name,
                    width=w,
                    height=h,
                    base_url=resolved_base,
                    api_url=resolved_api,
                    browser=resolved_browser,
                    out_dir=out_path,
                    mock_country=mock_country,
                )
                entries.append(entry)

    by_id = {e["id"]: e for e in entries}
    duplicate_header_geo_pairs: List[str] = []
    for vp_name, _, _ in VIEWPORTS:
        geo_entry = by_id.get(f"geo_banner_{vp_name}")
        hdr_entry = by_id.get(f"header_flag_{vp_name}")
        if (
            geo_entry
            and hdr_entry
            and geo_entry.get("captured")
            and hdr_entry.get("captured")
            and geo_entry.get("sha256")
            and geo_entry.get("sha256") == hdr_entry.get("sha256")
        ):
            duplicate_header_geo_pairs.append(vp_name)

    hash_check_ok = len(duplicate_header_geo_pairs) == 0
    captured_count = sum(1 for e in entries if e["captured"])
    incomplete_count = len(entries) - captured_count
    manifest: Dict[str, Any] = {
        "ok": incomplete_count == 0 and len(entries) > 0 and hash_check_ok,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": resolved_base,
        "api_url": resolved_api,
        "viewports": [{"name": n, "width": w, "height": h} for (n, w, h) in VIEWPORTS],
        "total_targets": len(entries),
        "captured_count": captured_count,
        "incomplete_count": incomplete_count,
        "duplicate_header_geo_pairs": duplicate_header_geo_pairs,
        "hash_check_ok": hash_check_ok,
        "strict": bool(strict),
        "entries": entries,
    }
    (out_path / "screenshots_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return manifest


def capture_screenshots(
    base_url: Optional[str],
    api_url: Optional[str],
    out_dir: str | Path,
    *,
    browser: Optional[BrowserHarness] = None,
    timeout_ms: int = 12000,
    mock_country: str = "PL",
) -> Dict[str, Any]:
    """Compatibility wrapper matching Explorer 2 signature."""
    return capture_all_screenshots(
        base_url=base_url,
        api_url=api_url,
        out_dir=out_dir,
        browser=browser,
        timeout_ms=timeout_ms,
        mock_country=mock_country,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="ENTIU GLOBAL 4.2 Screenshot Capture Helper")
    parser.add_argument("--base-url", default=None, help="Target storefront URL (default: ephemeral StaticStorefrontServer)")
    parser.add_argument("--api-url", default=None, help="Target Worker API URL (default: ephemeral MockWorkerApiServer)")
    parser.add_argument("--out-dir", default="docs/screenshots", help="Output directory for PNGs and manifest")
    parser.add_argument("--timeout-ms", type=int, default=12000, help="Playwright timeout in ms")
    parser.add_argument("--mock-country", default="PL", help="Default mock CF-IPCountry for geo_banner scene")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any scene/viewport is incomplete or header_flag collides with geo_banner SHA-256")
    args = parser.parse_args(argv)

    manifest = capture_all_screenshots(
        base_url=args.base_url,
        api_url=args.api_url,
        out_dir=args.out_dir,
        timeout_ms=args.timeout_ms,
        mock_country=args.mock_country,
        strict=args.strict,
    )
    print(
        f"Screenshots complete: {manifest['captured_count']}/{manifest['total_targets']} captured, "
        f"{manifest['incomplete_count']} incomplete, hash_check_ok={manifest['hash_check_ok']} "
        f"-> {Path(args.out_dir) / 'screenshots_manifest.json'}"
    )
    if args.strict and not manifest["ok"]:
        print(
            f"[STRICT FAIL] incomplete={manifest['incomplete_count']}, "
            f"duplicate_header_geo_pairs={manifest['duplicate_header_geo_pairs']}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
