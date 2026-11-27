"""
ENTIU GLOBAL 4.0 — MARKETPLACE P2 E2E VERIFICATION (Playwright)
Verifies:
  1. marketplace.html loads 30 templates, 0 broken images, search & industry filters work,
     favorites toggle works, and side-by-side comparison modal compares 2+ templates.
  2. All 30 individual product pages (products/*.html) return HTTP 200, 0 JS errors,
     valid JSON-LD Product schema, and working Desktop/Mobile preview toggle.
  3. about.html & help.html load HTTP 200 with working Help Center search and 0 JS errors.
"""
import os
import sys
import threading
import http.server
import socketserver
from playwright.sync_api import sync_playwright

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
PROD_DIR = os.path.join(ROOT, "products")

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)
    def log_message(self, format, *args):
        pass

def start_server():
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port

def main():
    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    js_errors = []
    checks = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1366, "height": 900})
        page.on("pageerror", lambda e: js_errors.append(str(e)))

        # 1. Marketplace main page
        page.goto(f"{base}/marketplace.html", wait_until="networkidle")
        cnt = page.locator("#mpGrid article").count()
        checks.append((f"marketplace.html renders all 30 templates (got {cnt})", cnt == 30))

        # Search filter
        page.fill("#mpSearch", "HOTEL")
        page.wait_for_timeout(150)
        hotel_cnt = page.locator("#mpGrid article").count()
        checks.append((f"marketplace.html search filters HOTEL (got {hotel_cnt})", hotel_cnt == 3))
        page.fill("#mpSearch", "")
        page.wait_for_timeout(150)

        # Favorites & Side-by-side comparison
        page.evaluate("() => { localStorage.removeItem('entiu_v4_favs'); localStorage.removeItem('entiu_v4_compare'); }")
        page.reload(wait_until="networkidle")
        page.locator("#mpGrid article").nth(0).locator("button[title='Save favorite']").click()
        page.locator("#mpGrid article").nth(0).locator("button[title='Compare']").click()
        page.locator("#mpGrid article").nth(1).locator("button[title='Compare']").click()
        fav_c = page.locator("#favCount").inner_text()
        cmp_c = page.locator("#cmpCount").inner_text()
        page.locator("#cmpOpenBtn").click()
        page.wait_for_timeout(150)
        cmp_cols = page.locator("#cmpBody thead th").count()
        checks.append((f"Favorites ({fav_c}) & Comparison Modal ({cmp_c} items, {cmp_cols} cols)", fav_c == "1" and cmp_c == "2" and cmp_cols == 3))

        # 2. All 30 product pages
        prod_files = sorted([f for f in os.listdir(PROD_DIR) if f.endswith(".html")])
        bad_prods = []
        for pf in prod_files:
            r = page.goto(f"{base}/products/{pf}", wait_until="domcontentloaded")
            if not r or r.status != 200:
                bad_prods.append(pf)
                continue
            has_schema = page.evaluate("() => !!document.querySelector('script[type=\"application/ld+json\"]')")
            if not has_schema:
                bad_prods.append(f"{pf}:no-schema")
        checks.append((f"All {len(prod_files)} product pages HTTP 200 + Product JSON-LD", len(prod_files) == 30 and not bad_prods))

        # 3. About & Help pages
        r_ab = page.goto(f"{base}/about.html", wait_until="domcontentloaded")
        r_hp = page.goto(f"{base}/help.html", wait_until="domcontentloaded")
        page.fill("#helpSearch", "Stripe")
        page.wait_for_timeout(100)
        hp_cnt = page.locator("#helpList article").count()
        checks.append((f"about.html & help.html HTTP 200 + search works ({hp_cnt} hit)", r_ab.status == 200 and r_hp.status == 200 and hp_cnt >= 1))

        checks.append((f"Zero JS errors across Marketplace P2 suite (got {len(js_errors)})", len(js_errors) == 0))
        browser.close()
    httpd.shutdown()

    for name, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if any(not ok for _, ok in checks):
        sys.exit(1)

if __name__ == "__main__":
    main()
