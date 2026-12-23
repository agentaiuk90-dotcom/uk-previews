"""
Playwright browser harness, network route proxy, collectors, and SuiteRunner
for ENTIU GLOBAL 4.2 E2E tests.
"""

from __future__ import annotations

import json
import sys
import time
import traceback
import urllib.parse
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import requests
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Error as PlaywrightError,
    Page,
    Playwright,
    Route,
    sync_playwright,
)

EXTERNAL_TOLERATED_HOSTS = (
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "images.unsplash.com",
    "cdn.tailwindcss.com",
    "rdap.nominet.uk",
    "buy.stripe.com",
    "checkout.stripe.com",
    "api.stripe.com",
)

WORKER_HOSTS = (
    "entiu-global-api.agentaiuk90.workers.dev",
    "entiu-checkout.agentaiuk90.workers.dev",
)


@dataclass
class TestResult:
    id: str
    tier: int
    feature: str
    name: str
    status: str  # PASS | FAIL | SKIP | ERROR | NOT_RUN
    detail: str = ""
    duration_ms: float = 0.0
    evidence: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TestSpec:
    id: str
    tier: int
    feature: str
    name: str
    fn: Callable[["TestContext"], Tuple[str, str, Dict[str, Any]]]


@dataclass
class TestContext:
    repo_root: Path
    base_url: str
    api_url: str
    browser: "BrowserHarness"
    mock_api: Any = None
    timeout_ms: int = 12000
    is_live_api: bool = False


class ManagedBrowserContext:
    """Wrapper around Playwright BrowserContext with error & API collectors."""

    def __init__(
        self,
        context: BrowserContext,
        base_url: str,
        api_url: str,
        mock_cf_country: Optional[str] = None,
        block_external: bool = True,
        fail_api_geo: bool = False,
        timeout_ms: int = 12000,
    ) -> None:
        self.context = context
        self.base_url = base_url.rstrip("/")
        self.api_url = api_url.rstrip("/")
        self.mock_cf_country = mock_cf_country
        self.block_external = block_external
        self.fail_api_geo = fail_api_geo
        self.timeout_ms = timeout_ms
        self.console_errors: List[str] = []
        self.page_errors: List[str] = []
        self.local_http_errors: List[Dict[str, Any]] = []
        self.external_blocked: List[str] = []
        self.api_calls: List[Dict[str, Any]] = []
        self._install_routes()

    def _is_local_api(self) -> bool:
        parsed = urllib.parse.urlsplit(self.api_url)
        return (parsed.hostname or "").lower() in ("127.0.0.1", "localhost")

    def _install_routes(self) -> None:
        def _handle_route(route: Route) -> None:
            req = route.request
            url = req.url
            parsed = urllib.parse.urlsplit(url)
            host = (parsed.hostname or "").lower()

            # 1. Intercept Worker API hosts when running against local/mock API
            if host in WORKER_HOSTS:
                target_base = self.api_url
                path_q = parsed.path + (f"?{parsed.query}" if parsed.query else "")
                origin_hdr = req.headers.get("origin") or self.base_url

                if req.method.upper() == "OPTIONS":
                    route.fulfill(
                        status=204,
                        headers={
                            "Access-Control-Allow-Origin": origin_hdr,
                            "Access-Control-Allow-Credentials": "true",
                            "Access-Control-Allow-Methods": "GET, POST, PATCH, DELETE, OPTIONS",
                            "Access-Control-Allow-Headers": (
                                "Content-Type, Authorization, X-MFA-Verified, "
                                "X-MFA-Code, X-Mock-CF-Country, CF-IPCountry"
                            ),
                        },
                        body="",
                    )
                    return

                if self.fail_api_geo and parsed.path == "/api/geo":
                    self.api_calls.append({"method": req.method, "url": url, "status": 500})
                    route.fulfill(
                        status=500,
                        headers={
                            "Content-Type": "application/json; charset=utf-8",
                            "Access-Control-Allow-Origin": origin_hdr,
                            "Access-Control-Allow-Credentials": "true",
                        },
                        body=json.dumps({"ok": False, "error": "Simulated /api/geo failure"}),
                    )
                    return

                if self._is_local_api():
                    fwd_headers: Dict[str, str] = {}
                    for k, v in req.headers.items():
                        kl = k.lower()
                        if kl in ("host", "content-length", "connection", "cookie"):
                            continue
                        fwd_headers[k] = v
                    fwd_headers.setdefault("Origin", origin_hdr)
                    if self.mock_cf_country and "x-mock-cf-country" not in {
                        k.lower() for k in fwd_headers
                    }:
                        fwd_headers["X-Mock-CF-Country"] = self.mock_cf_country

                    # Read cookies directly from Playwright's BrowserContext jar so
                    # context.clear_cookies() takes effect immediately (no shadow Session jar).
                    try:
                        pw_cookies = self.context.cookies([url])
                    except Exception:
                        pw_cookies = []
                    if pw_cookies:
                        fwd_headers["Cookie"] = "; ".join(
                            f"{c['name']}={c['value']}" for c in pw_cookies
                        )

                    body_bytes: Optional[bytes] = None
                    post_data = req.post_data_buffer
                    if post_data:
                        body_bytes = post_data

                    try:
                        resp = requests.request(
                            method=req.method,
                            url=target_base + path_q,
                            headers=fwd_headers,
                            data=body_bytes,
                            allow_redirects=False,
                            timeout=max(3.0, self.timeout_ms / 1000.0),
                        )
                        raw_set_cookies: List[str] = []
                        if hasattr(resp.raw, "headers") and hasattr(resp.raw.headers, "getlist"):
                            raw_set_cookies = list(resp.raw.headers.getlist("Set-Cookie"))
                        elif resp.headers.get("Set-Cookie"):
                            raw_set_cookies = [resp.headers["Set-Cookie"]]

                        for sc_hdr in raw_set_cookies:
                            sc = SimpleCookie()
                            sc.load(sc_hdr)
                            for c_name, morsel in sc.items():
                                max_age = str(morsel["max-age"] or "").strip()
                                if max_age == "0" or morsel.value == "":
                                    self.context.clear_cookies(name=c_name, domain=host)
                                else:
                                    c_path = morsel["path"] or "/"
                                    is_https = parsed.scheme.lower() == "https"
                                    self.context.add_cookies(
                                        [
                                            {
                                                "name": c_name,
                                                "value": morsel.value,
                                                "domain": host,
                                                "path": c_path,
                                                "httpOnly": bool(morsel["httponly"]),
                                                "secure": is_https,
                                                "sameSite": "None" if is_https else "Lax",
                                            }
                                        ]
                                    )

                        resp_headers = {
                            k: v
                            for k, v in resp.headers.items()
                            if k.lower()
                            not in ("transfer-encoding", "content-encoding", "content-length", "set-cookie")
                        }
                        resp_headers["Access-Control-Allow-Origin"] = origin_hdr
                        resp_headers["Access-Control-Allow-Credentials"] = "true"
                        self.api_calls.append(
                            {
                                "method": req.method,
                                "url": url,
                                "forwarded_to": target_base + path_q,
                                "status": resp.status_code,
                            }
                        )
                        route.fulfill(
                            status=resp.status_code,
                            headers=resp_headers,
                            body=resp.content,
                        )
                    except Exception as exc:
                        route.fulfill(
                            status=502,
                            headers={
                                "Content-Type": "application/json; charset=utf-8",
                                "Access-Control-Allow-Origin": origin_hdr,
                                "Access-Control-Allow-Credentials": "true",
                            },
                            body=json.dumps({"ok": False, "error": str(exc)}),
                        )
                    return

            # 2. Tolerate / short-circuit external third-party hosts in local deterministic mode
            if self.block_external and any(
                host == ext or host.endswith("." + ext) for ext in EXTERNAL_TOLERATED_HOSTS
            ):
                self.external_blocked.append(url)
                if "fonts.googleapis.com" in host or "cdn.tailwindcss.com" in host:
                    route.fulfill(status=200, content_type="text/css; charset=utf-8", body="")
                else:
                    route.abort("blockedbyclient")
                return

            route.continue_()

        self.context.route("**/*", _handle_route)

    def new_page(self) -> Page:
        page = self.context.new_page()
        page.set_default_timeout(self.timeout_ms)
        page.set_default_navigation_timeout(self.timeout_ms)

        def _on_pageerror(err: Any) -> None:
            self.page_errors.append(str(err))

        def _on_console(msg: Any) -> None:
            if msg.type == "error":
                txt = msg.text or ""
                if any(ext in txt for ext in EXTERNAL_TOLERATED_HOSTS):
                    return
                if "ERR_BLOCKED_BY_CLIENT" in txt or "Failed to load resource: net::ERR_" in txt:
                    # Only ignore if caused by tolerated external hosts
                    loc_url = ""
                    try:
                        loc_url = (msg.location or {}).get("url", "")
                    except Exception:
                        loc_url = ""
                    if any(ext in loc_url for ext in EXTERNAL_TOLERATED_HOSTS):
                        return
                self.console_errors.append(txt)

        def _on_response(resp: Any) -> None:
            try:
                url = resp.url
                status = resp.status
                if status >= 400:
                    parsed = urllib.parse.urlsplit(url)
                    host = (parsed.hostname or "").lower()
                    if any(host == ext or host.endswith("." + ext) for ext in EXTERNAL_TOLERATED_HOSTS):
                        return
                    self.local_http_errors.append({"url": url, "status": status})
            except Exception:
                pass

        page.on("pageerror", _on_pageerror)
        page.on("console", _on_console)
        page.on("response", _on_response)
        return page

    def close(self) -> None:
        try:
            self.context.close()
        except Exception:
            pass

    def __enter__(self) -> "ManagedBrowserContext":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


class BrowserHarness:
    """Shared headless Chromium launcher for Playwright E2E tests."""

    def __init__(self, timeout_ms: int = 12000) -> None:
        self.timeout_ms = timeout_ms
        self._pw: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    def start(self) -> "BrowserHarness":
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        return self

    def stop(self) -> None:
        if self._browser is not None:
            try:
                self._browser.close()
            finally:
                self._browser = None
        if self._pw is not None:
            try:
                self._pw.stop()
            finally:
                self._pw = None

    def __enter__(self) -> "BrowserHarness":
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()

    def new_context(
        self,
        base_url: str,
        api_url: str,
        *,
        locale: str = "en-GB",
        viewport: Optional[Dict[str, int]] = None,
        mock_cf_country: Optional[str] = None,
        navigator_languages: Optional[Sequence[str]] = None,
        extra_headers: Optional[Dict[str, str]] = None,
        user_agent: Optional[str] = None,
        block_external: bool = True,
        fail_api_geo: bool = False,
    ) -> ManagedBrowserContext:
        if self._browser is None:
            raise RuntimeError("BrowserHarness is not started")
        vp = viewport or {"width": 1440, "height": 900}
        kwargs: Dict[str, Any] = {
            "locale": locale,
            "viewport": vp,
            "ignore_https_errors": True,
        }
        if extra_headers:
            kwargs["extra_http_headers"] = dict(extra_headers)
        if user_agent:
            kwargs["user_agent"] = user_agent
        ctx = self._browser.new_context(**kwargs)

        if navigator_languages:
            langs_json = json.dumps(list(navigator_languages))
            primary_json = json.dumps(str(navigator_languages[0]))
            ctx.add_init_script(
                f"""
                Object.defineProperty(navigator, 'languages', {{ get: () => {langs_json} }});
                Object.defineProperty(navigator, 'language', {{ get: () => {primary_json} }});
                """
            )

        return ManagedBrowserContext(
            context=ctx,
            base_url=base_url,
            api_url=api_url,
            mock_cf_country=mock_cf_country,
            block_external=block_external,
            fail_api_geo=fail_api_geo,
            timeout_ms=self.timeout_ms,
        )


def check_horizontal_overflow(
    page: Page, width: int, height: int = 812
) -> Tuple[int, int, int]:
    """Resize viewport and return (overflow_px, scroll_width, inner_width)."""
    page.set_viewport_size({"width": width, "height": height})
    page.wait_for_timeout(150)
    dims = page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
    )
    sw = int(dims["sw"])
    iw = int(dims["iw"])
    return (max(0, sw - iw), sw, iw)


class SuiteRunner:
    """Discovers and executes TestSpecs without requiring pytest."""

    def __init__(self, specs: Optional[Sequence[TestSpec]] = None) -> None:
        self._specs: List[TestSpec] = list(specs or [])

    def register(self, spec: TestSpec) -> None:
        self._specs.append(spec)

    def extend(self, specs: Sequence[TestSpec]) -> None:
        self._specs.extend(specs)

    def discover(self, tiers: Sequence[int]) -> List[TestSpec]:
        tier_set = set(tiers)
        return [s for s in self._specs if s.tier in tier_set]

    def run(
        self,
        tiers: Sequence[int],
        ctx: Optional[TestContext],
        *,
        dry_run: bool = False,
    ) -> List[TestResult]:
        selected = self.discover(tiers)
        results: List[TestResult] = []
        for spec in selected:
            if dry_run:
                results.append(
                    TestResult(
                        id=spec.id,
                        tier=spec.tier,
                        feature=spec.feature,
                        name=spec.name,
                        status="NOT_RUN",
                        detail="dry-run discovery only",
                        duration_ms=0.0,
                        evidence={},
                    )
                )
                continue

            if ctx is None:
                results.append(
                    TestResult(
                        id=spec.id,
                        tier=spec.tier,
                        feature=spec.feature,
                        name=spec.name,
                        status="ERROR",
                        detail="TestContext missing for live execution",
                    )
                )
                continue

            if ctx.mock_api is not None:
                ctx.mock_api.set_mock_country("GB")

            t0 = time.perf_counter()
            try:
                status, detail, evidence = spec.fn(ctx)
                if status not in ("PASS", "FAIL", "SKIP", "ERROR", "NOT_RUN"):
                    status = "ERROR"
                    detail = f"Invalid test return status: {status}"
            except AssertionError as exc:
                status = "FAIL"
                detail = str(exc) or "AssertionError"
                evidence = {}
            except PlaywrightError as exc:
                msg = str(exc)
                if "Page.evaluate:" in msg:
                    status = "FAIL"
                    detail = f"Target page JS exception: {msg.splitlines()[0]}"
                    evidence = {"playwright_error": msg}
                else:
                    status = "ERROR"
                    detail = f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=4)}"
                    evidence = {}
            except Exception as exc:
                status = "ERROR"
                detail = f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=4)}"
                evidence = {}
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            results.append(
                TestResult(
                    id=spec.id,
                    tier=spec.tier,
                    feature=spec.feature,
                    name=spec.name,
                    status=status,
                    detail=detail,
                    duration_ms=dt_ms,
                    evidence=evidence or {},
                )
            )
        return results

    @staticmethod
    def summarize(results: Sequence[TestResult]) -> Dict[str, Any]:
        counts = {"PASS": 0, "FAIL": 0, "SKIP": 0, "ERROR": 0, "NOT_RUN": 0}
        by_tier: Dict[int, Dict[str, int]] = {}
        by_feature: Dict[str, Dict[str, int]] = {}
        for r in results:
            counts[r.status] = counts.get(r.status, 0) + 1
            t_map = by_tier.setdefault(r.tier, {"PASS": 0, "FAIL": 0, "SKIP": 0, "ERROR": 0, "NOT_RUN": 0})
            t_map[r.status] = t_map.get(r.status, 0) + 1
            f_map = by_feature.setdefault(r.feature, {"PASS": 0, "FAIL": 0, "SKIP": 0, "ERROR": 0, "NOT_RUN": 0})
            f_map[r.status] = f_map.get(r.status, 0) + 1
        return {
            "total": len(results),
            "counts": counts,
            "by_tier": by_tier,
            "by_feature": by_feature,
            "total_duration_ms": round(sum(r.duration_ms for r in results), 2),
        }

    @staticmethod
    def print_summary(results: Sequence[TestResult], title: str = "ENTIU GLOBAL 4.2 E2E") -> None:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        summary = SuiteRunner.summarize(results)
        c = summary["counts"]
        print(
            f"\n=== {title} ===\n"
            f"Total: {summary['total']} | PASS: {c['PASS']} | FAIL: {c['FAIL']} | "
            f"SKIP: {c['SKIP']} | ERROR: {c['ERROR']} | NOT_RUN: {c['NOT_RUN']} | "
            f"Time: {summary['total_duration_ms']} ms"
        )
        for tier_id in sorted(summary["by_tier"].keys()):
            tc = summary["by_tier"][tier_id]
            print(
                f"  Tier {tier_id}: PASS={tc['PASS']} FAIL={tc['FAIL']} "
                f"SKIP={tc['SKIP']} ERROR={tc['ERROR']} NOT_RUN={tc['NOT_RUN']}"
            )
        failures = [r for r in results if r.status in ("FAIL", "ERROR")]
        if failures:
            print(f"\n--- Failures & Errors ({len(failures)}) ---")
            for r in failures[:40]:
                short_detail = r.detail.replace("\n", " ")[:180]
                print(f"  [{r.status}] {r.id} ({r.feature}): {short_detail}")
            if len(failures) > 40:
                print(f"  ... and {len(failures) - 40} more failures (see --report-json / --report-md).")

    @staticmethod
    def write_json(
        results: Sequence[TestResult],
        output_path: str | Path,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "meta": meta or {},
            "summary": SuiteRunner.summarize(results),
            "results": [asdict(r) for r in results],
        }
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    @staticmethod
    def write_markdown(
        results: Sequence[TestResult],
        output_path: str | Path,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        summary = SuiteRunner.summarize(results)
        c = summary["counts"]
        lines = [
            "# ENTIU GLOBAL 4.2 — E2E Test Report",
            "",
            f"- Generated: `{datetime.now(timezone.utc).isoformat()}`",
            f"- Base URL: `{(meta or {}).get('base_url', '')}`",
            f"- API URL: `{(meta or {}).get('api_url', '')}`",
            f"- Dry Run: `{(meta or {}).get('dry_run', False)}`",
            f"- Summary: **Total {summary['total']}** | PASS `{c['PASS']}` | FAIL `{c['FAIL']}` | SKIP `{c['SKIP']}` | ERROR `{c['ERROR']}` | NOT_RUN `{c['NOT_RUN']}`",
            "",
            "| ID | Tier | Feature | Name | Status | Duration (ms) | Detail |",
            "|---:|---:|---|---|---|---:|---|",
        ]
        for r in results:
            detail_clean = r.detail.replace("\n", " ").replace("|", "\\|")[:160]
            name_clean = r.name.replace("|", "\\|")
            lines.append(
                f"| `{r.id}` | {r.tier} | {r.feature} | {name_clean} | **{r.status}** | {r.duration_ms:.1f} | {detail_clean} |"
            )
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
