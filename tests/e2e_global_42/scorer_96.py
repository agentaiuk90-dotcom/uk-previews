#!/usr/bin/env python3
"""
Independent 10-Area >= 96/100 Rubric Evaluator (Sekcja 22) for ENTIU GLOBAL 4.2.

Evaluates real TestResult outputs across Tiers 1-4 using:
  1. Deterministic tier weights (T1=1.0, T2=1.0, T3=1.5, T4=2.0)
  2. 5 Zero-Tolerance Hard Defect Gates (capping affected areas at <= 85.0)
  3. Missing-Tier Coverage Gate (cap = 25.0 * len(tiers_present))
  4. Anti-inflation rules (--dry-run NOT_RUN = 0.0/100; unexecuted checks = 0 credit)

Standalone CLI:
  python tests/e2e_global_42/scorer_96.py --input report.json [--out-json score.json] [--out-md score.md] [--threshold 96.0]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_THIS_FILE = Path(__file__).resolve()
_REPO_ROOT = _THIS_FILE.parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tests.e2e_global_42.constants import SEKCJA_22_AREAS
from tests.e2e_global_42.harness import TestResult

PASS_THRESHOLD: float = 96.0

TIER_WEIGHTS: Dict[int, float] = {
    1: 1.0,
    2: 1.0,
    3: 1.5,
    4: 2.0,
    5: 1.5,
}

# Exact mapping of all Tier 1-4 test IDs to Sekcja 22 Areas (A01..A10)
TEST_TO_AREAS: Dict[str, Tuple[str, ...]] = {
    # Tier 1: F01 (6)
    "T1-F01-01": ("A04",),
    "T1-F01-02": ("A01", "A04"),
    "T1-F01-03": ("A04",),
    "T1-F01-04": ("A04",),
    "T1-F01-05": ("A04",),
    "T1-F01-06": ("A04",),
    # Tier 1: F02 (6)
    "T1-F02-01": ("A03", "A10"),
    "T1-F02-02": ("A03", "A10"),
    "T1-F02-03": ("A09", "A10"),
    "T1-F02-04": ("A09", "A10"),
    "T1-F02-05": ("A05", "A10"),
    "T1-F02-06": ("A03", "A10"),
    # Tier 1: F03 (7)
    "T1-F03-01": ("A01", "A02", "A03", "A04", "A06"),
    "T1-F03-02": ("A06",),
    "T1-F03-03": ("A03",),
    "T1-F03-04": ("A01", "A10"),
    "T1-F03-05": ("A02", "A05"),
    "T1-F03-06": ("A02", "A03"),
    "T1-F03-07": ("A06", "A10"),
    # Tier 1: F04 (6)
    "T1-F04-01": ("A04",),
    "T1-F04-02": ("A04", "A05"),
    "T1-F04-03": ("A04", "A06"),
    "T1-F04-04": ("A04", "A05"),
    "T1-F04-05": ("A04", "A07"),
    "T1-F04-06": ("A04",),
    # Tier 1: F05 (7)
    "T1-F05-01": ("A07",),
    "T1-F05-02": ("A07",),
    "T1-F05-03": ("A01", "A07"),
    "T1-F05-04": ("A01", "A07"),
    "T1-F05-05": ("A01", "A02", "A03", "A07"),
    "T1-F05-06": ("A01", "A07"),
    "T1-F05-07": ("A07",),
    # Tier 1: F06 (7)
    "T1-F06-01": ("A03", "A06", "A10"),
    "T1-F06-02": ("A02", "A05", "A06", "A10"),
    "T1-F06-03": ("A02", "A09", "A10"),
    "T1-F06-04": ("A10",),
    "T1-F06-05": ("A05", "A06", "A10"),
    "T1-F06-06": ("A03", "A10"),
    "T1-F06-07": ("A09", "A10"),
    # Tier 1: F07 (6)
    "T1-F07-01": ("A02", "A09"),
    "T1-F07-02": ("A09",),
    "T1-F07-03": ("A09",),
    "T1-F07-04": ("A07", "A09", "A10"),
    "T1-F07-05": ("A02", "A09"),
    "T1-F07-06": ("A09",),
    # Tier 1: F08 (6)
    "T1-F08-01": ("A09",),
    "T1-F08-02": ("A09",),
    "T1-F08-03": ("A09",),
    "T1-F08-04": ("A09",),
    "T1-F08-05": ("A09",),
    "T1-F08-06": ("A09", "A10"),
    # Tier 1: F09 (6)
    "T1-F09-01": ("A09", "A10"),
    "T1-F09-02": ("A09", "A10"),
    "T1-F09-03": ("A09", "A10"),
    "T1-F09-04": ("A09", "A10"),
    "T1-F09-05": ("A09", "A10"),
    "T1-F09-06": ("A09", "A10"),
    # Tier 1: F10 (8)
    "T1-F10-01": ("A05", "A09"),
    "T1-F10-02": ("A05", "A09"),
    "T1-F10-03": ("A05", "A09"),
    "T1-F10-04": ("A05", "A09"),
    "T1-F10-05": ("A02", "A05", "A09"),
    "T1-F10-06": ("A05", "A08", "A09"),
    "T1-F10-07": ("A05", "A08", "A09"),
    "T1-F10-08": ("A05", "A08", "A09"),
    # Tier 1: F11 (7)
    "T1-F11-01": ("A05", "A08"),
    "T1-F11-02": ("A05", "A08"),
    "T1-F11-03": ("A05", "A08"),
    "T1-F11-04": ("A05", "A08"),
    "T1-F11-05": ("A08",),
    "T1-F11-06": ("A05", "A08"),
    "T1-F11-07": ("A08",),

    # Tier 2: F01 (6)
    "T2-F01-01": ("A01", "A04"),
    "T2-F01-02": ("A04",),
    "T2-F01-03": ("A04",),
    "T2-F01-04": ("A01", "A04"),
    "T2-F01-05": ("A04",),
    "T2-F01-06": ("A04",),
    # Tier 2: F02 (7)
    "T2-F02-01": ("A10",),
    "T2-F02-02": ("A03", "A10"),
    "T2-F02-03": ("A03", "A10"),
    "T2-F02-04": ("A10",),
    "T2-F02-05": ("A01", "A10"),
    "T2-F02-06": ("A03", "A10"),
    "T2-F02-07": ("A03", "A10"),
    # Tier 2: F03 (6)
    "T2-F03-01": ("A02", "A04", "A05", "A06"),
    "T2-F03-02": ("A06",),
    "T2-F03-03": ("A02", "A05"),
    "T2-F03-04": ("A03", "A10"),
    "T2-F03-05": ("A01", "A02", "A03", "A06"),
    "T2-F03-06": ("A04",),
    # Tier 2: F04 (6)
    "T2-F04-01": ("A01", "A04"),
    "T2-F04-02": ("A04", "A06"),
    "T2-F04-03": ("A04", "A05"),
    "T2-F04-04": ("A04", "A07"),
    "T2-F04-05": ("A01", "A04", "A07"),
    "T2-F04-06": ("A04", "A06", "A10"),
    # Tier 2: F05 (7)
    "T2-F05-01": ("A01", "A07"),
    "T2-F05-02": ("A01", "A07"),
    "T2-F05-03": ("A01", "A07"),
    "T2-F05-04": ("A07",),
    "T2-F05-05": ("A07", "A09"),
    "T2-F05-06": ("A07",),
    "T2-F05-07": ("A01", "A07"),
    # Tier 2: F06 (6)
    "T2-F06-01": ("A03", "A10"),
    "T2-F06-02": ("A10",),
    "T2-F06-03": ("A10",),
    "T2-F06-04": ("A07", "A09", "A10"),
    "T2-F06-05": ("A06", "A10"),
    "T2-F06-06": ("A06", "A10"),
    # Tier 2: F07 (5)
    "T2-F07-01": ("A07", "A09"),
    "T2-F07-02": ("A09",),
    "T2-F07-03": ("A09",),
    "T2-F07-04": ("A09",),
    "T2-F07-05": ("A02", "A09"),
    # Tier 2: F08 (5)
    "T2-F08-01": ("A09",),
    "T2-F08-02": ("A09",),
    "T2-F08-03": ("A09",),
    "T2-F08-04": ("A09",),
    "T2-F08-05": ("A09", "A10"),
    # Tier 2: F09 (5)
    "T2-F09-01": ("A09", "A10"),
    "T2-F09-02": ("A09", "A10"),
    "T2-F09-03": ("A09", "A10"),
    "T2-F09-04": ("A09", "A10"),
    "T2-F09-05": ("A09", "A10"),
    # Tier 2: F10 (7)
    "T2-F10-01": ("A07", "A09"),
    "T2-F10-02": ("A05", "A09"),
    "T2-F10-03": ("A05", "A08", "A09"),
    "T2-F10-04": ("A05", "A09"),
    "T2-F10-05": ("A05", "A09", "A10"),
    "T2-F10-06": ("A05", "A09"),
    "T2-F10-07": ("A02", "A05", "A09"),
    # Tier 2: F11 (7)
    "T2-F11-01": ("A05", "A08"),
    "T2-F11-02": ("A05", "A08"),
    "T2-F11-03": ("A08",),
    "T2-F11-04": ("A05", "A08"),
    "T2-F11-05": ("A08",),
    "T2-F11-06": ("A05", "A08", "A10"),
    "T2-F11-07": ("A08",),

    # Tier 3: Pairwise (10)
    "T3-PW-01": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-02": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-03": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-04": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-05": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-06": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-07": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-08": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-09": ("A01", "A02", "A03", "A06", "A09", "A10"),
    "T3-PW-10": ("A01", "A02", "A03", "A06", "A09", "A10"),

    # Tier 3: 22 Sekcja 21 Scenarios
    "T3-S01": ("A04", "A05", "A06", "A09"),
    "T3-S02": ("A04", "A05", "A06", "A09"),
    "T3-S03": ("A04", "A05", "A06", "A09"),
    "T3-S04": ("A04", "A05", "A06", "A09"),
    "T3-S05": ("A04", "A05", "A06", "A09"),
    "T3-S06": ("A01", "A02", "A03", "A05", "A10"),
    "T3-S07": ("A01", "A02", "A03", "A05", "A10"),
    "T3-S08": ("A01", "A02", "A03", "A05", "A10"),
    "T3-S09": ("A01", "A02", "A03", "A05", "A10"),
    "T3-S10": ("A02", "A05", "A06", "A10"),
    "T3-S11": ("A03", "A06", "A10"),
    "T3-S12": ("A02", "A06", "A10"),
    "T3-S13": ("A05", "A06", "A10"),
    "T3-S14": ("A06", "A10"),
    "T3-S15": ("A02", "A04", "A05"),
    "T3-S16": ("A02", "A04", "A06"),
    "T3-S17": ("A07", "A09"),
    "T3-S18": ("A07", "A09"),
    "T3-S19": ("A07",),
    "T3-S20": ("A05", "A08", "A09"),
    "T3-S21": ("A02", "A09", "A10"),
    "T3-S22": ("A09", "A10"),

    # Tier 4: Journeys & Matrix/Audits
    "T4-J01": ("A01", "A03", "A04", "A05", "A09", "A10"),
    "T4-J02": ("A01", "A02", "A03", "A05", "A06", "A10"),
    "T4-J03": ("A02", "A03", "A05", "A09", "A10"),
    "T4-J04": ("A01", "A02", "A03", "A06", "A10"),
    "T4-J05": ("A01", "A07", "A09", "A10"),
    "T4-J06": ("A01", "A03", "A04", "A07", "A10"),
    "T4-M01": ("A03", "A09", "A10"),
    "T4-M02": ("A02", "A05", "A08", "A09"),

    # Tier 5: Adversarial Coverage Hardening (20)
    "T5-ADV-01": ("A05", "A09", "A10"),
    "T5-ADV-02": ("A05", "A08", "A09"),
    "T5-ADV-03": ("A05", "A07", "A09"),
    "T5-ADV-04": ("A01", "A07", "A10"),
    "T5-ADV-05": ("A06", "A10"),
    "T5-ADV-06": ("A03", "A10"),
    "T5-ADV-07": ("A01", "A02", "A03", "A06"),
    "T5-ADV-08": ("A06", "A10"),
    "T5-ADV-09": ("A01", "A06", "A10"),
    "T5-ADV-10": ("A03", "A05", "A09"),
    "T5-ADV-11": ("A10",),
    "T5-ADV-12": ("A06", "A10"),
    "T5-ADV-13": ("A10",),
    "T5-ADV-14": ("A03", "A10"),
    "T5-ADV-15": ("A10",),
    "T5-ADV-16": ("A01", "A03", "A10"),
    "T5-ADV-17": ("A06", "A10"),
    "T5-ADV-18": ("A03", "A10"),
    "T5-ADV-19": ("A02", "A06", "A09"),
    "T5-ADV-20": ("A04", "A07"),
}

FEATURE_TO_AREAS: Dict[str, Tuple[str, ...]] = {
    "F01": ("A04",),
    "F02": ("A03", "A10"),
    "F03": ("A01", "A02", "A03", "A06"),
    "F04": ("A04",),
    "F05": ("A01", "A07"),
    "F06": ("A06", "A10"),
    "F07": ("A09",),
    "F08": ("A09",),
    "F09": ("A09", "A10"),
    "F10": ("A05", "A09"),
    "F11": ("A08",),
    "Pairwise": ("A01", "A02", "A03", "A06", "A10"),
    "Journey": ("A01", "A02", "A03", "A06", "A10"),
    "Matrix": ("A03", "A09", "A10"),
    "Audit34": ("A02", "A05", "A08", "A09"),
    "Adversarial": ("A01", "A02", "A03", "A05", "A06", "A07", "A09", "A10"),
}

HARD_GATES: Dict[str, Dict[str, Any]] = {
    "G01_no_uncontrolled_changes": {
        "name": "Zero uncontrolled language or currency changes",
        "areas": ("A01", "A02", "A03", "A06"),
        "cap": 85.0,
        "test_ids": frozenset({
            "T1-F03-05", "T1-F06-01", "T1-F06-02",
            "T2-F03-01", "T2-F03-05",
            "T3-S06", "T3-S07", "T3-S08", "T3-S09", "T3-S10", "T3-S11",
            "T4-J02", "T4-J04",
        }),
    },
    "G02_no_english_fallbacks": {
        "name": "Zero accidental English fallbacks or missing translations",
        "areas": ("A02", "A05", "A09", "A10"),
        "cap": 85.0,
        "test_ids": frozenset({
            "T1-F06-07", "T1-F07-03", "T1-F07-05", "T1-F07-06",
            "T1-F08-03", "T1-F08-04", "T1-F09-01", "T1-F09-02", "T1-F10-05",
            "T2-F07-02", "T2-F10-07",
            "T3-S21", "T4-M02",
        }),
    },
    "G03_no_broken_urls": {
        "name": "Zero broken regional URLs or SEO crawl defects",
        "areas": ("A05", "A08", "A09"),
        "cap": 85.0,
        "test_ids": frozenset({
            "T1-F10-01", "T1-F10-02", "T1-F10-03", "T1-F10-04",
            "T1-F11-01", "T1-F11-02", "T1-F11-03", "T1-F11-04",
            "T2-F10-02", "T2-F10-05", "T2-F10-06", "T2-F11-01",
            "T3-S20", "T4-M02",
        }),
    },
    "G04_no_lost_carts": {
        "name": "Zero lost carts across navigation, currency/locale switch, or Stripe return",
        "areas": ("A06", "A10"),
        "cap": 85.0,
        "test_ids": frozenset({
            "T1-F06-01", "T1-F06-02", "T2-F04-06",
            "T3-S10", "T3-S13", "T3-S14",
            "T4-J01", "T4-J02", "T4-J03", "T4-J04", "T4-J05", "T4-J06",
        }),
    },
    "G05_no_critical_errors_or_leaks": {
        "name": "Zero critical runtime ERRORs, security bypasses, or prohibited leaks",
        "areas": tuple(SEKCJA_22_AREAS.keys()),
        "cap": 85.0,
        "test_ids": frozenset({
            "T1-F10-07", "T2-F02-01", "T2-F02-05",
            "T2-F06-06", "T2-F08-04", "T2-F11-05",
        }),
        "trip_on_any_error": True,
    },
}


def _resolve_areas(res: TestResult) -> Tuple[str, ...]:
    if res.id in TEST_TO_AREAS:
        return TEST_TO_AREAS[res.id]
    if res.feature in FEATURE_TO_AREAS:
        return FEATURE_TO_AREAS[res.feature]
    return ("A09",)


def score_results(
    results: Sequence[TestResult],
    *,
    meta: Optional[Dict[str, Any]] = None,
    threshold: float = PASS_THRESHOLD,
    is_live_api: bool = False,
) -> Dict[str, Any]:
    """Score TestResult list deterministically across Sekcja 22 Areas A01..A10."""
    summary_counts: Dict[str, int] = {"PASS": 0, "FAIL": 0, "SKIP": 0, "ERROR": 0, "NOT_RUN": 0}
    for r in results:
        summary_counts[r.status] = summary_counts.get(r.status, 0) + 1
    summary_counts["total"] = len(results)

    tiers_present = sorted({int(r.tier) for r in results if r.status in ("PASS", "FAIL", "ERROR")})
    required_tiers = {1, 2, 3, 4}
    coverage_complete = required_tiers.issubset(set(tiers_present))
    tier_cap = 25.0 * len(required_tiers & set(tiers_present))

    # Evaluate Hard Defect Gates
    results_by_id: Dict[str, TestResult] = {r.id: r for r in results}
    any_error_ids = [r.id for r in results if r.status == "ERROR"]

    hard_gates_out: Dict[str, Dict[str, Any]] = {}
    for gid, gdef in HARD_GATES.items():
        tripped_by: List[str] = []
        for tid in sorted(gdef["test_ids"]):
            tr = results_by_id.get(tid)
            if tr and tr.status in ("FAIL", "ERROR"):
                tripped_by.append(tid)
        if gdef.get("trip_on_any_error"):
            for eid in any_error_ids:
                if eid not in tripped_by:
                    tripped_by.append(eid)
        hard_gates_out[gid] = {
            "name": gdef["name"],
            "passed": len(tripped_by) == 0,
            "areas": list(gdef["areas"]),
            "cap": float(gdef["cap"]),
            "tripped_by": tripped_by,
        }

    # Bucket results into A01..A10
    area_buckets: Dict[str, List[TestResult]] = {aid: [] for aid in SEKCJA_22_AREAS}
    for r in results:
        for aid in _resolve_areas(r):
            if aid in area_buckets:
                area_buckets[aid].append(r)

    areas_out: Dict[str, Dict[str, Any]] = {}
    for aid, aname in SEKCJA_22_AREAS.items():
        bucket = area_buckets[aid]
        counts = {"PASS": 0, "FAIL": 0, "SKIP": 0, "ERROR": 0, "NOT_RUN": 0}
        failing_tests: List[str] = []
        executed_weight = 0.0
        for r in bucket:
            counts[r.status] = counts.get(r.status, 0) + 1
            if r.status in ("FAIL", "ERROR"):
                failing_tests.append(r.id)
            if r.status in ("PASS", "FAIL", "ERROR"):
                executed_weight += TIER_WEIGHTS.get(int(r.tier), 1.0)

        weighted_pass = 0.0
        weighted_total = 0.0
        for r in bucket:
            w = TIER_WEIGHTS.get(int(r.tier), 1.0)
            if r.status == "PASS":
                weighted_pass += w
                weighted_total += w
            elif r.status in ("FAIL", "ERROR", "NOT_RUN"):
                weighted_total += w
            elif r.status == "SKIP":
                if not is_live_api or executed_weight <= 0.0:
                    weighted_total += w
                # In live API mode with other tests executed in this area, safe SKIP is excluded

        raw_score = round(100.0 * (weighted_pass / weighted_total), 2) if weighted_total > 0.0 else 0.0
        score = raw_score
        capped_by: List[str] = []

        for gid, ginfo in hard_gates_out.items():
            if not ginfo["passed"] and aid in ginfo["areas"]:
                score = min(score, ginfo["cap"])
                capped_by.append(gid)

        if not coverage_complete:
            score = min(score, tier_cap)
            capped_by.append(f"incomplete_tier_coverage({len(tiers_present)}/4)")

        score = round(score, 2)
        area_passed = (score >= threshold) and (len(capped_by) == 0) and coverage_complete

        areas_out[aid] = {
            "id": aid,
            "name": aname,
            "score": score,
            "raw_score": raw_score,
            "passed": area_passed,
            "total_tests": len(bucket),
            "counts": counts,
            "weighted_pass": round(weighted_pass, 2),
            "weighted_total": round(weighted_total, 2),
            "capped_by": capped_by,
            "failing_tests": failing_tests,
        }

    all_scores = [a["score"] for a in areas_out.values()]
    min_score = round(min(all_scores), 2) if all_scores else 0.0
    mean_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
    all_gates_passed = all(g["passed"] for g in hard_gates_out.values())
    overall_passed = coverage_complete and all_gates_passed and all(a["passed"] for a in areas_out.values())

    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "threshold": float(threshold),
        "overall_passed": overall_passed,
        "min_area_score": min_score,
        "mean_area_score": mean_score,
        "tiers_present": tiers_present,
        "coverage_complete": coverage_complete,
        "summary_counts": summary_counts,
        "hard_gates": hard_gates_out,
        "areas": areas_out,
        "meta": meta or {},
    }


def score_report_file(
    report_json_path: str | Path,
    *,
    threshold: float = PASS_THRESHOLD,
) -> Dict[str, Any]:
    path = Path(report_json_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_results = data.get("results") or []
    results: List[TestResult] = []
    for item in raw_results:
        results.append(
            TestResult(
                id=str(item["id"]),
                tier=int(item["tier"]),
                feature=str(item.get("feature", "")),
                name=str(item.get("name", "")),
                status=str(item.get("status", "NOT_RUN")),
                detail=str(item.get("detail", "")),
                duration_ms=float(item.get("duration_ms", 0.0)),
                evidence=dict(item.get("evidence") or {}),
            )
        )
    meta = dict(data.get("meta") or {})
    is_live_api = bool(meta.get("is_live_api", False))
    return score_results(results, meta=meta, threshold=threshold, is_live_api=is_live_api)


def write_score_json(score_report: Dict[str, Any], output_path: str | Path) -> None:
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(score_report, indent=2, ensure_ascii=False), encoding="utf-8")


def write_score_markdown(score_report: Dict[str, Any], output_path: str | Path) -> None:
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ENTIU GLOBAL 4.2 — 10-Area Sekcja 22 Rubric Score Report",
        "",
        f"- **Generated:** `{score_report['generated_at']}`",
        f"- **Threshold:** `>= {score_report['threshold']}/100` per area",
        f"- **Overall Passed:** `{score_report['overall_passed']}`",
        f"- **Min Area Score:** `{score_report['min_area_score']}/100`",
        f"- **Mean Area Score:** `{score_report['mean_area_score']}/100`",
        f"- **Tiers Present:** `{score_report['tiers_present']}` (`coverage_complete={score_report['coverage_complete']}`)",
        "",
        "## 10 Quality Areas (Sekcja 22)",
        "",
        "| ID | Area | Raw | Final Score | Pass / Total | Capped By | Verdict |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for aid, a in score_report["areas"].items():
        c = a["counts"]
        caps = ", ".join(a["capped_by"]) if a["capped_by"] else "—"
        verdict = "PASS" if a["passed"] else "FAIL"
        lines.append(
            f"| {aid} | {a['name']} | {a['raw_score']:.2f} | **{a['score']:.2f}** | "
            f"{c['PASS']}/{a['total_tests']} | {caps} | {verdict} |"
        )
    lines.extend([
        "",
        "## Hard Defect Gates (Zero Tolerance)",
        "",
        "| Gate | Passed | Affected Areas | Tripped By |",
        "|---|---|---|---|",
    ])
    for gid, g in score_report["hard_gates"].items():
        tripped = ", ".join(g["tripped_by"][:8]) if g["tripped_by"] else "—"
        if len(g["tripped_by"]) > 8:
            tripped += f" (+{len(g['tripped_by']) - 8} more)"
        lines.append(
            f"| `{gid}` ({g['name']}) | {'PASS' if g['passed'] else 'FAIL'} | "
            f"{', '.join(g['areas'])} | {tripped} |"
        )

    lines.extend(["", "## Failing Tests by Area", ""])
    for aid, a in score_report["areas"].items():
        if a["failing_tests"]:
            lines.append(f"- **{aid} ({a['name']}):** `{', '.join(a['failing_tests'])}`")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_score_summary(score_report: Dict[str, Any]) -> None:
    print(
        f"\n=== ENTIU GLOBAL 4.2 — 96/100 RUBRIC SCORE "
        f"(overall_passed={score_report['overall_passed']}, "
        f"min={score_report['min_area_score']:.2f}, mean={score_report['mean_area_score']:.2f}) ==="
    )
    print(f"Tiers present: {score_report['tiers_present']} | coverage_complete={score_report['coverage_complete']}")
    for aid, a in score_report["areas"].items():
        c = a["counts"]
        verdict = "PASS" if a["passed"] else "FAIL"
        cap_txt = f" [capped: {','.join(a['capped_by'])}]" if a["capped_by"] else ""
        print(
            f"  [{verdict}] {aid} {a['name']:<36} "
            f"score={a['score']:6.2f}/100 (raw={a['raw_score']:6.2f}, pass={c['PASS']}/{a['total_tests']}){cap_txt}"
        )
    tripped_gates = [gid for gid, g in score_report["hard_gates"].items() if not g["passed"]]
    if tripped_gates:
        print(f"Hard gates tripped ({len(tripped_gates)}): {', '.join(tripped_gates)}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="ENTIU GLOBAL 4.2 Sekcja 22 96/100 Rubric Scorer")
    parser.add_argument("--input", required=True, help="Path to E2E JSON report emitted by run_e2e.py")
    parser.add_argument("--out-json", default=None, help="Optional path to write score JSON")
    parser.add_argument("--out-md", default=None, help="Optional path to write score Markdown")
    parser.add_argument("--threshold", type=float, default=PASS_THRESHOLD, help="Pass threshold per area (default: 96.0)")
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"[ERROR] Input report file not found: {in_path}", file=sys.stderr)
        return 2

    try:
        report = score_report_file(in_path, threshold=args.threshold)
    except Exception as exc:
        print(f"[ERROR] Failed to score report {in_path}: {exc}", file=sys.stderr)
        return 2

    print_score_summary(report)
    if args.out_json:
        write_score_json(report, args.out_json)
    if args.out_md:
        write_score_markdown(report, args.out_md)
    return 0 if report["overall_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
