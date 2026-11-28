#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Performance Upgrade (Pkt 54):
Generate optimized WebP thumbnails (desktop_1440.webp, max width 960px, quality 82)
for all 60 V4 templates alongside existing PNGs, and switch storefront showcase cards
(index.html, reference-gallery.html, tools/build_marketplace_v4.py) to load WebP.
"""
from __future__ import annotations

import pathlib
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL_DIR = ROOT / "templates" / "v4"


def main() -> None:
    png_total = 0
    webp_total = 0
    count = 0
    for tdir in sorted(TPL_DIR.glob("ENTIU-*")):
        src = tdir / "screenshots" / "desktop_1440.png"
        if not src.is_file():
            continue
        dst = tdir / "screenshots" / "desktop_1440.webp"
        png_total += src.stat().st_size
        with Image.open(src) as im:
            im = im.convert("RGB")
            if im.width > 960:
                new_h = int(im.height * (960 / im.width))
                im = im.resize((960, new_h), Image.Resampling.LANCZOS)
            im.save(dst, format="WEBP", quality=82, method=5)
        webp_total += dst.stat().st_size
        count += 1

    # Switch storefront card image refs from desktop_1440.png -> desktop_1440.webp
    for rel in ("index.html", "reference-gallery.html", "tools/build_marketplace_v4.py"):
        p = ROOT / rel
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            if "desktop_1440.png" in txt:
                p.write_text(txt.replace("desktop_1440.png", "desktop_1440.webp"), encoding="utf-8")

    print(f"WEBP_GENERATED={count} PNG_MB={png_total/1048576:.2f} WEBP_MB={webp_total/1048576:.2f} REDUCTION={100*(1 - webp_total/max(1,png_total)):.1f}%")


if __name__ == "__main__":
    main()
