"""
ENTIU GLOBAL 4.2 — MARKETPLACE, 60 PRODUCT PAGES, ABOUT, HELP & SITEMAP BUILDER
Fully wired to ENTIU GLOBAL LANGUAGE ENGINE (js/lang-engine.js — 34 languages, RTL, zero English leaks)
and ENTIU GLOBAL PRICING ENGINE (js/global-matrix.js — 33 currencies, FX 2026-11-28).
"""
import os
import json

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
V4_DIR = os.path.join(ROOT, "templates", "v4")
PROD_DIR = os.path.join(ROOT, "products")
os.makedirs(PROD_DIR, exist_ok=True)

IND_MAP = {
    "AUTO": ("Automotive", "Motoryzacja"),
    "GASTRO": ("Gastronomy & Dining", "Gastronomia"),
    "BUILD": ("Architecture & Construction", "Budownictwo"),
    "HOTEL": ("Hospitality & Hotels", "Hotelarstwo"),
    "BEAUTY": ("Beauty & Wellness", "Uroda i SPA"),
    "ESTATE": ("Real Estate", "Nieruchomości"),
    "PHOTO": ("Photography & Film", "Fotografia"),
    "LAW": ("Legal & Advisory", "Prawo i Finanse"),
    "CLINIC": ("Medical & Clinics", "Kliniki i Zdrowie"),
    "AGENCY": ("Creative & Tech Agencies", "Agencje Kreatywne"),
    "PLUMB": ("Plumbing & Heating", "Hydraulika i Ogrzewanie"),
    "SOLAR": ("Solar & Clean Energy", "Fotowoltaika i OZE"),
    "BARBER": ("Barbershops & Grooming", "Barber i Pielęgnacja"),
    "VET": ("Veterinary Clinics", "Weterynaria"),
    "FINANCE": ("Accounting & Finance", "Finanse i Księgowość"),
    "LOGISTICS": ("Freight & Logistics", "Transport i Logistyka"),
    "FITNESS": ("Fitness & Gyms", "Fitness i Siłownie"),
    "ACADEMY": ("Education & Academies", "Edukacja i Szkolenia"),
    "BAKERY": ("Artisan Bakeries & Cafes", "Piekarnie i Cukiernie"),
    "EVENTS": ("Events & Weddings", "Eventy i Wesela"),
}

def load_all_templates():
    items = []
    for tid in sorted(os.listdir(V4_DIR)):
        tdir = os.path.join(V4_DIR, tid)
        mp = os.path.join(tdir, "manifest.json")
        if not os.path.isfile(mp):
            continue
        m = json.load(open(mp, "r", encoding="utf-8"))
        parts = tid.split("-")
        ind_key = parts[1] if len(parts) >= 2 else "OTHER"
        ind_en, ind_pl = IND_MAP.get(ind_key, (m.get("industry", "Business"), m.get("industry", "Biznes")))
        pages = m.get("pages", [])
        if pages and isinstance(pages[0], dict):
            page_list = [p.get("file", p.get("filename", "")) for p in pages]
        else:
            page_list = list(pages)
        items.append({
            "id": tid,
            "brand": m.get("demo_brand", m.get("brand", tid)).replace(" (Sample)", ""),
            "industryKey": ind_key,
            "industry": ind_en,
            "industryPl": ind_pl,
            "style": m.get("creative_direction", m.get("style", "Editorial Premium")),
            "pages": page_list,
            "pageCount": len(page_list),
            "uniqueImages": int(m.get("unique_images", 8)),
            "version": m.get("version", "1.0.0"),
            "desktopImg": f"templates/v4/{tid}/screenshots/desktop_1440.webp",
            "mobileImg": f"templates/v4/{tid}/screenshots/mobile_375.png",
            "demoUrl": f"templates/v4/{tid}/index.html",
            "productUrl": f"products/{tid}.html",
            "zipPriceGbp": 15,
            "turnkeyPriceGbp": 60,
        })
    return items

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")

def build_product_pages(items):
    total_tpl = len(items)
    by_ind = {}
    for it in items:
        by_ind.setdefault(it["industryKey"], []).append(it)

    for it in items:
        tid = it["id"]
        related = [x for x in by_ind[it["industryKey"]] if x["id"] != tid]
        pages_html = "".join(
            f'<a href="../templates/v4/{tid}/{p}" data-tpl-link="../templates/v4/{tid}/{p}" target="_blank" class="flex items-center justify-between rounded-xl border border-zinc-200 bg-white px-4 py-2.5 text-xs font-semibold text-zinc-800 hover:border-zinc-950 transition min-w-0"><span class="truncate ltr-keep">{p}</span><span data-t="btn_live" class="text-emerald-700 shrink-0 ml-2">Live</span></a>'
            for p in it["pages"]
        )
        rel_html = "".join(f"""
        <a href="{r['id']}.html" data-preserve-lang="1" class="group rounded-2xl border border-zinc-200 bg-white overflow-hidden hover:border-zinc-950 hover:shadow-lg transition block min-w-0">
          <img src="../{r['desktopImg']}" alt="{r['brand']} preview" class="h-44 w-full object-cover border-b border-zinc-100" loading="lazy" />
          <div class="p-4">
            <div class="font-mono text-[10px] font-bold text-emerald-700 ltr-keep">{r['id']} · {r['pageCount']}P</div>
            <div class="mt-1 font-display text-sm font-extrabold text-zinc-950">{r['brand']}</div>
            <div class="text-[11px] text-zinc-500">{r['style']}</div>
          </div>
        </a>""" for r in related)

        schema = json.dumps({
            "@context": "https://schema.org",
            "@type": "Product",
            "name": f"{it['brand']} — {it['industry']} Multipage Website Template ({tid})",
            "sku": tid,
            "category": it["industry"],
            "description": f"{it['pageCount']}-page responsive HTML5 website template ({it['style']}) with {it['uniqueImages']} verified photos (zero reuse within ENTIU catalog), documentation, and commercial license.",
            "image": f"https://entiu.store/{it['desktopImg']}",
            "brand": {"@type": "Brand", "name": "ENTIU"},
            "offers": [
                {"@type": "Offer", "name": "Template ZIP Source Package", "price": "15.00", "priceCurrency": "GBP", "availability": "https://schema.org/InStock"},
                {"@type": "Offer", "name": "Turnkey Launch (1 Year Eligible Domain + Hosting + SSL)", "price": "60.00", "priceCurrency": "GBP", "availability": "https://schema.org/InStock"}
            ]
        }, indent=2)

        html = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{it['brand']} ({tid}) — {it['industry']} {it['pageCount']}-Page Website Template | ENTIU</title>
  <meta name="description" content="{it['brand']} ({tid}): {it['pageCount']}-page {it['industry']} website template in {it['style']} style with {it['uniqueImages']} verified photos. Instant ZIP or Turnkey launch." />
  <link rel="canonical" href="https://entiu.store/products/{tid}.html" />
  <link rel="icon" type="image/svg+xml" href="../favicon.svg" />
  <script type="application/ld+json">{schema}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="../css/entiu-tw.min.css?v=4.2" />
  <style>body{{background:#f6f6f7;color:#111113;font-family:'Inter',sans-serif;}}.font-display{{font-family:'Plus Jakarta Sans',sans-serif;}}</style>
</head>
<body class="min-h-screen flex flex-col">
  <header class="sticky top-0 z-40 border-b border-zinc-200 bg-white/95 backdrop-blur-xl">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 sm:px-5 py-3">
      <div class="flex items-center gap-5 min-w-0">
        <a href="../index.html" data-preserve-lang="1" class="flex items-center gap-2 shrink-0"><span class="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-950 font-display text-xs font-extrabold text-white">ES</span><span class="font-display text-[15px] font-extrabold">ENTIU<span class="text-zinc-600 font-semibold">.store</span></span></a>
        <nav class="hidden md:flex items-center gap-5 text-xs font-semibold text-zinc-600">
          <a href="../marketplace.html" data-preserve-lang="1" data-t="nav_marketplace" class="text-zinc-950 font-bold">Template Catalogue</a>
          <a href="../portal.html" data-preserve-lang="1" data-t="nav_portal" class="hover:text-zinc-950">Client Portal</a>
          <a href="../about.html" data-preserve-lang="1" data-t="nav_about" class="hover:text-zinc-950">About Us</a>
          <a href="../help.html" data-preserve-lang="1" data-t="nav_help" class="hover:text-zinc-950">Help Centre</a>
        </nav>
      </div>
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <a href="../marketplace.html" data-preserve-lang="1" data-t="nav_all_templates" data-t-vars='{{"count":{total_tpl}}}' class="rounded-full border border-zinc-200 bg-zinc-50 px-3 py-1.5 text-xs font-bold text-zinc-800 hover:bg-zinc-100 whitespace-nowrap">All {total_tpl} Templates</a>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 transition cursor-pointer shrink-0">
          <span data-t="nav_cart">Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-8 sm:py-10 flex-1 w-full">
    <nav aria-label="Breadcrumb" class="mb-6 text-xs text-zinc-600 flex flex-wrap items-center gap-2">
      <a href="../index.html" data-preserve-lang="1" data-t="nav_home" class="hover:text-zinc-950">Home</a><span>/</span>
      <a href="../marketplace.html" data-preserve-lang="1" data-t="nav_marketplace" class="hover:text-zinc-950">Template Catalogue</a><span>/</span>
      <a href="../marketplace.html?industry={it['industryKey']}" data-preserve-lang="1" data-t="ind_{it['industryKey']}" class="hover:text-zinc-950">{it['industry']}</a><span>/</span>
      <span class="font-semibold text-zinc-900 ltr-keep">{tid}</span>
    </nav>

    <div class="grid gap-8 lg:gap-10 lg:grid-cols-12 items-start">
      <div class="lg:col-span-8 space-y-6 min-w-0">
        <div class="rounded-2xl border border-zinc-200 bg-white overflow-hidden shadow-sm">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 px-4 py-2.5 bg-zinc-50 text-xs">
            <span class="font-mono font-bold text-zinc-700 min-w-0 truncate"><span class="ltr-keep">{tid}</span> · <span data-tpl-str="{it['style']}">{it['style']}</span></span>
            <div class="flex flex-wrap gap-1.5 shrink-0">
              <button type="button" onclick="showView('desktop')" id="btnDesk" data-t="view_desktop" class="rounded-full bg-zinc-950 text-white px-3 py-1 text-[11px] font-bold cursor-pointer">Desktop</button>
              <button type="button" onclick="showView('tablet')" id="btnTab" data-t="view_tablet" class="rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer">Tablet 768px</button>
              <button type="button" onclick="showView('mobile')" id="btnMob" data-t="view_mobile" class="rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer">Mobile 375px</button>
            </div>
          </div>
          <div id="viewDesk" dir="ltr" class="bg-white relative overflow-hidden" style="height:640px;">
            <iframe id="liveDeskFrame" title="{it['brand']} desktop live preview" src="../{it['demoUrl']}" style="position:absolute;top:0;left:0;width:1440px;height:1100px;border:0;transform-origin:top left;display:block;background:#fff;"></iframe>
          </div>
          <div id="viewTab" class="hidden bg-zinc-100 py-6 px-4 flex justify-center">
            <iframe id="liveTabFrame" title="{it['brand']} tablet live preview" data-src="../{it['demoUrl']}" class="w-[768px] max-w-full h-[580px] rounded-2xl border border-zinc-300 bg-white shadow-lg"></iframe>
          </div>
          <div id="viewMob" class="hidden bg-zinc-100 py-8 px-4 flex justify-center">
            <iframe id="liveMobFrame" title="{it['brand']} mobile live preview" data-src="../{it['demoUrl']}" class="w-[375px] max-w-full h-[640px] rounded-2xl border border-zinc-300 bg-white shadow-xl"></iframe>
          </div>
        </div>

        <section class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6">
          <h2 data-t="prod_subpages_h2" data-t-vars='{{"count":{it['pageCount']}}}' class="font-display text-lg font-extrabold text-zinc-950">Included Real Business Subpages ({it['pageCount']})</h2>
          <p data-t="prod_delivery_note" class="mt-1 text-xs text-zinc-600">Live Demo matches the exact 6-page ZIP structure. Demo brand names and prices are illustrative placeholders ready for your business details.</p>
          <div class="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">{pages_html}</div>
        </section>

        <section class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6 grid gap-6 sm:grid-cols-2 text-xs text-zinc-600">
          <div class="min-w-0">
            <h3 data-t="prod_specs_h2" class="font-display text-sm font-extrabold text-zinc-950 mb-2">Technical Specifications &amp; Licence</h3>
            <ul class="space-y-1.5">
              <li>✓ <span data-t="p_zip_l1">6 real business subpages (HTML5 + CSS + assets)</span></li>
              <li>✓ <span data-t="p_zip_l2">Verified photography with full licence &amp; attribution notes</span></li>
              <li>✓ <span data-t="p_zip_l3">Lifetime ownership — host free on Cloudflare Pages, Netlify or GitHub Pages</span></li>
              <li>✓ <span data-t="p_zip_l4">Step-by-step installation and customisation guide included</span></li>
            </ul>
          </div>
          <div class="min-w-0">
            <h3 data-t="pkg_turnkey_name" class="font-display text-sm font-extrabold text-zinc-950 mb-2">Turnkey Website &amp; Hosting</h3>
            <p data-t="prod_hosting_note" class="leading-relaxed">Static HTML5/CSS/JS — host free on Cloudflare Pages, Netlify or GitHub Pages, or choose Turnkey for managed hosting + eligible standard domain.</p>
          </div>
        </section>
      </div>

      <aside class="lg:col-span-4 space-y-5 lg:sticky lg:top-20 min-w-0">
        <div class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6 shadow-sm">
          <span class="inline-flex rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-800 ltr-keep">{tid} · ENTIU 4.2</span>
          <h1 class="mt-3 font-display text-2xl font-extrabold text-zinc-950">{it['brand']}</h1>
          <p class="mt-1 text-xs text-zinc-600"><span data-t="ind_{it['industryKey']}">{it['industry']}</span> · <span data-tpl-str="{it['style']}">{it['style']}</span></p>

          <!-- Independent Website Delivery Language Selector (Section 12 & 13) -->
          <div class="mt-4 rounded-xl border border-zinc-200 bg-zinc-50 p-3">
            <label for="tplLangSelect" data-t="prod_lang_label" class="block text-[11px] font-bold text-zinc-800">Website Delivery Language</label>
            <select id="tplLangSelect" class="mt-1.5 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs font-semibold text-zinc-900"></select>
            <p data-t="prod_lang_note" class="mt-1.5 text-[11px] text-zinc-600 leading-snug">Choose the language of your website template (independent of store language and currency).</p>
          </div>

          <div class="mt-4 space-y-3 border-t border-zinc-200 pt-4">
            <div class="rounded-xl border border-zinc-200 p-4">
              <div class="flex items-center justify-between gap-2"><span data-t="pkg_zip_name" class="text-xs font-bold text-zinc-900">Template ZIP</span><strong class="font-display text-lg text-zinc-950 ltr-keep"><span data-price-gbp="15">£15</span></strong></div>
              <p data-t="p_zip_desc" class="mt-1 text-[11px] text-zinc-600">Buy any 6-page template as a clean, ready-to-host HTML5 ZIP source package with documentation and commercial licence.</p>
            </div>
            <div class="rounded-xl border-2 border-zinc-950 bg-zinc-950 text-white p-4">
              <div class="flex items-center justify-between gap-2"><span data-t="pkg_turnkey_name" class="text-xs font-bold">Turnkey Website &amp; Hosting</span><strong class="font-display text-lg text-emerald-300 ltr-keep"><span data-price-gbp="60">£60</span></strong></div>
              <p data-t="p_tk_desc" class="mt-1 text-[11px] text-zinc-300">Complete turnkey launch with eligible standard domain, hosting and HTTPS SSL.</p>
            </div>
          </div>

          <div class="mt-5 space-y-2.5">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button type="button" onclick="addProductToCart('zip')" class="rounded-full border border-zinc-950 bg-white py-2.5 px-3 text-xs font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer"><span data-t="btn_add_zip" data-t-price-gbp="15">+ ZIP £15</span></button>
              <button type="button" onclick="addProductToCart('turnkey')" class="rounded-full bg-emerald-400 py-2.5 px-3 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer"><span data-t="btn_add_turnkey" data-t-price-gbp="60">+ Turnkey £60</span></button>
            </div>
            <a id="openDemoBtn" href="../{it['demoUrl']}" data-tpl-link="../{it['demoUrl']}" target="_blank" data-t="btn_open_demo" class="block w-full rounded-full bg-zinc-950 py-3 text-center text-xs font-extrabold text-white hover:bg-zinc-800 transition">Open 6-Page Demo</a>
            <div class="grid grid-cols-2 gap-2">
              <button type="button" onclick="toggleFav('{tid}')" id="favBtn" class="rounded-full border border-zinc-300 bg-white py-2.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer">♡ <span data-t="btn_favorites">Saved</span></button>
              <button type="button" onclick="addToCompare('{tid}')" id="cmpBtn" class="rounded-full border border-zinc-300 bg-white py-2.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer">⇄ <span data-t="btn_compare">Compare</span></button>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <section class="mt-16 border-t border-zinc-200 pt-10">
      <h2 data-t="prod_related_h2" class="font-display text-xl font-extrabold text-zinc-950 mb-6">Other Distinct Concepts in This Industry</h2>
      <div class="grid gap-6 sm:grid-cols-2">{rel_html}</div>
    </section>
  </main>

  <footer class="border-t border-zinc-200 bg-white py-8 text-xs text-zinc-600">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 flex flex-wrap justify-between gap-3">
      <span data-t="footer_copy">© 2026 ENTIU · entiu.store</span>
      <div class="flex flex-wrap gap-4">
        <a href="../legal/terms.html" data-preserve-lang="1" data-t="legal_terms" class="hover:underline">Terms</a>
        <a href="../legal/privacy.html" data-preserve-lang="1" data-t="legal_privacy" class="hover:underline">Privacy Policy</a>
        <a href="../legal/license.html" data-preserve-lang="1" data-t="legal_license" class="hover:underline">Licence</a>
        <a href="../legal/refunds.html" data-preserve-lang="1" data-t="legal_refunds" class="hover:underline">Refunds</a>
      </div>
    </div>
  </footer>
  <script src="../js/v4-catalog-data.js"></script>
  <script src="../js/lang-engine.js?v=4.2"></script>
  <script src="../js/global-matrix.js?v=4.2"></script>
  <script src="../js/template-i18n.js?v=4.2"></script>
  <script src="../js/cart.js?v=8"></script>
  <script src="../js/consent.js?v=4.2"></script>
  <script>
    let currentTplLang = 'en-gb';
    function getEffectiveTplLang() {{
      const sel = document.getElementById('tplLangSelect');
      if (sel && sel.value) return sel.value;
      if (window.EntiuGlobalMatrix && window.EntiuGlobalMatrix.getPrefs) {{
        const p = window.EntiuGlobalMatrix.getPrefs();
        if (p && p.templateLocale) return p.templateLocale;
      }}
      if (window.EntiuLang && window.EntiuLang.getLocale) return window.EntiuLang.getLocale();
      return 'en-gb';
    }}
    function scaleDesktopFrame() {{
      const wrap = document.getElementById('viewDesk');
      const frame = document.getElementById('liveDeskFrame');
      if (!wrap || !frame || wrap.classList.contains('hidden')) return;
      const w = wrap.clientWidth || 800;
      const scale = Math.min(1, w / 1440);
      frame.style.transform = `scale(${{scale}})`;
      frame.style.width = '1440px';
      frame.style.height = Math.round(640 / scale) + 'px';
    }}
    function pushLangToFrame(frame, lang) {{
      if (!frame) return;
      const baseSrc = frame.getAttribute('data-src') || frame.getAttribute('src') || '../{it['demoUrl']}';
      const cleanBase = baseSrc.split('?')[0];
      const nextSrc = cleanBase + '?tpl_lang=' + encodeURIComponent(lang);
      if (!frame.getAttribute('src')) {{
        frame.setAttribute('src', nextSrc);
        return;
      }}
      try {{
        if (frame.contentWindow) {{
          frame.contentWindow.postMessage({{ type: 'entiu:tpl_lang', lang }}, '*');
        }}
      }} catch (_) {{}}
      if (frame.getAttribute('src') !== nextSrc && !frame.dataset.loadedOnce) {{
        frame.setAttribute('src', nextSrc);
      }}
    }}
    function syncPreviewLang(lang) {{
      currentTplLang = lang || getEffectiveTplLang();
      const desk = document.getElementById('liveDeskFrame');
      const tab = document.getElementById('liveTabFrame');
      const mob = document.getElementById('liveMobFrame');
      pushLangToFrame(desk, currentTplLang);
      if (tab && tab.getAttribute('src')) pushLangToFrame(tab, currentTplLang);
      if (mob && mob.getAttribute('src')) pushLangToFrame(mob, currentTplLang);
      document.querySelectorAll('a[data-tpl-link]').forEach(a => {{
        const base = a.getAttribute('data-tpl-link');
        if (base) a.setAttribute('href', base + '?tpl_lang=' + encodeURIComponent(currentTplLang));
      }});
    }}
    function showView(v) {{
      document.getElementById('viewDesk').classList.toggle('hidden', v !== 'desktop');
      document.getElementById('viewTab').classList.toggle('hidden', v !== 'tablet');
      document.getElementById('viewMob').classList.toggle('hidden', v !== 'mobile');
      if (v === 'desktop') scaleDesktopFrame();
      if (v === 'tablet') {{
        const f = document.getElementById('liveTabFrame');
        if (f && !f.getAttribute('src')) f.setAttribute('src', (f.getAttribute('data-src') || '../{it['demoUrl']}') + '?tpl_lang=' + encodeURIComponent(currentTplLang));
        else pushLangToFrame(f, currentTplLang);
      }}
      if (v === 'mobile') {{
        const f = document.getElementById('liveMobFrame');
        if (f && !f.getAttribute('src')) f.setAttribute('src', (f.getAttribute('data-src') || '../{it['demoUrl']}') + '?tpl_lang=' + encodeURIComponent(currentTplLang));
        else pushLangToFrame(f, currentTplLang);
      }}
      ['btnDesk','btnTab','btnMob'].forEach((id, idx) => {{
        const active = (idx===0 && v==='desktop') || (idx===1 && v==='tablet') || (idx===2 && v==='mobile');
        document.getElementById(id).className = active
          ? 'rounded-full bg-zinc-950 text-white px-3 py-1 text-[11px] font-bold cursor-pointer'
          : 'rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer';
      }});
    }}
    let userPickedTplLang = false;
    function initTplLang() {{
      const sel = document.getElementById('tplLangSelect');
      if (!sel || !window.EntiuGlobalMatrix) return;
      const urlTplRaw = new URLSearchParams(window.location.search || '').get('tpl_lang');
      const urlTpl = (urlTplRaw && window.EntiuGlobal && window.EntiuGlobal.normalizeLocale)
        ? window.EntiuGlobal.normalizeLocale(urlTplRaw)
        : (urlTplRaw && window.EntiuLang && window.EntiuLang.normalizeLocale ? window.EntiuLang.normalizeLocale(urlTplRaw) : '');
      const gs = (window.EntiuGlobal && window.EntiuGlobal.getState) ? window.EntiuGlobal.getState() : null;
      const prefs = window.EntiuGlobalMatrix.getPrefs();
      const storeLoc = (window.EntiuLang && window.EntiuLang.getLocale && window.EntiuLang.getLocale()) || prefs.locale || 'en-gb';
      const initial = urlTpl || ((gs && gs.explicitTemplateLocale && gs.templateLocale) ? gs.templateLocale : (prefs.templateLocale || storeLoc));
      sel.innerHTML = window.EntiuGlobalMatrix.LOCALES.map(l => `<option value="${{l.code}}" ${{l.code===initial?'selected':''}}>${{l.name}}</option>`).join('');
      sel.addEventListener('change', () => {{
        userPickedTplLang = true;
        if (window.EntiuGlobal && window.EntiuGlobal.setTemplateLocale) window.EntiuGlobal.setTemplateLocale(sel.value);
        else window.EntiuGlobalMatrix.setPrefs({{ templateLocale: sel.value }});
        syncPreviewLang(sel.value);
      }});
      const desk = document.getElementById('liveDeskFrame');
      if (desk) {{
        desk.addEventListener('load', () => {{
          desk.dataset.loadedOnce = '1';
          pushLangToFrame(desk, currentTplLang);
        }});
      }}
      syncPreviewLang(initial);
    }}
    function addProductToCart(plan) {{
      const sel = document.getElementById('tplLangSelect');
      const tplLoc = sel ? sel.value : 'en-gb';
      window.EntiuCart.addItem('{tid}', plan, true, {{ templateLocale: tplLoc }});
    }}
    function getList(k){{try{{const v=JSON.parse(localStorage.getItem(k)||'[]');return Array.isArray(v)?v:[];}}catch{{return [];}}}}
    function setList(k,v){{try{{localStorage.setItem(k,JSON.stringify(v));}}catch{{}}}}
    function syncBtns(){{
      const favs = getList('entiu_v4_favs');
      const cmp = getList('entiu_v4_compare');
      const favLbl = window.EntiuLang && window.EntiuLang.isReady() ? window.EntiuLang.t('btn_favorites') : 'Saved';
      const cmpLbl = window.EntiuLang && window.EntiuLang.isReady() ? window.EntiuLang.t('btn_compare') : 'Compare';
      document.getElementById('favBtn').textContent = (favs.includes('{tid}') ? '♥ ' : '♡ ') + favLbl;
      document.getElementById('cmpBtn').textContent = (cmp.includes('{tid}') ? '✓ ' + cmpLbl + ' ('+cmp.length+')' : '⇄ ' + cmpLbl);
    }}
    function toggleFav(id){{ let l=getList('entiu_v4_favs'); l=l.includes(id)?l.filter(x=>x!==id):[id,...l]; setList('entiu_v4_favs',l); syncBtns(); }}
    function addToCompare(id){{ let l=getList('entiu_v4_compare'); l=l.includes(id)?l.filter(x=>x!==id):[...l,id].slice(-4); setList('entiu_v4_compare',l); syncBtns(); }}
    window.addEventListener('entiu:lang', (ev) => {{
      syncBtns();
      const gs = (window.EntiuGlobal && window.EntiuGlobal.getState) ? window.EntiuGlobal.getState() : null;
      const loc = ev && ev.detail && ev.detail.locale;
      if (loc && !userPickedTplLang && !(gs && gs.explicitTemplateLocale)) {{
        const sel = document.getElementById('tplLangSelect');
        if (sel) sel.value = loc;
        if (window.EntiuGlobalMatrix) window.EntiuGlobalMatrix.setPrefs({{ templateLocale: loc }});
        syncPreviewLang(loc);
      }}
    }});
    window.addEventListener('entiu:template-locale', (ev) => {{
      const tl = ev && ev.detail && ev.detail.templateLocale;
      if (tl) {{
        const sel = document.getElementById('tplLangSelect');
        if (sel) sel.value = tl;
        syncPreviewLang(tl);
      }}
    }});
    window.addEventListener('resize', scaleDesktopFrame);
    if (typeof ResizeObserver !== 'undefined') {{
      const wrap = document.getElementById('viewDesk');
      if (wrap) new ResizeObserver(scaleDesktopFrame).observe(wrap);
    }}
    initTplLang();
    scaleDesktopFrame();
    syncBtns();
  </script>
</body>
</html>"""
        write(os.path.join(PROD_DIR, f"{tid}.html"), html)

def build_marketplace(items):
    total_tpl = len(items)
    total_inds = len({x["industryKey"] for x in items})
    total_pages = sum(x["pageCount"] for x in items)
    total_imgs = sum(x["uniqueImages"] for x in items)

    write(os.path.join(ROOT, "js", "v4-catalog-data.js"), f"window.ENTIU_V4_CATALOG = {json.dumps(items, indent=2)};")

    write(os.path.join(ROOT, "marketplace.html"), f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ENTIU 4.2 — {total_tpl} Multipage Website Templates ({total_pages} Real Pages)</title>
  <meta name="description" content="Explore {total_tpl} multipage website templates across {total_inds} industries. Zero duplicates, verified photography, 6 real business pages per template, 34 languages and 33 currencies." />
  <link rel="canonical" href="https://entiu.store/marketplace.html" />
  <link rel="icon" type="image/svg+xml" href="favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="css/entiu-tw.min.css?v=4.2" />
  <style>body{{background:#f6f6f7;color:#111113;font-family:'Inter',sans-serif;}}.font-display{{font-family:'Plus Jakarta Sans',sans-serif;}}</style>
</head>
<body class="min-h-screen flex flex-col">
  <header class="sticky top-0 z-40 border-b border-zinc-200 bg-white/95 backdrop-blur-xl">
    <div class="mx-auto flex max-w-7xl flex-wrap xl:flex-nowrap items-center justify-between gap-2.5 px-4 sm:px-5 py-3">
      <div class="flex items-center gap-4 min-w-0">
        <a href="index.html" data-preserve-lang="1" class="flex items-center gap-2 shrink-0"><span class="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-950 font-display text-xs font-extrabold text-white">ES</span><span class="font-display text-[15px] font-extrabold">ENTIU<span class="text-zinc-600 font-semibold">.store</span></span></a>
        <nav class="hidden lg:flex items-center gap-4 text-xs font-semibold text-zinc-600">
          <a href="index.html" data-preserve-lang="1" data-t="nav_home" class="hover:text-zinc-950 whitespace-nowrap">Home</a>
          <a href="marketplace.html" data-preserve-lang="1" class="text-zinc-950 font-bold whitespace-nowrap"><span data-t="nav_marketplace">Template Catalogue</span> ({total_tpl})</a>
          <a href="blog/index.html" data-preserve-lang="1" data-t="nav_blog" class="hover:text-zinc-950 whitespace-nowrap">Blog &amp; Guides</a>
          <a href="portal.html" data-preserve-lang="1" data-t="nav_portal" class="hover:text-zinc-950 whitespace-nowrap">Client Portal</a>
          <a href="about.html" data-preserve-lang="1" data-t="nav_about" class="hover:text-zinc-950 whitespace-nowrap">About Us</a>
          <a href="help.html" data-preserve-lang="1" data-t="nav_help" class="hover:text-zinc-950 whitespace-nowrap">Help Centre</a>
        </nav>
      </div>
      <div class="flex flex-wrap xl:flex-nowrap items-center gap-1.5 sm:gap-2 min-w-0 shrink-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <div id="clientPortalSlot" class="min-w-0"></div>
        <button id="favFilterBtn" type="button" onclick="toggleFavOnly()" class="rounded-full border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer shrink-0 whitespace-nowrap">♥ <span data-t="btn_favorites">Saved</span> (<span id="favCount">0</span>)</button>
        <button id="cmpOpenBtn" type="button" onclick="openCompareModal()" class="rounded-full border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-bold text-zinc-900 hover:border-zinc-950 cursor-pointer shrink-0 whitespace-nowrap">⇄ <span data-t="btn_compare">Compare</span> (<span id="cmpCount">0</span>)</button>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer shrink-0 whitespace-nowrap">
          <span data-t="nav_cart">Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>

  <section class="border-b border-zinc-800 bg-[#090b10] text-white">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-10 flex flex-wrap items-end justify-between gap-6">
      <div class="min-w-0">
        <div data-t="mkt_kicker" class="text-[11px] font-bold uppercase tracking-widest text-emerald-400">ENTIU GLOBAL 4.2 · QUALITY VERIFIED ({total_tpl}/{total_tpl})</div>
        <h1 data-t="mkt_h1" class="mt-2 font-display text-3xl sm:text-4xl font-extrabold tracking-tight">Multipage Business Website Catalogue</h1>
        <p data-t="mkt_sub" class="mt-2 max-w-2xl text-xs sm:text-sm text-zinc-300">{total_tpl} structurally distinct 6-page websites across {total_inds} industries ({total_pages} real business pages, {total_imgs} verified images).</p>
      </div>
      <div class="w-full sm:w-80 min-w-0">
        <input id="mpSearch" type="text" data-t-placeholder="mkt_search_ph" placeholder="Search industry, style, brand, or ID..." class="w-full rounded-full border border-white/15 bg-zinc-900 px-4 py-2.5 text-xs text-white placeholder-zinc-400 focus:border-emerald-400 focus:outline-none" />
      </div>
    </div>
  </section>

  <section class="sticky top-[60px] z-30 border-b border-zinc-200 bg-[#f6f6f7]/95 backdrop-blur-md">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-3 flex flex-wrap items-center justify-between gap-3">
      <div id="indPills" class="flex flex-wrap gap-1.5 min-w-0 min-h-[76px]"></div>
      <div class="flex flex-wrap items-center gap-2 text-xs shrink-0">
        <label for="mpSort" data-t="mkt_sort_label" class="font-semibold text-zinc-600">Sort:</label>
        <select id="mpSort" class="rounded-full border border-zinc-300 bg-white px-3 py-1 text-xs font-bold text-zinc-800 cursor-pointer">
          <option value="default" data-t="mkt_sort_default">Featured</option>
          <option value="az" data-t="mkt_sort_az">Name A–Z</option>
          <option value="industry" data-t="mkt_sort_industry">Industry</option>
        </select>
        <span id="mpCount" class="font-semibold text-zinc-600">{total_tpl}</span>
        <button type="button" onclick="resetAll()" data-t="mkt_reset" class="rounded-full border border-zinc-300 bg-white px-3 py-1 font-bold text-zinc-700 hover:text-zinc-950 cursor-pointer">Reset</button>
      </div>
    </div>
  </section>

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-8 flex-1 w-full">
    <div id="mpGrid" class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 min-h-[1400px]"></div>
    <div id="mpEmpty" class="hidden rounded-2xl border border-dashed border-zinc-300 bg-white p-12 text-center text-sm text-zinc-600">
      <div data-t="mkt_empty_title" class="font-bold text-zinc-900">No templates match your filter</div>
      <p data-t="mkt_empty_sub" class="mt-1 text-xs text-zinc-500">Try clearing your search term or switching back to all 20 industries.</p>
      <button type="button" onclick="resetAll()" data-t="mkt_reset" class="mt-3 rounded-full bg-zinc-950 px-4 py-1.5 text-xs font-bold text-white cursor-pointer">Reset</button>
    </div>
  </main>

  <!-- Side-by-Side Comparison Modal -->
  <div id="cmpModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-black/60 p-4 backdrop-blur-xs">
    <div class="w-full max-w-5xl max-h-[88vh] overflow-y-auto rounded-3xl bg-white p-5 sm:p-6 shadow-2xl">
      <div class="flex items-center justify-between gap-3 border-b border-zinc-200 pb-4">
        <div class="min-w-0">
          <h2 data-t="compare_title" class="font-display text-xl font-extrabold text-zinc-950">Side-by-Side Template Comparison</h2>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <button type="button" onclick="clearCompare()" data-t="compare_clear" class="rounded-full border border-zinc-200 px-3 py-1 text-xs font-bold text-zinc-600 hover:text-rose-600 cursor-pointer">Clear</button>
          <button type="button" onclick="closeCompareModal()" class="rounded-full border border-zinc-200 px-2.5 py-1 text-xs font-bold text-zinc-600 hover:text-zinc-950 cursor-pointer">✕</button>
        </div>
      </div>
      <div id="cmpBody" class="mt-5 overflow-x-auto"></div>
    </div>
  </div>

  <footer class="border-t border-zinc-200 bg-white py-8 text-xs text-zinc-600">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 flex flex-wrap justify-between gap-3">
      <span data-t="footer_copy">© 2026 ENTIU · entiu.store</span>
      <div class="flex flex-wrap gap-4">
        <a href="legal/terms.html" data-preserve-lang="1" data-t="legal_terms" class="hover:underline">Terms</a>
        <a href="legal/privacy.html" data-preserve-lang="1" data-t="legal_privacy" class="hover:underline">Privacy Policy</a>
        <a href="legal/cookies.html" data-preserve-lang="1" data-t="legal_cookies" class="hover:underline">Cookies</a>
        <a href="legal/license.html" data-preserve-lang="1" data-t="legal_license" class="hover:underline">Licence</a>
      </div>
    </div>
  </footer>

  <script src="js/v4-catalog-data.js"></script>
  <script src="js/lang-engine.js?v=4.2"></script>
  <script src="js/global-matrix.js?v=4.2"></script>
  <script src="js/template-i18n.js?v=4.2"></script>
  <script src="js/cart.js?v=8"></script>
  <script src="js/portal.js?v=2"></script>
  <script src="js/consent.js?v=4.2"></script>
  <script>
    const DATA = window.ENTIU_V4_CATALOG || [];
    const params = new URLSearchParams(window.location.search);
    const state = {{ industry: params.get("industry") || "ALL", q: (params.get("q") || "").toLowerCase(), favOnly: false, sort: "default" }};

    function tr(key, vars, fb) {{
      if (window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady()) {{
        const v = window.EntiuLang.t(key, vars);
        if (v && v !== "[" + key + "]") return v;
      }}
      return fb;
    }}
    function indLabel(key, fb) {{ return tr("ind_" + key, null, fb); }}
    function getList(k){{try{{const v=JSON.parse(localStorage.getItem(k)||"[]");return Array.isArray(v)?v:[];}}catch{{return [];}}}}
    function setList(k,v){{try{{localStorage.setItem(k,JSON.stringify(v));}}catch{{}}}}
    function fmtGbp(g) {{
      if (window.EntiuGlobalMatrix && typeof window.EntiuGlobalMatrix.convertFromGbp === "function") {{
        return window.EntiuGlobalMatrix.convertFromGbp(g).formatted;
      }}
      return "£" + g;
    }}

    function renderPills() {{
      const inds = [["ALL", tr("mkt_all_industries", {{ count: DATA.length }}, `All 20 Industries (${{DATA.length}})`)]];
      const seen = new Set();
      DATA.forEach(x => {{ if (!seen.has(x.industryKey)) {{ seen.add(x.industryKey); inds.push([x.industryKey, indLabel(x.industryKey, x.industry)]); }} }});
      document.getElementById("indPills").innerHTML = inds.map(([k, lbl]) => `
        <button type="button" onclick="setInd('${{k}}')" class="rounded-full px-3 py-1.5 text-xs font-bold transition cursor-pointer ${{state.industry===k ? 'bg-zinc-950 text-white' : 'border border-zinc-200 bg-white text-zinc-700 hover:border-zinc-900'}}">${{lbl}}</button>
      `).join("");
    }}

    function setInd(k) {{ state.industry = k; renderPills(); renderGrid(); }}
    function toggleFavOnly() {{ state.favOnly = !state.favOnly; renderGrid(); }}
    function resetAll() {{ state.industry = "ALL"; state.q = ""; state.favOnly = false; state.sort = "default"; document.getElementById("mpSearch").value = ""; document.getElementById("mpSort").value = "default"; renderPills(); renderGrid(); }}
    function toggleFav(id) {{ let l=getList("entiu_v4_favs"); l=l.includes(id)?l.filter(x=>x!==id):[id,...l]; setList("entiu_v4_favs",l); renderGrid(); }}
    function toggleCompare(id) {{ let l=getList("entiu_v4_compare"); l=l.includes(id)?l.filter(x=>x!==id):[...l,id].slice(-4); setList("entiu_v4_compare",l); renderGrid(); }}
    function clearCompare() {{ setList("entiu_v4_compare", []); renderGrid(); openCompareModal(); }}

    function renderGrid() {{
      const favs = getList("entiu_v4_favs");
      const cmp = getList("entiu_v4_compare");
      const locParam = window.EntiuLang && window.EntiuLang.getLocale ? ("?lang=" + window.EntiuLang.getLocale()) : "";
      document.getElementById("favCount").textContent = favs.length;
      document.getElementById("cmpCount").textContent = cmp.length;
      document.getElementById("favFilterBtn").className = state.favOnly
        ? "rounded-full bg-rose-600 px-2.5 py-1.5 text-xs font-bold text-white cursor-pointer shrink-0 whitespace-nowrap"
        : "rounded-full border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer shrink-0 whitespace-nowrap";

      let filtered = DATA.filter(x => {{
        if (state.industry !== "ALL" && x.industryKey !== state.industry) return false;
        if (state.favOnly && !favs.includes(x.id)) return false;
        if (state.q) {{
          const locInd = indLabel(x.industryKey, x.industry);
          const hay = `${{x.id}} ${{x.brand}} ${{x.industry}} ${{x.industryPl}} ${{locInd}} ${{x.style}} ${{x.pages.join(" ")}}`.toLowerCase();
          if (!hay.includes(state.q)) return false;
        }}
        return true;
      }});
      if (state.sort === "az") filtered = filtered.slice().sort((a, b) => a.brand.localeCompare(b.brand));
      else if (state.sort === "industry") filtered = filtered.slice().sort((a, b) => indLabel(a.industryKey, a.industry).localeCompare(indLabel(b.industryKey, b.industry)));

      document.getElementById("mpCount").textContent = tr("mkt_showing_count", {{ shown: filtered.length, total: DATA.length }}, `${{filtered.length}} of ${{DATA.length}} templates`);
      document.getElementById("mpEmpty").classList.toggle("hidden", filtered.length > 0);
      const detLbl = tr("btn_details", null, "Details");
      const liveLbl = tr("btn_live", null, "Live");
      const favTitle = tr("btn_favorites", null, "Saved");
      const cmpTitle = tr("btn_compare", null, "Compare");

      document.getElementById("mpGrid").innerHTML = filtered.map(x => `
        <article class="rounded-2xl border border-zinc-200 bg-white overflow-hidden shadow-2xs hover:shadow-xl hover:border-zinc-900 transition flex flex-col min-w-0">
          <a href="${{x.productUrl}}${{locParam}}" class="block relative h-52 overflow-hidden bg-zinc-900 border-b border-zinc-100">
            <img src="${{x.desktopImg}}" alt="${{x.brand}} preview" class="h-full w-full object-cover" loading="lazy" />
            <span class="absolute left-3 top-3 rounded-full bg-zinc-950/85 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-300 ltr-keep">${{x.id}} · ${{tr("mkt_pages_badge", {{ count: x.pageCount }}, x.pageCount + " PAGES")}}</span>
          </a>
          <div class="p-4 flex-1 flex flex-col justify-between gap-3">
            <div>
              <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600">${{indLabel(x.industryKey, x.industry)}}</div>
              <a href="${{x.productUrl}}${{locParam}}" class="mt-0.5 block font-display text-base font-extrabold text-zinc-950 hover:underline">${{x.brand}}</a>
              <p class="mt-1 text-xs text-zinc-600"><span data-tpl-str="${{x.style}}">${{x.style}}</span> · ${{tr("mkt_photos_meta", {{ count: x.uniqueImages }}, x.uniqueImages + " verified photos")}}</p>
            </div>
            <div class="space-y-2.5 pt-3 border-t border-zinc-100">
              <div class="grid grid-cols-2 gap-1.5">
                <button type="button" onclick="EntiuCart.addItem('${{x.id}}','zip',false)" class="rounded-full border border-zinc-900 bg-white px-2.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer">${{tr("btn_add_zip", {{ price: fmtGbp(x.zipPriceGbp) }}, "+ ZIP " + fmtGbp(x.zipPriceGbp))}}</button>
                <button type="button" onclick="EntiuCart.addItem('${{x.id}}','turnkey',false)" class="rounded-full bg-emerald-400 px-2.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer">${{tr("btn_add_turnkey", {{ price: fmtGbp(x.turnkeyPriceGbp) }}, "+ Turnkey " + fmtGbp(x.turnkeyPriceGbp))}}</button>
              </div>
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex flex-wrap gap-1.5">
                  <a href="${{x.productUrl}}${{locParam}}" class="rounded-full bg-zinc-950 px-3.5 py-1.5 text-[11px] font-bold text-white hover:bg-zinc-800">${{detLbl}}</a>
                  <a href="${{x.demoUrl}}?tpl_lang=${{encodeURIComponent(window.EntiuLang && window.EntiuLang.getLocale ? window.EntiuLang.getLocale() : 'en-gb')}}" target="_blank" class="rounded-full border border-zinc-200 px-3 py-1.5 text-[11px] font-bold text-zinc-800 hover:border-zinc-950">${{liveLbl}} ↗</a>
                </div>
                <div class="flex gap-1 shrink-0">
                  <button type="button" data-action="fav" onclick="toggleFav('${{x.id}}')" title="${{favTitle}}" class="rounded-full border px-2.5 py-1 text-xs cursor-pointer ${{favs.includes(x.id)?'border-rose-500 text-rose-600 bg-rose-50':'border-zinc-200 text-zinc-500 hover:text-zinc-950'}}">${{favs.includes(x.id)?'♥':'♡'}}</button>
                  <button type="button" data-action="compare" onclick="toggleCompare('${{x.id}}')" title="${{cmpTitle}}" class="rounded-full border px-2.5 py-1 text-[11px] font-bold cursor-pointer ${{cmp.includes(x.id)?'border-emerald-600 bg-emerald-50 text-emerald-800':'border-zinc-200 text-zinc-600 hover:text-zinc-950'}}">⇄</button>
                </div>
              </div>
            </div>
          </div>
        </article>`).join("");
      if (window.EntiuTplI18n && typeof window.EntiuTplI18n.apply === "function") {{
        const loc = (window.EntiuLang && window.EntiuLang.getLocale && window.EntiuLang.getLocale()) || "en-gb";
        window.EntiuTplI18n.apply(loc);
      }}
    }}

    function openCompareModal() {{
      const ids = getList("entiu_v4_compare");
      const items = ids.map(id => DATA.find(x => x.id === id)).filter(Boolean);
      const body = document.getElementById("cmpBody");
      if (!items.length) {{
        body.innerHTML = `<div class="p-8 text-center text-xs text-zinc-600">${{tr("compare_empty", null, "Select up to 4 templates using the Compare button to inspect them side by side.")}}</div>`;
      }} else {{
        body.innerHTML = `
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-zinc-200">
                <th class="p-3 text-zinc-600 uppercase text-[10px]">${{tr("cmp_col1", null, "Feature")}}</th>
                ${{items.map(x => `<th class="p-3"><img src="${{x.desktopImg}}" alt="${{x.brand}} preview" class="h-24 w-40 object-cover rounded-lg border border-zinc-200 mb-2" /><div class="font-display font-extrabold text-zinc-950">${{x.brand}}</div><div class="font-mono text-[10px] text-emerald-700 ltr-keep">${{x.id}}</div></th>`).join("")}}
              </tr>
            </thead>
            <tbody class="divide-y divide-zinc-100">
              <tr><td class="p-3 font-bold text-zinc-700">${{tr("mkt_sort_industry", null, "Industry")}}</td>${{items.map(x => `<td class="p-3">${{indLabel(x.industryKey, x.industry)}}</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">${{tr("mkt_pages_badge", {{ count: 6 }}, "6 PAGES")}}</td>${{items.map(x => `<td class="p-3 font-mono text-[10px] text-zinc-600 ltr-keep">${{x.pages.join(", ")}}</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">${{tr("nav_pricing", null, "Pricing")}}</td>${{items.map(x => `<td class="p-3 font-bold ltr-keep">${{fmtGbp(x.zipPriceGbp)}} ZIP / ${{fmtGbp(x.turnkeyPriceGbp)}}</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">${{tr("btn_details", null, "Details")}}</td>${{items.map(x => `<td class="p-3"><a href="${{x.productUrl}}" class="inline-block rounded-full bg-zinc-950 px-3 py-1 text-[11px] font-bold text-white">${{tr("btn_details", null, "Details")}}</a></td>`).join("")}}</tr>
            </tbody>
          </table>`;
      }}
      const m = document.getElementById("cmpModal");
      m.classList.remove("hidden"); m.classList.add("flex");
    }}
    function closeCompareModal() {{ const m = document.getElementById("cmpModal"); m.classList.add("hidden"); m.classList.remove("flex"); }}

    document.getElementById("mpSearch").addEventListener("input", e => {{ state.q = e.target.value.trim().toLowerCase(); renderGrid(); }});
    document.getElementById("mpSort").addEventListener("change", e => {{ state.sort = e.target.value; renderGrid(); }});
    if (state.q) document.getElementById("mpSearch").value = params.get("q");
    function refreshMarketplace() {{
      renderPills();
      renderGrid();
      const m = document.getElementById("cmpModal");
      if (m && !m.classList.contains("hidden")) openCompareModal();
    }}
    window.addEventListener("entiu:prefs", refreshMarketplace);
    window.addEventListener("entiu:lang", refreshMarketplace);
    renderPills();
    renderGrid();
  </script>
</body>
</html>""")

def build_about_and_help(items):
    total_tpl = len(items)
    total_inds = len({x["industryKey"] for x in items})

    write(os.path.join(ROOT, "about.html"), f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>About ENTIU — Global Multipage Business Websites</title>
  <meta name="description" content="Learn how ENTIU builds structurally distinct 6-page business website templates across 20 industries, 34 languages and 33 currencies." />
  <link rel="canonical" href="https://entiu.store/about.html" />
  <link rel="icon" type="image/svg+xml" href="favicon.svg" />
  <link rel="stylesheet" href="css/entiu-tw.min.css?v=4.2" />
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col">
  <header class="border-b border-zinc-200 bg-white sticky top-0 z-40">
    <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3.5">
      <div class="flex items-center gap-5 min-w-0">
        <a href="index.html" data-preserve-lang="1" class="font-extrabold tracking-tight text-zinc-950 shrink-0">ENTIU<span class="text-zinc-600 font-semibold">.store</span></a>
        <nav class="hidden sm:flex gap-5 text-xs font-semibold text-zinc-600">
          <a href="marketplace.html" data-preserve-lang="1" data-t="nav_marketplace" class="hover:text-zinc-950">Template Catalogue</a>
          <a href="help.html" data-preserve-lang="1" data-t="nav_help" class="hover:text-zinc-950">Help Centre</a>
          <a href="index.html" data-preserve-lang="1" data-t="nav_home" class="hover:text-zinc-950">Home</a>
        </nav>
      </div>
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <div id="clientPortalSlot" class="min-w-0"></div>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer shrink-0">
          <span data-t="nav_cart">Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>
  <main class="mx-auto max-w-5xl px-4 sm:px-6 py-12 sm:py-14 flex-1 space-y-10 w-full">
    <div>
      <div data-t="nav_about" class="text-xs font-bold uppercase tracking-widest text-emerald-700">About Us</div>
      <h1 data-t="hero_h1_top" class="mt-2 text-3xl sm:text-4xl font-extrabold tracking-tight text-zinc-950">Your business website,</h1>
      <p data-t="hero_sub" class="mt-4 max-w-2xl text-sm text-zinc-600 leading-relaxed">Explore 60 architecturally distinct 6-page websites across 20 global industries.</p>
    </div>
    <div class="grid gap-4 sm:grid-cols-2">
      <div class="rounded-2xl border border-zinc-200 bg-white p-6 flex items-center justify-between gap-4">
        <div>
          <div data-t="pkg_zip_name" class="text-xs font-bold uppercase tracking-wider text-zinc-600">Template ZIP</div>
          <div class="mt-1 text-2xl font-extrabold text-zinc-950 ltr-keep"><span data-price-gbp="15">£15</span> <span data-t="pkg_zip_sub" class="text-xs font-medium text-zinc-600">one-time</span></div>
        </div>
        <a href="marketplace.html" data-preserve-lang="1" data-t="cta_explore_marketplace" class="rounded-full border border-zinc-950 px-4 py-2 text-xs font-bold text-zinc-950 hover:bg-zinc-950 hover:text-white transition shrink-0">Explore Template Catalogue</a>
      </div>
      <div class="rounded-2xl border border-zinc-950 bg-zinc-950 text-white p-6 flex items-center justify-between gap-4">
        <div>
          <div data-t="pkg_turnkey_name" class="text-xs font-bold uppercase tracking-wider text-emerald-400">Turnkey Website &amp; Hosting</div>
          <div class="mt-1 text-2xl font-extrabold ltr-keep"><span data-price-gbp="60">£60</span> <span data-t="pkg_turnkey_sub" class="text-xs font-medium text-zinc-400">/ year all-in</span></div>
        </div>
        <a href="marketplace.html" data-preserve-lang="1" data-t="cta_explore_marketplace" class="rounded-full bg-emerald-400 px-4 py-2 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition shrink-0">Explore Template Catalogue</a>
      </div>
    </div>
    <div class="grid gap-6 md:grid-cols-3">
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 data-t="p_zip_l1" class="font-bold text-zinc-950">6 real business subpages</h2><p data-t="prod_delivery_note" class="mt-2 text-xs text-zinc-600 leading-relaxed">Live Demo matches the exact 6-page ZIP structure.</p></div>
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 data-t="p_zip_l2" class="font-bold text-zinc-950">Verified photography</h2><p data-t="p_zip_desc" class="mt-2 text-xs text-zinc-600 leading-relaxed">Commercial documentation &amp; attribution included.</p></div>
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 data-t="trust_global" class="font-bold text-zinc-950">34 Languages × 33 Currencies</h2><p data-t="hubs_sub" class="mt-2 text-xs text-zinc-600 leading-relaxed">Independent language and currency preferences worldwide.</p></div>
    </div>
  </main>
  <footer class="border-t border-zinc-200 bg-white py-6 text-xs text-zinc-600">
    <div class="mx-auto max-w-5xl px-4 sm:px-6 flex flex-wrap justify-between gap-3"><span data-t="footer_copy">© 2026 ENTIU · entiu.store</span><a href="legal/company.html" data-preserve-lang="1" data-t="legal_company" class="hover:underline">Company Info</a></div>
  </footer>
  <script src="js/lang-engine.js?v=4.2"></script>
  <script src="js/global-matrix.js?v=4.2"></script>
  <script src="js/cart.js?v=8"></script>
  <script src="js/portal.js?v=2"></script>
  <script src="js/consent.js?v=4.2"></script>
</body>
</html>""")

    write(os.path.join(ROOT, "help.html"), """<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Help Centre — ENTIU</title>
  <meta name="description" content="Answers on ENTIU templates, ZIP installation, turnkey launches, domains, hosting, Stripe billing, refunds, and licensing." />
  <link rel="canonical" href="https://entiu.store/help.html" />
  <link rel="icon" type="image/svg+xml" href="favicon.svg" />
  <link rel="stylesheet" href="css/entiu-tw.min.css?v=4.2" />
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col">
  <header class="border-b border-zinc-200 bg-white sticky top-0 z-40">
    <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3.5">
      <div class="flex items-center gap-5 min-w-0">
        <a href="index.html" data-preserve-lang="1" class="font-extrabold tracking-tight text-zinc-950 shrink-0">ENTIU<span class="text-zinc-600 font-semibold">.store</span></a>
        <nav class="hidden sm:flex gap-5 text-xs font-semibold text-zinc-600">
          <a href="marketplace.html" data-preserve-lang="1" data-t="nav_marketplace" class="hover:text-zinc-950">Template Catalogue</a>
          <a href="about.html" data-preserve-lang="1" data-t="nav_about" class="hover:text-zinc-950">About Us</a>
          <a href="index.html" data-preserve-lang="1" data-t="nav_home" class="hover:text-zinc-950">Home</a>
        </nav>
      </div>
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <div id="clientPortalSlot" class="min-w-0"></div>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer shrink-0">
          <span data-t="nav_cart">Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>
  <main class="mx-auto max-w-5xl px-4 sm:px-6 py-12 flex-1 w-full">
    <div data-t="nav_help" class="text-xs font-bold uppercase tracking-widest text-emerald-700">Help Centre</div>
    <h1 data-t="faq_h2" class="mt-2 text-3xl font-extrabold text-zinc-950">Clear Answers Before You Order</h1>
    <div class="mt-4 flex flex-wrap items-center gap-3 rounded-2xl border border-zinc-200 bg-white px-4 py-3 text-xs text-zinc-600">
      <strong class="text-zinc-950"><span data-t="pkg_zip_name">Template ZIP</span> <span data-price-gbp="15" class="ltr-keep">£15</span></strong>
      <span>·</span>
      <strong class="text-zinc-950"><span data-t="pkg_turnkey_name">Turnkey Website &amp; Hosting</span> <span data-price-gbp="60" class="ltr-keep">£60</span></strong>
      <span>·</span>
      <span class="text-emerald-700 font-bold ltr-keep">WELCOME10 (-10%)</span>
    </div>
    <input id="helpSearch" type="text" data-t-placeholder="mkt_search_ph" placeholder="Search topics: ZIP, domain, hosting, Stripe..." class="mt-5 w-full rounded-2xl border border-zinc-300 bg-white px-4 py-3 text-xs focus:border-zinc-950 focus:outline-none" />
    <div id="helpList" class="mt-8 grid gap-4 md:grid-cols-2"></div>
  </main>
  <footer class="border-t border-zinc-200 bg-white py-6 text-xs text-zinc-600">
    <div class="mx-auto max-w-5xl px-4 sm:px-6 flex flex-wrap justify-between gap-3"><span data-t="footer_copy">© 2026 ENTIU · entiu.store</span><div class="flex flex-wrap gap-4"><a href="legal/terms.html" data-preserve-lang="1" data-t="legal_terms" class="hover:underline">Terms</a><a href="legal/refunds.html" data-preserve-lang="1" data-t="legal_refunds" class="hover:underline">Refunds</a></div></div>
  </footer>
  <script src="js/lang-engine.js?v=4.2"></script>
  <script src="js/global-matrix.js?v=4.2"></script>
  <script src="js/cart.js?v=8"></script>
  <script src="js/portal.js?v=2"></script>
  <script src="js/consent.js?v=4.2"></script>
  <script>
    function tr(k, fb) {
      if (window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady()) {
        const v = window.EntiuLang.t(k);
        if (v && v !== "[" + k + "]") return v;
      }
      return fb;
    }
    function getArticles() {
      return [
        [tr("pkg_zip_name", "Template ZIP"), tr("faq_q1", "How much does a business website cost?"), tr("faq_a1", "£15 one-time ZIP or £60/yr Turnkey.")],
        [tr("pkg_turnkey_name", "Turnkey Launch"), tr("faq_q2", "How quickly will my website launch?"), tr("faq_a2", "Turnkey websites launch within 24 hours of brief confirmation.")],
        [tr("trust_stripe", "Stripe & WELCOME10"), tr("step1_t", "Pay Securely via Stripe"), tr("step1_d", "Pay securely via Stripe with Visa, Mastercard, Apple Pay, Google Pay, BLIK or Revolut Pay. Use WELCOME10 for -10%.")],
        [tr("trust_domain_ssl", "Domains & Hosting"), tr("step3_t", "Live Under Your Domain"), tr("step3_d", "Eligible standard domain registration, HTTPS SSL, and static edge hosting.")],
        [tr("legal_license", "Licence"), tr("prod_specs_h2", "Technical Specifications & Licence"), tr("p_zip_desc", "Clean HTML5 ZIP package with commercial licence and attributions.")],
        [tr("legal_refunds", "Refunds"), tr("faq_q3", "Mobile & SEO"), tr("faq_a3", "Semantic HTML5, responsive from 320px to 2560px, Schema.org metadata and WCAG 2.2 AA contrast.")]
      ];
    }
    function render(q){
      const list = getArticles().filter(a => !q || a.join(" ").toLowerCase().includes(q));
      document.getElementById("helpList").innerHTML = list.map(a => `
        <article class="rounded-2xl border border-zinc-200 bg-white p-5">
          <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-700">${a[0]}</div>
          <h2 class="mt-1 text-sm font-extrabold text-zinc-950">${a[1]}</h2>
          <p class="mt-2 text-xs text-zinc-600 leading-relaxed">${a[2]}</p>
        </article>`).join("");
    }
    document.getElementById("helpSearch").addEventListener("input", e => render(e.target.value.trim().toLowerCase()));
    window.addEventListener("entiu:lang", () => render(document.getElementById("helpSearch").value.trim().toLowerCase()));
    render("");
  </script>
</body>
</html>""")

if __name__ == "__main__":
    items = load_all_templates()
    build_product_pages(items)
    build_marketplace(items)
    build_about_and_help(items)
    manifest = json.load(open(os.path.join(ROOT, "locales", "manifest.json"), "r", encoding="utf-8"))
    hubs = [l["code"] for l in manifest["locales"]]
    urls = [
        ("https://entiu.store/", "1.0", "weekly"),
        ("https://entiu.store/marketplace.html", "0.95", "weekly"),
        ("https://entiu.store/about.html", "0.7", "monthly"),
        ("https://entiu.store/help.html", "0.7", "monthly"),
    ] + [(f"https://entiu.store/{h}/", "0.9", "weekly") for h in hubs] + [(f"https://entiu.store/products/{it['id']}.html", "0.85", "monthly") for it in items]
    bdir = os.path.join(ROOT, "blog")
    if os.path.isdir(bdir):
        if os.path.isfile(os.path.join(bdir, "index.html")):
            urls.append(("https://entiu.store/blog/index.html", "0.85", "weekly"))
        for entry in sorted(os.listdir(bdir)):
            ep = os.path.join(bdir, entry)
            if os.path.isfile(ep) and entry.endswith(".html") and entry != "index.html":
                urls.append((f"https://entiu.store/blog/{entry}", "0.75", "monthly"))
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    xml += "\n".join(f"  <url><loc>{u}</loc><changefreq>{cf}</changefreq><priority>{pr}</priority></url>" for u, pr, cf in urls)
    xml += "\n</urlset>\n"
    write(os.path.join(ROOT, "sitemap.xml"), xml)
    print(f"Built {len(items)} localized product pages, marketplace.html, about.html, help.html, js/v4-catalog-data.js, and sitemap.xml ({len(urls)} URLs across 34 hubs).")
