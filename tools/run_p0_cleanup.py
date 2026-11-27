"""
ENTIU GLOBAL 4.0 — P0 CLEANUP SCRIPT
1. Adds <meta name="robots" content="noindex, follow" /> to all 200 legacy UK city doorway pages in seo/
   so Google does not penalize entiu.store for duplicate city-swap pages (preserving files & URLs).
2. Removes remaining 'LocalWeb' comment in js/engine.js.
3. Fixes ENTIU-AUTO-001 Syne hero H1 sizing (sm:text-6xl -> sm:text-5xl) so wide letters never touch the hero photo.
4. Rebuilds clean sitemap.xml listing only high-value indexable pages (no doorway duplicates).
"""
import os
import re

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"

# 1. Add noindex to 200 doorway pages in seo/
seo_dir = os.path.join(ROOT, "seo")
updated_seo = 0
if os.path.isdir(seo_dir):
    for d in os.listdir(seo_dir):
        p = os.path.join(seo_dir, d, "index.html")
        if not os.path.isfile(p):
            continue
        txt = open(p, "r", encoding="utf-8", errors="ignore").read()
        if 'content="noindex' not in txt:
            if '<meta name="robots"' in txt:
                txt = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex, follow" />', txt)
            else:
                txt = txt.replace("<head>", '<head>\n  <meta name="robots" content="noindex, follow" />', 1)
            open(p, "w", encoding="utf-8").write(txt)
            updated_seo += 1

# 2. Remove remaining LocalWeb comment in js/engine.js
eng_path = os.path.join(ROOT, "js", "engine.js")
eng_txt = open(eng_path, "r", encoding="utf-8").read()
eng_new = re.sub(r"LocalWeb UK", "ENTIU", eng_txt, flags=re.I)
if eng_new != eng_txt:
    open(eng_path, "w", encoding="utf-8").write(eng_new)

# 3. Fix ENTIU-AUTO-001 Hero H1 font size for wide Syne typeface
auto_idx = os.path.join(ROOT, "templates", "v4", "ENTIU-AUTO-001", "index.html")
if os.path.isfile(auto_idx):
    t = open(auto_idx, "r", encoding="utf-8").read()
    t = t.replace("text-4xl font-extrabold leading-[1.02] tracking-tight text-white sm:text-6xl",
                  "text-3xl font-extrabold leading-[1.06] tracking-tight text-white sm:text-5xl")
    open(auto_idx, "w", encoding="utf-8").write(t)

# 4. Generate clean sitemap.xml (core pages + guides only — zero doorway pages)
guides_dir = os.path.join(ROOT, "guides")
guide_urls = []
if os.path.isdir(guides_dir):
    for d in sorted(os.listdir(guides_dir)):
        if os.path.isdir(os.path.join(guides_dir, d)):
            guide_urls.append(f"https://entiu.store/guides/{d}/")

urls = [
    ("https://entiu.store/", "1.0", "weekly"),
    ("https://entiu.store/catalogue.html", "0.9", "weekly"),
] + [(u, "0.7", "monthly") for u in guide_urls]

xml_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u, pr, cf in urls:
    xml_lines.append(f"  <url><loc>{u}</loc><changefreq>{cf}</changefreq><priority>{pr}</priority></url>")
xml_lines.append("</urlset>")
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(xml_lines) + "\n")

print(f"P0 Cleanup complete: {updated_seo} seo/ doorway pages set to noindex, js/engine.js cleaned, ENTIU-AUTO-001 H1 fixed, clean sitemap.xml ({len(urls)} URLs).")
