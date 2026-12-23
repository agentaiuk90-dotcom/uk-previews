#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Extract all unique visible translatable strings from:
  1. All 60 product style subtitles in js/v4-catalog-data.js
  2. All 360 HTML pages across templates/v4/ENTIU-*/*.html

Outputs:
  locales/templates/source.json -> ordered JSON array of unique normalized English strings
                                   (index 0..N: catalog styles first, then 60 index.html pages,
                                   then 300 subpages).
  locales/templates/meta.json   -> extraction metadata (preserving pack counts).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL_DIR = ROOT / "templates" / "v4"
OUT_DIR = ROOT / "locales" / "templates"
OUT_FILE = OUT_DIR / "source.json"


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def is_translatable(s: str) -> bool:
    if not s or len(s) < 2:
        return False
    if not re.search(r"[A-Za-z]{2,}", s):
        return False
    if re.fullmatch(r"(ENTIU-[A-Z0-9-]+|[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|https?://\S+)", s, re.I):
        return False
    if re.fullmatch(r"[\d\s\+\-\.\(\)/:·•£$€¥%,×xX]+", s):
        return False
    if re.fullmatch(r"[\+\d\s\-·•\(\)]+·\s*\S+@\S+.*", s):
        return False
    return True


class VisibleTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.skip_depth = 0
        self.texts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("script", "style", "noscript", "svg"):
            self.skip_depth += 1
            return
        if self.skip_depth > 0:
            return
        for k, v in attrs:
            if k in ("placeholder", "aria-label", "title") and v:
                nv = norm(v)
                if is_translatable(nv):
                    self.texts.append(nv)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript", "svg") and self.skip_depth > 0:
            self.skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.skip_depth > 0:
            return
        ns = norm(data)
        if is_translatable(ns):
            self.texts.append(ns)


def audit_coverage(tdirs: list[pathlib.Path]) -> dict:
    desc_count = 0
    alt_vals: set[str] = set()
    success_msgs: set[str] = set()
    for tdir in tdirs:
        for htmlf in sorted(tdir.glob("*.html")):
            txt = htmlf.read_text(encoding="utf-8", errors="ignore")
            if re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']+)["\']', txt, re.I):
                desc_count += 1
            for m in re.finditer(r'<img\b[^>]*\balt\s*=\s*"([^"]+)"', txt, re.I):
                nv = norm(m.group(1))
                if nv:
                    alt_vals.add(nv)
            for m in re.finditer(r'data-success-msg\s*=\s*"([^"]+)"', txt, re.I):
                nv = norm(m.group(1))
                if nv:
                    success_msgs.add(nv)
    return {
        "meta_descriptions_pages": desc_count,
        "unique_img_alt": len(alt_vals),
        "unique_data_success_msg": len(success_msgs),
    }


def _atomic_write_text(path: pathlib.Path, content: str) -> None:
    import os
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp.write_text(content, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract visible template strings into locales/templates/source.json")
    parser.add_argument("--audit-coverage", action="store_true", help="Also report meta description, img alt, and data-success-msg counts")
    args = parser.parse_args()

    seen: set[str] = set()
    ordered: list[str] = []

    def add(s: str) -> None:
        ns = norm(s)
        if is_translatable(ns) and ns not in seen:
            seen.add(ns)
            ordered.append(ns)

    # 1. Catalog styles & taglines from js/v4-catalog-data.js
    cat_path = ROOT / "js" / "v4-catalog-data.js"
    if cat_path.exists():
        cat_txt = cat_path.read_text(encoding="utf-8")
        for m in re.finditer(r'"style":\s*"([^"]+)"', cat_txt):
            add(m.group(1))
        for m in re.finditer(r'"tagline":\s*"([^"]+)"', cat_txt):
            add(m.group(1))

    styles_end = len(ordered)

    # 2. All 60 index.html files first (highest priority for instant preview!)
    tdirs = sorted(p for p in TPL_DIR.glob("ENTIU-*") if p.is_dir())
    for tdir in tdirs:
        idx_file = tdir / "index.html"
        if idx_file.exists():
            p = VisibleTextExtractor()
            p.feed(idx_file.read_text(encoding="utf-8", errors="ignore"))
            for t in p.texts:
                add(t)

    index_end = len(ordered)

    # 3. All remaining 300 subpages
    for tdir in tdirs:
        for htmlf in sorted(tdir.glob("*.html")):
            if htmlf.name == "index.html":
                continue
            p = VisibleTextExtractor()
            p.feed(htmlf.read_text(encoding="utf-8", errors="ignore"))
            for t in p.texts:
                add(t)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(OUT_FILE, json.dumps(ordered, ensure_ascii=False, separators=(",", ":")))

    meta_path = OUT_DIR / "meta.json"
    existing_meta = {}
    if meta_path.is_file():
        try:
            existing_meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            existing_meta = {}
    meta = dict(existing_meta)
    meta.update({
        "version": "4.2.0",
        "templates": len(tdirs),
        "styles_count": styles_end,
        "index_cumulative": index_end,
        "total_strings": len(ordered),
    })
    _atomic_write_text(meta_path, json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    if args.audit_coverage:
        meta["coverage_audit"] = audit_coverage(tdirs)
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
