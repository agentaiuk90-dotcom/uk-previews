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
import argparse
import tempfile
import threading
import http.server
import socketserver
from playwright.sync_api import sync_playwright

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
V4_DIR = os.path.join(ROOT, "templates", "v4")
REGISTRY_PATH = os.path.join(ROOT, "docs", "asset_registry.json")
REPORT_MD_PATH = os.path.join(ROOT, "docs", "ENTIU_DESIGN_QUALITY_REPORT.md")
EXCLUDED_PAGES = {
    "404.html", "login.html", "register.html", "signup.html",
    "terms.html", "privacy.html", "cookies.html", "refunds.html",
    "license.html", "company.html", "legal.html",
}

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)
    def log_message(self, format, *args):
        pass

class ThreadedHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def start_server():
    httpd = ThreadedHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port

def detect_newline(path):
    if os.path.isfile(path):
        with open(path, "rb") as f:
            sample = f.read(65536)
        if b"\r\n" in sample:
            return "\r\n"
        if b"\n" in sample:
            return "\n"
    return os.linesep

def write_text_atomic(path, content, newline=None):
    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)
    if newline is None:
        newline = detect_newline(path)
    fd, tmp_path = tempfile.mkstemp(prefix=f".{os.path.basename(path)}.tmp.", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline=newline) as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

def write_bytes_atomic(path, data):
    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=f".{os.path.basename(path)}.tmp.", dir=parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def audit_all(update_screenshots=False):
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

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                for tid in templates:
                    tdir = os.path.join(V4_DIR, tid)
                    html_files = sorted([f for f in os.listdir(tdir) if f.endswith(".html") and f.lower() not in EXCLUDED_PAGES])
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

                    context = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
                    page = context.new_page()
                    js_errors = []
                    console_errors = []
                    bad_responses = []
                    page.on("pageerror", lambda err: js_errors.append(str(err)))

                    def on_console(msg):
                        if msg.type == "error":
                            txt = msg.text
                            if "127.0.0.1" in txt or (
                                "fonts.g" not in txt
                                and "cdn.tailwindcss.com" not in txt
                                and "images.unsplash.com" not in txt
                            ):
                                console_errors.append(txt)

                    def on_response(resp):
                        if resp.status >= 400 and resp.url.startswith("http://127.0.0.1"):
                            bad_responses.append(f"{resp.status} {resp.url}")

                    page.on("console", on_console)
                    page.on("response", on_response)

                    page_dom_sigs = set()
                    broken_imgs = []
                    broken_links = []
                    lorem_hits = []
                    overflow_issues = []
                    external_img_srcs = set()
                    page_ids = {}
                    pending_frag_checks = []

                    try:
                        for hf in html_files:
                            url = f"{base}/templates/v4/{tid}/{hf}"
                            resp = page.goto(url, wait_until="networkidle")
                            if not resp or resp.status != 200:
                                blockers.append(f"HTTP error loading {hf}")
                                continue

                            # Force eager loading on any loading="lazy" images, scroll to trigger decode,
                            # reset scroll to top for screenshots, and wait for all <img> elements to complete.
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
                            try:
                                page.wait_for_function(
                                    "() => Array.from(document.querySelectorAll('img')).every(i => i.complete)",
                                    timeout=8000,
                                )
                            except Exception:
                                pass

                            info = page.evaluate("""() => {
                                const text = document.body.innerText || "";
                                const hasLorem = /lorem ipsum|dolor sit amet/i.test(text);
                                const imgs = Array.from(document.querySelectorAll("img")).map(i => ({
                                    src: i.getAttribute("src"),
                                    ok: i.complete && i.naturalWidth > 0,
                                    alt: (i.getAttribute("alt") || "").trim()
                                }));
                                const links = Array.from(document.querySelectorAll("a[href]")).map(a => a.getAttribute("href"));
                                const ids = Array.from(document.querySelectorAll("[id]")).map(el => el.getAttribute("id")).filter(Boolean);
                                const tags = Array.from(document.querySelectorAll("header,nav,main,section,article,aside,footer,h1,h2,form,table"))
                                    .map(el => el.tagName + ":" + el.children.length).join("|");
                                const overflowDesktop = document.documentElement.scrollWidth > window.innerWidth + 2;
                                return {
                                    title: document.title,
                                    h1Count: document.querySelectorAll("h1").length,
                                    hasLorem, imgs, links, ids, tags, overflowDesktop
                                };
                            }""")

                            page_ids[hf] = set(info["ids"])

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
                                raw = (lk or "").strip()
                                if not raw or raw.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "//")):
                                    continue
                                if raw == "#":
                                    broken_links.append(f"{hf}->#")
                                    continue
                                if raw.startswith("#"):
                                    frag = raw[1:]
                                    if frag not in page_ids[hf]:
                                        broken_links.append(f"{hf}->{raw}")
                                    continue
                                path_part, frag = raw.split("#", 1) if "#" in raw else (raw, "")
                                clean_path = path_part.split("?", 1)[0].strip()
                                while clean_path.startswith("./"):
                                    clean_path = clean_path[2:]
                                if clean_path.lower().endswith(".html"):
                                    target = os.path.normpath(os.path.join(tdir, clean_path))
                                    if not os.path.isfile(target):
                                        broken_links.append(f"{hf}->{raw}")
                                    elif frag:
                                        pending_frag_checks.append((hf, raw, clean_path, frag))

                            sig = hashlib.sha256(info["tags"].encode()).hexdigest()[:16]
                            page_dom_sigs.add(sig)

                            if hf == "index.html":
                                # Check global home DOM uniqueness
                                if sig in global_dom_hashes and global_dom_hashes[sig] != tid:
                                    blockers.append(f"Duplicate homepage DOM structure with {global_dom_hashes[sig]}")
                                else:
                                    global_dom_hashes[sig] = tid

                                try:
                                    page.evaluate("() => document.fonts ? document.fonts.ready.then(() => true) : true")
                                except Exception:
                                    pass

                                ss_dir = os.path.join(tdir, "screenshots")
                                os.makedirs(ss_dir, exist_ok=True)
                                desktop_ss = os.path.join(ss_dir, "desktop_1440.png")

                                desktop_buf = page.screenshot(full_page=False, animations="disabled")
                                if not desktop_buf:
                                    blockers.append("Empty desktop screenshot buffer")
                                elif update_screenshots or not (os.path.isfile(desktop_ss) and os.path.getsize(desktop_ss) > 0):
                                    write_bytes_atomic(desktop_ss, desktop_buf)

                            # Mobile 375px & 320px responsive check across ALL 6 pages
                            page.set_viewport_size({"width": 375, "height": 812})
                            page.wait_for_timeout(150 if hf == "index.html" else 60)
                            ov_mob = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                            if ov_mob:
                                overflow_issues.append(f"{hf}@375px")
                            if hf == "index.html":
                                mobile_ss = os.path.join(tdir, "screenshots", "mobile_375.png")
                                mobile_buf = page.screenshot(full_page=False, animations="disabled")
                                if not mobile_buf:
                                    blockers.append("Empty mobile screenshot buffer")
                                elif update_screenshots or not (os.path.isfile(mobile_ss) and os.path.getsize(mobile_ss) > 0):
                                    write_bytes_atomic(mobile_ss, mobile_buf)

                            page.set_viewport_size({"width": 320, "height": 700})
                            page.wait_for_timeout(60)
                            ov_320 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                            if ov_320:
                                overflow_issues.append(f"{hf}@320px")

                            page.set_viewport_size({"width": 1440, "height": 900})

                        for src_hf, raw_lk, target_hf, frag in pending_frag_checks:
                            if frag not in page_ids.get(target_hf, set()):
                                broken_links.append(f"{src_hf}->{raw_lk}")
                    finally:
                        page.close()
                        context.close()

                    for ext_src in sorted(external_img_srcs):
                        h = hashlib.sha256(ext_src.encode()).hexdigest()
                        if h in global_img_registry and global_img_registry[h] != tid:
                            blockers.append(f"Reused external image URL with {global_img_registry[h]}: {ext_src}")
                        else:
                            global_img_registry[h] = tid

                    if js_errors:
                        blockers.append(f"JS errors: {js_errors}")
                    if console_errors:
                        blockers.append(f"Console errors: {console_errors}")
                    if bad_responses:
                        blockers.append(f"Local HTTP >=400 errors: {bad_responses}")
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
                        "js_errors": len(js_errors) + len(console_errors),
                        "blockers": blockers,
                        "warnings": warnings,
                        "score": score,
                        "status": status
                    })
            finally:
                browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    # Save Asset Registry atomically
    reg_payload = json.dumps(
        {"total_unique_assets": len(global_img_registry), "registry": global_img_registry},
        indent=2,
    )
    write_text_atomic(REGISTRY_PATH, reg_payload)

    # Save Markdown Quality Report atomically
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

    write_text_atomic(REPORT_MD_PATH, "\n".join(lines) + "\n")

    print(json.dumps(results, indent=2))
    if any(r["status"] != "APPROVED" for r in results):
        sys.exit(1)

def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="ENTIU GLOBAL 4.0 — Design Quality Gate & Asset Registry Verifier"
    )
    parser.add_argument(
        "--update-screenshots",
        action="store_true",
        default=False,
        help="Regenerate and overwrite tracked desktop_1440.png and mobile_375.png screenshots",
    )
    return parser.parse_args(argv)

if __name__ == "__main__":
    args = parse_args()
    audit_all(update_screenshots=args.update_screenshots)
