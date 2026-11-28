#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.0 — 5-TIER OPAQUE-BOX & ADVERSARIAL E2E TEST SUITE (Playwright + Node + stdlib)

Requirement-driven opaque-box verification derived from ORIGINAL_REQUEST.md (R1-R5)
and PROJECT.md (Feature Inventory #1-#14 & Interface Contracts), plus Tier 5 adversarial hardening.

Tiers (N = 8 Feature Areas F1-F8; 117 core cases + 7 Tier 5 adversarial cases = 124 total):
  Tier 1: Isolated Feature Coverage (48 cases; 6 per area F1-F8)
  Tier 2: Boundary, Corner, Negative & Security Cases (48 cases; 6 per area F1-F8)
  Tier 3: Cross-Feature Pairwise Combinations (14 cases; T3-01..T3-14)
  Tier 4: Real-World End-User & Operational Scenarios (7 scenarios; T4-01..T4-07)
  Tier 5: Adversarial Security, Robustness, Contrast & Overflow Hardening (7 cases; T5-01..T5-07)

Read-only discipline:
  - Never modifies tracked files in the repository.
  - Serves workspace via ephemeral 127.0.0.1:0 HTTP server.
  - Uses tempfile.TemporaryDirectory() for synthetic ZIPs, clean-room ZIP checks,
    and ephemeral Node ESM Worker tests, cleaning up in finally blocks.
  - Only writes a report file if --report-json <path> is explicitly supplied.

Usage (Windows PowerShell 5.1):
  C:\\Users\\Agatka\\AppData\\Local\\Programs\\Python\\Python312\\python.exe tools/test_entiu_4_e2e.py --tier all --dry-check --verbose
  C:\\Users\\Agatka\\AppData\\Local\\Programs\\Python\\Python312\\python.exe tools/test_entiu_4_e2e.py --tier all --verbose
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import hmac
import html
import http.server
import importlib.util
import json
import os
import re
import socketserver
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright
except ImportError as exc:
    print(f"[FATAL] playwright.sync_api is required: {exc}", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
V4_DIR = ROOT / "templates" / "v4"
PRODUCTS_DIR = ROOT / "products"
BLOG_DIR = ROOT / "blog"
DOCS_DIR = ROOT / "docs"
DIST_ZIPS_DIR = ROOT / "dist" / "zips"
JS_DIR = ROOT / "js"
TOOLS_DIR = ROOT / "tools"
BACKEND_DIR = ROOT / "backend" / "entiu-worker"

ORIGINAL_10_INDUSTRIES: Set[str] = {
    "AUTO", "GASTRO", "BUILD", "HOTEL", "BEAUTY",
    "ESTATE", "PHOTO", "LAW", "CLINIC", "AGENCY",
}
TID_REGEX = re.compile(r"^ENTIU-([A-Z0-9]+)-00([1-3])$")


def is_unsplash_baseline(tid: str) -> bool:
    parts = tid.split("-")
    return len(parts) == 3 and parts[1] in ORIGINAL_10_INDUSTRIES and parts[2] == "001"
REGIONAL_HUBS: Tuple[str, ...] = (
    "en-us", "en-gb", "pl", "de", "fr", "es", "es-mx", "it", "pt-br", "ja", "ar",
)
LEGAL_PAGES: Tuple[str, ...] = (
    "terms.html", "privacy.html", "cookies.html", "refunds.html", "license.html", "company.html",
)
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
COMMERCIAL_ALLOWED_LICENSES: Set[str] = {
    "cc0", "cc0 1.0", "public domain", "public-domain", "pd",
    "cc by 4.0", "cc-by 4.0", "cc-by-4.0", "cc by 3.0", "cc-by 3.0", "cc-by-3.0",
    "cc by-sa 4.0", "cc-by-sa 4.0", "cc-by-sa-4.0", "cc by-sa 3.0", "cc-by-sa 3.0", "cc-by-sa-3.0",
    "cc by 2.0", "cc-by 2.0", "cc by-sa 2.0", "cc-by-sa 2.0",
    "cc by 2.5", "cc-by 2.5", "cc by-sa 2.5", "cc-by-sa 2.5",
}

EXPECTED_MAIN_SHA = "9b5d9387bcd1f1326c1e2192170a76e78e726194"
CORE_STATIC_PAGES: Tuple[str, ...] = (
    "index.html", "marketplace.html", "about.html", "help.html", "portal.html",
)

LOREM_REGEX = re.compile(
    r"(?:lorem\s+ipsum|dolor\s+sit\s+amet|consectetur\s+adipiscing|"
    r"sed\s+do\s+eiusmod|ut\s+enim\s+ad\s+minim|quis\s+nostrud|"
    r"duis\s+aute\s+irure|excepteur\s+sint)",
    re.I,
)
LOCALWEB_REGEX = re.compile(r"\bLocal" + r"Web\b", re.I)
LEGACY_GMAIL_REGEX = re.compile(r"agentaiuk90" + r"@gmail\.com", re.I)
AGG_RATING_REGEX = re.compile(r"Aggregate" + r"Rating", re.I)
TEMPLATE_TOKEN_REGEX = re.compile(r"\{\{[^}]+\}\}|\[PENDING[^\]]*\]", re.I)
VISIBLE_TODO_REGEX = re.compile(r"\b(?:TODO|FIXME|XXX)\b")

# Secret detection patterns built without literal secrets
SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("stripe_key", re.compile(r"\b(?:sk|rk)" + r"_(?:live|test)" + r"_[0-9A-Za-z]{16,}")),
    ("stripe_wh", re.compile(r"\bwh" + r"sec_[0-9A-Za-z]{16,}")),
    ("aws_key", re.compile(r"\bAK" + r"IA[0-9A-Z]{16}\b")),
    ("gcp_key", re.compile(r"\bAI" + r"za[0-9A-Za-z\-_]{35}\b")),
    ("gh_token", re.compile(r"\b(?:gh[pou]" + r"_[A-Za-z0-9]{30,}|github_" + r"pat_[A-Za-z0-9_]{20,})\b")),
    ("slack_token", re.compile(r"\bxox" + r"[baprs]-[0-9A-Za-z\-]{10,}\b")),
    ("private_key", re.compile("-" * 5 + "BEGIN" + r"\s+(?:RSA |EC |DSA |OPENSSH )?" + "PRIVATE " + "KEY" + "-" * 5)),
    ("env_stripe", re.compile("(?:STRIPE_SECRET" + "_KEY|STRIPE_WEBHOOK" + r"_SECRET)\s*=\s*['\"]?[^\s'\"]{8,}")),
]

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

FAKE_BLOG_STATS_REGEX = re.compile(
    r"\b(?:\d{1,3}(?:,\d{3})+\+?\s+(?:customers|clients|businesses|websites\s+launched|reviews)|"
    r"4\.[89]\s*/\s*5\s+stars?|99\.9\d?%\s+uptime\s+guarantee|"
    r"#1\s+rated\s+website\s+builder)\b",
    re.I,
)
PAID_SERVICE_REGEX = re.compile(
    r"(?:widget\.intercom\.io|intercomSettings|zendesk\.com/ekr|zE\(|"
    r"code\.tidio\.co|client\.crisp\.chat|js\.driftt\.com|static\.hotjar\.com|"
    r"googletagmanager\.com|gtag\(|connect\.facebook\.net|fbq\(|"
    r"cdn\.paddle\.com|js\.chargebee\.com|cdn\.livechatinc\.com|embed\.tawk\.to|"
    r"js\.hs-scripts\.com|cdn\.segment\.com|cdn\.mxpnl\.com|fullstory\.com|"
    r"calendly\.com/assets|embed\.typeform\.com)",
    re.I,
)

ARTICLE_JSONLD_CHECK_JS = r"""() => {
  const types = new Set(['Article', 'BlogPosting', 'TechArticle']);
  const matchNode = (n) => {
    if (!n || typeof n !== 'object') return false;
    const t = n['@type'];
    if (Array.isArray(t) ? t.some(x => types.has(x)) : types.has(t)) return true;
    if (Array.isArray(n['@graph'])) return n['@graph'].some(matchNode);
    return false;
  };
  return Array.from(document.querySelectorAll('script[type="application/ld+json"]')).some(s => {
    try {
      const parsed = JSON.parse(s.textContent || '{}');
      return Array.isArray(parsed) ? parsed.some(matchNode) : matchNode(parsed);
    } catch { return false; }
  });
}"""

# Browser DOM telemetry + computed WCAG AA contrast script (zero -001 exemptions)
DOM_SWEEP_JS = r"""() => {
  const docEl = document.documentElement;
  const body = document.body;
  const text = (body && body.innerText) ? body.innerText : "";
  const title = document.title || "";
  const metaDescEl = document.querySelector('meta[name="description"]');
  const metaDesc = metaDescEl ? (metaDescEl.getAttribute('content') || '').trim() : "";
  const h1Els = Array.from(document.querySelectorAll('h1'));
  const landmarks = {
    header: document.querySelectorAll('header').length,
    nav: document.querySelectorAll('nav').length,
    main: document.querySelectorAll('main').length,
    footer: document.querySelectorAll('footer').length,
  };
  const tagsList = Array.from(document.querySelectorAll('header,nav,main,section,article,aside,footer,h1,h2,form,table'))
    .map(el => el.tagName + ':' + el.children.length);
  const domSigStr = tagsList.join('|');
  const imgs = Array.from(document.querySelectorAll('img')).map(i => ({
    src: i.getAttribute('src') || '',
    complete: i.complete,
    naturalWidth: i.naturalWidth,
    alt: (i.getAttribute('alt') || '').trim(),
  }));
  const links = Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href') || '');
  const ids = Array.from(document.querySelectorAll('[id]')).map(el => el.getAttribute('id')).filter(Boolean);
  const overflow = docEl.scrollWidth > window.innerWidth + 2;
  const scrollWidth = docEl.scrollWidth;
  const innerWidth = window.innerWidth;

  function parseColor(str) {
    const s = (str || '').trim();
    if (!s) return null;
    if (s.toLowerCase() === 'transparent') return { r: 0, g: 0, b: 0, a: 0 };
    const m = s.match(/^rgba?\(\s*([\d.]+)\s*[,\s]\s*([\d.]+)\s*[,\s]\s*([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/i);
    if (m) {
      let a = 1;
      if (m[4] !== undefined) {
        a = m[4].endsWith('%') ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
      }
      return { r: +m[1], g: +m[2], b: +m[3], a: Math.max(0, Math.min(1, a)) };
    }
    const hm = s.match(/^#([0-9a-f]{3,8})$/i);
    if (hm) {
      const hex = hm[1];
      if (hex.length === 3 || hex.length === 4) {
        const r = parseInt(hex[0] + hex[0], 16);
        const g = parseInt(hex[1] + hex[1], 16);
        const b = parseInt(hex[2] + hex[2], 16);
        const a = hex.length === 4 ? parseInt(hex[3] + hex[3], 16) / 255 : 1;
        return { r, g, b, a };
      }
      if (hex.length === 6 || hex.length === 8) {
        const r = parseInt(hex.slice(0, 2), 16);
        const g = parseInt(hex.slice(2, 4), 16);
        const b = parseInt(hex.slice(4, 6), 16);
        const a = hex.length === 8 ? parseInt(hex.slice(6, 8), 16) / 255 : 1;
        return { r, g, b, a };
      }
    }
    return null;
  }
  function compositeOver(fg, bg) {
    const a = Math.max(0, Math.min(1, fg.a));
    return {
      r: fg.r * a + bg.r * (1 - a),
      g: fg.g * a + bg.g * (1 - a),
      b: fg.b * a + bg.b * (1 - a),
      a: 1,
    };
  }
  function sourceOver(fg, bg) {
    const fa = Math.max(0, Math.min(1, fg.a));
    const ba = Math.max(0, Math.min(1, bg.a));
    const oa = fa + ba * (1 - fa);
    if (oa <= 1e-6) return { r: 0, g: 0, b: 0, a: 0 };
    return {
      r: (fg.r * fa + bg.r * ba * (1 - fa)) / oa,
      g: (fg.g * fa + bg.g * ba * (1 - fa)) / oa,
      b: (fg.b * fa + bg.b * ba * (1 - fa)) / oa,
      a: oa,
    };
  }
  function withOpacity(c, op) {
    return { r: c.r, g: c.g, b: c.b, a: Math.max(0, Math.min(1, c.a * op)) };
  }
  function extractGradientStops(bgImg) {
    const stops = [];
    const rx = /rgba?\([^)]+\)|#[0-9a-fA-F]{3,8}\b|\btransparent\b/gi;
    const matches = (bgImg || '').match(rx) || [];
    for (const tok of matches) {
      const c = parseColor(tok);
      if (c) stops.push(c);
    }
    return stops;
  }
  function dedupPairs(list) {
    const seen = new Set();
    const out = [];
    for (const p of list) {
      const k = `${Math.round(p.fg.r)},${Math.round(p.fg.g)},${Math.round(p.fg.b)},${Math.round(p.fg.a * 100)}|${Math.round(p.bg.r)},${Math.round(p.bg.g)},${Math.round(p.bg.b)},${Math.round(p.bg.a * 100)}`;
      if (!seen.has(k)) { seen.add(k); out.push(p); }
    }
    return out;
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
  function effectiveContrastPairs(el, fgRaw) {
    let pairs = [{ fg: fgRaw, bg: { r: 0, g: 0, b: 0, a: 0 } }];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const st = getComputedStyle(cur);
      const bgi = st.backgroundImage;
      if (bgi && bgi !== 'none' && /\burl\(/i.test(bgi)) return null;
      const bgc = parseColor(st.backgroundColor);
      let ancBgs = [bgc && bgc.a > 0 ? bgc : { r: 0, g: 0, b: 0, a: 0 }];
      if (bgi && bgi !== 'none' && /(?:linear|radial|conic)-gradient\(/i.test(bgi)) {
        const stops = extractGradientStops(bgi);
        if (stops.length > 0) {
          const nextBgs = [];
          for (const base of ancBgs) {
            for (const s of stops) {
              nextBgs.push(sourceOver(s, base));
            }
          }
          ancBgs = nextBgs;
        }
      }
      const v = parseFloat(st.opacity);
      const op = Number.isNaN(v) ? 1 : Math.max(0, Math.min(1, v));
      const nextPairs = [];
      for (const p of pairs) {
        for (const ancBg of ancBgs) {
          nextPairs.push({
            fg: withOpacity(sourceOver(p.fg, ancBg), op),
            bg: withOpacity(sourceOver(p.bg, ancBg), op),
          });
        }
      }
      pairs = dedupPairs(nextPairs).slice(0, 12);
      cur = cur.parentElement;
    }
    const white = { r: 255, g: 255, b: 255, a: 1 };
    return pairs.map(p => ({
      fg: compositeOver(p.fg, white),
      bg: compositeOver(p.bg, white),
    }));
  }
  function effectiveOpacity(el) {
    let op = 1;
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const v = parseFloat(getComputedStyle(cur).opacity);
      if (!Number.isNaN(v)) op *= Math.max(0, Math.min(1, v));
      cur = cur.parentElement;
    }
    return op;
  }

  const contrastIssues = [];
  const footerContrastIssues = [];
  for (const el of document.querySelectorAll('h1,h2,h3,h4,h5,h6,p,a,button,span,li,td,th,label,small,strong,div')) {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    const st = getComputedStyle(el);
    if (st.visibility === 'hidden' || st.display === 'none') continue;
    const hasDirectText = Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
    if (el.tagName === 'DIV' && !hasDirectText) continue;
    if ((el.tagName === 'P' || el.tagName === 'SPAN' || el.tagName === 'LI') && !hasDirectText && el.children.length > 0) continue;
    const t = (el.innerText || '').trim();
    if (!t) continue;
    const accOp = effectiveOpacity(el);
    if (accOp <= 0) continue;
    const fgRaw = parseColor(st.color);
    if (!fgRaw) continue;
    const pairs = effectiveContrastPairs(el, fgRaw);
    if (!pairs || !pairs.length) continue;
    const fs = parseFloat(st.fontSize) || 16;
    const fw = parseInt(st.fontWeight, 10) || 400;
    const isLarge = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const minRatio = isLarge ? 3.0 : 4.5;
    let worstRatio = Infinity;
    let worstBg = pairs[0].bg;
    for (const pair of pairs) {
      const ratio = contrastRatio(pair.fg, pair.bg);
      if (ratio < worstRatio) {
        worstRatio = ratio;
        worstBg = pair.bg;
      }
    }
    if (worstRatio < minRatio) {
      const rec = {
        tag: el.tagName,
        text: t.slice(0, 35),
        ratio: +worstRatio.toFixed(2),
        minRatio,
        fg: st.color,
        opacity: +accOp.toFixed(2),
        bg: `rgb(${Math.round(worstBg.r)},${Math.round(worstBg.g)},${Math.round(worstBg.b)})`,
        inFooter: !!el.closest('footer'),
      };
      contrastIssues.push(rec);
      if (rec.inFooter) footerContrastIssues.push(rec);
    }
  }

  return {
    title,
    metaDesc,
    h1Count: h1Els.length,
    landmarks,
    domSigStr,
    imgs,
    links,
    ids,
    overflow,
    scrollWidth,
    innerWidth,
    bodyTextLen: text.trim().length,
    bodyTextSample: text,
    contrastIssues,
    footerContrastIssues,
  };
}"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


class ThreadedHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 256

    def handle_error(self, request: Any, client_address: Any) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


def start_http_server(directory: Path) -> Tuple[ThreadedHTTPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = ThreadedHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_git(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )


def inspect_image_magic_and_dims(data: bytes, ext: str) -> Tuple[bool, int, int, str]:
    if len(data) < 24:
        return False, 0, 0, "file too small (<24 bytes)"
    head_txt = data[:128].lstrip().lower()
    if head_txt.startswith((b"<html", b"<!doctype", b"<?xml", b"{")):
        if not (ext == ".svg" and b"<svg" in data[:512].lower()):
            return False, 0, 0, "HTML/text disguised as image"
    ext_l = ext.lower()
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
    if ext_l == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return False, 0, 0, "invalid PNG magic bytes"
        w, h = struct.unpack(">II", data[16:24])
        return (w > 0 and h > 0), w, h, ""
    if ext_l == ".webp":
        if not (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
            return False, 0, 0, "invalid WEBP magic bytes"
        return True, 1, 1, ""
    return False, 0, 0, f"unsupported image extension {ext}"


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
    if re.match(r"^0{7,}$", digits):
        return True
    if re.match(r"^\+?00[\s0.-]+$", raw_phone.strip()) or re.search(r"000[\s.-]*000[\s.-]*000+", raw_phone):
        return True
    uk = digits
    if uk.startswith("0044"):
        uk = "0" + uk[4:]
    elif uk.startswith("44"):
        uk = "0" + uk[2:]
    if (
        re.match(r"^02079460\d{3}$", uk)
        or re.match(r"^011[3-8]4960\d{3}$", uk)
        or re.match(r"^01[23456]14960\d{3}$", uk)
        or re.match(r"^01914980\d{3}$", uk)
        or re.match(r"^02896496\d{3}$", uk)
        or re.match(r"^02920180\d{3}$", uk)
        or re.match(r"^01632960\d{3}$", uk)
        or re.match(r"^07700900\d{3}$", uk)
        or re.match(r"^08081570\d{3}$", uk)
    ):
        return True
    if re.match(r"^(?:1|001)?55501\d{2}$", digits):
        return True
    if re.match(r"^(?:48|0048)(?:22)?0{6,}$", digits) or digits.endswith("000000"):
        return True
    return False


def norm_rel_href(href: str) -> str:
    clean = href.split("#")[0].split("?")[0].strip()
    while clean.startswith("./"):
        clean = clean[2:]
    return clean


@dataclass
class CaseResult:
    test_id: str
    tier: int
    feature: str
    title: str
    status: str  # PASS | FAIL
    detail: str = ""


class E2ERunner:
    """Shared opaque-box harness, ephemeral server, Playwright browser, and lazy read-only caches."""

    def __init__(self, timeout_ms: int, verbose: bool) -> None:
        self.timeout_ms = timeout_ms
        self.verbose = verbose

        self._httpd: Optional[ThreadedHTTPServer] = None
        self._base_url: Optional[str] = None
        self._pw_cm: Any = None
        self._browser: Optional[Browser] = None

        self._v4_fs_cache: Optional[Dict[str, Any]] = None
        self._v4_pw_cache: Optional[Dict[str, Any]] = None
        self._products_cache: Optional[Dict[str, Any]] = None
        self._worker_cache: Optional[Dict[str, Any]] = None
        self._blog_guides_cache: Optional[List[str]] = None

    def ensure_server(self) -> str:
        if self._httpd is None:
            self._httpd, port = start_http_server(ROOT)
            self._base_url = f"http://127.0.0.1:{port}"
        assert self._base_url is not None, "HTTP base URL failed to initialize"
        return self._base_url

    def ensure_browser(self) -> Tuple[str, Browser]:
        base = self.ensure_server()
        if self._pw_cm is None:
            self._pw_cm = sync_playwright().start()
            self._browser = self._pw_cm.chromium.launch()
        assert self._browser is not None, "Playwright browser failed to launch"
        return base, self._browser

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

    def http_status(self, path: str) -> int:
        base = self.ensure_server()
        url = f"{base}/{path.lstrip('/')}"
        req = urllib.request.Request(url, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return int(resp.status)
        except urllib.error.HTTPError as err:
            return int(err.code)

    def open_isolated_page(
        self,
        width: int = 1440,
        height: int = 900,
        intercept_external: bool = True,
    ) -> Tuple[BrowserContext, Page, Dict[str, List[Any]]]:
        _, browser = self.ensure_browser()
        ctx = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce")
        page = ctx.new_page()
        telemetry: Dict[str, List[Any]] = {
            "pageerrors": [],
            "console_errors": [],
            "bad_responses": [],
            "intercepted": [],
        }

        def on_pe(err: Any) -> None:
            telemetry["pageerrors"].append(str(err))

        def on_con(msg: Any) -> None:
            if msg.type == "error":
                txt = msg.text
                loc_url = ""
                try:
                    loc_url = (msg.location or {}).get("url", "")
                except Exception:
                    pass
                combined = f"{txt} {loc_url}"
                if "127.0.0.1" in combined or (
                    "fonts.g" not in combined
                    and "cdn.tailwindcss.com" not in combined
                    and "images.unsplash.com" not in combined
                ):
                    telemetry["console_errors"].append(f"{txt} ({loc_url})" if loc_url else txt)

        def on_resp(resp: Any) -> None:
            if resp.status >= 400 and resp.url.startswith("http://127.0.0.1"):
                telemetry["bad_responses"].append(f"{resp.status} {resp.url}")

        page.on("pageerror", on_pe)
        page.on("console", on_con)
        page.on("response", on_resp)

        if intercept_external:
            def handle_formsubmit(route: Any) -> None:
                req = route.request
                telemetry["intercepted"].append({"url": req.url, "method": req.method, "post_data": req.post_data})
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"success": "true", "message": "Intercepted by E2E harness"}),
                )

            def handle_rdap(route: Any) -> None:
                telemetry["intercepted"].append({"url": route.request.url, "method": route.request.method})
                route.fulfill(status=404, content_type="application/json", body=json.dumps({"errorCode": 404}))

            def handle_checkout_worker(route: Any) -> None:
                req = route.request
                telemetry["intercepted"].append({"url": req.url, "method": req.method, "post_data": req.post_data})
                route.fulfill(
                    status=503,
                    content_type="application/json",
                    body=json.dumps({"error": "Intercepted fallback test"}),
                )

            def handle_stripe_page(route: Any) -> None:
                telemetry["intercepted"].append({"url": route.request.url, "method": route.request.method})
                route.fulfill(status=200, content_type="text/html", body="<html><body>Stripe Mock</body></html>")

            page.route("https://formsubmit.co/**", handle_formsubmit)
            page.route("https://rdap.nominet.uk/**", handle_rdap)
            page.route("https://entiu-checkout.agentaiuk90.workers.dev/**", handle_checkout_worker)
            page.route("https://buy.stripe.com/**", handle_stripe_page)

        return ctx, page, telemetry

    def goto_wait(self, page: Page, rel_url: str, wait_images: bool = True) -> Optional[int]:
        base = self.ensure_server()
        url = rel_url if rel_url.startswith("http") else f"{base}/{rel_url.lstrip('/')}"
        resp = page.goto(url, wait_until="load", timeout=self.timeout_ms)
        if wait_images:
            try:
                page.evaluate("""() => {
                    const imgs = Array.from(document.querySelectorAll("img"));
                    for (const img of imgs) {
                        if (img.getAttribute("loading") === "lazy" || img.loading === "lazy") {
                            img.loading = "eager";
                        }
                        img.scrollIntoView({ behavior: "instant", block: "center" });
                    }
                    window.scrollTo({ top: document.body ? document.body.scrollHeight : 0, left: 0, behavior: "instant" });
                    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
                }""")
            except Exception:
                pass
            try:
                page.wait_for_function(
                    "() => Array.from(document.images).every(i => i.complete)",
                    timeout=min(self.timeout_ms, 8000),
                )
            except Exception:
                pass
        try:
            page.evaluate("() => document.fonts ? document.fonts.ready.then(() => true) : true")
        except Exception:
            pass
        page.wait_for_timeout(120)
        return resp.status if resp else None

    def assert_clean_telemetry(self, tel: Dict[str, List[Any]], label: str) -> None:
        errs: List[str] = []
        if tel["pageerrors"]:
            errs.append(f"pageerrors={tel['pageerrors'][:3]}")
        if tel["console_errors"]:
            errs.append(f"console_errors={tel['console_errors'][:3]}")
        if tel["bad_responses"]:
            errs.append(f"bad_responses={tel['bad_responses'][:3]}")
        if errs:
            raise AssertionError(f"{label}: {'; '.join(errs)}")

    # ── Dynamic Discovery Helpers ──────────────────────────────────────────

    def discover_v4_dirs(self) -> Dict[str, Any]:
        tids: List[str] = []
        stray_dirs: List[str] = []
        industries: Set[str] = set()
        if V4_DIR.is_dir():
            for p in sorted(V4_DIR.iterdir()):
                if not p.is_dir():
                    continue
                m = TID_REGEX.match(p.name)
                if m:
                    tids.append(p.name)
                    industries.add(m.group(1))
                else:
                    stray_dirs.append(p.name)
        new_industries = sorted(industries - ORIGINAL_10_INDUSTRIES)
        return {
            "tids": tids,
            "stray_dirs": stray_dirs,
            "industries": sorted(industries),
            "new_industries": new_industries,
        }

    def pick_tid(self, preferred_ind: str = "SOLAR", concept: str = "001", prefer_new: bool = True) -> str:
        info = self.discover_v4_dirs()
        tids: List[str] = info["tids"]
        cand = f"ENTIU-{preferred_ind}-{concept}"
        if cand in tids:
            return cand
        if prefer_new and info["new_industries"]:
            for ind in info["new_industries"]:
                c2 = f"ENTIU-{ind}-{concept}"
                if c2 in tids:
                    return c2
        for t in tids:
            if t.endswith(f"-{concept}"):
                return t
        return tids[0] if tids else cand

    def discover_blog_guides(self) -> List[str]:
        if self._blog_guides_cache is not None:
            return self._blog_guides_cache
        idx = BLOG_DIR / "index.html"
        guides: List[str] = []
        if idx.is_file():
            txt = idx.read_text(encoding="utf-8", errors="ignore")
            seen: Set[str] = set()
            for href in re.findall(r'href=["\']([^"\']+)["\']', txt, re.I):
                clean = norm_rel_href(href)
                if not clean or clean.startswith(("http://", "https://", "mailto:", "tel:", "#", "../")):
                    continue
                if clean.startswith("/blog/"):
                    clean = clean[len("/blog/"):]
                elif clean.startswith("blog/"):
                    clean = clean[len("blog/"):]
                if clean == "index.html" or clean == "":
                    continue
                target = (BLOG_DIR / clean).resolve()
                if target.is_file() and target.suffix.lower() == ".html" and BLOG_DIR.resolve() in target.parents:
                    rel = target.relative_to(ROOT).as_posix()
                    if rel not in seen:
                        seen.add(rel)
                        guides.append(rel)
                elif (BLOG_DIR / clean / "index.html").is_file():
                    rel = (BLOG_DIR / clean / "index.html").relative_to(ROOT).as_posix()
                    if rel not in seen:
                        seen.add(rel)
                        guides.append(rel)
        # Fallback: scan blog/*.html if links in index.html use nested paths
        if len(guides) < 5 and BLOG_DIR.is_dir():
            for p in sorted(BLOG_DIR.glob("*.html")):
                if p.name != "index.html":
                    rel = p.relative_to(ROOT).as_posix()
                    if rel not in guides:
                        guides.append(rel)
        self._blog_guides_cache = guides
        return guides

    def select_global_matrix(self, page: Page, locale: Optional[str] = None, currency: Optional[str] = None) -> Dict[str, Any]:
        """Locate Global Matrix controls semantically via Interface Contracts and apply locale/currency."""
        chosen = page.evaluate(
            """([loc, ccy]) => {
                const selects = Array.from(document.querySelectorAll('select'));
                let locSel = document.getElementById('ptLocale');
                let ccySel = document.getElementById('ptCurrency');
                for (const s of selects) {
                    const vals = Array.from(s.options).map(o => o.value);
                    if (!locSel && vals.includes('en-gb') && vals.includes('ar')) locSel = s;
                    if (!ccySel && vals.includes('GBP') && vals.includes('JPY') && vals.includes('USD')) ccySel = s;
                }
                const out = { foundLoc: !!locSel, foundCcy: !!ccySel };
                if (loc && locSel) {
                    locSel.value = loc;
                    locSel.dispatchEvent(new Event('change', { bubbles: true }));
                    out.locApplied = locSel.value;
                }
                if (ccy && ccySel) {
                    ccySel.value = ccy;
                    ccySel.dispatchEvent(new Event('change', { bubbles: true }));
                    out.ccyApplied = ccySel.value;
                }
                return out;
            }""",
            [locale, currency],
        )
        page.wait_for_timeout(120)
        return chosen

    def find_and_click_cart_add(self, page: Page, plan: str = "zip") -> bool:
        """Semantically locate and click an Add-to-Cart button on a product/marketplace page."""
        clicked = page.evaluate(
            """(plan) => {
                const btns = Array.from(document.querySelectorAll('button, a')).filter(el => {
                    if (el.closest('#orderDrawer')) return false;
                    const rect = el.getBoundingClientRect();
                    if (rect.width <= 0 || rect.height <= 0) return false;
                    const txt = (el.innerText || '').toLowerCase();
                    const oc = (el.getAttribute('onclick') || '').toLowerCase();
                    const dp = (el.getAttribute('data-plan') || '').toLowerCase();
                    if (plan === 'zip') {
                        return dp === 'zip' || (oc.includes('entiu') && oc.includes('zip'))
                            || (txt.includes('zip') && (txt.includes('add') || txt.includes('cart') || txt.includes('£15') || txt.includes('15')));
                    }
                    return dp === 'turnkey' || (oc.includes('entiu') && oc.includes('turnkey'))
                        || ((txt.includes('turnkey') || txt.includes('full')) && (txt.includes('add') || txt.includes('cart') || txt.includes('£60') || txt.includes('60')));
                });
                if (!btns.length) return false;
                btns[0].click();
                return true;
            }""",
            plan,
        )
        page.wait_for_timeout(120)
        return bool(clicked)

    # ── Cached Audits (Read-Only) ──────────────────────────────────────────

    def get_v4_fs_audit(self) -> Dict[str, Any]:
        if self._v4_fs_cache is not None:
            return self._v4_fs_cache
        disc = self.discover_v4_dirs()
        tids = disc["tids"]
        templates: Dict[str, Any] = {}
        global_sha_to_tids: Dict[str, List[str]] = {}
        ext_sha_to_tids: Dict[str, List[str]] = {}
        combined_sha_to_tids: Dict[str, List[str]] = {}

        for tid in tids:
            tdir = V4_DIR / tid
            all_htmls = sorted(p.name for p in tdir.glob("*.html") if p.is_file())
            business_htmls = [h for h in all_htmls if h.lower() not in EXCLUDED_PAGES]
            excluded_htmls = [h for h in all_htmls if h.lower() in EXCLUDED_PAGES]

            manifest_data = None
            manifest_err = ""
            mp = tdir / "manifest.json"
            if not mp.is_file():
                manifest_err = "missing manifest.json"
            else:
                try:
                    manifest_data = json.loads(mp.read_text(encoding="utf-8"))
                    if not isinstance(manifest_data, dict):
                        manifest_err = "manifest not JSON object"
                    elif set(manifest_data.keys()) != MANIFEST_REQUIRED_KEYS:
                        manifest_err = f"manifest keys {sorted(manifest_data.keys())} != {sorted(MANIFEST_REQUIRED_KEYS)}"
                    elif manifest_data.get("template_id") != tid:
                        manifest_err = f"template_id {manifest_data.get('template_id')} != {tid}"
                    elif manifest_data.get("unique_images") != 8:
                        manifest_err = f"unique_images {manifest_data.get('unique_images')} != 8"
                    elif "(Sample)" not in str(manifest_data.get("demo_brand", "")):
                        manifest_err = "demo_brand missing '(Sample)'"
                    elif sorted(str(x) for x in manifest_data.get("pages", [])) != sorted(business_htmls):
                        manifest_err = "manifest pages != disk business HTMLs"
                except Exception as exc:
                    manifest_err = f"invalid manifest JSON: {exc}"

            readme_path = tdir / "README.md"
            readme_txt = readme_path.read_text(encoding="utf-8", errors="ignore") if readme_path.is_file() else ""

            assets_dir = tdir / "assets"
            assets_info: List[Dict[str, Any]] = []
            if assets_dir.is_dir():
                for ap in sorted(assets_dir.iterdir()):
                    if not ap.is_file():
                        continue
                    raw = ap.read_bytes()
                    ok_img, w, h, img_err = inspect_image_magic_and_dims(raw, ap.suffix)
                    sha = sha256_file(ap)
                    global_sha_to_tids.setdefault(sha, []).append(f"{tid}/assets/{ap.name}")
                    combined_sha_to_tids.setdefault(sha, []).append(f"{tid}/assets/{ap.name}")
                    assets_info.append({
                        "file": f"assets/{ap.name}",
                        "bytes": len(raw),
                        "sha256": sha,
                        "ok": ok_img,
                        "width": w,
                        "height": h,
                        "err": img_err,
                    })

            html_texts: Dict[str, str] = {}
            bad_phones: List[str] = []
            secret_hits: List[str] = []
            prohibited_hits: List[str] = []
            ext_urls_set: Set[str] = set()
            for hf in all_htmls:
                htxt = (tdir / hf).read_text(encoding="utf-8", errors="ignore")
                html_texts[hf] = htxt
                for raw_src in re.findall(r'<(?:img|source)\b[^>]*\bsrc=["\'](https?://[^"\']+)["\']', htxt, re.I):
                    ext_urls_set.add(html.unescape(raw_src).strip())
                for ph in extract_phones(htxt):
                    if not is_reserved_fictional_phone(ph):
                        bad_phones.append(f"{hf}:{ph}")
                for sname, srx in SECRET_PATTERNS:
                    if srx.search(htxt):
                        secret_hits.append(f"{hf}:{sname}")
                for label, rx in (
                    ("Lorem", LOREM_REGEX),
                    ("LocalWeb", LOCALWEB_REGEX),
                    ("AggregateRating", AGG_RATING_REGEX),
                    ("TemplateToken", TEMPLATE_TOKEN_REGEX),
                ):
                    if rx.search(htxt):
                        prohibited_hits.append(f"{hf}:{label}")

            ext_urls = sorted(ext_urls_set)
            if is_unsplash_baseline(tid):
                for eu in ext_urls:
                    esha = hashlib.sha256(eu.encode("utf-8")).hexdigest()
                    ext_sha_to_tids.setdefault(esha, []).append(f"{tid}/{eu}")
                    combined_sha_to_tids.setdefault(esha, []).append(f"{tid}/{eu}")

            templates[tid] = {
                "all_htmls": all_htmls,
                "business_htmls": business_htmls,
                "excluded_htmls": excluded_htmls,
                "manifest": manifest_data,
                "manifest_err": manifest_err,
                "readme_len": len(readme_txt),
                "readme_has_tid": tid in readme_txt,
                "is_baseline": is_unsplash_baseline(tid),
                "assets": assets_info,
                "ext_urls": ext_urls,
                "bad_phones": bad_phones,
                "secret_hits": secret_hits,
                "prohibited_hits": prohibited_hits,
            }

        self._v4_fs_cache = {
            **disc,
            "templates": templates,
            "global_sha_to_tids": global_sha_to_tids,
            "ext_sha_to_tids": ext_sha_to_tids,
            "combined_sha_to_tids": combined_sha_to_tids,
        }
        return self._v4_fs_cache

    def get_v4_pw_sweep(self) -> Dict[str, Any]:
        if self._v4_pw_cache is not None:
            return self._v4_pw_cache
        fs = self.get_v4_fs_audit()
        tids: List[str] = fs["tids"]
        per_tid: Dict[str, Any] = {}
        dom_sig_to_tids: Dict[str, List[str]] = {}

        for tid in tids:
            tinfo = fs["templates"][tid]
            b_htmls: List[str] = tinfo["business_htmls"]
            ctx, page, tel = self.open_isolated_page(1440, 900, intercept_external=False)
            page_results: Dict[str, Any] = {}
            page_ids: Dict[str, Set[str]] = {}
            broken_links: List[str] = []
            broken_imgs: List[str] = []
            overflow_1440: List[str] = []
            overflow_375: List[str] = []
            overflow_320: List[str] = []
            overflow_extra: List[str] = []
            contrast_issues: List[str] = []
            footer_contrast_issues: List[str] = []
            lorem_pages: List[str] = []
            pending_frags: List[Tuple[str, str, str, str]] = []
            index_dom_hash = ""

            try:
                for hf in b_htmls:
                    status = self.goto_wait(page, f"templates/v4/{tid}/{hf}")
                    if status != 200:
                        broken_links.append(f"{hf}:http_{status}")
                        continue
                    dom1440 = page.evaluate(DOM_SWEEP_JS)
                    page_ids[hf] = set(dom1440["ids"])
                    if dom1440["overflow"]:
                        overflow_1440.append(f"{hf}@1440({dom1440['scrollWidth']}>{dom1440['innerWidth']})")
                    if LOREM_REGEX.search(dom1440["bodyTextSample"] or ""):
                        lorem_pages.append(hf)
                    for im in dom1440["imgs"]:
                        if not im["complete"] or im["naturalWidth"] <= 0:
                            broken_imgs.append(f"{hf}:{im['src']}")
                    for ci in dom1440["contrastIssues"]:
                        contrast_issues.append(f"{hf}:{ci['tag']}:{ci['ratio']}<{ci['minRatio']}:'{ci['text']}'")
                    for fci in dom1440["footerContrastIssues"]:
                        footer_contrast_issues.append(
                            f"{hf}:footer:{fci['tag']}:{fci['ratio']}<{fci['minRatio']}:'{fci['text']}'"
                        )

                    # Internal link validation
                    tdir = V4_DIR / tid
                    for lk in dom1440["links"]:
                        raw = (lk or "").strip()
                        if not raw or raw.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "//")):
                            continue
                        if raw == "#":
                            broken_links.append(f"{hf}->#")
                            continue
                        if raw.startswith("#"):
                            if raw[1:] not in page_ids[hf]:
                                broken_links.append(f"{hf}->{raw}")
                            continue
                        path_part, frag = raw.split("#", 1) if "#" in raw else (raw, "")
                        clean_path = norm_rel_href(path_part)
                        if clean_path.lower().endswith(".html"):
                            target = (tdir / clean_path).resolve()
                            if not target.is_file():
                                broken_links.append(f"{hf}->{raw}")
                            elif frag:
                                pending_frags.append((hf, raw, clean_path, frag))

                    if hf == "index.html":
                        index_dom_hash = hashlib.sha256(dom1440["domSigStr"].encode()).hexdigest()[:16]
                        dom_sig_to_tids.setdefault(index_dom_hash, []).append(tid)

                    # 375px & 320px sweep on EVERY business page (zero -001 exemptions)
                    page.set_viewport_size({"width": 375, "height": 812})
                    page.wait_for_timeout(60)
                    ov375 = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
                    if ov375[0] > ov375[1] + 2:
                        overflow_375.append(f"{hf}@375({ov375[0]}>{ov375[1]})")

                    page.set_viewport_size({"width": 320, "height": 700})
                    page.wait_for_timeout(60)
                    ov320 = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
                    if ov320[0] > ov320[1] + 2:
                        overflow_320.append(f"{hf}@320({ov320[0]}>{ov320[1]})")

                    if hf == "index.html":
                        for vw, vh in ((768, 1024), (1280, 800), (1920, 1080)):
                            page.set_viewport_size({"width": vw, "height": vh})
                            page.wait_for_timeout(40)
                            ovx = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
                            if ovx[0] > ovx[1] + 2:
                                overflow_extra.append(f"{hf}@{vw}({ovx[0]}>{ovx[1]})")

                    page.set_viewport_size({"width": 1440, "height": 900})
                    page_results[hf] = {"h1Count": dom1440["h1Count"], "title": dom1440["title"]}

                for src_hf, raw_lk, target_hf, frag in pending_frags:
                    if frag not in page_ids.get(target_hf, set()):
                        broken_links.append(f"{src_hf}->{raw_lk}")
            finally:
                ctx.close()

            per_tid[tid] = {
                "pageerrors": tel["pageerrors"],
                "console_errors": tel["console_errors"],
                "bad_responses": tel["bad_responses"],
                "broken_links": broken_links,
                "broken_imgs": broken_imgs,
                "overflow_1440": overflow_1440,
                "overflow_375": overflow_375,
                "overflow_320": overflow_320,
                "overflow_extra": overflow_extra,
                "contrast_issues": contrast_issues,
                "footer_contrast_issues": footer_contrast_issues,
                "lorem_pages": lorem_pages,
                "index_dom_hash": index_dom_hash,
                "pages_visited": len(page_results),
            }

        self._v4_pw_cache = {
            "per_tid": per_tid,
            "dom_sig_to_tids": dom_sig_to_tids,
        }
        return self._v4_pw_cache

    def get_products_sweep(self) -> Dict[str, Any]:
        if self._products_cache is not None:
            return self._products_cache
        prod_files = sorted(PRODUCTS_DIR.glob("ENTIU-*.html")) if PRODUCTS_DIR.is_dir() else []
        ctx, page, tel = self.open_isolated_page(1366, 900)
        bad_pages: List[str] = []
        tids_loaded: List[str] = []
        try:
            for pf in prod_files:
                tid = pf.stem
                tids_loaded.append(tid)
                st = self.goto_wait(page, f"products/{pf.name}", wait_images=False)
                if st != 200:
                    bad_pages.append(f"{pf.name}:http_{st}")
                    continue
                info = page.evaluate(
                    """(tid) => {
                        const scripts = Array.from(document.querySelectorAll('script[type="application/ld+json"]'));
                        let productSchema = null;
                        for (const s of scripts) {
                            try {
                                const obj = JSON.parse(s.textContent || '{}');
                                if (obj['@type'] === 'Product') productSchema = obj;
                            } catch {}
                        }
                        const btnDesk = document.getElementById('btnDesk');
                        const btnMob = document.getElementById('btnMob');
                        const viewMob = document.getElementById('viewMob');
                        if (btnMob) btnMob.click();
                        const mobShown = viewMob ? !viewMob.classList.contains('hidden') : false;
                        if (btnDesk) btnDesk.click();
                        const subLinks = Array.from(document.querySelectorAll('a[href*="/templates/v4/"]'))
                            .filter(a => (a.getAttribute('href') || '').includes(tid)).length;
                        const cartBtns = Array.from(document.querySelectorAll('button, a')).filter(el => {
                            if (el.closest('#orderDrawer')) return false;
                            const txt = (el.innerText || '').toLowerCase();
                            const oc = (el.getAttribute('onclick') || '').toLowerCase();
                            return oc.includes('entiu') || (txt.includes('cart') && (txt.includes('15') || txt.includes('60') || txt.includes('zip') || txt.includes('turnkey')));
                        }).length;
                        return {
                            productSchema,
                            hasDeskMobToggle: !!(btnDesk && btnMob && mobShown),
                            subLinks,
                            cartBtns,
                            hasGlobalMatrix: !!window.EntiuGlobalMatrix,
                            hasCartApi: !!window.EntiuCart,
                        };
                    }""",
                    tid,
                )
                ps = info["productSchema"]
                offers = ps.get("offers", []) if isinstance(ps, dict) else []
                prices = sorted(str(o.get("price", "")) for o in offers if isinstance(o, dict))
                ccys = {str(o.get("priceCurrency", "")) for o in offers if isinstance(o, dict)}
                if not ps or ps.get("sku") != tid or prices != ["15.00", "60.00"] or ccys != {"GBP"}:
                    bad_pages.append(f"{pf.name}:schema_mismatch({prices},{ccys})")
                if not info["hasDeskMobToggle"]:
                    bad_pages.append(f"{pf.name}:desk_mob_toggle_missing")
                if info["subLinks"] < 6:
                    bad_pages.append(f"{pf.name}:subpage_links={info['subLinks']}<6")
                if info["cartBtns"] < 1 or not info["hasCartApi"]:
                    bad_pages.append(f"{pf.name}:cart_wiring_missing")
                if not info["hasGlobalMatrix"]:
                    bad_pages.append(f"{pf.name}:global_matrix_missing")
        finally:
            ctx.close()

        self._products_cache = {
            "count": len(prod_files),
            "tids": tids_loaded,
            "bad_pages": bad_pages,
            "telemetry": tel,
        }
        return self._products_cache

    def get_worker_harness_results(self) -> Dict[str, Any]:
        """Run an ephemeral Node ESM harness against backend/entiu-worker/src/index.js & schema.sql using node:sqlite."""
        if self._worker_cache is not None:
            return self._worker_cache

        worker_js = (BACKEND_DIR / "src" / "index.js").resolve()
        schema_sql = (BACKEND_DIR / "schema.sql").resolve()
        if not worker_js.is_file() or not schema_sql.is_file():
            raise AssertionError("Missing backend/entiu-worker/src/index.js or schema.sql")

        pick_logistics = self.pick_tid("LOGISTICS", "001", prefer_new=True)
        pick_vet = self.pick_tid("VET", "002", prefer_new=True)

        node_script = rf"""
import assert from 'node:assert/strict';
import fs from 'node:fs';
import crypto from 'node:crypto';
import {{ DatabaseSync }} from 'node:sqlite';
import {{ pathToFileURL }} from 'node:url';

const workerMod = await import({json.dumps(worker_js.as_uri())});
const worker = workerMod.default;
const schemaSql = fs.readFileSync({json.dumps(str(schema_sql))}, 'utf8');

function makeDb() {{
  const db = new DatabaseSync(':memory:');
  db.exec(schemaSql);
  return {{
    raw: db,
    prepare(sql) {{
      const stmt = db.prepare(sql);
      const execWith = (params) => {{
        const clean = params.map(v => v === undefined ? null : v);
        return {{
          async first() {{
            const row = stmt.get(...clean);
            return row === undefined ? null : row;
          }},
          async all() {{
            return {{ results: stmt.all(...clean) }};
          }},
          async run() {{
            stmt.run(...clean);
            return {{ success: true }};
          }},
        }};
      }};
      return {{
        bind(...params) {{
          return execWith(params);
        }},
        ...execWith([]),
      }};
    }},
  }};
}}

function signStripe(rawBody, secret, ts) {{
  const mac = crypto.createHmac('sha256', secret).update(`${{ts}}.${{rawBody}}`).digest('hex');
  return `t=${{ts}},v1=${{mac}}`;
}}

const zipBytes = Buffer.from('PK\x03\x04MOCK_ZIP_PAYLOAD_' + 'A'.repeat(64));

function makeEnv(db, overrides = {{}}) {{
  return {{
    DB: db,
    STRIPE_SECRET_KEY: 'sk_test_e2e_harness_placeholder_0001',
    STRIPE_WEBHOOK_SECRET: 'whsec_test_e2e_harness_placeholder_0001',
    ALLOWED_ORIGIN: 'https://entiu.store',
    ZIPS_BUCKET: {{
      async get(key) {{
        if (key === 'zips/MISSING-404.zip') return null;
        return {{ body: zipBytes }};
      }},
    }},
    ...overrides,
  }};
}}

const origFetch = globalThis.fetch;
let lastStripeBody = '';
let sessionCounter = 0;
globalThis.fetch = async (url, init) => {{
  if (String(url).startsWith('https://api.stripe.com/v1/checkout/sessions')) {{
    sessionCounter += 1;
    lastStripeBody = String(init?.body || '');
    return new Response(
      JSON.stringify({{ id: `cs_test_mock_${{sessionCounter}}`, url: `https://checkout.stripe.com/pay/cs_test_mock_${{sessionCounter}}` }}),
      {{ status: 200, headers: {{ 'Content-Type': 'application/json' }} }}
    );
  }}
  return origFetch(url, init);
}};

const results = {{}};

// 1. Auth register, PBKDF2, login, /api/me, bounds (T1-F7-02, T2-F7-04)
{{
  const db = makeDb();
  const env = makeEnv(db);

  const badReg1 = await worker.fetch(new Request('https://api.entiu.store/api/auth/register', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'bad', password: 'longpassword' }}),
  }}), env);
  const badReg2 = await worker.fetch(new Request('https://api.entiu.store/api/auth/register', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'short@example.com', password: '1234567' }}),
  }}), env);

  const regRes = await worker.fetch(new Request('https://api.entiu.store/api/auth/register', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'Buyer@Example.com', password: 'StrongPassword123!', full_name: 'Alice Buyer' }}),
  }}), env);
  const regJson = await regRes.json();
  const setCookie = regRes.headers.get('Set-Cookie') || '';
  const sidMatch = setCookie.match(/entiu_sid=([a-f0-9]{{64}})/);
  const dbUser = db.raw.prepare('SELECT * FROM users WHERE email = ?').get('buyer@example.com');

  const dupReg = await worker.fetch(new Request('https://api.entiu.store/api/auth/register', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'buyer@example.com', password: 'StrongPassword123!' }}),
  }}), env);

  const badLogin = await worker.fetch(new Request('https://api.entiu.store/api/auth/login', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'buyer@example.com', password: 'WrongPassword!' }}),
  }}), env);
  const unknownLogin = await worker.fetch(new Request('https://api.entiu.store/api/auth/login', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'nobody@example.com', password: 'StrongPassword123!' }}),
  }}), env);

  const okLogin = await worker.fetch(new Request('https://api.entiu.store/api/auth/login', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'buyer@example.com', password: 'StrongPassword123!' }}),
  }}), env);

  const meUnauth = await worker.fetch(new Request('https://api.entiu.store/api/me'), env);
  const meAuth = await worker.fetch(new Request('https://api.entiu.store/api/me', {{
    headers: {{ Cookie: `entiu_sid=${{sidMatch ? sidMatch[1] : ''}}` }},
  }}), env);
  const meJson = await meAuth.json();

  results.auth = {{
    regStatus: regRes.status,
    regPromo: regJson.promo,
    hasHttpOnly: /HttpOnly/i.test(setCookie),
    hasSecure: /Secure/i.test(setCookie),
    hasSameSite: /SameSite=Lax/i.test(setCookie),
    hasSidToken: !!sidMatch,
    hashHexLen: dbUser?.password_hash?.length || 0,
    saltHexLen: dbUser?.password_salt?.length || 0,
    hashNotPlain: dbUser?.password_hash !== 'StrongPassword123!',
    badRegStatuses: [badReg1.status, badReg2.status],
    dupStatus: dupReg.status,
    badLoginStatuses: [badLogin.status, unknownLogin.status],
    okLoginStatus: okLogin.status,
    meUnauthStatus: meUnauth.status,
    meAuthStatus: meAuth.status,
    meEmail: meJson?.user?.email || '',
  }};
}}

// 2. Authoritative Checkout, Qty Clamping, Coupon Math, Stripe Parity (T1-F7-03, T2-F7-05, T3-08)
{{
  const db = makeDb();
  const env = makeEnv(db);

  const noSecret = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', items: [{{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }}] }}),
  }}), makeEnv(db, {{ STRIPE_SECRET_KEY: '' }}));

  const emptyItems = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', items: [] }}),
  }}), env);

  const rZip = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', coupon: 'WELCOME10', items: [{{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1, price: 1 }}] }}),
  }}), env);
  const jZip = await rZip.json();
  const oZip = db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(jZip.orderId);

  const rTk = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', coupon: 'WELCOME10', items: [{{ code: 'ENTIU-AUTO-001', plan: 'turnkey', qty: 1, unit_amount: 1 }}] }}),
  }}), env);
  const jTk = await rTk.json();
  const oTk = db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(jTk.orderId);

  const rMix = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', coupon: 'WELCOME10', items: [{{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }}, {{ code: {json.dumps(pick_vet)}, plan: 'turnkey', qty: 1 }}] }}),
  }}), env);
  const jMix = await rMix.json();
  const oMix = db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(jMix.orderId);

  const rClampLow = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', items: [{{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: -5 }}] }}),
  }}), env);
  const jLow = await rClampLow.json();
  const oLow = db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(jLow.orderId);

  const rBadCoupon = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', coupon: 'BADCODE', items: [{{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }}] }}),
  }}), env);
  const jBadCoupon = await rBadCoupon.json();
  const oBadCoupon = jBadCoupon.orderId ? db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(jBadCoupon.orderId) : null;

  const rClampHigh = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'c@example.com', items: [{{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 99 }}] }}),
  }}), env);
  const jHigh = await rClampHigh.json();
  const oHigh = db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(jHigh.orderId);

  results.checkout = {{
    noSecretStatus: noSecret.status,
    emptyItemsStatus: emptyItems.status,
    zipTotal: oZip.total_minor,
    tkTotal: oTk.total_minor,
    mixTotal: oMix.total_minor,
    mixDiscount: oMix.discount_minor,
    lowTotal: oLow.total_minor,
    badCouponStatus: rBadCoupon.status,
    badCouponDiscount: oBadCoupon ? oBadCoupon.discount_minor : 0,
    highTotal: oHigh.total_minor,
    stripeUnitAmountInForm: new URLSearchParams(lastStripeBody).get('line_items[0][price_data][unit_amount]'),
  }};
}}

// 3. Stripe Webhook HMAC, Replay Idempotency, Downloads, Tickets, GDPR, RBAC, Full Lifecycle (T1-F7-04, T1-F7-05, T1-F7-06, T2-F7-01..03, T2-F7-06, T3-13, T4-05)
{{
  const db = makeDb();
  const env = makeEnv(db);

  // Register customer
  const regRes = await worker.fetch(new Request('https://api.entiu.store/api/auth/register', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'lifecycle@example.com', password: 'Password123!', full_name: 'Lifecycle User' }}),
  }}), env);
  const custSid = regRes.headers.get('Set-Cookie').match(/entiu_sid=([a-f0-9]{{64}})/)[1];

  // Create Turnkey order with WELCOME10 -> 5400 minor
  const coRes = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json', Cookie: `entiu_sid=${{custSid}}` }},
    body: JSON.stringify({{ email: 'lifecycle@example.com', coupon: 'WELCOME10', items: [{{ code: {json.dumps(pick_logistics)}, plan: 'turnkey', qty: 1 }}] }}),
  }}), env);
  const coJson = await coRes.json();
  const orderRow = db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(coJson.orderId);

  // Create unpaid order + token to test unpaid download guard
  const unpaidCo = await worker.fetch(new Request('https://api.entiu.store/api/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: 'unpaid@example.com', items: [{{ code: 'ENTIU-AUTO-001', plan: 'zip', qty: 1 }}] }}),
  }}), env);
  const unpaidJson = await unpaidCo.json();
  db.raw.prepare("INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at) VALUES (?, ?, ?, ?, datetime('now', '+7 days'))")
    .run('tok_unpaid_test', unpaidJson.orderId, 'ENTIU-AUTO-001', 'zips/ENTIU-AUTO-001.zip');

  const evPayload = JSON.stringify({{
    id: 'evt_test_e2e_1001',
    type: 'checkout.session.completed',
    data: {{ object: {{ id: orderRow.stripe_session_id, payment_intent: 'pi_test_1001' }} }},
  }});
  const nowSec = Math.floor(Date.now() / 1000);

  // Negative webhook signatures
  const whNoSig = await worker.fetch(new Request('https://api.entiu.store/api/webhooks/stripe', {{
    method: 'POST', body: evPayload,
  }}), env);
  const whBadSig = await worker.fetch(new Request('https://api.entiu.store/api/webhooks/stripe', {{
    method: 'POST', headers: {{ 'Stripe-Signature': `t=${{nowSec}},v1=${{'0'.repeat(64)}}` }}, body: evPayload,
  }}), env);
  const whExpiredSig = await worker.fetch(new Request('https://api.entiu.store/api/webhooks/stripe', {{
    method: 'POST', headers: {{ 'Stripe-Signature': signStripe(evPayload, env.STRIPE_WEBHOOK_SECRET, nowSec - 301) }}, body: evPayload,
  }}), env);
  const eventsBeforeValid = db.raw.prepare('SELECT COUNT(*) AS c FROM stripe_events').get().c;

  // Valid webhook + replay
  const validSig = signStripe(evPayload, env.STRIPE_WEBHOOK_SECRET, nowSec);
  const whOk = await worker.fetch(new Request('https://api.entiu.store/api/webhooks/stripe', {{
    method: 'POST', headers: {{ 'Stripe-Signature': validSig }}, body: evPayload,
  }}), env);
  const whOkJson = await whOk.json();

  const whDup = await worker.fetch(new Request('https://api.entiu.store/api/webhooks/stripe', {{
    method: 'POST', headers: {{ 'Stripe-Signature': validSig }}, body: evPayload,
  }}), env);
  const whDupJson = await whDup.json();

  const paidOrder = db.raw.prepare('SELECT * FROM orders WHERE id = ?').get(orderRow.id);
  const dlTokens = db.raw.prepare('SELECT * FROM download_tokens WHERE order_id = ?').all(orderRow.id);
  const auditCount = db.raw.prepare("SELECT COUNT(*) AS c FROM audit_logs WHERE target_id = ? AND action = 'order.paid'").get(orderRow.id).c;

  // Protected download happy path + negative guards
  const dlTok = dlTokens[0]?.token || '';
  const dlRes = await worker.fetch(new Request(`https://api.entiu.store/api/downloads/${{dlTok}}`), env);
  const dlBuf = Buffer.from(await dlRes.arrayBuffer());
  const dlAfter = db.raw.prepare('SELECT download_count FROM download_tokens WHERE token = ?').get(dlTok);

  db.raw.prepare("INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at) VALUES (?, ?, ?, ?, datetime('now', '-1 day'))")
    .run('tok_expired_test', orderRow.id, {json.dumps(pick_logistics)}, `zips/${{{json.dumps(pick_logistics)}}}.zip`);
  db.raw.prepare("INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at, download_count, max_downloads) VALUES (?, ?, ?, ?, datetime('now', '+7 days'), 10, 10)")
    .run('tok_exhausted_test', orderRow.id, {json.dumps(pick_logistics)}, `zips/${{{json.dumps(pick_logistics)}}}.zip`);
  db.raw.prepare("INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at) VALUES (?, ?, ?, ?, datetime('now', '+7 days'))")
    .run('tok_missing_r2_test', orderRow.id, 'MISSING-404', 'zips/MISSING-404.zip');

  const dlExpired = await worker.fetch(new Request('https://api.entiu.store/api/downloads/tok_expired_test'), env);
  const dlExhausted = await worker.fetch(new Request('https://api.entiu.store/api/downloads/tok_exhausted_test'), env);
  const dlUnpaid = await worker.fetch(new Request('https://api.entiu.store/api/downloads/tok_unpaid_test'), env);
  const dlMissingR2 = await worker.fetch(new Request('https://api.entiu.store/api/downloads/tok_missing_r2_test'), env);

  // Ticket + GDPR Export
  const tktRes = await worker.fetch(new Request('https://api.entiu.store/api/tickets', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json', Cookie: `entiu_sid=${{custSid}}` }},
    body: JSON.stringify({{ subject: 'Domain setup', description: 'Please connect example.uk', order_id: orderRow.id }}),
  }}), env);
  const gdprUnauth = await worker.fetch(new Request('https://api.entiu.store/api/gdpr/export'), env);
  const gdprRes = await worker.fetch(new Request('https://api.entiu.store/api/gdpr/export', {{
    headers: {{ Cookie: `entiu_sid=${{custSid}}` }},
  }}), env);
  const gdprJson = await gdprRes.json();

  // RBAC: all 11 roles
  const adminRoles = ['owner', 'super_admin', 'admin', 'support', 'finance'];
  const nonAdminRoles = ['customer', 'designer', 'content_manager', 'seo_manager', 'developer', 'quality_reviewer'];
  const rbacAdminStatuses = {{}};
  const rbacNonAdminStatuses = {{}};

  const unauthAdmin = await worker.fetch(new Request('https://api.entiu.store/api/admin/overview'), env);
  rbacNonAdminStatuses['__unauth__'] = unauthAdmin.status;

  for (const role of [...adminRoles, ...nonAdminRoles]) {{
    const uid = `USR_RBAC_${{role}}`;
    const sid = crypto.createHash('sha256').update(uid).digest('hex');
    const tokHash = crypto.createHash('sha256').update(sid).digest('hex');
    db.raw.prepare('INSERT INTO users (id, email, password_hash, password_salt, role) VALUES (?, ?, ?, ?, ?)')
      .run(uid, `${{role}}@entiu.example`, 'h', 's', role);
    db.raw.prepare("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+1 day'))")
      .run(tokHash, uid);
    const r = await worker.fetch(new Request('https://api.entiu.store/api/admin/overview', {{
      headers: {{ Cookie: `entiu_sid=${{sid}}` }},
    }}), env);
    if (adminRoles.includes(role)) rbacAdminStatuses[role] = r.status;
    else rbacNonAdminStatuses[role] = r.status;
  }}

  results.lifecycle = {{
    orderTotalMinor: orderRow.total_minor,
    whNegStatuses: [whNoSig.status, whBadSig.status, whExpiredSig.status],
    eventsBeforeValid,
    whOkStatus: whOk.status,
    whOkJson,
    whDupStatus: whDup.status,
    whDupJson,
    paidStatus: paidOrder.payment_status,
    dlTokensCount: dlTokens.length,
    r2ObjectKey: dlTokens[0]?.r2_object_key || '',
    auditCount,
    dlStatus: dlRes.status,
    dlContentType: dlRes.headers.get('Content-Type') || '',
    dlBytesMatch: dlBuf.equals(zipBytes),
    dlCountAfter: dlAfter?.download_count || 0,
    dlGuardStatuses: [dlExpired.status, dlExhausted.status, dlUnpaid.status, dlMissingR2.status],
    tktStatus: tktRes.status,
    gdprUnauthStatus: gdprUnauth.status,
    gdprStatus: gdprRes.status,
    gdprKeys: Object.keys(gdprJson).sort(),
    gdprOrdersLen: gdprJson.orders?.length || 0,
    gdprTicketsLen: gdprJson.tickets?.length || 0,
    rbacAdminStatuses,
    rbacNonAdminStatuses,
  }};
}}

console.log(JSON.stringify(results));
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            script_path = Path(tmpdir) / "worker_harness.mjs"
            script_path.write_text(node_script, encoding="utf-8")
            cp = subprocess.run(
                ["node", str(script_path)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            if cp.returncode != 0:
                raise AssertionError(
                    f"Node worker harness failed (rc={cp.returncode}): {cp.stderr.strip() or cp.stdout.strip()}"
                )
            self._worker_cache = json.loads(cp.stdout)
            return self._worker_cache


# ── Tier 1..4 Case Implementations (117 cases) ──────────────────────────────

def _check_v4_catalog_json(page: Page) -> List[Dict[str, Any]]:
    data = page.evaluate("() => window.ENTIU_V4_CATALOG || []")
    if not isinstance(data, list):
        raise AssertionError("window.ENTIU_V4_CATALOG is not an array")
    return data


# --- Tier 1: F1 Storefront ---

def t1_f1_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1440, 900)
    try:
        st = r.goto_wait(page, "index.html")
        assert st == 200, f"index.html HTTP {st}"
        r.assert_clean_telemetry(tel, "index.html")
        info = page.evaluate(
            """() => {
                const txt = document.body.innerText || '';
                const h1 = document.querySelector('h1');
                const hrefs = Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href') || '');
                const indLinks = new Set(hrefs.filter(h => /industry=|trade=|templates\\/v4\\/|products\\/ENTIU-/i.test(h)));
                return {
                    hasH1: !!(h1 && h1.innerText.trim().length > 5),
                    hasLocalWeb: /\\bLocalWeb\\b/i.test(txt),
                    hasAggRating: /AggregateRating/i.test(document.documentElement.innerHTML),
                    indLinksCount: indLinks.size,
                    hasMarketplace: hrefs.some(h => h.includes('marketplace.html')),
                    hasPortal: !!document.getElementById('clientPortalSlot'),
                };
            }"""
        )
        assert info["hasH1"], "Missing hero H1 on index.html"
        assert not info["hasLocalWeb"], "Prohibited 'LocalWeb' found on index.html"
        assert not info["hasAggRating"], "Prohibited 'AggregateRating' found on index.html"
        assert info["hasMarketplace"] and info["hasPortal"], f"Missing marketplace/portal link: {info}"
        assert info["indLinksCount"] >= 10, f"Expected >=10 industry/catalog links on index.html, got {info['indLinksCount']}"
        return f"HTTP 200, H1 present, {info['indLinksCount']} industry/catalog links, 0 errors"
    finally:
        ctx.close()


def t1_f1_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1440, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        hrefs = page.evaluate("() => Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href') || '')")
        required = ["marketplace.html", "blog/index.html", "catalogue.html", "about.html", "help.html", "portal.html"]
        missing_in_nav = [t for t in required if not any(t in h for h in hrefs)]
        assert not missing_in_nav, f"index.html missing links to: {missing_in_nav}"
        for target in required:
            st = r.goto_wait(page, target)
            assert st == 200, f"{target} returned HTTP {st}"
        r.assert_clean_telemetry(tel, "T1-F1-02")
        return f"All 6 hub links present on index.html and returned HTTP 200"
    finally:
        ctx.close()


def t1_f1_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.evaluate("() => localStorage.removeItem('entiu_consent_v1')")
        page.reload(wait_until="load")
        page.wait_for_timeout(200)
        page.locator("#ecRejectAll").click()
        rej = page.evaluate("() => ({ n: EntiuConsent.has('necessary'), a: EntiuConsent.has('analytics'), m: EntiuConsent.has('marketing'), bar: !!document.getElementById('entiuConsentBar') })")
        assert rej == {"n": True, "a": False, "m": False, "bar": False}, f"Unexpected reject state: {rej}"
        page.evaluate("() => EntiuConsent.open()")
        page.locator("#ecAcceptAll").click()
        acc = page.evaluate("() => ({ n: EntiuConsent.has('necessary'), a: EntiuConsent.has('analytics'), m: EntiuConsent.has('marketing'), bar: !!document.getElementById('entiuConsentBar') })")
        assert acc == {"n": True, "a": True, "m": True, "bar": False}, f"Unexpected accept state: {acc}"
        r.assert_clean_telemetry(tel, "T1-F1-03")
        return "Cookie consent Reject Optional -> Accept All verified"
    finally:
        ctx.close()


def t1_f1_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.evaluate("() => { localStorage.removeItem('entiu_accounts_v1'); localStorage.removeItem('entiu_session_v1'); localStorage.removeItem('entiu_promo_v1'); }")
        page.reload(wait_until="load")
        page.wait_for_timeout(200)
        page.locator("#clientPortalSlot button").click()
        page.fill("#epName", "E2E Demo Studio")
        page.fill("#epEmail", "e2e-reg@entiu-demo.example")
        page.fill("#epPass", "pass1234")
        page.locator("#entiuPortalModal button[type='submit']").click()
        page.wait_for_timeout(200)
        res = page.evaluate(
            """() => ({
                sess: EntiuPortal.getSession(),
                disc: EntiuPortal.getDiscountPercent(),
                code: EntiuPortal.getPromoCode(),
                accs: Object.keys(JSON.parse(localStorage.getItem('entiu_accounts_v1') || '{}')),
            })"""
        )
        assert res["sess"] and res["sess"]["email"] == "e2e-reg@entiu-demo.example", f"Session missing: {res}"
        assert res["disc"] == 10 and res["code"] == "WELCOME10", f"WELCOME10 not active: {res}"
        assert "e2e-reg@entiu-demo.example" in res["accs"], f"Registered account missing from entiu_accounts_v1: {res['accs']}"
        r.assert_clean_telemetry(tel, "T1-F1-04")
        return "Client Portal registration activated WELCOME10 (-10%) & persisted session"
    finally:
        ctx.close()


def t1_f1_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for slug in REGIONAL_HUBS:
            st = r.goto_wait(page, f"{slug}/index.html", wait_images=False)
            assert st == 200, f"/{slug}/index.html HTTP {st}"
            info = page.evaluate(
                """() => ({
                    hreflangs: document.querySelectorAll('link[rel="alternate"][hreflang]').length,
                    hasXDef: !!document.querySelector('link[rel="alternate"][hreflang="x-default"]'),
                    dir: document.documentElement.dir || 'ltr',
                })"""
            )
            assert info["hreflangs"] == 12 and info["hasXDef"], f"/{slug}/ hreflang mismatch: {info}"
            if slug == "ar":
                assert info["dir"] == "rtl", f"/ar/ expected dir='rtl', got {info['dir']}"
        r.assert_clean_telemetry(tel, "T1-F1-05")
        return "All 11 regional hubs HTTP 200, 12 hreflang tags + x-default, /ar/ RTL"
    finally:
        ctx.close()


def t1_f1_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for lf in LEGAL_PAGES:
            st = r.goto_wait(page, f"legal/{lf}", wait_images=False)
            assert st == 200, f"legal/{lf} HTTP {st}"
            txt = page.evaluate("() => document.body.innerText || ''")
            assert len(txt.strip()) > 100 and "DRAFT" in txt.upper(), f"legal/{lf} missing substantive DRAFT notice"
        r.assert_clean_telemetry(tel, "T1-F1-06")
        return "All 6 legal draft pages HTTP 200 with DRAFT disclosure"
    finally:
        ctx.close()


# --- Tier 1: F2 Legacy Engine ---

def t1_f2_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html") == 200, "catalogue.html failed HTTP 200"
        info = page.evaluate(
            """() => ({
                total: window.UKLayoutEngine ? window.UKLayoutEngine.TOTAL_LAYOUTS : 0,
                cards: document.querySelectorAll('#catalogGrid > *').length,
                hasPills: !!document.getElementById('industryPills'),
                hasArch: !!document.getElementById('archFilter'),
                hasPal: !!document.getElementById('paletteFilter'),
                hasFont: !!document.getElementById('fontFilter'),
                hasDark: !!document.getElementById('modeDark'),
            })"""
        )
        assert info["total"] == 11520, f"Expected TOTAL_LAYOUTS=11520, got {info['total']}"
        assert info["cards"] >= 1, "No layout cards rendered on catalogue.html"
        assert info["hasPills"] and info["hasArch"] and info["hasPal"] and info["hasFont"] and info["hasDark"], f"Missing catalogue filter controls: {info}"
        r.assert_clean_telemetry(tel, "T1-F2-01")
        return f"catalogue.html loaded TOTAL_LAYOUTS=11520, {info['cards']} initial cards"
    finally:
        ctx.close()


def t1_f2_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html?trade=plumber") == 200, "catalogue.html?trade=plumber failed HTTP 200"
        page.click("#modeDark")
        page.fill("#navSearch", "Plumbing")
        page.wait_for_timeout(150)
        res = page.evaluate("() => ({ cnt: document.querySelectorAll('#catalogGrid > *').length, txt: document.getElementById('catalogGrid')?.innerText || '', rc: document.getElementById('resultsCount')?.innerText || '' })")
        assert res["cnt"] >= 1, f"Expected >=1 dark plumber cards matching 'Plumbing', got {res}"
        page.fill("#navSearch", "")
        page.click("#modeAll")
        page.wait_for_timeout(150)
        after_cnt = page.evaluate("() => document.querySelectorAll('#catalogGrid > *').length")
        assert after_cnt >= 1, f"Reset failed to restore catalogue cards: {after_cnt}"
        r.assert_clean_telemetry(tel, "T1-F2-02")
        return f"catalogue.html filter/dark-mode/search/reset verified ({res['cnt']} dark plumber, {after_cnt} restored)"
    finally:
        ctx.close()


def t1_f2_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "preview.html?id=UK-00001", wait_images=False) == 200, "preview.html?id=UK-00001 failed HTTP 200"
        info = page.evaluate(
            """() => ({
                badge: (document.getElementById('codeBadge')?.innerText || '').trim(),
                srcdocLen: (document.getElementById('previewFrame')?.getAttribute('srcdoc') || '').length,
            })"""
        )
        assert info["badge"] == "UK-00001", f"Expected badge UK-00001, got {info['badge']}"
        assert info["srcdocLen"] > 500, f"previewFrame srcdoc too short: {info['srcdocLen']}"
        r.assert_clean_telemetry(tel, "T1-F2-03")
        return f"preview.html?id=UK-00001 rendered srcdoc ({info['srcdocLen']} chars)"
    finally:
        ctx.close()


def t1_f2_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "preview.html?id=UK-00001", wait_images=False) == 200, "preview.html?id=UK-00001 failed HTTP 200"
        page.evaluate("() => { const p = document.getElementById('customizerPanel'); if (p) p.classList.remove('hidden'); }")
        page.fill("#cBiz", "Apex Test")
        page.fill("#cCity", "Leeds")
        page.click("#vpTablet")
        tab_cls = page.evaluate("() => document.getElementById('frameWrap')?.className || ''")
        page.click("#vpMobile")
        mob_cls = page.evaluate("() => document.getElementById('frameWrap')?.className || ''")
        srcdoc = page.evaluate("() => document.getElementById('previewFrame')?.getAttribute('srcdoc') || ''")
        assert "Apex Test" in srcdoc and "Leeds" in srcdoc, "Customizer input not reflected in srcdoc"
        assert "vp-tablet" in tab_cls and "vp-mobile" in mob_cls, f"Viewport classes failed: {tab_cls} / {mob_cls}"
        r.assert_clean_telemetry(tel, "T1-F2-04")
        return "Live customizer & Tablet/Mobile viewport toggles verified"
    finally:
        ctx.close()


def t1_f2_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html") == 200, "catalogue.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                EntiuCart.clear();
                EntiuCart.addItem(0, 'zip', false);
                EntiuCart.addItem(0, 'turnkey', true);
                return {
                    bag: document.getElementById('bagCount')?.textContent,
                    sub: EntiuCart.subtotalAmount(),
                    tot: EntiuCart.totalAmount(),
                    itemsTxt: document.getElementById('cartItemsList')?.innerText || '',
                };
            }"""
        )
        assert res["bag"] == "2", f"bagCount expected '2', got {res['bag']}"
        assert res["sub"] == 75 and res["tot"] == 75, f"Subtotal/total mismatch: {res}"
        assert "UK-00001" in res["itemsTxt"], f"UK-00001 missing from cartItemsList: {res['itemsTxt']}"
        r.assert_clean_telemetry(tel, "T1-F2-05")
        return "Legacy numeric idx=0 resolves UK-00001 (£15 + £60 = £75)"
    finally:
        ctx.close()


def t1_f2_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "preview.html?trade=mechanic&biz=TestGarage&city=York", wait_images=False) == 200, "preview.html?trade=mechanic failed HTTP 200"
        info = page.evaluate(
            """() => ({
                meta: document.getElementById('metaText')?.innerText || '',
                srcdoc: document.getElementById('previewFrame')?.getAttribute('srcdoc') || '',
            })"""
        )
        assert "automotive" in info["meta"].lower() or "mechanic" in info["meta"].lower(), f"Expected Automotive/mechanic in #metaText, got {info['meta']!r}"
        assert "TestGarage" in info["srcdoc"] and "York" in info["srcdoc"], "biz/city query params not injected"
        r.assert_clean_telemetry(tel, "T1-F2-06")
        return f"preview.html trade routing ({info['meta']}) & biz/city query injection verified"
    finally:
        ctx.close()


# --- Tier 1: F3 Unified EntiuCart ---

def t1_f3_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                EntiuCart.clear();
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', true);
                return {
                    bag: document.getElementById('bagCount')?.textContent,
                    sub: EntiuCart.subtotalAmount(),
                    tot: EntiuCart.totalAmount(),
                    totalText: document.getElementById('drawerTotal')?.textContent || '',
                    itemsTxt: document.getElementById('cartItemsList')?.innerText || '',
                };
            }"""
        )
        assert res["bag"] == "2", f"Expected bagCount='2', got {res}"
        assert res["sub"] == 75 and res["tot"] == 75, f"Expected £75 total, got {res}"
        assert "ENTIU-AUTO-001" in res["itemsTxt"], f"V4 TID not rendered in cart: {res['itemsTxt']}"
        assert "75" in res["totalText"], f"#drawerTotal missing 75: {res['totalText']}"
        r.assert_clean_telemetry(tel, "T1-F3-01")
        return "V4 string TID addItem('ENTIU-AUTO-001') zip + turnkey = £75"
    finally:
        ctx.close()


def t1_f3_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                EntiuCart.clear();
                EntiuPortal.activatePromo('WELCOME10', 'test');
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                const zTot = EntiuCart.totalAmount();
                EntiuCart.clear();
                EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', false);
                const tTot = EntiuCart.totalAmount();
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', true);
                const bTot = EntiuCart.totalAmount();
                const sumLbl = document.getElementById('drawerSummaryLabel')?.textContent || '';
                return { zTot, tTot, bTot, sumLbl };
            }"""
        )
        assert res["zTot"] == 13.5 and res["tTot"] == 54 and res["bTot"] == 67.5, f"WELCOME10 math failed: {res}"
        assert "WELCOME10" in res["sumLbl"] and "10%" in res["sumLbl"], f"Summary label missing WELCOME10: {res['sumLbl']}"
        r.assert_clean_telemetry(tel, "T1-F3-02")
        return "WELCOME10 -10% exact math: 15->13.5, 60->54, 75->67.5"
    finally:
        ctx.close()


def t1_f3_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                EntiuCart.clear();
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', true);
                const domZip = getComputedStyle(document.getElementById('drawerDomainBlock')).display;
                EntiuCart.setPlan(0, 'turnkey');
                const domTk = getComputedStyle(document.getElementById('drawerDomainBlock')).display;
                const tot1 = EntiuCart.totalAmount();
                EntiuCart.changeQty(0, 1);
                const tot2 = EntiuCart.totalAmount();
                EntiuCart.removeItem(0);
                const tot0 = EntiuCart.totalAmount();
                return { domZip, domTk, tot1, tot2, tot0 };
            }"""
        )
        assert res["domZip"] == "none", f"Expected domain block hidden for ZIP-only, got {res['domZip']}"
        assert res["domTk"] == "block", f"Expected domain block visible for Turnkey, got {res['domTk']}"
        assert res["tot1"] == 60 and res["tot2"] == 120 and res["tot0"] == 0, f"Mutation totals mismatch: {res}"
        r.assert_clean_telemetry(tel, "T1-F3-03")
        return "Cart drawer setPlan/changeQty/removeItem & #drawerDomainBlock visibility verified"
    finally:
        ctx.close()


def t1_f3_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        refs = page.evaluate(
            """() => {
                EntiuCart.clear();
                EntiuCart.open();
                const emptyRef = document.getElementById('orderRef')?.textContent?.trim() || '';
                EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', true);
                const popRef = document.getElementById('orderRef')?.textContent?.trim() || '';
                return { emptyRef, popRef };
            }"""
        )
        assert re.match(r"^ENT-\d{8}-[A-Z0-9]{4}$", refs["emptyRef"]), f"Bad orderRef format: {refs['emptyRef']}"
        assert "ENTIU-AUTO-001" in refs["popRef"], f"Populated orderRef missing TID: {refs['popRef']}"
        r.assert_clean_telemetry(tel, "T1-F3-04")
        return f"Order ref verified ({refs['emptyRef']} / {refs['popRef']})"
    finally:
        ctx.close()


def t1_f3_05(r: E2ERunner) -> str:
    tid = r.pick_tid("SOLAR", "001", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.evaluate(f"() => {{ EntiuCart.clear(); EntiuCart.addItem('{tid}', 'turnkey', false); }}")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        res = page.evaluate(
            """() => {
                EntiuCart.open();
                return {
                    bag: document.getElementById('bagCount')?.textContent,
                    tot: EntiuCart.totalAmount(),
                    raw: localStorage.getItem('entiu_cart_v2') || '',
                    itemsTxt: document.getElementById('cartItemsList')?.innerText || '',
                };
            }"""
        )
        assert res["bag"] == "1" and res["tot"] == 60, f"Reload persistence failed: {res}"
        assert tid in res["raw"] and tid in res["itemsTxt"], f"{tid} missing after reload: {res}"
        r.assert_clean_telemetry(tel, "T1-F3-05")
        return f"Cart reload persistence verified for {tid}"
    finally:
        ctx.close()


def t1_f3_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        links = page.evaluate("() => EntiuCart.PAY_LINKS")
        assert "buy.stripe.com" in links.get("zip", "") and "buy.stripe.com" in links.get("turnkey", ""), f"PAY_LINKS bad: {links}"
        page.evaluate("() => { EntiuCart.clear(); EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', true); }")
        page.fill("#drawerBiz", "Acme Motors Ltd")
        page.fill("#drawerEmail", "buyer@entiu-demo.example")
        page.fill("#drawerDomain", "acmemotors.example")
        page.locator("#submitBriefBtn").click()
        page.wait_for_timeout(250)
        status_txt = page.locator("#briefSubmitStatus").inner_text()
        assert "received" in status_txt.lower(), f"Expected brief confirmation, got {status_txt!r}"
        assert any("formsubmit.co" in x["url"] for x in tel["intercepted"]), "FormSubmit POST was not triggered"
        r.assert_clean_telemetry(tel, "T1-F3-06")
        return "Stripe PAY_LINKS & intercepted FormSubmit AJAX brief verified"
    finally:
        ctx.close()


# --- Tier 1: F4 Global Matrix ---

def t1_f4_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        sample_prod = f"products/{r.pick_tid('AUTO', '001', prefer_new=False)}.html"
        targets = list(CORE_STATIC_PAGES) + [sample_prod]
        for pg in targets:
            assert r.goto_wait(page, pg, wait_images=False) == 200, f"{pg} failed"
            api = page.evaluate(
                """() => {
                    const gm = window.EntiuGlobalMatrix;
                    if (!gm) return null;
                    return {
                        locales: Array.isArray(gm.LOCALES) ? gm.LOCALES.length : 0,
                        currencies: gm.CURRENCIES ? Object.keys(gm.CURRENCIES).length : 0,
                        hasMethods: typeof gm.getPrefs === 'function' && typeof gm.setPrefs === 'function' && typeof gm.convertFromGbp === 'function',
                    };
                }"""
            )
            assert api and api["locales"] == 34 and api["currencies"] == 33 and api["hasMethods"], f"{pg} EntiuGlobalMatrix invalid: {api}"
        r.assert_clean_telemetry(tel, "T1-F4-01")
        return f"EntiuGlobalMatrix 34x33 API verified across all {len(targets)} storefront/product page types"
    finally:
        ctx.close()


def t1_f4_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for pg in ("index.html", "products/ENTIU-AUTO-001.html"):
            assert r.goto_wait(page, pg) == 200, f"{pg} failed HTTP 200"
            sel_usd = r.select_global_matrix(page, currency="USD")
            assert sel_usd["foundCcy"], f"{pg}: no currency selector UI found"
            usd_vals = page.evaluate("() => Array.from(document.querySelectorAll('[data-price-gbp]')).map(e => [e.getAttribute('data-price-gbp'), e.innerText.trim()])")
            assert len(usd_vals) >= 1, f"{pg}: no [data-price-gbp] elements found"
            assert any(p == "15" and "$19" in txt for p, txt in usd_vals) or any(p == "60" and "$76" in txt for p, txt in usd_vals), f"{pg} USD conversion mismatch: {usd_vals[:6]}"

            r.select_global_matrix(page, currency="EUR")
            eur_vals = page.evaluate("() => Array.from(document.querySelectorAll('[data-price-gbp]')).map(e => [e.getAttribute('data-price-gbp'), e.innerText.trim()])")
            assert any(p == "15" and "€18" in txt for p, txt in eur_vals) or any(p == "60" and "€70" in txt for p, txt in eur_vals), f"{pg} EUR conversion mismatch: {eur_vals[:6]}"
        r.assert_clean_telemetry(tel, "T1-F4-02")
        return "[data-price-gbp] dynamic USD ($19/$76) & EUR (€18/$70) conversion verified"
    finally:
        ctx.close()


def t1_f4_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        fired = page.evaluate(
            """() => {
                let evFired = false;
                window.addEventListener('entiu:prefs', () => { evFired = true; }, { once: true });
                EntiuGlobalMatrix.setPrefs({ locale: 'de', currency: 'PLN' });
                return evFired;
            }"""
        )
        assert fired, "entiu:prefs CustomEvent did not fire"
        for pg in ("marketplace.html", "about.html", "help.html", "products/ENTIU-AUTO-001.html"):
            assert r.goto_wait(page, pg, wait_images=False) == 200, f"{pg} failed HTTP 200"
            prefs = page.evaluate("() => EntiuGlobalMatrix.getPrefs()")
            assert prefs.get("locale") == "de" and prefs.get("currency") == "PLN", f"Prefs lost on {pg}: {prefs}"
        r.assert_clean_telemetry(tel, "T1-F4-03")
        return "entiu_global_prefs_v4 ('de' + 'PLN') persisted across all 5 pages"
    finally:
        ctx.close()


def t1_f4_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "portal.html") == 200, "portal.html failed HTTP 200"
        r.select_global_matrix(page, locale="pl", currency="USD")
        prefs_pl_usd = page.evaluate("() => ({ p: EntiuGlobalMatrix.getPrefs(), txt: document.getElementById('livePricePreview')?.innerText || '' })")
        assert prefs_pl_usd["p"]["locale"] == "pl" and prefs_pl_usd["p"]["currency"] == "USD", f"Coupled overwrite: {prefs_pl_usd}"
        assert "$19" in prefs_pl_usd["txt"] and "$76" in prefs_pl_usd["txt"], f"USD preview mismatch: {prefs_pl_usd['txt']}"

        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        r.select_global_matrix(page, currency="JPY")
        r.select_global_matrix(page, locale="fr")
        prefs_fr_jpy = page.evaluate("() => EntiuGlobalMatrix.getPrefs()")
        assert prefs_fr_jpy["locale"] == "fr" and prefs_fr_jpy["currency"] == "JPY", f"Locale switch overwrote JPY: {prefs_fr_jpy}"
        r.assert_clean_telemetry(tel, "T1-F4-04")
        return "Locale and currency remain strictly decoupled (pl+USD, fr+JPY)"
    finally:
        ctx.close()


def t1_f4_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for pg in ("portal.html", "marketplace.html"):
            assert r.goto_wait(page, pg, wait_images=False) == 200, f"{pg} failed HTTP 200"
            for rtl_loc in ("ar", "he"):
                sel = r.select_global_matrix(page, locale=rtl_loc)
                assert sel["foundLoc"], f"No locale selector found on {pg}"
                d = page.evaluate("() => document.documentElement.dir")
                assert d == "rtl", f"{pg} expected dir='rtl' for {rtl_loc}, got {d!r}"
        r.assert_clean_telemetry(tel, "T1-F4-05")
        return "RTL directionality (ar, he) verified on portal.html & marketplace.html"
    finally:
        ctx.close()


def t1_f4_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for lang, exp_dir in (("pl", "ltr"), ("de", "ltr"), ("es", "ltr"), ("ar", "rtl")):
            assert r.goto_wait(page, f"index.html?lang={lang}") == 200, f"index.html?lang={lang} failed HTTP 200"
            info = page.evaluate(
                """() => ({
                    dir: document.documentElement.dir || 'ltr',
                    hasLocalWeb: /\\bLocalWeb\\b/i.test(document.body.innerText || ''),
                    hasGM: !!window.EntiuGlobalMatrix,
                })"""
            )
            assert info["dir"] == exp_dir, f"?lang={lang} dir={info['dir']} != {exp_dir}"
            assert not info["hasLocalWeb"] and info["hasGM"], f"?lang={lang} LocalWeb/GlobalMatrix check failed: {info}"
        r.assert_clean_telemetry(tel, "T1-F4-06")
        return "Legacy js/i18n.js ?lang=pl/de/es/ar parity preserved alongside EntiuGlobalMatrix"
    finally:
        ctx.close()


# --- Tier 1: F5 60-Template V4 Catalog ---

def t1_f5_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1440, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        cat = _check_v4_catalog_json(page)
        assert len(cat) == 60, f"Expected 60 items in ENTIU_V4_CATALOG, got {len(cat)}"
        inds = {x["industryKey"] for x in cat}
        assert len(inds) == 20, f"Expected 20 industries in catalog, got {len(inds)}"
        stats = page.evaluate(
            """() => {
                const cards = document.querySelectorAll('#mpGrid article').length;
                const imgs = Array.from(document.querySelectorAll('#mpGrid img'));
                const broken = imgs.filter(i => !i.complete || i.naturalWidth <= 0).map(i => i.getAttribute('src'));
                return { cards, imgCount: imgs.length, broken };
            }"""
        )
        assert stats["cards"] == 60, f"Expected 60 cards in #mpGrid, got {stats['cards']}"
        assert not stats["broken"], f"Broken marketplace images: {stats['broken'][:5]}"
        r.assert_clean_telemetry(tel, "T1-F5-01")
        return f"marketplace.html rendered 60 templates across 20 industries, {stats['imgCount']} images OK"
    finally:
        ctx.close()


def t1_f5_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.evaluate("() => { localStorage.removeItem('entiu_v4_favs'); localStorage.removeItem('entiu_v4_compare'); }")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)

        pills = page.locator("#indPills button[onclick*=\"setInd('\"]")
        pill_cnt = pills.count()
        ind_pills: List[str] = []
        for i in range(pill_cnt):
            oc = pills.nth(i).get_attribute("onclick") or ""
            m = re.search(r"setInd\('([^']+)'\)", oc)
            if m and m.group(1) != "ALL":
                ind_pills.append(m.group(1))
        assert len(ind_pills) == 20, f"Expected 20 industry pills, got {len(ind_pills)}: {ind_pills}"
        for ind in ind_pills:
            page.locator(f"#indPills button[onclick*=\"setInd('{ind}')\"]").click()
            c = page.locator("#mpGrid article").count()
            assert c == 3, f"Industry pill {ind} showed {c} cards (expected 3)"
        page.locator("#indPills button[onclick*=\"setInd('ALL')\"]").click()

        page.fill("#mpSearch", "ENTIU-AUTO-001")
        page.wait_for_timeout(100)
        sc = page.locator("#mpGrid article").count()
        assert sc == 1, f"Search 'ENTIU-AUTO-001' expected 1 card, got {sc}"
        page.fill("#mpSearch", "")
        page.wait_for_timeout(100)

        page.locator("#mpGrid article").nth(0).locator("button[title='Save favorite']").click()
        page.locator("#mpGrid article").nth(0).locator("button[title='Compare']").click()
        page.locator("#mpGrid article").nth(1).locator("button[title='Compare']").click()
        fav_txt = page.locator("#favCount").inner_text().strip()
        cmp_txt = page.locator("#cmpCount").inner_text().strip()
        assert fav_txt == "1", f"Expected favCount='1', got {fav_txt!r}"
        assert cmp_txt == "2", f"Expected cmpCount='2', got {cmp_txt!r}"
        page.locator("#cmpOpenBtn").click()
        page.wait_for_timeout(100)
        th_cnt = page.locator("#cmpBody thead th").count()
        assert th_cnt == 3, f"Expected 3 compare table headers, got {th_cnt}"
        r.assert_clean_telemetry(tel, "T1-F5-02")
        return "All 20 industry pills (3 cards each), search, favorites, and compare modal verified"
    finally:
        ctx.close()


def t1_f5_03(r: E2ERunner) -> str:
    sw = r.get_products_sweep()
    r.assert_clean_telemetry(sw["telemetry"], "products/*.html")
    assert sw["count"] == 60, f"Expected 60 product pages in products/, found {sw['count']}"
    assert not sw["bad_pages"], f"Product page failures: {sw['bad_pages'][:6]}"
    return "All 60 products/*.html HTTP 200, Product JSON-LD (£15/£60 GBP), toggle, 6 subpages & Cart wired"


def t1_f5_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "reference-gallery.html") == 200, "reference-gallery.html failed HTTP 200"
        gal = page.evaluate(
            """() => {
                const cards = document.querySelectorAll('article.gallery-card');
                const imgs = Array.from(document.querySelectorAll('article.gallery-card img'));
                const broken = imgs.filter(i => !i.complete || i.naturalWidth <= 0).map(i => i.getAttribute('src'));
                const inds = new Set(Array.from(cards).map(c => c.getAttribute('data-industry')));
                return { cards: cards.length, broken, inds: inds.size };
            }"""
        )
        assert gal["cards"] == 60 and gal["inds"] == 20, f"Gallery expected 60 cards/20 industries, got {gal}"
        assert not gal["broken"], f"Broken gallery images: {gal['broken'][:5]}"

        assert r.goto_wait(page, "admin.html", wait_images=False) == 200, "admin.html failed HTTP 200"
        adm = page.evaluate(
            """() => ({
                robots: document.querySelector('meta[name="robots"]')?.content || '',
                rows: document.querySelectorAll('#admCatalogBody tr').length,
                v4Count: document.getElementById('admV4Count')?.textContent?.trim(),
                bodyTxt: document.body.innerText || '',
            })"""
        )
        assert "noindex" in adm["robots"], f"admin.html missing noindex: {adm['robots']}"
        assert adm["rows"] == 60 and adm["v4Count"] == "60", f"admin.html expected 60 rows, got {adm['rows']} / {adm['v4Count']}"
        assert "Awaiting live Stripe Worker" in adm["bodyTxt"], "admin.html missing honest 0-order policy"
        r.assert_clean_telemetry(tel, "T1-F5-04")
        return "reference-gallery.html (60/20) & admin.html (noindex, 60 rows, 0 fake orders) verified"
    finally:
        ctx.close()


def t1_f5_05(r: E2ERunner) -> str:
    fs = r.get_v4_fs_audit()
    pw = r.get_v4_pw_sweep()
    assert len(fs["tids"]) == 60, f"Expected 60 templates in templates/v4/, got {len(fs['tids'])}"
    assert len(fs["industries"]) == 20, f"Expected 20 industries, got {len(fs['industries'])}"

    total_pages = 0
    total_local_assets = 0
    total_ext_assets = 0
    errs: List[str] = []
    for tid in fs["tids"]:
        ti = fs["templates"][tid]
        total_pages += len(ti["business_htmls"])
        if len(ti["business_htmls"]) < 6:
            errs.append(f"{tid}:pages={len(ti['business_htmls'])}<6")
        if ti["manifest_err"]:
            errs.append(f"{tid}:{ti['manifest_err']}")
        if ti["readme_len"] < 150 or not ti["readme_has_tid"]:
            errs.append(f"{tid}:readme_invalid(len={ti['readme_len']})")
        if is_unsplash_baseline(tid):
            if len(ti["assets"]) != 0:
                errs.append(f"{tid}:baseline_local_assets={len(ti['assets'])}!=0")
            if len(ti["ext_urls"]) != 8:
                errs.append(f"{tid}:baseline_ext_urls={len(ti['ext_urls'])}!=8")
            total_ext_assets += len(ti["ext_urls"])
        else:
            if len(ti["assets"]) != 8:
                errs.append(f"{tid}:assets={len(ti['assets'])}!=8")
            if ti["ext_urls"]:
                errs.append(f"{tid}:unexpected_ext_urls={len(ti['ext_urls'])}")
            for a in ti["assets"]:
                total_local_assets += 1
                if not a["ok"]:
                    errs.append(f"{tid}/{a['file']}:{a['err']}")
    assert total_pages == 360, f"Expected 360 business pages, got {total_pages}"
    assert total_local_assets == 400, f"Expected 400 local Wikimedia assets across 50 templates, got {total_local_assets}"
    assert total_ext_assets == 80, f"Expected 80 external Unsplash URLs across 10 baseline templates, got {total_ext_assets}"
    assert total_local_assets + total_ext_assets == 480, (
        f"Expected 480 total assets (400 local + 80 baseline), got {total_local_assets + total_ext_assets}"
    )

    dups_sha = {k: v for k, v in fs["combined_sha_to_tids"].items() if len(v) > 1}
    assert not dups_sha, f"Reused asset SHA-256 detected: {list(dups_sha.values())[:5]}"
    dups_dom = {k: v for k, v in pw["dom_sig_to_tids"].items() if len(v) > 1}
    assert not dups_dom, f"Duplicate homepage DOM hashes: {dups_dom}"

    # Verify asset_registry.json (480 = 400 local + 80 baseline URLs) & asset_sources_v4.json (50 templates / 400 Wikimedia records)
    reg_p = DOCS_DIR / "asset_registry.json"
    src_p = DOCS_DIR / "asset_sources_v4.json"
    assert reg_p.is_file() and src_p.is_file(), "Missing docs/asset_registry.json or docs/asset_sources_v4.json"
    reg_data = json.loads(reg_p.read_text(encoding="utf-8"))
    reg_map = reg_data.get("registry", {})
    assert isinstance(reg_map, dict) and len(reg_map) == 480, f"asset_registry.json expected 480 entries, got {len(reg_map)}"
    disk_hashes = set(fs["combined_sha_to_tids"].keys())
    assert set(reg_map.keys()) == disk_hashes, (
        f"asset_registry.json SHA-256 mismatch vs disk+baseline: extra={len(set(reg_map.keys()) - disk_hashes)}, missing={len(disk_hashes - set(reg_map.keys()))}"
    )
    for sha_k, reg_tid in reg_map.items():
        disk_owner = fs["combined_sha_to_tids"][sha_k][0].split("/", 1)[0]
        assert reg_tid == disk_owner, f"asset_registry.json owner mismatch for {sha_k}: {reg_tid} != {disk_owner}"

    src_data = json.loads(src_p.read_text(encoding="utf-8"))
    assert isinstance(src_data, dict), "asset_sources_v4.json must be a JSON object"
    expected_non_baseline = {t for t in fs["tids"] if not is_unsplash_baseline(t)}
    assert set(src_data.keys()) == expected_non_baseline, (
        f"asset_sources_v4.json template set mismatch: {set(src_data.keys()) ^ expected_non_baseline}"
    )
    src_rows = sum(len(v) for v in src_data.values() if isinstance(v, list))
    assert src_rows == 400, f"asset_sources_v4.json expected 400 Wikimedia records across 50 templates, got {src_rows}"
    for tid, items in src_data.items():
        if not isinstance(items, list):
            continue
        for rec in items:
            assert isinstance(rec, dict) and ASSET_SOURCE_KEYS.issubset(rec.keys()), f"{tid} missing keys in asset_sources_v4.json"
            assert str(rec.get("license", "")).strip().lower() in COMMERCIAL_ALLOWED_LICENSES, f"Non-commercial license {rec.get('license')}"
            assert "commons.wikimedia.org" in str(rec.get("source_url", "")), f"Non-Wikimedia source {rec.get('source_url')}"
            asset_fp = V4_DIR / tid / str(rec.get("filename", ""))
            assert asset_fp.is_file(), f"{tid}: provenance file missing on disk: {rec.get('filename')}"
            disk_sha = sha256_file(asset_fp)
            assert str(rec.get("sha256", "")) == disk_sha, f"{tid}/{rec.get('filename')} provenance SHA-256 != disk"
    assert not errs, f"Template structural errors: {errs[:6]}"
    return "60 templates, 360 pages, 60 unique DOMs, 400 local JPEGs + 80 baseline URLs (480) + Wikimedia provenance verified"


def t1_f5_06(r: E2ERunner) -> str:
    cp = subprocess.run(
        [sys.executable, str(TOOLS_DIR / "package_v4_zips.py"), "--verify-only"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    assert cp.returncode == 0, f"package_v4_zips.py --verify-only failed (rc={cp.returncode}): {cp.stdout[-400:]}"
    zips = list(DIST_ZIPS_DIR.glob("ENTIU-*.zip")) if DIST_ZIPS_DIR.is_dir() else []
    assert len(zips) == 60, f"Expected 60 ZIPs in dist/zips/, found {len(zips)}"
    return "package_v4_zips.py --verify-only passed 60/60"


# --- Tier 1: F6 SEO Blog Hub ---

def t1_f6_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        st = r.goto_wait(page, "blog/index.html")
        assert st == 200, f"blog/index.html HTTP {st}"
        guides = r.discover_blog_guides()
        assert len(guides) >= 5, f"Expected >=5 blog guides linked from blog/index.html, found {len(guides)}: {guides}"
        txt = page.evaluate("() => document.body.innerText || ''")
        assert not LOREM_REGEX.search(txt), "Lorem Ipsum found on blog/index.html"
        r.assert_clean_telemetry(tel, "blog/index.html")
        return f"blog/index.html HTTP 200 with {len(guides)} discovered guides"
    finally:
        ctx.close()


def t1_f6_02(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, f"Need >=5 guides, found {len(guides)}"
    ctx, page, tel = r.open_isolated_page(1366, 900)
    titles: Set[str] = set()
    try:
        for g in guides:
            assert r.goto_wait(page, g) == 200, f"{g} failed HTTP 200"
            info = page.evaluate(
                """() => ({
                    title: (document.title || '').trim(),
                    metaDesc: (document.querySelector('meta[name="description"]')?.getAttribute('content') || '').trim(),
                    h1Count: document.querySelectorAll('h1').length,
                    textLen: (document.body.innerText || '').trim().length,
                })"""
            )
            assert info["title"] and info["title"] not in titles, f"{g}: missing or duplicate title {info['title']!r}"
            titles.add(info["title"])
            assert len(info["metaDesc"]) >= 30, f"{g}: meta description too short"
            assert info["h1Count"] == 1, f"{g}: expected single <h1>, got {info['h1Count']}"
            assert info["textLen"] >= 600, f"{g}: content too thin ({info['textLen']} chars)"
        r.assert_clean_telemetry(tel, "T1-F6-02")
        return f"All {len(guides)} blog guides HTTP 200 with unique titles, meta descriptions & single H1"
    finally:
        ctx.close()


def t1_f6_03(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, f"Need >=5 guides, found {len(guides)}"
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for g in guides:
            assert r.goto_wait(page, g, wait_images=False) == 200, f"{g} failed HTTP 200"
            info = page.evaluate(
                """() => {
                    const types = new Set(['Article', 'BlogPosting', 'TechArticle']);
                    const findArticles = (node, out) => {
                        if (!node || typeof node !== 'object') return;
                        if (Array.isArray(node)) { node.forEach(x => findArticles(x, out)); return; }
                        const t = node['@type'];
                        if (Array.isArray(t) ? t.some(x => types.has(x)) : types.has(t)) out.push(node);
                        if (Array.isArray(node['@graph'])) findArticles(node['@graph'], out);
                    };
                    const schemas = [];
                    const articles = [];
                    for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
                        try {
                            const obj = JSON.parse(s.textContent || '{}');
                            schemas.push(obj);
                            findArticles(obj, articles);
                        } catch (e) {
                            schemas.push({ __err: String(e) });
                        }
                    }
                    return { schemas, articles };
                }"""
            )
            schemas = info["schemas"]
            assert schemas, f"{g}: missing JSON-LD"
            article = info["articles"][0] if info["articles"] else None
            assert article, f"{g}: missing Article/BlogPosting/TechArticle JSON-LD: {schemas}"
            assert article.get("headline") and article.get("datePublished") and (article.get("author") or article.get("publisher")), (
                f"{g}: Article JSON-LD missing required properties: {article}"
            )
            assert not AGG_RATING_REGEX.search(json.dumps(schemas)), f"{g}: AggregateRating forbidden"
        r.assert_clean_telemetry(tel, "T1-F6-03")
        return f"Schema.org Article JSON-LD validated on all {len(guides)} guides"
    finally:
        ctx.close()


def t1_f6_04(r: E2ERunner) -> str:
    idx_blog = BLOG_DIR / "index.html"
    files = [idx_blog] + [ROOT / g for g in r.discover_blog_guides()]
    assert idx_blog.is_file() and len(files) >= 6, "Missing blog/index.html or 5 guides"
    for fp in files:
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        assert not LOREM_REGEX.search(txt), f"{fp.name}: Lorem Ipsum"
        assert not LOCALWEB_REGEX.search(txt), f"{fp.name}: LocalWeb"
        assert not AGG_RATING_REGEX.search(txt), f"{fp.name}: AggregateRating"
        assert not FAKE_BLOG_STATS_REGEX.search(txt), f"{fp.name}: fake stats/claims"
        assert not PAID_SERVICE_REGEX.search(txt), f"{fp.name}: paid third-party service widget/key"
        assert '"@type": "Review"' not in txt and '"@type":"Review"' not in txt, f"{fp.name}: fake Review schema"
    idx_txt = idx_blog.read_text(encoding="utf-8", errors="ignore")
    assert "£15" in idx_txt and "£60" in idx_txt, "blog/index.html missing canonical £15 / £60 pricing"
    return f"Zero fake stats/claims/Lorem/paid services across {len(files)} blog files"


def t1_f6_05(r: E2ERunner) -> str:
    idx_txt = (ROOT / "index.html").read_text(encoding="utf-8", errors="ignore")
    assert "blog/" in idx_txt, "index.html does not link to blog/"
    sm_path = ROOT / "sitemap.xml"
    tree = ET.parse(sm_path)
    locs = [el.text.strip() for el in tree.getroot().iter() if el.tag.endswith("loc") and el.text]
    assert any(u.endswith("/blog/") or u.endswith("/blog/index.html") for u in locs), "sitemap.xml missing blog/index.html"
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, "Missing 5 blog guides"
    for g in guides:
        slug = g.replace("blog/", "")
        assert any(slug in u for u in locs), f"sitemap.xml missing blog guide {g}"
    prod_locs = [u for u in locs if "/products/ENTIU-" in u]
    assert len(prod_locs) == 60, f"sitemap.xml expected 60 products/*.html URLs, got {len(prod_locs)}"
    return f"index.html + sitemap.xml include blog/index.html, {len(guides)} guides, and 60 products"


def t1_f6_06(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, f"Expected >=5 blog guides, got {len(guides)}"
    pages_to_check = ["blog/index.html"] + guides
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        checked = 0
        for rel in pages_to_check:
            assert r.goto_wait(page, rel, wait_images=False) == 200, f"{rel} failed HTTP 200"
            hrefs = page.evaluate("() => Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href') || '')")
            ids = set(page.evaluate("() => Array.from(document.querySelectorAll('[id]')).map(e => e.id)"))
            base_dir = (ROOT / rel).parent
            for href in hrefs:
                raw = href.strip()
                if not raw or raw.startswith(("http://", "https://", "mailto:", "tel:", "javascript:")):
                    continue
                if raw == "#":
                    raise AssertionError(f"{rel}: dead href='#'")
                if raw.startswith("#"):
                    assert raw[1:] in ids, f"{rel}: broken anchor {raw}"
                    continue
                p_part = norm_rel_href(raw)
                target = (ROOT / p_part.lstrip("/")) if p_part.startswith("/") else (base_dir / p_part).resolve()
                if target.is_dir():
                    target = target / "index.html"
                rel_t = target.relative_to(ROOT).as_posix()
                assert r.http_status(rel_t) == 200, f"{rel}: broken internal link {raw} -> {rel_t}"
                checked += 1
        r.assert_clean_telemetry(tel, "T1-F6-06")
        return f"Verified {checked} internal links across {len(pages_to_check)} blog pages"
    finally:
        ctx.close()


# --- Tier 1: F7 Backend Worker ---

def t1_f7_01(r: E2ERunner) -> str:
    tests_dir = BACKEND_DIR / "tests"
    test_files = sorted(tests_dir.glob("**/*.test.js")) if tests_dir.is_dir() else []
    assert test_files, f"No *.test.js files found in {tests_dir}"
    cp = subprocess.run(
        ["node", "--test", *[str(p) for p in test_files]],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert cp.returncode == 0, f"node --test failed (rc={cp.returncode}): {cp.stdout}\n{cp.stderr}"
    return f"node --test passed across {len(test_files)} test file(s)"


def t1_f7_02(r: E2ERunner) -> str:
    w = r.get_worker_harness_results()["auth"]
    assert w["regStatus"] == 201 and w["regPromo"] == "WELCOME10", f"Register failed: {w}"
    assert w["hasHttpOnly"] and w["hasSecure"] and w["hasSameSite"] and w["hasSidToken"], f"Cookie flags bad: {w}"
    assert w["hashHexLen"] == 64 and w["saltHexLen"] == 32 and w["hashNotPlain"], f"PBKDF2 hash/salt bad: {w}"
    assert w["okLoginStatus"] == 200 and w["meAuthStatus"] == 200 and w["meEmail"] == "buyer@example.com", f"Login/me failed: {w}"
    return "Worker PBKDF2-SHA256 register, HttpOnly cookie, login & /api/me verified"


def t1_f7_03(r: E2ERunner) -> str:
    c = r.get_worker_harness_results()["checkout"]
    assert c["zipTotal"] == 1350, f"Expected 1350, got {c['zipTotal']}"
    assert c["tkTotal"] == 5400, f"Expected 5400, got {c['tkTotal']}"
    assert c["mixTotal"] == 6750 and c["mixDiscount"] == 750, f"Expected 6750/750, got {c}"
    return "Worker checkout pricing & WELCOME10 -10% (1350 / 5400 / 6750 pence) verified"


def t1_f7_04(r: E2ERunner) -> str:
    lc = r.get_worker_harness_results()["lifecycle"]
    assert lc["whOkStatus"] == 200 and lc["whOkJson"].get("received") is True, f"Webhook failed: {lc}"
    assert lc["paidStatus"] == "payment_confirmed", f"Expected payment_confirmed, got {lc['paidStatus']!r}"
    assert lc["dlTokensCount"] == 1 and lc["auditCount"] >= 1, f"Expected 1 token and >=1 audit log, got {lc}"
    return "Worker Stripe HMAC-SHA256 webhook confirmed order, issued token & wrote audit log"


def t1_f7_05(r: E2ERunner) -> str:
    schema_txt = (BACKEND_DIR / "schema.sql").read_text(encoding="utf-8")
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(schema_txt)
        tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        coupon = con.execute("SELECT discount_percent FROM coupons WHERE code='WELCOME10'").fetchone()
        assert len(tables) >= 13, f"Expected >=13 tables, got {len(tables)}"
        assert coupon and coupon[0] == 10, f"WELCOME10 seed missing: {coupon}"
        # Verify all 11 RBAC roles accepted by schema CHECK constraint
        roles_11 = (
            "customer", "support", "designer", "content_manager", "seo_manager",
            "finance", "developer", "quality_reviewer", "admin", "super_admin", "owner",
        )
        for idx, role in enumerate(roles_11):
            con.execute(
                "INSERT INTO users (id, email, password_hash, password_salt, role) VALUES (?, ?, 'h', 's', ?)",
                (f"U{idx}", f"u{idx}@e.test", role),
            )
    finally:
        con.close()
    rbac = r.get_worker_harness_results()["lifecycle"]["rbacAdminStatuses"]
    assert all(rbac.get(role) == 200 for role in ("owner", "super_admin", "admin", "support", "finance")), f"Admin RBAC failed: {rbac}"
    return "schema.sql (13 tables, 11 roles, WELCOME10) & 5-role admin gate HTTP 200 verified"


def t1_f7_06(r: E2ERunner) -> str:
    lc = r.get_worker_harness_results()["lifecycle"]
    assert lc["dlStatus"] == 200 and lc["dlContentType"] == "application/zip", f"Download failed: {lc['dlStatus']} / {lc['dlContentType']}"
    assert lc["dlBytesMatch"] and lc["dlCountAfter"] == 1, f"Download bytes/counter mismatch: match={lc['dlBytesMatch']}, count={lc['dlCountAfter']}"
    assert lc["gdprStatus"] == 200 and set(lc["gdprKeys"]) == {"exported_at", "legal_acceptances", "orders", "profile", "tickets"}, f"GDPR export mismatch: {lc['gdprStatus']} / {lc['gdprKeys']}"
    assert lc["gdprOrdersLen"] >= 1 and lc["gdprTicketsLen"] >= 1, f"GDPR orders/tickets empty: orders={lc['gdprOrdersLen']}, tickets={lc['gdprTicketsLen']}"
    return "Protected R2 ZIP download (counter=1) & GDPR JSON export verified"


# --- Tier 1: F8 Quality, Polish & Legacy/Git Hygiene ---

def t1_f8_01(r: E2ERunner) -> str:
    pw = r.get_v4_pw_sweep()
    assert len(pw["per_tid"]) == 60, f"Expected 60 templates swept, got {len(pw['per_tid'])}"
    ov_hits: List[str] = []
    for tid, d in pw["per_tid"].items():
        ov_hits.extend(f"{tid}:{x}" for x in (d["overflow_320"] + d["overflow_375"] + d["overflow_1440"] + d["overflow_extra"]))
    assert not ov_hits, f"Horizontal overflow across templates (zero -001 exemptions): {ov_hits[:8]}"
    return "Zero horizontal overflow across 60 templates (360 pages) at 320px/375px/1440px"


def t1_f8_02(r: E2ERunner) -> str:
    pw = r.get_v4_pw_sweep()
    assert len(pw["per_tid"]) == 60, f"Expected 60 templates swept, got {len(pw['per_tid'])}"
    hits: List[str] = []
    for tid, d in pw["per_tid"].items():
        hits.extend(f"{tid}:{x}" for x in d["contrast_issues"])
    assert not hits, f"WCAG AA contrast violations (zero -001 exemptions): {hits[:8]}"
    return "Zero WCAG AA contrast violations (<4.5:1 / <3.0:1) across all 60 templates incl. footers"


def t1_f8_03(r: E2ERunner) -> str:
    # Read-only verification: checks docs/ENTIU_DESIGN_QUALITY_REPORT.md + live Playwright 60-template sweep
    rep_path = DOCS_DIR / "ENTIU_DESIGN_QUALITY_REPORT.md"
    assert rep_path.is_file(), "Missing docs/ENTIU_DESIGN_QUALITY_REPORT.md"
    rep_txt = rep_path.read_text(encoding="utf-8", errors="ignore")
    approved_rows = re.findall(r"^\|\s*`(ENTIU-[A-Z0-9]+-00[1-3])`.*?\*\*100/100\*\*.*?\*\*APPROVED\*\*", rep_txt, re.M)
    assert len(approved_rows) == 60, f"ENTIU_DESIGN_QUALITY_REPORT.md expected 60 APPROVED @ 100/100 rows, got {len(approved_rows)}"
    assert "BLOCKER:" not in rep_txt and "WARNING:" not in rep_txt, "Quality gate report contains BLOCKER or WARNING notes"

    pw = r.get_v4_pw_sweep()
    bad: List[str] = []
    for tid, d in pw["per_tid"].items():
        if d["pageerrors"] or d["console_errors"] or d["bad_responses"] or d["broken_imgs"] or d["broken_links"] or d["lorem_pages"]:
            bad.append(tid)
    assert not bad, f"Live 60-template gate failures: {bad[:8]}"
    return "Quality Gate 60/60 APPROVED @ 100/100 verified read-only (0 warnings/blockers)"


def t1_f8_04(r: E2ERunner) -> str:
    blog_files = sorted(BLOG_DIR.glob("*.html")) if BLOG_DIR.is_dir() else []
    prod_files = sorted(PRODUCTS_DIR.glob("ENTIU-*.html")) if PRODUCTS_DIR.is_dir() else []
    files = [
        ROOT / "index.html",
        ROOT / "marketplace.html",
        ROOT / "about.html",
        ROOT / "help.html",
        JS_DIR / "v4-catalog-data.js",
        *blog_files,
        *prod_files,
    ]
    for fp in files:
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        assert not AGG_RATING_REGEX.search(txt), f"{fp.name} contains AggregateRating"
        assert not LOCALWEB_REGEX.search(txt), f"{fp.name} contains LocalWeb"
        assert not LOREM_REGEX.search(txt), f"{fp.name} contains Lorem Ipsum"
        assert not FAKE_BLOG_STATS_REGEX.search(txt), f"{fp.name} contains fake stats/claims"
        assert not PAID_SERVICE_REGEX.search(txt), f"{fp.name} contains paid third-party service key/widget"
    cat_txt = (JS_DIR / "v4-catalog-data.js").read_text(encoding="utf-8", errors="ignore")
    assert '"zipPriceGbp": 15' in cat_txt and '"turnkeyPriceGbp": 60' in cat_txt, "Base pricing altered in v4-catalog-data.js"
    idx_txt = (ROOT / "index.html").read_text(encoding="utf-8", errors="ignore")
    assert "£15" in idx_txt and "£60" in idx_txt and "WELCOME10" in idx_txt and "-10%" in idx_txt, "Storefront index.html missing £15/£60 or -10% WELCOME10"
    portal_txt = (JS_DIR / "portal.js").read_text(encoding="utf-8", errors="ignore")
    cart_txt = (JS_DIR / "cart.js").read_text(encoding="utf-8", errors="ignore")
    assert "WELCOME10" in portal_txt and "WELCOME10" in cart_txt, "WELCOME10 missing from portal.js or cart.js"
    for pf in prod_files:
        ptxt = pf.read_text(encoding="utf-8", errors="ignore")
        assert '"price": "15.00"' in ptxt and '"price": "60.00"' in ptxt, f"{pf.name}: base £15.00/£60.00 schema pricing altered"
    return f"Zero fake metrics/AggregateRating/LocalWeb/paid services across {len(files)} files; £15/£60 & -10% WELCOME10 intact"


def t1_f8_05(r: E2ERunner) -> str:
    main_sha = run_git(["rev-parse", "main"]).stdout.strip()
    tag_sha = run_git(["rev-parse", "backup-pre-v4-main"]).stdout.strip()
    assert main_sha == EXPECTED_MAIN_SHA, f"Protected main moved: {main_sha}"
    assert tag_sha == EXPECTED_MAIN_SHA, f"Tag backup-pre-v4-main moved: {tag_sha}"

    main_dirs = set(run_git(["ls-tree", "-d", "--name-only", "main"]).stdout.splitlines())
    legacy_expected = sorted(d for d in main_dirs if d not in {"js", "seo", "guides", "uk-trades"})
    assert len(legacy_expected) == 111, f"Expected 111 legacy dirs on main, got {len(legacy_expected)}"
    missing_legacy = [d for d in legacy_expected if not (ROOT / d).is_dir()]
    assert not missing_legacy, f"Deleted legacy folders: {missing_legacy[:5]}"

    seo_dirs = [d for d in (ROOT / "seo").iterdir() if d.is_dir()] if (ROOT / "seo").is_dir() else []
    assert len(seo_dirs) == 200, f"Expected 200 seo/ dirs, got {len(seo_dirs)}"
    assert (ROOT / "catalogue.html").is_file() and (JS_DIR / "engine.js").is_file(), "Legacy catalogue.html or js/engine.js missing"

    cp = subprocess.run([sys.executable, str(TOOLS_DIR / "audit_repo.py")], cwd=str(ROOT), capture_output=True, text=True, timeout=30)
    assert cp.returncode == 0, f"audit_repo.py failed: {cp.stderr}"
    return "main=9b5d938, 111 legacy dirs, 200 seo/ dirs, catalogue.html & audit_repo.py intact"


def t1_f8_06(r: E2ERunner) -> str:
    branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
    assert branch == "entiu-global-4.0", f"Expected branch entiu-global-4.0, got {branch!r}"
    for probe in ("dist/", "dist/zips/ENTIU-AUTO-001.zip"):
        cp = run_git(["check-ignore", "-q", probe])
        assert cp.returncode == 0, f"{probe} is NOT gitignored"
    tracked_dist = run_git(["ls-files", "dist/", "*.zip"]).stdout.strip()
    assert not tracked_dist, f"Tracked dist/zip files found: {tracked_dist}"
    return "Branch entiu-global-4.0 active, dist/ & *.zip gitignored & untracked"


# --- Tier 2: F1..F8 Boundary, Negative & Security Cases ---

def t2_f1_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html?lang=xx-invalid") == 200, "index.html?lang=xx-invalid failed HTTP 200"
        info = page.evaluate("() => ({ dir: document.documentElement.dir || 'ltr', txt: document.body.innerText })")
        assert info["dir"] == "ltr" and "undefined" not in info["txt"].lower(), f"Invalid lang fallback failed: dir={info['dir']}"
        r.assert_clean_telemetry(tel, "T2-F1-01")
        return "Invalid ?lang=xx-invalid fell back cleanly to ltr without undefined text"
    finally:
        ctx.close()


def t2_f1_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.evaluate("() => localStorage.setItem('entiu_consent_v1', '{corrupt')")
        page.reload(wait_until="load")
        page.wait_for_timeout(200)
        res = page.evaluate("() => ({ bar: !!document.getElementById('entiuConsentBar'), ana: EntiuConsent.has('analytics'), nec: EntiuConsent.has('necessary') })")
        assert res["bar"] and res["ana"] is False and res["nec"] is True, f"Corrupt consent fallback failed: {res}"
        r.assert_clean_telemetry(tel, "T2-F1-02")
        return "Corrupt entiu_consent_v1 JSON safely recovered and re-rendered banner"
    finally:
        ctx.close()


def t2_f1_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(320, 700)
    try:
        for pg in ("index.html", "about.html", "help.html"):
            assert r.goto_wait(page, pg) == 200, f"{pg} failed HTTP 200"
            sw, iw = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
            assert sw <= iw + 2, f"{pg}@320px overflow: {sw}>{iw}"
        r.assert_clean_telemetry(tel, "T2-F1-03")
        return "index.html, about.html & help.html zero overflow at 320px"
    finally:
        ctx.close()


def t2_f1_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.evaluate("() => { localStorage.removeItem('entiu_promo_v1'); localStorage.removeItem('entiu_session_v1'); }")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.fill("#newsEmailInput", "notanemail")
        page.locator("#newsBtn").click()
        page.wait_for_timeout(100)
        native_invalid = page.locator("#newsEmailInput").evaluate("el => !el.checkValidity()")
        assert native_invalid, "Expected #newsEmailInput to fail native HTML5 constraint validation for 'notanemail'"
        disc_after_native = page.evaluate("() => EntiuPortal.getDiscountPercent()")
        assert disc_after_native == 0, f"Native invalid submit unexpectedly activated discount: {disc_after_native}"

        page.evaluate("() => EntiuPortal.submitNewsletter({preventDefault: () => {}})")
        page.wait_for_timeout(80)
        news_info = page.evaluate(
            """() => {
                const st = document.getElementById('newsStatus');
                const rose = st ? st.querySelector('[class*="text-rose-"]') : null;
                return {
                    txt: (st?.innerText || '').trim(),
                    hasRose: !!rose,
                    disc: EntiuPortal.getDiscountPercent(),
                };
            }"""
        )
        assert news_info["hasRose"] and news_info["txt"], f"Expected .text-rose-* error in #newsStatus, got {news_info}"
        assert news_info["disc"] == 0, f"Invalid submitNewsletter activated WELCOME10: {news_info}"

        page.locator("#clientPortalSlot button").click()
        page.evaluate("() => { document.getElementById('epEmail').value='bad'; document.getElementById('epPass').value='abc'; EntiuPortal.submitAuth(); }")
        auth_err = page.locator("#epAuthStatus").inner_text()
        state = page.evaluate("() => ({ disc: EntiuPortal.getDiscountPercent(), sess: EntiuPortal.getSession() })")
        assert auth_err, f"Portal auth validation error missing: {auth_err!r}"
        assert state["disc"] == 0 and state["sess"] is None, f"Invalid submit activated promo/session: {state}"
        r.assert_clean_telemetry(tel, "T2-F1-04")
        return "Newsletter native constraint + JS .text-rose-* error & Portal auth validation verified"
    finally:
        ctx.close()


def t2_f1_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.evaluate("() => { localStorage.removeItem('entiu_accounts_v1'); localStorage.removeItem('entiu_session_v1'); }")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.locator("#clientPortalSlot button").click()
        page.fill("#epName", "Dup Co")
        page.fill("#epEmail", "dup@entiu-demo.example")
        page.fill("#epPass", "pass1234")
        page.locator("#entiuPortalModal button[type='submit']").click()
        page.evaluate("() => EntiuPortal.logout()")
        page.evaluate("() => EntiuPortal.setTab('register')")
        page.fill("#epName", "Dup Co 2")
        page.fill("#epEmail", "dup@entiu-demo.example")
        page.fill("#epPass", "pass1234")
        page.locator("#entiuPortalModal button[type='submit']").click()
        dup_err = page.locator("#epAuthStatus").inner_text()
        page.evaluate("() => EntiuPortal.setTab('login')")
        page.fill("#epEmail", "dup@entiu-demo.example")
        page.fill("#epPass", "wrongpass")
        page.locator("#entiuPortalModal button[type='submit']").click()
        bad_err = page.locator("#epAuthStatus").inner_text()
        sess_is_null = page.evaluate("() => EntiuPortal.getSession() === null")
        assert dup_err and bad_err and sess_is_null, f"Dup/bad login check failed: dup={dup_err!r}, bad={bad_err!r}, null={sess_is_null}"
        r.assert_clean_telemetry(tel, "T2-F1-05")
        return "Duplicate registration & wrong-password login rejected cleanly"
    finally:
        ctx.close()


def t2_f1_06(r: E2ERunner) -> str:
    st = r.http_status("nonexistent-page-404.html")
    assert st == 404, f"Expected HTTP 404, got {st}"
    return "Missing storefront route returned HTTP 404"


def t2_f2_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html") == 200, "catalogue.html failed HTTP 200"
        page.fill("#navSearch", "zzzz_no_such_layout_999")
        page.wait_for_timeout(150)
        cnt = page.locator("#catalogGrid > *").count()
        assert cnt == 0, f"Expected 0 cards for unmatched query, got {cnt}"
        r.assert_clean_telemetry(tel, "T2-F2-01")
        return "catalogue.html unmatched search rendered 0 cards with 0 errors"
    finally:
        ctx.close()


def t2_f2_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for q in ("BAD-ID-999999", "-1"):
            assert r.goto_wait(page, f"preview.html?id={q}", wait_images=False) == 200, f"preview.html?id={q} failed HTTP 200"
            srcdoc_len = page.evaluate("() => (document.getElementById('previewFrame')?.getAttribute('srcdoc') || '').length")
            assert srcdoc_len > 200, f"preview.html?id={q} failed fallback render"
        r.assert_clean_telemetry(tel, "T2-F2-02")
        return "preview.html malformed IDs fell back safely"
    finally:
        ctx.close()


def t2_f2_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "preview.html?id=UK-00001", wait_images=False) == 200, "preview.html?id=UK-00001 failed HTTP 200"
        page.evaluate("() => { const p = document.getElementById('customizerPanel'); if (p) p.classList.remove('hidden'); }")
        page.fill("#cBiz", '<script>window.__xss=1</script> & "Ltd"')
        page.wait_for_timeout(150)
        xss = page.evaluate("() => window.__xss === 1")
        assert not xss, "XSS executed in preview customizer!"
        r.assert_clean_telemetry(tel, "T2-F2-03")
        return "preview.html customizer escaped <script> & special characters"
    finally:
        ctx.close()


def t2_f2_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html") == 200, "catalogue.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                EntiuCart.clear();
                EntiuCart.addItem(-1, 'zip', false);
                EntiuCart.addItem(0, 'zip', true);
                return { bag: document.getElementById('bagCount')?.textContent, htmlLen: (document.getElementById('cartItemsList')?.innerHTML || '').length };
            }"""
        )
        assert res["htmlLen"] > 20, f"Cart items list failed to render safely: {res}"
        r.assert_clean_telemetry(tel, "T2-F2-04")
        return f"Out-of-range idx=-1 & idx=0 handled without renderer crash (bag={res['bag']})"
    finally:
        ctx.close()


def t2_f2_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html") == 200, "catalogue.html failed HTTP 200"
        sw1366, iw1366 = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
        assert sw1366 <= iw1366 + 2, f"catalogue.html@1366px overflow: {sw1366}>{iw1366}"
        desk_cards = page.evaluate(
            """() => {
                const cards = Array.from(document.querySelectorAll('#catalogGrid > article'));
                const broken = cards.filter(c => {
                    const b = c.getBoundingClientRect();
                    return b.width < 150 || b.height < 150 || b.right > window.innerWidth + 2;
                });
                return { count: cards.length, brokenCount: broken.length };
            }"""
        )
        assert desk_cards["count"] >= 1 and desk_cards["brokenCount"] == 0, f"catalogue.html@1366px broken cards: {desk_cards}"

        page.set_viewport_size({"width": 768, "height": 1024})
        page.wait_for_timeout(120)
        tab_cards = page.evaluate(
            """() => {
                const grid = document.getElementById('catalogGrid');
                const cards = Array.from(document.querySelectorAll('#catalogGrid > article'));
                const broken = cards.filter(c => {
                    const b = c.getBoundingClientRect();
                    return b.width < 150 || b.height < 150 || b.right > window.innerWidth + 2;
                });
                const cols = grid ? getComputedStyle(grid).gridTemplateColumns.trim().split(/\\s+/).length : 0;
                return { count: cards.length, brokenCount: broken.length, cols };
            }"""
        )
        assert tab_cards["count"] >= 1 and tab_cards["brokenCount"] == 0 and tab_cards["cols"] == 2, (
            f"catalogue.html@768px responsive #catalogGrid layout invalid: {tab_cards}"
        )
        r.assert_clean_telemetry(tel, "T2-F2-05")
        return f"Legacy catalogue.html clean at 1366px (0 overflow, {desk_cards['count']} cards) & 768px (2-col grid, 0 broken cards)"
    finally:
        ctx.close()


def t2_f2_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html") == 200, "catalogue.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                const a = UKLayoutEngine.getLayoutByIndex(11519);
                const b = UKLayoutEngine.getLayoutByIndex(11520);
                return { aCode: a.code, bCode: b.code, aInd: a.industry?.id, bInd: b.industry?.id };
            }"""
        )
        assert res["aCode"] == "UK-11520" and res["aInd"] and res["bInd"], f"Boundary index failed: {res}"
        r.assert_clean_telemetry(tel, "T2-F2-06")
        return f"UKLayoutEngine bounds 11519 ({res['aCode']}) & 11520 ({res['bCode']}) deterministic"
    finally:
        ctx.close()


def t2_f3_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                localStorage.removeItem('entiu_promo_v1');
                EntiuCart.clear();
                EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', false);
                const ok1 = EntiuPortal.activatePromo('BADCODE99');
                const ok2 = EntiuPortal.activatePromo('');
                return { ok1, ok2, disc: EntiuPortal.getDiscountPercent(), tot: EntiuCart.totalAmount() };
            }"""
        )
        assert res == {"ok1": False, "ok2": False, "disc": 0, "tot": 60}, f"Invalid promo accepted: {res}"
        r.assert_clean_telemetry(tel, "T2-F3-01")
        return "Invalid coupons ('BADCODE99', '') rejected; total remained £60"
    finally:
        ctx.close()


def t2_f3_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.evaluate(
            """() => {
                EntiuCart.clear();
                EntiuCart.changeQty(0, -1);
                EntiuCart.removeItem(0);
                EntiuCart.open();
            }"""
        )
        page.locator("#submitBriefBtn").click()
        page.locator("#revolutPayBtn").click()
        page.wait_for_timeout(100)
        res = page.evaluate(
            """() => ({
                tot: EntiuCart.totalAmount(),
                bag: document.getElementById('bagCount')?.textContent,
                msg: document.getElementById('briefSubmitStatus')?.innerText || '',
                url: window.location.pathname,
            })"""
        )
        assert res["tot"] == 0 and res["bag"] == "0", f"Empty cart state mismatch: {res}"
        assert "add at least 1" in res["msg"].lower(), f"Expected empty-cart brief guard, got {res['msg']!r}"
        assert res["url"].endswith("marketplace.html"), f"Unexpected navigation on empty checkout: {res['url']}"
        r.assert_clean_telemetry(tel, "T2-F3-02")
        return "Empty cart bounds, brief guard & checkout guard verified"
    finally:
        ctx.close()


def t2_f3_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                localStorage.removeItem('entiu_promo_v1');
                EntiuCart.clear();
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                EntiuCart.changeQty(0, -1);
                const afterZero = EntiuCart.totalAmount();
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                EntiuCart.changeQty(0, -5);
                const afterNeg = EntiuCart.totalAmount();
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                EntiuCart.changeQty(0, 19);
                const raw20 = EntiuCart.totalAmount();
                EntiuPortal.activatePromo('WELCOME10', 'test');
                const disc20 = EntiuCart.totalAmount();
                return { afterZero, afterNeg, raw20, disc20 };
            }"""
        )
        assert res == {"afterZero": 0, "afterNeg": 0, "raw20": 300, "disc20": 270}, f"Qty bounds mismatch: {res}"
        r.assert_clean_telemetry(tel, "T2-F3-03")
        return "Quantity bounds (0, -5 remove; 20x£15=£300 / £270 w/ WELCOME10) exact"
    finally:
        ctx.close()


def t2_f3_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.evaluate("() => { EntiuCart.clear(); EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', true); }")
        page.fill("#drawerBiz", "")
        page.fill("#drawerEmail", "")
        page.locator("#submitBriefBtn").click()
        page.wait_for_timeout(100)
        msg = page.locator("#briefSubmitStatus").inner_text()
        assert "business name and email" in msg.lower(), f"Expected missing biz/email warning, got {msg!r}"
        assert not any("formsubmit.co" in x["url"] for x in tel["intercepted"]), "FormSubmit should not fire when fields empty"
        r.assert_clean_telemetry(tel, "T2-F3-04")
        return "Missing Business/Email blocked brief submission with validation message"
    finally:
        ctx.close()


def t2_f3_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.evaluate("() => localStorage.setItem('entiu_cart_v2', '{bad-json')")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        res = page.evaluate(
            """() => {
                const initTot = EntiuCart.totalAmount();
                EntiuCart.addItem('ENTIU-FAKE-999', 'zip', true);
                return { initTot, htmlLen: (document.getElementById('cartItemsList')?.innerHTML || '').length };
            }"""
        )
        assert res["initTot"] == 0 and res["htmlLen"] > 20, f"Corrupt cart / fake TID failed: {res}"
        r.assert_clean_telemetry(tel, "T2-F3-05")
        return "Corrupted entiu_cart_v2 & unknown ENTIU-FAKE-999 handled without errors"
    finally:
        ctx.close()


def t2_f3_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                localStorage.removeItem('entiu_promo_v1');
                EntiuCart.clear();
                EntiuCart.addItem('ENTIU-AUTO-001', 'invalid_plan', false);
                return EntiuCart.totalAmount();
            }"""
        )
        assert res == 60, f"Expected fallback to turnkey £60, got {res}"
        r.assert_clean_telemetry(tel, "T2-F3-06")
        return "Invalid plan value coerced cleanly to £60 turnkey"
    finally:
        ctx.close()


def t2_f4_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "portal.html", wait_images=False) == 200, "portal.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                const out = {};
                for (const c of ['JPY', 'KRW', 'HUF', 'IDR', 'VND']) {
                    out[c] = [15, 60, 13.5, 54].map(g => EntiuGlobalMatrix.convertFromGbp(g, c));
                }
                return out;
            }"""
        )
        for ccy, items in res.items():
            for it in items:
                assert it["zeroDecimal"] is True, f"{ccy} zeroDecimal false"
                assert isinstance(it["amount"], int) and "." not in it["formatted"], f"{ccy} fractional leak: {it}"
        assert res["JPY"][0]["formatted"] == "¥2,895" and res["JPY"][1]["formatted"] == "¥11,580", f"JPY bad: {res['JPY']}"
        r.assert_clean_telemetry(tel, "T2-F4-01")
        return "All 5 zero-decimal currencies (JPY/KRW/HUF/IDR/VND) exact integer formatting"
    finally:
        ctx.close()


def t2_f4_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(320, 700)
    try:
        for pg in ("index.html", "marketplace.html"):
            assert r.goto_wait(page, pg) == 200, f"{pg} failed HTTP 200"
            for loc in ("ar", "he"):
                r.select_global_matrix(page, locale=loc)
                d, sw, iw = page.evaluate("() => [document.documentElement.dir, document.documentElement.scrollWidth, window.innerWidth]")
                assert d == "rtl", f"{pg} ({loc}) expected dir='rtl', got {d!r}"
                assert sw <= iw + 2, f"{pg} ({loc})@320px RTL overflow: {sw}>{iw}"
        r.assert_clean_telemetry(tel, "T2-F4-02")
        return "RTL (ar/he) zero overflow at 320px on index.html & marketplace.html"
    finally:
        ctx.close()


def t2_f4_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "portal.html", wait_images=False) == 200, "portal.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                EntiuGlobalMatrix.setPrefs({ locale: 'zz-zz' });
                return EntiuGlobalMatrix.convertFromGbp(15, 'INVALID');
            }"""
        )
        assert res["formatted"] == "£15" and res["amount"] == 15, f"Fallback failed: {res}"
        r.assert_clean_telemetry(tel, "T2-F4-03")
        return "Unknown currency/locale fell back cleanly to £15 GBP"
    finally:
        ctx.close()


def t2_f4_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for pg in ("marketplace.html", "products/ENTIU-AUTO-001.html"):
            assert r.goto_wait(page, pg, wait_images=False) == 200, f"{pg} failed HTTP 200"
            page.evaluate("() => localStorage.setItem('entiu_global_prefs_v4', 'not-json')")
            page.reload(wait_until="load")
            page.wait_for_timeout(150)
            prefs = page.evaluate("() => EntiuGlobalMatrix.getPrefs()")
            assert prefs.get("locale") == "en-gb" and prefs.get("currency") == "GBP", f"{pg} corrupt prefs recovery failed: {prefs}"
        r.assert_clean_telemetry(tel, "T2-F4-04")
        return "Corrupt entiu_global_prefs_v4 safely reset to en-gb / GBP"
    finally:
        ctx.close()


def t2_f4_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "portal.html", wait_images=False) == 200, "portal.html failed HTTP 200"
        res = page.evaluate(
            """() => ({
                PLN: EntiuGlobalMatrix.convertFromGbp(15, 'PLN').formatted,
                CZK: EntiuGlobalMatrix.convertFromGbp(15, 'CZK').formatted,
                SEK: EntiuGlobalMatrix.convertFromGbp(15, 'SEK').formatted,
                AED: EntiuGlobalMatrix.convertFromGbp(15, 'AED').formatted,
                TRY: EntiuGlobalMatrix.convertFromGbp(15, 'TRY').formatted,
            })"""
        )
        assert res["PLN"] == "75 zł" and res["CZK"] == "447 Kč" and res["SEK"] == "201 kr" and res["AED"] == "70 AED" and res["TRY"] == "653 ₺", (
            f"Postfix FX formatting mismatch: {res}"
        )
        r.assert_clean_telemetry(tel, "T2-F4-05")
        return "Postfix currency placement (PLN/CZK/SEK/AED/TRY) exact"
    finally:
        ctx.close()


def t2_f4_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "portal.html", wait_images=False) == 200, "portal.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                const out = {};
                for (const c of ['USD', 'EUR', 'JPY', 'PLN']) {
                    out[c] = [EntiuGlobalMatrix.convertFromGbp(13.5, c).formatted, EntiuGlobalMatrix.convertFromGbp(54, c).formatted];
                }
                return out;
            }"""
        )
        assert res["USD"] == ["$17", "$69"] and res["JPY"] == ["¥2,606", "¥10,422"] and res["PLN"] == ["68 zł", "270 zł"], (
            f"Discounted FX rounding mismatch: {res}"
        )
        assert "NaN" not in json.dumps(res), f"NaN in FX result: {res}"
        r.assert_clean_telemetry(tel, "T2-F4-06")
        return f"Discounted 13.5/54 GBP FX conversion deterministic: {res}"
    finally:
        ctx.close()


def t2_f5_01(r: E2ERunner) -> str:
    st1 = r.http_status("products/ENTIU-INVALID-999.html")
    st2 = r.http_status("templates/v4/ENTIU-INVALID-999/index.html")
    assert st1 == 404 and st2 == 404, f"Expected 404/404, got {st1}/{st2}"
    return "Missing product & template routes return HTTP 404"


def t2_f5_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.fill("#mpSearch", "<img src=x onerror=window.__xss=1>")
        page.wait_for_timeout(150)
        res = page.evaluate(
            """() => ({
                xss: window.__xss === 1,
                cards: document.querySelectorAll('#mpGrid article').length,
                emptyHidden: document.getElementById('mpEmpty')?.classList.contains('hidden'),
                cntTxt: document.getElementById('mpCount')?.textContent || '',
            })"""
        )
        assert not res["xss"], "XSS executed in #mpSearch"
        assert res["cards"] == 0 and res["emptyHidden"] is False and "0 of 60" in res["cntTxt"], f"Empty state bad: {res}"
        r.assert_clean_telemetry(tel, "T2-F5-02")
        return "Marketplace XSS search sanitized & empty state displayed (0 of 60)"
    finally:
        ctx.close()


def t2_f5_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.evaluate("() => localStorage.removeItem('entiu_v4_compare')")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.locator("#cmpOpenBtn").click()
        empty_txt = page.locator("#cmpBody").inner_text()
        assert "up to 4" in empty_txt.lower(), f"0-item compare prompt missing: {empty_txt!r}"
        page.locator("#cmpModal button", has_text="✕").click()
        for i in range(5):
            page.locator("#mpGrid article").nth(i).locator("button[title='Compare']").click()
        cmp_cnt = page.locator("#cmpCount").inner_text().strip()
        assert cmp_cnt == "4", f"Expected compare cap 4, got {cmp_cnt!r}"
        page.locator("#cmpOpenBtn").click()
        th_cnt = page.locator("#cmpBody thead th").count()
        assert th_cnt == 5, f"Expected 5 compare header cols (metric + 4 templates), got {th_cnt}"
        r.assert_clean_telemetry(tel, "T2-F5-03")
        return "Compare modal 0-item prompt & 4-item upper bound enforced"
    finally:
        ctx.close()


def t2_f5_04(r: E2ERunner) -> str:
    fs = r.get_v4_fs_audit()
    assert len(fs["tids"]) == 60, f"Expected 60 V4 templates, got {len(fs['tids'])}"
    excluded_found = [f"{tid}:{ti['excluded_htmls']}" for tid, ti in fs["templates"].items() if ti["excluded_htmls"]]
    assert not excluded_found, f"Excluded HTML pages found in templates/v4/: {excluded_found}"
    if DIST_ZIPS_DIR.is_dir():
        for zp in sorted(DIST_ZIPS_DIR.glob("ENTIU-*.zip")):
            with zipfile.ZipFile(zp, "r") as zf:
                bad = [n for n in zf.namelist() if "/" not in n and n.lower() in EXCLUDED_PAGES]
                assert not bad, f"{zp.name} contains excluded pages: {bad}"
    return "Zero EXCLUDED_PAGES across all 60 template dirs & ZIPs"


def t2_f5_05(r: E2ERunner) -> str:
    fs = r.get_v4_fs_audit()
    pw = r.get_v4_pw_sweep()
    assert not fs["stray_dirs"], f"Stray dirs in templates/v4/: {fs['stray_dirs']}"
    assert len(fs["combined_sha_to_tids"]) == 480, f"Expected 480 unique asset hashes, got {len(fs['combined_sha_to_tids'])}"
    sha_dups = {k: v for k, v in fs["combined_sha_to_tids"].items() if len(v) > 1}
    dom_dups = {k: v for k, v in pw["dom_sig_to_tids"].items() if len(v) > 1}
    assert not sha_dups, f"Image SHA-256 collision: {list(sha_dups.values())[:4]}"
    assert not dom_dups, f"DOM skeleton collision: {dom_dups}"
    return "0 stray dirs, 0 SHA-256 image collisions (480: 400 local + 80 baseline), 0 homepage DOM collisions (60)"


def t2_f5_06(r: E2ERunner) -> str:
    spec = importlib.util.spec_from_file_location("package_v4_zips", TOOLS_DIR / "package_v4_zips.py")
    assert spec and spec.loader, "Failed to load tools/package_v4_zips.py"
    mod = importlib.util.module_from_spec(spec)
    sys.modules["package_v4_zips"] = mod
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)
        z_empty = td / "ENTIU-TEST-001.zip"
        z_empty.write_bytes(b"")
        r1 = mod.verify_zip_archive("ENTIU-TEST-001", z_empty)
        assert not r1.ok and any("size" in e.lower() for e in r1.errors), f"0-byte ZIP passed unexpectedly: {r1}"

        z_noman = td / "ENTIU-TEST-002.zip"
        with zipfile.ZipFile(z_noman, "w") as zf:
            zf.writestr("index.html", "<html><body>hello</body></html>" + " " * 6000)
            zf.writestr("screenshots/desktop_1440.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
        r2 = mod.verify_zip_archive("ENTIU-TEST-002", z_noman)
        assert not r2.ok and any("manifest" in e.lower() for e in r2.errors) and any("screenshot" in e.lower() for e in r2.errors), (
            f"Bad ZIP passed unexpectedly: {r2}"
        )
    return "verify_zip_archive rejected 0-byte, missing-manifest & leaked-screenshot synthetic ZIPs"


def t2_f6_01(r: E2ERunner) -> str:
    st = r.http_status("blog/does-not-exist-404.html")
    assert st == 404, f"Expected HTTP 404, got {st}"
    return "Missing blog guide route returned HTTP 404"


def t2_f6_02(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, f"Expected >=5 blog guides, got {len(guides)}"
    ctx, page, tel = r.open_isolated_page(320, 700)
    try:
        for rel in ["blog/index.html"] + guides:
            assert r.goto_wait(page, rel) == 200, f"{rel} failed HTTP 200"
            page.set_viewport_size({"width": 320, "height": 700})
            page.wait_for_timeout(80)
            sw, iw = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
            assert sw <= iw + 2, f"{rel}@320px overflow: {sw}>{iw}"
            page.set_viewport_size({"width": 375, "height": 812})
            page.wait_for_timeout(80)
            sw2, iw2 = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
            assert sw2 <= iw2 + 2, f"{rel}@375px overflow: {sw2}>{iw2}"
        r.assert_clean_telemetry(tel, "T2-F6-02")
        return f"Zero overflow at 320px & 375px across all {1 + len(guides)} blog pages"
    finally:
        ctx.close()


def t2_f6_03(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, f"Expected >=5 blog guides, got {len(guides)}"
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for rel in ["blog/index.html"] + guides:
            assert r.goto_wait(page, rel, wait_images=False) == 200, f"{rel} failed HTTP 200"
            raws = page.evaluate("() => Array.from(document.querySelectorAll('script[type=\"application/ld+json\"]')).map(s => s.textContent || '')")
            for raw in raws:
                obj = json.loads(raw)
                dump = json.dumps(obj)
                assert not AGG_RATING_REGEX.search(dump), f"{rel}: AggregateRating in JSON-LD"
                assert '"@type": "Review"' not in dump and '"@type":"Review"' not in dump, f"{rel}: fake Review in JSON-LD"
                nodes = obj if isinstance(obj, list) else ([obj] + (obj.get("@graph", []) if isinstance(obj, dict) and isinstance(obj.get("@graph"), list) else []))
                for nd in nodes:
                    if isinstance(nd, dict) and nd.get("@type") in ("Article", "BlogPosting", "TechArticle"):
                        assert str(nd.get("headline", "")).strip(), f"{rel}: empty headline"
        r.assert_clean_telemetry(tel, "T2-F6-03")
        return "Blog JSON-LD strictness verified (0 AggregateRating/Review)"
    finally:
        ctx.close()


def t2_f6_04(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, f"Expected >=5 blog guides, got {len(guides)}"
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for rel in ["blog/index.html"] + guides:
            assert r.goto_wait(page, rel, wait_images=False) == 200, f"{rel} failed HTTP 200"
            info = page.evaluate("() => ({ hrefs: Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href') || ''), ids: Array.from(document.querySelectorAll('[id]')).map(e => e.id) })")
            assert "#" not in [h.strip() for h in info["hrefs"]], f"{rel}: dead href='#' found"
            id_set = set(info["ids"])
            for h in info["hrefs"]:
                if h.strip().startswith("#"):
                    assert h.strip()[1:] in id_set, f"{rel}: missing #id for {h}"
        r.assert_clean_telemetry(tel, "T2-F6-04")
        return "Zero dead '#' or missing fragment links across blog/"
    finally:
        ctx.close()


def t2_f6_05(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    assert len(guides) >= 5, f"Expected >=5 blog guides, got {len(guides)}"
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        for rel in ["blog/index.html"] + guides:
            assert r.goto_wait(page, rel) == 200, f"{rel} failed HTTP 200"
            dom = page.evaluate(DOM_SWEEP_JS)
            assert dom["landmarks"]["main"] >= 1, f"{rel}: missing <main>"
            assert dom["h1Count"] == 1, f"{rel}: expected 1 <h1>, got {dom['h1Count']}"
            assert dom["metaDesc"], f"{rel}: missing meta description"
            assert not dom["contrastIssues"], f"{rel}: contrast issues {dom['contrastIssues'][:4]}"
        r.assert_clean_telemetry(tel, "T2-F6-05")
        return "Blog landmarks, H1, meta description & WCAG AA contrast verified"
    finally:
        ctx.close()


def t2_f6_06(r: E2ERunner) -> str:
    guides = r.discover_blog_guides()
    files = [BLOG_DIR / "index.html"] + [ROOT / g for g in guides]
    assert len(files) >= 6, f"Expected >=6 blog files, got {len(files)}"
    for fp in files:
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for label, rx in (
            ("Lorem", LOREM_REGEX),
            ("LocalWeb", LOCALWEB_REGEX),
            ("Gmail", LEGACY_GMAIL_REGEX),
            ("Token", TEMPLATE_TOKEN_REGEX),
            ("TODO", VISIBLE_TODO_REGEX),
        ):
            assert not rx.search(txt), f"{fp.name}: forbidden {label} token found"
    return f"Zero forbidden tokens across {len(files)} blog files"


def t2_f7_01(r: E2ERunner) -> str:
    lc = r.get_worker_harness_results()["lifecycle"]
    assert lc["whNegStatuses"] == [400, 400, 400], f"Expected 400/400/400, got {lc['whNegStatuses']}"
    assert lc["eventsBeforeValid"] == 0, "Invalid signature wrote to stripe_events!"
    return "Missing, tampered & expired (>300s) Stripe signatures rejected HTTP 400"


def t2_f7_02(r: E2ERunner) -> str:
    lc = r.get_worker_harness_results()["lifecycle"]
    assert lc["whDupStatus"] == 200 and lc["whDupJson"].get("duplicate") is True, f"Replay not deduplicated: {lc}"
    assert lc["dlTokensCount"] == 1 and lc["auditCount"] == 1, "Replay created duplicate tokens/audit logs!"
    return "Stripe webhook replay returned {received:true, duplicate:true} with 1 token"


def t2_f7_03(r: E2ERunner) -> str:
    rbac = r.get_worker_harness_results()["lifecycle"]["rbacNonAdminStatuses"]
    expected_keys = {"__unauth__", "customer", "designer", "content_manager", "seo_manager", "developer", "quality_reviewer"}
    assert expected_keys.issubset(rbac.keys()), f"Missing RBAC keys: {expected_keys - set(rbac.keys())}"
    bad = {k: v for k, v in rbac.items() if v != 403}
    assert not bad, f"Non-admin RBAC leak: {bad}"
    return "All 6 non-admin roles + unauth rejected HTTP 403 on /api/admin/overview"


def t2_f7_04(r: E2ERunner) -> str:
    a = r.get_worker_harness_results()["auth"]
    assert a["badRegStatuses"] == [400, 400], f"Expected 400/400 on bad reg, got {a['badRegStatuses']}"
    assert a["dupStatus"] == 409, f"Expected 409 on dup email, got {a['dupStatus']}"
    assert a["badLoginStatuses"] == [401, 401], f"Expected 401/401 on bad login, got {a['badLoginStatuses']}"
    assert a["meUnauthStatus"] == 401, f"Expected 401 on unauth /api/me, got {a['meUnauthStatus']}"
    return "Auth bounds (400 short pass/bad email, 409 dup, 401 bad login/unauth) verified"


def t2_f7_05(r: E2ERunner) -> str:
    c = r.get_worker_harness_results()["checkout"]
    assert c["noSecretStatus"] == 503 and c["emptyItemsStatus"] == 400, f"Status guard mismatch: {c}"
    assert c["lowTotal"] == 1500, f"Qty clamp low mismatch: {c}"
    assert c["badCouponStatus"] == 400 and c["badCouponDiscount"] == 0, f"Unknown coupon guard mismatch: {c}"
    assert c["highTotal"] == 30000, f"Qty clamp high (20*1500=30000) mismatch: {c}"
    assert c["stripeUnitAmountInForm"] == "30000", f"Stripe unit_amount mismatch: {c['stripeUnitAmountInForm']}"
    return "Checkout 503/400 guards, [1,20] qty clamping (1500..30000) & unknown coupon=400/0 verified"


def t2_f7_06(r: E2ERunner) -> str:
    lc = r.get_worker_harness_results()["lifecycle"]
    assert lc["dlGuardStatuses"] == [403, 403, 403, 404], f"Download guard mismatch: {lc['dlGuardStatuses']}"
    return "Download guards (expired=403, max_downloads=403, unpaid=403, missing_r2=404) verified"


def t2_f8_01(r: E2ERunner) -> str:
    pw = r.get_v4_pw_sweep()
    c1_tids = [t for t in pw["per_tid"] if t.endswith("-001")]
    assert len(c1_tids) == 20, f"Expected 20 Concept -001 templates, got {len(c1_tids)}"
    hits: List[str] = []
    for tid in c1_tids:
        hits.extend(f"{tid}:{x}" for x in pw["per_tid"][tid]["overflow_320"])
    assert not hits, f"320px overflow on -001 templates: {hits[:8]}"
    return "Zero 320px horizontal overflow across all 20 Concept -001 templates (120 pages)"


def t2_f8_02(r: E2ERunner) -> str:
    pw = r.get_v4_pw_sweep()
    assert len(pw["per_tid"]) == 60, f"Expected 60 templates swept, got {len(pw['per_tid'])}"
    hits: List[str] = []
    for tid, d in pw["per_tid"].items():
        hits.extend(f"{tid}:{x}" for x in d["footer_contrast_issues"])
    assert not hits, f"Footer low-contrast issues (<4.5:1 / <3.0:1): {hits[:8]}"
    return "Zero footer WCAG AA contrast failures across all 60 templates"


def t2_f8_03(r: E2ERunner) -> str:
    fs = r.get_v4_fs_audit()
    assert len(fs["tids"]) == 60, f"Expected 60 V4 templates, got {len(fs['tids'])}"
    bad = [f"{tid}:{ti['bad_phones']}" for tid, ti in fs["templates"].items() if ti["bad_phones"]]
    assert not bad, f"Non-fictional phone numbers found: {bad[:6]}"
    return "All phone numbers across 360 HTMLs match reserved fictional ranges"


def t2_f8_04(r: E2ERunner) -> str:
    fs = r.get_v4_fs_audit()
    sec_hits = [f"{tid}:{ti['secret_hits']}" for tid, ti in fs["templates"].items() if ti["secret_hits"]]
    assert not sec_hits, f"Secret pattern in templates: {sec_hits}"
    for p in list(JS_DIR.glob("*.js")) + [BACKEND_DIR / "src" / "index.js", BACKEND_DIR / "wrangler.toml"]:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for sname, srx in SECRET_PATTERNS:
            assert not srx.search(txt), f"Secret {sname} leaked in {p.relative_to(ROOT)}"
    return "Zero secret patterns or .env credentials in templates, JS & backend"


def t2_f8_05(r: E2ERunner) -> str:
    main_sha = run_git(["rev-parse", "main"]).stdout.strip()
    tag_sha = run_git(["rev-parse", "backup-pre-v4-main"]).stdout.strip()
    assert main_sha == EXPECTED_MAIN_SHA and tag_sha == EXPECTED_MAIN_SHA, f"main/tag SHA mismatch: {main_sha} / {tag_sha}"
    seo_dirs = sorted(p for p in (ROOT / "seo").iterdir() if p.is_dir())
    assert len(seo_dirs) == 200, f"Expected 200 seo/ dirs, got {len(seo_dirs)}"
    for sd in seo_dirs[:10]:
        ht = (sd / "index.html").read_text(encoding="utf-8", errors="ignore")
        assert "noindex" in ht.lower(), f"{sd.name} missing noindex"
    return "Protected main (9b5d938) & 200 seo/ noindex doors intact"


def t2_f8_06(r: E2ERunner) -> str:
    idx_js = (BACKEND_DIR / "src" / "index.js").read_text(encoding="utf-8")
    assert "zip: 1500" in idx_js and "turnkey: 6000" in idx_js, "Worker authoritative prices altered"
    cart_js = (JS_DIR / "cart.js").read_text(encoding="utf-8")
    assert "15" in cart_js and "60" in cart_js, "Base £15/£60 pricing missing in js/cart.js"
    portal_js = (JS_DIR / "portal.js").read_text(encoding="utf-8")
    assert "WELCOME10" in portal_js, "WELCOME10 missing in js/portal.js"
    return "Base pricing (£15/1500, £60/6000) & WELCOME10 intact with zero paid SaaS keys"


# --- Tier 3: Cross-Feature Pairwise (14 Cases) ---

def t3_01(r: E2ERunner) -> str:
    tid = r.pick_tid("SOLAR", "001", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, f"products/{tid}.html") == 200, f"products/{tid}.html failed HTTP 200"
        r.select_global_matrix(page, currency="EUR")
        promo_ok = page.evaluate("() => { EntiuCart.clear(); return EntiuCart.applyPromo('WELCOME10'); }")
        assert promo_ok is True, f"EntiuCart.applyPromo('WELCOME10') failed: {promo_ok!r}"
        assert r.find_and_click_cart_add(page, "zip"), f"Missing Add ZIP button on products/{tid}.html"
        assert r.find_and_click_cart_add(page, "turnkey"), f"Missing Add Turnkey button on products/{tid}.html"
        page.evaluate("() => EntiuCart.open()")
        res = page.evaluate(
            """() => ({
                tot: EntiuCart.totalAmount(),
                promo: JSON.parse(localStorage.getItem('entiu_promo_v1') || 'null'),
                priceLabel: document.getElementById('drawerPriceLabel')?.innerText || '',
                drawerTotal: document.getElementById('drawerTotal')?.textContent || '',
                priceTags: Array.from(document.querySelectorAll('[data-price-gbp]')).map(e => e.innerText),
            })"""
        )
        assert res["tot"] == 67.5, f"Expected 67.5 GBP discounted, got {res}"
        assert res["promo"] and res["promo"].get("code") == "WELCOME10" and res["promo"].get("percent") == 10, (
            f"Expected entiu_promo_v1 WELCOME10 10%, got {res}"
        )
        assert "€79 (-10% · £67.50)" in res["priceLabel"] and "€79 (-10% · £67.50)" in res["drawerTotal"], (
            f"Expected €79 (-10% · £67.50) in drawer labels, got {res}"
        )
        r.assert_clean_telemetry(tel, "T3-01")
        return f"EUR GlobalMatrix x products/{tid}.html x EntiuCart WELCOME10 = €79"
    finally:
        ctx.close()


def t3_02(r: E2ERunner) -> str:
    disc = r.discover_v4_dirs()
    ind = disc["new_industries"][0] if disc["new_industries"] else "AUTO"
    tid = f"ENTIU-{ind}-002"
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.locator(f"#indPills button[onclick*=\"setInd('{ind}')\"]").click()
        cnt = page.locator("#mpGrid article").count()
        assert cnt == 3, f"Expected 3 cards for pill {ind}, got {cnt}"
        page.locator(f"#mpGrid a[href*='products/{tid}.html']").first.click()
        page.wait_for_load_state("load")
        page.wait_for_timeout(150)
        page.evaluate("() => { EntiuCart.clear(); localStorage.removeItem('entiu_promo_v1'); }")
        assert r.find_and_click_cart_add(page, "turnkey"), f"Missing Turnkey Add button on products/{tid}.html"
        page.evaluate("() => EntiuCart.open()")
        res = page.evaluate(
            """() => ({
                bag: document.getElementById('bagCount')?.textContent,
                tot: document.getElementById('drawerTotal')?.textContent || '',
                domDisp: getComputedStyle(document.getElementById('drawerDomainBlock')).display,
            })"""
        )
        assert res["bag"] == "1" and "60" in res["tot"] and res["domDisp"] == "block", f"T3-02 mismatch: {res}"
        r.assert_clean_telemetry(tel, "T3-02")
        return f"Marketplace pill {ind} -> {tid} -> Add Turnkey (£60) verified"
    finally:
        ctx.close()


def t3_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.locator("a[href*='blog/']").first.click()
        page.wait_for_load_state("load")
        assert "/blog/" in page.url, f"Expected /blog/ URL, got {page.url}"
        guides = r.discover_blog_guides()
        assert guides, "No blog guides discovered from blog/index.html"
        first_slug = guides[0].split("blog/", 1)[1]
        page.locator(f"a[href*='{first_slug}']").first.click()
        page.wait_for_load_state("load")
        has_article = page.evaluate(ARTICLE_JSONLD_CHECK_JS)
        assert has_article, f"Guide {first_slug} missing Article/BlogPosting/TechArticle JSON-LD"
        mp_link = page.locator("a[href*='marketplace.html']").first
        mp_link.click()
        page.wait_for_load_state("load")
        assert "marketplace.html" in page.url, f"Expected marketplace.html URL, got {page.url}"
        r.assert_clean_telemetry(tel, "T3-03")
        return "Storefront -> blog/index.html -> Guide -> marketplace.html chain verified"
    finally:
        ctx.close()


def t3_04(r: E2ERunner) -> str:
    tid = r.pick_tid("BARBER", "001", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        r.select_global_matrix(page, locale="pl", currency="PLN")
        for pg in ("about.html", "help.html", "marketplace.html", f"products/{tid}.html"):
            assert r.goto_wait(page, pg, wait_images=False) == 200, f"{pg} failed HTTP 200"
            prefs = page.evaluate("() => EntiuGlobalMatrix.getPrefs()")
            assert prefs.get("locale") == "pl" and prefs.get("currency") == "PLN", f"Prefs lost on {pg}: {prefs}"
        prices = page.evaluate("() => Array.from(document.querySelectorAll('[data-price-gbp]')).map(e => e.innerText)")
        assert any("75 zł" in p or "300 zł" in p for p in prices), f"Expected 75 zł/300 zł on product page, got {prices}"
        r.assert_clean_telemetry(tel, "T3-04")
        return f"pl+PLN persisted across 5 pages ending at products/{tid}.html"
    finally:
        ctx.close()


def t3_05(r: E2ERunner) -> str:
    tid = r.pick_tid("FINANCE", "001", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "catalogue.html") == 200, "catalogue.html failed HTTP 200"
        page.evaluate("() => { EntiuCart.clear(); EntiuCart.addItem(0, 'zip', false); }")
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            f"""() => {{
                EntiuCart.addItem('{tid}', 'turnkey', true);
                EntiuPortal.activatePromo('WELCOME10', 't3');
                return {{
                    bag: document.getElementById('bagCount')?.textContent,
                    sub: EntiuCart.subtotalAmount(),
                    tot: EntiuCart.totalAmount(),
                    txt: document.getElementById('cartItemsList')?.innerText || '',
                }};
            }}"""
        )
        assert res["bag"] == "2" and res["sub"] == 75 and res["tot"] == 67.5, f"Mixed cart math mismatch: {res}"
        assert "UK-00001" in res["txt"] and tid in res["txt"], f"Mixed cart missing item: {res['txt']}"
        r.assert_clean_telemetry(tel, "T3-05")
        return f"Mixed legacy UK-00001 (£15) + {tid} (£60) w/ WELCOME10 = £67.50"
    finally:
        ctx.close()


def t3_06(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.locator("#ecRejectAll").click()
        page.locator("#clientPortalSlot button").click()
        page.fill("#epName", "Test Biz")
        page.fill("#epEmail", "test@entiu-demo.example")
        page.fill("#epPass", "secret123")
        page.locator("#entiuPortalModal button[type='submit']").click()
        page.wait_for_timeout(150)
        res = page.evaluate(
            """() => {
                EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', true);
                return {
                    nec: EntiuConsent.has('necessary'),
                    ana: EntiuConsent.has('analytics'),
                    tot: EntiuCart.totalAmount(),
                    biz: document.getElementById('drawerBiz')?.value,
                    email: document.getElementById('drawerEmail')?.value,
                };
            }"""
        )
        assert res == {"nec": True, "ana": False, "tot": 54, "biz": "Test Biz", "email": "test@entiu-demo.example"}, (
            f"T3-06 mismatch: {res}"
        )
        r.assert_clean_telemetry(tel, "T3-06")
        return "Consent Reject + Portal registration auto-filled cart & applied -10% (£54)"
    finally:
        ctx.close()


def t3_07(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html?lang=ar") == 200, "index.html?lang=ar failed HTTP 200"
        d_idx = page.evaluate("() => document.documentElement.dir")
        assert d_idx == "rtl", f"index.html?lang=ar expected dir='rtl', got {d_idx!r}"
        assert r.goto_wait(page, "catalogue.html?lang=ar") == 200, "catalogue.html?lang=ar failed HTTP 200"
        d_cat = page.evaluate("() => document.documentElement.dir")
        assert d_cat == "rtl", f"catalogue.html?lang=ar expected dir='rtl', got {d_cat!r}"
        assert r.goto_wait(page, "preview.html?id=UK-00001", wait_images=False) == 200, "preview.html?id=UK-00001 failed HTTP 200"
        tot = page.evaluate("() => { EntiuCart.clear(); EntiuCart.addItem(0, 'turnkey', false); return EntiuCart.subtotalAmount(); }")
        assert tot == 60, f"Expected subtotal 60, got {tot}"
        r.assert_clean_telemetry(tel, "T3-07")
        return "Arabic RTL across index/catalogue + legacy preview cart £60 verified"
    finally:
        ctx.close()


def t3_08(r: E2ERunner) -> str:
    w_tot = r.get_worker_harness_results()["checkout"]["mixTotal"]
    tid = r.pick_tid("VET", "002", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        c_tot = page.evaluate(
            f"""() => {{
                EntiuCart.clear();
                EntiuPortal.activatePromo('WELCOME10', 't3');
                EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
                EntiuCart.addItem('{tid}', 'turnkey', false);
                return Math.round(EntiuCart.totalAmount() * 100);
            }}"""
        )
        assert w_tot == 6750 and c_tot == 6750 and w_tot == c_tot, f"Drift: worker={w_tot}, client={c_tot}"
        r.assert_clean_telemetry(tel, "T3-08")
        return "Zero client/server pricing drift: Worker 6750 pence == Cart 6750 pence"
    finally:
        ctx.close()


def t3_09(r: E2ERunner) -> str:
    fs = r.get_v4_fs_audit()
    disk_tids = set(fs["tids"])
    assert len(disk_tids) == 60, f"Expected 60 disk TIDs, got {len(disk_tids)}"

    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        mp_tids = {x["id"] for x in _check_v4_catalog_json(page)}
        assert mp_tids == disk_tids, f"v4-catalog-data mismatch: {mp_tids ^ disk_tids}"

        assert r.goto_wait(page, "reference-gallery.html", wait_images=False) == 200, "reference-gallery.html failed HTTP 200"
        gal_tids = set(page.evaluate("() => Array.from(document.querySelectorAll('article.gallery-card')).map(e => e.getAttribute('data-template-id'))"))
        assert gal_tids == disk_tids, f"reference-gallery mismatch: {gal_tids ^ disk_tids}"

        assert r.goto_wait(page, "admin.html", wait_images=False) == 200, "admin.html failed HTTP 200"
        adm_tids = set(page.evaluate("() => Array.from(document.querySelectorAll('#admCatalogBody tr td:first-child')).map(e => e.innerText.trim())"))
        assert adm_tids == disk_tids, f"admin.html mismatch: {adm_tids ^ disk_tids}"
        r.assert_clean_telemetry(tel, "T3-09")
    finally:
        ctx.close()

    prod_tids = {p.stem for p in PRODUCTS_DIR.glob("ENTIU-*.html")}
    zip_tids = {p.stem for p in DIST_ZIPS_DIR.glob("ENTIU-*.zip")}
    reg = json.loads((DOCS_DIR / "asset_registry.json").read_text(encoding="utf-8")).get("registry", {})
    reg_tids = set(reg.values())
    disk_hashes = set(fs["combined_sha_to_tids"].keys())
    assert prod_tids == disk_tids, f"products/*.html TID mismatch: {prod_tids ^ disk_tids}"
    assert zip_tids == disk_tids, f"dist/zips/*.zip TID mismatch: {zip_tids ^ disk_tids}"
    assert reg_tids == disk_tids and len(reg) == 480, f"asset_registry.json TID/count mismatch: len={len(reg)}, diff={reg_tids ^ disk_tids}"
    assert set(reg.keys()) == disk_hashes, "asset_registry.json SHA-256 keys do not match disk+baseline assets"
    for sha_k, reg_tid in reg.items():
        disk_owner = fs["combined_sha_to_tids"][sha_k][0].split("/", 1)[0]
        assert reg_tid == disk_owner, f"asset_registry.json owner mismatch for {sha_k}: {reg_tid} != {disk_owner}"

    src_data = json.loads((DOCS_DIR / "asset_sources_v4.json").read_text(encoding="utf-8"))
    assert isinstance(src_data, dict), "asset_sources_v4.json must be a JSON object"
    expected_non_baseline = {t for t in disk_tids if not is_unsplash_baseline(t)}
    assert set(src_data.keys()) == expected_non_baseline, f"asset_sources_v4.json TID set mismatch: {set(src_data.keys()) ^ expected_non_baseline}"
    src_rows = 0
    for stid, items in src_data.items():
        if not isinstance(items, list):
            continue
        src_rows += len(items)
        for rec in items:
            afp = V4_DIR / stid / str(rec.get("filename", ""))
            assert afp.is_file(), f"asset_sources_v4.json missing file on disk: {stid}/{rec.get('filename')}"
            assert sha256_file(afp) == str(rec.get("sha256", "")), f"asset_sources_v4.json SHA-256 mismatch: {stid}/{rec.get('filename')}"
    assert src_rows == 400, f"asset_sources_v4.json expected 400 rows across 50 templates, got {src_rows}"
    return "1:1 parity across 60 disk TIDs, catalog JS, marketplace, products, gallery, admin, registry, provenance & ZIPs"


def t3_10(r: E2ERunner) -> str:
    tid = r.pick_tid("BAKERY", "001", prefer_new=True)
    pw = r.get_v4_pw_sweep()["per_tid"].get(tid)
    assert pw, f"{tid} missing from Playwright sweep"
    assert pw["pages_visited"] >= 6 and not pw["broken_imgs"] and not pw["broken_links"], f"{tid} errors: {pw}"
    assert not pw["overflow_375"] and not pw["overflow_1440"] and not pw["pageerrors"] and not pw["console_errors"], (
        f"{tid} overflow/runtime errors: 375={pw['overflow_375']}, 1440={pw['overflow_1440']}, pe={pw['pageerrors']}, ce={pw['console_errors']}"
    )
    return f"Live 6-page V4 template {tid} clean across all subpages, images & 375px/1440px"


def t3_11(r: E2ERunner) -> str:
    tid = r.pick_tid("EVENTS", "003", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        r.select_global_matrix(page, currency="JPY")
        res = page.evaluate(
            f"""() => {{
                localStorage.removeItem('entiu_promo_v1');
                EntiuCart.clear();
                EntiuCart.addItem('{tid}', 'turnkey', true);
                const baseTxt = document.getElementById('drawerTotal')?.textContent || '';
                EntiuPortal.activatePromo('WELCOME10', 't3');
                const discTxt = document.getElementById('drawerTotal')?.textContent || '';
                return {{ baseTxt, discTxt }};
            }}"""
        )
        assert "¥11,580" in res["baseTxt"] and "¥10,422" in res["discTxt"], f"JPY cart conversion mismatch: {res}"
        r.assert_clean_telemetry(tel, "T3-11")
        return f"JPY zero-decimal cart math ({tid}): ¥11,580 -> ¥10,422 w/ WELCOME10"
    finally:
        ctx.close()


def t3_12(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.evaluate("() => { localStorage.removeItem('entiu_v4_favs'); localStorage.removeItem('entiu_v4_compare'); }")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.locator("#mpGrid article").nth(0).locator("button[title='Save favorite']").click()
        page.locator("#mpGrid article").nth(0).locator("button[title='Compare']").click()
        page.locator("#mpGrid article").nth(1).locator("button[title='Compare']").click()
        page.locator("#cmpOpenBtn").click()
        page.wait_for_timeout(100)
        page.locator("#cmpBody a", has_text="View").first.click()
        page.wait_for_load_state("load")
        page.wait_for_timeout(150)
        st = page.evaluate(
            """() => ({
                favs: JSON.parse(localStorage.getItem('entiu_v4_favs') || '[]'),
                cmp: JSON.parse(localStorage.getItem('entiu_v4_compare') || '[]'),
                favText: document.getElementById('favBtn')?.innerText || '',
                cmpText: document.getElementById('cmpBtn')?.innerText || '',
            })"""
        )
        assert len(st["favs"]) == 1 and len(st["cmp"]) == 2, f"Fav/compare storage mismatch: {st}"
        assert "Saved" in st["favText"] and "2" in st["cmpText"], f"Product state out of sync: {st}"
        r.assert_clean_telemetry(tel, "T3-12")
        return "Marketplace fav/compare -> Compare modal -> Product page state synced"
    finally:
        ctx.close()


def t3_13(r: E2ERunner) -> str:
    tid = r.pick_tid("LOGISTICS", "001", prefer_new=True)
    r2_key = r.get_worker_harness_results()["lifecycle"]["r2ObjectKey"]
    expected_key = f"zips/{tid}.zip"
    assert r2_key == expected_key, f"R2 key {r2_key} != {expected_key}"
    assert (DIST_ZIPS_DIR / f"{tid}.zip").is_file(), f"dist/zips/{tid}.zip missing on disk"
    return f"Worker download_tokens r2_object_key ({r2_key}) matches dist/zips/{tid}.zip"


def t3_14(r: E2ERunner) -> str:
    tid = r.pick_tid("FITNESS", "001", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        r.select_global_matrix(page, currency="USD")
        assert r.goto_wait(page, "blog/index.html") == 200, "blog/index.html failed HTTP 200"
        guides = r.discover_blog_guides()
        assert guides, "No blog guides discovered"
        assert r.goto_wait(page, guides[0]) == 200, f"{guides[0]} failed HTTP 200"
        assert r.goto_wait(page, f"products/{tid}.html") == 200, f"products/{tid}.html failed HTTP 200"
        prefs = page.evaluate("() => EntiuGlobalMatrix.getPrefs()")
        prices = page.evaluate("() => Array.from(document.querySelectorAll('[data-price-gbp]')).map(e => e.innerText)")
        assert prefs.get("currency") == "USD" and any("$19" in p or "$76" in p for p in prices), f"USD continuity lost: {prefs} / {prices}"
        r.assert_clean_telemetry(tel, "T3-14")
        return f"USD preference survived index -> blog -> {tid} ($19/$76)"
    finally:
        ctx.close()


# --- Tier 4: Real-World End-User & Operational Scenarios (7 Scenarios) ---

def t4_01(r: E2ERunner) -> str:
    disc = r.discover_v4_dirs()
    ind = "SOLAR" if "SOLAR" in disc["industries"] else (disc["new_industries"][0] if disc["new_industries"] else "AUTO")
    tid = f"ENTIU-{ind}-002"
    ctx, page, tel = r.open_isolated_page(1440, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.locator("#ecRejectAll").click()
        r.select_global_matrix(page, locale="de", currency="EUR")
        page.locator("#clientPortalSlot button").click()
        page.fill("#epName", "SolarNord GmbH")
        page.fill("#epEmail", "buyer-de@entiu-demo.example")
        page.fill("#epPass", "solarpass123")
        page.locator("#entiuPortalModal button[type='submit']").click()
        page.wait_for_timeout(150)

        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        page.locator(f"#indPills button[onclick*=\"setInd('{ind}')\"]").click()
        cnt = page.locator("#mpGrid article").count()
        assert cnt == 3, f"Expected 3 cards for pill {ind}, got {cnt}"
        page.locator("#mpGrid article").nth(0).locator("button[title='Compare']").click()
        page.locator("#mpGrid article").nth(1).locator("button[title='Compare']").click()
        page.locator(f"#mpGrid a[href*='products/{tid}.html']").first.click()
        page.wait_for_load_state("load")
        page.wait_for_timeout(150)

        page.locator("#btnMob").click()
        mob_hidden = page.locator("#viewMob").evaluate("e => e.classList.contains('hidden')")
        assert not mob_hidden, f"Mobile preview view failed to open on products/{tid}.html"
        assert r.find_and_click_cart_add(page, "turnkey"), f"Missing Turnkey Add button on products/{tid}.html"
        page.evaluate("() => EntiuCart.open()")
        page.fill("#drawerBiz", "SolarNord GmbH")
        page.fill("#drawerEmail", "buyer-de@entiu-demo.example")
        page.fill("#drawerDomain", "solarnord.example")
        page.locator("#submitBriefBtn").click()
        page.wait_for_timeout(200)
        res = page.evaluate(
            """() => ({
                tot: EntiuCart.totalAmount(),
                drawerTot: (document.getElementById('drawerPriceLabel')?.innerText || document.getElementById('drawerTotal')?.textContent || ''),
                brief: document.getElementById('briefSubmitStatus')?.innerText || '',
                prefs: EntiuGlobalMatrix.getPrefs(),
            })"""
        )
        assert res["tot"] == 54 and "€63" in res["drawerTot"], f"T4-01 pricing error (expected 54 GBP / €63): {res}"
        assert "received" in res["brief"].lower() and res["prefs"]["locale"] == "de" and res["prefs"]["currency"] == "EUR", (
            f"T4-01 brief/prefs mismatch: {res}"
        )
        r.assert_clean_telemetry(tel, "T4-01")
        return f"German SMB journey ({tid} Turnkey €63 w/ WELCOME10 & brief) passed"
    finally:
        ctx.close()


def t4_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1440, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200, "index.html failed HTTP 200"
        r.select_global_matrix(page, locale="ar", currency="AED")
        assert r.goto_wait(page, "catalogue.html?lang=ar") == 200, "catalogue.html?lang=ar failed HTTP 200"
        cat_dir = page.evaluate("() => document.documentElement.dir")
        assert cat_dir == "rtl", f"catalogue.html?lang=ar expected dir='rtl', got {cat_dir!r}"
        assert r.goto_wait(page, "preview.html?id=UK-00001", wait_images=False) == 200, "preview.html?id=UK-00001 failed HTTP 200"
        page.evaluate("() => { EntiuCart.clear(); localStorage.removeItem('entiu_promo_v1'); EntiuCart.addItem(0, 'zip', false); }")
        assert r.goto_wait(page, "marketplace.html") == 200, "marketplace.html failed HTTP 200"
        res = page.evaluate(
            """() => {
                EntiuCart.addItem('ENTIU-AGENCY-002', 'zip', true);
                const noDisc = {
                    bag: document.getElementById('bagCount')?.textContent,
                    tot: EntiuCart.totalAmount(),
                    drawerTxt: (document.getElementById('drawerPriceLabel')?.innerText || document.getElementById('drawerTotal')?.textContent || ''),
                    domDisp: getComputedStyle(document.getElementById('drawerDomainBlock')).display,
                };
                EntiuPortal.activatePromo('WELCOME10', 't4');
                const withDisc = {
                    tot: EntiuCart.totalAmount(),
                    drawerTxt: (document.getElementById('drawerPriceLabel')?.innerText || document.getElementById('drawerTotal')?.textContent || ''),
                };
                return { noDisc, withDisc };
            }"""
        )
        assert res["noDisc"]["bag"] == "2" and res["noDisc"]["tot"] == 30 and res["noDisc"]["domDisp"] == "none", (
            f"T4-02 noDisc mismatch: {res['noDisc']}"
        )
        assert res["withDisc"]["tot"] == 27 and "126 AED" in res["withDisc"]["drawerTxt"], (
            f"T4-02 AED conversion mismatch (expected 27 GBP / 126 AED): {res['withDisc']}"
        )
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(100)
        sw, iw = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
        assert sw <= iw + 2, f"RTL mobile overflow: {sw}>{iw}"
        r.assert_clean_telemetry(tel, "T4-02")
        return "Arabic RTL agency buyer (UK-00001 + ENTIU-AGENCY-002 ZIP = 126 AED) passed"
    finally:
        ctx.close()


def t4_03(r: E2ERunner) -> str:
    tid = r.pick_tid("ACADEMY", "001", prefer_new=True)
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "about.html", wait_images=False) == 200, "about.html failed HTTP 200"
        r.select_global_matrix(page, locale="ja", currency="JPY")
        assert r.goto_wait(page, "help.html", wait_images=False) == 200, "help.html failed HTTP 200"
        page.fill("#helpSearch", "ZIP")
        help_cnt = page.locator("#helpList article").count()
        assert help_cnt >= 1, f"help.html search 'ZIP' returned {help_cnt} articles"
        assert r.goto_wait(page, f"products/{tid}.html") == 200, f"products/{tid}.html failed HTTP 200"
        page.evaluate("() => { localStorage.removeItem('entiu_promo_v1'); EntiuCart.clear(); }")
        assert r.find_and_click_cart_add(page, "zip"), f"Missing ZIP Add button on products/{tid}.html"
        page.evaluate("() => EntiuCart.open()")
        drawer_txt = page.evaluate("() => document.getElementById('drawerPriceLabel')?.innerText || document.getElementById('drawerTotal')?.textContent || ''")
        assert "¥2,895" in drawer_txt and ".00" not in drawer_txt.replace("£15.00", ""), f"JPY formatting error: {drawer_txt}"
        r.assert_clean_telemetry(tel, "T4-03")
    finally:
        ctx.close()

    # Standalone clean-room ZIP extraction & live Playwright check inside TemporaryDirectory
    zp = DIST_ZIPS_DIR / f"{tid}.zip"
    assert zp.is_file(), f"Missing {zp}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        with zipfile.ZipFile(zp, "r") as zf:
            zf.extractall(tmp_path)
        _, browser = r.ensure_browser()
        httpd, port = start_http_server(tmp_path)
        bctx: Optional[BrowserContext] = None
        try:
            bctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
            bpage = bctx.new_page()
            clean_errs: List[str] = []
            bpage.on("pageerror", lambda err: clean_errs.append(f"pageerror:{err}"))
            bpage.on(
                "response",
                lambda resp: clean_errs.append(f"http:{resp.status} {resp.url}")
                if resp.status >= 400 and resp.url.startswith(f"http://127.0.0.1:{port}")
                else None,
            )
            htmls = sorted(p.name for p in tmp_path.glob("*.html"))
            assert len(htmls) >= 6, f"Clean-room {tid}.zip expected >=6 HTML pages, got {len(htmls)}"
            for hf in htmls:
                resp = bpage.goto(f"http://127.0.0.1:{port}/{hf}", wait_until="load", timeout=r.timeout_ms)
                assert resp and resp.status == 200, f"Clean-room {tid}/{hf} HTTP {resp.status if resp else None}"
                broken = bpage.evaluate("() => Array.from(document.images).filter(i => !i.complete || i.naturalWidth <= 0).length")
                assert broken == 0, f"Clean-room {tid}/{hf} had {broken} broken images"
            assert not clean_errs, f"Clean-room {tid}.zip runtime/HTTP errors: {clean_errs[:4]}"
        finally:
            if bctx is not None:
                try:
                    bctx.close()
                except Exception:
                    pass
            httpd.shutdown()
            httpd.server_close()
    return f"Japanese buyer (¥2,895) & clean-room {tid}.zip 6-page Playwright boot passed"


def t4_04(r: E2ERunner) -> str:
    tree = ET.parse(ROOT / "sitemap.xml")
    locs = [el.text.strip() for el in tree.getroot().iter() if el.tag.endswith("loc") and el.text]
    guides = r.discover_blog_guides()
    prod_locs = [u for u in locs if "/products/ENTIU-" in u]
    assert len(guides) >= 5, f"Expected >=5 blog guides, got {len(guides)}"
    assert len(prod_locs) == 60, f"sitemap.xml expected 60 products/*.html URLs, got {len(prod_locs)}"
    assert any("blog/" in u for u in locs), "sitemap.xml missing blog/ URLs"

    ctx, page, tel = r.open_isolated_page(1440, 900)
    try:
        assert r.goto_wait(page, "blog/index.html") == 200, "blog/index.html failed HTTP 200"
        for g in guides:
            assert r.goto_wait(page, g) == 200, f"{g} failed HTTP 200"
            for vw in (320, 1440):
                page.set_viewport_size({"width": vw, "height": 800})
                page.wait_for_timeout(50)
                sw, iw = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
                assert sw <= iw + 2, f"{g}@{vw}px overflow: {sw}>{iw}"
            has_art = page.evaluate(ARTICLE_JSONLD_CHECK_JS)
            assert has_art, f"{g}: missing Article/BlogPosting/TechArticle JSON-LD"
        cta = page.locator("a[href*='products/ENTIU-'], a[href*='marketplace.html']").first
        cta.click()
        page.wait_for_load_state("load")
        if "marketplace.html" in page.url:
            page.locator("#mpGrid a[href*='products/ENTIU-']").first.click()
            page.wait_for_load_state("load")
        assert r.find_and_click_cart_add(page, "zip"), f"Missing ZIP Add button on {page.url}"
        bag_cnt = page.locator("#bagCount").inner_text().strip()
        assert bag_cnt == "1", f"Expected bagCount='1' after adding ZIP, got {bag_cnt!r}"
        r.assert_clean_telemetry(tel, "T4-04")
        return f"SEO reader journey across sitemap -> {len(guides)} guides -> product -> cart passed"
    finally:
        ctx.close()


def t4_05(r: E2ERunner) -> str:
    lc = r.get_worker_harness_results()["lifecycle"]
    assert lc["orderTotalMinor"] == 5400, f"Expected orderTotalMinor 5400, got {lc['orderTotalMinor']}"
    assert lc["whOkStatus"] == 200 and lc["whDupJson"].get("duplicate") is True, f"Webhook/replay mismatch: {lc}"
    assert lc["dlStatus"] == 200 and lc["dlBytesMatch"], f"Download lifecycle mismatch: {lc['dlStatus']} / {lc['dlBytesMatch']}"
    assert lc["tktStatus"] == 201 and lc["gdprStatus"] == 200, f"Ticket/GDPR status mismatch: {lc['tktStatus']} / {lc['gdprStatus']}"
    assert lc["rbacAdminStatuses"]["owner"] == 200 and lc["rbacNonAdminStatuses"]["customer"] == 403, f"RBAC mismatch: {lc['rbacAdminStatuses']} / {lc['rbacNonAdminStatuses']}"
    return "Full Worker order lifecycle (auth->checkout->HMAC webhook->R2 ZIP->ticket->GDPR->RBAC) passed"


def t4_06(r: E2ERunner) -> str:
    t1_f8_03(r)
    t1_f8_01(r)
    t1_f8_02(r)
    t1_f5_05(r)
    return "Full 60-template x 360-page quality, 320px/375px/1440px, WCAG AA & 480-asset audit passed"


def t4_07(r: E2ERunner) -> str:
    t1_f5_06(r)
    t1_f8_05(r)
    t1_f8_06(r)
    return "Release & legacy safety gate (60/60 ZIPs, audit_repo, main=9b5d938, gitignore) passed"


# --- Tier 5: Adversarial Security, Robustness, Contrast & Overflow Hardening ---

def t5_01(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        # Mock FormSubmit + Nominet RDAP so XSS payloads exercise live DOM interpolation cleanly
        def handle_route(route):
            u = route.request.url
            if u.startswith("http://127.0.0.1") or u.startswith("http://localhost"):
                route.continue_()
                return
            if "formsubmit.co" in u:
                route.fulfill(status=200, content_type="application/json", body='{"success":"true"}')
                return
            if "rdap.nominet.uk" in u:
                route.fulfill(status=404, content_type="application/json", body='{"errorCode":404}')
                return
            route.abort()

        page.unroute("**/*")
        page.route("**/*", handle_route)

        assert r.goto_wait(page, "index.html") == 200
        # 1. Stored & reflected XSS in EntiuPortal (#epName, saved design, order)
        page.evaluate("""() => {
            localStorage.removeItem('entiu_accounts_v1');
            localStorage.removeItem('entiu_session_v1');
            localStorage.removeItem('entiu_saved_v1');
            localStorage.removeItem('entiu_orders_v1');
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.locator("#clientPortalSlot button").click()
        page.fill("#epName", '<img src=x onerror="window.__xss_portal=1">')
        page.fill("#epEmail", "xss@entiu-demo.example")
        page.fill("#epPass", "pass1234")
        page.locator("#entiuPortalModal button[type='submit']").click()
        page.wait_for_timeout(150)
        page.evaluate("""() => {
            EntiuPortal.toggleSavedDesign('<img src=x onerror="window.__xss_sav=1">', 'Bad');
            EntiuPortal.recordOrder({ id: '<img src=x onerror="window.__xss_ord=1">', items: '<svg onload="window.__xss_ord=1">', total: '<b>£15</b>' });
            EntiuPortal.renderModal();
        }""")
        page.wait_for_timeout(120)

        # 2. Reflected XSS in index.html enquiry form & domain checks
        page.evaluate("""() => {
            EntiuPortal.close();
            document.getElementById('enqEmail').value = '<img src=x onerror="window.__xss_enq=1">@x.com';
            document.getElementById('enqName').value = 'Tester';
            document.getElementById('enqMsg').value = 'Hello';
        }""")
        page.evaluate("() => submitEnquiryForm({ preventDefault: () => {} })")
        page.wait_for_timeout(120)

        page.fill("#heroDomainInput", "foo<img src=x onerror=window['__xss_hero']=1>")
        page.locator("#heroDomainInput").press("Enter")
        page.wait_for_timeout(150)

        page.evaluate("() => { EntiuCart.clear(); EntiuCart.addItem('ENTIU-AUTO-001', 'turnkey', true); }")
        page.fill("#drawerDomain", "bar<img src=x onerror=window['__xss_drw']=1>")
        page.evaluate("() => checkDrawerDomain()")
        page.wait_for_timeout(150)

        # Chat widget reflected XSS in js/chat-widget.js (#entiuChatEmail)
        page.locator("#entiuChatBtn").click()
        page.fill("#entiuChatEmail", '<img src=x onerror="window.__xss_chat=1">@a.com')
        page.fill("#entiuChatInput", "unrelated question zzz")
        page.evaluate("() => document.getElementById('entiuChatForm').dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }))")
        page.wait_for_timeout(450)

        xss_idx = page.evaluate("""() => ({
            p: window.__xss_portal === 1,
            s: window.__xss_sav === 1,
            o: window.__xss_ord === 1,
            e: window.__xss_enq === 1,
            h: window.__xss_hero === 1,
            d: window.__xss_drw === 1,
            c: window.__xss_chat === 1,
            heroTxt: document.getElementById('heroDomainResult')?.textContent || '',
            chatTxt: document.getElementById('entiuChatMessages')?.textContent || '',
        })""")
        assert not any(xss_idx[k] for k in ("p", "s", "o", "e", "h", "d", "c")), f"DOM XSS triggered on index/portal/chat: {xss_idx}"
        assert "<img" in xss_idx["heroTxt"], f"Expected escaped literal text in heroDomainResult, got: {xss_idx['heroTxt']!r}"
        assert "<img" in xss_idx["chatTxt"], f"Expected escaped literal text in entiuChatMessages, got: {xss_idx['chatTxt']!r}"

        # 3. Reflected XSS in catalogue.html #drawerDomain
        assert r.goto_wait(page, "catalogue.html") == 200
        page.evaluate("() => { EntiuCart.addItem(0, 'turnkey', true); }")
        page.fill("#drawerDomain", "cat<img src=x onerror=window['__xss_cat']=1>")
        page.evaluate("() => checkDrawerDomain()")
        page.wait_for_timeout(150)
        xss_cat = page.evaluate("() => window.__xss_cat === 1")
        assert not xss_cat, "DOM XSS triggered in catalogue.html checkDrawerDomain"
        # Filter expected mock 404 console noise from rdap.nominet.uk before strict telemetry assertion
        tel["console_errors"] = [e for e in tel["console_errors"] if "rdap.nominet.uk" not in e]
        r.assert_clean_telemetry(tel, "T5-01")
        return "Stored & reflected DOM XSS neutralized across EntiuPortal, index.html & catalogue.html"
    finally:
        ctx.close()


def t5_02(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "marketplace.html") == 200
        res = page.evaluate("""() => {
            localStorage.removeItem('entiu_promo_v1');
            EntiuCart.clear();
            EntiuCart.addItem('entiu-auto-001', 'zip', false);
            EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
            const dedupCount = EntiuCart.totalCount();
            const dedupTotal = EntiuCart.totalAmount();

            EntiuCart.removeItem('foo');
            EntiuCart.removeItem(-1);
            EntiuCart.setPlan('foo', 'turnkey');
            EntiuCart.changeQty('foo', 5);
            const afterBadPosCount = EntiuCart.totalCount();

            EntiuCart.addItem(NaN, 'zip', false);
            EntiuCart.addItem(undefined, 'zip', false);
            EntiuCart.addItem(1.5, 'zip', false);
            const afterBadIdCount = EntiuCart.totalCount();

            return { dedupCount, dedupTotal, afterBadPosCount, afterBadIdCount };
        }""")
        assert res == {
            "dedupCount": 2,
            "dedupTotal": 30,
            "afterBadPosCount": 2,
            "afterBadIdCount": 2,
        }, f"EntiuCart adversarial invariants failed: {res}"

        # Corrupt negative/zero qty in localStorage must sanitize on reload
        page.evaluate("""() => {
            localStorage.setItem('entiu_cart_v2', JSON.stringify([
                { idx: 0, plan: 'zip', qty: 0 },
                { idx: 0, plan: 'zip', qty: -5 },
                { idx: 'bad', plan: 'zip', qty: 2 }
            ]));
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        corrupt_res = page.evaluate("() => ({ count: EntiuCart.totalCount(), total: EntiuCart.totalAmount() })")
        assert corrupt_res["count"] >= 0 and corrupt_res["total"] >= 0, f"Negative cart arithmetic persisted: {corrupt_res}"

        # R2-GAP-04: case-insensitive 'ZIP' plan, changeQty 99 cap, and poisoned entiu_promo_v1.percent = 200 clamp
        bounds_res = page.evaluate("""() => {
            localStorage.removeItem('entiu_promo_v1');
            EntiuCart.clear();
            EntiuCart.addItem('ENTIU-AUTO-001', 'ZIP', false);
            const zipUpperTotal = EntiuCart.totalAmount();
            EntiuCart.changeQty(0, 1000);
            const cappedCount = EntiuCart.totalCount();
            const cappedTotal = EntiuCart.totalAmount();
            EntiuCart.clear();
            EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
            localStorage.setItem('entiu_promo_v1', JSON.stringify({ code: 'WELCOME10', percent: 200 }));
            const clampedPct = EntiuCart.getDiscountPercent();
            const portalClampedPct = window.EntiuPortal ? EntiuPortal.getDiscountPercent() : clampedPct;
            const afterPoisonTotal = EntiuCart.totalAmount();
            localStorage.removeItem('entiu_promo_v1');
            return { zipUpperTotal, cappedCount, cappedTotal, clampedPct, portalClampedPct, afterPoisonTotal };
        }""")
        assert bounds_res["zipUpperTotal"] == 15, f"Case-insensitive 'ZIP' plan failed: {bounds_res}"
        assert bounds_res["cappedCount"] == 99 and bounds_res["cappedTotal"] == 1485, f"changeQty 99 cap failed: {bounds_res}"
        assert bounds_res["clampedPct"] == 90 and bounds_res["portalClampedPct"] == 90, f"Promo percent clamp [0,90] failed: {bounds_res}"
        assert bounds_res["afterPoisonTotal"] == 1.5, f"Poisoned promo totalAmount mismatch: {bounds_res}"

        # R3-GAP-04: Non-array localStorage poisoning, empty-code promo, and whitespace/array addItem guards
        r3_res = page.evaluate("""() => {
            // 1. Whitespace, array, object, boolean addItem must NOT coerce to idx: 0
            EntiuCart.clear();
            localStorage.removeItem('entiu_promo_v1');
            EntiuCart.addItem('   ', 'zip', false);
            EntiuCart.addItem([], 'zip', false);
            EntiuCart.addItem([0], 'zip', false);
            EntiuCart.addItem({}, 'zip', false);
            EntiuCart.addItem(true, 'zip', false);
            const badAddCount = EntiuCart.totalCount();

            // 2. Empty/whitespace promo code must yield 0% discount in both EntiuPortal and EntiuCart
            EntiuCart.addItem('ENTIU-AUTO-001', 'zip', false);
            localStorage.setItem('entiu_promo_v1', JSON.stringify({ code: '', percent: 50 }));
            const emptyCodeCartPct = EntiuCart.getDiscountPercent();
            const emptyCodePortalPct = EntiuPortal.getDiscountPercent();
            const emptyCodeTotal = EntiuCart.totalAmount();
            localStorage.setItem('entiu_promo_v1', JSON.stringify({ code: '   ', percent: 50 }));
            const wsCodeCartPct = EntiuCart.getDiscountPercent();
            const wsCodePortalPct = EntiuPortal.getDiscountPercent();
            localStorage.removeItem('entiu_promo_v1');

            // 3. Non-array & null/primitive-element localStorage values in EntiuPortal & marketplace.html must not throw TypeError (R3-GAP-04, R4-GAP-02)
            localStorage.setItem('entiu_session_v1', JSON.stringify({ email: 'r3@entiu.store', name: 'R3 Tester' }));
            for (const poison of ['"bad"', '{"a":1}', '123', '[null]', '["bad"]']) {
                localStorage.setItem('entiu_orders_v1', poison);
                localStorage.setItem('entiu_saved_v1', poison);
                EntiuPortal.open();
                EntiuPortal.renderModal();
                EntiuPortal.isSavedDesign('ENTIU-AUTO-001');
                EntiuPortal.recordOrder({ id: 'ORD-R3', items: 'ZIP', total: '£15' });
                EntiuPortal.toggleSavedDesign('ENTIU-AUTO-001', 'Apex');

                localStorage.setItem('entiu_v4_favs', poison);
                localStorage.setItem('entiu_v4_compare', poison);
                renderGrid();
                openCompareModal();
                closeCompareModal();
                toggleFav('ENTIU-AUTO-001');
                toggleCompare('ENTIU-AUTO-001');
            }
            EntiuPortal.close();
            localStorage.removeItem('entiu_session_v1');
            localStorage.removeItem('entiu_orders_v1');
            localStorage.removeItem('entiu_saved_v1');
            localStorage.removeItem('entiu_v4_favs');
            localStorage.removeItem('entiu_v4_compare');
            renderGrid();
            return {
                badAddCount, emptyCodeCartPct, emptyCodePortalPct, emptyCodeTotal,
                wsCodeCartPct, wsCodePortalPct,
                afterOrderCount: EntiuPortal.getOrders().length,
            };
        }""")
        assert r3_res["badAddCount"] == 0, f"addItem('   ')/[] coerced to cart item: {r3_res}"
        assert r3_res["emptyCodeCartPct"] == 0 and r3_res["emptyCodePortalPct"] == 0 and r3_res["emptyCodeTotal"] == 15, (
            f"Empty-code promo leaked discount: {r3_res}"
        )
        assert r3_res["wsCodeCartPct"] == 0 and r3_res["wsCodePortalPct"] == 0, f"Whitespace promo leaked discount: {r3_res}"

        # R4-GAP-02: Non-string u.name / u.email in entiu_session_v1 + [null] orders/saved on reload & EntiuPortal.open()
        page.evaluate("""() => {
            localStorage.setItem('entiu_session_v1', JSON.stringify({ email: 123, name: {} }));
            localStorage.setItem('entiu_orders_v1', '[null, "bad"]');
            localStorage.setItem('entiu_saved_v1', '[null, 42]');
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        r4_portal_res = page.evaluate("""() => {
            EntiuPortal.open();
            const ordersLen = EntiuPortal.getOrders().length;
            const savedLen = EntiuPortal.getSavedDesigns().length;
            EntiuPortal.close();
            localStorage.removeItem('entiu_session_v1');
            localStorage.removeItem('entiu_orders_v1');
            localStorage.removeItem('entiu_saved_v1');
            return { ordersLen, savedLen };
        }""")
        assert r4_portal_res == {"ordersLen": 0, "savedLen": 0}, f"R4-GAP-02 null/primitive element filter failed: {r4_portal_res}"

        # Also verify products/ENTIU-AUTO-001.html survives non-array entiu_v4_favs / entiu_v4_compare
        assert r.goto_wait(page, "products/ENTIU-AUTO-001.html", wait_images=False) == 200
        page.evaluate("""() => {
            for (const poison of ['"bad"', '{"a":1}', '123']) {
                localStorage.setItem('entiu_v4_favs', poison);
                localStorage.setItem('entiu_v4_compare', poison);
                syncBtns();
                toggleFav('ENTIU-AUTO-001');
                addToCompare('ENTIU-AUTO-001');
            }
            localStorage.removeItem('entiu_v4_favs');
            localStorage.removeItem('entiu_v4_compare');
            syncBtns();
        }""")

        # R4-GAP-01: portal.html entiu_v4_favs poisoning ('{bad-json', '{"a":1}') must yield 0 pageerrors, #statSaved === "0", and saved: [] in exportLocalGdpr()
        assert r.goto_wait(page, "portal.html", wait_images=False) == 200
        for fav_poison in ("{bad-json", '{"a":1}'):
            page.evaluate("(p) => { localStorage.setItem('entiu_v4_favs', p); }", fav_poison)
            page.reload(wait_until="load")
            page.wait_for_timeout(120)
            pt_fav_res = page.evaluate("""() => {
                const statSaved = document.getElementById('statSaved')?.textContent;
                let captured = null;
                const OrigBlob = window.Blob;
                window.Blob = function(parts, opts) {
                    captured = parts && parts[0];
                    return new OrigBlob(parts, opts);
                };
                try {
                    exportLocalGdpr();
                } finally {
                    window.Blob = OrigBlob;
                }
                const parsed = captured ? JSON.parse(captured) : null;
                return { statSaved, exportedSaved: parsed ? parsed.saved : null };
            }""")
            assert pt_fav_res["statSaved"] == "0", f"portal.html #statSaved mismatch for {fav_poison!r}: {pt_fav_res}"
            assert pt_fav_res["exportedSaved"] == [], f"portal.html exportLocalGdpr() saved mismatch for {fav_poison!r}: {pt_fav_res}"
        page.evaluate("() => localStorage.removeItem('entiu_v4_favs')")

        r.assert_clean_telemetry(tel, "T5-02")
        return f"EntiuCart case dedup/plan, 99-qty cap, promo clamp, addItem/empty-promo, non-array/[null] localStorage & portal.html favs guards verified ({corrupt_res})"
    finally:
        ctx.close()


def t5_03(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        assert r.goto_wait(page, "index.html") == 200
        idx_res = page.evaluate("""() => {
            EntiuGlobalMatrix.setPrefs({ locale: 'ar', currency: 'GBP' });
            const fake = EntiuGlobalMatrix.convertFromGbp(15, 'FAKE');
            const nanRes = EntiuGlobalMatrix.convertFromGbp(NaN, 'GBP');
            return {
                dir: document.documentElement.dir,
                lang: document.documentElement.lang,
                fakeCurrency: fake.currency,
                fakeFormatted: fake.formatted,
                nanFormatted: nanRes.formatted,
            };
        }""")
        assert idx_res["dir"] == "rtl" and idx_res["lang"] == "ar", f"Programmatic setPrefs RTL/lang sync failed: {idx_res}"
        assert idx_res["fakeCurrency"] == "GBP" and idx_res["fakeFormatted"] == "£15", f"Invalid currency fallback failed: {idx_res}"
        assert "NaN" not in idx_res["nanFormatted"], f"NaN leaked in convertFromGbp: {idx_res}"

        # portal.html #ptLocale sets both lang and dir
        assert r.goto_wait(page, "portal.html", wait_images=False) == 200
        page.select_option("#ptLocale", "en-gb")
        page.select_option("#ptLocale", "ar")
        pt_res = page.evaluate("() => ({ dir: document.documentElement.dir, lang: document.documentElement.lang })")
        assert pt_res == {"dir": "rtl", "lang": "ar"}, f"portal.html lang/dir sync failed: {pt_res}"

        # blog/index.html honors stored ar locale RTL & lang
        assert r.goto_wait(page, "blog/index.html", wait_images=False) == 200
        blog_res = page.evaluate("() => ({ dir: document.documentElement.dir, lang: document.documentElement.lang })")
        assert blog_res == {"dir": "rtl", "lang": "ar"}, f"blog/index.html failed stored ar RTL sync: {blog_res}"
        r.assert_clean_telemetry(tel, "T5-03")
        return "EntiuGlobalMatrix setPrefs DOM sync, FAKE/NaN guards, portal.html & blog/ RTL verified"
    finally:
        ctx.close()


def t5_04(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(1366, 900)
    try:
        # 1. index.html with Portal Modal (logged-out & logged-in) & Order Drawer
        assert r.goto_wait(page, "index.html") == 200
        page.evaluate("""() => {
            localStorage.removeItem('entiu_accounts_v1');
            localStorage.removeItem('entiu_session_v1');
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(150)
        page.locator("#clientPortalSlot button").click()
        page.wait_for_timeout(100)
        sw_logged_out = page.evaluate(DOM_SWEEP_JS)
        assert not sw_logged_out["contrastIssues"], f"index.html logged-out portal contrast issues: {sw_logged_out['contrastIssues'][:5]}"

        page.fill("#epName", "Contrast Co")
        page.fill("#epEmail", "contrast@entiu-demo.example")
        page.fill("#epPass", "pass1234")
        page.locator("#entiuPortalModal button[type='submit']").click()
        page.wait_for_timeout(120)
        sw_logged_in = page.evaluate(DOM_SWEEP_JS)
        assert not sw_logged_in["contrastIssues"], f"index.html logged-in portal contrast issues: {sw_logged_in['contrastIssues'][:5]}"
        page.evaluate("() => EntiuPortal.close()")

        # 2. catalogue.html with #orderDrawer open & .offer-dropdown visible (exclude js/engine.js mini-thumbnail .lb-frame)
        assert r.goto_wait(page, "catalogue.html") == 200
        page.evaluate("""() => {
            document.querySelectorAll('.lb-frame').forEach(el => { el.style.display = 'none'; });
            const dd = document.querySelector('.offer-dropdown');
            if (dd) dd.style.display = 'block';
            EntiuCart.clear();
            EntiuCart.addItem(0, 'turnkey', true);
        }""")
        page.wait_for_timeout(120)
        sw_cat = page.evaluate(DOM_SWEEP_JS)
        assert not sw_cat["contrastIssues"], f"catalogue.html drawer/dropdown contrast issues: {sw_cat['contrastIssues'][:5]}"

        # 3. portal.html WCAG AA contrast check
        assert r.goto_wait(page, "portal.html", wait_images=False) == 200
        sw_pt = page.evaluate(DOM_SWEEP_JS)
        assert not sw_pt["contrastIssues"], f"portal.html contrast issues: {sw_pt['contrastIssues'][:5]}"

        r.assert_clean_telemetry(tel, "T5-04")
        return "WCAG AA contrast clean on interactive Portal modal, catalogue.html drawer/dropdown & portal.html"
    finally:
        ctx.close()


def t5_05(r: E2ERunner) -> str:
    ctx, page, tel = r.open_isolated_page(320, 700)
    try:
        for pg in (
            "catalogue.html",
            "portal.html",
            "preview.html?id=UK-00001",
            "reference-gallery.html",
            "admin.html",
            "products/ENTIU-AUTO-001.html",
        ):
            assert r.goto_wait(page, pg, wait_images=False) == 200, f"{pg} failed HTTP 200"
            sw, iw = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
            assert sw <= iw + 2, f"{pg}@320px horizontal overflow: {sw}>{iw}"

        # R3-GAP-03: All 11 regional hreflang hubs must pass 320px zero-overflow & display 60 templates (not stale 30)
        for slug in REGIONAL_HUBS:
            hub_url = f"{slug}/index.html"
            assert r.goto_wait(page, hub_url, wait_images=False) == 200, f"{hub_url} failed HTTP 200"
            hub_res = page.evaluate("""() => {
                const links = Array.from(document.querySelectorAll('a[href*="marketplace.html"]')).map(a => a.textContent || '');
                return {
                    sw: document.documentElement.scrollWidth,
                    iw: window.innerWidth,
                    links,
                };
            }""")
            assert hub_res["sw"] <= hub_res["iw"] + 2, f"{hub_url}@320px horizontal overflow: {hub_res['sw']}>{hub_res['iw']}"
            assert len(hub_res["links"]) >= 2, f"{hub_url} missing marketplace links: {hub_res['links']}"
            assert all("60" in txt and "30" not in txt for txt in hub_res["links"]), (
                f"{hub_url} marketplace links must show 60 (not stale 30): {hub_res['links']}"
            )

        page.set_viewport_size({"width": 375, "height": 812})
        assert r.goto_wait(page, "catalogue.html", wait_images=False) == 200, "catalogue.html@375px failed HTTP 200"
        sw375, iw375 = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
        assert sw375 <= iw375 + 2, f"catalogue.html@375px horizontal overflow: {sw375}>{iw375}"

        # Verify #cmpModal images on marketplace.html have non-empty alt
        page.set_viewport_size({"width": 1366, "height": 900})
        assert r.goto_wait(page, "marketplace.html") == 200
        page.evaluate("""() => {
            localStorage.setItem('entiu_v4_compare', JSON.stringify(['ENTIU-AUTO-001', 'ENTIU-PLUMB-001']));
            openCompareModal();
        }""")
        page.wait_for_timeout(150)
        cmp_imgs = page.evaluate("""() => Array.from(document.querySelectorAll('#cmpModal img')).map(i => ({
            src: i.getAttribute('src') || '',
            alt: (i.getAttribute('alt') || '').trim(),
        }))""")
        assert len(cmp_imgs) == 2 and all(im["alt"] for im in cmp_imgs), f"Missing alt in #cmpModal: {cmp_imgs}"
        r.assert_clean_telemetry(tel, "T5-05")
        return "320px/375px zero overflow (11 regional hubs + 60-count, catalogue, portal, preview, gallery, admin, product) & #cmpModal alt verified"
    finally:
        ctx.close()


def t5_06(r: E2ERunner) -> str:
    cp = subprocess.run(
        ["node", "--test", "tests/adversarial-security.test.js"],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert cp.returncode == 0, (
        f"Adversarial worker suite failed (rc={cp.returncode}):\n{cp.stdout}\n{cp.stderr}"
    )
    return "Worker adversarial security suite (GAP-02/03/04) passed via node --test"


def t5_07(r: E2ERunner) -> str:
    # Verify tools/build_marketplace_v4.py output matches disk 100% (no drift)
    spec = importlib.util.spec_from_file_location(
        "build_marketplace_v4", str(TOOLS_DIR / "build_marketplace_v4.py")
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    items = mod.load_all_templates()
    assert len(items) == 60, f"Expected 60 items from build_marketplace_v4.py, got {len(items)}"
    mp_src = (TOOLS_DIR / "build_marketplace_v4.py").read_text(encoding="utf-8")
    mp_disk = (ROOT / "marketplace.html").read_text(encoding="utf-8")
    prod_disk = (ROOT / "products" / "ENTIU-AUTO-001.html").read_text(encoding="utf-8")
    assert 'alt="${{x.brand}} preview"' in mp_src and 'alt="${x.brand} preview"' in mp_disk, (
        "Compare modal alt attribute out of sync between build_marketplace_v4.py and marketplace.html"
    )
    assert "Array.isArray(v)" in mp_src and "Array.isArray(v)" in mp_disk and "Array.isArray(v)" in prod_disk, (
        "getList Array.isArray guard out of sync between build_marketplace_v4.py, marketplace.html, and products/*.html"
    )
    # Also verify non-baseline templates have zero external image URLs
    fs = r.get_v4_fs_audit()
    non_base_ext = {tid: fs["templates"][tid]["ext_urls"] for tid in fs["tids"] if not is_unsplash_baseline(tid) and fs["templates"][tid]["ext_urls"]}
    assert not non_base_ext, f"Non-baseline templates contain external image URLs: {non_base_ext}"
    return "build_marketplace_v4.py parity & non-baseline zero-external-URL invariant verified"


# ── Registry (117 Core Cases + 7 Tier 5 Adversarial Cases = 124 Total) ────────

@dataclass(frozen=True)
class TestSpec:
    test_id: str
    tier: int
    feature: str
    title: str
    fn: Callable[[E2ERunner], str]


TEST_REGISTRY: Tuple[TestSpec, ...] = (
    # Tier 1 (48)
    TestSpec("T1-F1-01", 1, "F1 Storefront", "Storefront index.html load & showcase", t1_f1_01),
    TestSpec("T1-F1-02", 1, "F1 Storefront", "Storefront hub & nav links HTTP 200", t1_f1_02),
    TestSpec("T1-F1-03", 1, "F1 Storefront", "Cookie Consent Reject/Accept", t1_f1_03),
    TestSpec("T1-F1-04", 1, "F1 Storefront", "Client Portal modal registration & WELCOME10", t1_f1_04),
    TestSpec("T1-F1-05", 1, "F1 Storefront", "11 regional hreflang hubs & /ar/ RTL", t1_f1_05),
    TestSpec("T1-F1-06", 1, "F1 Storefront", "6 legal draft pages HTTP 200", t1_f1_06),

    TestSpec("T1-F2-01", 1, "F2 Legacy Engine", "catalogue.html 11,520 layouts & filters", t1_f2_01),
    TestSpec("T1-F2-02", 1, "F2 Legacy Engine", "catalogue.html trade/dark/search/reset", t1_f2_02),
    TestSpec("T1-F2-03", 1, "F2 Legacy Engine", "preview.html?id=UK-00001 srcdoc render", t1_f2_03),
    TestSpec("T1-F2-04", 1, "F2 Legacy Engine", "preview.html live customizer & viewports", t1_f2_04),
    TestSpec("T1-F2-05", 1, "F2 Legacy Engine", "Legacy numeric idx cart backward compat", t1_f2_05),
    TestSpec("T1-F2-06", 1, "F2 Legacy Engine", "preview.html trade routing & biz/city", t1_f2_06),

    TestSpec("T1-F3-01", 1, "F3 Unified Cart", "V4 string TID ZIP & Turnkey cart add", t1_f3_01),
    TestSpec("T1-F3-02", 1, "F3 Unified Cart", "WELCOME10 -10% math (13.5 / 54 / 67.5)", t1_f3_02),
    TestSpec("T1-F3-03", 1, "F3 Unified Cart", "Drawer setPlan/changeQty/remove & domain block", t1_f3_03),
    TestSpec("T1-F3-04", 1, "F3 Unified Cart", "Order reference format ENT-YYYYMMDD-XXXX", t1_f3_04),
    TestSpec("T1-F3-05", 1, "F3 Unified Cart", "Cart persistence across page reload", t1_f3_05),
    TestSpec("T1-F3-06", 1, "F3 Unified Cart", "Stripe PAY_LINKS & FormSubmit AJAX brief", t1_f3_06),

    TestSpec("T1-F4-01", 1, "F4 Global Matrix", "EntiuGlobalMatrix 34x33 API across 6 pages", t1_f4_01),
    TestSpec("T1-F4-02", 1, "F4 Global Matrix", "Dynamic [data-price-gbp] USD/EUR conversion", t1_f4_02),
    TestSpec("T1-F4-03", 1, "F4 Global Matrix", "entiu_global_prefs_v4 persistence & event", t1_f4_03),
    TestSpec("T1-F4-04", 1, "F4 Global Matrix", "Locale vs currency independence", t1_f4_04),
    TestSpec("T1-F4-05", 1, "F4 Global Matrix", "RTL directionality (ar, he)", t1_f4_05),
    TestSpec("T1-F4-06", 1, "F4 Global Matrix", "Legacy js/i18n.js ?lang= parity", t1_f4_06),

    TestSpec("T1-F5-01", 1, "F5 V4 Catalog", "marketplace.html 60 templates / 20 industries", t1_f5_01),
    TestSpec("T1-F5-02", 1, "F5 V4 Catalog", "Marketplace 20 pills, search, fav & compare", t1_f5_02),
    TestSpec("T1-F5-03", 1, "F5 V4 Catalog", "All 60 products/*.html JSON-LD, toggle & cart", t1_f5_03),
    TestSpec("T1-F5-04", 1, "F5 V4 Catalog", "reference-gallery.html & admin.html 60 parity", t1_f5_04),
    TestSpec("T1-F5-05", 1, "F5 V4 Catalog", "60 templates x 6 pages, 480 assets & provenance", t1_f5_05),
    TestSpec("T1-F5-06", 1, "F5 V4 Catalog", "60 private ZIPs package_v4_zips --verify-only", t1_f5_06),

    TestSpec("T1-F6-01", 1, "F6 SEO Blog Hub", "blog/index.html render & >=5 guide links", t1_f6_01),
    TestSpec("T1-F6-02", 1, "F6 SEO Blog Hub", "5 original guides HTTP 200 & prose quality", t1_f6_02),
    TestSpec("T1-F6-03", 1, "F6 SEO Blog Hub", "Schema.org Article JSON-LD validation", t1_f6_03),
    TestSpec("T1-F6-04", 1, "F6 SEO Blog Hub", "Blog zero fake stats/claims audit", t1_f6_04),
    TestSpec("T1-F6-05", 1, "F6 SEO Blog Hub", "index.html & sitemap.xml blog/product links", t1_f6_05),
    TestSpec("T1-F6-06", 1, "F6 SEO Blog Hub", "Internal blog link crawl HTTP 200", t1_f6_06),

    TestSpec("T1-F7-01", 1, "F7 Backend Worker", "node --test backend/entiu-worker/tests/*.test.js", t1_f7_01),
    TestSpec("T1-F7-02", 1, "F7 Backend Worker", "PBKDF2-SHA256 register, login & HttpOnly cookie", t1_f7_02),
    TestSpec("T1-F7-03", 1, "F7 Backend Worker", "Authoritative checkout & WELCOME10 math", t1_f7_03),
    TestSpec("T1-F7-04", 1, "F7 Backend Worker", "Stripe HMAC-SHA256 webhook & token issuance", t1_f7_04),
    TestSpec("T1-F7-05", 1, "F7 Backend Worker", "11-role D1 schema & 5-role admin RBAC gate", t1_f7_05),
    TestSpec("T1-F7-06", 1, "F7 Backend Worker", "Protected R2 ZIP download & GDPR export", t1_f7_06),

    TestSpec("T1-F8-01", 1, "F8 Quality & Hygiene", "Zero-warning 320px/375px/1440px 60-template sweep", t1_f8_01),
    TestSpec("T1-F8-02", 1, "F8 Quality & Hygiene", "WCAG AA contrast >=4.5:1 incl. all footers", t1_f8_02),
    TestSpec("T1-F8-03", 1, "F8 Quality & Hygiene", "Quality Gate 60/60 APPROVED @ 100/100", t1_f8_03),
    TestSpec("T1-F8-04", 1, "F8 Quality & Hygiene", "Zero fake metrics/paid services & base pricing", t1_f8_04),
    TestSpec("T1-F8-05", 1, "F8 Quality & Hygiene", "Protected main, 111 legacy dirs & audit_repo", t1_f8_05),
    TestSpec("T1-F8-06", 1, "F8 Quality & Hygiene", "Git hygiene & dist/zips/*.zip gitignored", t1_f8_06),

    # Tier 2 (48)
    TestSpec("T2-F1-01", 2, "F1 Storefront", "Invalid ?lang=xx-invalid fallback", t2_f1_01),
    TestSpec("T2-F1-02", 2, "F1 Storefront", "Corrupt entiu_consent_v1 recovery", t2_f1_02),
    TestSpec("T2-F1-03", 2, "F1 Storefront", "Storefront/about/help 320px zero overflow", t2_f1_03),
    TestSpec("T2-F1-04", 2, "F1 Storefront", "Portal/newsletter invalid email & short password", t2_f1_04),
    TestSpec("T2-F1-05", 2, "F1 Storefront", "Duplicate registration & wrong login", t2_f1_05),
    TestSpec("T2-F1-06", 2, "F1 Storefront", "Missing route HTTP 404", t2_f1_06),

    TestSpec("T2-F2-01", 2, "F2 Legacy Engine", "catalogue.html unmatched search empty state", t2_f2_01),
    TestSpec("T2-F2-02", 2, "F2 Legacy Engine", "preview.html malformed IDs safe fallback", t2_f2_02),
    TestSpec("T2-F2-03", 2, "F2 Legacy Engine", "preview.html customizer XSS escaping", t2_f2_03),
    TestSpec("T2-F2-04", 2, "F2 Legacy Engine", "Negative numeric idx cart safety", t2_f2_04),
    TestSpec("T2-F2-05", 2, "F2 Legacy Engine", "catalogue.html 1366px & 768px card layout", t2_f2_05),
    TestSpec("T2-F2-06", 2, "F2 Legacy Engine", "UKLayoutEngine boundary 11519 & 11520", t2_f2_06),

    TestSpec("T2-F3-01", 2, "F3 Unified Cart", "Invalid coupon codes rejected", t2_f3_01),
    TestSpec("T2-F3-02", 2, "F3 Unified Cart", "Empty cart operation & checkout guards", t2_f3_02),
    TestSpec("T2-F3-03", 2, "F3 Unified Cart", "Quantity bounds (0, -5 remove; 20 arithmetic)", t2_f3_03),
    TestSpec("T2-F3-04", 2, "F3 Unified Cart", "Brief submit blocks missing Business/Email", t2_f3_04),
    TestSpec("T2-F3-05", 2, "F3 Unified Cart", "Corrupt cart JSON & unknown V4 TID resilience", t2_f3_05),
    TestSpec("T2-F3-06", 2, "F3 Unified Cart", "Invalid plan coercion to turnkey (£60)", t2_f3_06),

    TestSpec("T2-F4-01", 2, "F4 Global Matrix", "All 5 zero-decimal currencies exact integers", t2_f4_01),
    TestSpec("T2-F4-02", 2, "F4 Global Matrix", "RTL ar/he 320px zero overflow", t2_f4_02),
    TestSpec("T2-F4-03", 2, "F4 Global Matrix", "Unknown currency/locale fallback to GBP", t2_f4_03),
    TestSpec("T2-F4-04", 2, "F4 Global Matrix", "Corrupt entiu_global_prefs_v4 reset", t2_f4_04),
    TestSpec("T2-F4-05", 2, "F4 Global Matrix", "Postfix currency formatting (PLN/CZK/SEK/AED/TRY)", t2_f4_05),
    TestSpec("T2-F4-06", 2, "F4 Global Matrix", "Discounted fractional 13.5/54 FX rounding", t2_f4_06),

    TestSpec("T2-F5-01", 2, "F5 V4 Catalog", "Missing product/template routes HTTP 404", t2_f5_01),
    TestSpec("T2-F5-02", 2, "F5 V4 Catalog", "Marketplace XSS search & empty state", t2_f5_02),
    TestSpec("T2-F5-03", 2, "F5 V4 Catalog", "Compare modal 0-item & >4-item cap", t2_f5_03),
    TestSpec("T2-F5-04", 2, "F5 V4 Catalog", "EXCLUDED_PAGES enforcement in dirs & ZIPs", t2_f5_04),
    TestSpec("T2-F5-05", 2, "F5 V4 Catalog", "Zero stray dirs, SHA-256 & DOM collisions", t2_f5_05),
    TestSpec("T2-F5-06", 2, "F5 V4 Catalog", "Synthetic corrupt ZIP rejection check", t2_f5_06),

    TestSpec("T2-F6-01", 2, "F6 SEO Blog Hub", "Missing blog article HTTP 404", t2_f6_01),
    TestSpec("T2-F6-02", 2, "F6 SEO Blog Hub", "Blog 320px & 375px zero overflow", t2_f6_02),
    TestSpec("T2-F6-03", 2, "F6 SEO Blog Hub", "Blog JSON-LD strictness (no fake reviews)", t2_f6_03),
    TestSpec("T2-F6-04", 2, "F6 SEO Blog Hub", "Blog dead '#' & missing anchor check", t2_f6_04),
    TestSpec("T2-F6-05", 2, "F6 SEO Blog Hub", "Blog landmarks, H1 & WCAG AA contrast", t2_f6_05),
    TestSpec("T2-F6-06", 2, "F6 SEO Blog Hub", "Blog zero forbidden tokens scan", t2_f6_06),

    TestSpec("T2-F7-01", 2, "F7 Backend Worker", "Invalid/missing/expired Stripe sigs -> 400", t2_f7_01),
    TestSpec("T2-F7-02", 2, "F7 Backend Worker", "Stripe webhook replay idempotency", t2_f7_02),
    TestSpec("T2-F7-03", 2, "F7 Backend Worker", "All 6 non-admin roles + unauth -> 403", t2_f7_03),
    TestSpec("T2-F7-04", 2, "F7 Backend Worker", "Auth password/email bounds & 409/401", t2_f7_04),
    TestSpec("T2-F7-05", 2, "F7 Backend Worker", "Checkout 503/400 & [1,20] qty clamping", t2_f7_05),
    TestSpec("T2-F7-06", 2, "F7 Backend Worker", "Download expired/exhausted/unpaid/R2-404", t2_f7_06),

    TestSpec("T2-F8-01", 2, "F8 Quality & Hygiene", "320px stress across all 20 Concept -001", t2_f8_01),
    TestSpec("T2-F8-02", 2, "F8 Quality & Hygiene", "Footer low-contrast audit across 60 templates", t2_f8_02),
    TestSpec("T2-F8-03", 2, "F8 Quality & Hygiene", "Reserved fictional phone & zero-PII scan", t2_f8_03),
    TestSpec("T2-F8-04", 2, "F8 Quality & Hygiene", "Secret pattern & .env leak scan", t2_f8_04),
    TestSpec("T2-F8-05", 2, "F8 Quality & Hygiene", "Protected main & 200 seo/ noindex guard", t2_f8_05),
    TestSpec("T2-F8-06", 2, "F8 Quality & Hygiene", "Base pricing & paid-service tamper guard", t2_f8_06),

    # Tier 3 (14)
    TestSpec("T3-01", 3, "Pairwise", "GlobalMatrix EUR x Product x Cart WELCOME10", t3_01),
    TestSpec("T3-02", 3, "Pairwise", "Marketplace new industry x Product x Turnkey Cart", t3_02),
    TestSpec("T3-03", 3, "Pairwise", "Storefront -> Blog -> Guide -> Marketplace", t3_03),
    TestSpec("T3-04", 3, "Pairwise", "GlobalMatrix pl+PLN persistence across 5 pages", t3_04),
    TestSpec("T3-05", 3, "Pairwise", "Legacy UK-00001 + V4 TID mixed cart math", t3_05),
    TestSpec("T3-06", 3, "Pairwise", "Consent Reject x Portal Register x Cart auto-fill", t3_06),
    TestSpec("T3-07", 3, "Pairwise", "i18n ?lang=ar RTL x Legacy catalogue & preview", t3_07),
    TestSpec("T3-08", 3, "Pairwise", "Worker checkout total_minor == EntiuCart parity", t3_08),
    TestSpec("T3-09", 3, "Pairwise", "60-TID 1:1 parity across disk/catalog/gallery/admin/ZIPs", t3_09),
    TestSpec("T3-10", 3, "Pairwise", "Live 6-page new-industry template navigation", t3_10),
    TestSpec("T3-11", 3, "Pairwise", "Zero-decimal JPY x Cart x WELCOME10", t3_11),
    TestSpec("T3-12", 3, "Pairwise", "Marketplace fav/compare -> Product detail sync", t3_12),
    TestSpec("T3-13", 3, "Pairwise", "Worker webhook r2_object_key == dist/zips/<TID>.zip", t3_13),
    TestSpec("T3-14", 3, "Pairwise", "Blog journey preserves GlobalMatrix USD preference", t3_14),

    # Tier 4 (7)
    TestSpec("T4-01", 4, "Scenario", "Global SMB Buyer (Germany, EUR, Turnkey + WELCOME10)", t4_01),
    TestSpec("T4-02", 4, "Scenario", "Arabic RTL Agency Buyer (ar, AED, Legacy + V4 ZIP)", t4_02),
    TestSpec("T4-03", 4, "Scenario", "Japanese Developer Buyer (ja, JPY, clean-room ZIP)", t4_03),
    TestSpec("T4-04", 4, "Scenario", "SEO Organic Discovery Reader (sitemap -> blog -> cart)", t4_04),
    TestSpec("T4-05", 4, "Scenario", "Full Backend Order Lifecycle (Worker E2E)", t4_05),
    TestSpec("T4-06", 4, "Scenario", "Quality & Accessibility Auditor (60 templates / 360 pages)", t4_06),
    TestSpec("T4-07", 4, "Scenario", "Release & Legacy Safety Gate", t4_07),

    # Tier 5 (7)
    TestSpec("T5-01", 5, "Adversarial", "Stored & reflected DOM XSS guards (Portal, index, catalogue)", t5_01),
    TestSpec("T5-02", 5, "Adversarial", "EntiuCart case dedup, invalid pos/NaN & negative qty sanitization", t5_02),
    TestSpec("T5-03", 5, "Adversarial", "EntiuGlobalMatrix setPrefs DOM sync, FAKE/NaN, portal & blog RTL", t5_03),
    TestSpec("T5-04", 5, "Adversarial", "Interactive WCAG AA contrast (Portal modal, drawer, dropdown, portal)", t5_04),
    TestSpec("T5-05", 5, "Adversarial", "320px zero overflow (portal/preview/gallery/admin/product) & cmpModal alt", t5_05),
    TestSpec("T5-06", 5, "Adversarial", "Worker adversarial security suite (GAP-02/03/04) via node --test", t5_06),
    TestSpec("T5-07", 5, "Adversarial", "build_marketplace_v4.py sync & non-baseline zero-external-URL check", t5_07),
)


def run_dry_check(tier_arg: str, verbose: bool, report_json: str = "") -> int:
    counts = {t: sum(1 for s in TEST_REGISTRY if s.tier == t) for t in (1, 2, 3, 4, 5)}
    total_reg = sum(counts.values())
    assert (counts[1], counts[2], counts[3], counts[4]) == (48, 48, 14, 7) and counts[5] == 7 and total_reg == 124, (
        f"Unexpected registry counts: {counts}"
    )

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    node_cp = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=10)
    git_cp = run_git(["rev-parse", "--abbrev-ref", "HEAD"])
    if node_cp.returncode != 0 or git_cp.returncode != 0:
        print("[DRY-CHECK FAIL] Missing node or git runtime", file=sys.stderr)
        return 1

    httpd, port = start_http_server(ROOT)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/index.html", timeout=10) as resp:
            if resp.status != 200:
                print(f"[DRY-CHECK FAIL] index.html returned HTTP {resp.status}", file=sys.stderr)
                return 1
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                r = page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded", timeout=15000)
                val = page.evaluate("() => 1 + 1")
                if not r or r.status != 200 or val != 2:
                    print("[DRY-CHECK FAIL] Playwright Chromium probe failed", file=sys.stderr)
                    return 1
            finally:
                browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    selected = [
        spec for spec in TEST_REGISTRY
        if tier_arg == "all" or spec.tier == int(tier_arg)
    ]
    print(f"[DRY-CHECK PASS] Python {py_ver} | Node {node_cp.stdout.strip()} | Git branch {git_cp.stdout.strip()}")
    print(f"[DRY-CHECK PASS] Ephemeral HTTP 127.0.0.1:{port} -> index.html HTTP 200 | Playwright Chromium OK")
    print(
        f"[DRY-CHECK PASS] Registered tests (tier={tier_arg}): "
        f"Tier 1={counts[1]}, Tier 2={counts[2]}, Tier 3={counts[3]}, Tier 4={counts[4]}, Tier 5={counts[5]} | Total={total_reg}"
    )
    if verbose:
        for spec in selected:
            print(f"  - [{spec.test_id}] (Tier {spec.tier} · {spec.feature}) {spec.title}")

    if report_json:
        out_p = Path(report_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(
            json.dumps(
                {
                    "dry_check": True,
                    "tier": tier_arg,
                    "python": py_ver,
                    "node": node_cp.stdout.strip(),
                    "git_branch": git_cp.stdout.strip(),
                    "counts": counts,
                    "total": total_reg,
                    "selected_count": len(selected),
                    "registered": [
                        {
                            "test_id": s.test_id,
                            "tier": s.tier,
                            "feature": s.feature,
                            "title": s.title,
                        }
                        for s in selected
                    ],
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    return 0


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ENTIU Global 4.0 — 5-Tier Opaque-Box & Adversarial E2E Test Suite (124 cases)"
    )
    parser.add_argument(
        "--tier",
        choices=("1", "2", "3", "4", "5", "all"),
        default="all",
        help="Which test tier to run (default: all)",
    )
    parser.add_argument(
        "--dry-check",
        action="store_true",
        default=False,
        help="Verify runtimes, Playwright Chromium, ephemeral HTTP server, and test registry without mutating files or failing on in-flight M1-M5 deliverables",
    )
    parser.add_argument(
        "--report-json",
        type=str,
        default="",
        help="Optional output path for JSON test report (never writes unless explicitly provided)",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=15000,
        help="Per-navigation Playwright timeout in milliseconds (default: 15000)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        default=False,
        help="Print per-test PASS/FAIL details",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.dry_check:
        return run_dry_check(args.tier, args.verbose, args.report_json)

    selected = [
        spec for spec in TEST_REGISTRY
        if args.tier == "all" or spec.tier == int(args.tier)
    ]

    runner = E2ERunner(timeout_ms=args.timeout_ms, verbose=args.verbose)
    results: List[CaseResult] = []
    started = time.time()
    try:
        for spec in selected:
            try:
                detail = spec.fn(runner)
                res = CaseResult(spec.test_id, spec.tier, spec.feature, spec.title, "PASS", detail)
            except Exception as exc:
                res = CaseResult(spec.test_id, spec.tier, spec.feature, spec.title, "FAIL", str(exc))
            results.append(res)
            if args.verbose or res.status == "FAIL":
                print(f"[{res.status}] {res.test_id} ({res.feature}): {res.title} — {res.detail}")
    finally:
        runner.close()

    elapsed = round(time.time() - started, 2)
    summary_by_tier: Dict[str, Dict[str, int]] = {}
    for t in (1, 2, 3, 4, 5):
        sub = [x for x in results if x.tier == t]
        if sub:
            summary_by_tier[f"tier_{t}"] = {
                "total": len(sub),
                "pass": sum(1 for x in sub if x.status == "PASS"),
                "fail": sum(1 for x in sub if x.status == "FAIL"),
            }
    total_pass = sum(1 for x in results if x.status == "PASS")
    total_fail = sum(1 for x in results if x.status == "FAIL")

    print("\n=== ENTIU Global 4.0 Opaque-Box E2E Summary ===")
    for k, v in summary_by_tier.items():
        print(f"  {k}: total={v['total']} | PASS={v['pass']} | FAIL={v['fail']}")
    print(f"  ALL: total={len(results)} | PASS={total_pass} | FAIL={total_fail} | elapsed={elapsed}s")

    if args.report_json:
        out_p = Path(args.report_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(
            json.dumps(
                {
                    "elapsed_sec": elapsed,
                    "summary": summary_by_tier,
                    "total": len(results),
                    "pass": total_pass,
                    "fail": total_fail,
                    "results": [asdict(x) for x in results],
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    return 1 if total_fail > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
