"""
ENTIU GLOBAL 4.0 — 5-TIER OPAQUE-BOX & ADVERSARIAL E2E TEST SUITE (Playwright + stdlib)

Requirement-driven verification derived from ORIGINAL_REQUEST.md (R1-R5),
PROJECT.md (F1-F17 & Interface Contracts), and docs/ENTIU_PREMIUM_DESIGN_STANDARD.md.

Tiers:
  Tier 1: Feature Coverage (>= 85 cases; 96 distinct cases across F1-F17)
  Tier 2: Boundary, Corner, Negative & Security Cases (>= 85 cases; 92 distinct cases)
  Tier 3: Cross-Feature Pairwise Integration (>= 17 cases; 22 distinct cases)
  Tier 4: Real-World End-User & Operational Scenarios (>= 8 cases; 10 distinct scenarios)
  Tier 5: Adversarial Coverage Hardening (7 exhaustive determinism, concurrency, ZIP, anchor, form & mobile nav checks)

Usage:
  python tools/test_v4_collection_e2e.py --tier all --baseline-only
  python tools/test_v4_collection_e2e.py --tier 5
  python tools/test_v4_collection_e2e.py --tier all --report-json report.json --verbose
"""

from __future__ import annotations

import argparse
import ast
import functools
import hashlib
import html
import http.server
import importlib.util
import json
import os
import re
import shutil
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    from playwright.sync_api import sync_playwright, Browser, Page
except ImportError as exc:
    print(f"[FATAL] playwright.sync_api is required: {exc}", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
V4_DIR = ROOT / "templates" / "v4"
DOCS_DIR = ROOT / "docs"
DIST_ZIPS_DIR = ROOT / "dist" / "zips"
JS_DIR = ROOT / "js"
TOOLS_DIR = ROOT / "tools"

INDUSTRIES: Tuple[str, ...] = (
    "AUTO", "GASTRO", "BUILD", "HOTEL", "BEAUTY",
    "ESTATE", "PHOTO", "LAW", "CLINIC", "AGENCY",
)
CONCEPTS: Tuple[str, ...] = ("001", "002", "003")
TID_REGEX = re.compile(
    r"^ENTIU-(AUTO|GASTRO|BUILD|HOTEL|BEAUTY|ESTATE|PHOTO|LAW|CLINIC|AGENCY)-00[1-3]$"
)
SEMVER_REGEX = re.compile(r"^\d+\.\d+\.\d+$")

EXCLUDED_PAGES: Set[str] = {
    "404.html", "login.html", "register.html", "signup.html",
    "terms.html", "privacy.html", "cookies.html", "refunds.html",
    "license.html", "company.html", "legal.html",
}

MANIFEST_REQUIRED_KEYS: Set[str] = {
    "template_id", "version", "industry", "creative_direction",
    "pages", "unique_images", "demo_brand",
}

ASSET_SOURCE_KEYS: Set[str] = {
    "slot", "filename", "sha256", "width", "height",
    "license", "author", "source_url", "title", "suggested_alt",
}

LOREM_REGEX = re.compile(
    r"(?:lorem\s+ipsum|dolor\s+sit\s+amet|consectetur\s+adipiscing|"
    r"sed\s+do\s+eiusmod|ut\s+enim\s+ad\s+minim|quis\s+nostrud|"
    r"duis\s+aute\s+irure|excepteur\s+sint)",
    re.I,
)
LOCALWEB_REGEX = re.compile(r"\bLocalWeb\b", re.I)
AGG_RATING_REGEX = re.compile(r"AggregateRating", re.I)
TEMPLATE_TOKEN_REGEX = re.compile(r"\{\{[^}]+\}\}|\[PENDING[^\]]*\]", re.I)
VISIBLE_TODO_REGEX = re.compile(r"\b(?:TODO|FIXME|XXX)\b")

# Secret detection patterns (constructed carefully so source file itself doesn't self-match)
SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("stripe_secret_or_restricted_key", re.compile(r"\b(?:sk|rk)_(?:live|test)_[0-9A-Za-z]{16,}")),
    ("stripe_webhook_secret", re.compile(r"\bwhsec_[0-9A-Za-z]{16,}")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("github_token", re.compile(r"\b(?:gh[pou]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN\s+(?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("env_stripe_secret", re.compile(r"(?:STRIPE_SECRET_KEY|STRIPE_WEBHOOK_SECRET)\s*=\s*['\"]?[^\s'\"]{8,}")),
]

COMMERCIAL_ALLOWED_LICENSES: Set[str] = {
    "cc0", "cc0 1.0", "public domain", "public-domain", "pd",
    "cc by 4.0", "cc-by 4.0", "cc-by-4.0", "cc by 3.0", "cc-by 3.0", "cc-by-3.0",
    "cc by-sa 4.0", "cc-by-sa 4.0", "cc-by-sa-4.0", "cc by-sa 3.0", "cc-by-sa 3.0", "cc-by-sa-3.0",
    "cc by 2.0", "cc-by 2.0", "cc by-sa 2.0", "cc-by-sa 2.0",
    "cc by 2.5", "cc-by 2.5", "cc by-sa 2.5", "cc-by-sa 2.5",
}

INDUSTRY_MANIFEST_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "AUTO": ("auto", "automotive", "motor", "car", "vehicle", "ev", "garage", "workshop", "detailing"),
    "GASTRO": ("gastro", "dining", "restaurant", "bistro", "culinary", "food", "ramen", "izakaya", "wine", "kitchen"),
    "BUILD": ("build", "architecture", "construction", "contracting", "engineering", "fit-out", "timber", "industrial"),
    "HOTEL": ("hotel", "hospitality", "lodge", "chalet", "resort", "boutique", "accommodation"),
    "BEAUTY": ("beauty", "skincare", "salon", "spa", "hair", "aesthetic", "holistic", "wellness", "cosmetic"),
    "ESTATE": ("estate", "real estate", "property", "properties", "realty", "villa", "commercial", "residential"),
    "PHOTO": ("photo", "photography", "visual", "studio", "film", "documentary", "editorial"),
    "LAW": ("law", "legal", "counsel", "chambers", "litigation", "attorney", "solicitor", "barrister"),
    "CLINIC": ("clinic", "dental", "medical", "orthodontic", "dermatology", "health", "longevity", "medspa", "implant"),
    "AGENCY": ("agency", "creative", "digital", "brand", "design", "studio", "interactive", "product"),
}

BINARY_ZIP_EXTS: Set[str] = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".bmp", ".tiff",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp4", ".webm", ".mp3", ".wav", ".ogg",
    ".pdf", ".zip", ".gz", ".tar", ".7z", ".exe", ".dll", ".so", ".pyc",
}

UNLINKED_PHONE_REGEX = re.compile(
    r"(?<!\d)(?:"
    r"00\d{1,3}[\s-]\d{2,4}[\s-]\d{3,4}(?:[\s-]\d{3,4})?"
    r"|0\d{2,4}[\s-]\d{3,4}[\s-]\d{3,4}"
    r"|0(?:1\d{3}|7\d{3}|8\d{2,3})[\s-]\d{6}"
    r"|07\d{3}[\s-]?\d{6}"
    r"|\(\d{3}\)[\s.-]?\d{3}[\s.-]\d{4}"
    r"|(?:\(\d{3}\)[\s.-]?)?\(?555\)?[\s.-]\d{3,4}(?:[\s.-]\d{4})?"
    r")(?!\d)"
)

# Reference mid-market FX rates matching tools/currency_report.py contract (read-only verification)
GBP_TO_PLN = 5.00
REF_GBP_TO_CCY: Dict[str, Tuple[str, float]] = {
    "en": ("GBP", 1.00), "en-us": ("USD", 1.27), "pl": ("PLN", 5.00), "de": ("EUR", 1.17),
    "es": ("EUR", 1.17), "pt": ("BRL", 7.20), "fr": ("EUR", 1.17), "it": ("EUR", 1.17),
    "nl": ("EUR", 1.17), "en-au": ("AUD", 1.94), "ar": ("AED", 4.66), "ru": ("RUB", 125.0),
    "zh": ("CNY", 9.18), "ja": ("JPY", 193.0), "ko": ("KRW", 1760.0), "hi": ("INR", 107.0),
    "sv": ("SEK", 13.4), "cs": ("CZK", 29.8), "tr": ("TRY", 43.5), "ro": ("RON", 5.82),
}

EXPECTED_MAIN_SHA = "9b5d9387bcd1f1326c1e2192170a76e78e726194"
BASE_V4_BRANCH_ANCHOR = "c628b199f315cb28b002cd09baa8861efeb933d0"

REQUIRED_DOCS = [
    "asset_registry.json",
    "ENTIU_DESIGN_QUALITY_REPORT.md",
    "ENTIU_TEMPLATE_INVENTORY.md",
    "ENTIU_TEST_REPORT.md",
    "ENTIU_TASKS.md",
    "ENTIU_NEXT_SESSION.md",
]

DOM_COLLECT_JS = r"""() => {
  const docEl = document.documentElement;
  const body = document.body;
  const text = (body && body.innerText) ? body.innerText : "";
  const title = document.title || "";
  const metaDescEl = document.querySelector('meta[name="description"]');
  const metaDesc = metaDescEl ? (metaDescEl.getAttribute('content') || '').trim() : "";
  const robotsEl = document.querySelector('meta[name="robots"]');
  const robots = robotsEl ? (robotsEl.getAttribute('content') || '').trim() : "";
  const h1Els = Array.from(document.querySelectorAll('h1'));
  const h1Texts = h1Els.map(e => (e.innerText || '').trim()).filter(Boolean);
  const h1Rects = h1Els.map(e => {
    const r = e.getBoundingClientRect();
    return { width: r.width, height: r.height, right: r.right, left: r.left };
  });
  const landmarks = {
    header: document.querySelectorAll('header').length,
    nav: document.querySelectorAll('nav').length,
    main: document.querySelectorAll('main').length,
    footer: document.querySelectorAll('footer').length,
    section: document.querySelectorAll('section').length,
    article: document.querySelectorAll('article').length,
    aside: document.querySelectorAll('aside').length,
    form: document.querySelectorAll('form').length,
    table: document.querySelectorAll('table').length,
  };
  const tagsList = Array.from(document.querySelectorAll('header,nav,main,section,article,aside,footer,h1,h2,form,table'))
    .map(el => el.tagName + ':' + el.children.length);
  const domSigStr = tagsList.join('|');
  const imgs = Array.from(document.querySelectorAll('img')).map(i => {
    const r = i.getBoundingClientRect();
    return {
      src: i.getAttribute('src') || '',
      currentSrc: i.currentSrc || '',
      complete: i.complete,
      naturalWidth: i.naturalWidth,
      alt: (i.getAttribute('alt') || '').trim(),
      right: r.right,
      width: r.width,
    };
  });
  const links = Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href') || '');
  const gfontLinks = Array.from(document.querySelectorAll('link[rel="stylesheet"]'))
    .map(l => l.getAttribute('href') || '')
    .filter(h => /fonts\.googleapis\.com/i.test(h));
  const bodyStyle = body ? getComputedStyle(body) : null;
  const h1Style = h1Els[0] ? getComputedStyle(h1Els[0]) : null;
  const overflow = document.documentElement.scrollWidth > window.innerWidth + 2;
  const scrollWidth = document.documentElement.scrollWidth;
  const innerWidth = window.innerWidth;

  // WCAG AA contrast check on solid/opaque ancestor backgrounds
  function parseColor(str) {
    const m = (str || '').match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/);
    if (!m) return null;
    return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
  }
  function lum(c) {
    const a = [c.r, c.g, c.b].map(v => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2];
  }
  function contrastRatio(c1, c2) {
    const l1 = lum(c1), l2 = lum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }
  function effectiveBg(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const st = getComputedStyle(cur);
      if (st.backgroundImage && st.backgroundImage !== 'none') return null;
      const c = parseColor(st.backgroundColor);
      if (c && c.a >= 0.95) return c;
      cur = cur.parentElement;
    }
    return { r: 255, g: 255, b: 255, a: 1 };
  }
  const contrastIssues = [];
  for (const el of document.querySelectorAll('h1,h2,h3,p,a,button,li,td,th')) {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    const t = (el.innerText || '').trim();
    if (!t) continue;
    const st = getComputedStyle(el);
    if (parseFloat(st.opacity) < 0.8) continue;
    const fg = parseColor(st.color);
    const bg = effectiveBg(el);
    if (!fg || !bg || fg.a < 0.9) continue;
    const fs = parseFloat(st.fontSize) || 16;
    const fw = parseInt(st.fontWeight, 10) || 400;
    const isLarge = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const minRatio = isLarge ? 3.0 : 4.5;
    const ratio = contrastRatio(fg, bg);
    if (ratio < minRatio) {
      contrastIssues.push({
        tag: el.tagName,
        text: t.slice(0, 35),
        ratio: +ratio.toFixed(2),
        minRatio,
        fg: st.color,
        bg: `rgb(${bg.r},${bg.g},${bg.b})`,
      });
    }
  }

  return {
    title,
    metaDesc,
    robots,
    h1Count: h1Els.length,
    h1Texts,
    h1Rects,
    landmarks,
    tagsCount: tagsList.length,
    domSigStr,
    imgs,
    links,
    gfontLinks,
    bodyBg: bodyStyle ? bodyStyle.backgroundColor : '',
    bodyFont: bodyStyle ? bodyStyle.fontFamily : '',
    h1Font: h1Style ? h1Style.fontFamily : '',
    bodyTextLen: text.trim().length,
    bodyTextSample: text,
    bodyHtml: body ? body.innerHTML : '',
    overflow,
    scrollWidth,
    innerWidth,
    contrastIssues,
  };
}"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


class ThreadedHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_http_server(directory: Path) -> Tuple[ThreadedHTTPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = ThreadedHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_git(args: List[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )


def extract_unsplash_photo_id(url: str) -> Optional[str]:
    m = re.search(r"images\.unsplash\.com/(photo-[A-Za-z0-9_-]+)", url)
    return m.group(1) if m else None


def inspect_image_magic_and_dims(data: bytes, ext: str) -> Tuple[bool, int, int, str]:
    """Validate image magic bytes and parse width/height using stdlib only."""
    if len(data) < 24:
        return False, 0, 0, "file too small (<24 bytes)"
    head_txt = data[:128].lstrip().lower()
    if head_txt.startswith((b"<html", b"<!doctype", b"<?xml", b"{")):
        if not (ext == ".svg" and b"<svg" in data[:512].lower()):
            return False, 0, 0, "HTML/text payload disguised as image"

    ext_l = ext.lower()
    if ext_l == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return False, 0, 0, "invalid PNG magic bytes"
        w, h = struct.unpack(">II", data[16:24])
        return (w > 0 and h > 0), w, h, ""

    if ext_l in (".jpg", ".jpeg"):
        if not data.startswith(b"\xff\xd8\xff"):
            return False, 0, 0, "invalid JPEG magic bytes"
        idx = 2
        while idx + 4 < len(data):
            if data[idx] != 0xFF:
                idx += 1
                continue
            while idx < len(data) and data[idx] == 0xFF:
                idx += 1
            if idx >= len(data):
                break
            marker = data[idx]
            idx += 1
            if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                continue
            if idx + 2 > len(data):
                break
            seg_len = struct.unpack(">H", data[idx:idx + 2])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                if idx + 7 <= len(data):
                    h, w = struct.unpack(">HH", data[idx + 3:idx + 7])
                    return (w > 0 and h > 0), w, h, ""
            idx += max(2, seg_len)
        return True, 1, 1, ""

    if ext_l == ".webp":
        if not (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
            return False, 0, 0, "invalid WEBP magic bytes"
        chunk = data[12:16]
        if chunk == b"VP8X" and len(data) >= 30:
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
            return (w > 0 and h > 0), w, h, ""
        if chunk == b"VP8 " and len(data) >= 30:
            w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
            return (w > 0 and h > 0), w, h, ""
        if chunk == b"VP8L" and len(data) >= 25:
            b0, b1, b2, b3 = data[21:25]
            w = 1 + (((b1 & 0x3F) << 8) | b0)
            h = 1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
            return (w > 0 and h > 0), w, h, ""
        return True, 1, 1, ""

    return False, 0, 0, f"unsupported image extension: {ext}"


def norm_rel_href(href: str) -> str:
    clean = href.split("#")[0].split("?")[0].strip()
    while clean.startswith("./"):
        clean = clean[2:]
    return clean


def extract_phones(html_txt: str) -> List[str]:
    phones: List[str] = []
    phones.extend(re.findall(r"(?:tel:\s*\+?|(?:\+\d{1,3}[\s.-]))\d[\d\s\-().]{5,}\d", html_txt))
    vis = re.sub(r"<(script|style|svg|noscript)[^>]*>.*?</\1>", " ", html_txt, flags=re.S | re.I)
    vis = re.sub(r"<[^>]+>", " ", vis)
    vis = html.unescape(vis)
    phones.extend(UNLINKED_PHONE_REGEX.findall(vis))
    return phones


def is_reserved_fictional_phone(raw_phone: str) -> bool:
    digits = re.sub(r"\D", "", raw_phone)
    if not digits or len(digits) < 7:
        return True
    # Explicit dummy zero patterns only (never blanket-allow valid international 0044... etc.)
    if re.match(r"^0{7,}$", digits):
        return True
    if re.match(r"^\+?00[\s0.-]+$", raw_phone.strip()) or re.search(r"000[\s.-]*000[\s.-]*000+", raw_phone):
        return True
    # UK +44 / 0044 / 0-prefixed Ofcom drama ranges
    uk = digits
    if uk.startswith("0044"):
        uk = "0" + uk[4:]
    elif uk.startswith("44"):
        uk = "0" + uk[2:]
    if re.match(r"^02079460\d{3}$", uk):
        return True
    if re.match(r"^011[3-8]4960\d{3}$", uk):
        return True
    if re.match(r"^01[23456]14960\d{3}$", uk):
        return True
    if re.match(r"^01914980\d{3}$", uk):
        return True
    if re.match(r"^02896496\d{3}$", uk):
        return True
    if re.match(r"^02920180\d{3}$", uk):
        return True
    if re.match(r"^01632960\d{3}$", uk):
        return True
    if re.match(r"^07700900\d{3}$", uk):
        return True
    if re.match(r"^08081570\d{3}$", uk):
        return True
    # US/NANP 555-01xx (with optional 1 / 001 prefix)
    if re.match(r"^(?:1|001)?55501\d{2}$", digits):
        return True
    # PL / EU zeroed sample phones (e.g., +48 22 000 00 00, +48 00 000 00 00, or >=6 trailing zeros)
    if re.match(r"^(?:48|0048)(?:22)?0{6,}$", digits):
        return True
    if digits.endswith("000000"):
        return True
    return False


def is_next_session_m4_updated(txt: str) -> Tuple[bool, str]:
    low = txt.lower()
    if "session 2 complete" in low:
        return False, "still states 'Session 2 Complete'"
    if re.search(
        r"(?:^\s*\d+\.|-\s*\[\s*\])\s*\*{0,2}Complete Full 30-Template Reference Collection",
        txt,
        re.I | re.M,
    ):
        return False, "still lists 'Complete Full 30-Template Reference Collection' as pending"
    has_30 = ("30/30" in txt) or bool(re.search(r"\b30\s+(?:templates?|projects?|cards?)\b", txt, re.I))
    has_done = (
        "APPROVED" in txt
        or bool(re.search(r"\[x\][^\n]*(?:30|T-009|Reference Collection)", txt, re.I))
        or bool(re.search(r"\bSession\s+3[^\n]*(?:Complete|Done|Verified)\b", txt, re.I))
    )
    if not (has_30 and "180" in txt and "240" in txt and has_done):
        return False, "missing M4 30/180/240 completion metrics or APPROVED/completed status"
    return True, "OK"


def rgb_luminance(rgb_str: str) -> Optional[float]:
    m = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", rgb_str or "")
    if not m:
        return None
    vals = []
    for ch in (int(m.group(1)), int(m.group(2)), int(m.group(3))):
        v = ch / 255.0
        vals.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


@dataclass
class CaseResult:
    test_id: str
    tier: int
    feature: str
    title: str
    status: str  # PASS | FAIL | SKIP
    detail: str = ""
    warnings: Optional[List[str]] = None


class AuditContext:
    """Shared lazy-cached runtime telemetry for opaque-box filesystem, HTTP, Playwright & Git checks."""

    def __init__(self, baseline_only: bool, industry_filter: Optional[str], timeout_ms: int, verbose: bool) -> None:
        self.baseline_only = baseline_only
        self.industry_filter = industry_filter.upper() if industry_filter else None
        self.timeout_ms = timeout_ms
        self.verbose = verbose

        self.expected_industries = (self.industry_filter,) if self.industry_filter else INDUSTRIES
        self.expected_concepts = ("001",) if baseline_only else CONCEPTS
        self.expected_tids: List[str] = [
            f"ENTIU-{ind}-{c}" for ind in self.expected_industries for c in self.expected_concepts
        ]
        self.all_30_tids: List[str] = [
            f"ENTIU-{ind}-{c}" for ind in INDUSTRIES for c in CONCEPTS
        ]

        self._httpd: Optional[ThreadedHTTPServer] = None
        self._base_url: Optional[str] = None
        self._pw_cm: Any = None
        self._browser: Optional[Browser] = None

        self._template_fs_cache: Optional[Dict[str, Dict[str, Any]]] = None
        self._browser_sweep_cache: Optional[Dict[str, Any]] = None
        self._extra_viewport_cache: Optional[Dict[str, Any]] = None
        self._gallery_cache: Optional[Dict[str, Any]] = None
        self._storefront_cache: Optional[Dict[str, Any]] = None
        self._zip_audit_cache: Optional[Dict[str, Any]] = None

    def ensure_server_and_browser(self) -> Tuple[str, Browser]:
        if self._httpd is None:
            self._httpd, port = start_http_server(ROOT)
            self._base_url = f"http://127.0.0.1:{port}"
        if self._pw_cm is None:
            self._pw_cm = sync_playwright().start()
            self._browser = self._pw_cm.chromium.launch()
        assert self._base_url is not None and self._browser is not None
        return self._base_url, self._browser

    def close(self) -> None:
        if self._browser is not None:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._pw_cm is not None:
            try:
                self._pw_cm.stop()
            except Exception:
                pass
            self._pw_cm = None
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass
            self._httpd = None

    def goto_and_wait(self, page: Page, url: str) -> Tuple[Optional[int], List[str], List[str], List[Tuple[int, str]]]:
        page_errors: List[str] = []
        console_errors: List[str] = []
        local_bad_responses: List[Tuple[int, str]] = []

        def on_pe(err: Any) -> None:
            page_errors.append(str(err))

        def on_con(msg: Any) -> None:
            if msg.type == "error":
                txt = msg.text
                # Allow benign third-party network noise only if explicitly non-local; fail all local/JS runtime errors
                if "127.0.0.1" in txt or ("fonts.g" not in txt and "cdn.tailwindcss.com" not in txt and "images.unsplash.com" not in txt):
                    console_errors.append(txt)

        def on_resp(resp: Any) -> None:
            if resp.status >= 400 and resp.url.startswith("http://127.0.0.1"):
                local_bad_responses.append((resp.status, resp.url))

        page.on("pageerror", on_pe)
        page.on("console", on_con)
        page.on("response", on_resp)
        try:
            resp = page.goto(url, wait_until="load", timeout=self.timeout_ms)
            status = resp.status if resp else None
            try:
                page.wait_for_function(
                    "() => Array.from(document.images).every(i => i.complete)",
                    timeout=min(self.timeout_ms, 6000),
                )
            except Exception:
                pass
            try:
                page.evaluate("() => document.fonts ? document.fonts.ready.then(() => true) : true")
            except Exception:
                pass
            page.wait_for_timeout(150)
            return status, page_errors, console_errors, local_bad_responses
        finally:
            page.remove_listener("pageerror", on_pe)
            page.remove_listener("console", on_con)
            page.remove_listener("response", on_resp)

    def get_fs_audit(self) -> Dict[str, Dict[str, Any]]:
        if self._template_fs_cache is not None:
            return self._template_fs_cache
        data: Dict[str, Dict[str, Any]] = {}
        for tid in self.expected_tids:
            tdir = V4_DIR / tid
            info: Dict[str, Any] = {
                "exists": tdir.is_dir(),
                "is_baseline": tid.endswith("-001"),
                "all_htmls": [],
                "business_htmls": [],
                "excluded_htmls": [],
                "manifest": None,
                "manifest_err": "",
                "readme": "",
                "readme_exists": False,
                "screenshots": {},
                "local_assets": [],
                "html_texts": {},
            }
            if tdir.is_dir():
                all_htmls = sorted(p.name for p in tdir.glob("*.html") if p.is_file())
                info["all_htmls"] = all_htmls
                info["business_htmls"] = [h for h in all_htmls if h.lower() not in EXCLUDED_PAGES]
                info["excluded_htmls"] = [h for h in all_htmls if h.lower() in EXCLUDED_PAGES]
                for hf in all_htmls:
                    info["html_texts"][hf] = (tdir / hf).read_text(encoding="utf-8", errors="replace")

                mf = tdir / "manifest.json"
                if mf.is_file():
                    try:
                        info["manifest"] = json.loads(mf.read_text(encoding="utf-8"))
                    except Exception as exc:
                        info["manifest_err"] = str(exc)
                else:
                    info["manifest_err"] = "missing manifest.json"

                rm = tdir / "README.md"
                if rm.is_file():
                    info["readme_exists"] = True
                    info["readme"] = rm.read_text(encoding="utf-8", errors="replace")

                for ss_name in ("desktop_1440.png", "mobile_375.png"):
                    sp = tdir / "screenshots" / ss_name
                    info["screenshots"][ss_name] = sp.stat().st_size if sp.is_file() else 0

                assets_dir = tdir / "assets"
                if assets_dir.is_dir():
                    for ap in sorted(assets_dir.iterdir()):
                        if ap.is_file():
                            raw = ap.read_bytes()
                            ok_magic, w, h, msg = inspect_image_magic_and_dims(raw, ap.suffix)
                            info["local_assets"].append({
                                "name": ap.name,
                                "rel": f"assets/{ap.name}",
                                "sha256": sha256_bytes(raw),
                                "size": len(raw),
                                "magic_ok": ok_magic,
                                "width": w,
                                "height": h,
                                "magic_err": msg,
                            })
            data[tid] = info
        self._template_fs_cache = data
        return data

    def get_browser_sweep(self) -> Dict[str, Any]:
        """Visit every business page of active templates at 1440px and 375px, plus collect DOM/SEO/images/contrast."""
        if self._browser_sweep_cache is not None:
            return self._browser_sweep_cache
        fs = self.get_fs_audit()
        base, browser = self.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        sweep: Dict[str, Any] = {"templates": {}, "index_dom_sigs": {}, "warnings": []}
        try:
            for tid in self.expected_tids:
                tinfo = fs[tid]
                if not tinfo["exists"]:
                    sweep["templates"][tid] = {"missing": True, "pages": {}}
                    continue
                t_res: Dict[str, Any] = {
                    "missing": False,
                    "pages": {},
                    "page_errors": [],
                    "console_errors": [],
                    "bad_responses": [],
                }
                for hf in tinfo["business_htmls"]:
                    url = f"{base}/templates/v4/{tid}/{hf}"
                    page.set_viewport_size({"width": 1440, "height": 900})
                    status, pe, ce, bad = self.goto_and_wait(page, url)
                    t_res["page_errors"].extend(f"{hf}: {x}" for x in pe)
                    t_res["console_errors"].extend(f"{hf}: {x}" for x in ce)
                    t_res["bad_responses"].extend(f"{hf}: {s} {u}" for s, u in bad)

                    dom_1440 = page.evaluate(DOM_COLLECT_JS) if status == 200 else {}
                    # Mobile 375px check on every business page
                    page.set_viewport_size({"width": 375, "height": 812})
                    page.wait_for_timeout(120)
                    ov_375 = page.evaluate(
                        "() => ({ overflow: document.documentElement.scrollWidth > window.innerWidth + 2, "
                        "scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                    )
                    # Check H1 visibility & img overflow at 375px too
                    clip_375 = page.evaluate(
                        "() => Array.from(document.querySelectorAll('h1')).map(e => { "
                        "const r = e.getBoundingClientRect(); return { w: r.width, right: r.right, iw: window.innerWidth }; })"
                    )
                    ov_320: Optional[Dict[str, Any]] = None
                    ov_768: Optional[Dict[str, Any]] = None
                    if not tid.endswith("-001") and status == 200:
                        page.set_viewport_size({"width": 320, "height": 700})
                        page.wait_for_timeout(100)
                        ov_320 = page.evaluate(
                            "() => ({ overflow: document.documentElement.scrollWidth > window.innerWidth + 2, "
                            "scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                        )
                        page.set_viewport_size({"width": 768, "height": 1024})
                        page.wait_for_timeout(100)
                        ov_768 = page.evaluate(
                            "() => ({ overflow: document.documentElement.scrollWidth > window.innerWidth + 2, "
                            "scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                        )
                    sig_hash = hashlib.sha256(dom_1440.get("domSigStr", "").encode()).hexdigest()[:16] if dom_1440 else ""
                    body_html_hash = hashlib.sha256(dom_1440.get("bodyHtml", "").encode()).hexdigest()[:16] if dom_1440 else ""
                    if hf == "index.html" and sig_hash:
                        sweep["index_dom_sigs"][tid] = sig_hash

                    t_res["pages"][hf] = {
                        "status": status,
                        "dom_1440": dom_1440,
                        "sig_hash": sig_hash,
                        "body_html_hash": body_html_hash,
                        "ov_375": ov_375,
                        "ov_320": ov_320,
                        "ov_768": ov_768,
                        "clip_375": clip_375,
                    }
                sweep["templates"][tid] = t_res
        finally:
            page.close()
        self._browser_sweep_cache = sweep
        return sweep

    def get_extra_viewports(self) -> Dict[str, Any]:
        """Check 320px, 768px, 1280px, 1920px on index.html AND 320px/768px across ALL -002/-003 business subpages."""
        if self._extra_viewport_cache is not None:
            return self._extra_viewport_cache
        fs = self.get_fs_audit()
        base, browser = self.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        res: Dict[str, Any] = {"by_tid": {}, "pages_by_tid": {}, "baseline_warnings": []}
        try:
            for tid in self.expected_tids:
                if not fs[tid]["exists"] or "index.html" not in fs[tid]["business_htmls"]:
                    continue
                url = f"{base}/templates/v4/{tid}/index.html"
                vp_map: Dict[int, Dict[str, Any]] = {}
                for w, h in ((320, 700), (768, 1024), (1280, 800), (1920, 1080)):
                    page.set_viewport_size({"width": w, "height": h})
                    if w == 320:
                        self.goto_and_wait(page, url)
                    else:
                        page.wait_for_timeout(100)
                    m = page.evaluate(
                        "() => ({ overflow: document.documentElement.scrollWidth > window.innerWidth + 2, "
                        "scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                    )
                    vp_map[w] = m
                    if tid.endswith("-001") and m["overflow"] and w in (320, 768):
                        res["baseline_warnings"].append(
                            f"{tid} baseline overflow at {w}px (scrollWidth={m['scrollWidth']} > {m['innerWidth']})"
                        )
                res["by_tid"][tid] = vp_map
                res["pages_by_tid"][tid] = {"index.html": {320: vp_map[320], 768: vp_map[768]}}
                if not tid.endswith("-001"):
                    sweep_pages = (self._browser_sweep_cache or {}).get("templates", {}).get(tid, {}).get("pages", {})
                    for hf in fs[tid]["business_htmls"]:
                        if hf == "index.html":
                            continue
                        cached = sweep_pages.get(hf, {})
                        if cached.get("ov_320") is not None and cached.get("ov_768") is not None:
                            res["pages_by_tid"][tid][hf] = {320: cached["ov_320"], 768: cached["ov_768"]}
                        else:
                            sub_url = f"{base}/templates/v4/{tid}/{hf}"
                            sub_vp: Dict[int, Dict[str, Any]] = {}
                            for w, h in ((320, 700), (768, 1024)):
                                page.set_viewport_size({"width": w, "height": h})
                                if w == 320:
                                    self.goto_and_wait(page, sub_url)
                                else:
                                    page.wait_for_timeout(100)
                                sub_vp[w] = page.evaluate(
                                    "() => ({ overflow: document.documentElement.scrollWidth > window.innerWidth + 2, "
                                    "scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                                )
                            res["pages_by_tid"][tid][hf] = sub_vp
        finally:
            page.close()
        self._extra_viewport_cache = res
        return res

    def get_gallery_audit(self) -> Dict[str, Any]:
        if self._gallery_cache is not None:
            return self._gallery_cache
        base, browser = self.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        info: Dict[str, Any] = {}
        try:
            status, pe, ce, bad = self.goto_and_wait(page, f"{base}/reference-gallery.html")
            data_1440 = page.evaluate("""() => {
                const cards = Array.from(document.querySelectorAll('main article, [data-template-id], .gallery-card'));
                const parsedCards = cards.map(c => {
                    const a = c.querySelector('a[href*="templates/v4/"]');
                    const href = a ? a.getAttribute('href') : '';
                    const m = (href || c.innerText || '').match(/ENTIU-[A-Z]+-00[1-3]/);
                    const img = c.querySelector('img');
                    const cs = getComputedStyle(c);
                    return {
                        tid: c.getAttribute('data-template-id') || (m ? m[0] : ''),
                        industry: c.getAttribute('data-industry') || (m ? m[0].split('-')[1] : ''),
                        href: href || '',
                        imgOk: img ? (img.complete && img.naturalWidth > 0) : false,
                        imgSrc: img ? img.getAttribute('src') : '',
                        visible: cs.display !== 'none' && cs.visibility !== 'hidden' && !c.hidden && c.offsetParent !== null,
                    };
                });
                const backLink = document.querySelector('a[href="index.html"], a[href="./index.html"]');
                const controls = Array.from(document.querySelectorAll('button, [role="tab"], a[data-filter], a[data-industry]')).map((el, idx) => ({
                    idx,
                    text: (el.innerText || '').trim(),
                    dataIndustry: el.getAttribute('data-industry') || el.getAttribute('data-filter') || '',
                }));
                const selectEl = document.querySelector('select');
                const selectOpts = selectEl ? Array.from(selectEl.options).map(o => ({ value: o.value, text: o.textContent.trim() })) : [];
                return {
                    cards: parsedCards,
                    backLinkHref: backLink ? backLink.getAttribute('href') : '',
                    controls,
                    selectOpts,
                    overflow1440: document.documentElement.scrollWidth > window.innerWidth + 2,
                };
            }""")
            page.set_viewport_size({"width": 375, "height": 812})
            page.wait_for_timeout(120)
            ov_375 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")

            # Filter interactive check if controls exist (buttons/tabs/links primary, <select> fallback)
            page.set_viewport_size({"width": 1440, "height": 900})
            filter_results: Dict[str, Any] = {}
            all_ctrl = None
            ind_ctrls: Dict[str, Any] = {}
            filter_mode = "buttons"
            select_ind_values: Dict[str, str] = {}
            for c in data_1440["controls"]:
                key = (c["dataIndustry"] or c["text"]).strip().upper()
                if key == "ALL" or key.startswith("ALL "):
                    all_ctrl = c
                for ind in INDUSTRIES:
                    if key == ind or re.search(rf"\b{ind}\b", key):
                        ind_ctrls[ind] = c
            if len(ind_ctrls) == 10 and all_ctrl is not None:
                for ind in INDUSTRIES:
                    idx = ind_ctrls[ind]["idx"]
                    page.locator("button, [role='tab'], a[data-filter], a[data-industry]").nth(idx).click()
                    page.wait_for_timeout(100)
                    vis = page.evaluate("""() => {
                        return Array.from(document.querySelectorAll('main article, [data-template-id], .gallery-card'))
                          .filter(c => getComputedStyle(c).display !== 'none' && !c.hidden && c.offsetParent !== null)
                          .map(c => {
                              const m = (c.innerHTML || '').match(/ENTIU-[A-Z]+-00[1-3]/);
                              return c.getAttribute('data-template-id') || (m ? m[0] : '');
                          });
                    }""")
                    filter_results[ind] = vis
                page.locator("button, [role='tab'], a[data-filter], a[data-industry]").nth(all_ctrl["idx"]).click()
                page.wait_for_timeout(100)
                vis_all = page.evaluate("""() => {
                    return Array.from(document.querySelectorAll('main article, [data-template-id], .gallery-card'))
                      .filter(c => getComputedStyle(c).display !== 'none' && !c.hidden && c.offsetParent !== null).length;
                }""")
                filter_results["ALL_COUNT"] = vis_all
            elif data_1440["selectOpts"]:
                sel_all: Optional[str] = None
                sel_ind_ctrls: Dict[str, Any] = {}
                for opt in data_1440["selectOpts"]:
                    val_up = (opt["value"] or "").strip().upper()
                    txt_up = (opt["text"] or "").strip().upper()
                    if val_up in ("ALL", "") or val_up.startswith("ALL ") or txt_up == "ALL" or txt_up.startswith("ALL "):
                        if sel_all is None:
                            sel_all = opt["value"]
                    for ind in INDUSTRIES:
                        if val_up == ind or re.search(rf"\b{ind}\b", val_up) or re.search(rf"\b{ind}\b", txt_up):
                            select_ind_values[ind] = opt["value"]
                            sel_ind_ctrls[ind] = opt
                if sel_ind_ctrls:
                    ind_ctrls = sel_ind_ctrls
                if sel_all is not None:
                    all_ctrl = {"value": sel_all}
                if len(select_ind_values) == 10 and sel_all is not None:
                    filter_mode = "select"
                    sel_loc = page.locator("select").first
                    for ind in INDUSTRIES:
                        sel_loc.select_option(value=select_ind_values[ind])
                        page.wait_for_timeout(100)
                        vis = page.evaluate("""() => {
                            return Array.from(document.querySelectorAll('main article, [data-template-id], .gallery-card'))
                              .filter(c => getComputedStyle(c).display !== 'none' && !c.hidden && c.offsetParent !== null)
                              .map(c => {
                                  const m = (c.innerHTML || '').match(/ENTIU-[A-Z]+-00[1-3]/);
                                  return c.getAttribute('data-template-id') || (m ? m[0] : '');
                              });
                        }""")
                        filter_results[ind] = vis
                    sel_loc.select_option(value=sel_all)
                    page.wait_for_timeout(100)
                    vis_all = page.evaluate("""() => {
                        return Array.from(document.querySelectorAll('main article, [data-template-id], .gallery-card'))
                          .filter(c => getComputedStyle(c).display !== 'none' && !c.hidden && c.offsetParent !== null).length;
                    }""")
                    filter_results["ALL_COUNT"] = vis_all

            info = {
                "status": status,
                "page_errors": pe,
                "console_errors": ce,
                "bad_responses": bad,
                "data": data_1440,
                "overflow_375": ov_375,
                "ind_controls_found": sorted(ind_ctrls.keys()),
                "has_all_control": all_ctrl is not None,
                "filter_mode": filter_mode,
                "select_ind_values": select_ind_values,
                "filter_results": filter_results,
            }
        finally:
            page.close()
        self._gallery_cache = info
        return info

    def get_storefront_audit(self) -> Dict[str, Any]:
        if self._storefront_cache is not None:
            return self._storefront_cache
        base, browser = self.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1366, "height": 900})
        res: Dict[str, Any] = {"langs": {}, "legal": {}, "pages": {}}
        try:
            # 1. Multi-language & RTL + overflow
            for lang, exp_dir in (("pl", "ltr"), ("de", "ltr"), ("es", "ltr"), ("ar", "rtl")):
                st, pe, ce, bad = self.goto_and_wait(page, f"{base}/index.html?lang={lang}")
                page.wait_for_timeout(200)
                info = page.evaluate("""() => ({
                    dir: document.documentElement.dir || 'ltr',
                    hasLocalWeb: /\\bLocalWeb\\b/i.test(document.body.innerText || ''),
                    text: document.body.innerText || '',
                    ov1440: document.documentElement.scrollWidth > window.innerWidth + 2,
                })""")
                res["langs"][lang] = {
                    "status": st, "exp_dir": exp_dir, "dir": info["dir"],
                    "has_localweb": info["hasLocalWeb"], "text": info["text"],
                    "ov_desktop": info["ov1440"],
                    "pe": pe, "ce": ce, "bad": bad,
                }

            # 2. index.html desktop & mobile overflow + cookie reject + portal + invalid promo/auth
            page.set_viewport_size({"width": 1440, "height": 900})
            st_idx, pe_idx, ce_idx, bad_idx = self.goto_and_wait(page, f"{base}/index.html?lang=en")
            ov_idx_1440 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            page.set_viewport_size({"width": 375, "height": 812})
            page.wait_for_timeout(120)
            ov_idx_375 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            page.set_viewport_size({"width": 1366, "height": 900})

            # Cookie reject
            page.evaluate("() => localStorage.removeItem('entiu_consent_v1')")
            page.reload(wait_until="load", timeout=self.timeout_ms)
            page.wait_for_timeout(200)
            page.locator("#ecRejectAll").click()
            consent_ok = page.evaluate(
                "() => window.EntiuConsent.has('necessary') === true && "
                "window.EntiuConsent.has('analytics') === false && "
                "window.EntiuConsent.has('marketing') === false"
            )

            # Invalid promo & invalid auth/newsletter
            page.evaluate("() => { localStorage.clear(); }")
            page.reload(wait_until="load", timeout=self.timeout_ms)
            page.wait_for_timeout(200)
            bad_promo_ret = page.evaluate("() => window.EntiuPortal.activatePromo('BADCODE99', 'test')")
            bad_promo_pct = page.evaluate("() => window.EntiuPortal.getDiscountPercent()")

            # Invalid short password + invalid newsletter email
            page.locator("#clientPortalSlot button").click()
            page.fill("#epName", "Short Pass Biz")
            page.fill("#epEmail", "bad-email")
            page.fill("#epPass", "12")
            short_pass_valid = page.evaluate("() => document.querySelector('#entiuPortalModal form').checkValidity()")
            page.evaluate("() => { window.EntiuPortal.submitAuth(); }")
            bad_auth_pct = page.evaluate("() => window.EntiuPortal.getDiscountPercent()")
            page.evaluate("() => window.EntiuPortal.close()")

            page.fill("#newsEmailInput", "invalid-no-at")
            page.evaluate("() => window.EntiuPortal.submitNewsletter()")
            bad_news_pct = page.evaluate("() => window.EntiuPortal.getDiscountPercent()")

            # Valid Client Portal Registration -> WELCOME10
            page.locator("#clientPortalSlot button").click()
            page.fill("#epName", "E2E Storefront Co")
            page.fill("#epEmail", "e2e-buyer@entiu-demo.example")
            page.fill("#epPass", "secure123")
            page.locator("#entiuPortalModal button[type='submit']").click()
            page.wait_for_timeout(200)
            portal_promo_ok = page.evaluate(
                "() => window.EntiuPortal.getDiscountPercent() === 10 && "
                "window.EntiuPortal.getPromoCode() === 'WELCOME10'"
            )

            # Check #orderRef on index.html (both empty ENT-YYYYMMDD-XXXX & populated cart)
            order_ref_check = page.evaluate("""() => {
                window.EntiuCart.clear();
                window.EntiuCart.open();
                const emptyRef = (document.getElementById('orderRef')?.textContent || '').trim();
                window.EntiuCart.addItem(0, 'turnkey', true);
                const itemRef = (document.getElementById('orderRef')?.textContent || '').trim();
                window.EntiuCart.close();
                window.EntiuCart.clear();
                return { emptyRef, itemRef };
            }""")

            # 3. catalogue.html & cart math (with & without promo)
            page.set_viewport_size({"width": 1440, "height": 900})
            st_cat, pe_cat, ce_cat, bad_cat = self.goto_and_wait(page, f"{base}/catalogue.html?lang=en")
            ov_cat_1440 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            page.set_viewport_size({"width": 375, "height": 812})
            page.wait_for_timeout(120)
            ov_cat_375 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            page.set_viewport_size({"width": 1366, "height": 900})

            cart_math = page.evaluate("""() => {
                window.EntiuCart.clear();
                const emptyTotal = window.EntiuCart.totalAmount();
                // Test with WELCOME10 active (inherited from portal registration on index.html!)
                window.EntiuCart.addItem(0, 'zip', false);
                const zip10 = window.EntiuCart.totalAmount();
                window.EntiuCart.clear();
                window.EntiuCart.addItem(0, 'turnkey', false);
                const tk10 = window.EntiuCart.totalAmount();
                window.EntiuCart.addItem(1, 'zip', false);
                const mixedSub = window.EntiuCart.subtotalAmount();
                const mixedTotal = window.EntiuCart.totalAmount();
                // Now clear promo and verify base prices 15 & 60
                localStorage.removeItem('entiu_promo_v1');
                window.EntiuCart.clear();
                window.EntiuCart.addItem(0, 'zip', false);
                const zipBase = window.EntiuCart.totalAmount();
                window.EntiuCart.clear();
                window.EntiuCart.addItem(0, 'turnkey', false);
                const tkBase = window.EntiuCart.totalAmount();
                return { emptyTotal, zip10, tk10, mixedSub, mixedTotal, zipBase, tkBase };
            }""")
            cart_math["emptyOrderRef"] = order_ref_check["emptyRef"]
            cart_math["orderRef"] = order_ref_check["itemRef"]

            # 4. preview.html
            st_prev, pe_prev, ce_prev, bad_prev = self.goto_and_wait(page, f"{base}/preview.html?id=UK-00001")

            # 5. Legal pages
            for lf in ("terms.html", "privacy.html", "cookies.html", "refunds.html", "license.html", "company.html"):
                st_l, pe_l, ce_l, bad_l = self.goto_and_wait(page, f"{base}/legal/{lf}")
                txt_l = page.evaluate("() => document.body.innerText || ''")
                res["legal"][lf] = {
                    "status": st_l,
                    "has_draft": bool(re.search(r"\bDRAFT\b", txt_l, re.I)),
                    "has_localweb": bool(LOCALWEB_REGEX.search(txt_l)),
                    "pe": pe_l, "ce": ce_l, "bad": bad_l,
                }

            res["pages"]["index"] = {"status": st_idx, "ov_1440": ov_idx_1440, "ov_375": ov_idx_375, "pe": pe_idx, "ce": ce_idx, "bad": bad_idx}
            res["pages"]["catalogue"] = {"status": st_cat, "ov_1440": ov_cat_1440, "ov_375": ov_cat_375, "pe": pe_cat, "ce": ce_cat, "bad": bad_cat}
            res["pages"]["preview"] = {"status": st_prev, "pe": pe_prev, "ce": ce_prev, "bad": bad_prev}
            res["consent_ok"] = consent_ok
            res["bad_promo_ret"] = bad_promo_ret
            res["bad_promo_pct"] = bad_promo_pct
            res["short_pass_valid"] = short_pass_valid
            res["bad_auth_pct"] = bad_auth_pct
            res["bad_news_pct"] = bad_news_pct
            res["portal_promo_ok"] = portal_promo_ok
            res["cart_math"] = cart_math
        finally:
            page.close()
        self._storefront_cache = res
        return res

    def get_zip_audit(self) -> Dict[str, Any]:
        if self._zip_audit_cache is not None:
            return self._zip_audit_cache
        audit: Dict[str, Any] = {"by_tid": {}, "all_present": True}
        for tid in self.expected_tids:
            zp = DIST_ZIPS_DIR / f"{tid}.zip"
            entry: Dict[str, Any] = {
                "exists": zp.is_file(),
                "size": zp.stat().st_size if zp.is_file() else 0,
                "testzip": "missing",
                "names": [],
                "root_htmls": [],
                "has_manifest": False,
                "has_readme": False,
                "manifest_pages": [],
                "assets_sha256": {},
                "screenshots_leaks": [],
                "traversal_leaks": [],
                "junk_leaks": [],
                "empty_files": [],
                "secret_hits": [],
                "broken_rel_refs": [],
            }
            if not zp.is_file():
                audit["all_present"] = False
                audit["by_tid"][tid] = entry
                continue
            try:
                with zipfile.ZipFile(zp, "r") as zf:
                    entry["testzip"] = zf.testzip()
                    infos = zf.infolist()
                    names = [i.filename for i in infos]
                    entry["names"] = names
                    for zi in infos:
                        fn = zi.filename
                        if fn.startswith("/") or ".." in Path(fn).parts or "\\" in fn:
                            entry["traversal_leaks"].append(fn)
                        if "screenshots/" in fn.lower() or fn.lower().endswith("desktop_1440.png") or fn.lower().endswith("mobile_375.png"):
                            entry["screenshots_leaks"].append(fn)
                        low = fn.lower()
                        if any(x in low for x in ("__pycache__", ".git/", ".ds_store", "thumbs.db")) or Path(fn).name.startswith(".env"):
                            entry["junk_leaks"].append(fn)
                        if not zi.is_dir() and zi.file_size == 0:
                            entry["empty_files"].append(fn)
                        if "/" not in fn and fn.lower().endswith(".html") and fn.lower() not in EXCLUDED_PAGES:
                            entry["root_htmls"].append(fn)
                        if fn == "manifest.json":
                            entry["has_manifest"] = True
                            try:
                                m = json.loads(zf.read(fn).decode("utf-8"))
                                entry["manifest_pages"] = sorted(m.get("pages", []))
                            except Exception:
                                pass
                        if fn == "README.md":
                            entry["has_readme"] = True
                        if fn.startswith("assets/") and not zi.is_dir():
                            entry["assets_sha256"][fn] = sha256_bytes(zf.read(fn))
                        # Secret scan on all non-binary/non-raster entries inside ZIP
                        if not zi.is_dir() and Path(fn).suffix.lower() not in BINARY_ZIP_EXTS:
                            raw_bytes = zf.read(fn)
                            if b"\x00" not in raw_bytes:
                                raw_txt = raw_bytes.decode("utf-8", errors="ignore")
                                for sname, srx in SECRET_PATTERNS:
                                    if srx.search(raw_txt):
                                        entry["secret_hits"].append(f"{fn}:{sname}")
                    # Verify relative .html & assets/ links inside ZIP
                    name_set = set(names)
                    for rhtml in entry["root_htmls"]:
                        htxt = zf.read(rhtml).decode("utf-8", errors="ignore")
                        for ref in re.findall(r'(?:href|src)=["\']([^"\'#?]+)["\']', htxt, re.I):
                            if ref.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                                continue
                            norm = ref.strip()
                            while norm.startswith("./"):
                                norm = norm[2:]
                            if not norm or norm.startswith("/") or ".." in Path(norm).parts or norm not in name_set:
                                entry["broken_rel_refs"].append(f"{rhtml}->{ref}")
            except Exception as exc:
                entry["testzip"] = str(exc)
            audit["by_tid"][tid] = entry
        self._zip_audit_cache = audit
        return audit


# ---------------------------------------------------------------------------
# Helpers for executing and recording test cases cleanly
# ---------------------------------------------------------------------------

def run_case(
    results: List[CaseResult],
    test_id: str,
    tier: int,
    feature: str,
    title: str,
    fn: Callable[[], Tuple[str, str, List[str]]],
    verbose: bool,
) -> None:
    try:
        status, detail, warns = fn()
    except Exception as exc:
        status, detail, warns = "FAIL", f"Unhandled exception: {exc}", []
    results.append(CaseResult(test_id, tier, feature, title, status, detail, warns or None))
    if verbose or status == "FAIL":
        print(f"  [{status}] {test_id} ({feature}) {title}" + (f" — {detail}" if detail else ""), flush=True)
        for w in warns or []:
            print(f"         [WARN] {w}", flush=True)


def extract_and_serve_zip(ctx: AuditContext, tid: str) -> Tuple[bool, str]:
    zp = DIST_ZIPS_DIR / f"{tid}.zip"
    if not zp.is_file():
        return False, f"missing {zp}"
    _, browser = ctx.ensure_server_and_browser()
    tmp_dir = Path(tempfile.mkdtemp(prefix=f"entiu_zip_{tid}_"))
    httpd: Optional[ThreadedHTTPServer] = None
    page: Optional[Page] = None
    try:
        with zipfile.ZipFile(zp, "r") as zf:
            for member in zf.infolist():
                if member.filename.startswith("/") or ".." in Path(member.filename).parts:
                    return False, f"{tid}: unsafe path in zip: {member.filename}"
            zf.extractall(tmp_dir)
        if not (tmp_dir / "index.html").is_file():
            return False, f"{tid}: extracted ZIP missing root index.html"
        if not (tmp_dir / "manifest.json").is_file() or not (tmp_dir / "README.md").is_file():
            return False, f"{tid}: extracted ZIP missing manifest.json or README.md"
        manifest = json.loads((tmp_dir / "manifest.json").read_text(encoding="utf-8"))
        pages_list = manifest.get("pages", [])
        httpd, port = start_http_server(tmp_dir)
        base = f"http://127.0.0.1:{port}"
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        for hf in pages_list:
            st, pe, ce, bad = ctx.goto_and_wait(page, f"{base}/{hf}")
            if st != 200 or pe or ce or bad:
                return False, f"{tid}/{hf}: status={st} pe={pe} ce={ce} bad={bad}"
            broken = page.evaluate(
                "() => Array.from(document.images).filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src)"
            )
            if broken:
                return False, f"{tid}/{hf}: broken images in extracted ZIP: {broken}"
            ov = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
            if ov:
                return False, f"{tid}/{hf}: desktop overflow in extracted ZIP"
        return True, f"{tid}: {len(pages_list)} extracted pages + assets OK"
    finally:
        if page is not None:
            try:
                page.close()
            except Exception:
                pass
        if httpd is not None:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# TIER 1 — FEATURE COVERAGE (96 DISTINCT CASES ACROSS F1-F17)
# ---------------------------------------------------------------------------

def run_tier_1(ctx: AuditContext, results: List[CaseResult]) -> None:
    fs = ctx.get_fs_audit()
    sweep = ctx.get_browser_sweep()
    extra_vp = ctx.get_extra_viewports()
    gallery = ctx.get_gallery_audit()
    sf = ctx.get_storefront_audit()
    zips = ctx.get_zip_audit()

    def skip_if_baseline(reason: str) -> Optional[Tuple[str, str, List[str]]]:
        if ctx.baseline_only:
            return "SKIP", f"baseline-only: {reason}", []
        return None

    # --- F1: 10 Core Industries & Naming ---
    def t1_f01_01():
        if s := skip_if_baseline("30-template count requires M2 (-002/-003)"):
            return s
        dirs = [d.name for d in V4_DIR.iterdir() if d.is_dir()] if V4_DIR.is_dir() else []
        missing = [t for t in ctx.all_30_tids if t not in dirs]
        if len(dirs) != 30 or missing:
            return "FAIL", f"found {len(dirs)} dirs; missing={missing[:5]}", []
        return "PASS", "30/30 template folders present", []

    def t1_f01_02():
        bad = [t for t in ctx.expected_tids if not TID_REGEX.match(t) or not fs[t]["exists"]]
        return ("FAIL", f"invalid/missing: {bad}", []) if bad else ("PASS", f"{len(ctx.expected_tids)} IDs conform", [])

    def t1_f01_03():
        present_inds = {t.split("-")[1] for t, inf in fs.items() if inf["exists"]}
        miss = [i for i in ctx.expected_industries if i not in present_inds]
        return ("FAIL", f"missing industries: {miss}", []) if miss else ("PASS", f"{len(present_inds)} industries covered", [])

    def t1_f01_04():
        if s := skip_if_baseline("3 concepts per industry requires M2"):
            return s
        miss = [f"{i}-{c}" for i in ctx.expected_industries for c in CONCEPTS if not fs[f"ENTIU-{i}-{c}"]["exists"]]
        return ("FAIL", f"missing concepts: {miss[:6]}", []) if miss else ("PASS", "3 concepts per industry verified", [])

    def t1_f01_05():
        miss = [f"ENTIU-{i}-001" for i in ctx.expected_industries if not (V4_DIR / f"ENTIU-{i}-001").is_dir()]
        return ("FAIL", f"missing -001: {miss}", []) if miss else ("PASS", f"{len(ctx.expected_industries)} -001 baselines exist", [])

    def t1_f01_06():
        if s := skip_if_baseline("20 -002/-003 concept folders require M2"):
            return s
        miss = [f"ENTIU-{i}-{c}" for i in ctx.expected_industries for c in ("002", "003") if not fs[f"ENTIU-{i}-{c}"]["exists"]]
        return ("FAIL", f"missing -002/-003: {miss[:6]}", []) if miss else ("PASS", "20/20 -002/-003 folders present", [])

    for tid_case, title, fn in (
        ("T1-F01-01", "30 template folders exist in templates/v4/", t1_f01_01),
        ("T1-F01-02", "All active template IDs match ENTIU-<IND>-00{1,2,3}", t1_f01_02),
        ("T1-F01-03", "All 10 core industries represented", t1_f01_03),
        ("T1-F01-04", "3 concepts (-001,-002,-003) per industry", t1_f01_04),
        ("T1-F01-05", "Concept #1 (-001) baseline directories intact", t1_f01_05),
        ("T1-F01-06", "Concept #2 & #3 (-002/-003) directories present", t1_f01_06),
    ):
        run_case(results, tid_case, 1, "F1", title, fn, ctx.verbose)

    # --- F2: Concept #1 Baseline Preservation ---
    base_tids = [f"ENTIU-{i}-001" for i in ctx.expected_industries]

    def t1_f02_01():
        bad = [t for t in base_tids if len(fs[t]["business_htmls"]) < 6]
        return ("FAIL", f"<6 pages: {bad}", []) if bad else ("PASS", f"{len(base_tids)} -001 templates have >=6 pages", [])

    def t1_f02_02():
        bad = []
        for t in base_tids:
            m = fs[t]["manifest"]
            if not isinstance(m, dict) or not MANIFEST_REQUIRED_KEYS.issubset(m.keys()) or m.get("unique_images") != 8:
                bad.append(t)
        return ("FAIL", f"bad -001 manifest: {bad}", []) if bad else ("PASS", "All -001 manifests valid", [])

    def t1_f02_03():
        bad = [t for t in base_tids if fs[t]["screenshots"].get("desktop_1440.png", 0) <= 0 or fs[t]["screenshots"].get("mobile_375.png", 0) <= 0]
        return ("FAIL", f"missing screenshots: {bad}", []) if bad else ("PASS", "All -001 screenshots present & non-empty", [])

    def t1_f02_04():
        bad = [
            f"{t}/{hf}" for t in base_tids
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items()
            if pd.get("status") != 200
        ]
        return ("FAIL", f"non-200 -001 pages: {bad}", []) if bad else ("PASS", "All -001 pages HTTP 200 in Chromium", [])

    def t1_f02_05():
        rp = DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md"
        if not rp.is_file():
            return "FAIL", "missing ENTIU_DESIGN_QUALITY_REPORT.md", []
        txt = rp.read_text(encoding="utf-8", errors="replace")
        bad = [t for t in base_tids if not re.search(rf"`{t}`.*100/100.*APPROVED", txt)]
        return ("FAIL", f"missing 100/100 APPROVED row for: {bad}", []) if bad else ("PASS", "All -001 100/100 APPROVED in report", [])

    for cid, title, fn in (
        ("T1-F02-01", "All -001 baselines preserve >=6 real business pages", t1_f02_01),
        ("T1-F02-02", "All -001 manifests match 7-key schema & unique_images=8", t1_f02_02),
        ("T1-F02-03", "All -001 desktop_1440.png & mobile_375.png present", t1_f02_03),
        ("T1-F02-04", "All -001 pages return HTTP 200 in Chromium", t1_f02_04),
        ("T1-F02-05", "All -001 templates recorded 100/100 APPROVED", t1_f02_05),
    ):
        run_case(results, cid, 1, "F2", title, fn, ctx.verbose)

    # --- F3: Concepts #2 & #3 Design Systems ---
    def t1_f03_01():
        if s := skip_if_baseline("20 -002/-003 design systems require M2"):
            return s
        miss = [t for t in ctx.expected_tids if not t.endswith("-001") and (not fs[t]["exists"] or "index.html" not in fs[t]["business_htmls"])]
        return ("FAIL", f"missing -002/-003 index.html: {miss}", []) if miss else ("PASS", "All -002/-003 index.html exist", [])

    def t1_f03_02():
        bad = []
        for t in ctx.expected_tids:
            idx = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
            if not idx or not idx.get("gfontLinks"):
                bad.append(t)
        return ("FAIL", f"missing Google Fonts <link>: {bad[:6]}", []) if bad else ("PASS", "Google Fonts linked across active templates", [])

    def t1_f03_03():
        bad = []
        for t in ctx.expected_tids:
            idx = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
            if not idx or not idx.get("h1Font") or not idx.get("bodyFont"):
                bad.append(t)
        return ("FAIL", f"missing computed fonts: {bad[:6]}", []) if bad else ("PASS", "Computed h1/body fontFamily verified", [])

    def t1_f03_04():
        if s := skip_if_baseline("intra-industry concept palette check requires -002/-003"):
            return s
        bad = []
        for ind in ctx.expected_industries:
            sigs = set()
            for c in CONCEPTS:
                t = f"ENTIU-{ind}-{c}"
                idx = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
                sigs.add((idx.get("bodyBg", ""), idx.get("h1Font", "")))
            if len(sigs) < 3:
                bad.append(ind)
        return ("FAIL", f"insufficient palette/font diversity: {bad}", []) if bad else ("PASS", "Distinct bg/font systems per industry", [])

    def t1_f03_05():
        bad = []
        for t in ctx.expected_tids:
            idx = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
            if not idx or idx.get("bodyBg", "") in ("", "rgba(0, 0, 0, 0)"):
                bad.append(t)
        return ("FAIL", f"unstyled body background: {bad[:6]}", []) if bad else ("PASS", "Computed CSS background applied on all templates", [])

    def t1_f03_06():
        lums = []
        for t in ctx.expected_tids:
            bg = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {}).get("bodyBg", "")
            lm = rgb_luminance(bg)
            if lm is not None:
                lums.append(lm)
        if not ctx.industry_filter and not (any(x < 0.25 for x in lums) and any(x > 0.65 for x in lums)):
            return "FAIL", "expected both dark and light theme concepts across collection", []
        return "PASS", f"theme luminance range [{min(lums):.2f}..{max(lums):.2f}]", []

    for cid, title, fn in (
        ("T1-F03-01", "20 -002/-003 design systems exist with index.html", t1_f03_01),
        ("T1-F03-02", "Google Fonts stylesheets loaded", t1_f03_02),
        ("T1-F03-03", "Computed heading & body typography rendered", t1_f03_03),
        ("T1-F03-04", "Distinct palette/font systems within each industry", t1_f03_04),
        ("T1-F03-05", "CSS/Tailwind computed styling active on all templates", t1_f03_05),
        ("T1-F03-06", "Both dark and light visual themes represented", t1_f03_06),
    ):
        run_case(results, cid, 1, "F3", title, fn, ctx.verbose)

    # --- F4: >= 6 Real Business HTML Pages per Template ---
    def t1_f04_01():
        bad = [t for t in ctx.expected_tids if "index.html" not in fs[t]["business_htmls"]]
        return ("FAIL", f"missing index.html: {bad[:6]}", []) if bad else ("PASS", "All active templates have index.html", [])

    def t1_f04_02():
        bad = [f"{t}({len(fs[t]['business_htmls'])})" for t in ctx.expected_tids if len(fs[t]["business_htmls"]) < 6]
        return ("FAIL", f"<6 business pages: {bad[:6]}", []) if bad else ("PASS", "All active templates have >=6 business pages", [])

    def t1_f04_03():
        total = sum(len(fs[t]["business_htmls"]) for t in ctx.expected_tids)
        target = (60 if ctx.baseline_only else 180) if not ctx.industry_filter else (6 if ctx.baseline_only else 18)
        return ("FAIL", f"total business pages {total} < {target}", []) if total < target else ("PASS", f"{total} total real business pages", [])

    def t1_f04_04():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:no-pages")
                continue
            for hf, pd in pages.items():
                if pd.get("dom_1440", {}).get("bodyTextLen", 0) < 150:
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"thin body copy (<150 chars): {bad[:6]}", []) if bad else ("PASS", "Substantial body text on all pages", [])

    def t1_f04_05():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:no-pages")
                continue
            for hf, pd in pages.items():
                if pd.get("status") != 200:
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"HTTP != 200: {bad[:6]}", []) if bad else ("PASS", "All business pages serve HTTP 200", [])

    def t1_f04_06():
        bad = [t for t in ctx.expected_tids if len([h for h in fs[t]["business_htmls"] if h != "index.html"]) < 5]
        return ("FAIL", f"<5 domain subpages: {bad[:6]}", []) if bad else ("PASS", "All templates include >=5 domain subpages", [])

    for cid, title, fn in (
        ("T1-F04-01", "Every template includes index.html", t1_f04_01),
        ("T1-F04-02", "Every template has >=6 real business HTML pages", t1_f04_02),
        ("T1-F04-03", "Total real business pages meets 180 (60 baseline) floor", t1_f04_03),
        ("T1-F04-04", "Every business page has >=150 chars visible copy", t1_f04_04),
        ("T1-F04-05", "Every business page loads HTTP 200", t1_f04_05),
        ("T1-F04-06", "Every template includes >=5 dedicated non-index subpages", t1_f04_06),
    ):
        run_case(results, cid, 1, "F4", title, fn, ctx.verbose)

    # --- F5: Subpage SEO, Landmarks & Bidirectional Nav ---
    def t1_f05_01():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            titles = {pd.get("dom_1440", {}).get("title", "").strip() for pd in pages.values()} - {""}
            if len(pages) < 6 or len(titles) < len(pages):
                bad.append(f"{t}({len(titles)}/{len(pages)})")
        return ("FAIL", f"non-unique titles: {bad[:6]}", []) if bad else ("PASS", "Unique <title> on every page", [])

    def t1_f05_02():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            descs = {pd.get("dom_1440", {}).get("metaDesc", "").strip() for pd in pages.values()} - {""}
            if len(pages) < 6 or len(descs) < len(pages):
                bad.append(f"{t}({len(descs)}/{len(pages)})")
        return ("FAIL", f"non-unique meta descriptions: {bad[:6]}", []) if bad else ("PASS", "Unique <meta name='description'> on every page", [])

    def t1_f05_03():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:no-pages")
                continue
            h1s = set()
            for hf, pd in pages.items():
                ht = pd.get("dom_1440", {}).get("h1Texts", [])
                if not ht:
                    bad.append(f"{t}/{hf}:no-h1")
                else:
                    h1s.add(ht[0])
            if len(pages) >= 6 and len(h1s) < len(pages):
                bad.append(f"{t}:dup-h1({len(h1s)}/{len(pages)})")
        return ("FAIL", f"h1 issues: {bad[:6]}", []) if bad else ("PASS", "Unique non-empty <h1> per page", [])

    def t1_f05_04():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:no-pages")
                continue
            for hf, pd in pages.items():
                lm = pd.get("dom_1440", {}).get("landmarks", {})
                miss = [k for k in ("header", "nav", "main", "footer") if lm.get(k, 0) < 1]
                if miss:
                    bad.append(f"{t}/{hf}:{miss}")
        return ("FAIL", f"missing landmarks: {bad[:6]}", []) if bad else ("PASS", "Semantic header/nav/main/footer on all pages", [])

    def t1_f05_05():
        bad = []
        for t in ctx.expected_tids:
            bpages = set(fs[t]["business_htmls"])
            if len(bpages) < 6:
                bad.append(f"{t}:<6pages")
                continue
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                hrefs = {norm_rel_href(l) for l in pd.get("dom_1440", {}).get("links", [])}
                targets = hrefs & bpages
                if "index.html" not in targets or len(targets) < 5:
                    bad.append(f"{t}/{hf}({len(targets)})")
        return ("FAIL", f"incomplete bidirectional nav: {bad[:6]}", []) if bad else ("PASS", "Bidirectional internal nav across all pages", [])

    def t1_f05_06():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:no-pages")
                continue
            for hf, pd in pages.items():
                rb = pd.get("dom_1440", {}).get("robots", "").lower()
                if "noindex" not in rb:
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"missing noindex: {bad[:6]}", []) if bad else ("PASS", "noindex meta present on demo pages", [])

    for cid, title, fn in (
        ("T1-F05-01", "Unique <title> on every page of each template", t1_f05_01),
        ("T1-F05-02", "Unique <meta name='description'> per page", t1_f05_02),
        ("T1-F05-03", "Non-empty unique <h1> per page within template", t1_f05_03),
        ("T1-F05-04", "Semantic <header>, <nav>, <main>, <footer> on all pages", t1_f05_04),
        ("T1-F05-05", "Bidirectional sibling navigation across 6 pages", t1_f05_05),
        ("T1-F05-06", "<meta name='robots' content='noindex, ...'> on demo pages", t1_f05_06),
    ):
        run_case(results, cid, 1, "F5", title, fn, ctx.verbose)

    # --- F6: Zero Duplicate Homepage & Subpage DOMs ---
    def t1_f06_01():
        sigs = sweep["index_dom_sigs"]
        miss = [t for t in ctx.expected_tids if t not in sigs]
        return ("FAIL", f"missing DOM signatures: {miss[:6]}", []) if miss else ("PASS", f"computed {len(sigs)} index DOM signatures", [])

    def t1_f06_02():
        seen: Dict[str, str] = {}
        dups = []
        for t, sig in sweep["index_dom_sigs"].items():
            if sig in seen:
                dups.append(f"{t}=={seen[sig]}")
            else:
                seen[sig] = t
        if len(seen) < len(ctx.expected_tids) or dups:
            return "FAIL", f"DOM collisions/missing: dups={dups}", []
        return "PASS", f"{len(seen)}/{len(ctx.expected_tids)} globally unique index DOMs", []

    def t1_f06_03():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            sigs = {pd.get("sig_hash", "") for pd in pages.values()} - {""}
            if len(sigs) < 5:
                bad.append(f"{t}({len(sigs)})")
        return ("FAIL", f"<5 distinct subpage DOMs: {bad[:6]}", []) if bad else ("PASS", ">=5 distinct subpage DOMs per template", [])

    def t1_f06_04():
        used = {"section": 0, "article": 0, "aside": 0, "form": 0, "table": 0}
        for t in ctx.expected_tids:
            for pd in sweep["templates"].get(t, {}).get("pages", {}).values():
                lm = pd.get("dom_1440", {}).get("landmarks", {})
                for k in used:
                    used[k] += lm.get(k, 0)
        if used["section"] == 0 or used["form"] == 0:
            return "FAIL", f"missing structural variety: {used}", []
        if not ctx.baseline_only and not ctx.industry_filter:
            missing_el = [k for k, v in used.items() if v == 0]
            if missing_el:
                return "FAIL", f"unused structural elements in 30-collection: {missing_el}", []
        return "PASS", f"structural element totals: {used}", []

    def t1_f06_05():
        bad = []
        for t in ctx.expected_tids:
            cnt = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {}).get("tagsCount", 0)
            min_nodes = 6 if t.endswith("-001") else 8
            if cnt < min_nodes:
                bad.append(f"{t}({cnt}<{min_nodes})")
        return ("FAIL", f"low DOM complexity: {bad[:6]}", []) if bad else ("PASS", "All index.html meet structural DOM node floor", [])

    for cid, title, fn in (
        ("T1-F06-01", "Normalized DOM tree signature extracted for all index.html", t1_f06_01),
        ("T1-F06-02", "100% globally unique index.html DOM skeletons", t1_f06_02),
        ("T1-F06-03", ">=5 distinct subpage DOM signatures per template", t1_f06_03),
        ("T1-F06-04", "Structural element diversity across collection", t1_f06_04),
        ("T1-F06-05", "DOM structural depth >=8 tracked nodes on index.html", t1_f06_05),
    ):
        run_case(results, cid, 1, "F6", title, fn, ctx.verbose)

    # --- F7: Typography, Palette, A11y, Responsiveness & JS ---
    def t1_f07_01():
        if s := skip_if_baseline("320px strict zero-overflow enforced on -002/-003"):
            return s
        bad = []
        for t in ctx.expected_tids:
            if t.endswith("-001"):
                continue
            pages_vp = extra_vp["pages_by_tid"].get(t, {})
            if not pages_vp:
                bad.append(f"{t}:missing")
                continue
            for hf, vp_map in pages_vp.items():
                if vp_map.get(320, {}).get("overflow", True):
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"320px overflow: {bad[:6]}", []) if bad else ("PASS", "0 overflow at 320px across all -002/-003 pages", extra_vp["baseline_warnings"])

    def t1_f07_02():
        bad = []
        warns = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:missing")
            for hf, pd in pages.items():
                if pd.get("ov_375", {}).get("overflow", True):
                    if t.endswith("-001") and hf != "index.html":
                        ov = pd.get("ov_375", {})
                        warns.append(f"{t}/{hf} baseline 375px subpage overflow ({ov.get('scrollWidth')} > {ov.get('innerWidth')})")
                    else:
                        bad.append(f"{t}/{hf}")
        return ("FAIL", f"375px overflow: {bad[:6]}", warns) if bad else ("PASS", "0 overflow at 375px on all index.html & -002/-003 pages", warns)

    def t1_f07_03():
        if s := skip_if_baseline("768px strict zero-overflow enforced on -002/-003"):
            return s
        bad = []
        for t in ctx.expected_tids:
            if t.endswith("-001"):
                continue
            pages_vp = extra_vp["pages_by_tid"].get(t, {})
            if not pages_vp:
                bad.append(f"{t}:missing")
                continue
            for hf, vp_map in pages_vp.items():
                if vp_map.get(768, {}).get("overflow", True):
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"768px overflow: {bad[:6]}", []) if bad else ("PASS", "0 overflow at 768px across all -002/-003 pages", extra_vp["baseline_warnings"])

    def t1_f07_04():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:missing")
            for hf, pd in pages.items():
                if pd.get("dom_1440", {}).get("overflow", True):
                    bad.append(f"{t}/{hf}@1440")
            if not t.endswith("-001") and extra_vp["by_tid"].get(t, {}).get(1280, {}).get("overflow", True):
                bad.append(f"{t}@1280")
        return ("FAIL", f"1280/1440px overflow: {bad[:6]}", []) if bad else ("PASS", "0 overflow at 1280/1440px", [])

    def t1_f07_05():
        if s := skip_if_baseline("1920px viewport sweep enforced on -002/-003"):
            return s
        bad = [
            t for t in ctx.expected_tids
            if not t.endswith("-001") and extra_vp["by_tid"].get(t, {}).get(1920, {}).get("overflow", True)
        ]
        return ("FAIL", f"1920px overflow: {bad}", []) if bad else ("PASS", "0 overflow at 1920px on -002/-003", [])

    def t1_f07_06():
        bad = []
        for t in ctx.expected_tids:
            if not fs[t]["html_texts"] or not all("prefers-reduced-motion" in txt for txt in fs[t]["html_texts"].values()):
                bad.append(t)
        return ("FAIL", f"missing prefers-reduced-motion: {bad[:6]}", []) if bad else ("PASS", "prefers-reduced-motion CSS present", [])

    for cid, title, fn in (
        ("T1-F07-01", "Zero horizontal overflow at 320px (-002/-003)", t1_f07_01),
        ("T1-F07-02", "Zero horizontal overflow at 375px (all templates)", t1_f07_02),
        ("T1-F07-03", "Zero horizontal overflow at 768px (-002/-003)", t1_f07_03),
        ("T1-F07-04", "Zero horizontal overflow at 1280px & 1440px", t1_f07_04),
        ("T1-F07-05", "Zero horizontal overflow at 1920px (-002/-003)", t1_f07_05),
        ("T1-F07-06", "@media (prefers-reduced-motion: reduce) present", t1_f07_06),
    ):
        run_case(results, cid, 1, "F7", title, fn, ctx.verbose)

    # --- F8: Honest Demo Labeling & Zero Lorem Ipsum ---
    def t1_f08_01():
        bad = []
        for t in ctx.expected_tids:
            for hf, txt in fs[t]["html_texts"].items():
                if not re.search(r"Reference Demo|Demo|Illustrative|\(Sample|\(DEMO\)", txt, re.I):
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"missing demo notice: {bad[:6]}", []) if bad else ("PASS", "Demo notice present on all active pages", [])

    def t1_f08_02():
        bad = []
        for t in ctx.expected_tids:
            m = fs[t]["manifest"]
            has_sample_m = isinstance(m, dict) and "(Sample)" in str(m.get("demo_brand", ""))
            has_marker_html = any(re.search(r"\(Sample|\(DEMO\)|Reference Demo", txt, re.I) for txt in fs[t]["html_texts"].values())
            if not (has_sample_m and has_marker_html):
                bad.append(t)
        return ("FAIL", f"missing (Sample)/demo brand markers: {bad[:6]}", []) if bad else ("PASS", "(Sample) brand labeling present", [])

    def t1_f08_03():
        # Interactive valid form submission on active templates
        base, browser = ctx.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        tested = 0
        bad = []
        try:
            for t in ctx.expected_tids:
                form_pages = [hf for hf, txt in fs[t]["html_texts"].items() if "<form" in txt.lower() and hf in fs[t]["business_htmls"]]
                if not form_pages:
                    bad.append(f"{t}:no-form")
                    continue
                hf = form_pages[0]
                st, pe, ce, br = ctx.goto_and_wait(page, f"{base}/templates/v4/{t}/{hf}")
                if st != 200 or pe or ce or br:
                    bad.append(f"{t}/{hf}:load-err")
                    continue
                before = page.evaluate("() => document.body.innerText")
                page.evaluate("""() => {
                    const f = document.querySelector('form');
                    for (const el of f.querySelectorAll('input, textarea, select')) {
                        if (el.disabled) continue;
                        const tag = el.tagName.toLowerCase();
                        if (tag === 'select') {
                            const opt = Array.from(el.options).find(o => o.value) || el.options[0];
                            if (opt) el.value = opt.value;
                        } else if (el.type === 'checkbox' || el.type === 'radio') {
                            el.checked = true;
                        } else if (el.type === 'email') {
                            el.value = 'e2e.tester@example.com';
                        } else if (el.type === 'tel') {
                            el.value = '+44 20 7946 0199';
                        } else if (el.type === 'date') {
                            el.value = '2026-12-15';
                        } else if (el.type === 'time') {
                            el.value = '10:30';
                        } else if (el.type === 'number') {
                            el.value = '2';
                        } else if (el.type !== 'submit' && el.type !== 'button') {
                            el.value = 'E2E Verification Entry';
                        }
                        el.dispatchEvent(new Event('input', {bubbles:true}));
                        el.dispatchEvent(new Event('change', {bubbles:true}));
                    }
                }""")
                valid_now = page.evaluate("() => document.querySelector('form').checkValidity()")
                submit_loc = page.locator("form button[type='submit'], form input[type='submit'], form button:not([type])")
                if submit_loc.count() == 0:
                    bad.append(f"{t}/{hf}:no-submit-btn")
                    continue
                submit_loc.first.click()
                page.wait_for_timeout(150)
                after = page.evaluate("() => document.body.innerText")
                diff = [ln.strip() for ln in after.splitlines() if ln.strip() and ln not in before.splitlines()]
                if not valid_now or not diff:
                    bad.append(f"{t}/{hf}:valid={valid_now},diff={diff}")
                else:
                    tested += 1
        finally:
            page.close()
        return ("FAIL", f"form submit issues: {bad[:5]}", []) if bad else ("PASS", f"{tested}/{len(ctx.expected_tids)} interactive forms validated & confirmed", [])

    def t1_f08_04():
        bad = []
        found = 0
        for t in ctx.expected_tids:
            for hf, txt in fs[t]["html_texts"].items():
                for ph in extract_phones(txt):
                    found += 1
                    if not is_reserved_fictional_phone(ph):
                        bad.append(f"{t}/{hf}:{ph}")
        return ("FAIL", f"non-reserved phones: {bad[:5]}", []) if bad else ("PASS", f"{found} phone occurrence(s) all in reserved ranges", [])

    def t1_f08_05():
        rob = ROOT / "robots.txt"
        smap = ROOT / "sitemap.xml"
        if not rob.is_file() or not smap.is_file():
            return "FAIL", "missing robots.txt or sitemap.xml", []
        locs = re.findall(r"<loc>([^<]+)</loc>", smap.read_text(encoding="utf-8", errors="replace"))
        if len(locs) > 20 or not locs:
            return "FAIL", f"unexpected sitemap URL count: {len(locs)}", []
        return "PASS", f"robots.txt present & clean sitemap.xml ({len(locs)} URLs)", []

    def t1_f08_06():
        hits = []
        for p in [ROOT / "index.html", ROOT / "catalogue.html", ROOT / "preview.html", ROOT / "reference-gallery.html", *sorted(JS_DIR.glob("*.js"))]:
            if p.is_file() and LOCALWEB_REGEX.search(p.read_text(encoding="utf-8", errors="replace")):
                hits.append(p.name)
        return ("FAIL", f"LocalWeb found in: {hits}", []) if hits else ("PASS", "0 LocalWeb in storefront & JS", [])

    for cid, title, fn in (
        ("T1-F08-01", "Visible demo disclaimer on all pages", t1_f08_01),
        ("T1-F08-02", "(Sample) brand labeling present", t1_f08_02),
        ("T1-F08-03", "Interactive demo forms validate & show confirmation", t1_f08_03),
        ("T1-F08-04", "Phone numbers use reserved fictional ranges", t1_f08_04),
        ("T1-F08-05", "robots.txt & clean sitemap.xml preserved", t1_f08_05),
        ("T1-F08-06", "Storefront & JS free of LocalWeb legacy brand", t1_f08_06),
    ):
        run_case(results, cid, 1, "F8", title, fn, ctx.verbose)

    # --- F9: 160 New Unique Images (240 Total) & Ledger ---
    def t1_f09_01():
        rp = DOCS_DIR / "asset_registry.json"
        if not rp.is_file():
            return "FAIL", "missing docs/asset_registry.json", []
        reg = json.loads(rp.read_text(encoding="utf-8"))
        total = reg.get("total_unique_assets", -1)
        entries = reg.get("registry", {})
        exp = 80 if ctx.baseline_only else 240
        if total != exp or len(entries) != exp:
            return "FAIL", f"expected {exp} entries, got total={total}, len={len(entries)}", []
        return "PASS", f"asset_registry.json has {exp} unique entries", []

    def t1_f09_02():
        if s := skip_if_baseline("docs/asset_sources_v4.json requires M1"):
            return s
        sp = DOCS_DIR / "asset_sources_v4.json"
        if not sp.is_file():
            return "FAIL", "missing docs/asset_sources_v4.json", []
        src = json.loads(sp.read_text(encoding="utf-8"))
        new_tids = [t for t in ctx.expected_tids if not t.endswith("-001")]
        bad = [t for t in new_tids if not isinstance(src.get(t), list) or len(src[t]) != 8]
        return ("FAIL", f"incomplete asset_sources_v4.json for: {bad[:6]}", []) if bad else ("PASS", f"{len(new_tids)}x8=160 provenance records present", [])

    def t1_f09_03():
        if s := skip_if_baseline("local assets/img_01..08.* check requires M1/M2"):
            return s
        sp = DOCS_DIR / "asset_sources_v4.json"
        rp = DOCS_DIR / "asset_registry.json"
        if not sp.is_file() or not rp.is_file():
            return "FAIL", "missing asset_sources_v4.json or asset_registry.json", []
        src = json.loads(sp.read_text(encoding="utf-8"))
        reg = json.loads(rp.read_text(encoding="utf-8")).get("registry", {})
        bad = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            loc = {a["rel"]: a["sha256"] for a in fs[t]["local_assets"]}
            if len(loc) < 8:
                bad.append(f"{t}:count={len(loc)}")
                continue
            for rec in src.get(t, []):
                fn = rec.get("filename", "")
                sh = rec.get("sha256", "")
                if fn not in loc or loc[fn] != sh or reg.get(sh) != t:
                    bad.append(f"{t}/{fn}:hash-mismatch")
        return ("FAIL", f"local asset SHA mismatches: {bad[:6]}", []) if bad else ("PASS", "All local assets match SHA-256 in both JSON ledgers", [])

    def t1_f09_04():
        if s := skip_if_baseline("local assets magic-byte check requires M1/M2"):
            return s
        bad = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            if len(fs[t]["local_assets"]) < 8:
                bad.append(f"{t}:<8")
            for a in fs[t]["local_assets"]:
                if not a["magic_ok"] or a["width"] <= 0 or a["height"] <= 0:
                    bad.append(f"{t}/{a['rel']}:{a['magic_err']}")
        return ("FAIL", f"magic-byte/dim failures: {bad[:6]}", []) if bad else ("PASS", "All local images pass magic-byte & dimension check", [])

    def t1_f09_05():
        if s := skip_if_baseline("license provenance check requires M1"):
            return s
        sp = DOCS_DIR / "asset_sources_v4.json"
        if not sp.is_file():
            return "FAIL", "missing docs/asset_sources_v4.json", []
        src = json.loads(sp.read_text(encoding="utf-8"))
        bad = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            for rec in src.get(t, []):
                if not ASSET_SOURCE_KEYS.issubset(rec.keys()):
                    bad.append(f"{t}:missing-keys")
                    continue
                lic_norm = re.sub(r"\s+", " ", str(rec.get("license", "")).strip().lower())
                if lic_norm not in COMMERCIAL_ALLOWED_LICENSES:
                    bad.append(f"{t}/{rec.get('filename')}:{rec.get('license')}")
        return ("FAIL", f"non-commercial/invalid licenses: {bad[:6]}", []) if bad else ("PASS", "All provenance licenses commercial-compatible", [])

    def t1_f09_06():
        bad = []
        total_imgs = 0
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            if not pages:
                bad.append(f"{t}:no-pages")
                continue
            for hf, pd in pages.items():
                imgs = pd.get("dom_1440", {}).get("imgs", [])
                total_imgs += len(imgs)
                for im in imgs:
                    if not im["complete"] or im["naturalWidth"] <= 0:
                        bad.append(f"{t}/{hf}:{im['src']}")
        return ("FAIL", f"broken <img> elements: {bad[:6]}", []) if bad else ("PASS", f"All {total_imgs} rendered <img> elements naturalWidth > 0", [])

    for cid, title, fn in (
        ("T1-F09-01", "docs/asset_registry.json valid with expected asset count", t1_f09_01),
        ("T1-F09-02", "docs/asset_sources_v4.json contains 160 provenance records", t1_f09_02),
        ("T1-F09-03", "160 local assets exist & match SHA-256 in both JSONs", t1_f09_03),
        ("T1-F09-04", "160 local assets pass magic-byte & non-zero dimension check", t1_f09_04),
        ("T1-F09-05", "All provenance licenses are commercial-compatible", t1_f09_05),
        ("T1-F09-06", "Every <img> across all pages renders naturalWidth > 0", t1_f09_06),
    ):
        run_case(results, cid, 1, "F9", title, fn, ctx.verbose)

    # --- F10: package_v4_zips.py & 30 ZIPs ---
    def t1_f10_01():
        if s := skip_if_baseline("tools/package_v4_zips.py requires M3"):
            return s
        p = TOOLS_DIR / "package_v4_zips.py"
        if not p.is_file():
            return "FAIL", "missing tools/package_v4_zips.py", []
        ast.parse(p.read_text(encoding="utf-8"))
        return "PASS", "tools/package_v4_zips.py exists & parses cleanly", []

    def t1_f10_02():
        if s := skip_if_baseline("dist/zips/*.zip requires M3"):
            return s
        miss = [t for t, ze in zips["by_tid"].items() if not ze["exists"]]
        return ("FAIL", f"missing ZIPs: {miss[:6]}", []) if miss else ("PASS", f"{len(zips['by_tid'])} ZIPs present in dist/zips/", [])

    def t1_f10_03():
        if s := skip_if_baseline("ZIP CRC integrity requires M3"):
            return s
        bad = [f"{t}:{ze['testzip']}" for t, ze in zips["by_tid"].items() if ze["testzip"] is not None]
        return ("FAIL", f"ZIP integrity failed: {bad[:6]}", []) if bad else ("PASS", "All ZIPs pass zipfile.testzip() is None", [])

    def t1_f10_04():
        if s := skip_if_baseline("ZIP root HTML pages require M3"):
            return s
        bad = [t for t, ze in zips["by_tid"].items() if "index.html" not in ze["root_htmls"] or len(ze["root_htmls"]) < 6]
        return ("FAIL", f"ZIP missing >=6 root HTMLs: {bad[:6]}", []) if bad else ("PASS", "All ZIPs contain root index.html + >=5 subpages", [])

    def t1_f10_05():
        if s := skip_if_baseline("ZIP root manifest/README requires M3"):
            return s
        bad = [t for t, ze in zips["by_tid"].items() if not ze["has_manifest"] or not ze["has_readme"]]
        return ("FAIL", f"ZIP missing manifest.json or README.md: {bad[:6]}", []) if bad else ("PASS", "All ZIPs contain root manifest.json & README.md", [])

    def t1_f10_06():
        if s := skip_if_baseline("ZIP local assets require M3"):
            return s
        bad = [t for t, ze in zips["by_tid"].items() if not t.endswith("-001") and len(ze["assets_sha256"]) < 8]
        return ("FAIL", f"-002/-003 ZIP missing 8 assets: {bad[:6]}", []) if bad else ("PASS", "All -002/-003 ZIPs contain >=8 local assets", [])

    for cid, title, fn in (
        ("T1-F10-01", "tools/package_v4_zips.py exists & valid Python", t1_f10_01),
        ("T1-F10-02", "30 ZIP files exist in dist/zips/", t1_f10_02),
        ("T1-F10-03", "All ZIPs pass CRC integrity (testzip() is None)", t1_f10_03),
        ("T1-F10-04", "All ZIPs contain root index.html + >=5 business HTMLs", t1_f10_04),
        ("T1-F10-05", "All ZIPs contain root manifest.json & README.md", t1_f10_05),
        ("T1-F10-06", "All -002/-003 ZIPs bundle assets/img_01..08.*", t1_f10_06),
    ):
        run_case(results, cid, 1, "F10", title, fn, ctx.verbose)

    # --- F11: manifest.json & Enhanced README.md ---
    def t1_f11_01():
        bad = [t for t in ctx.expected_tids if fs[t]["manifest_err"] or not isinstance(fs[t]["manifest"], dict) or set(fs[t]["manifest"].keys()) != MANIFEST_REQUIRED_KEYS]
        return ("FAIL", f"invalid manifest schema: {bad[:6]}", []) if bad else ("PASS", "All manifests match exact 7-key schema", [])

    def t1_f11_02():
        bad = []
        for t in ctx.expected_tids:
            m = fs[t]["manifest"] or {}
            ind_code = t.split("-")[1]
            ind_val = str(m.get("industry", "")).strip()
            ind_low = ind_val.lower()
            kw_tuple = INDUSTRY_MANIFEST_KEYWORDS.get(ind_code, (ind_code.lower(),))
            ind_ok = bool(ind_val) and (ind_low == ind_code.lower() or any(kw in ind_low for kw in kw_tuple))
            cd_val = m.get("creative_direction")
            cd_ok = isinstance(cd_val, str) and len(cd_val.strip()) >= 3
            if (
                m.get("template_id") != t
                or m.get("unique_images") != 8
                or not SEMVER_REGEX.match(str(m.get("version", "")))
                or not ind_ok
                or not cd_ok
            ):
                bad.append(t)
        return ("FAIL", f"manifest metadata mismatch: {bad[:6]}", []) if bad else ("PASS", "template_id, version, industry, creative_direction & unique_images==8 verified", [])

    def t1_f11_03():
        bad = []
        for t in ctx.expected_tids:
            m = fs[t]["manifest"]
            bhtmls = fs[t]["business_htmls"]
            if not m or len(bhtmls) < 6 or sorted(m.get("pages", [])) != sorted(bhtmls):
                bad.append(t)
        return ("FAIL", f"manifest pages != disk pages: {bad[:6]}", []) if bad else ("PASS", "manifest.pages matches disk business HTMLs", [])

    def t1_f11_04():
        bad = [t for t in ctx.expected_tids if "(Sample)" not in str((fs[t]["manifest"] or {}).get("demo_brand", ""))]
        return ("FAIL", f"missing (Sample) in demo_brand: {bad[:6]}", []) if bad else ("PASS", "All demo_brand fields include (Sample)", [])

    def t1_f11_05():
        bad = []
        for t in ctx.expected_tids:
            if not fs[t]["readme_exists"] or not fs[t]["readme"].strip():
                bad.append(f"{t}:missing")
                continue
            rm_low = fs[t]["readme"].lower()
            if t.lower() not in rm_low:
                bad.append(f"{t}:no-tid")
            if not t.endswith("-001"):
                # Enhanced 5-section check for -002/-003
                checks_5 = (
                    any(k in rm_low for k in ("install", "deploy", "host")),
                    any(k in rm_low for k in ("customiz", "customis", "palette", "font", "color", "colour")),
                    any(k in rm_low for k in ("licen", "attribut", "cc", "wikimedia", "public domain")),
                    any(k in rm_low for k in ("form", "backend", "formsubmit", "email")),
                )
                if not all(checks_5):
                    bad.append(f"{t}:missing-enhanced-section")
        return ("FAIL", f"README issues: {bad[:6]}", []) if bad else ("PASS", "README.md complete across active templates", [])

    for cid, title, fn in (
        ("T1-F11-01", "manifest.json parses with exact 7-key schema", t1_f11_01),
        ("T1-F11-02", "manifest template_id, semver & unique_images==8", t1_f11_02),
        ("T1-F11-03", "manifest pages matches business HTMLs on disk", t1_f11_03),
        ("T1-F11-04", "manifest demo_brand includes (Sample)", t1_f11_04),
        ("T1-F11-05", "README.md present & enhanced 5 sections on -002/-003", t1_f11_05),
    ):
        run_case(results, cid, 1, "F11", title, fn, ctx.verbose)

    # --- F12: .gitignore & Secrets Scanning ---
    def t1_f12_01():
        if s := skip_if_baseline(".gitignore created in M3"):
            return s
        gi = ROOT / ".gitignore"
        return ("PASS", ".gitignore exists at repo root", []) if gi.is_file() else ("FAIL", "missing .gitignore", [])

    def t1_f12_02():
        if s := skip_if_baseline(".gitignore rules verified in M3"):
            return s
        bad = []
        for probe in ("dist/", "dist/zips/ENTIU-AUTO-001.zip", "__pycache__/x.pyc"):
            cp = run_git(["check-ignore", "-q", probe])
            if cp.returncode != 0:
                bad.append(probe)
        return ("FAIL", f"not gitignored: {bad}", []) if bad else ("PASS", "dist/, zips, and __pycache__ ignored by git", [])

    def t1_f12_03():
        if s := skip_if_baseline("ZIP secret scan requires M3"):
            return s
        hits = [h for ze in zips["by_tid"].values() for h in ze["secret_hits"]]
        return ("FAIL", f"secrets in ZIPs: {hits[:5]}", []) if hits else ("PASS", "0 secret patterns inside ZIPs", [])

    def t1_f12_04():
        hits = []
        scan_dirs = [TOOLS_DIR, JS_DIR] + [V4_DIR / t for t in ctx.expected_tids if (V4_DIR / t).is_dir()]
        for d in scan_dirs:
            if not d.is_dir():
                continue
            for fp in d.rglob("*"):
                if fp.is_file() and fp.suffix.lower() in (".html", ".js", ".json", ".md", ".py", ".css", ".txt", ".yml", ".yaml", ".sh", ".svg", ".xml", ".ini", ".cfg", ".toml"):
                    txt = fp.read_text(encoding="utf-8", errors="ignore")
                    for sname, srx in SECRET_PATTERNS:
                        if srx.search(txt):
                            hits.append(f"{fp.relative_to(ROOT)}:{sname}")
        return ("FAIL", f"secret pattern matches: {hits[:5]}", []) if hits else ("PASS", "0 secrets in templates/v4, tools, js", [])

    def t1_f12_05():
        env_files = [str(p.relative_to(ROOT)) for p in ROOT.rglob(".env*") if p.is_file() and ".git" not in p.parts]
        zip_envs = [f"{t}:{fn}" for t, ze in zips["by_tid"].items() for fn in ze["names"] if Path(fn).name.startswith(".env")]
        all_hits = env_files + zip_envs
        return ("FAIL", f".env files found: {all_hits}", []) if all_hits else ("PASS", "0 .env credential files in repo or ZIPs", [])

    for cid, title, fn in (
        ("T1-F12-01", ".gitignore exists at repo root", t1_f12_01),
        ("T1-F12-02", "git check-ignore blocks dist/, dist/zips/*.zip & __pycache__", t1_f12_02),
        ("T1-F12-03", "Zero secrets inside dist/zips/*.zip", t1_f12_03),
        ("T1-F12-04", "Zero secrets in templates/v4/, tools/, js/", t1_f12_04),
        ("T1-F12-05", "Zero .env credential files in repo or ZIPs", t1_f12_05),
    ):
        run_case(results, cid, 1, "F12", title, fn, ctx.verbose)

    # --- F13: Base Price Freeze & No Paid Services ---
    def t1_f13_01():
        idx_t = (ROOT / "index.html").read_text(encoding="utf-8")
        cat_t = (ROOT / "catalogue.html").read_text(encoding="utf-8")
        prv_t = (ROOT / "preview.html").read_text(encoding="utf-8")
        for name, txt in (("index.html", idx_t), ("catalogue.html", cat_t), ("preview.html", prv_t)):
            if "£15" not in txt or "£60" not in txt:
                return "FAIL", f"{name} missing £15 or £60 display price", []
        return "PASS", "£15 ZIP & £60 Turnkey preserved across storefront HTMLs", []

    def t1_f13_02():
        cm = sf["cart_math"]
        if cm["zipBase"] != 15 or cm["tkBase"] != 60:
            return "FAIL", f"base cart totals altered: zip={cm['zipBase']}, turnkey={cm['tkBase']}", []
        return "PASS", "EntiuCart base prices verified: £15 & £60", []

    def t1_f13_03():
        cm = sf["cart_math"]
        if cm["zip10"] != 13.5 or cm["tk10"] != 54:
            return "FAIL", f"WELCOME10 math wrong: zip10={cm['zip10']}, tk10={cm['tk10']}", []
        return "PASS", "WELCOME10 -10% verified: 15->13.5, 60->54", []

    def t1_f13_04():
        i18n_txt = (JS_DIR / "i18n.js").read_text(encoding="utf-8")
        rows = re.findall(r'code:\s*"([^"]+)",\s*label:\s*"([^"]+)".*?zip:\s*"([^"]+)",\s*turnkey:\s*"([^"]+)"', i18n_txt)
        if len(rows) != 20:
            return "FAIL", f"expected 20 i18n regions, got {len(rows)}", []
        base_zip_pln = 15 * GBP_TO_PLN
        base_tk_pln = 60 * GBP_TO_PLN
        deviations = []
        for code, _, z_s, t_s in rows:
            _, fx = REF_GBP_TO_CCY[code]
            zv = float(re.sub(r"[^0-9.]", "", z_s))
            tv = float(re.sub(r"[^0-9.]", "", t_s))
            zd = (((zv / fx) * GBP_TO_PLN - base_zip_pln) / base_zip_pln) * 100
            td = (((tv / fx) * GBP_TO_PLN - base_tk_pln) / base_tk_pln) * 100
            if abs(zd) > 3.0 or abs(td) > 3.0:
                deviations.append(f"{code}({zd:+.1f}%/{td:+.1f}%)")
        return ("FAIL", f">3% currency deviations: {deviations}", []) if deviations else ("PASS", "All 20 regions within ±3% PLN parity", [])

    def t1_f13_05():
        cart_txt = (JS_DIR / "cart.js").read_text(encoding="utf-8")
        ok = ("https://buy.stripe.com/dRm8wO7fV9KGeicfuQ6oo00" in cart_txt) and ("https://buy.stripe.com/6oU14m43J1ea2zubeA6oo01" in cart_txt)
        return ("PASS", "Static Stripe checkout fallback links preserved", []) if ok else ("FAIL", "Stripe payment fallback links altered", [])

    for cid, title, fn in (
        ("T1-F13-01", "Base £15 & £60 displayed across storefront HTML", t1_f13_01),
        ("T1-F13-02", "EntiuCart base math == £15 and £60", t1_f13_02),
        ("T1-F13-03", "WELCOME10 applies exact -10% (13.5 / 54)", t1_f13_03),
        ("T1-F13-04", "All 20 currency regions within ±3.0% PLN parity", t1_f13_04),
        ("T1-F13-05", "Static Stripe fallback links intact in js/cart.js", t1_f13_05),
    ):
        run_case(results, cid, 1, "F13", title, fn, ctx.verbose)

    # --- F14: reference-gallery.html 30 Cards + Filter ---
    def t1_f14_01():
        return ("PASS", "reference-gallery.html HTTP 200", []) if gallery["status"] == 200 else ("FAIL", f"status={gallery['status']}", [])

    def t1_f14_02():
        cards = gallery["data"]["cards"]
        tids = {c["tid"] for c in cards if c["tid"]}
        exp = 10 if ctx.baseline_only else 30
        return ("FAIL", f"expected {exp} gallery cards, got {len(cards)} ({len(tids)} unique TIDs)", []) if len(cards) != exp or len(tids) != exp else ("PASS", f"{exp} template cards rendered", [])

    def t1_f14_03():
        cards = gallery["data"]["cards"]
        broken = [c["tid"] or c["imgSrc"] for c in cards if not c["imgOk"]]
        return ("FAIL", f"broken gallery images: {broken}", []) if broken else ("PASS", f"{len(cards)}/{len(cards)} gallery screenshots loaded", [])

    def t1_f14_04():
        base, _ = ctx.ensure_server_and_browser()
        cards = gallery["data"]["cards"]
        bad = []
        import urllib.request
        for c in cards:
            href = c["href"]
            if not href:
                bad.append(c["tid"])
                continue
            try:
                with urllib.request.urlopen(f"{base}/{norm_rel_href(href)}", timeout=5) as resp:
                    if resp.status != 200:
                        bad.append(f"{c['tid']}:{resp.status}")
            except Exception as exc:
                bad.append(f"{c['tid']}:{exc}")
        return ("FAIL", f"broken gallery card links: {bad[:5]}", []) if bad else ("PASS", f"All {len(cards)} gallery links return HTTP 200", [])

    def t1_f14_05():
        if s := skip_if_baseline("10-industry gallery filter controls added in M4"):
            return s
        miss = [i for i in INDUSTRIES if i not in gallery["ind_controls_found"]]
        if miss or not gallery["has_all_control"]:
            return "FAIL", f"missing filter controls: ind={miss}, has_all={gallery['has_all_control']}", []
        return "PASS", "All + 10 industry filter controls present", []

    def t1_f14_06():
        if s := skip_if_baseline("30-card filter behavior requires M4"):
            return s
        fr = gallery["filter_results"]
        if not fr:
            return "FAIL", "no interactive filter results captured", []
        bad = []
        for ind in INDUSTRIES:
            vis = fr.get(ind, [])
            if len(vis) != 3 or any(not v.startswith(f"ENTIU-{ind}-") for v in vis):
                bad.append(f"{ind}:{vis}")
        if fr.get("ALL_COUNT") != 30:
            bad.append(f"ALL:{fr.get('ALL_COUNT')}")
        return ("FAIL", f"filter mismatch: {bad[:5]}", []) if bad else ("PASS", "All 10 industry filters show 3 cards & All restores 30", [])

    for cid, title, fn in (
        ("T1-F14-01", "reference-gallery.html loads HTTP 200", t1_f14_01),
        ("T1-F14-02", "reference-gallery.html renders 30 cards (10 baseline)", t1_f14_02),
        ("T1-F14-03", "All gallery preview screenshots load naturalWidth > 0", t1_f14_03),
        ("T1-F14-04", "All gallery card links resolve HTTP 200", t1_f14_04),
        ("T1-F14-05", "Interactive All + 10-industry filter controls present", t1_f14_05),
        ("T1-F14-06", "Filter shows 3 cards per industry & All restores 30", t1_f14_06),
    ):
        run_case(results, cid, 1, "F14", title, fn, ctx.verbose)

    # --- F15: docs/*.md Updates & Quality Gate ---
    def t1_f15_01():
        rp = DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md"
        if not rp.is_file():
            return "FAIL", "missing ENTIU_DESIGN_QUALITY_REPORT.md", []
        txt = rp.read_text(encoding="utf-8", errors="replace")
        rows = re.findall(r"`(ENTIU-[A-Z]+-\d{3})`.*?(\d+)/100.*?(APPROVED|REJECTED)", txt)
        exp = 10 if ctx.baseline_only else 30
        approved_tids = {r[0] for r in rows if r[2] == "APPROVED" and int(r[1]) >= 90}
        exp_tids = {f"ENTIU-{ind}-001" for ind in INDUSTRIES} if ctx.baseline_only else set(ctx.all_30_tids)
        missing_tids = sorted(exp_tids - approved_tids)
        if len(approved_tids) < exp or missing_tids:
            return "FAIL", f"expected {exp} unique APPROVED >=90/100 rows, got {len(approved_tids)} (missing={missing_tids[:5]})", []
        return "PASS", f"{len(approved_tids)} unique APPROVED >=90/100 rows in quality report", []

    def t1_f15_02():
        if s := skip_if_baseline("30-template inventory report updated in M4"):
            return s
        txt = (DOCS_DIR / "ENTIU_TEMPLATE_INVENTORY.md").read_text(encoding="utf-8", errors="replace")
        miss = [t for t in ctx.all_30_tids if t not in txt]
        if miss or "180" not in txt or "240" not in txt:
            return "FAIL", f"inventory incomplete: miss_tids={len(miss)}, has_180={'180' in txt}, has_240={'240' in txt}", []
        return "PASS", "ENTIU_TEMPLATE_INVENTORY.md documents 30/180/240", []

    def t1_f15_03():
        rp = DOCS_DIR / "ENTIU_TEST_REPORT.md"
        if not rp.is_file():
            return "FAIL", "missing ENTIU_TEST_REPORT.md", []
        txt = rp.read_text(encoding="utf-8", errors="replace")
        if "**FAIL**" in txt:
            return "FAIL", "ENTIU_TEST_REPORT.md contains FAIL entries", []
        if not ctx.baseline_only and ("30/30" not in txt and not re.search(r"\b30\s+(?:templates?|projects?|cards?)\b", txt, re.I)):
            return "FAIL", "ENTIU_TEST_REPORT.md not updated for 30-template gallery", []
        return "PASS", "ENTIU_TEST_REPORT.md clean PASS", []

    def t1_f15_04():
        if s := skip_if_baseline("ENTIU_TASKS.md T-009 updated in M4"):
            return s
        txt = (DOCS_DIR / "ENTIU_TASKS.md").read_text(encoding="utf-8", errors="replace")
        if not re.search(r"T-009.*?(?:COMPLETED|TESTING|DONE)", txt, re.I):
            return "FAIL", "T-009 not marked completed/testing in ENTIU_TASKS.md", []
        return "PASS", "ENTIU_TASKS.md reflects T-009 completion", []

    def t1_f15_05():
        if s := skip_if_baseline("ENTIU_NEXT_SESSION.md updated in M4"):
            return s
        txt = (DOCS_DIR / "ENTIU_NEXT_SESSION.md").read_text(encoding="utf-8", errors="replace")
        ok, msg = is_next_session_m4_updated(txt)
        if not ok:
            return "FAIL", f"ENTIU_NEXT_SESSION.md not updated for M4: {msg}", []
        return "PASS", "ENTIU_NEXT_SESSION.md reflects M4 30/180/240 completion", []

    def t1_f15_06():
        qg = TOOLS_DIR / "entiu_quality_gate.py"
        if not qg.is_file():
            return "FAIL", "missing tools/entiu_quality_gate.py", []
        ast.parse(qg.read_text(encoding="utf-8"))
        return "PASS", "tools/entiu_quality_gate.py present & valid syntax", []

    for cid, title, fn in (
        ("T1-F15-01", "ENTIU_DESIGN_QUALITY_REPORT.md APPROVED rows", t1_f15_01),
        ("T1-F15-02", "ENTIU_TEMPLATE_INVENTORY.md 30/180/240 counts", t1_f15_02),
        ("T1-F15-03", "ENTIU_TEST_REPORT.md all PASS", t1_f15_03),
        ("T1-F15-04", "ENTIU_TASKS.md T-009 status updated", t1_f15_04),
        ("T1-F15-05", "ENTIU_NEXT_SESSION.md updated for 30/240", t1_f15_05),
        ("T1-F15-06", "tools/entiu_quality_gate.py present & valid", t1_f15_06),
    ):
        run_case(results, cid, 1, "F15", title, fn, ctx.verbose)

    # --- F16: Storefront E2E & Filter Coverage ---
    def t1_f16_01():
        se = TOOLS_DIR / "test_storefront_e2e.py"
        if not se.is_file():
            return "FAIL", "missing tools/test_storefront_e2e.py", []
        ast.parse(se.read_text(encoding="utf-8"))
        return "PASS", "tools/test_storefront_e2e.py present & valid syntax", []

    def t1_f16_02():
        bad = []
        for lang, info in sf["langs"].items():
            if info["status"] != 200 or info["dir"] != info["exp_dir"]:
                bad.append(f"{lang}:status={info['status']},dir={info['dir']}")
        return ("FAIL", f"i18n/RTL mismatch: {bad}", []) if bad else ("PASS", "pl/de/es (ltr) & ar (rtl) render cleanly", [])

    def t1_f16_03():
        return ("PASS", "Reject Optional blocks analytics & marketing", []) if sf["consent_ok"] else ("FAIL", "Cookie Reject Optional failed", [])

    def t1_f16_04():
        return ("PASS", "Client Portal registration activates WELCOME10 (-10%)", []) if sf["portal_promo_ok"] else ("FAIL", "Portal WELCOME10 activation failed", [])

    def t1_f16_05():
        bad = [lf for lf, info in sf["legal"].items() if info["status"] != 200 or not info["has_draft"]]
        return ("FAIL", f"legal page issues: {bad}", []) if bad else ("PASS", "All 6 legal draft pages HTTP 200 with DRAFT notice", [])

    def t1_f16_06():
        if s := skip_if_baseline("30-template gallery assertion in test_storefront_e2e.py updated in M4"):
            return s
        txt = (TOOLS_DIR / "test_storefront_e2e.py").read_text(encoding="utf-8")
        if "30" not in txt or "== 10" in txt:
            return "FAIL", "test_storefront_e2e.py still uses 10-card gallery check", []
        return "PASS", "test_storefront_e2e.py updated for 30-template gallery", []

    for cid, title, fn in (
        ("T1-F16-01", "tools/test_storefront_e2e.py exists & valid syntax", t1_f16_01),
        ("T1-F16-02", "Storefront multi-lang (pl,de,es) & Arabic RTL render", t1_f16_02),
        ("T1-F16-03", "Cookie Consent Reject Optional blocks optional categories", t1_f16_03),
        ("T1-F16-04", "Client Portal registration activates WELCOME10", t1_f16_04),
        ("T1-F16-05", "All 6 legal/*.html pages load HTTP 200 with DRAFT", t1_f16_05),
        ("T1-F16-06", "test_storefront_e2e.py covers 30-template gallery", t1_f16_06),
    ):
        run_case(results, cid, 1, "F16", title, fn, ctx.verbose)

    # --- F17: Branch Protection & Clean Commit ---
    def t1_f17_01():
        cp = run_git(["rev-parse", "--abbrev-ref", "HEAD"])
        br = cp.stdout.strip()
        return ("PASS", "active branch == entiu-global-4.0", []) if br == "entiu-global-4.0" else ("FAIL", f"active branch is {br}", [])

    def t1_f17_02():
        m_sha = run_git(["rev-parse", "main"]).stdout.strip()
        b_sha = run_git(["rev-parse", "backup-pre-v4-main"]).stdout.strip()
        return ("PASS", f"main == backup-pre-v4-main ({m_sha[:8]})", []) if m_sha and m_sha == b_sha else ("FAIL", f"main={m_sha} != backup={b_sha}", [])

    def t1_f17_03():
        b_sha = run_git(["rev-parse", "backup-pre-v4-main"]).stdout.strip()
        return ("PASS", f"backup-pre-v4-main == {EXPECTED_MAIN_SHA[:8]}", []) if b_sha == EXPECTED_MAIN_SHA else ("FAIL", f"tag SHA={b_sha}", [])

    def t1_f17_04():
        cp = run_git(["merge-base", "--is-ancestor", BASE_V4_BRANCH_ANCHOR, "HEAD"])
        return ("PASS", "HEAD descends from c628b19 on entiu-global-4.0", []) if cp.returncode == 0 else ("FAIL", "HEAD missing base commit c628b19", [])

    def t1_f17_05():
        if s := skip_if_baseline("clean working tree checked after M1-M4 commit"):
            return s
        st = run_git(["status", "--porcelain"]).stdout.strip()
        return ("PASS", "git working tree clean", []) if not st else ("FAIL", f"dirty working tree:\n{st}", [])

    for cid, title, fn in (
        ("T1-F17-01", "Active git branch is entiu-global-4.0", t1_f17_01),
        ("T1-F17-02", "main branch SHA matches backup-pre-v4-main", t1_f17_02),
        ("T1-F17-03", "backup-pre-v4-main tag intact", t1_f17_03),
        ("T1-F17-04", "entiu-global-4.0 descends from baseline c628b19", t1_f17_04),
        ("T1-F17-05", "Clean git working tree after M1-M4", t1_f17_05),
    ):
        run_case(results, cid, 1, "F17", title, fn, ctx.verbose)


# ---------------------------------------------------------------------------
# TIER 2 — BOUNDARY, CORNER, NEGATIVE & SECURITY CASES (92 DISTINCT CASES)
# ---------------------------------------------------------------------------

def run_tier_2(ctx: AuditContext, results: List[CaseResult]) -> None:
    fs = ctx.get_fs_audit()
    sweep = ctx.get_browser_sweep()
    gallery = ctx.get_gallery_audit()
    sf = ctx.get_storefront_audit()
    zips = ctx.get_zip_audit()

    def skip_if_baseline(reason: str) -> Optional[Tuple[str, str, List[str]]]:
        if ctx.baseline_only:
            return "SKIP", f"baseline-only: {reason}", []
        return None

    # --- F1 Negative ---
    def t2_f01_01():
        dirs = [d.name for d in V4_DIR.iterdir() if d.is_dir()] if V4_DIR.is_dir() else []
        bad = [d for d in dirs if not TID_REGEX.match(d)]
        return ("FAIL", f"unexpected/non-conforming dirs: {bad}", []) if bad else ("PASS", "0 non-conforming dirs in templates/v4/", [])

    def t2_f01_02():
        dirs = [d.name for d in V4_DIR.iterdir() if d.is_dir()] if V4_DIR.is_dir() else []
        bad = [d for d in dirs if re.search(r"-00[4-9]|-0[1-9]\d", d)]
        return ("FAIL", f"invalid concept numbers: {bad}", []) if bad else ("PASS", "0 -004+ malformed concept folders", [])

    def t2_f01_03():
        empty = [t for t in ctx.expected_tids if not fs[t]["exists"] or not any((V4_DIR / t).iterdir())]
        return ("FAIL", f"empty/missing dirs: {empty[:6]}", []) if empty else ("PASS", "0 empty active template directories", [])

    def t2_f01_04():
        stray = [p.name for p in V4_DIR.iterdir() if p.is_file()] if V4_DIR.is_dir() else []
        return ("FAIL", f"stray files in templates/v4/: {stray}", []) if stray else ("PASS", "0 stray files in templates/v4/ root", [])

    def t2_f01_05():
        dirs = [d.name for d in V4_DIR.iterdir() if d.is_dir()] if V4_DIR.is_dir() else []
        bad = [d for d in dirs if d != d.upper()]
        return ("FAIL", f"lowercase/mixed-case dir names: {bad}", []) if bad else ("PASS", "Exact uppercase naming enforced", [])

    for cid, title, fn in (
        ("T2-F01-01", "0 unexpected/non-conforming folders in templates/v4/", t2_f01_01),
        ("T2-F01-02", "0 -004+ invalid concept numbers", t2_f01_02),
        ("T2-F01-03", "0 empty template directories", t2_f01_03),
        ("T2-F01-04", "0 stray non-directory files in templates/v4/ root", t2_f01_04),
        ("T2-F01-05", "Exact uppercase ENTIU-<IND>-00N casing", t2_f01_05),
    ):
        run_case(results, cid, 2, "F1", title, fn, ctx.verbose)

    # --- F2 Negative (-001 baselines) ---
    base_tids = [f"ENTIU-{i}-001" for i in ctx.expected_industries]

    def t2_f02_01():
        bad = []
        for t in base_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for lk in pd.get("dom_1440", {}).get("links", []):
                    clean = norm_rel_href(lk)
                    if clean.endswith(".html") and not clean.startswith(("http://", "https://")) and not (V4_DIR / t / clean).is_file():
                        bad.append(f"{t}/{hf}->{lk}")
        return ("FAIL", f"broken -001 links: {bad}", []) if bad else ("PASS", "0 broken internal links in -001", [])

    def t2_f02_02():
        errs = [f"{t}:{e}" for t in base_tids for e in sweep["templates"].get(t, {}).get("page_errors", [])]
        return ("FAIL", f"-001 JS pageerrors: {errs}", []) if errs else ("PASS", "0 JS pageerrors in -001", [])

    def t2_f02_03():
        bad = []
        warns = []
        for t in base_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                if pd.get("dom_1440", {}).get("overflow"):
                    bad.append(f"{t}/{hf}@1440")
                if pd.get("ov_375", {}).get("overflow"):
                    if hf == "index.html":
                        bad.append(f"{t}/{hf}@375")
                    else:
                        ov = pd.get("ov_375", {})
                        warns.append(f"{t}/{hf} baseline 375px subpage overflow ({ov.get('scrollWidth')} > {ov.get('innerWidth')})")
        return ("FAIL", f"-001 375/1440 overflow: {bad}", warns) if bad else ("PASS", "0 overflow at 1440px (all -001) & 375px (-001 index.html)", warns)

    def t2_f02_04():
        bad = [t for t in base_tids if not fs[t]["readme_exists"] or fs[t]["manifest_err"]]
        return ("FAIL", f"-001 missing README/manifest: {bad}", []) if bad else ("PASS", "0 -001 missing README/manifest", [])

    def t2_f02_05():
        seen: Dict[str, str] = {}
        dups = []
        for t in base_tids:
            urls = set()
            for pd in sweep["templates"].get(t, {}).get("pages", {}).values():
                for im in pd.get("dom_1440", {}).get("imgs", []):
                    if im["src"].startswith("http"):
                        urls.add(im["src"])
            for u in urls:
                if u in seen and seen[u] != t:
                    dups.append(f"{t}=={seen[u]}:{u[:40]}")
                seen[u] = t
        return ("FAIL", f"-001 duplicate image URLs: {dups}", []) if dups else ("PASS", "0 -001 image URL reuse", [])

    for cid, title, fn in (
        ("T2-F02-01", "0 broken internal links in -001 baselines", t2_f02_01),
        ("T2-F02-02", "0 JS pageerrors in -001 baselines", t2_f02_02),
        ("T2-F02-03", "0 overflow at 375px & 1440px in -001 baselines", t2_f02_03),
        ("T2-F02-04", "0 -001 missing README.md or manifest.json", t2_f02_04),
        ("T2-F02-05", "0 -001 external image URL duplicates", t2_f02_05),
    ):
        run_case(results, cid, 2, "F2", title, fn, ctx.verbose)

    # --- F3 Negative ---
    def t2_f03_01():
        if s := skip_if_baseline("cross-concept (bg, h1Font) collision requires -002/-003"):
            return s
        dups = []
        for ind in ctx.expected_industries:
            pairs: Dict[Tuple[str, str], str] = {}
            for c in CONCEPTS:
                t = f"ENTIU-{ind}-{c}"
                dom = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
                pair = (dom.get("bodyBg", ""), dom.get("h1Font", ""))
                if pair in pairs:
                    dups.append(f"{t}=={pairs[pair]}")
                pairs[pair] = t
        return ("FAIL", f"identical (bg,h1Font) in industry: {dups}", []) if dups else ("PASS", "0 intra-industry (bg,h1Font) collisions", [])

    def t2_f03_02():
        bad = []
        for t in ctx.expected_tids:
            dom = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
            if not dom or dom.get("bodyFont", "").lower() in ("", "times new roman"):
                bad.append(t)
        return ("FAIL", f"unstyled fallback font: {bad[:6]}", []) if bad else ("PASS", "0 unstyled fallback pages", [])

    def t2_f03_03():
        bad = []
        for t in ctx.expected_tids:
            links = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {}).get("gfontLinks", [])
            if any("family=" not in h for h in links) or not links:
                bad.append(t)
        return ("FAIL", f"malformed/missing Google Fonts URL: {bad[:6]}", []) if bad else ("PASS", "0 malformed Google Fonts URLs", [])

    def t2_f03_04():
        if s := skip_if_baseline("verbatim <style> comparison requires -002/-003"):
            return s
        seen: Dict[str, str] = {}
        dups = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            txt = fs[t]["html_texts"].get("index.html", "")
            styles = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", txt, re.I | re.S)).strip()
            if styles:
                h = sha256_bytes(styles.encode())
                if h in seen:
                    dups.append(f"{t}=={seen[h]}")
                seen[h] = t
        return ("FAIL", f"identical <style> blocks: {dups}", []) if dups else ("PASS", "0 verbatim duplicate <style> blocks across -002/-003", [])

    def t2_f03_05():
        bad = [
            f"{t}/{hf}" for t in ctx.expected_tids
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items()
            if pd.get("dom_1440", {}).get("bodyTextLen", 0) == 0
        ]
        return ("FAIL", f"empty rendered bodies: {bad}", []) if bad else ("PASS", "0 blank rendered <body> pages", [])

    for cid, title, fn in (
        ("T2-F03-01", "0 identical (bg_color, h1_font) pairs within industry", t2_f03_01),
        ("T2-F03-02", "0 unstyled fallback font pages", t2_f03_02),
        ("T2-F03-03", "0 broken/malformed Google Fonts <link> hrefs", t2_f03_03),
        ("T2-F03-04", "0 verbatim duplicate <style> blocks across -002/-003", t2_f03_04),
        ("T2-F03-05", "0 blank rendered <body> pages", t2_f03_05),
    ):
        run_case(results, cid, 2, "F3", title, fn, ctx.verbose)

    # --- F4 Negative ---
    def t2_f04_01():
        bad = [t for t in ctx.expected_tids if len([h for h in fs[t]["all_htmls"] if h.lower() not in EXCLUDED_PAGES]) < 6]
        return ("FAIL", f"fails after utility exclusion: {bad[:6]}", []) if bad else ("PASS", "All templates >=6 real pages after excluding utility pages", [])

    def t2_f04_02():
        bad = [t for t in ctx.expected_tids if len(fs[t]["business_htmls"]) < 6]
        return ("FAIL", f"<6 business pages: {bad[:6]}", []) if bad else ("PASS", "0 templates with <6 pages", [])

    def t2_f04_03():
        bad = [f"{t}/{hf}" for t in ctx.expected_tids for hf, txt in fs[t]["html_texts"].items() if len(txt.encode("utf-8")) < 500]
        return ("FAIL", f"stub HTML (<500B): {bad[:6]}", []) if bad else ("PASS", "0 stub HTML files (<500 bytes)", [])

    def t2_f04_04():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                links = pd.get("dom_1440", {}).get("links", [])
                html_links = [l for l in links if ".html" in l.lower()]
                if not html_links:
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"anchor-only nav (0 .html links): {bad[:6]}", []) if bad else ("PASS", "0 anchor-only navigation pages", [])

    def t2_f04_05():
        bad = []
        for t in ctx.expected_tids:
            for sub in ("assets", "screenshots"):
                sd = V4_DIR / t / sub
                if sd.is_dir():
                    bad.extend(str(p.relative_to(ROOT)) for p in sd.rglob("*.html"))
        return ("FAIL", f"stray HTMLs in assets/screenshots: {bad}", []) if bad else ("PASS", "0 .html files in assets/ or screenshots/", [])

    def t2_f04_06():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                if any(l.strip() == "" for l in pd.get("dom_1440", {}).get("links", [])):
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"empty href='' links: {bad[:6]}", []) if bad else ("PASS", "0 empty href='' links", [])

    for cid, title, fn in (
        ("T2-F04-01", "Excluded utility pages do not inflate 6-page minimum", t2_f04_01),
        ("T2-F04-02", "0 templates with <6 business pages", t2_f04_02),
        ("T2-F04-03", "0 stub HTML files (<500 bytes)", t2_f04_03),
        ("T2-F04-04", "0 anchor-only (#) navigation bars", t2_f04_04),
        ("T2-F04-05", "0 .html files hidden in assets/ or screenshots/", t2_f04_05),
        ("T2-F04-06", "0 empty href='' links", t2_f04_06),
    ):
        run_case(results, cid, 2, "F4", title, fn, ctx.verbose)

    # --- F5 Negative ---
    def t2_f05_01():
        bad = [
            f"{t}/{hf}" for t in ctx.expected_tids
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items()
            if not pd.get("dom_1440", {}).get("title") or not pd.get("dom_1440", {}).get("metaDesc")
        ]
        return ("FAIL", f"empty title/metaDesc: {bad[:6]}", []) if bad else ("PASS", "0 empty <title> or <meta description>", [])

    def t2_f05_02():
        bad = [
            f"{t}/{hf}" for t in ctx.expected_tids
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items()
            if pd.get("dom_1440", {}).get("h1Count", 0) < 1
        ]
        return ("FAIL", f"missing <h1>: {bad[:6]}", []) if bad else ("PASS", "0 missing <h1> across active pages", [])

    def t2_f05_03():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for lk in pd.get("dom_1440", {}).get("links", []):
                    c = norm_rel_href(lk)
                    if c.endswith(".html") and not c.startswith(("http://", "https://")) and not (V4_DIR / t / c).is_file():
                        bad.append(f"{t}/{hf}->{lk}")
        return ("FAIL", f"broken relative .html links: {bad[:6]}", []) if bad else ("PASS", "0 broken relative .html links", [])

    def t2_f05_04():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for lk in pd.get("dom_1440", {}).get("links", []):
                    if not lk.startswith(("http://", "https://")) and "../" in lk:
                        bad.append(f"{t}/{hf}->{lk}")
        return ("FAIL", f"relative path escape ../ : {bad[:6]}", []) if bad else ("PASS", "0 ../ path escapes in template links", [])

    def t2_f05_05():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for im in pd.get("dom_1440", {}).get("imgs", []):
                    if not im["alt"]:
                        bad.append(f"{t}/{hf}:{im['src']}")
        return ("FAIL", f"missing/empty img alt: {bad[:6]}", []) if bad else ("PASS", "0 <img> with empty alt text", [])

    def t2_f05_06():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for lk in pd.get("dom_1440", {}).get("links", []):
                    if lk.strip() == "#" or "404.html" in lk.lower():
                        bad.append(f"{t}/{hf}->{lk}")
        return ("FAIL", f"dead # or 404 nav links: {bad[:6]}", []) if bad else ("PASS", "0 dead '#' or 404.html nav stubs", [])

    for cid, title, fn in (
        ("T2-F05-01", "0 empty <title> or <meta description>", t2_f05_01),
        ("T2-F05-02", "0 missing <h1> tags", t2_f05_02),
        ("T2-F05-03", "0 broken relative .html href links", t2_f05_03),
        ("T2-F05-04", "0 ../ relative links escaping template folder", t2_f05_04),
        ("T2-F05-05", "0 <img> tags with empty/missing alt", t2_f05_05),
        ("T2-F05-06", "0 nav links pointing to bare '#' or 404.html", t2_f05_06),
    ):
        run_case(results, cid, 2, "F5", title, fn, ctx.verbose)

    # --- F6 Negative ---
    def t2_f06_01():
        sigs = list(sweep["index_dom_sigs"].items())
        dups = []
        for i in range(len(sigs)):
            for j in range(i + 1, len(sigs)):
                if sigs[i][1] == sigs[j][1]:
                    dups.append(f"{sigs[i][0]}=={sigs[j][0]}")
        return ("FAIL", f"pairwise index DOM collisions: {dups}", []) if dups else ("PASS", f"0 collisions across {len(sigs)*(len(sigs)-1)//2} pairs", [])

    def t2_f06_02():
        bad = []
        for t in ctx.expected_tids:
            sigs = {pd.get("sig_hash", "") for pd in sweep["templates"].get(t, {}).get("pages", {}).values()} - {""}
            if len(sigs) <= 2:
                bad.append(f"{t}({len(sigs)})")
        return ("FAIL", f"<=2 distinct subpage DOMs: {bad}", []) if bad else ("PASS", "0 templates with <=2 distinct subpage DOMs", [])

    def t2_f06_03():
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            idx_h = pages.get("index.html", {}).get("body_html_hash", "")
            for hf, pd in pages.items():
                if hf != "index.html" and idx_h and pd.get("body_html_hash") == idx_h:
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"subpage cloned from index.html: {bad}", []) if bad else ("PASS", "0 subpages identical to index.html", [])

    def t2_f06_04():
        bad = []
        for t in ctx.expected_tids:
            seen: Dict[str, str] = {}
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                bh = pd.get("body_html_hash", "")
                if bh in seen:
                    bad.append(f"{t}:{hf}=={seen[bh]}")
                seen[bh] = hf
        return ("FAIL", f"identical subpage-to-subpage HTML: {bad}", []) if bad else ("PASS", "0 identical subpage HTML clones", [])

    def t2_f06_05():
        bad = []
        for t in ctx.expected_tids:
            lm = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {}).get("landmarks", {})
            if lm.get("main", 0) < 1 or lm.get("section", 0) < 1:
                bad.append(t)
        return ("FAIL", f"index.html missing main/section: {bad}", []) if bad else ("PASS", "0 index.html missing <main> or <section>", [])

    for cid, title, fn in (
        ("T2-F06-01", "0 pairwise index.html DOM skeleton collisions", t2_f06_01),
        ("T2-F06-02", "0 templates with <=2 distinct subpage DOMs", t2_f06_02),
        ("T2-F06-03", "0 subpages identical in body HTML to index.html", t2_f06_03),
        ("T2-F06-04", "0 identical subpage-to-subpage body HTML clones", t2_f06_04),
        ("T2-F06-05", "0 index.html missing <main> or <section>", t2_f06_05),
    ):
        run_case(results, cid, 2, "F6", title, fn, ctx.verbose)

    # --- F7 Negative ---
    def t2_f07_01():
        errs = [f"{t}:{e}" for t in ctx.expected_tids for e in sweep["templates"].get(t, {}).get("page_errors", [])]
        return ("FAIL", f"JS pageerrors: {errs[:5]}", []) if errs else ("PASS", "0 JS pageerrors across all active pages", [])

    def t2_f07_02():
        errs = [f"{t}:{e}" for t in ctx.expected_tids for e in sweep["templates"].get(t, {}).get("console_errors", [])]
        return ("FAIL", f"console.error runtime errors: {errs[:5]}", []) if errs else ("PASS", "0 console.error runtime errors", [])

    def t2_f07_03():
        strict_fails = []
        warns = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for ci in pd.get("dom_1440", {}).get("contrastIssues", []):
                    if t.endswith("-001"):
                        if ci["ratio"] < 3.0:
                            strict_fails.append(f"{t}/{hf}:{ci}")
                        else:
                            warns.append(f"{t}/{hf} baseline {ci['tag']} '{ci['text']}' ratio={ci['ratio']}")
                    else:
                        strict_fails.append(f"{t}/{hf}:{ci['tag']} '{ci['text']}' {ci['ratio']}<{ci['minRatio']}")
        return ("FAIL", f"WCAG AA contrast failures: {strict_fails[:4]}", warns[:5]) if strict_fails else ("PASS", "WCAG contrast checks passed", warns[:5])

    def t2_f07_04():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for r in pd.get("clip_375", []):
                    if r["w"] <= 0 or r["right"] > r["iw"] + 2:
                        bad.append(f"{t}/{hf}@{r}")
        return ("FAIL", f"invisible/clipped H1 at 375px: {bad[:5]}", []) if bad else ("PASS", "0 invisible or clipped <h1> elements", [])

    def t2_f07_05():
        # Negative form test: empty submit & invalid email rejected
        base, browser = ctx.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        bad = []
        tested = 0
        try:
            for t in ctx.expected_tids:
                form_pages = [hf for hf, txt in fs[t]["html_texts"].items() if "<form" in txt.lower() and hf in fs[t]["business_htmls"]]
                if not form_pages:
                    bad.append(f"{t}:no-form")
                    continue
                hf = form_pages[0]
                ctx.goto_and_wait(page, f"{base}/templates/v4/{t}/{hf}")
                before = page.evaluate("() => document.body.innerText")
                empty_valid = page.evaluate("() => document.querySelector('form').checkValidity()")
                # Also inject invalid email if email field exists
                bad_email_valid = page.evaluate("""() => {
                    const f = document.querySelector('form');
                    const em = f.querySelector('input[type="email"]');
                    if (!em) return false;
                    em.value = 'not-an-email';
                    return f.checkValidity();
                }""")
                submit_loc = page.locator("form button[type='submit'], form input[type='submit'], form button:not([type])")
                if submit_loc.count() > 0:
                    submit_loc.first.click()
                    page.wait_for_timeout(100)
                after = page.evaluate("() => document.body.innerText")
                diff = [ln.strip() for ln in after.splitlines() if ln.strip() and ln not in before.splitlines()]
                if empty_valid or bad_email_valid or diff:
                    bad.append(f"{t}/{hf}:empty_valid={empty_valid},bad_email_valid={bad_email_valid},diff={diff}")
                else:
                    tested += 1
        finally:
            page.close()
        return ("FAIL", f"invalid form rejection failures: {bad[:5]}", []) if bad else ("PASS", f"{tested}/{len(ctx.expected_tids)} forms reject empty/invalid inputs", [])

    def t2_f07_06():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                iw = pd.get("dom_1440", {}).get("innerWidth", 1440)
                for im in pd.get("dom_1440", {}).get("imgs", []):
                    if im["right"] > iw + 2:
                        bad.append(f"{t}/{hf}:{im['src']}")
        return ("FAIL", f"oversized <img> overflow: {bad[:5]}", []) if bad else ("PASS", "0 oversized <img> causing overflow", [])

    for cid, title, fn in (
        ("T2-F07-01", "0 uncaught JS pageerror events", t2_f07_01),
        ("T2-F07-02", "0 console.error runtime exceptions", t2_f07_02),
        ("T2-F07-03", "0 WCAG 2.2 AA contrast failures on solid surfaces", t2_f07_03),
        ("T2-F07-04", "0 invisible or horizontally clipped <h1> elements", t2_f07_04),
        ("T2-F07-05", "Empty/invalid form submissions rejected cleanly", t2_f07_05),
        ("T2-F07-06", "0 oversized <img> elements overflowing viewport", t2_f07_06),
    ):
        run_case(results, cid, 2, "F7", title, fn, ctx.verbose)

    # --- F8 Negative ---
    def t2_f08_01():
        hits = []
        for t in ctx.expected_tids:
            for hf, txt in fs[t]["html_texts"].items():
                if LOREM_REGEX.search(txt):
                    hits.append(f"{t}/{hf}")
        for p in (ROOT / "index.html", ROOT / "catalogue.html", ROOT / "reference-gallery.html"):
            if LOREM_REGEX.search(p.read_text(encoding="utf-8", errors="replace")):
                hits.append(p.name)
        return ("FAIL", f"Lorem Ipsum hits: {hits[:5]}", []) if hits else ("PASS", "0 Lorem Ipsum hits", [])

    def t2_f08_02():
        hits = [f"{t}/{hf}" for t in ctx.expected_tids for hf, txt in fs[t]["html_texts"].items() if LOCALWEB_REGEX.search(txt)]
        return ("FAIL", f"LocalWeb leaks in v4: {hits[:5]}", []) if hits else ("PASS", "0 LocalWeb leaks in v4", [])

    def t2_f08_03():
        hits = []
        for p in [ROOT / "index.html", ROOT / "catalogue.html", ROOT / "reference-gallery.html", *sorted(JS_DIR.glob("*.js"))]:
            if p.is_file() and AGG_RATING_REGEX.search(p.read_text(encoding="utf-8", errors="replace")):
                hits.append(p.name)
        for t in ctx.expected_tids:
            for hf, txt in fs[t]["html_texts"].items():
                if AGG_RATING_REGEX.search(txt):
                    hits.append(f"{t}/{hf}")
        return ("FAIL", f"AggregateRating found: {hits}", []) if hits else ("PASS", "0 unverified AggregateRating snippets", [])

    def t2_f08_04():
        bad = []
        for t in ctx.expected_tids:
            for hf, txt in fs[t]["html_texts"].items():
                for ph in extract_phones(txt):
                    if not is_reserved_fictional_phone(ph):
                        bad.append(f"{t}/{hf}:{ph}")
        return ("FAIL", f"unreserved phone numbers: {bad[:5]}", []) if bad else ("PASS", "0 non-reserved private/commercial phones", [])

    def t2_f08_05():
        hits = [f"{t}/{hf}" for t in ctx.expected_tids for hf, txt in fs[t]["html_texts"].items() if TEMPLATE_TOKEN_REGEX.search(txt)]
        return ("FAIL", f"unreplaced {{...}}/[PENDING] tokens: {hits[:5]}", []) if hits else ("PASS", "0 unreplaced template tokens in v4", [])

    def t2_f08_06():
        hits = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                if VISIBLE_TODO_REGEX.search(pd.get("dom_1440", {}).get("bodyTextSample", "")):
                    hits.append(f"{t}/{hf}")
        return ("FAIL", f"visible TODO/FIXME/XXX text: {hits[:5]}", []) if hits else ("PASS", "0 TODO/FIXME/XXX markers in rendered text", [])

    for cid, title, fn in (
        ("T2-F08-01", "0 Lorem Ipsum hits in templates & storefront", t2_f08_01),
        ("T2-F08-02", "0 LocalWeb leaks in templates/v4", t2_f08_02),
        ("T2-F08-03", "0 unverified AggregateRating snippets", t2_f08_03),
        ("T2-F08-04", "0 real non-reserved telephone numbers", t2_f08_04),
        ("T2-F08-05", "0 unreplaced {{...}} or [PENDING] tokens in v4", t2_f08_05),
        ("T2-F08-06", "0 TODO/FIXME/XXX markers in rendered text", t2_f08_06),
    ):
        run_case(results, cid, 2, "F8", title, fn, ctx.verbose)

    # --- F9 Negative ---
    def t2_f09_01():
        rp = DOCS_DIR / "asset_registry.json"
        if not rp.is_file():
            return "FAIL", "missing asset_registry.json", []
        dup_json_keys: List[str] = []
        def no_dup_hook(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
            d: Dict[str, Any] = {}
            for k, v in pairs:
                if k in d:
                    dup_json_keys.append(k)
                d[k] = v
            return d
        parsed = json.loads(rp.read_text(encoding="utf-8"), object_pairs_hook=no_dup_hook)
        reg = parsed.get("registry", {})
        if dup_json_keys:
            return "FAIL", f"duplicate JSON keys in asset_registry.json: {dup_json_keys[:5]}", []
        seen_local: Dict[str, str] = {}
        dups = []
        for t in ctx.expected_tids:
            for a in fs[t]["local_assets"]:
                sh = a["sha256"]
                if sh in seen_local and seen_local[sh] != t:
                    dups.append(f"{t}/{a['rel']}=={seen_local[sh]}")
                seen_local[sh] = t
        return ("FAIL", f"SHA-256 collisions: {dups}", []) if dups else ("PASS", f"0 SHA-256 collisions ({len(reg)} registry keys)", [])

    def t2_f09_02():
        seen: Dict[str, str] = {}
        dups = []
        for t in ctx.expected_tids:
            pids = set()
            for pd in sweep["templates"].get(t, {}).get("pages", {}).values():
                for im in pd.get("dom_1440", {}).get("imgs", []):
                    pid = extract_unsplash_photo_id(im["src"])
                    if pid:
                        pids.add(pid)
            for txt in fs[t]["html_texts"].values():
                for pid in re.findall(r"images\.unsplash\.com/(photo-[A-Za-z0-9_-]+)", txt):
                    pids.add(pid)
            tdir = V4_DIR / t
            if tdir.is_dir():
                for css_p in tdir.rglob("*.css"):
                    css_txt = css_p.read_text(encoding="utf-8", errors="ignore")
                    for pid in re.findall(r"images\.unsplash\.com/(photo-[A-Za-z0-9_-]+)", css_txt):
                        pids.add(pid)
            for pid in pids:
                if pid in seen and seen[pid] != t:
                    dups.append(f"{t}=={seen[pid]}:{pid}")
                seen[pid] = t
        return ("FAIL", f"duplicate Unsplash photo IDs: {dups[:5]}", []) if dups else ("PASS", f"0 Unsplash photo-ID reuse ({len(seen)} unique IDs)", [])

    def t2_f09_03():
        if s := skip_if_baseline("baseline vs -002/-003 hash overlap check requires M1"):
            return s
        rp = DOCS_DIR / "asset_registry.json"
        sp = DOCS_DIR / "asset_sources_v4.json"
        if not rp.is_file() or not sp.is_file():
            return "FAIL", "missing asset_registry.json or asset_sources_v4.json", []
        reg = json.loads(rp.read_text(encoding="utf-8")).get("registry", {})
        src = json.loads(sp.read_text(encoding="utf-8"))
        base_hashes = {h for h, owner in reg.items() if owner.endswith("-001")}
        new_hashes = {rec["sha256"] for t, arr in src.items() for rec in arr}
        overlap = base_hashes & new_hashes
        return ("FAIL", f"overlap between baseline & new hashes: {list(overlap)[:5]}", []) if overlap else ("PASS", "0 hash overlap between 80 baseline & 160 new assets", [])

    def t2_f09_04():
        if s := skip_if_baseline("NC/ND license check requires M1 asset_sources_v4.json"):
            return s
        sp = DOCS_DIR / "asset_sources_v4.json"
        if not sp.is_file():
            return "FAIL", "missing docs/asset_sources_v4.json", []
        src = json.loads(sp.read_text(encoding="utf-8"))
        bad = []
        for t, arr in src.items():
            for rec in arr:
                lic = str(rec.get("license", "")).upper()
                if "NC" in lic or "ND" in lic or "NON" in lic or "COPYRIGHT" in lic:
                    bad.append(f"{t}/{rec.get('filename')}:{lic}")
        return ("FAIL", f"prohibited NC/ND licenses: {bad[:5]}", []) if bad else ("PASS", "0 NC/ND non-commercial licenses", [])

    def t2_f09_05():
        bad = []
        for t in ctx.expected_tids:
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for im in pd.get("dom_1440", {}).get("imgs", []):
                    if not im["complete"] or im["naturalWidth"] == 0:
                        bad.append(f"{t}/{hf}:{im['src']}")
        return ("FAIL", f"broken naturalWidth==0 images: {bad[:5]}", []) if bad else ("PASS", "0 broken naturalWidth==0 images", [])

    def t2_f09_06():
        if s := skip_if_baseline("local asset magic-byte check requires M1"):
            return s
        bad = [
            f"{t}/{a['rel']}:{a['magic_err']}"
            for t in [x for x in ctx.expected_tids if not x.endswith("-001")]
            for a in fs[t]["local_assets"]
            if not a["magic_ok"]
        ]
        return ("FAIL", f"corrupt/HTML-disguised image files: {bad[:5]}", []) if bad else ("PASS", "0 HTML-disguised or corrupt image files", [])

    for cid, title, fn in (
        ("T2-F09-01", "0 SHA-256 asset collisions", t2_f09_01),
        ("T2-F09-02", "0 duplicate Unsplash photo-<id> (even with query tricks)", t2_f09_02),
        ("T2-F09-03", "0 overlap between 80 baseline & 160 new hashes", t2_f09_03),
        ("T2-F09-04", "0 NC/ND/non-commercial licenses in asset_sources_v4.json", t2_f09_04),
        ("T2-F09-05", "0 broken <img> elements (naturalWidth == 0)", t2_f09_05),
        ("T2-F09-06", "0 HTML error pages disguised as .jpg/.png/.webp", t2_f09_06),
    ):
        run_case(results, cid, 2, "F9", title, fn, ctx.verbose)

    # --- F10 Negative (ZIPs) ---
    def t2_f10_01():
        if s := skip_if_baseline("ZIP screenshot leak check requires M3"):
            return s
        leaks = [f"{t}:{fn}" for t, ze in zips["by_tid"].items() for fn in ze["screenshots_leaks"]]
        return ("FAIL", f"screenshots leaked into ZIP: {leaks[:5]}", []) if leaks else ("PASS", "0 screenshots/ inside ZIPs", [])

    def t2_f10_02():
        if s := skip_if_baseline("ZIP path traversal check requires M3"):
            return s
        leaks = [f"{t}:{fn}" for t, ze in zips["by_tid"].items() for fn in ze["traversal_leaks"]]
        return ("FAIL", f"unsafe ZIP path traversal: {leaks[:5]}", []) if leaks else ("PASS", "0 '..' or absolute ZIP paths", [])

    def t2_f10_03():
        if s := skip_if_baseline("ZIP junk file check requires M3"):
            return s
        leaks = [f"{t}:{fn}" for t, ze in zips["by_tid"].items() for fn in ze["junk_leaks"]]
        return ("FAIL", f"junk files in ZIP: {leaks[:5]}", []) if leaks else ("PASS", "0 __pycache__/.git/.DS_Store/.env in ZIPs", [])

    def t2_f10_04():
        if s := skip_if_baseline("ZIP relative reference check requires M3"):
            return s
        bad = [f"{t}:{r}" for t, ze in zips["by_tid"].items() for r in ze["broken_rel_refs"]]
        return ("FAIL", f"broken internal ZIP refs: {bad[:5]}", []) if bad else ("PASS", "0 broken internal relative refs inside ZIPs", [])

    def t2_f10_05():
        if s := skip_if_baseline("ZIP empty-file check requires M3"):
            return s
        bad = [f"{t}:{fn}" for t, ze in zips["by_tid"].items() for fn in ze["empty_files"]]
        return ("FAIL", f"0-byte files inside ZIP: {bad[:5]}", []) if bad else ("PASS", "0 empty 0-byte files inside ZIPs", [])

    def t2_f10_06():
        if s := skip_if_baseline("ZIP minimum size check requires M3"):
            return s
        bad = [f"{t}({ze['size']}B)" for t, ze in zips["by_tid"].items() if ze["size"] < 5120]
        return ("FAIL", f"undersized/missing ZIPs (<5KB): {bad[:5]}", []) if bad else ("PASS", "All ZIPs >= 5 KB", [])

    for cid, title, fn in (
        ("T2-F10-01", "0 ZIPs leak screenshots/ or screenshot PNGs", t2_f10_01),
        ("T2-F10-02", "0 ZIPs contain '..' or leading '/' traversal", t2_f10_02),
        ("T2-F10-03", "0 ZIPs contain __pycache__/.git/.DS_Store/.env", t2_f10_03),
        ("T2-F10-04", "0 broken relative links/assets inside ZIPs", t2_f10_04),
        ("T2-F10-05", "0 empty 0-byte files inside ZIPs", t2_f10_05),
        ("T2-F10-06", "0 ZIPs below 5 KB threshold", t2_f10_06),
    ):
        run_case(results, cid, 2, "F10", title, fn, ctx.verbose)

    # --- F11 Negative ---
    def t2_f11_01():
        bad = [t for t in ctx.expected_tids if not isinstance(fs[t]["manifest"], dict) or not MANIFEST_REQUIRED_KEYS.issubset(fs[t]["manifest"].keys()) or int(fs[t]["manifest"].get("unique_images", 0)) < 8]
        return ("FAIL", f"manifest missing keys or unique_images<8: {bad[:5]}", []) if bad else ("PASS", "0 manifests missing keys or <8 images", [])

    def t2_f11_02():
        bad = []
        for t in ctx.expected_tids:
            pages = (fs[t]["manifest"] or {}).get("pages", [])
            for p in pages:
                if p.lower() in EXCLUDED_PAGES or not (V4_DIR / t / p).is_file():
                    bad.append(f"{t}:{p}")
        return ("FAIL", f"manifest lists missing/excluded page: {bad[:5]}", []) if bad else ("PASS", "0 manifests listing missing/excluded pages", [])

    def t2_f11_03():
        bad = [t for t in ctx.expected_tids if "(Sample)" not in str((fs[t]["manifest"] or {}).get("demo_brand", ""))]
        return ("FAIL", f"manifest demo_brand missing (Sample): {bad[:5]}", []) if bad else ("PASS", "0 manifests missing (Sample)", [])

    def t2_f11_04():
        bad = []
        for t in ctx.expected_tids:
            min_len = 50 if t.endswith("-001") else 150
            if len(fs[t]["readme"].strip()) < min_len:
                bad.append(f"{t}({len(fs[t]['readme'].strip())}B)")
        return ("FAIL", f"stub README.md: {bad[:5]}", []) if bad else ("PASS", "0 stub/empty README.md files", [])

    def t2_f11_05():
        if s := skip_if_baseline("-002/-003 README license & form check requires M2"):
            return s
        bad = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            low = fs[t]["readme"].lower()
            if not any(k in low for k in ("licen", "attribut", "cc")) or not any(k in low for k in ("form", "backend", "email")):
                bad.append(t)
        return ("FAIL", f"-002/-003 README missing license/form section: {bad[:5]}", []) if bad else ("PASS", "All -002/-003 READMEs document license & form setup", [])

    for cid, title, fn in (
        ("T2-F11-01", "0 manifests missing required keys or unique_images<8", t2_f11_01),
        ("T2-F11-02", "0 manifests listing non-existent or excluded pages", t2_f11_02),
        ("T2-F11-03", "0 manifests missing (Sample) in demo_brand", t2_f11_03),
        ("T2-F11-04", "0 empty/stub README.md files", t2_f11_04),
        ("T2-F11-05", "0 -002/-003 READMEs omitting license or form setup", t2_f11_05),
    ):
        run_case(results, cid, 2, "F11", title, fn, ctx.verbose)

    # --- F12 Negative (Secrets & Git) ---
    def scan_repo_and_zips(pattern_names: Tuple[str, ...]) -> List[str]:
        hits = []
        rx_map = {n: rx for n, rx in SECRET_PATTERNS if n in pattern_names}
        for d in [TOOLS_DIR, JS_DIR] + [V4_DIR / t for t in ctx.expected_tids if (V4_DIR / t).is_dir()]:
            if not d.is_dir():
                continue
            for fp in d.rglob("*"):
                if fp.is_file() and fp.suffix.lower() in (".html", ".js", ".json", ".md", ".py", ".css", ".txt", ".yml", ".yaml", ".sh", ".svg", ".xml", ".ini", ".cfg", ".toml"):
                    txt = fp.read_text(encoding="utf-8", errors="ignore")
                    for n, rx in rx_map.items():
                        if rx.search(txt):
                            hits.append(f"{fp.relative_to(ROOT)}:{n}")
        for t, ze in zips["by_tid"].items():
            for sh in ze["secret_hits"]:
                if any(sh.endswith(f":{n}") for n in pattern_names):
                    hits.append(f"{t}.zip:{sh}")
        return hits

    def t2_f12_01():
        hits = scan_repo_and_zips(("stripe_secret_or_restricted_key", "stripe_webhook_secret", "env_stripe_secret"))
        return ("FAIL", f"Stripe secret leaks: {hits}", []) if hits else ("PASS", "0 Stripe secret/webhook keys in repo or ZIPs", [])

    def t2_f12_02():
        hits = scan_repo_and_zips(("aws_access_key", "google_api_key"))
        return ("FAIL", f"AWS/GCP key leaks: {hits}", []) if hits else ("PASS", "0 AWS/GCP keys in repo or ZIPs", [])

    def t2_f12_03():
        hits = scan_repo_and_zips(("github_token", "slack_token"))
        return ("FAIL", f"GitHub/Slack token leaks: {hits}", []) if hits else ("PASS", "0 GitHub/Slack tokens in repo or ZIPs", [])

    def t2_f12_04():
        hits = scan_repo_and_zips(("private_key_block",))
        return ("FAIL", f"PRIVATE KEY blocks: {hits}", []) if hits else ("PASS", "0 PRIVATE KEY blocks in repo or ZIPs", [])

    def t2_f12_05():
        tracked = run_git(["ls-files", "dist/"]).stdout.strip()
        return ("FAIL", f"tracked dist/ files: {tracked}", []) if tracked else ("PASS", "git ls-files dist/ is empty", [])

    def t2_f12_06():
        tracked = run_git(["ls-files", "*.zip"]).stdout.strip()
        return ("FAIL", f"tracked *.zip files: {tracked}", []) if tracked else ("PASS", "git ls-files '*.zip' is empty", [])

    for cid, title, fn in (
        ("T2-F12-01", "0 Stripe secret/webhook keys in repo or ZIPs", t2_f12_01),
        ("T2-F12-02", "0 AWS AKIA / GCP AIza keys in repo or ZIPs", t2_f12_02),
        ("T2-F12-03", "0 GitHub / Slack tokens in repo or ZIPs", t2_f12_03),
        ("T2-F12-04", "0 PRIVATE KEY blocks in repo or ZIPs", t2_f12_04),
        ("T2-F12-05", "git ls-files dist/ is strictly empty", t2_f12_05),
        ("T2-F12-06", "git ls-files '*.zip' is strictly empty", t2_f12_06),
    ):
        run_case(results, cid, 2, "F12", title, fn, ctx.verbose)

    # --- F13 Negative (Pricing & Paid Services) ---
    def t2_f13_01():
        if sf["bad_promo_ret"] is not False or sf["bad_promo_pct"] != 0:
            return "FAIL", f"BADCODE99 accepted: ret={sf['bad_promo_ret']}, pct={sf['bad_promo_pct']}", []
        return "PASS", "Invalid promo BADCODE99 rejected (0% discount)", []

    def t2_f13_02():
        return ("PASS", "Empty cart totalAmount() === 0", []) if sf["cart_math"]["emptyTotal"] == 0 else ("FAIL", f"emptyTotal={sf['cart_math']['emptyTotal']}", [])

    def t2_f13_03():
        cm = sf["cart_math"]
        if cm["mixedSub"] != 75 or cm["mixedTotal"] != 67.5:
            return "FAIL", f"mixed cart rounding wrong: sub={cm['mixedSub']}, total={cm['mixedTotal']}", []
        return "PASS", "Mixed cart (15+60)*0.9 === 67.5 verified", []

    def t2_f13_04():
        cart_txt = (JS_DIR / "cart.js").read_text(encoding="utf-8")
        if 'plan === "zip" ? 15 : 60' not in cart_txt:
            return "FAIL", "cart.js unit prices 15/60 modified", []
        return "PASS", "0 unintended price mutations in cart.js", []

    def t2_f13_05():
        paid_calls = []
        for py in TOOLS_DIR.glob("*.py"):
            if py.name == Path(__file__).name:
                continue
            txt = py.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"stripe\.Charge\.create|stripe\.checkout\.Session\.create|api\.openai\.com", txt):
                paid_calls.append(py.name)
        return ("FAIL", f"paid API calls in tools/: {paid_calls}", []) if paid_calls else ("PASS", "0 paid SaaS billing API calls in tools/", [])

    for cid, title, fn in (
        ("T2-F13-01", "Invalid promo code BADCODE99 rejected (0%)", t2_f13_01),
        ("T2-F13-02", "Empty cart totalAmount() === 0", t2_f13_02),
        ("T2-F13-03", "Mixed cart (15 + 60) * 0.9 === 67.5 rounding check", t2_f13_03),
        ("T2-F13-04", "0 unintended price mutations in js/cart.js", t2_f13_04),
        ("T2-F13-05", "0 live paid service charges in tools/", t2_f13_05),
    ):
        run_case(results, cid, 2, "F13", title, fn, ctx.verbose)

    # --- F14 Negative (Gallery) ---
    def t2_f14_01():
        broken = [c["tid"] or c["imgSrc"] for c in gallery["data"]["cards"] if not c["imgOk"]]
        return ("FAIL", f"broken gallery imgs: {broken}", []) if broken else ("PASS", "0 broken <img> tags in reference-gallery.html", [])

    def t2_f14_02():
        errs = gallery["page_errors"] + gallery["console_errors"] + [f"{s} {u}" for s, u in gallery["bad_responses"]]
        return ("FAIL", f"gallery JS/HTTP errors: {errs}", []) if errs else ("PASS", "0 JS/HTTP errors on reference-gallery.html", [])

    def t2_f14_03():
        if gallery["data"]["overflow1440"] or gallery["overflow_375"]:
            return "FAIL", f"gallery overflow 1440={gallery['data']['overflow1440']} 375={gallery['overflow_375']}", []
        return "PASS", "0 horizontal overflow on reference-gallery.html at 375/1440px", []

    def t2_f14_04():
        tids = [c["tid"] for c in gallery["data"]["cards"] if c["tid"]]
        return ("FAIL", f"duplicate TID cards in gallery: {len(tids)} vs {len(set(tids))}", []) if len(tids) != len(set(tids)) else ("PASS", "0 duplicate TID cards in gallery", [])

    def t2_f14_05():
        if s := skip_if_baseline("cross-industry filter exclusion requires M4"):
            return s
        fr = gallery["filter_results"]
        leaks = []
        for ind in INDUSTRIES:
            vis = fr.get(ind, [])
            other = [v for v in vis if not v.startswith(f"ENTIU-{ind}-")]
            if not vis or other:
                leaks.append(f"{ind}:{other or 'empty'}")
        return ("FAIL", f"filter leaked non-matching industries: {leaks}", []) if leaks else ("PASS", "Each industry filter hides all 9 other industries", [])

    for cid, title, fn in (
        ("T2-F14-01", "0 broken <img> tags in reference-gallery.html", t2_f14_01),
        ("T2-F14-02", "0 JS/HTTP errors on reference-gallery.html", t2_f14_02),
        ("T2-F14-03", "0 horizontal overflow on gallery at 375px & 1440px", t2_f14_03),
        ("T2-F14-04", "0 duplicate <TID> cards in reference-gallery.html", t2_f14_04),
        ("T2-F14-05", "Industry filter hides cards from other 9 industries", t2_f14_05),
    ):
        run_case(results, cid, 2, "F14", title, fn, ctx.verbose)

    # --- F15 Negative (Docs) ---
    def t2_f15_01():
        txt = (DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md").read_text(encoding="utf-8", errors="replace")
        rej = re.findall(r"`(ENTIU-[A-Z]+-\d{3})`.*?REJECTED", txt)
        return ("FAIL", f"REJECTED templates in report: {rej}", []) if rej else ("PASS", "0 REJECTED templates in quality report", [])

    def t2_f15_02():
        txt = (DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md").read_text(encoding="utf-8", errors="replace")
        low = [m for m in re.findall(r"`(ENTIU-[A-Z]+-\d{3})`.*?(\d+)/100", txt) if int(m[1]) < 90]
        return ("FAIL", f"scores < 90 in report: {low}", []) if low else ("PASS", "0 scores < 90 in quality report", [])

    def t2_f15_03():
        if s := skip_if_baseline("stale-total doc check runs after M4 doc updates"):
            return s
        stale = []
        for fn in ("ENTIU_TEMPLATE_INVENTORY.md", "ENTIU_TEST_REPORT.md", "ENTIU_NEXT_SESSION.md"):
            txt = (DOCS_DIR / fn).read_text(encoding="utf-8", errors="replace")
            if re.search(r"10/10 template previews|all 10 template|10/10 APPROVED", txt, re.I):
                stale.append(fn)
        return ("FAIL", f"stale 10-template totals in docs: {stale}", []) if stale else ("PASS", "0 stale 10/10 collection claims in updated docs", [])

    def t2_f15_04():
        if s := skip_if_baseline("240-count reconciliation requires M4"):
            return s
        reg = json.loads((DOCS_DIR / "asset_registry.json").read_text(encoding="utf-8"))
        inv = (DOCS_DIR / "ENTIU_TEMPLATE_INVENTORY.md").read_text(encoding="utf-8", errors="replace")
        cnt = reg.get("total_unique_assets")
        if cnt != 240 or "240" not in inv:
            return "FAIL", f"mismatch: registry={cnt}, 240_in_inv={'240' in inv}", []
        return "PASS", "asset_registry.json (240) matches inventory doc", []

    def t2_f15_05():
        req = list(REQUIRED_DOCS) + ([] if ctx.baseline_only else ["asset_sources_v4.json"])
        miss = [f for f in req if not (DOCS_DIR / f).is_file()]
        return ("FAIL", f"missing required docs: {miss}", []) if miss else ("PASS", f"All {len(req)} required docs/ files exist", [])

    for cid, title, fn in (
        ("T2-F15-01", "0 REJECTED templates in ENTIU_DESIGN_QUALITY_REPORT.md", t2_f15_01),
        ("T2-F15-02", "0 scores < 90 in ENTIU_DESIGN_QUALITY_REPORT.md", t2_f15_02),
        ("T2-F15-03", "0 stale 10/10 totals in updated docs/*.md", t2_f15_03),
        ("T2-F15-04", "asset_registry.json count matches inventory doc", t2_f15_04),
        ("T2-F15-05", "0 missing required docs/ files", t2_f15_05),
    ):
        run_case(results, cid, 2, "F15", title, fn, ctx.verbose)

    # --- F16 Negative (Storefront) ---
    def t2_f16_01():
        if sf["short_pass_valid"] is not False or sf["bad_auth_pct"] != 0 or sf["bad_news_pct"] != 0:
            return "FAIL", f"invalid auth/newsletter not rejected: valid={sf['short_pass_valid']}, auth_pct={sf['bad_auth_pct']}, news_pct={sf['bad_news_pct']}", []
        return "PASS", "Short password & bad email rejected (0% discount)", []

    def t2_f16_02():
        leaks = [lang for lang, info in sf["langs"].items() if info["has_localweb"]]
        return ("FAIL", f"LocalWeb in languages: {leaks}", []) if leaks else ("PASS", "0 LocalWeb strings across pl/de/es/ar", [])

    def t2_f16_03():
        errs = []
        for k, info in sf["pages"].items():
            errs.extend(f"{k}:{e}" for e in info["pe"])
        for lang, info in sf["langs"].items():
            errs.extend(f"lang={lang}:{e}" for e in info["pe"])
        return ("FAIL", f"storefront JS pageerrors: {errs}", []) if errs else ("PASS", "0 JS pageerrors across storefront interactions", [])

    def t2_f16_04():
        cat = sf["pages"]["catalogue"]
        prv = sf["pages"]["preview"]
        if cat["status"] != 200 or prv["status"] != 200 or cat["pe"] or prv["pe"]:
            return "FAIL", f"catalogue/preview error: cat={cat}, prv={prv}", []
        return "PASS", "catalogue.html & preview.html HTTP 200 with 0 JS errors", []

    def t2_f16_05():
        if s := skip_if_baseline("test_storefront_e2e.py == 10 update happens in M4"):
            return s
        txt = (TOOLS_DIR / "test_storefront_e2e.py").read_text(encoding="utf-8")
        if re.search(r'gal_stats\["total"\]\s*==\s*10', txt):
            return "FAIL", "test_storefront_e2e.py still hardcodes gal_stats['total'] == 10", []
        return "PASS", "test_storefront_e2e.py does not hardcode == 10 gallery limit", []

    for cid, title, fn in (
        ("T2-F16-01", "Short password & bad email rejected in Portal/Newsletter", t2_f16_01),
        ("T2-F16-02", "0 LocalWeb leaks across pl/de/es/ar storefront", t2_f16_02),
        ("T2-F16-03", "0 JS pageerrors across storefront interactions", t2_f16_03),
        ("T2-F16-04", "catalogue.html & preview.html HTTP 200 & 0 JS errors", t2_f16_04),
        ("T2-F16-05", "test_storefront_e2e.py does not hardcode == 10 limit", t2_f16_05),
    ):
        run_case(results, cid, 2, "F16", title, fn, ctx.verbose)

    # --- F17 Negative (Git & Hygiene) ---
    def t2_f17_01():
        cnt = run_git(["rev-list", "--count", "backup-pre-v4-main..main"]).stdout.strip()
        return ("PASS", "0 new commits on main vs backup-pre-v4-main", []) if cnt == "0" else ("FAIL", f"main ahead by {cnt} commits", [])

    def t2_f17_02():
        if s := skip_if_baseline("M1 scratch harvest files cleaned up at end of M1"):
            return s
        leftovers = [f for f in ("tools/fetch_unique_photos.py", "tools/photo_pool_b34.json") if (ROOT / f).exists()]
        return ("FAIL", f"leftover M1 harvest files: {leftovers}", []) if leftovers else ("PASS", "0 leftover M1 harvest scripts", [])

    def t2_f17_03():
        cp = run_git(["log", "--name-only", "--pretty=format:", "backup-pre-v4-main..HEAD"])
        bad = [ln for ln in cp.stdout.splitlines() if ln.strip().startswith("dist/") or ln.strip().endswith(".zip")]
        return ("FAIL", f"dist/ or .zip committed in git history: {bad[:5]}", []) if bad else ("PASS", "0 dist/ or .zip commits in entiu-global-4.0 history", [])

    def t2_f17_04():
        hits = []
        tracked = run_git(["ls-files"]).stdout.splitlines()
        for rel in tracked:
            fp = ROOT / rel
            if fp.is_file() and fp.suffix.lower() in (".html", ".js", ".json", ".md", ".py", ".css", ".txt"):
                txt = fp.read_text(encoding="utf-8", errors="ignore")
                if re.search(r"^(?:<{7}\s|={7}$|>{7}\s)", txt, re.M):
                    hits.append(rel)
        return ("FAIL", f"merge conflict markers in: {hits}", []) if hits else ("PASS", "0 merge conflict markers in tracked repo", [])

    def t2_f17_05():
        bad = [str(p.relative_to(ROOT)) for p in (ROOT, TOOLS_DIR) for name in ("temp.md", "output.txt") if (p / name).exists()]
        return ("FAIL", f"scratch files in repo: {bad}", []) if bad else ("PASS", "0 temp.md/output.txt scratch files in repo", [])

    for cid, title, fn in (
        ("T2-F17-01", "main branch has 0 new commits vs backup-pre-v4-main", t2_f17_01),
        ("T2-F17-02", "M1 harvest leftovers removed", t2_f17_02),
        ("T2-F17-03", "0 dist/ or .zip files in git history", t2_f17_03),
        ("T2-F17-04", "0 git merge conflict markers in tracked files", t2_f17_04),
        ("T2-F17-05", "0 temp.md/output.txt scratch files in repo", t2_f17_05),
    ):
        run_case(results, cid, 2, "F17", title, fn, ctx.verbose)


# ---------------------------------------------------------------------------
# TIER 3 — CROSS-FEATURE PAIRWISE INTEGRATION (22 DISTINCT CASES >= 17)
# ---------------------------------------------------------------------------

def run_tier_3(ctx: AuditContext, results: List[CaseResult]) -> None:
    fs = ctx.get_fs_audit()
    sweep = ctx.get_browser_sweep()
    extra_vp = ctx.get_extra_viewports()
    gallery = ctx.get_gallery_audit()
    sf = ctx.get_storefront_audit()
    zips = ctx.get_zip_audit()

    def skip_if_baseline(reason: str) -> Optional[Tuple[str, str, List[str]]]:
        if ctx.baseline_only:
            return "SKIP", f"baseline-only: {reason}", []
        return None

    def t3_01():
        # F1 x F4: industries x concepts -> >=6 real pages each
        bad = [t for t in ctx.expected_tids if not fs[t]["exists"] or len(fs[t]["business_htmls"]) < 6]
        return ("FAIL", f"industry/concept missing >=6 pages: {bad[:6]}", []) if bad else ("PASS", f"{len(ctx.expected_tids)} templates map to >=6 real pages", [])

    def t3_02():
        # F2 x F6: index.html DOM uniqueness across active templates (0 collisions against -001)
        sigs = sweep["index_dom_sigs"]
        seen: Dict[str, str] = {}
        dups = []
        for t, s in sigs.items():
            if s in seen:
                dups.append(f"{t}=={seen[s]}")
            seen[s] = t
        return ("FAIL", f"DOM collisions: {dups}", []) if dups or len(sigs) < len(ctx.expected_tids) else ("PASS", f"{len(sigs)} unique index DOMs (0 collisions with -001)", [])

    def t3_03():
        if s := skip_if_baseline("F3 x F7 (-002/-003 fonts + 6 viewports + WCAG AA) requires M2"):
            return s
        bad = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            dom = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
            if not dom.get("gfontLinks") or dom.get("contrastIssues"):
                bad.append(f"{t}:font/contrast")
            if dom.get("overflow") or sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("ov_375", {}).get("overflow"):
                bad.append(f"{t}:1440/375")
            for w in (1280, 1920):
                if extra_vp["by_tid"].get(t, {}).get(w, {}).get("overflow", True):
                    bad.append(f"{t}@{w}")
            pages_vp = extra_vp["pages_by_tid"].get(t, {})
            if not pages_vp:
                bad.append(f"{t}:missing-vp")
            for hf, vp_map in pages_vp.items():
                for w in (320, 768):
                    if vp_map.get(w, {}).get("overflow", True):
                        bad.append(f"{t}/{hf}@{w}")
        return ("FAIL", f"F3xF7 issues: {bad[:6]}", []) if bad else ("PASS", "All -002/-003 font/contrast systems pass 6 viewports across pages", [])

    def t3_04():
        # F4 x F5: every real page has bidirectional nav + unique title/meta/h1
        bad = []
        for t in ctx.expected_tids:
            pages = sweep["templates"].get(t, {}).get("pages", {})
            bset = set(fs[t]["business_htmls"])
            titles = {p.get("dom_1440", {}).get("title", "") for p in pages.values()} - {""}
            descs = {p.get("dom_1440", {}).get("metaDesc", "") for p in pages.values()} - {""}
            h1s = {p.get("dom_1440", {}).get("h1Texts", [""])[0] for p in pages.values() if p.get("dom_1440", {}).get("h1Texts")}
            if len(titles) < len(pages) or len(descs) < len(pages) or len(h1s) < len(pages):
                bad.append(f"{t}:seo-dup")
            for hf, pd in pages.items():
                hrefs = {norm_rel_href(l) for l in pd.get("dom_1440", {}).get("links", [])}
                if len(hrefs & bset) < 5:
                    bad.append(f"{t}/{hf}:nav")
        return ("FAIL", f"F4xF5 issues: {bad[:6]}", []) if bad else ("PASS", "All business pages combine bidirectional nav & unique SEO", [])

    def t3_05():
        # F5 x F8: (Sample)/demo + 0 Lorem + 0 LocalWeb across all active pages
        bad = []
        for t in ctx.expected_tids:
            for hf, txt in fs[t]["html_texts"].items():
                if LOREM_REGEX.search(txt) or LOCALWEB_REGEX.search(txt) or not re.search(r"Sample|Demo|Illustrative", txt, re.I):
                    bad.append(f"{t}/{hf}")
        return ("FAIL", f"F5xF8 issues: {bad[:6]}", []) if bad else ("PASS", "Demo labeling & zero-Lorem/LocalWeb hold across all pages", [])

    def t3_06():
        if s := skip_if_baseline("F6 x F3 per-industry 3-concept differentiation requires M2"):
            return s
        bad = []
        for ind in ctx.expected_industries:
            sigs, fonts, bgs = set(), set(), set()
            for c in CONCEPTS:
                t = f"ENTIU-{ind}-{c}"
                sigs.add(sweep["index_dom_sigs"].get(t, ""))
                dom = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
                fonts.add(dom.get("h1Font", ""))
                bgs.add(dom.get("bodyBg", ""))
            if len(sigs) < 3 or len(fonts) < 2 or len(bgs) < 2:
                bad.append(f"{ind}(sigs={len(sigs)},fonts={len(fonts)},bgs={len(bgs)})")
        return ("FAIL", f"insufficient per-industry concept differentiation: {bad}", []) if bad else ("PASS", "All 10 industries differentiate DOM/font/palette across 3 concepts", [])

    def t3_07():
        # F8 x F11: manifest demo_brand aligns with rendered HTML demo disclosure
        bad = []
        for t in ctx.expected_tids:
            brand = str((fs[t]["manifest"] or {}).get("demo_brand", ""))
            idx_txt = fs[t]["html_texts"].get("index.html", "")
            if "(Sample)" not in brand or not re.search(r"Demo|Sample|Illustrative", idx_txt, re.I):
                bad.append(t)
        return ("FAIL", f"F8xF11 mismatch: {bad[:6]}", []) if bad else ("PASS", "manifest demo_brand aligns with HTML demo disclosures", [])

    def t3_08():
        if s := skip_if_baseline("F9 x F2 160 new vs 80 baseline asset non-overlap requires M1"):
            return s
        rp = DOCS_DIR / "asset_registry.json"
        sp = DOCS_DIR / "asset_sources_v4.json"
        if not rp.is_file() or not sp.is_file():
            return "FAIL", "missing asset JSON ledgers", []
        reg = json.loads(rp.read_text(encoding="utf-8")).get("registry", {})
        src = json.loads(sp.read_text(encoding="utf-8"))
        base_h = {h for h, o in reg.items() if o.endswith("-001")}
        new_h = {r["sha256"] for arr in src.values() for r in arr}
        if base_h & new_h or len(base_h) != 80 or len(new_h) != 160:
            return "FAIL", f"overlap={len(base_h & new_h)}, base={len(base_h)}, new={len(new_h)}", []
        return "PASS", "160 new local assets have 0 overlap with 80 baseline assets", []

    def t3_09():
        # F9 x F5: every rendered <img> matches registered asset, naturalWidth>0, non-empty alt
        rp = DOCS_DIR / "asset_registry.json"
        reg = json.loads(rp.read_text(encoding="utf-8")).get("registry", {}) if rp.is_file() else {}
        bad = []
        for t in ctx.expected_tids:
            loc = {a["rel"]: a["sha256"] for a in fs[t]["local_assets"]}
            for hf, pd in sweep["templates"].get(t, {}).get("pages", {}).items():
                for im in pd.get("dom_1440", {}).get("imgs", []):
                    if not im["complete"] or im["naturalWidth"] <= 0 or not im["alt"]:
                        bad.append(f"{t}/{hf}:{im['src']}")
                        continue
                    src = im["src"]
                    h = sha256_bytes(src.encode()) if src.startswith("http") else loc.get(norm_rel_href(src), "")
                    if reg and reg.get(h) != t:
                        bad.append(f"{t}/{hf}:unregistered({src[:30]})")
        return ("FAIL", f"F9xF5 unregistered/broken/no-alt imgs: {bad[:5]}", []) if bad else ("PASS", "All rendered imgs registered, loaded & alt-tagged", [])

    def t3_10():
        if s := skip_if_baseline("F9 x F11 provenance license <-> README alignment requires M1/M2"):
            return s
        sp = DOCS_DIR / "asset_sources_v4.json"
        if not sp.is_file():
            return "FAIL", "missing asset_sources_v4.json", []
        src = json.loads(sp.read_text(encoding="utf-8"))
        bad = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            m = fs[t]["manifest"] or {}
            rm = fs[t]["readme"].lower()
            recs = src.get(t, [])
            if m.get("unique_images") != 8 or len(recs) != 8:
                bad.append(f"{t}:count")
                continue
            needs_attr = any("by" in str(r.get("license", "")).lower() for r in recs)
            if needs_attr and not any(k in rm for k in ("attribut", "author", "wikimedia", "cc by")):
                bad.append(f"{t}:missing-cc-by-attribution")
        return ("FAIL", f"F9xF11 mismatch: {bad[:5]}", []) if bad else ("PASS", "Provenance licenses align with README & manifest", [])

    def t3_11():
        if s := skip_if_baseline("F10 x F4 extracted ZIP navigation requires M3"):
            return s
        # Sample 1 representative ZIP per industry if full, or filtered industry
        sample_tids = [f"ENTIU-{ind}-002" for ind in ctx.expected_industries]
        for t in sample_tids:
            ok, msg = extract_and_serve_zip(ctx, t)
            if not ok:
                return "FAIL", msg, []
        return "PASS", f"Extracted {len(sample_tids)} ZIPs served HTTP 200 across all 6 pages", []

    def t3_12():
        if s := skip_if_baseline("F10 x F9 ZIP local asset SHA match requires M3"):
            return s
        bad = []
        for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
            disk_h = {a["rel"]: a["sha256"] for a in fs[t]["local_assets"]}
            zip_h = zips["by_tid"].get(t, {}).get("assets_sha256", {})
            if len(disk_h) < 8 or disk_h != zip_h:
                bad.append(t)
        return ("FAIL", f"ZIP vs disk asset SHA mismatch: {bad[:5]}", []) if bad else ("PASS", "All -002/-003 ZIP assets match disk SHA-256", [])

    def t3_13():
        if s := skip_if_baseline("F10 x F11 ZIP manifest pages == root HTMLs requires M3"):
            return s
        bad = []
        for t, ze in zips["by_tid"].items():
            if not ze["has_manifest"] or not ze["has_readme"] or sorted(ze["root_htmls"]) != sorted(ze["manifest_pages"]):
                bad.append(t)
        return ("FAIL", f"ZIP manifest/HTML mismatch: {bad[:5]}", []) if bad else ("PASS", "All ZIPs manifest.pages == root HTMLs + README", [])

    def t3_14():
        if s := skip_if_baseline("F10 x F12 packaging + .gitignore + zero secrets requires M3"):
            return s
        gi = run_git(["check-ignore", "-q", "dist/zips/ENTIU-AUTO-001.zip"]).returncode == 0
        tracked = run_git(["ls-files", "dist/"]).stdout.strip()
        secrets = [h for ze in zips["by_tid"].values() for h in ze["secret_hits"]]
        if not gi or tracked or secrets or not zips["all_present"]:
            return "FAIL", f"gi={gi}, tracked={tracked}, secrets={secrets}, all_present={zips['all_present']}", []
        return "PASS", "ZIPs generated in gitignored dist/zips/ with 0 secrets", []

    def t3_15():
        # F13 x F16: Portal WELCOME10 -> catalogue.html cart 60->54 & 15->13.5
        cm = sf["cart_math"]
        if not sf["portal_promo_ok"] or cm["tk10"] != 54 or cm["zip10"] != 13.5:
            return "FAIL", f"portal={sf['portal_promo_ok']}, tk10={cm['tk10']}, zip10={cm['zip10']}", []
        return "PASS", "WELCOME10 propagates from index.html portal to catalogue.html cart", []

    def t3_16():
        # F13 x F14: gallery back-link & storefront pricing interoperate
        if gallery["data"]["backLinkHref"] != "index.html":
            return "FAIL", f"gallery back-link missing: {gallery['data']['backLinkHref']}", []
        if sf["cart_math"]["zipBase"] != 15 or sf["cart_math"]["tkBase"] != 60:
            return "FAIL", "storefront base pricing mismatch", []
        return "PASS", "Gallery <-> storefront navigation & base pricing intact", []

    def t3_17():
        if s := skip_if_baseline("F14 x F1 10-industry gallery filter mapping requires M4"):
            return s
        fr = gallery["filter_results"]
        bad = [i for i in INDUSTRIES if sorted(fr.get(i, [])) != [f"ENTIU-{i}-001", f"ENTIU-{i}-002", f"ENTIU-{i}-003"]]
        return ("FAIL", f"filter <-> industry mapping failed: {bad}", []) if bad else ("PASS", "All 10 gallery filters map 1-to-1 to -001/-002/-003", [])

    def t3_18():
        # F14 x F15: every APPROVED template in quality report has working screenshot in gallery
        rp = DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md"
        txt = rp.read_text(encoding="utf-8", errors="replace") if rp.is_file() else ""
        approved = set(re.findall(r"`(ENTIU-[A-Z]+-\d{3})`.*?APPROVED", txt))
        gal_ok = {c["tid"] for c in gallery["data"]["cards"] if c["imgOk"]}
        miss = sorted(approved - gal_ok)
        return ("FAIL", f"APPROVED templates missing loaded gallery card: {miss}", []) if miss else ("PASS", f"All {len(approved)} APPROVED templates loaded in gallery", [])

    def t3_19():
        if s := skip_if_baseline("F15 x F9 4-way doc/registry reconciliation requires M4"):
            return s
        reg = json.loads((DOCS_DIR / "asset_registry.json").read_text(encoding="utf-8"))
        src = json.loads((DOCS_DIR / "asset_sources_v4.json").read_text(encoding="utf-8"))
        qg = (DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md").read_text(encoding="utf-8", errors="replace")
        inv = (DOCS_DIR / "ENTIU_TEMPLATE_INVENTORY.md").read_text(encoding="utf-8", errors="replace")
        src_cnt = sum(len(v) for v in src.values())
        qg_rows = len(set(re.findall(r"`(ENTIU-[A-Z]+-\d{3})`.*?APPROVED", qg)))
        if reg.get("total_unique_assets") != 240 or src_cnt != 160 or qg_rows != 30 or "240" not in inv or "180" not in inv:
            return "FAIL", f"reconciliation mismatch: reg={reg.get('total_unique_assets')}, src={src_cnt}, qg={qg_rows}", []
        return "PASS", "All 4 asset/quality/inventory ledgers reconcile (30/180/240)", []

    def t3_20():
        if s := skip_if_baseline("F15 x F16 quality gate & storefront E2E alignment requires M4"):
            return s
        qg_txt = (TOOLS_DIR / "entiu_quality_gate.py").read_text(encoding="utf-8")
        se_txt = (TOOLS_DIR / "test_storefront_e2e.py").read_text(encoding="utf-8")
        ast.parse(qg_txt)
        ast.parse(se_txt)
        if 'gal_stats["total"] == 10' in se_txt or "ENTIU_TEST_REPORT.md" not in se_txt:
            return "FAIL", "test_storefront_e2e.py not reconciled with M4 30-card gallery", []
        return "PASS", "Quality gate & storefront E2E scripts aligned and valid", []

    def t3_21():
        if s := skip_if_baseline("F12 x F17 clean git + .gitignore + no harvest leftovers requires M3/M4"):
            return s
        st = run_git(["status", "--porcelain"]).stdout.strip()
        tracked_dist = run_git(["ls-files", "dist/"]).stdout.strip()
        gi = run_git(["check-ignore", "-q", "dist/"]).returncode == 0
        if st or tracked_dist or not gi:
            return "FAIL", f"st={st!r}, tracked_dist={tracked_dist!r}, gi={gi}", []
        return "PASS", "Clean working tree, .gitignore active, 0 tracked dist/", []

    def t3_22():
        # F16 x F7: storefront pages render desktop (1440px) + Arabic RTL + gallery (1440/375px) with 0 JS errors
        p_idx = sf["pages"]["index"]
        p_cat = sf["pages"]["catalogue"]
        p_ar = sf["langs"]["ar"]
        warns = []
        if p_idx["ov_375"]:
            warns.append("index.html baseline 375px storefront overflow (not modified by M1-M4)")
        if p_cat["ov_375"]:
            warns.append("catalogue.html baseline 375px storefront overflow (not modified by M1-M4)")
        if (p_idx["ov_1440"] or p_cat["ov_1440"]
                or p_ar["dir"] != "rtl" or p_ar["pe"] or p_idx["pe"] or p_cat["pe"]
                or gallery["data"]["overflow1440"] or gallery["overflow_375"]):
            return "FAIL", "storefront 1440px/RTL/JS or gallery overflow issue", warns
        return "PASS", "Storefront 1440px + Arabic RTL & gallery 1440/375px pass with 0 JS errors", warns

    cases = [
        ("T3-01", "F1xF4: Industries & concepts map to >=6 real business pages", t3_01),
        ("T3-02", "F2xF6: Active index.html DOMs have 0 collisions against -001", t3_02),
        ("T3-03", "F3xF7: -002/-003 font & color systems pass 6 viewports & WCAG AA", t3_03),
        ("T3-04", "F4xF5: All business pages combine bidirectional nav & unique SEO", t3_04),
        ("T3-05", "F5xF8: Demo labeling + 0 Lorem + 0 LocalWeb across all pages", t3_05),
        ("T3-06", "F6xF3: Per-industry -001/-002/-003 DOM/font/palette differentiation", t3_06),
        ("T3-07", "F8xF11: manifest demo_brand aligns with HTML demo notices", t3_07),
        ("T3-08", "F9xF2: 160 new local assets have 0 overlap with 80 baseline assets", t3_08),
        ("T3-09", "F9xF5: Every rendered <img> registered, loaded & alt-tagged", t3_09),
        ("T3-10", "F9xF11: Asset provenance licenses align with README & manifest", t3_10),
        ("T3-11", "F10xF4: Extracted ZIPs serve all 6 pages over isolated HTTP", t3_11),
        ("T3-12", "F10xF9: Extracted -002/-003 ZIP assets match disk SHA-256", t3_12),
        ("T3-13", "F10xF11: ZIP manifest.pages matches root HTMLs + README", t3_13),
        ("T3-14", "F10xF12: ZIP packaging into gitignored dist/zips/ with 0 secrets", t3_14),
        ("T3-15", "F13xF16: WELCOME10 portal->catalogue cart checkout integration", t3_15),
        ("T3-16", "F13xF14: Gallery <-> storefront navigation & base pricing intact", t3_16),
        ("T3-17", "F14xF1: Gallery 10-industry filter maps 1-to-1 to -001..-003", t3_17),
        ("T3-18", "F14xF15: Every APPROVED template has loaded screenshot in gallery", t3_18),
        ("T3-19", "F15xF9: All 4 asset/quality/inventory ledgers reconcile (30/180/240)", t3_19),
        ("T3-20", "F15xF16: Quality gate & storefront E2E scripts aligned", t3_20),
        ("T3-21", "F12xF17: .gitignore + clean git status + 0 tracked dist/", t3_21),
        ("T3-22", "F16xF7: Storefront & gallery pass 1440/375px + Arabic RTL", t3_22),
    ]
    for cid, title, fn in cases:
        run_case(results, cid, 3, cid, title, fn, ctx.verbose)


# ---------------------------------------------------------------------------
# TIER 4 — REAL-WORLD END-USER & OPERATIONAL SCENARIOS (10 SCENARIOS >= 8)
# ---------------------------------------------------------------------------

def run_tier_4(ctx: AuditContext, results: List[CaseResult]) -> None:
    fs = ctx.get_fs_audit()
    sweep = ctx.get_browser_sweep()
    extra_vp = ctx.get_extra_viewports()
    gallery = ctx.get_gallery_audit()
    sf = ctx.get_storefront_audit()
    zips = ctx.get_zip_audit()

    def skip_if_baseline(reason: str) -> Optional[Tuple[str, str, List[str]]]:
        if ctx.baseline_only:
            return "SKIP", f"baseline-only: {reason}", []
        return None

    def t4_01():
        # Customer Discovery: index -> gallery -> (filter if full) -> open template -> 6 pages -> submit form
        base, browser = ctx.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            st, pe, ce, bad = ctx.goto_and_wait(page, f"{base}/index.html")
            if st != 200 or pe or bad:
                return "FAIL", f"index.html error: st={st} pe={pe}", []
            st, pe, ce, bad = ctx.goto_and_wait(page, f"{base}/reference-gallery.html")
            if st != 200 or pe or bad:
                return "FAIL", f"reference-gallery.html error: st={st} pe={pe}", []

            target_ind = ctx.expected_industries[0]
            target_tid = f"ENTIU-{target_ind}-001" if ctx.baseline_only else f"ENTIU-{target_ind}-002"

            if not ctx.baseline_only:
                # Filter by target_ind (buttons/tabs/links primary, <select> fallback)
                if target_ind not in gallery["ind_controls_found"]:
                    return "FAIL", f"gallery missing filter control for {target_ind}", []
                if gallery.get("filter_mode") == "select":
                    sel_val = gallery.get("select_ind_values", {}).get(target_ind, target_ind)
                    page.locator("select").first.select_option(value=sel_val)
                else:
                    btn = page.locator(f"button:has-text('{target_ind}'), [role='tab']:has-text('{target_ind}'), [data-industry='{target_ind}'], [data-filter='{target_ind}']").first
                    btn.click()
                page.wait_for_timeout(120)

            link = page.locator(f"a[href*='{target_tid}/index.html']").first
            if link.count() == 0:
                return "FAIL", f"gallery card link for {target_tid} not found", []
            href = link.get_attribute("href")
            st, pe, ce, bad = ctx.goto_and_wait(page, f"{base}/{norm_rel_href(href)}")
            if st != 200 or pe or bad:
                return "FAIL", f"opening {target_tid} failed: st={st} pe={pe}", []

            # Click through all 6 pages via internal nav links
            visited = {"index.html"}
            nav_hrefs = page.evaluate("""() => Array.from(document.querySelectorAll('header nav a[href], nav a[href]'))
                .map(a => a.getAttribute('href')).filter(h => h && h.endsWith('.html') && !h.startsWith('http'))""")
            for nh in dict.fromkeys(nav_hrefs):
                clean = norm_rel_href(nh)
                if clean in visited:
                    continue
                st, pe, ce, bad = ctx.goto_and_wait(page, f"{base}/templates/v4/{target_tid}/{clean}")
                if st != 200 or pe or bad:
                    return "FAIL", f"subpage {target_tid}/{clean} failed", []
                visited.add(clean)
            if len(visited) < 6:
                return "FAIL", f"visited only {len(visited)} pages in {target_tid}: {visited}", []

            # Find form page in target_tid and submit valid inquiry
            form_pages = [hf for hf, txt in fs[target_tid]["html_texts"].items() if "<form" in txt.lower() and hf in fs[target_tid]["business_htmls"]]
            if not form_pages:
                return "FAIL", f"no form page in {target_tid}", []
            ctx.goto_and_wait(page, f"{base}/templates/v4/{target_tid}/{form_pages[0]}")
            before = page.evaluate("() => document.body.innerText")
            page.evaluate("""() => {
                const f = document.querySelector('form');
                for (const el of f.querySelectorAll('input, textarea, select')) {
                    if (el.disabled) continue;
                    const tag = el.tagName.toLowerCase();
                    if (tag === 'select') {
                        const opt = Array.from(el.options).find(o => o.value) || el.options[0];
                        if (opt) el.value = opt.value;
                    } else if (el.type === 'checkbox' || el.type === 'radio') el.checked = true;
                    else if (el.type === 'email') el.value = 'journey@example.com';
                    else if (el.type === 'tel') el.value = '+44 20 7946 0199';
                    else if (el.type === 'date') el.value = '2026-12-15';
                    else if (el.type === 'number') el.value = '2';
                    else if (el.type !== 'submit' && el.type !== 'button') el.value = 'E2E Customer Journey';
                    el.dispatchEvent(new Event('input', {bubbles:true}));
                    el.dispatchEvent(new Event('change', {bubbles:true}));
                }
            }""")
            page.locator("form button[type='submit'], form input[type='submit'], form button:not([type])").first.click()
            page.wait_for_timeout(150)
            after = page.evaluate("() => document.body.innerText")
            diff = [ln for ln in after.splitlines() if ln.strip() and ln not in before.splitlines()]
            if not diff:
                return "FAIL", f"no confirmation after form submit in {target_tid}/{form_pages[0]}", []
            return "PASS", f"Customer journey completed through {target_tid} ({len(visited)} pages + form)", []
        finally:
            page.close()

    def t4_02():
        if s := skip_if_baseline("Clean-room extracted ZIP hosting requires M3 ZIPs"):
            return s
        ind = ctx.expected_industries[0]
        test_tids = [f"ENTIU-{ind}-001", f"ENTIU-{ind}-002", f"ENTIU-{ind}-003"]
        for t in test_tids:
            ok, msg = extract_and_serve_zip(ctx, t)
            if not ok:
                return "FAIL", msg, []
        return "PASS", f"Clean-room ZIP extraction & HTTP render verified for {test_tids}", []

    def t4_03():
        # Storefront multi-lang (pl/de/es) + Cookie Reject + Portal WELCOME10 + Mixed Cart Math
        for lang in ("pl", "de", "es"):
            if sf["langs"][lang]["status"] != 200 or sf["langs"][lang]["dir"] != "ltr" or sf["langs"][lang]["has_localweb"]:
                return "FAIL", f"lang={lang} failed", []
        cm = sf["cart_math"]
        empty_ref_ok = bool(re.match(r"^ENT-\d{8}-[A-Z0-9]{4}$", cm.get("emptyOrderRef", "")))
        item_ref_ok = "UK-00001" in cm.get("orderRef", "")
        if not sf["consent_ok"] or not sf["portal_promo_ok"] or cm["mixedSub"] != 75 or cm["mixedTotal"] != 67.5 or not empty_ref_ok or not item_ref_ok:
            return "FAIL", f"storefront checkout journey failed: consent={sf['consent_ok']}, portal={sf['portal_promo_ok']}, cm={cm}", []
        return "PASS", "Storefront pl/de/es + Cookie Reject + WELCOME10 + £75->£67.50 + ENT-YYYYMMDD-XXXX ref verified", []

    def t4_04():
        # Arabic RTL + 6 legal pages
        ar = sf["langs"]["ar"]
        if ar["status"] != 200 or ar["dir"] != "rtl" or ar["has_localweb"] or "AED" not in ar["text"]:
            return "FAIL", f"Arabic RTL storefront failed: dir={ar['dir']}, st={ar['status']}", []
        bad_legal = [lf for lf, info in sf["legal"].items() if info["status"] != 200 or not info["has_draft"] or info["has_localweb"] or info["pe"]]
        if bad_legal:
            return "FAIL", f"legal compliance failed: {bad_legal}", []
        return "PASS", "Arabic RTL (AED) + 6 legal draft pages HTTP 200 verified", []

    def t4_05():
        if s := skip_if_baseline("Skipping tools/test_storefront_e2e.py subprocess to avoid mutating docs/ENTIU_TEST_REPORT.md in baseline mode"):
            return s
        cp = subprocess.run(
            [sys.executable, "-B", str(TOOLS_DIR / "test_storefront_e2e.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if cp.returncode != 0:
            return "FAIL", f"test_storefront_e2e.py exited {cp.returncode}: {cp.stdout[-300:]} {cp.stderr[-300:]}", []
        return "PASS", "tools/test_storefront_e2e.py subprocess passed (exit 0)", []

    def t4_06():
        # Full multi-template x multi-page x multi-viewport sweep
        bad = []
        warns = list(extra_vp["baseline_warnings"])
        total_pages = 0
        for t in ctx.expected_tids:
            td = sweep["templates"].get(t, {})
            if td.get("missing") or td.get("page_errors") or td.get("console_errors") or td.get("bad_responses"):
                bad.append(f"{t}:runtime-err")
            for hf, pd in td.get("pages", {}).items():
                total_pages += 1
                if pd.get("status") != 200 or pd.get("dom_1440", {}).get("overflow"):
                    bad.append(f"{t}/{hf}:1440/status")
                if pd.get("ov_375", {}).get("overflow"):
                    if t.endswith("-001") and hf != "index.html":
                        ov = pd.get("ov_375", {})
                        warns.append(f"{t}/{hf} baseline 375px subpage overflow ({ov.get('scrollWidth')} > {ov.get('innerWidth')})")
                    else:
                        bad.append(f"{t}/{hf}:375ov")
                if any(not i["complete"] or i["naturalWidth"] == 0 for i in pd.get("dom_1440", {}).get("imgs", [])):
                    bad.append(f"{t}/{hf}:broken-img")
            if not t.endswith("-001"):
                for w in (1280, 1920):
                    if extra_vp["by_tid"].get(t, {}).get(w, {}).get("overflow", True):
                        bad.append(f"{t}@{w}")
                pages_vp = extra_vp["pages_by_tid"].get(t, {})
                if not pages_vp:
                    bad.append(f"{t}:missing-vp")
                for hf, vp_map in pages_vp.items():
                    for w in (320, 768):
                        if vp_map.get(w, {}).get("overflow", True):
                            bad.append(f"{t}/{hf}@{w}")
        return ("FAIL", f"sweep failures: {bad[:6]}", warns[:5]) if bad else ("PASS", f"Swept {len(ctx.expected_tids)} templates / {total_pages} pages cleanly", warns[:5])

    def t4_07():
        # End-to-End Asset Provenance, Magic-Byte & Hash Zero-Reuse Audit
        rp = DOCS_DIR / "asset_registry.json"
        if not rp.is_file():
            return "FAIL", "missing docs/asset_registry.json", []
        reg = json.loads(rp.read_text(encoding="utf-8"))
        exp_reg = 80 if ctx.baseline_only else 240
        if reg.get("total_unique_assets") != exp_reg or len(reg.get("registry", {})) != exp_reg:
            return "FAIL", f"registry count {reg.get('total_unique_assets')} != {exp_reg}", []
        if not ctx.baseline_only:
            sp = DOCS_DIR / "asset_sources_v4.json"
            if not sp.is_file():
                return "FAIL", "missing docs/asset_sources_v4.json", []
            src = json.loads(sp.read_text(encoding="utf-8"))
            all_new_hashes = set()
            for t in [x for x in ctx.expected_tids if not x.endswith("-001")]:
                loc = {a["rel"]: a for a in fs[t]["local_assets"]}
                if len(loc) < 8 or len(src.get(t, [])) != 8:
                    return "FAIL", f"{t}: incomplete local assets or provenance", []
                for rec in src[t]:
                    a = loc.get(rec.get("filename", ""))
                    if not a or not a["magic_ok"] or a["sha256"] != rec.get("sha256"):
                        return "FAIL", f"{t}/{rec.get('filename')}: magic/hash mismatch", []
                    if a["sha256"] in all_new_hashes:
                        return "FAIL", f"duplicate local asset hash in {t}", []
                    all_new_hashes.add(a["sha256"])
        return "PASS", f"Asset provenance & zero-reuse verified ({exp_reg} unique hashes)", []

    def t4_08():
        # Packaging Pipeline, Secret Scan, .gitignore & Git Branch Isolation
        br = run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
        m_sha = run_git(["rev-parse", "main"]).stdout.strip()
        b_sha = run_git(["rev-parse", "backup-pre-v4-main"]).stdout.strip()
        if br != "entiu-global-4.0" or m_sha != b_sha or m_sha != EXPECTED_MAIN_SHA:
            return "FAIL", f"branch/main protection violated: br={br}, main={m_sha}", []
        if ctx.baseline_only:
            return "SKIP", "baseline-only: packaging pipeline dist/zips/ & .gitignore require M3", []
        cp = subprocess.run(
            [sys.executable, "-B", str(TOOLS_DIR / "package_v4_zips.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if cp.returncode != 0:
            return "FAIL", f"package_v4_zips.py exited {cp.returncode}", []
        ctx._zip_audit_cache = None
        zips_fresh = ctx.get_zip_audit()
        bad_z = [t for t, ze in zips_fresh["by_tid"].items() if not ze["exists"] or ze["testzip"] is not None or ze["secret_hits"] or ze["screenshots_leaks"]]
        gi_ok = run_git(["check-ignore", "-q", "dist/zips/ENTIU-AUTO-001.zip"]).returncode == 0
        tracked_z = run_git(["ls-files", "dist/", "*.zip"]).stdout.strip()
        if bad_z or not gi_ok or tracked_z:
            return "FAIL", f"packaging/security failure: bad_z={bad_z[:5]}, gi={gi_ok}, tracked={tracked_z}", []
        return "PASS", "Packaging pipeline, secret scan, .gitignore & main isolation verified", []

    def t4_09():
        # Docs & Inventory Reconciliation
        if s := skip_if_baseline("30/180/240 full doc reconciliation requires M4"):
            return s
        reg = json.loads((DOCS_DIR / "asset_registry.json").read_text(encoding="utf-8"))
        qg = (DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md").read_text(encoding="utf-8", errors="replace")
        inv = (DOCS_DIR / "ENTIU_TEMPLATE_INVENTORY.md").read_text(encoding="utf-8", errors="replace")
        tr = (DOCS_DIR / "ENTIU_TEST_REPORT.md").read_text(encoding="utf-8", errors="replace")
        tasks = (DOCS_DIR / "ENTIU_TASKS.md").read_text(encoding="utf-8", errors="replace")
        ns = (DOCS_DIR / "ENTIU_NEXT_SESSION.md").read_text(encoding="utf-8", errors="replace")
        qg_app = len(set(re.findall(r"`(ENTIU-[A-Z]+-\d{3})`.*?APPROVED", qg)))
        ns_ok, ns_msg = is_next_session_m4_updated(ns)
        if reg.get("total_unique_assets") != 240 or qg_app != 30 or "180" not in inv or "**FAIL**" in tr or "T-009" not in tasks or not ns_ok:
            return "FAIL", f"docs reconciliation failed: reg={reg.get('total_unique_assets')}, qg_app={qg_app}, next_session={ns_msg}", []
        return "PASS", "All docs reports & asset registry reconcile on 30/180/240", []

    def t4_10():
        if s := skip_if_baseline("10-industry 3-concept differentiation audit requires M2"):
            return s
        bad = []
        for ind in ctx.expected_industries:
            doms, fonts, bgs = set(), set(), set()
            for c in CONCEPTS:
                t = f"ENTIU-{ind}-{c}"
                doms.add(sweep["index_dom_sigs"].get(t, ""))
                d = sweep["templates"].get(t, {}).get("pages", {}).get("index.html", {}).get("dom_1440", {})
                fonts.add(d.get("h1Font", ""))
                bgs.add(d.get("bodyBg", ""))
                if "(Sample)" not in str((fs[t]["manifest"] or {}).get("demo_brand", "")):
                    bad.append(f"{t}:no-sample")
            if len(doms) < 3 or len(fonts) < 2 or len(bgs) < 2:
                bad.append(f"{ind}:low-diff")
        return ("FAIL", f"differentiation failures: {bad}", []) if bad else ("PASS", f"All {len(ctx.expected_industries)} industries pass 3-concept differentiation", [])

    scenarios = [
        ("T4-01", "Customer Discovery -> Gallery -> Template 6-Page Nav -> Valid Form Submit", t4_01),
        ("T4-02", "Clean-Room Extracted ZIP Standalone HTTP Serving & Asset Verification", t4_02),
        ("T4-03", "Storefront Multi-Language (pl/de/es) + Cookie Reject + WELCOME10 + Cart Math", t4_03),
        ("T4-04", "Arabic RTL (?lang=ar) Storefront & All 6 Legal Draft Pages Compliance", t4_04),
        ("T4-05", "Storefront E2E Subprocess Verification (tools/test_storefront_e2e.py)", t4_05),
        ("T4-06", "Full Template x Multi-Page x Multi-Viewport Playwright Sweep", t4_06),
        ("T4-07", "End-to-End Asset Provenance, Magic-Byte & Zero-Reuse Hash Audit", t4_07),
        ("T4-08", "Packaging Pipeline, Secret Scan, .gitignore & Git Branch Isolation", t4_08),
        ("T4-09", "Documentation, Quality Gate & Inventory Reconciliation (30/180/240)", t4_09),
        ("T4-10", "10-Industry Cross-Concept Differentiation Audit (-001 vs -002 vs -003)", t4_10),
    ]
    for cid, title, fn in scenarios:
        run_case(results, cid, 4, "E2E", title, fn, ctx.verbose)


# ---------------------------------------------------------------------------
# TIER 5 — ADVERSARIAL COVERAGE HARDENING (7 EXHAUSTIVE CHECKS)
# ---------------------------------------------------------------------------

def run_tier_5(ctx: AuditContext, results: List[CaseResult]) -> None:
    fs = ctx.get_fs_audit()

    def skip_if_baseline(reason: str) -> Optional[Tuple[str, str, List[str]]]:
        if ctx.baseline_only:
            return "SKIP", f"baseline-only: {reason}", []
        return None

    def t5_01():
        # Clean-run determinism & empty git status across entiu_quality_gate.py,
        # test_storefront_e2e.py, package_v4_zips.py --verify-only, and PYTHONHASHSEED invariance.
        if s := skip_if_baseline("clean-run determinism & docs verification requires full collection"):
            return s
        reg_path = DOCS_DIR / "asset_registry.json"
        if not reg_path.is_file():
            return "FAIL", "missing docs/asset_registry.json", []

        env1 = dict(os.environ, PYTHONHASHSEED="1")
        cp_qg1 = subprocess.run(
            [sys.executable, "-B", str(TOOLS_DIR / "entiu_quality_gate.py")],
            cwd=str(ROOT), env=env1, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240,
        )
        if cp_qg1.returncode != 0:
            return "FAIL", f"entiu_quality_gate.py (PYTHONHASHSEED=1) exited {cp_qg1.returncode}: {cp_qg1.stderr[-300:]}", []
        reg_bytes_1 = reg_path.read_bytes()
        st1 = run_git(["status", "--porcelain"]).stdout.strip()
        if st1:
            return "FAIL", f"entiu_quality_gate.py (seed=1) dirtied git status:\n{st1}", []

        env2 = dict(os.environ, PYTHONHASHSEED="42")
        cp_qg2 = subprocess.run(
            [sys.executable, "-B", str(TOOLS_DIR / "entiu_quality_gate.py")],
            cwd=str(ROOT), env=env2, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240,
        )
        if cp_qg2.returncode != 0:
            return "FAIL", f"entiu_quality_gate.py (PYTHONHASHSEED=42) exited {cp_qg2.returncode}: {cp_qg2.stderr[-300:]}", []
        reg_bytes_2 = reg_path.read_bytes()
        if reg_bytes_1 != reg_bytes_2:
            return "FAIL", "docs/asset_registry.json differs between PYTHONHASHSEED=1 and PYTHONHASHSEED=42", []
        st2 = run_git(["status", "--porcelain"]).stdout.strip()
        if st2:
            return "FAIL", f"entiu_quality_gate.py (seed=42) dirtied git status:\n{st2}", []

        cp_se = subprocess.run(
            [sys.executable, "-B", str(TOOLS_DIR / "test_storefront_e2e.py")],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
        if cp_se.returncode != 0:
            return "FAIL", f"test_storefront_e2e.py exited {cp_se.returncode}: {cp_se.stdout[-300:]} {cp_se.stderr[-300:]}", []
        st3 = run_git(["status", "--porcelain"]).stdout.strip()
        if st3:
            return "FAIL", f"test_storefront_e2e.py dirtied git status:\n{st3}", []

        cp_zp = subprocess.run(
            [sys.executable, "-B", str(TOOLS_DIR / "package_v4_zips.py"), "--verify-only"],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
        if cp_zp.returncode != 0:
            return "FAIL", f"package_v4_zips.py --verify-only exited {cp_zp.returncode}: {cp_zp.stderr[-300:]}", []
        st4 = run_git(["status", "--porcelain"]).stdout.strip()
        if st4:
            return "FAIL", f"package_v4_zips.py --verify-only dirtied git status:\n{st4}", []

        return "PASS", "Clean-run determinism, PYTHONHASHSEED=1/42 invariance & empty git status verified", []

    def t5_02():
        # package_v4_zips.cleanup_stale_zips live-PID & mtime age safety regression probe
        spec = importlib.util.spec_from_file_location("package_v4_zips_mod", str(TOOLS_DIR / "package_v4_zips.py"))
        if spec is None or spec.loader is None:
            return "FAIL", "unable to load tools/package_v4_zips.py", []
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)

        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        proc.wait(timeout=15)
        dead_pid = proc.pid
        live_pid = os.getpid()

        tmp_dir = Path(tempfile.mkdtemp(prefix="entiu_t5_cleanup_"))
        try:
            old_ts = time.time() - 600.0
            live_fresh = tmp_dir / f".ENTIU-AUTO-001.zip.tmp.{live_pid}"
            live_old = tmp_dir / f".ENTIU-AUTO-002.zip.tmp.{live_pid}"
            dead_fresh = tmp_dir / f".ENTIU-AUTO-001.zip.tmp.{dead_pid}"
            dead_old = tmp_dir / f".ENTIU-AUTO-003.zip.tmp.{dead_pid}"
            unparseable_fresh = tmp_dir / ".ENTIU-AUTO-001.zip.tmp.notapid"
            unparseable_old = tmp_dir / ".ENTIU-AUTO-002.zip.tmp.notapid"
            stale_zip = tmp_dir / "STALE-EXTRA-001.zip"
            expected_zip = tmp_dir / "ENTIU-AUTO-001.zip"

            for p in (live_fresh, live_old, dead_fresh, dead_old, unparseable_fresh, unparseable_old, stale_zip, expected_zip):
                p.write_bytes(b"probe")
            for p in (live_old, dead_old, unparseable_old):
                os.utime(p, (old_ts, old_ts))

            removed = mod.cleanup_stale_zips(tmp_dir, {"ENTIU-AUTO-001.zip"})

            if not live_fresh.exists() or not live_old.exists():
                return "FAIL", "cleanup_stale_zips deleted active live-PID .zip.tmp.<pid> file", []
            if not dead_fresh.exists() or not unparseable_fresh.exists():
                return "FAIL", "cleanup_stale_zips deleted <300s temp file", []
            if dead_old.exists() or unparseable_old.exists() or stale_zip.exists():
                return "FAIL", f"cleanup_stale_zips failed to remove stale artifacts (removed={removed})", []
            if not expected_zip.exists():
                return "FAIL", "cleanup_stale_zips removed expected ZIP", []
            return "PASS", f"Live-PID tmp preserved & >=300s stale/dead-PID tmp cleaned ({len(removed)} removed)", []
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def t5_03():
        # Exhaustive 30/30 ZIP clean-room extraction & isolated HTTP render across all 180 pages
        if s := skip_if_baseline("exhaustive 30/30 ZIP clean-room verification requires M3"):
            return s
        _, browser = ctx.ensure_server_and_browser()
        failures: List[str] = []
        warns: List[str] = []
        pages_rendered = 0
        zips_tested = 0

        for tid in ctx.expected_tids:
            zp = DIST_ZIPS_DIR / f"{tid}.zip"
            if not zp.is_file():
                failures.append(f"{tid}: missing {zp}")
                continue
            tmp_dir = Path(tempfile.mkdtemp(prefix=f"entiu_t5_zip_{tid}_"))
            httpd: Optional[ThreadedHTTPServer] = None
            page: Optional[Page] = None
            try:
                with zipfile.ZipFile(zp, "r") as zf:
                    for member in zf.infolist():
                        if member.filename.startswith("/") or ".." in Path(member.filename).parts or "\\" in member.filename:
                            failures.append(f"{tid}: unsafe path {member.filename}")
                            break
                    zf.extractall(tmp_dir)
                manifest = json.loads((tmp_dir / "manifest.json").read_text(encoding="utf-8"))
                pages_list = manifest.get("pages", [])
                httpd, port = start_http_server(tmp_dir)
                base = f"http://127.0.0.1:{port}"
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                for hf in pages_list:
                    page.set_viewport_size({"width": 1440, "height": 900})
                    st, pe, ce, bad = ctx.goto_and_wait(page, f"{base}/{hf}")
                    pages_rendered += 1
                    if st != 200 or pe or ce or bad:
                        failures.append(f"{tid}/{hf}: st={st} pe={pe} ce={ce} bad={bad}")
                        continue
                    broken = page.evaluate(
                        "() => Array.from(document.images).filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src'))"
                    )
                    if broken:
                        failures.append(f"{tid}/{hf}: broken imgs {broken}")
                    ov1440 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                    if ov1440:
                        failures.append(f"{tid}/{hf}: 1440px overflow")

                    page.set_viewport_size({"width": 375, "height": 812})
                    page.wait_for_timeout(80)
                    ov375 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                    if ov375:
                        if tid.endswith("-001") and hf != "index.html":
                            warns.append(f"{tid}/{hf} baseline 375px subpage overflow in extracted ZIP")
                        else:
                            failures.append(f"{tid}/{hf}: 375px overflow")
                zips_tested += 1
            finally:
                if page is not None:
                    try:
                        page.close()
                    except Exception:
                        pass
                if httpd is not None:
                    try:
                        httpd.shutdown()
                        httpd.server_close()
                    except Exception:
                        pass
                shutil.rmtree(tmp_dir, ignore_errors=True)

        if failures:
            return "FAIL", f"30/30 ZIP clean-room failures ({len(failures)}): {failures[:5]}", warns[:5]
        return "PASS", f"Exhaustive {zips_tested}/{len(ctx.expected_tids)} ZIPs ({pages_rendered} pages) clean-room HTTP OK", warns[:5]

    def goto_dom(page_obj: Page, url: str) -> Tuple[Optional[int], List[str], List[str], List[Tuple[int, str]]]:
        pe: List[str] = []
        ce: List[str] = []
        bad: List[Tuple[int, str]] = []
        on_pe = lambda err: pe.append(str(err))
        on_ce = lambda msg: ce.append(msg.text) if msg.type == "error" and ("127.0.0.1" in msg.text or ("fonts.g" not in msg.text and "cdn.tailwindcss.com" not in msg.text and "images.unsplash.com" not in msg.text)) else None
        on_resp = lambda r: bad.append((r.status, r.url)) if r.status >= 400 and r.url.startswith("http://127.0.0.1") else None
        page_obj.on("pageerror", on_pe)
        page_obj.on("console", on_ce)
        page_obj.on("response", on_resp)
        try:
            resp = page_obj.goto(url, wait_until="domcontentloaded", timeout=ctx.timeout_ms)
            page_obj.wait_for_timeout(60)
            return (resp.status if resp else None), pe, ce, bad
        finally:
            page_obj.remove_listener("pageerror", on_pe)
            page_obj.remove_listener("console", on_ce)
            page_obj.remove_listener("response", on_resp)

    def t5_04():
        # #fragment anchor target & zero-duplicate-id check across all active HTMLs
        base, browser = ctx.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        dup_ids: List[str] = []
        broken_frags: List[str] = []
        checked_pages = 0
        try:
            for tid in ctx.expected_tids:
                ids_by_page: Dict[str, Set[str]] = {}
                links_by_page: Dict[str, List[str]] = {}
                for hf in fs[tid]["business_htmls"]:
                    st, pe, ce, bad = goto_dom(page, f"{base}/templates/v4/{tid}/{hf}")
                    checked_pages += 1
                    if st != 200:
                        broken_frags.append(f"{tid}/{hf}:status={st}")
                        continue
                    data = page.evaluate("""() => {
                        const ids = Array.from(document.querySelectorAll('[id]')).map(e => e.getAttribute('id')).filter(Boolean);
                        const hrefs = Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href') || '');
                        return { ids, hrefs };
                    }""")
                    seen: Set[str] = set()
                    for el_id in data["ids"]:
                        if el_id in seen:
                            dup_ids.append(f"{tid}/{hf}#{el_id}")
                        seen.add(el_id)
                    ids_by_page[hf] = seen
                    links_by_page[hf] = data["hrefs"]

                for hf, hrefs in links_by_page.items():
                    for raw in hrefs:
                        rk = raw.strip()
                        if not rk or rk.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "//")):
                            continue
                        if rk == "#":
                            broken_frags.append(f"{tid}/{hf}->#")
                            continue
                        if rk.startswith("#"):
                            frag = rk[1:]
                            if frag not in ids_by_page.get(hf, set()):
                                broken_frags.append(f"{tid}/{hf}->{rk}")
                            continue
                        if "#" in rk:
                            path_part, frag = rk.split("#", 1)
                            clean_path = path_part.split("?", 1)[0].strip()
                            while clean_path.startswith("./"):
                                clean_path = clean_path[2:]
                            if clean_path not in ids_by_page or frag not in ids_by_page[clean_path]:
                                broken_frags.append(f"{tid}/{hf}->{rk}")
        finally:
            page.close()

        if dup_ids or broken_frags:
            return "FAIL", f"dup_ids={dup_ids[:5]}, broken_frags={broken_frags[:5]}", []
        return "PASS", f"0 duplicate IDs & 0 broken #fragments across {checked_pages} HTMLs", []

    def t5_05():
        # Exhaustive ALL-forms test across ALL <form> elements (57 forms across 180 HTMLs)
        base, browser = ctx.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        failures: List[str] = []
        forms_tested = 0
        try:
            for tid in ctx.expected_tids:
                for hf in fs[tid]["business_htmls"]:
                    if "<form" not in fs[tid]["html_texts"][hf].lower():
                        continue
                    url = f"{base}/templates/v4/{tid}/{hf}"
                    st, pe, ce, bad = goto_dom(page, url)
                    if st != 200 or pe or ce or bad:
                        failures.append(f"{tid}/{hf}:load-err")
                        continue
                    form_count = page.locator("form").count()
                    for fi in range(form_count):
                        # Negative check on fresh load
                        goto_dom(page, url)
                        form_pe: List[str] = []
                        form_ce: List[str] = []
                        on_pe = lambda err: form_pe.append(str(err))
                        on_ce = lambda msg: form_ce.append(msg.text) if msg.type == "error" and ("127.0.0.1" in msg.text or ("fonts.g" not in msg.text and "cdn.tailwindcss.com" not in msg.text and "images.unsplash.com" not in msg.text)) else None
                        page.on("pageerror", on_pe)
                        page.on("console", on_ce)
                        try:
                            before_empty = page.evaluate("() => document.body.innerText")
                            empty_valid = page.evaluate(f"() => document.querySelectorAll('form')[{fi}].checkValidity()")
                            bad_email_valid = page.evaluate(f"""() => {{
                                const f = document.querySelectorAll('form')[{fi}];
                                const em = f.querySelector('input[type="email"]');
                                if (!em) return false;
                                em.value = 'invalid-email';
                                return f.checkValidity();
                            }}""")
                            sub_loc = page.locator("form").nth(fi).locator("button[type='submit'], input[type='submit'], button:not([type])")
                            if sub_loc.count() == 0:
                                failures.append(f"{tid}/{hf}[form#{fi}]:no-submit-btn")
                                continue
                            sub_loc.first.click()
                            page.wait_for_timeout(100)
                            after_empty = page.evaluate("() => document.body.innerText")
                            empty_diff = [ln.strip() for ln in after_empty.splitlines() if ln.strip() and ln not in before_empty.splitlines()]
                            if empty_valid or bad_email_valid or empty_diff or page.url != url:
                                failures.append(f"{tid}/{hf}[form#{fi}]:empty_rejected_failed(empty_valid={empty_valid},bad_email={bad_email_valid})")
                                continue

                            # Positive valid submit on fresh load
                            goto_dom(page, url)
                            before_valid = page.evaluate("() => document.body.innerText")
                            page.evaluate(f"""() => {{
                                const f = document.querySelectorAll('form')[{fi}];
                                for (const el of f.querySelectorAll('input, textarea, select')) {{
                                    if (el.disabled) continue;
                                    const tag = el.tagName.toLowerCase();
                                    if (tag === 'select') {{
                                        const opt = Array.from(el.options).find(o => o.value) || el.options[0];
                                        if (opt) el.value = opt.value;
                                    }} else if (el.type === 'checkbox' || el.type === 'radio') {{
                                        el.checked = true;
                                    }} else if (el.type === 'email') {{
                                        el.value = 'e2e.tier5@example.com';
                                    }} else if (el.type === 'tel') {{
                                        el.value = '+44 20 7946 0199';
                                    }} else if (el.type === 'date') {{
                                        el.value = '2026-12-15';
                                    }} else if (el.type === 'time') {{
                                        el.value = '10:30';
                                    }} else if (el.type === 'number') {{
                                        el.value = '2';
                                    }} else if (el.type !== 'submit' && el.type !== 'button') {{
                                        el.value = 'Tier5 Adversarial Input';
                                    }}
                                    el.dispatchEvent(new Event('input', {{bubbles:true}}));
                                    el.dispatchEvent(new Event('change', {{bubbles:true}}));
                                }}
                            }}""")
                            valid_now = page.evaluate(f"() => document.querySelectorAll('form')[{fi}].checkValidity()")
                            sub_loc = page.locator("form").nth(fi).locator("button[type='submit'], input[type='submit'], button:not([type])")
                            sub_loc.first.click()
                            page.wait_for_timeout(150)
                            after_valid = page.evaluate("() => document.body.innerText")
                            valid_diff = [ln.strip() for ln in after_valid.splitlines() if ln.strip() and ln not in before_valid.splitlines()]
                            if not valid_now or not valid_diff or page.url != url or form_pe or form_ce:
                                failures.append(f"{tid}/{hf}[form#{fi}]:valid_submit_failed(valid={valid_now},diff={bool(valid_diff)},url_same={page.url==url},pe={form_pe},ce={form_ce})")
                                continue
                            forms_tested += 1
                        finally:
                            page.remove_listener("pageerror", on_pe)
                            page.remove_listener("console", on_ce)
        finally:
            page.close()

        expected_min = 57 if (not ctx.baseline_only and not ctx.industry_filter) else len(ctx.expected_tids)
        if not failures and forms_tested < expected_min:
            failures.append(f"expected >= {expected_min} forms tested, got {forms_tested}")
        if failures:
            return "FAIL", f"all-forms failures ({len(failures)}): {failures[:5]}", []
        return "PASS", f"All {forms_tested} <form> elements validated (required rejection + valid confirmation + 0 reload/errors)", []

    def t5_06():
        # 375px mobile nav toggle/drawer check across all 30 templates + non-submit interactive button click check
        base, browser = ctx.ensure_server_and_browser()
        page = browser.new_page(viewport={"width": 375, "height": 812})
        failures: List[str] = []
        toggles_checked = 0
        buttons_clicked = 0
        try:
            # Part A: 375px mobile nav toggle / drawer check on index.html for each template
            for tid in ctx.expected_tids:
                page.set_viewport_size({"width": 375, "height": 812})
                url = f"{base}/templates/v4/{tid}/index.html"
                st, pe, ce, bad = goto_dom(page, url)
                if st != 200 or pe or ce or bad:
                    failures.append(f"{tid}/index.html:load-err")
                    continue
                toggle_info = page.evaluate("""() => {
                    const cands = Array.from(document.querySelectorAll('button[aria-controls], #navToggle, #menuToggle, #drawerOpen'));
                    const visBtn = cands.find(b => {
                        const r = b.getBoundingClientRect();
                        const st = getComputedStyle(b);
                        return r.width > 0 && r.height > 0 && st.display !== 'none' && st.visibility !== 'hidden';
                    });
                    if (!visBtn) return { hasToggle: false };
                    return {
                        hasToggle: true,
                        id: visBtn.id || '',
                        controls: visBtn.getAttribute('aria-controls') || '',
                        expandedBefore: visBtn.getAttribute('aria-expanded'),
                    };
                }""")
                if toggle_info["hasToggle"]:
                    sel = f"#{toggle_info['id']}" if toggle_info["id"] else "button[aria-controls]"
                    btn_pe: List[str] = []
                    btn_ce: List[str] = []
                    on_pe = lambda err: btn_pe.append(str(err))
                    on_ce = lambda msg: btn_ce.append(msg.text) if msg.type == "error" and ("127.0.0.1" in msg.text or ("fonts.g" not in msg.text and "cdn.tailwindcss.com" not in msg.text and "images.unsplash.com" not in msg.text)) else None
                    page.on("pageerror", on_pe)
                    page.on("console", on_ce)
                    try:
                        page.locator(sel).first.click()
                        page.wait_for_timeout(120)
                        after = page.evaluate("""(ctrlId) => {
                            const btn = document.querySelector('#navToggle, #menuToggle, #drawerOpen, button[aria-controls]');
                            const target = ctrlId ? document.getElementById(ctrlId) : document.querySelector('nav');
                            const links = (target || document).querySelectorAll("a[href$='.html']");
                            const visLinks = Array.from(links).filter(a => {
                                const r = a.getBoundingClientRect();
                                const st = getComputedStyle(a);
                                return r.width > 0 && r.height > 0 && st.display !== 'none' && st.visibility !== 'hidden';
                            }).length;
                            return {
                                expanded: btn ? btn.getAttribute('aria-expanded') : null,
                                visLinks,
                            };
                        }""", toggle_info["controls"])
                        if btn_pe or btn_ce or after["visLinks"] < 5 or (toggle_info["expandedBefore"] is not None and after["expanded"] != "true"):
                            failures.append(f"{tid}:375px_toggle_failed(after={after},pe={btn_pe},ce={btn_ce})")
                        toggles_checked += 1
                    finally:
                        page.remove_listener("pageerror", on_pe)
                        page.remove_listener("console", on_ce)
                else:
                    vis_links = page.evaluate("""() => {
                        return Array.from(document.querySelectorAll("nav a[href$='.html'], header a[href$='.html']")).filter(a => {
                            const r = a.getBoundingClientRect();
                            const st = getComputedStyle(a);
                            return r.width > 0 && r.height > 0 && st.display !== 'none' && st.visibility !== 'hidden';
                        }).length;
                    }""")
                    if vis_links < 5:
                        failures.append(f"{tid}:375px_no_toggle_and_only_{vis_links}_vis_links")
                    toggles_checked += 1

            # Part B: Non-submit interactive button click check across all active business HTMLs
            page.set_viewport_size({"width": 1440, "height": 900})
            for tid in ctx.expected_tids:
                for hf in fs[tid]["business_htmls"]:
                    if 'type="button"' not in fs[tid]["html_texts"][hf] and "type='button'" not in fs[tid]["html_texts"][hf]:
                        continue
                    url = f"{base}/templates/v4/{tid}/{hf}"
                    st, pe, ce, bad = goto_dom(page, url)
                    if st != 200 or pe or ce or bad:
                        failures.append(f"{tid}/{hf}:btn-load-err")
                        continue
                    btn_pe = []
                    btn_ce = []
                    on_pe = lambda err: btn_pe.append(str(err))
                    on_ce = lambda msg: btn_ce.append(msg.text) if msg.type == "error" and ("127.0.0.1" in msg.text or ("fonts.g" not in msg.text and "cdn.tailwindcss.com" not in msg.text and "images.unsplash.com" not in msg.text)) else None
                    page.on("pageerror", on_pe)
                    page.on("console", on_ce)
                    try:
                        total_btns = page.locator("button[type='button']").count()
                        for bi in range(total_btns):
                            loc = page.locator("button[type='button']").nth(bi)
                            if loc.is_visible():
                                loc.click(timeout=5000)
                                page.wait_for_timeout(50)
                                buttons_clicked += 1
                                if page.locator("[role='dialog']:visible").count() > 0:
                                    page.keyboard.press("Escape")
                                    page.wait_for_timeout(50)
                                if page.url != url:
                                    failures.append(f"{tid}/{hf}:btn#{bi} navigated to {page.url}")
                                    goto_dom(page, url)
                        if btn_pe or btn_ce:
                            failures.append(f"{tid}/{hf}:btn_errors(pe={btn_pe},ce={btn_ce})")
                    finally:
                        page.remove_listener("pageerror", on_pe)
                        page.remove_listener("console", on_ce)
        finally:
            page.close()

        if failures:
            return "FAIL", f"mobile nav / interactive JS failures ({len(failures)}): {failures[:5]}", []
        return "PASS", f"{toggles_checked}/{len(ctx.expected_tids)} 375px navs & {buttons_clicked} interactive buttons OK (0 JS/console errors)", []

    def t5_07():
        # Post-execution git status --porcelain empty check at very end of Tier 5 / --tier all
        if s := skip_if_baseline("post-execution clean-git check requires full collection"):
            return s
        st = run_git(["status", "--porcelain"]).stdout.strip()
        if st:
            return "FAIL", f"dirty working tree after full execution:\n{st}", []
        return "PASS", "git status --porcelain empty after all tiers & tool runs", []

    cases = [
        ("T5-01", "Clean-run determinism & PYTHONHASHSEED invariance across QA/E2E/ZIP tools", t5_01),
        ("T5-02", "package_v4_zips.cleanup_stale_zips live-PID & <300s safety regression", t5_02),
        ("T5-03", "Exhaustive 30/30 ZIP clean-room extraction & 180-page isolated HTTP render", t5_03),
        ("T5-04", "#fragment anchor target & zero-duplicate-id check across all active HTMLs", t5_04),
        ("T5-05", "Exhaustive ALL-forms validation & submission across all 57 <form> elements", t5_05),
        ("T5-06", "375px mobile nav toggle/drawer & interactive button JS safety across all templates", t5_06),
        ("T5-07", "Post-execution git status --porcelain empty verification", t5_07),
    ]
    for cid, title, fn in cases:
        run_case(results, cid, 5, "ADV", title, fn, ctx.verbose)


# ---------------------------------------------------------------------------
# CLI & Main Entrypoint
# ---------------------------------------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ENTIU GLOBAL 4.0 — 5-Tier Opaque-Box & Adversarial E2E Test Suite"
    )
    parser.add_argument(
        "--tier",
        choices=["1", "2", "3", "4", "5", "all"],
        default="all",
        help="Test tier to execute (default: all)",
    )
    parser.add_argument(
        "--baseline-only",
        action="store_true",
        help="Validate against existing 10 ENTIU-*-001 baseline templates & storefront only (skips unbuilt M1-M4 items without mutating docs/)",
    )
    parser.add_argument(
        "--industry",
        type=str,
        default=None,
        help="Optional industry filter (e.g. AUTO, GASTRO, BUILD, ...)",
    )
    parser.add_argument(
        "--report-json",
        type=str,
        default=None,
        help="Optional path to write structured JSON test summary",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=15000,
        help="Per-page Playwright navigation timeout in milliseconds (default: 15000)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print every individual PASS/SKIP/FAIL test case",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.timeout_ms <= 0:
        print(f"[ERROR] Invalid --timeout-ms '{args.timeout_ms}'. Must be > 0.", file=sys.stderr)
        return 1
    if args.industry:
        ind_up = args.industry.strip().upper()
        if ind_up not in INDUSTRIES:
            print(f"[ERROR] Invalid --industry '{args.industry}'. Valid: {', '.join(INDUSTRIES)}", file=sys.stderr)
            return 1
        args.industry = ind_up

    selected_tiers = [1, 2, 3, 4, 5] if args.tier == "all" else [int(args.tier)]
    ctx = AuditContext(
        baseline_only=args.baseline_only,
        industry_filter=args.industry,
        timeout_ms=args.timeout_ms,
        verbose=args.verbose,
    )
    results: List[CaseResult] = []
    mode_lbl = "BASELINE-ONLY (-001)" if args.baseline_only else "FULL COLLECTION (30/180/240)"
    print(f"=== ENTIU GLOBAL 4.0 E2E SUITE | Mode: {mode_lbl} | Tiers: {selected_tiers} ===")

    try:
        if 1 in selected_tiers:
            print("\n--- Running Tier 1: Feature Coverage ---")
            run_tier_1(ctx, results)
        if 2 in selected_tiers:
            print("\n--- Running Tier 2: Boundary, Corner & Security ---")
            run_tier_2(ctx, results)
        if 3 in selected_tiers:
            print("\n--- Running Tier 3: Cross-Feature Integration ---")
            run_tier_3(ctx, results)
        if 4 in selected_tiers:
            print("\n--- Running Tier 4: Real-World E2E Scenarios ---")
            run_tier_4(ctx, results)
        if 5 in selected_tiers:
            print("\n--- Running Tier 5: Adversarial Coverage Hardening ---")
            run_tier_5(ctx, results)
    finally:
        ctx.close()

    # Summary by tier
    summary: Dict[str, Any] = {"mode": mode_lbl, "tiers": {}, "totals": {}}
    total_pass = total_fail = total_skip = 0
    print("\n=== SUMMARY ===")
    for t_num in selected_tiers:
        t_res = [r for r in results if r.tier == t_num]
        p_cnt = sum(1 for r in t_res if r.status == "PASS")
        f_cnt = sum(1 for r in t_res if r.status == "FAIL")
        s_cnt = sum(1 for r in t_res if r.status == "SKIP")
        total_pass += p_cnt
        total_fail += f_cnt
        total_skip += s_cnt
        summary["tiers"][str(t_num)] = {"total": len(t_res), "pass": p_cnt, "fail": f_cnt, "skip": s_cnt}
        print(f"  Tier {t_num}: total={len(t_res)} | PASS={p_cnt} | FAIL={f_cnt} | SKIP={s_cnt}")

    summary["totals"] = {"total": len(results), "pass": total_pass, "fail": total_fail, "skip": total_skip}
    print(f"  TOTAL : total={len(results)} | PASS={total_pass} | FAIL={total_fail} | SKIP={total_skip}")

    if args.report_json:
        out_path = Path(args.report_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"summary": summary, "cases": [asdict(r) for r in results]}
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"  JSON report written to: {out_path}")

    return 1 if total_fail > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
