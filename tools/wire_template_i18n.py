#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Inject js/template-i18n.js into all 360 HTML pages across templates/v4/ENTIU-*.
Idempotent: skips pages that already include template-i18n.js.
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL_DIR = ROOT / "templates" / "v4"
SNIPPET = '<script src="../../../js/template-i18n.js?v=4.2" defer></script>'


def main() -> None:
    updated = 0
    already = 0
    total = 0
    for tdir in sorted(TPL_DIR.glob("ENTIU-*")):
        if not tdir.is_dir():
            continue
        for htmlf in sorted(tdir.glob("*.html")):
            total += 1
            txt = htmlf.read_text(encoding="utf-8", errors="ignore")
            if "template-i18n.js" in txt:
                already += 1
                continue
            if "</body>" in txt:
                txt = txt.replace("</body>", f"  {SNIPPET}\n</body>", 1)
            else:
                txt = txt + f"\n{SNIPPET}\n"
            htmlf.write_text(txt, encoding="utf-8")
            updated += 1
    print(f"WIRED_TEMPLATE_I18N: total={total} updated={updated} already={already}")


if __name__ == "__main__":
    main()
