#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Replace Tailwind Play CDN (<script src="https://cdn.tailwindcss.com"></script>)
with precompiled static minified CSS (<link rel="stylesheet" href="...css/entiu-tw.min.css?v=4.2" />)
across all active storefront pages, 34 regional hubs, 60 product pages, 18 legal pages, and builders.
"""
from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CDN_RE = re.compile(r'<script\s+src="https://cdn\.tailwindcss\.com"[^>]*></script>', re.I)

ROOT_HTMLS = [
    "index.html", "marketplace.html", "portal.html", "admin.html",
    "about.html", "help.html", "404.html", "500.html", "reference-gallery.html",
]


def swap_file(path: pathlib.Path, prefix: str) -> bool:
    if not path.is_file():
        return False
    txt = path.read_text(encoding="utf-8", errors="ignore")
    if not CDN_RE.search(txt):
        return False
    link_tag = f'<link rel="stylesheet" href="{prefix}css/entiu-tw.min.css?v=4.2" />'
    new_txt = CDN_RE.sub(link_tag, txt)
    path.write_text(new_txt, encoding="utf-8")
    return True


def main() -> None:
    changed = 0
    for name in ROOT_HTMLS:
        if swap_file(ROOT / name, ""):
            changed += 1

    # Subdirectories (depth 1 -> prefix "../")
    manifest = json.loads((ROOT / "locales" / "manifest.json").read_text(encoding="utf-8"))
    hub_dirs = [x["code"] for x in manifest["locales"]] + ["fr", "es"]
    for h in hub_dirs:
        if swap_file(ROOT / h / "index.html", "../"):
            changed += 1

    for sub in ("products", "legal", "blog"):
        d = ROOT / sub
        if d.is_dir():
            for f in sorted(d.glob("*.html")):
                if swap_file(f, "../"):
                    changed += 1

    # Also update generators so future rebuilds emit static CSS
    for gen_name, repl in [
        ("build_legal_drafts.py", '<link rel="stylesheet" href="../css/entiu-tw.min.css?v=4.2" />'),
        ("build_regional_hubs.py", '<link rel="stylesheet" href="../css/entiu-tw.min.css?v=4.2" />'),
    ]:
        gp = ROOT / "tools" / gen_name
        if gp.is_file():
            txt = gp.read_text(encoding="utf-8")
            if CDN_RE.search(txt):
                gp.write_text(CDN_RE.sub(repl, txt), encoding="utf-8")
                changed += 1

    # build_marketplace_v4.py has BOTH depth-1 (products/*.html -> ../) and depth-0 (marketplace/about/help -> "")
    mp = ROOT / "tools" / "build_marketplace_v4.py"
    if mp.is_file():
        txt = mp.read_text(encoding="utf-8")
        # First occurrence is inside build_product_pages (depth 1: ../css/entiu-tw.min.css)
        parts = CDN_RE.split(txt)
        if len(parts) > 1:
            rebuilt = parts[0] + '<link rel="stylesheet" href="../css/entiu-tw.min.css?v=4.2" />'
            for p in parts[1:-1]:
                rebuilt += p + '<link rel="stylesheet" href="css/entiu-tw.min.css?v=4.2" />'
            rebuilt += parts[-1]
            mp.write_text(rebuilt, encoding="utf-8")
            changed += 1

    print(f"SWITCHED_TO_STATIC_TAILWIND: {changed} files updated")


if __name__ == "__main__":
    main()
