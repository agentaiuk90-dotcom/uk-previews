#!/usr/bin/env python3
"""Read-only local browser smoke tests; external payment/API calls are intercepted."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import json
import re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
LOCALES=["en-us","en-gb","pl","de","fr-fr","es-es","es-mx","it","pt-pt","pt-br","nl","fr-ca","cs","sk","ro","hu","sv","nb","da","fi","el","tr","uk","ru","ar","he","hi","zh-cn","zh-tw","ja","ko","id","vi","th"]
FLAGS="pl gb us de at ch fr ca es mx it pt br nl be cz sk ro hu se no dk fi gr tr ua ae sa il in cn hk tw jp kr id vn th au nz za sg my ph ie ru".split()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
def route_for(locale): return "es" if locale=="es-es" else locale
def stored(page): return page.evaluate("window.EntiuGlobalMatrix.getPrefs()")
def ready(page,locale):
    page.wait_for_function("(locale)=>window.EntiuLang?.isReady() && document.documentElement.dataset.locale===locale",arg=locale,timeout=15000)
    assert page.locator("[data-region-trigger]").count()==1
    page.wait_for_function("() => {const img=document.querySelector('[data-region-trigger] img');return img && img.complete && img.naturalWidth>0}",timeout=5000)
def configure(ctx, country="PL"):
    def intercept(route):
        u=urlparse(route.request.url)
        if u.netloc==urlparse(base).netloc:
            if route.request.resource_type=="image" and "/assets/entiu-flags/" not in u.path: route.abort()
            else: route.continue_()
        elif u.path=="/api/geo":
            route.fulfill(status=200,content_type="application/json",headers={"Access-Control-Allow-Origin":"*"},body=json.dumps({"country":country}))
        else: route.abort()
    ctx.route("**/*",intercept)
def choose_country(page,country):
    page.locator("[data-region-trigger]").click()
    page.locator(f'[data-country="{country}"]').click()
    page.locator(".er-apply").click()
def choose_currency(page,currency):
    page.locator("[data-region-trigger]").click()
    page.locator("#er-currency").select_option(currency)
    page.locator(".er-apply").click()
def choose_locale(page,locale):
    page.locator("[data-region-trigger]").click()
    page.locator("#er-language").select_option(locale)
    page.locator(".er-apply").click()
try:
    for loc in LOCALES:
        p=ROOT/route_for(loc)
        for file in ("index.html","marketplace.html","portal.html"):
            assert (p/file).is_file(),str(p/file)
        assert (ROOT/"locales"/(loc+".json")).is_file()
    for flag in FLAGS:
        assert (ROOT/"assets/entiu-flags"/(flag+".svg")).is_file()
    assert (ROOT/"language/index.html").is_file()
    assert "data-region-fallback" in (ROOT/"index.html").read_text(encoding="utf-8")
    print("PASS: 102 regional paths, 46 local flag assets and static language directory exist",flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        ctx=browser.new_context(locale="pl-PL",viewport={"width":375,"height":812})
        configure(ctx,"PL")
        page=ctx.new_page()
        page.goto(base+"/",wait_until="domcontentloaded")
        ready(page,"pl")
        page.wait_for_function("window.EntiuGlobalMatrix.getPrefs().country==='PL'")
        assert stored(page)["currency"]=="PLN"
        page.evaluate("window.EntiuGlobalMatrix.setPrefs({templateLocale:'en-gb'})")
        page.evaluate("selectShowcaseIndustry('ACADEMY')")
        page.locator("#v4PreviewFrame").scroll_into_view_if_needed()
        assert "tpl_lang=pl" in page.locator("#v4PreviewFrame").get_attribute("src")
        page.wait_for_function("(expected)=>document.querySelector('#v4PreviewFrame').contentDocument?.querySelector('h1')?.textContent.trim()===expected",arg="Strukturalna płynność seminariów dla naukowców, dyplomatów i profesjonalistów.",timeout=15000)
        choose_country(page,"PL")
        page.wait_for_url(base+"/pl/")
        ready(page,"pl")
        assert page.locator("[data-region-trigger] img").get_attribute("src").endswith("/pl.svg")
        page.locator("[data-region-trigger]").click()
        assert page.locator("dialog[open]").count()==1
        assert page.locator("#er-language option").count()==34
        assert page.locator("#er-currency option").count()==33
        assert page.locator("[data-country]").count()==46
        page.locator(".er-search").fill("Niemcy")
        assert page.locator('[data-country="DE"]').count()==1
        page.keyboard.press("Escape")
        page.locator(".er-dialog").wait_for(state="detached",timeout=5000)
        assert page.locator("[data-region-trigger]").get_attribute("aria-expanded")=="false"
        assert page.locator("[data-region-trigger]").evaluate("(el)=>document.activeElement===el")
        url=page.url
        choose_currency(page,"EUR")
        assert page.url==url and stored(page)["locale"]=="pl" and stored(page)["currency"]=="EUR"
        page.reload(wait_until="domcontentloaded")
        ready(page,"pl")
        assert stored(page)["currency"]=="EUR"
        choose_locale(page,"de")
        page.wait_for_url(base+"/de/")
        ready(page,"de")
        assert stored(page)["country"]=="PL" and stored(page)["currency"]=="EUR"
        choose_country(page,"ES")
        page.wait_for_url(base+"/es/")
        ready(page,"es-es")
        assert stored(page)["country"]=="ES" and stored(page)["currency"]=="EUR"
        page.goto(base+"/es/marketplace.html",wait_until="domcontentloaded")
        ready(page,"es-es")
        assert page.locator("h1").inner_text()==json.loads((ROOT/"locales/es-es.json").read_text(encoding="utf-8"))["mkt_h1"]
        page.goto(base+"/es/portal.html",wait_until="domcontentloaded")
        ready(page,"es-es")
        assert page.locator("#er-language").count()==0
        print("PASS: PL/DE/ES country, language and currency journey at 375px",flush=True)
        ctx.close()
        # A fresh browser with an explicit locale must not be overridden by geolocation.
        ctx=browser.new_context(locale="en-US",viewport={"width":1440,"height":900})
        configure(ctx,"US")
        page=ctx.new_page()
        page.goto(base+"/de/?lang=pl",wait_until="domcontentloaded")
        ready(page,"de")
        assert stored(page)["currency"]=="EUR" and stored(page)["country"]=="DE"
        ctx.close()
        ctx=browser.new_context(locale="en-GB",viewport={"width":375,"height":812})
        configure(ctx)
        page=ctx.new_page()
        for loc in LOCALES:
            print("Checking locale:",loc,flush=True)
            route=route_for(loc)
            page.goto(base+"/"+route+"/",wait_until="domcontentloaded")
            ready(page,loc)
            assert page.locator("[data-region-trigger]").is_visible()
            assert "tpl_lang="+loc in page.locator("#v4PreviewFrame").get_attribute("src"),loc
            expected={"pl":"Strukturalna płynność seminariów dla naukowców, dyplomatów i profesjonalistów.","de":"Strukturierte Seminar-Flüssigkeit für Akademiker, Diplomaten und Berufstätige.","es-es":"Fluidez en seminarios estructurados para académicos, diplomáticos y profesionales."}
            if loc in expected:
                page.evaluate("selectShowcaseIndustry('ACADEMY')")
                page.locator("#v4PreviewFrame").scroll_into_view_if_needed()
                page.wait_for_function("(expected)=>document.querySelector('#v4PreviewFrame').contentDocument?.querySelector('h1')?.textContent.trim()===expected[0]",arg=[expected[loc]],timeout=15000)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1"),f"horizontal overflow: {loc}"
            page.goto(base+"/"+route+"/marketplace.html",wait_until="domcontentloaded")
            ready(page,loc)
            assert page.locator("h1").inner_text()==json.loads((ROOT/"locales"/(loc+".json")).read_text(encoding="utf-8"))["mkt_h1"]
            page.goto(base+"/"+route+"/portal.html",wait_until="domcontentloaded")
            ready(page,loc)
            for key in ["checkout_email_required","checkout_legacy_unavailable","checkout_unavailable","auth_password_min","auth_reset_token","auth_new_password","auth_confirm_new_password","auth_reset_intro"]:
                value=page.evaluate("(key)=>window.EntiuLang.t(key)",key)
                assert value and value!="["+key+"]",(loc,key)
            assert page.locator("#regPassword").get_attribute("placeholder")==page.evaluate("window.EntiuLang.t('auth_password_min')")
            assert page.locator("#resetTokenInput").get_attribute("placeholder")==page.evaluate("window.EntiuLang.t('auth_reset_token')")
            assert not page.locator("#apiNotice").is_visible()
        print("PASS: all 34 locales loaded on home, marketplace and portal (102 browser routes)",flush=True)
        ctx.close()
        browser.close()
finally:
    server.shutdown()
