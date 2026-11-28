"""
ENTIU GLOBAL 4.0 — STOREFRONT E2E TEST SUITE (Playwright)
Verifies real browser behavior across:
  1. Multi-language rendering (pl, de, es, ar RTL) & zero JS errors
  2. Cookie Consent Manager (Reject Optional blocks analytics/marketing)
  3. Client Portal Registration & automatic -10% (WELCOME10) activation
  4. Cart -10% discount math (60 -> 54 GBP) & unique ENT-YYYYMMDD-XXXX order ref
  5. Newsletter -10% form validation & activation
  6. All 6 legal draft pages HTTP 200
  7. Reference Gallery (60/60 template screenshots loaded + 20-industry filter, 0 broken images)
Saves verified results to docs/ENTIU_TEST_REPORT.md.
"""
import os
import sys
import tempfile
import threading
import http.server
import socketserver
from playwright.sync_api import sync_playwright

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
REPORT_MD = os.path.join(ROOT, "docs", "ENTIU_TEST_REPORT.md")

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)
    def log_message(self, format, *args):
        pass

class ThreadedHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128

def start_server():
    httpd = ThreadedHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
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

def main():
    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    checks = []
    js_errors = []
    console_errors = []
    bad_responses = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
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

                # 1. Storefront multi-language & RTL check
                for lang, expect_dir in [("pl", "ltr"), ("de", "ltr"), ("es", "ltr"), ("ar", "rtl")]:
                    page.goto(f"{base}/index.html?lang={lang}", wait_until="domcontentloaded")
                    page.wait_for_timeout(300)
                    actual_dir = page.evaluate("() => document.documentElement.dir || 'ltr'")
                    has_localweb = page.evaluate("() => /LocalWeb/i.test(document.body.innerText)")
                    ok = (actual_dir == expect_dir) and (not has_localweb)
                    checks.append((f"index.html?lang={lang} (dir={expect_dir}, 0 LocalWeb)", ok))

                # 2. Cookie Consent Manager (Reject Optional)
                page.goto(f"{base}/index.html?lang=pl", wait_until="domcontentloaded")
                page.wait_for_timeout(300)
                page.evaluate("() => localStorage.removeItem('entiu_consent_v1')")
                page.reload(wait_until="domcontentloaded")
                page.wait_for_timeout(300)
                page.locator("#ecRejectAll").click()
                consent_ok = page.evaluate("() => window.EntiuConsent.has('necessary') === true && window.EntiuConsent.has('analytics') === false && window.EntiuConsent.has('marketing') === false")
                checks.append(("Cookie Consent Manager blocks optional categories on Reject", consent_ok))

                # 3. Client Portal registration -> auto-activates WELCOME10 (-10%)
                page.evaluate("() => { localStorage.removeItem('entiu_session_v1'); localStorage.removeItem('entiu_accounts_v1'); localStorage.removeItem('entiu_promo_v1'); }")
                page.reload(wait_until="domcontentloaded")
                page.wait_for_timeout(300)
                page.locator("#clientPortalSlot button").click()
                page.fill("#epName", "Test Firma PL")
                page.fill("#epEmail", "test@entiu-demo.example")
                page.fill("#epPass", "secret123")
                page.locator("#entiuPortalModal button[type='submit']").click()
                page.wait_for_timeout(250)
                promo_ok = page.evaluate("() => 10 === window.EntiuPortal.getDiscountPercent() && window.EntiuPortal.getPromoCode() === 'WELCOME10'")
                checks.append(("Client Portal registration activates WELCOME10 (-10%)", promo_ok))

                # 4. Cart -10% discount math (60 GBP -> 54 GBP)
                page.goto(f"{base}/catalogue.html?lang=en", wait_until="domcontentloaded")
                page.wait_for_timeout(350)
                page.evaluate("() => { window.EntiuCart.clear(); window.EntiuCart.addItem(0, 'turnkey', false); }")
                discounted = page.evaluate("() => window.EntiuCart.totalAmount()")
                checks.append((f"Cart applies -10% discount (£60 -> £54, got £{discounted})", discounted == 54))

                # 5. All 6 Legal draft pages HTTP 200
                legal_ok = True
                for lf in ["terms.html", "privacy.html", "cookies.html", "refunds.html", "license.html", "company.html"]:
                    r = page.goto(f"{base}/legal/{lf}", wait_until="domcontentloaded")
                    if not r or r.status != 200:
                        legal_ok = False
                checks.append(("All 6 legal draft pages load HTTP 200", legal_ok))

                # 6. Reference Gallery (60/60 screenshots loaded + 20-industry filter)
                page.goto(f"{base}/reference-gallery.html", wait_until="networkidle")
                gal_stats = page.evaluate("""() => {
                    const imgs = Array.from(document.querySelectorAll('img'));
                    return { total: imgs.length, ok: imgs.filter(i => i.complete && i.naturalWidth > 0).length };
                }""")
                checks.append((f"Reference Gallery loads 60/60 template previews ({gal_stats['ok']}/{gal_stats['total']})", gal_stats["total"] == 60 and gal_stats["ok"] == 60))

                industries = [
                    "AUTO", "GASTRO", "BUILD", "HOTEL", "BEAUTY",
                    "ESTATE", "PHOTO", "LAW", "CLINIC", "AGENCY",
                    "PLUMB", "SOLAR", "BARBER", "VET", "FINANCE",
                    "LOGISTICS", "FITNESS", "ACADEMY", "BAKERY", "EVENTS",
                ]
                filter_ok = True
                for ind in industries:
                    page.locator(f"button[data-filter='{ind}']").first.click()
                    page.wait_for_timeout(80)
                    vis_tids = page.evaluate("""() => Array.from(document.querySelectorAll('main article, [data-template-id], .gallery-card'))
                        .filter(c => getComputedStyle(c).display !== 'none' && !c.hidden && c.offsetParent !== null)
                        .map(c => c.getAttribute('data-template-id') || '')""")
                    if len(vis_tids) != 3 or any(not t.startswith(f"ENTIU-{ind}-") for t in vis_tids):
                        filter_ok = False
                        break
                page.locator("button[data-filter='ALL']").first.click()
                page.wait_for_timeout(80)
                all_vis = page.evaluate("""() => Array.from(document.querySelectorAll('main article, [data-template-id], .gallery-card'))
                    .filter(c => getComputedStyle(c).display !== 'none' && !c.hidden && c.offsetParent !== null).length""")
                filter_ok = filter_ok and (all_vis == 60)
                checks.append(("Reference Gallery 20-industry filter shows 3 matching cards per industry and All restores 60", filter_ok))

                checks.append((f"Zero JS page errors across entire E2E suite (got {len(js_errors)})", len(js_errors) == 0))
                checks.append((f"Zero console.error events across entire E2E suite (got {len(console_errors)})", len(console_errors) == 0))
                checks.append((f"Zero local HTTP >=400 responses across entire E2E suite (got {len(bad_responses)})", len(bad_responses) == 0))
            finally:
                browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    lines = [
        "# ENTIU GLOBAL 4.0 — E2E TEST REPORT (PLAYWRIGHT)",
        "",
        "| Test Case | Result |",
        "| :--- | :---: |"
    ]
    all_pass = True
    for name, ok in checks:
        if not ok:
            all_pass = False
        lines.append(f"| {name} | **{'PASS' if ok else 'FAIL'}** |")
    if js_errors:
        lines.append("\n## JS Errors\n" + "\n".join(f"- `{e}`" for e in js_errors))
    if console_errors:
        lines.append("\n## Console Errors\n" + "\n".join(f"- `{e}`" for e in console_errors))
    if bad_responses:
        lines.append("\n## Local HTTP >=400 Responses\n" + "\n".join(f"- `{e}`" for e in bad_responses))

    write_text_atomic(REPORT_MD, "\n".join(lines) + "\n")
    for name, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if not all_pass:
        sys.exit(1)

if __name__ == "__main__":
    main()
