#!/usr/bin/env python3
"""
Unified CLI runner for the ENTIU GLOBAL 4.2 Opaque-Box E2E Test Suite.

Examples:
    python tests/e2e_global_42/run_e2e.py --tier 1 2 --dry-run
    python tests/e2e_global_42/run_e2e.py --tier 1 --report-json report_t1.json
    python tests/e2e_global_42/run_e2e.py --tier 1 2 --base-url https://entiu.store --api-url https://entiu-global-api.agentaiuk90.workers.dev
"""

from __future__ import annotations

import argparse
import sys
import urllib.parse
from contextlib import ExitStack
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

# Ensure repo root is on sys.path whether invoked as script or module
_THIS_FILE = Path(__file__).resolve()
_REPO_ROOT = _THIS_FILE.parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tests.e2e_global_42.capture_screenshots import capture_all_screenshots
from tests.e2e_global_42.harness import BrowserHarness, SuiteRunner, TestContext, TestResult
from tests.e2e_global_42.local_servers import MockWorkerApiServer, StaticStorefrontServer
from tests.e2e_global_42.scorer_96 import print_score_summary, score_results
from tests.e2e_global_42.test_tier1_features import TIER1_SPECS
from tests.e2e_global_42.test_tier2_boundaries import TIER2_SPECS
from tests.e2e_global_42.test_tier3_scenarios import TIER3_SPECS
from tests.e2e_global_42.test_tier4_journeys_matrix import TIER4_SPECS
from tests.e2e_global_42.test_tier5_adversarial import TIER5_SPECS


def _parse_tiers(raw_tiers: Sequence[str]) -> List[int]:
    tokens: List[str] = []
    for item in raw_tiers:
        for part in str(item).split(","):
            p = part.strip().lower()
            if p:
                tokens.append(p)
    if not tokens:
        return [1, 2]
    tiers: List[int] = []
    for tok in tokens:
        if tok == "all":
            for t in (1, 2, 3, 4, 5):
                if t not in tiers:
                    tiers.append(t)
        elif tok in ("1", "2", "3", "4", "5"):
            t = int(tok)
            if t not in tiers:
                tiers.append(t)
        else:
            raise ValueError(f"Unsupported --tier value: {tok!r} (expected 1, 2, 3, 4, 5, or all)")
    return tiers


def _is_live_api_url(api_url: str) -> bool:
    host = (urllib.parse.urlsplit(api_url).hostname or "").lower()
    return host not in ("127.0.0.1", "localhost", "::1")


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="ENTIU GLOBAL 4.2 Opaque-Box E2E Test Runner"
    )
    parser.add_argument(
        "--tier",
        "--tiers",
        dest="tier",
        nargs="+",
        default=["1", "2"],
        help="Tier(s) to run: 1, 2, 3, 4, 5, or all (supports '--tier 1 2' or '--tier 1,2')",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Target storefront URL. If omitted, starts ephemeral StaticStorefrontServer.",
    )
    parser.add_argument(
        "--api-url",
        default=None,
        help="Target Worker API URL. If omitted, starts ephemeral MockWorkerApiServer.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Discover tests, validate imports/syntax, emit NOT_RUN plan, exit 0.",
    )
    parser.add_argument("--report-json", default=None, help="Output JSON report path.")
    parser.add_argument("--report-md", default=None, help="Output Markdown report path.")
    parser.add_argument(
        "--score",
        action="store_true",
        help="Run independent 10-area 96/100 rubric scorer (scorer_96.py).",
    )
    parser.add_argument(
        "--screenshots-dir",
        default=None,
        help="Capture desktop/tablet/mobile screenshots via capture_screenshots.py.",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=12000,
        help="Default Playwright navigation/action timeout in milliseconds (default: 12000).",
    )
    args = parser.parse_args(argv)

    try:
        tiers = _parse_tiers(args.tier)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    runner = SuiteRunner()
    runner.extend(TIER1_SPECS)
    runner.extend(TIER2_SPECS)
    runner.extend(TIER3_SPECS)
    runner.extend(TIER4_SPECS)
    runner.extend(TIER5_SPECS)

    if args.dry_run:
        results = runner.run(tiers, None, dry_run=True)
        meta: Dict[str, Any] = {
            "base_url": args.base_url or "ephemeral://StaticStorefrontServer",
            "api_url": args.api_url or "ephemeral://MockWorkerApiServer",
            "tiers": tiers,
            "dry_run": True,
        }
        runner.print_summary(results, title="ENTIU GLOBAL 4.2 E2E (DRY RUN)")
        if args.score:
            score_report = score_results(results, meta=dict(meta), is_live_api=False)
            print_score_summary(score_report)
            meta["score"] = score_report
        if args.screenshots_dir:
            print(f"[INFO] --dry-run: skipping Playwright screenshot capture to {args.screenshots_dir}")
        if args.report_json:
            runner.write_json(results, args.report_json, meta=meta)
        if args.report_md:
            runner.write_markdown(results, args.report_md, meta=meta)
        return 0

    shot_manifest: Optional[Dict[str, Any]] = None
    screenshots_ok = True
    with ExitStack() as stack:
        if args.base_url:
            base_url = args.base_url.rstrip("/")
        else:
            static_srv = StaticStorefrontServer(_REPO_ROOT)
            base_url, _ = stack.enter_context(static_srv)

        mock_api: Optional[MockWorkerApiServer] = None
        if args.api_url:
            api_url = args.api_url.rstrip("/")
        else:
            mock_api = MockWorkerApiServer(allowed_origins=[base_url])
            api_url, _ = stack.enter_context(mock_api)

        browser = stack.enter_context(BrowserHarness(timeout_ms=args.timeout_ms))
        ctx = TestContext(
            repo_root=_REPO_ROOT,
            base_url=base_url,
            api_url=api_url,
            browser=browser,
            mock_api=mock_api,
            timeout_ms=args.timeout_ms,
            is_live_api=_is_live_api_url(api_url),
        )
        results: List[TestResult] = runner.run(tiers, ctx, dry_run=False)

        if args.screenshots_dir:
            shot_manifest = capture_all_screenshots(
                ctx=ctx,
                out_dir=Path(args.screenshots_dir),
                timeout_ms=args.timeout_ms,
            )
            screenshots_ok = bool(shot_manifest.get("ok"))

    live_api = _is_live_api_url(api_url)
    meta = {
        "base_url": base_url,
        "api_url": api_url,
        "tiers": tiers,
        "dry_run": False,
        "is_live_api": live_api,
    }
    if shot_manifest is not None:
        meta["screenshots"] = shot_manifest

    runner.print_summary(results)

    score_report: Optional[Dict[str, Any]] = None
    if args.score:
        score_report = score_results(results, meta=dict(meta), is_live_api=live_api)
        print_score_summary(score_report)
        meta["score"] = score_report

    if args.report_json:
        runner.write_json(results, args.report_json, meta=meta)
    if args.report_md:
        runner.write_markdown(results, args.report_md, meta=meta)

    summary = runner.summarize(results)
    counts = summary["counts"]
    all_passed = (
        summary["total"] > 0
        and counts["FAIL"] == 0
        and counts["ERROR"] == 0
        and counts["NOT_RUN"] == 0
        and (counts["PASS"] + counts["SKIP"] == summary["total"])
        and (counts["SKIP"] == 0 or live_api)
    )
    score_ok = True if score_report is None else bool(score_report.get("overall_passed"))
    shots_ok = True if not args.screenshots_dir else screenshots_ok
    return 0 if (all_passed and score_ok and shots_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
