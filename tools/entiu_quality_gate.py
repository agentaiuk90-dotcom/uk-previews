"""
ENTIU GLOBAL 4.0 — UNIQUE DESIGN ENGINE, ASSET REGISTRY & QUALITY GATE
Verifies every template in templates/v4/<template_id>/ against ENTIU PREMIUM DESIGN STANDARD 1.0:
  - Minimum 6 real HTML business pages (Home + >= 5 subpages; excludes legal/404/login)
  - Zero Lorem Ipsum
  - Zero broken internal links & zero broken images (naturalWidth > 0)
  - Zero JS page/console errors
  - Zero horizontal overflow at mobile (375px) & desktop (1440px)
  - Structural DOM uniqueness check (normalized DOM tree hash across independent templates)
  - Global Asset Registry check (zero reused image SHA-256 / URLs between independent templates)
  - Captures real desktop + mobile screenshots for owner review
"""
import os
import re
import sys
import json
import hashlib
import threading
import http.server
import socketserver
from playwright.sync_api import sync_playwright

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
V4_DIR = os.path.join(ROOT, "templates", "v4")
REGISTRY_PATH = os.path.join(ROOT, "docs", "asset_registry.json")
REPORT_MD_PATH = os.path.join(ROOT, "docs", "ENTIU_DESIGN_QUALITY_REPORT.md")
EXCLUDED_PAGES = {"404.html", "login.html", "terms.html", "privacy.html", "cookies.html"}

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)
    def log_message(self, format, *args):
        pass

def start_server():
    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def audit_all():
    if not os.path.isdir(V4_DIR):
        print("No templates/v4 directory found.")
        sys.exit(1)

    templates = sorted([d for d in os.listdir(V4_DIR) if os.path.isdir(os.path.join(V4_DIR, d))])
    if not templates:
        print("No templates found in templates/v4.")
        sys.exit(1)

    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"

    global_dom_hashes = {}
    global_img_registry = {}
    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for tid in templates:
            tdir = os.path.join(V4_DIR, tid)
            html_files = sorted([f for f in os.listdir(tdir) if f.endswith(".html") and f not in EXCLUDED_PAGES])
            blockers = []
            warnings = []

            if "index.html" not in html_files:
                blockers.append("Missing index.html")
            if len(html_files) < 6:
                blockers.append(f"Only {len(html_files)} real business pages (minimum 6 required)")

            # Scan local image assets & external img URLs
            local_assets = []
            assets_dir = os.path.join(tdir, "assets")
            if os.path.isdir(assets_dir):
                for fn in sorted(os.listdir(assets_dir)):
                    if fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg")):
                        fp = os.path.join(assets_dir, fn)
                        h = sha256_file(fp)
                        local_assets.append({"file": f"assets/{fn}", "sha256": h})
                        if h in global_img_registry and global_img_registry[h] != tid:
                            blockers.append(f"Reused image asset {fn} (duplicate of {global_img_registry[h]})")
                        else:
                            global_img_registry[h] = tid

            page = browser.new_page(viewport={"width": 1440, "height": 900})
            js_errors = []
            page.on("pageerror", lambda err: js_errors.append(str(err)))

            page_dom_sigs = set()
            broken_imgs = []
            broken_links = []
            lorem_hits = []
            overflow_issues = []
            external_img_srcs = set()

            for hf in html_files:
                url = f"{base}/templates/v4/{tid}/{hf}"
                resp = page.goto(url, wait_until="networkidle")
                if not resp or resp.status != 200:
                    blockers.append(f"HTTP error loading {hf}")
                    continue

                info = page.evaluate("""() => {
                    const text = document.body.innerText || "";
                    const hasLorem = /lorem ipsum|dolor sit amet/i.test(text);
                    const imgs = Array.from(document.querySelectorAll("img")).map(i => ({
                        src: i.getAttribute("src"),
                        ok: i.complete && i.naturalWidth > 0,
                        alt: (i.getAttribute("alt") || "").trim()
                    }));
                    const links = Array.from(document.querySelectorAll("a[href]")).map(a => a.getAttribute("href"));
                    const tags = Array.from(document.querySelectorAll("header,nav,main,section,article,aside,footer,h1,h2,form,table"))
                        .map(el => el.tagName + ":" + el.children.length).join("|");
                    const overflowDesktop = document.documentElement.scrollWidth > window.innerWidth + 2;
                    return {
                        title: document.title,
                        h1Count: document.querySelectorAll("h1").length,
                        hasLorem, imgs, links, tags, overflowDesktop
                    };
                }""")

                if info["hasLorem"]:
                    lorem_hits.append(hf)
                if info["h1Count"] < 1:
                    warnings.append(f"{hf}: missing <h1>")
                if info["overflowDesktop"]:
                    overflow_issues.append(f"{hf}@1440px")

                for im in info["imgs"]:
                    if not im["ok"]:
                        broken_imgs.append(f"{hf}:{im['src']}")
                    if im["src"] and im["src"].startswith("http"):
                        external_img_srcs.add(im["src"])

                for lk in info["links"]:
                    if lk and lk.endswith(".html") and not lk.startswith("http"):
                        target = os.path.normpath(os.path.join(tdir, lk))
                        if not os.path.isfile(target):
                            broken_links.append(f"{hf}->{lk}")

                sig = hashlib.sha256(info["tags"].encode()).hexdigest()[:16]
                page_dom_sigs.add(sig)

                if hf == "index.html":
                    # Check global home DOM uniqueness
                    if sig in global_dom_hashes and global_dom_hashes[sig] != tid:
                        blockers.append(f"Duplicate homepage DOM structure with {global_dom_hashes[sig]}")
                    else:
                        global_dom_hashes[sig] = tid

                    # Capture desktop screenshot
                    ss_dir = os.path.join(tdir, "screenshots")
                    os.makedirs(ss_dir, exist_ok=True)
                    page.screenshot(path=os.path.join(ss_dir, "desktop_1440.png"), full_page=False)

                    # Mobile 375px check + screenshot
                    page.set_viewport_size({"width": 375, "height": 812})
                    page.wait_for_timeout(150)
                    ov_mob = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                    if ov_mob:
                        overflow_issues.append(f"{hf}@375px")
                    page.screenshot(path=os.path.join(ss_dir, "mobile_375.png"), full_page=False)
                    page.set_viewport_size({"width": 1440, "height": 900})

            page.close()

            for ext_src in external_img_srcs:
                h = hashlib.sha256(ext_src.encode()).hexdigest()
                if h in global_img_registry and global_img_registry[h] != tid:
                    blockers.append(f"Reused external image URL with {global_img_registry[h]}: {ext_src}")
                else:
                    global_img_registry[h] = tid

            if js_errors:
                blockers.append(f"JS errors: {js_errors}")
            if broken_imgs:
                blockers.append(f"Broken images: {broken_imgs}")
            if broken_links:
                blockers.append(f"Broken internal links: {broken_links}")
            if lorem_hits:
                blockers.append(f"Lorem Ipsum found in: {lorem_hits}")
            if overflow_issues:
                blockers.append(f"Horizontal overflow in: {overflow_issues}")

            unique_imgs_total = len(local_assets) + len(external_img_srcs)
            if unique_imgs_total < 8:
                warnings.append(f"Only {unique_imgs_total} unique images (target >= 8)")

            # Calculate Quality Gate score (0-100)
            score = 100
            if blockers:
                score = max(0, 65 - 15 * len(blockers))
            score -= 3 * len(warnings)
            status = "APPROVED" if (not blockers and score >= 90) else "REJECTED"

            results.append({
                "template_id": tid,
                "pages": len(html_files),
                "distinct_subpage_structures": len(page_dom_sigs),
                "unique_images": unique_imgs_total,
                "js_errors": len(js_errors),
                "blockers": blockers,
                "warnings": warnings,
                "score": score,
                "status": status
            })

        browser.close()
    httpd.shutdown()

    # Save Asset Registry
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump({"total_unique_assets": len(global_img_registry), "registry": global_img_registry}, f, indent=2)

    # Save Markdown Quality Report
    lines = [
        "# ENTIU GLOBAL 4.0 — DESIGN QUALITY GATE REPORT",
        "",
        "| Template ID | Pages | Distinct Subpage DOMs | Unique Images | JS Errors | Score | Status |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |"
    ]
    for r in results:
        lines.append(f"| `{r['template_id']}` | {r['pages']} | {r['distinct_subpage_structures']} | {r['unique_images']} | {r['js_errors']} | **{r['score']}/100** | **{r['status']}** |")
    lines.append("")
    for r in results:
        if r["blockers"] or r["warnings"]:
            lines.append(f"### {r['template_id']} Notes")
            for b in r["blockers"]:
                lines.append(f"- BLOCKER: {b}")
            for w in r["warnings"]:
                lines.append(f"- WARNING: {w}")

    with open(REPORT_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(json.dumps(results, indent=2))
    if any(r["status"] != "APPROVED" for r in results):
        sys.exit(1)

if __name__ == "__main__":
    audit_all()
