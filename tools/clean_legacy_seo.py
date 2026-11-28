#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Legacy SEO Doorway Cleaner & Verifier.

Scans all 200 legacy doorway pages under ``seo/*/index.html`` and removes:
  - Legacy "LocalWeb UK" branding
  - Outdated "11,520" and "576 non-repeating / exclusive" catalogue claims
  - Hardcoded static ``https://buy.stripe.com/...`` checkout links
  - Legacy ``#gallery`` and ``/uk-trades/`` paths

Preserves ``<meta name="robots" content="noindex, follow" />``, applies clean
ENTIU branding, and routes all primary calls-to-action to
``https://entiu.store/marketplace.html``.

Usage:
    python tools/clean_legacy_seo.py
    python tools/clean_legacy_seo.py --verify-only
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT: Path = Path(__file__).resolve().parent.parent
SEO_DIR: Path = ROOT / "seo"
MARKETPLACE_URL: str = "https://entiu.store/marketplace.html"

FORBIDDEN_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("LocalWeb", re.compile(r"localweb", re.I)),
    ("11,520", re.compile(r"11,520")),
    ("576_non_repeating", re.compile(r"576\s+(?:non-repeating|exclusive)", re.I)),
    ("buy_stripe_com", re.compile(r"buy\.stripe\.com", re.I)),
]

REQUIRED_NOINDEX_RE: re.Pattern[str] = re.compile(
    r'<meta\s+name=["\']robots["\']\s+content=["\']noindex,\s*follow["\']\s*/?>',
    re.I,
)


def extract_trade_and_city(slug: str, raw_html: str) -> Tuple[str, str]:
    """Extract clean human-readable trade and city names from existing HTML or directory slug."""
    m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", raw_html, re.S | re.I)
    if m_h1:
        plain_h1 = re.sub(r"<[^>]+>", "", m_h1.group(1))
        plain_h1 = html.unescape(re.sub(r"\s+", " ", plain_h1)).strip()
        m_tc = re.match(r"^(.*?)\s+Website\s+(?:Design|Templates?)\s+(?:in|for)\s+([^—–-]+)", plain_h1, re.I)
        if m_tc:
            return m_tc.group(1).strip(), m_tc.group(2).strip()

    # Fallback: parse directory slug "<trade>-website-<city>"
    if "-website-" in slug:
        t_part, c_part = slug.split("-website-", 1)
        trade = " ".join(w.capitalize() for w in t_part.split("-"))
        city = " ".join(w.capitalize() for w in c_part.split("-"))
        return trade, city
    return slug.replace("-", " ").title(), "UK"


def clean_json_ld(match: re.Match[str], trade: str, city: str, slug: str) -> str:
    raw_json = match.group(1).strip()
    try:
        data = json.loads(raw_json)
    except Exception:
        data = {
            "@context": "https://schema.org",
            "@graph": [],
        }

    page_url = f"https://entiu.store/seo/{slug}/"
    cleaned_graph = [
        {
            "@type": "Service",
            "name": f"{trade} Website Templates for {city}",
            "provider": {
                "@type": "Organization",
                "name": "ENTIU",
                "url": "https://entiu.store/",
            },
            "areaServed": {
                "@type": "City",
                "name": city,
            },
            "offers": [
                {
                    "@type": "Offer",
                    "name": "6-Page Template ZIP Download",
                    "price": "15.00",
                    "priceCurrency": "GBP",
                    "url": MARKETPLACE_URL,
                },
                {
                    "@type": "Offer",
                    "name": "Turnkey Launch (1 Year)",
                    "price": "60.00",
                    "priceCurrency": "GBP",
                    "url": MARKETPLACE_URL,
                },
            ],
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "ENTIU",
                    "item": "https://entiu.store/",
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "ENTIU Marketplace",
                    "item": MARKETPLACE_URL,
                },
                {
                    "@type": "ListItem",
                    "position": 3,
                    "name": f"{trade} Websites {city}",
                    "item": page_url,
                },
            ],
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f"How much is a {trade.lower()} website template on ENTIU?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Standalone 6-page HTML5 template ZIP packages start at £15 one-time, or £60/year for turnkey domain, hosting, and HTTPS SSL setup via the ENTIU Marketplace.",
                    },
                },
                {
                    "@type": "Question",
                    "name": f"How do I browse and order a {trade.lower()} website for {city}?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Visit the ENTIU Marketplace at https://entiu.store/marketplace.html to preview 60 distinct 6-page templates across 20 industries before ordering.",
                    },
                },
            ],
        },
    ]

    if isinstance(data, dict):
        data["@context"] = "https://schema.org"
        data["@graph"] = cleaned_graph
    else:
        data = {"@context": "https://schema.org", "@graph": cleaned_graph}

    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=True)}</script>'


def clean_seo_html(slug: str, raw_html: str) -> str:
    trade, city = extract_trade_and_city(slug, raw_html)
    trade_esc = html.escape(trade)
    city_esc = html.escape(city)
    trade_low_esc = html.escape(trade.lower())

    clean_title = f"{trade_esc} Website Templates for {city_esc} — ENTIU"
    clean_desc = (
        f"Explore 60 distinct 6-page HTML5 website templates across 20 industries on ENTIU Marketplace "
        f"for {trade_low_esc} businesses in {city_esc}. Instant £15 ZIP download or £60/year turnkey launch."
    )

    out = raw_html

    # 1. Ensure robots meta is strictly noindex, follow
    if REQUIRED_NOINDEX_RE.search(out):
        out = REQUIRED_NOINDEX_RE.sub('<meta name="robots" content="noindex, follow" />', out)
    else:
        out = re.sub(
            r"(<meta\s+name=[\"']viewport[\"'][^>]*>)",
            r'\1\n  <meta name="robots" content="noindex, follow" />',
            out,
            count=1,
            flags=re.I,
        )

    # 2. Title & Meta descriptions / OG / Twitter tags
    out = re.sub(r"<title>.*?</title>", f"<title>{clean_title}</title>", out, count=1, flags=re.S | re.I)
    out = re.sub(
        r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
        f'<meta name="description" content="{clean_desc}" />',
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<meta\s+property="og:site_name"\s+content="[^"]*"\s*/?>',
        '<meta property="og:site_name" content="ENTIU" />',
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<meta\s+property="og:title"\s+content="[^"]*"\s*/?>',
        f'<meta property="og:title" content="{clean_title}" />',
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<meta\s+property="og:description"\s+content="[^"]*"\s*/?>',
        f'<meta property="og:description" content="{clean_desc}" />',
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<meta\s+name="twitter:title"\s+content="[^"]*"\s*/?>',
        f'<meta name="twitter:title" content="{clean_title}" />',
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<meta\s+name="twitter:description"\s+content="[^"]*"\s*/?>',
        f'<meta name="twitter:description" content="{clean_desc}" />',
        out,
        flags=re.I,
    )

    # 3. Clean JSON-LD block
    out = re.sub(
        r'<script\s+type="application/ld\+json">(.*?)</script>',
        lambda m: clean_json_ld(m, trade, city, slug),
        out,
        flags=re.S | re.I,
    )

    # 4. Header branding & CTA -> marketplace.html
    out = re.sub(
        r'<a\s+href="https://entiu\.store/"\s+class="font-extrabold[^"]*">.*?</a>',
        '<a href="https://entiu.store/" class="font-extrabold tracking-tight text-zinc-950">ENTIU<span class="text-zinc-400">.store</span></a>',
        out,
        flags=re.S | re.I,
    )
    out = re.sub(
        r'<a\s+href="[^"]*"\s+class="rounded-full bg-zinc-950[^"]*">[^<]*11,520[^<]*</a>',
        f'<a href="{MARKETPLACE_URL}" class="rounded-full bg-zinc-950 px-4 py-2 text-xs font-bold text-white">Browse ENTIU Marketplace →</a>',
        out,
        flags=re.I,
    )
    # Idempotency for already-cleaned header CTA
    out = re.sub(
        r'Browse\s+11,520\s+Layouts\s*→',
        "Browse ENTIU Marketplace →",
        out,
        flags=re.I,
    )

    # 5. Breadcrumb nav -> ENTIU / Marketplace
    out = re.sub(
        r'<nav\s+class="text-xs text-zinc-500 mb-4">.*?</nav>',
        (
            '<nav class="text-xs text-zinc-500 mb-4">'
            '<a href="https://entiu.store/" class="hover:underline">ENTIU</a> / '
            f'<a href="{MARKETPLACE_URL}" class="hover:underline">Marketplace</a> / '
            f'<span>{trade_esc} {city_esc}</span></nav>'
        ),
        out,
        flags=re.S | re.I,
    )

    # 6. Intro paragraph (removes 576 non-repeating / exclusive & free .co.uk claims)
    out = re.sub(
        r'<p\s+class="mt-4 max-w-2xl text-base text-zinc-600 leading-relaxed">.*?</p>',
        (
            '<p class="mt-4 max-w-2xl text-base text-zinc-600 leading-relaxed">\n'
            f'      Launch a clean, mobile-ready <strong>{trade_low_esc}</strong> website in <strong>{city_esc}</strong> without agency retainers. '
            'Preview <strong>60 distinct 6-page website templates across 20 industries</strong> live in the ENTIU Marketplace and choose an instant HTML5 ZIP download or managed turnkey launch.\n'
            '    </p>'
        ),
        out,
        count=1,
        flags=re.S | re.I,
    )

    # 7. Pricing cards: remove static buy.stripe.com links and exclusive claims -> route cleanly to marketplace.html
    out = re.sub(
        r"Download your exclusive .*? layout as a clean \.ZIP archive immediately after payment\.",
        f"Explore 6-page HTML5 {trade_low_esc} templates with verified documentation and download your clean ZIP archive via the ENTIU Marketplace.",
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<a\s+href="https://buy\.stripe\.com/[^"]*"\s+class="([^"]*)">Buy ZIP[^<]*</a>',
        f'<a href="{MARKETPLACE_URL}" class="\\1">Browse Template ZIPs — £15 →</a>',
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<a\s+href="https://buy\.stripe\.com/[^"]*"\s+class="([^"]*)">Order Turnkey[^<]*</a>',
        f'<a href="{MARKETPLACE_URL}" class="\\1">Order Turnkey in Marketplace — £60/yr →</a>',
        out,
        flags=re.I,
    )
    # Catch-all for any remaining buy.stripe.com URL
    out = re.sub(r"https://buy\.stripe\.com/[^\s\"'<>]+", MARKETPLACE_URL, out, flags=re.I)

    # 8. Benefits section & Open Live Gallery CTA -> Marketplace
    out = re.sub(
        r"Why\s+([^<]+?)\s+businesses\s+choose\s+Entiu\s+Store",
        r"Why \1 businesses choose ENTIU",
        out,
        flags=re.I,
    )
    out = re.sub(
        r"<li>✓\s*11,520\s+mathematically\s+unique\s+designs[^<]*</li>",
        "<li>✓ 60 distinct 6-page templates across 20 industries (zero image reuse within the ENTIU catalog)</li>",
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<a\s+href="https://entiu\.store/#gallery"([^>]*)>[^<]*</a>',
        f'<a href="{MARKETPLACE_URL}"\\1>Open ENTIU Marketplace →</a>',
        out,
        flags=re.I,
    )

    # 9. Final safety scrub for any stray legacy brand wording
    out = re.sub(r"Entiu\s+Store\s*[·•-]\s*LocalWeb\s+UK", "ENTIU", out, flags=re.I)
    out = re.sub(r"\bLocalWeb\s+UK\b", "ENTIU", out, flags=re.I)
    out = re.sub(r"\bLocalWeb\b", "ENTIU", out, flags=re.I)

    if not out.endswith("\n"):
        out += "\n"
    return out


def verify_seo_files(seo_files: Sequence[Path]) -> Tuple[bool, Dict[str, int], List[str]]:
    counts: Dict[str, int] = {
        "files_checked": len(seo_files),
        "noindex_present": 0,
        "marketplace_link_present": 0,
        "entiu_brand_present": 0,
    }
    for name, _ in FORBIDDEN_PATTERNS:
        counts[f"forbidden_{name}"] = 0

    errors: List[str] = []
    for path in seo_files:
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(ROOT).as_posix()

        if REQUIRED_NOINDEX_RE.search(text):
            counts["noindex_present"] += 1
        else:
            errors.append(f"{rel}: missing <meta name=\"robots\" content=\"noindex, follow\" />")

        if MARKETPLACE_URL in text:
            counts["marketplace_link_present"] += 1
        else:
            errors.append(f"{rel}: missing {MARKETPLACE_URL}")

        if "ENTIU" in text:
            counts["entiu_brand_present"] += 1
        else:
            errors.append(f"{rel}: missing ENTIU branding")

        for name, rx in FORBIDDEN_PATTERNS:
            hits = rx.findall(text)
            if hits:
                counts[f"forbidden_{name}"] += len(hits)
                errors.append(f"{rel}: forbidden pattern {name} ({len(hits)} hit(s))")

    ok = len(errors) == 0 and len(seo_files) == 200
    return ok, counts, errors


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Clean and verify all 200 legacy SEO doorway pages.")
    parser.add_argument("--verify-only", action="store_true", help="Only verify without modifying files.")
    parser.add_argument("--json", action="store_true", help="Output JSON summary.")
    args = parser.parse_args(argv)

    seo_files = sorted(SEO_DIR.glob("*/index.html"))
    modified = 0

    if not args.verify_only:
        for path in seo_files:
            raw = path.read_text(encoding="utf-8", errors="replace")
            cleaned = clean_seo_html(path.parent.name, raw)
            if cleaned != raw:
                path.write_text(cleaned, encoding="utf-8", newline="\n")
                modified += 1

    ok, counts, errors = verify_seo_files(seo_files)

    if args.json:
        print(
            json.dumps(
                {
                    "ok": ok,
                    "modified": modified,
                    "counts": counts,
                    "error_count": len(errors),
                    "errors": errors[:20],
                },
                indent=2,
            )
        )
    else:
        print(
            f"[SEO CLEAN] files={counts['files_checked']} modified={modified} "
            f"noindex={counts['noindex_present']}/{counts['files_checked']} "
            f"marketplace={counts['marketplace_link_present']}/{counts['files_checked']}"
        )
        print(
            "[SEO FORBIDDEN] "
            + " ".join(f"{name}={counts[f'forbidden_{name}']}" for name, _ in FORBIDDEN_PATTERNS)
        )
        if errors:
            for e in errors[:20]:
                print(f"[ERROR] {e}", file=sys.stderr)
        print(f"[SUMMARY] {'PASS' if ok else 'FAIL'}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
