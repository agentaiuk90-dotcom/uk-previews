"""
ENTIU GLOBAL 4.0 — FULL P2/P3 VERIFICATION SUITE
1. Validates backend/entiu-worker/schema.sql against real SQLite engine (13 tables + FK + WELCOME10 seed).
2. Verifies all 11 regional hreflang URL hubs (/en-us/ .. /ar/) HTTP 200, 12 hreflang tags, RTL on /ar/.
3. Verifies portal.html independent 34-locale x 33-currency selection (e.g. Polish + USD, Arabic RTL + JPY).
4. Verifies admin.html loads all 60/60 V4 templates with noindex & zero JS errors.
"""
import os
import sys
import sqlite3
import threading
import http.server
import socketserver
from playwright.sync_api import sync_playwright

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
SCHEMA_PATH = os.path.join(ROOT, "backend", "entiu-worker", "schema.sql")
REGIONAL_HUBS = ["en-us", "en-gb", "pl", "de", "fr", "es", "es-mx", "it", "pt-br", "ja", "ar"]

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
    checks = []

    # 1. SQLite / D1 Schema execution test
    con = sqlite3.connect(":memory:")
    con.executescript(open(SCHEMA_PATH, "r", encoding="utf-8").read())
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    coupon = con.execute("SELECT discount_percent FROM coupons WHERE code='WELCOME10'").fetchone()
    con.close()
    checks.append((f"D1 schema.sql executes cleanly ({len(tables)} tables, WELCOME10={coupon[0]}%)", len(tables) >= 13 and coupon and coupon[0] == 10))

    # 2. Playwright verification
    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    js_errors = []
    console_errors = []
    bad_responses = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1366, "height": 900})
        page.on("pageerror", lambda e: js_errors.append(str(e)))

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

        bad_hubs = []
        for slug in REGIONAL_HUBS:
            r = page.goto(f"{base}/{slug}/index.html", wait_until="domcontentloaded")
            if not r or r.status != 200:
                bad_hubs.append(f"{slug}:http")
                continue
            info = page.evaluate("""() => ({
                hreflangs: document.querySelectorAll('link[rel="alternate"][hreflang]').length,
                hasXDef: !!document.querySelector('link[hreflang="x-default"]'),
                dir: document.documentElement.dir
            })""")
            if info["hreflangs"] != 12 or not info["hasXDef"]:
                bad_hubs.append(f"{slug}:hreflang({info['hreflangs']})")
            if slug == "ar" and info["dir"] != "rtl":
                bad_hubs.append("ar:not-rtl")
        checks.append((f"All 11 international hreflang hubs HTTP 200 + 12 hreflang tags + RTL (/ar/)", not bad_hubs))

        # 3. Portal 34 locales x 33 currencies independent selection
        page.goto(f"{base}/portal.html", wait_until="domcontentloaded")
        counts = page.evaluate("() => ({ loc: document.querySelectorAll('#ptLocale option').length, ccy: document.querySelectorAll('#ptCurrency option').length })")
        page.select_option("#ptLocale", "pl")
        page.select_option("#ptCurrency", "USD")
        usd_text = page.locator("#livePricePreview").inner_text()
        page.select_option("#ptLocale", "ar")
        ar_dir = page.evaluate("() => document.documentElement.dir")
        checks.append((f"portal.html independent {counts['loc']} locales x {counts['ccy']} currencies (PL+USD -> '{usd_text.splitlines()[1]}', AR dir={ar_dir})",
                       counts["loc"] == 34 and counts["ccy"] == 33 and "$" in usd_text and ar_dir == "rtl"))

        # 4. Admin console
        page.goto(f"{base}/admin.html", wait_until="domcontentloaded")
        adm = page.evaluate("() => ({ rows: document.querySelectorAll('#admCatalogBody tr').length, noindex: document.querySelector('meta[name=\"robots\"]')?.content || '' })")
        checks.append((f"admin.html loads {adm['rows']}/60 V4 templates + robots={adm['noindex']}", adm["rows"] == 60 and "noindex" in adm["noindex"]))

        checks.append((f"Zero JS errors across P2/P3 suite (got {len(js_errors)})", len(js_errors) == 0))
        checks.append((f"Zero console.error events across P2/P3 suite (got {len(console_errors)})", len(console_errors) == 0))
        checks.append((f"Zero local HTTP >=400 responses across P2/P3 suite (got {len(bad_responses)})", len(bad_responses) == 0))
        browser.close()
    httpd.shutdown()

    for name, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if any(not ok for _, ok in checks):
        sys.exit(1)

if __name__ == "__main__":
    main()
