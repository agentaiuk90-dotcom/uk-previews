import os
import re
import json
from collections import Counter

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"

def scan():
    top_dirs = [d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d)) and not d.startswith(".")]
    top_files = [f for f in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, f))]

    seo_dir = os.path.join(ROOT, "seo")
    seo_pages = [d for d in os.listdir(seo_dir) if os.path.isdir(os.path.join(seo_dir, d))] if os.path.isdir(seo_dir) else []

    guides_dir = os.path.join(ROOT, "guides")
    guide_pages = [d for d in os.listdir(guides_dir) if os.path.isdir(os.path.join(guides_dir, d))] if os.path.isdir(guides_dir) else []

    # Client outreach demo folders at root (not core dirs)
    core_dirs = {"js", "seo", "guides", "uk-trades", "docs", "tools", "legal", "templates", "assets", ".git", ".github"}
    root_demo_dirs = [d for d in top_dirs if d not in core_dirs]

    # Search core files for legacy strings
    patterns = {
        "LocalWeb": re.compile(r"LocalWeb", re.I),
        "gmail": re.compile(r"agentaiuk90@gmail\.com", re.I),
        "AggregateRating": re.compile(r"AggregateRating", re.I),
        "co_uk": re.compile(r"\.co\.uk", re.I),
        "UK-00001": re.compile(r"UK-00001"),
        "Lorem": re.compile(r"lorem ipsum", re.I),
    }

    core_files = []
    for f in top_files:
        if f.endswith((".html", ".xml", ".txt", ".js", ".json")):
            core_files.append(os.path.join(ROOT, f))
    js_dir = os.path.join(ROOT, "js")
    if os.path.isdir(js_dir):
        for f in os.listdir(js_dir):
            if f.endswith(".js"):
                core_files.append(os.path.join(js_dir, f))

    hits = {k: {} for k in patterns}
    for path in core_files:
        try:
            txt = open(path, "r", encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        rel = os.path.relpath(path, ROOT)
        for k, rx in patterns.items():
            c = len(rx.findall(txt))
            if c:
                hits[k][rel] = c

    # Analyze js/engine.js specifically
    eng_txt = open(os.path.join(ROOT, "js", "engine.js"), "r", encoding="utf-8").read()
    unsplash_urls = re.findall(r"https://images\.unsplash\.com/[^\s\"'`]+", eng_txt)
    unique_photos = set(unsplash_urls)
    ind_count = len(re.findall(r"id:\s*\"[a-z]+\",\s*name:", eng_txt))
    # Count distinct hero branches in renderFullPageHTML
    render_part = eng_txt.split("function renderFullPageHTML")[1]
    hero_branches = len(re.findall(r"(if|else if)\s*\(arch\.id\s*===", render_part)) + 1

    # Check SEO doorway similarity
    seo_samples = []
    for d in seo_pages[:10]:
        p = os.path.join(seo_dir, d, "index.html")
        if os.path.isfile(p):
            seo_samples.append((d, os.path.getsize(p)))

    report = {
        "top_files": sorted(top_files),
        "core_dirs": sorted([d for d in top_dirs if d in core_dirs]),
        "root_client_preview_dirs_count": len(root_demo_dirs),
        "seo_doorway_pages_count": len(seo_pages),
        "guide_pages_count": len(guide_pages),
        "legacy_hits_in_core_files": hits,
        "engine_analysis": {
            "claimed_total_layouts": 11520,
            "actual_distinct_hero_templates_in_code": hero_branches,
            "industries_count": ind_count,
            "total_photo_urls_in_engine": len(unsplash_urls),
            "unique_photo_urls_in_engine": len(unique_photos),
            "photo_reuse_factor_across_11520": round(11520 / max(1, len(unique_photos)), 1),
            "pages_per_template": 1,
            "required_pages_per_template_v4": 6,
        },
        "missing_legal_docs": [
            "legal/terms.html", "legal/privacy.html", "legal/cookies.html",
            "legal/refunds.html", "legal/license.html", "legal/company.html"
        ],
        "has_robots_txt": os.path.isfile(os.path.join(ROOT, "robots.txt")),
        "has_sitemap_xml": os.path.isfile(os.path.join(ROOT, "sitemap.xml")),
        "seo_sample_sizes": seo_samples,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    scan()
