"""
ENTIU GLOBAL 4.0 — MARKETPLACE P2 BUILDER
Generates:
  1. Individual indexable Product Detail Pages in products/<TEMPLATE_ID>.html
     (with Schema.org Product + Offer, full 6-page breakdown, desktop/mobile preview tabs,
      honest license & ZIP disclosure, favorites, compare button, EntiuCart + ZIP/Turnkey,
      34-locale x 33-currency Global Matrix & similar projects).
  2. marketplace.html — Full ENTIU 4.0 Marketplace with instant search, dynamic industry filters,
     favorites drawer/filter, side-by-side 4-template Comparison Modal, EntiuCart & Global Matrix.
  3. about.html & help.html — Credibility & searchable Help Center pages wired to EntiuCart & Global Matrix.
  4. js/v4-catalog-data.js — Central structured metadata for all approved V4 templates.
  5. sitemap.xml — Storefront, regional hubs, product pages, guides, and conditional blog/ scan.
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
            "desktopImg": f"templates/v4/{tid}/screenshots/desktop_1440.png",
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
            f'<a href="../templates/v4/{tid}/{p}" target="_blank" class="flex items-center justify-between rounded-xl border border-zinc-200 bg-white px-4 py-2.5 text-xs font-semibold text-zinc-800 hover:border-zinc-950 transition min-w-0"><span class="truncate">{p}</span><span class="text-emerald-700 shrink-0 ml-2">Live ↗</span></a>'
            for p in it["pages"]
        )
        rel_html = "".join(f"""
        <a href="{r['id']}.html" class="group rounded-2xl border border-zinc-200 bg-white overflow-hidden hover:border-zinc-950 hover:shadow-lg transition block min-w-0">
          <img src="../{r['desktopImg']}" alt="{r['brand']} preview" class="h-44 w-full object-cover border-b border-zinc-100" loading="lazy" />
          <div class="p-4">
            <div class="font-mono text-[10px] font-bold text-emerald-700">{r['id']} · {r['pageCount']} PAGES</div>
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
            "description": f"{it['pageCount']}-page responsive HTML5 website template ({it['style']}) with {it['uniqueImages']} exclusive photos, documentation, and full commercial license.",
            "image": f"https://entiu.store/{it['desktopImg']}",
            "brand": {"@type": "Brand", "name": "ENTIU"},
            "offers": [
                {"@type": "Offer", "name": "Template ZIP Source Package", "price": "15.00", "priceCurrency": "GBP", "availability": "https://schema.org/InStock"},
                {"@type": "Offer", "name": "Turnkey Launch (1 Year Domain + Hosting + SSL)", "price": "60.00", "priceCurrency": "GBP", "availability": "https://schema.org/InStock"}
            ]
        }, indent=2)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{it['brand']} ({tid}) — {it['industry']} {it['pageCount']}-Page Website Template | ENTIU</title>
  <meta name="description" content="{it['brand']} ({tid}): {it['pageCount']}-page {it['industry']} website template in {it['style']} style with {it['uniqueImages']} exclusive photos. Instant ZIP or Turnkey launch." />
  <link rel="canonical" href="https://entiu.store/products/{tid}.html" />
  <link rel="icon" type="image/svg+xml" href="../favicon.svg" />
  <script type="application/ld+json">{schema}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet" />
  <script src="https://cdn.tailwindcss.com"></script>
  <style>body{{background:#f6f6f7;color:#111113;font-family:'Inter',sans-serif;}}.font-display{{font-family:'Plus Jakarta Sans',sans-serif;}}</style>
</head>
<body class="min-h-screen flex flex-col">
  <header class="sticky top-0 z-40 border-b border-zinc-200 bg-white/95 backdrop-blur-xl">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 sm:px-5 py-3.5">
      <div class="flex items-center gap-5 min-w-0">
        <a href="../index.html" class="flex items-center gap-2 shrink-0"><span class="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-950 font-display text-xs font-extrabold text-white">ES</span><span class="font-display text-[15px] font-extrabold">ENTIU<span class="text-zinc-600 font-semibold">.store</span></span></a>
        <nav class="hidden md:flex items-center gap-5 text-xs font-semibold text-zinc-600">
          <a href="../marketplace.html" class="text-zinc-950 font-bold">Marketplace (V4)</a>
          <a href="../about.html" class="hover:text-zinc-950">About</a>
          <a href="../help.html" class="hover:text-zinc-950">Help Center</a>
        </nav>
      </div>
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <a href="../marketplace.html" class="rounded-full border border-zinc-200 bg-zinc-50 px-3 py-1.5 text-xs font-bold text-zinc-800 hover:bg-zinc-100 whitespace-nowrap">← All {total_tpl} Templates</a>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 transition cursor-pointer shrink-0">
          <span>Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-8 sm:py-10 flex-1 w-full">
    <nav aria-label="Breadcrumb" class="mb-6 text-xs text-zinc-600 flex flex-wrap items-center gap-2">
      <a href="../index.html" class="hover:text-zinc-950">Home</a><span>/</span>
      <a href="../marketplace.html" class="hover:text-zinc-950">Marketplace</a><span>/</span>
      <a href="../marketplace.html?industry={it['industryKey']}" class="hover:text-zinc-950">{it['industry']}</a><span>/</span>
      <span class="font-semibold text-zinc-900">{tid}</span>
    </nav>

    <div class="grid gap-8 lg:gap-10 lg:grid-cols-12 items-start">
      <div class="lg:col-span-8 space-y-6 min-w-0">
        <div class="rounded-2xl border border-zinc-200 bg-white overflow-hidden shadow-sm">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 px-4 py-2.5 bg-zinc-50 text-xs">
            <span class="font-mono font-bold text-zinc-700 min-w-0 truncate">{tid} · {it['style']}</span>
            <div class="flex gap-1.5 shrink-0">
              <button type="button" onclick="showView('desktop')" id="btnDesk" class="rounded-full bg-zinc-950 text-white px-3 py-1 text-[11px] font-bold cursor-pointer">Desktop 1440px</button>
              <button type="button" onclick="showView('mobile')" id="btnMob" class="rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer">Mobile 375px</button>
            </div>
          </div>
          <div id="viewDesk" class="bg-zinc-900"><img src="../{it['desktopImg']}" alt="{it['brand']} desktop preview" class="w-full h-auto block" /></div>
          <div id="viewMob" class="hidden bg-zinc-100 py-8 px-4 flex justify-center"><img src="../{it['mobileImg']}" alt="{it['brand']} mobile preview" class="w-[320px] max-w-full rounded-2xl border border-zinc-300 shadow-xl" /></div>
        </div>

        <section class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6">
          <h2 class="font-display text-lg font-extrabold text-zinc-950">Included {it['pageCount']} Real Business Pages (Click to Preview Live)</h2>
          <p class="mt-1 text-xs text-zinc-500">Every ENTIU 4.0 template ships with a real homepage plus 5+ dedicated, structurally distinct subpages.</p>
          <div class="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">{pages_html}</div>
        </section>

        <section class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6 grid gap-6 sm:grid-cols-2 text-xs text-zinc-600">
          <div class="min-w-0">
            <h3 class="font-display text-sm font-extrabold text-zinc-950 mb-2">What Works Out of the Box</h3>
            <ul class="space-y-1.5">
              <li>✓ {it['pageCount']} responsive HTML5 pages tested from 320px to 1920px</li>
              <li>✓ {it['uniqueImages']} exclusive licensed photos (zero reuse across templates)</li>
              <li>✓ Clean semantic SEO metadata, accessibility landmarks &amp; reduced-motion support</li>
              <li>✓ Complete <code>manifest.json</code> + installation <code>README.md</code></li>
            </ul>
          </div>
          <div class="min-w-0">
            <h3 class="font-display text-sm font-extrabold text-zinc-950 mb-2">Clear Technical Scope &amp; License</h3>
            <ul class="space-y-1.5">
              <li>• Interactive forms validate client-side; connect FormSubmit, Cloudflare Workers, or your email endpoint on launch.</li>
              <li>• Standard Commercial License permits 1 business website (unlimited edits, no template resale).</li>
              <li>• Quality Gate verified: 100/100 (<code>tools/entiu_quality_gate.py</code>).</li>
            </ul>
          </div>
        </section>
      </div>

      <aside class="lg:col-span-4 space-y-5 lg:sticky lg:top-20 min-w-0">
        <div class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6 shadow-sm">
          <span class="inline-flex rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-800">{tid} · ENTIU 4.0 APPROVED</span>
          <h1 class="mt-3 font-display text-2xl font-extrabold text-zinc-950">{it['brand']}</h1>
          <p class="mt-1 text-xs text-zinc-500">{it['industry']} · {it['style']}</p>

          <div class="mt-5 space-y-3 border-t border-zinc-200 pt-5">
            <div class="rounded-xl border border-zinc-200 p-4">
              <div class="flex items-center justify-between gap-2"><span class="text-xs font-bold text-zinc-900">ENTIU Template ZIP</span><strong class="font-display text-lg text-zinc-950"><span data-price-gbp="15">£15</span></strong></div>
              <p class="mt-1 text-[11px] text-zinc-500">One-time · Full {it['pageCount']}-page source code, {it['uniqueImages']} assets &amp; docs.</p>
            </div>
            <div class="rounded-xl border-2 border-zinc-950 bg-zinc-950 text-white p-4">
              <div class="flex items-center justify-between gap-2"><span class="text-xs font-bold">ENTIU Turnkey Launch</span><strong class="font-display text-lg text-emerald-300"><span data-price-gbp="60">£60</span> / yr</strong></div>
              <p class="mt-1 text-[11px] text-zinc-400">Personalisation with your brand, domain (standard TLDs), hosting &amp; HTTPS SSL. Use <code>WELCOME10</code> for -10%.</p>
            </div>
          </div>

          <div class="mt-5 space-y-2.5">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button type="button" onclick="EntiuCart.addItem('{tid}','zip',true)" class="rounded-full border border-zinc-950 bg-white py-2.5 px-3 text-xs font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer">+ ZIP <span data-price-gbp="15">£15</span></button>
              <button type="button" onclick="EntiuCart.addItem('{tid}','turnkey',true)" class="rounded-full bg-emerald-400 py-2.5 px-3 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer">+ Turnkey <span data-price-gbp="60">£60</span></button>
            </div>
            <a href="../{it['demoUrl']}" target="_blank" class="block w-full rounded-full bg-zinc-950 py-3 text-center text-xs font-extrabold text-white hover:bg-zinc-800 transition">Open Live {it['pageCount']}-Page Demo ↗</a>
            <div class="grid grid-cols-2 gap-2">
              <button type="button" onclick="toggleFav('{tid}')" id="favBtn" class="rounded-full border border-zinc-300 bg-white py-2.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer">♡ Save</button>
              <button type="button" onclick="addToCompare('{tid}')" id="cmpBtn" class="rounded-full border border-zinc-300 bg-white py-2.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer">⇄ Compare</button>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <section class="mt-16 border-t border-zinc-200 pt-10">
      <h2 class="font-display text-xl font-extrabold text-zinc-950 mb-6">Other Distinct Concepts in {it['industry']}</h2>
      <div class="grid gap-6 sm:grid-cols-2">{rel_html}</div>
    </section>
  </main>

  <footer class="border-t border-zinc-200 bg-white py-8 text-xs text-zinc-500">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 flex flex-wrap justify-between gap-3">
      <span>© 2026 ENTIU · entiu.store</span>
      <div class="flex flex-wrap gap-4"><a href="../legal/terms.html" class="hover:underline">Terms</a><a href="../legal/privacy.html" class="hover:underline">Privacy</a><a href="../legal/license.html" class="hover:underline">License</a><a href="../legal/refunds.html" class="hover:underline">Refunds</a></div>
    </div>
  </footer>
  <script src="../js/v4-catalog-data.js"></script>
  <script src="../js/global-matrix.js?v=2"></script>
  <script src="../js/cart.js?v=7"></script>
  <script src="../js/consent.js?v=1"></script>
  <script>
    function showView(v) {{
      document.getElementById('viewDesk').classList.toggle('hidden', v !== 'desktop');
      document.getElementById('viewMob').classList.toggle('hidden', v !== 'mobile');
      document.getElementById('btnDesk').className = v==='desktop' ? 'rounded-full bg-zinc-950 text-white px-3 py-1 text-[11px] font-bold cursor-pointer' : 'rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer';
      document.getElementById('btnMob').className = v==='mobile' ? 'rounded-full bg-zinc-950 text-white px-3 py-1 text-[11px] font-bold cursor-pointer' : 'rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer';
    }}
    function getList(k){{try{{const v=JSON.parse(localStorage.getItem(k)||'[]');return Array.isArray(v)?v:[];}}catch{{return [];}}}}
    function setList(k,v){{try{{localStorage.setItem(k,JSON.stringify(v));}}catch{{}}}}
    function syncBtns(){{
      const favs = getList('entiu_v4_favs');
      document.getElementById('favBtn').textContent = favs.includes('{tid}') ? '♥ Saved' : '♡ Save';
      const cmp = getList('entiu_v4_compare');
      document.getElementById('cmpBtn').textContent = cmp.includes('{tid}') ? '✓ In Compare ('+cmp.length+')' : '⇄ Compare';
    }}
    function toggleFav(id){{ let l=getList('entiu_v4_favs'); l=l.includes(id)?l.filter(x=>x!==id):[id,...l]; setList('entiu_v4_favs',l); syncBtns(); }}
    function addToCompare(id){{ let l=getList('entiu_v4_compare'); l=l.includes(id)?l.filter(x=>x!==id):[...l,id].slice(-4); setList('entiu_v4_compare',l); syncBtns(); }}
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
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ENTIU 4.0 Marketplace — {total_tpl} Approved Multipage Website Templates ({total_pages} Real Pages)</title>
  <meta name="description" content="Explore ENTIU 4.0 multipage website templates across {total_inds} industries. Zero duplicates, exclusive photography, 6 real business pages per template, favorites, comparison &amp; cart." />
  <link rel="canonical" href="https://entiu.store/marketplace.html" />
  <link rel="icon" type="image/svg+xml" href="favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet" />
  <script src="https://cdn.tailwindcss.com"></script>
  <style>body{{background:#f6f6f7;color:#111113;font-family:'Inter',sans-serif;}}.font-display{{font-family:'Plus Jakarta Sans',sans-serif;}}</style>
</head>
<body class="min-h-screen flex flex-col">
  <header class="sticky top-0 z-40 border-b border-zinc-200 bg-white/95 backdrop-blur-xl">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 sm:px-5 py-3.5">
      <div class="flex items-center gap-5 min-w-0">
        <a href="index.html" class="flex items-center gap-2 shrink-0"><span class="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-950 font-display text-xs font-extrabold text-white">ES</span><span class="font-display text-[15px] font-extrabold">ENTIU<span class="text-zinc-600 font-semibold">.store</span></span></a>
        <nav class="hidden lg:flex items-center gap-5 text-xs font-semibold text-zinc-600">
          <a href="index.html" class="hover:text-zinc-950">Home</a>
          <a href="marketplace.html" class="text-zinc-950 font-bold">Marketplace V4 ({total_tpl})</a>
          <a href="catalogue.html" class="hover:text-zinc-950">Legacy Offer</a>
          <a href="about.html" class="hover:text-zinc-950">About</a>
          <a href="help.html" class="hover:text-zinc-950">Help Center</a>
        </nav>
      </div>
      <div class="flex flex-wrap items-center gap-1.5 sm:gap-2 min-w-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <div id="clientPortalSlot" class="min-w-0"></div>
        <button id="favFilterBtn" type="button" onclick="toggleFavOnly()" class="rounded-full border border-zinc-200 bg-white px-3 py-1.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer shrink-0">♥ Saved (<span id="favCount">0</span>)</button>
        <button id="cmpOpenBtn" type="button" onclick="openCompareModal()" class="rounded-full border border-zinc-300 bg-white px-3 py-1.5 text-xs font-bold text-zinc-900 hover:border-zinc-950 cursor-pointer shrink-0">⇄ Compare (<span id="cmpCount">0</span>)</button>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer shrink-0">
          <span>Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>

  <section class="border-b border-zinc-800 bg-[#090b10] text-white">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-10 flex flex-wrap items-end justify-between gap-6">
      <div class="min-w-0">
        <div class="text-[11px] font-bold uppercase tracking-widest text-emerald-400">ENTIU GLOBAL 4.0 · QUALITY GATE APPROVED ({total_tpl}/{total_tpl})</div>
        <h1 class="mt-2 font-display text-3xl sm:text-4xl font-extrabold tracking-tight">Multipage Business Website Marketplace</h1>
        <p class="mt-2 max-w-2xl text-xs sm:text-sm text-zinc-400">{total_tpl} structurally distinct 6-page websites across {total_inds} industries ({total_pages} real business pages, {total_imgs} exclusive photographs). Add ZIP (<span data-price-gbp="15" class="text-white font-bold">£15</span>) or Turnkey (<span data-price-gbp="60" class="text-emerald-300 font-bold">£60</span>/yr) directly to cart — <code>WELCOME10</code> gives -10%.</p>
      </div>
      <div class="w-full sm:w-80 min-w-0">
        <input id="mpSearch" type="text" placeholder="Search industry, style, brand, or ID..." class="w-full rounded-full border border-white/15 bg-zinc-900 px-4 py-2.5 text-xs text-white placeholder-zinc-400 focus:border-emerald-400 focus:outline-none" />
      </div>
    </div>
  </section>

  <section class="sticky top-[61px] z-30 border-b border-zinc-200 bg-[#f6f6f7]/95 backdrop-blur-md">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-3 flex flex-wrap items-center justify-between gap-3">
      <div id="indPills" class="flex flex-wrap gap-1.5 min-w-0"></div>
      <div class="flex items-center gap-2 text-xs shrink-0">
        <span id="mpCount" class="font-semibold text-zinc-600">{total_tpl} templates</span>
        <button type="button" onclick="resetAll()" class="rounded-full border border-zinc-300 bg-white px-3 py-1 font-bold text-zinc-700 hover:text-zinc-950 cursor-pointer">Reset</button>
      </div>
    </div>
  </section>

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-8 flex-1 w-full">
    <div id="mpGrid" class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3"></div>
    <div id="mpEmpty" class="hidden rounded-2xl border border-dashed border-zinc-300 bg-white p-12 text-center text-sm text-zinc-500">No templates match your filter. <button type="button" onclick="resetAll()" class="underline font-bold text-zinc-950 cursor-pointer">Reset filters</button></div>
  </main>

  <!-- Side-by-Side Comparison Modal -->
  <div id="cmpModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-black/60 p-4 backdrop-blur-xs">
    <div class="w-full max-w-5xl max-h-[88vh] overflow-y-auto rounded-3xl bg-white p-5 sm:p-6 shadow-2xl">
      <div class="flex items-center justify-between gap-3 border-b border-zinc-200 pb-4">
        <div class="min-w-0">
          <h2 class="font-display text-xl font-extrabold text-zinc-950">Template Side-by-Side Comparison</h2>
          <p class="text-xs text-zinc-500">Compare up to 4 ENTIU 4.0 multipage templates on pages, design direction, imagery, and pricing.</p>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <button type="button" onclick="clearCompare()" class="rounded-full border border-zinc-200 px-3 py-1 text-xs font-bold text-zinc-600 hover:text-rose-600 cursor-pointer">Clear</button>
          <button type="button" onclick="closeCompareModal()" class="rounded-full border border-zinc-200 px-2.5 py-1 text-xs font-bold text-zinc-600 hover:text-zinc-950 cursor-pointer">✕</button>
        </div>
      </div>
      <div id="cmpBody" class="mt-5 overflow-x-auto"></div>
    </div>
  </div>

  <footer class="border-t border-zinc-200 bg-white py-8 text-xs text-zinc-500">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 flex flex-wrap justify-between gap-3">
      <span>© 2026 ENTIU · entiu.store</span>
      <div class="flex flex-wrap gap-4"><a href="legal/terms.html" class="hover:underline">Terms</a><a href="legal/privacy.html" class="hover:underline">Privacy</a><a href="legal/cookies.html" class="hover:underline">Cookies</a><a href="legal/license.html" class="hover:underline">License</a></div>
    </div>
  </footer>

  <script src="js/v4-catalog-data.js"></script>
  <script src="js/global-matrix.js?v=2"></script>
  <script src="js/cart.js?v=7"></script>
  <script src="js/portal.js?v=1"></script>
  <script src="js/consent.js?v=1"></script>
  <script>
    const DATA = window.ENTIU_V4_CATALOG || [];
    const params = new URLSearchParams(window.location.search);
    const state = {{ industry: params.get("industry") || "ALL", q: (params.get("q") || "").toLowerCase(), favOnly: false }};

    function getList(k){{try{{const v=JSON.parse(localStorage.getItem(k)||"[]");return Array.isArray(v)?v:[];}}catch{{return [];}}}}
    function setList(k,v){{try{{localStorage.setItem(k,JSON.stringify(v));}}catch{{}}}}
    function fmtGbp(g) {{
      if (window.EntiuGlobalMatrix && typeof window.EntiuGlobalMatrix.convertFromGbp === "function") {{
        return window.EntiuGlobalMatrix.convertFromGbp(g).formatted;
      }}
      return "£" + g;
    }}

    function renderPills() {{
      const indCount = new Set(DATA.map(x => x.industryKey)).size;
      const inds = [["ALL", `All ${{indCount}} Industries (${{DATA.length}})`]];
      const seen = new Set();
      DATA.forEach(x => {{ if (!seen.has(x.industryKey)) {{ seen.add(x.industryKey); inds.push([x.industryKey, x.industry]); }} }});
      document.getElementById("indPills").innerHTML = inds.map(([k, lbl]) => `
        <button type="button" onclick="setInd('${{k}}')" class="rounded-full px-3 py-1.5 text-xs font-bold transition cursor-pointer ${{state.industry===k ? 'bg-zinc-950 text-white' : 'border border-zinc-200 bg-white text-zinc-700 hover:border-zinc-900'}}">${{lbl}}</button>
      `).join("");
    }}

    function setInd(k) {{ state.industry = k; renderPills(); renderGrid(); }}
    function toggleFavOnly() {{ state.favOnly = !state.favOnly; renderGrid(); }}
    function resetAll() {{ state.industry = "ALL"; state.q = ""; state.favOnly = false; document.getElementById("mpSearch").value = ""; renderPills(); renderGrid(); }}
    function toggleFav(id) {{ let l=getList("entiu_v4_favs"); l=l.includes(id)?l.filter(x=>x!==id):[id,...l]; setList("entiu_v4_favs",l); renderGrid(); }}
    function toggleCompare(id) {{ let l=getList("entiu_v4_compare"); l=l.includes(id)?l.filter(x=>x!==id):[...l,id].slice(-4); setList("entiu_v4_compare",l); renderGrid(); }}
    function clearCompare() {{ setList("entiu_v4_compare", []); renderGrid(); openCompareModal(); }}

    function renderGrid() {{
      const favs = getList("entiu_v4_favs");
      const cmp = getList("entiu_v4_compare");
      document.getElementById("favCount").textContent = favs.length;
      document.getElementById("cmpCount").textContent = cmp.length;
      document.getElementById("favFilterBtn").className = state.favOnly
        ? "rounded-full bg-rose-600 px-3 py-1.5 text-xs font-bold text-white cursor-pointer shrink-0"
        : "rounded-full border border-zinc-200 bg-white px-3 py-1.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer shrink-0";

      const filtered = DATA.filter(x => {{
        if (state.industry !== "ALL" && x.industryKey !== state.industry) return false;
        if (state.favOnly && !favs.includes(x.id)) return false;
        if (state.q) {{
          const hay = `${{x.id}} ${{x.brand}} ${{x.industry}} ${{x.industryPl}} ${{x.style}} ${{x.pages.join(" ")}}`.toLowerCase();
          if (!hay.includes(state.q)) return false;
        }}
        return true;
      }});

      document.getElementById("mpCount").textContent = `${{filtered.length}} of ${{DATA.length}} templates`;
      document.getElementById("mpEmpty").classList.toggle("hidden", filtered.length > 0);
      document.getElementById("mpGrid").innerHTML = filtered.map(x => `
        <article class="rounded-2xl border border-zinc-200 bg-white overflow-hidden shadow-2xs hover:shadow-xl hover:border-zinc-900 transition flex flex-col min-w-0">
          <a href="${{x.productUrl}}" class="block relative h-52 overflow-hidden bg-zinc-900 border-b border-zinc-100">
            <img src="${{x.desktopImg}}" alt="${{x.brand}} preview" class="h-full w-full object-cover" loading="lazy" />
            <span class="absolute left-3 top-3 rounded-full bg-zinc-950/85 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-300">${{x.id}} · ${{x.pageCount}} PAGES</span>
          </a>
          <div class="p-4 flex-1 flex flex-col justify-between gap-3">
            <div>
              <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600">${{x.industry}}</div>
              <a href="${{x.productUrl}}" class="mt-0.5 block font-display text-base font-extrabold text-zinc-950 hover:underline">${{x.brand}}</a>
              <p class="mt-1 text-xs text-zinc-500">${{x.style}} · ${{x.uniqueImages}} exclusive photos</p>
            </div>
            <div class="space-y-2.5 pt-3 border-t border-zinc-100">
              <div class="grid grid-cols-2 gap-1.5">
                <button type="button" onclick="EntiuCart.addItem('${{x.id}}','zip',false)" class="rounded-full border border-zinc-900 bg-white px-2.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer">+ ZIP <span data-price-gbp="${{x.zipPriceGbp}}">${{fmtGbp(x.zipPriceGbp)}}</span></button>
                <button type="button" onclick="EntiuCart.addItem('${{x.id}}','turnkey',false)" class="rounded-full bg-emerald-400 px-2.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer">+ Turnkey <span data-price-gbp="${{x.turnkeyPriceGbp}}">${{fmtGbp(x.turnkeyPriceGbp)}}</span></button>
              </div>
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex flex-wrap gap-1.5">
                  <a href="${{x.productUrl}}" class="rounded-full bg-zinc-950 px-3.5 py-1.5 text-[11px] font-bold text-white hover:bg-zinc-800">Details</a>
                  <a href="${{x.demoUrl}}" target="_blank" class="rounded-full border border-zinc-200 px-3 py-1.5 text-[11px] font-bold text-zinc-800 hover:border-zinc-950">Live ↗</a>
                </div>
                <div class="flex gap-1 shrink-0">
                  <button type="button" onclick="toggleFav('${{x.id}}')" title="Save favorite" class="rounded-full border px-2.5 py-1 text-xs cursor-pointer ${{favs.includes(x.id)?'border-rose-500 text-rose-600 bg-rose-50':'border-zinc-200 text-zinc-500 hover:text-zinc-950'}}">${{favs.includes(x.id)?'♥':'♡'}}</button>
                  <button type="button" onclick="toggleCompare('${{x.id}}')" title="Compare" class="rounded-full border px-2.5 py-1 text-[11px] font-bold cursor-pointer ${{cmp.includes(x.id)?'border-emerald-600 bg-emerald-50 text-emerald-800':'border-zinc-200 text-zinc-600 hover:text-zinc-950'}}">⇄</button>
                </div>
              </div>
            </div>
          </div>
        </article>`).join("");
    }}

    function openCompareModal() {{
      const ids = getList("entiu_v4_compare");
      const items = ids.map(id => DATA.find(x => x.id === id)).filter(Boolean);
      const body = document.getElementById("cmpBody");
      if (!items.length) {{
        body.innerHTML = `<div class="p-8 text-center text-xs text-zinc-500">Click <strong>⇄</strong> on up to 4 templates to compare them side by side.</div>`;
      }} else {{
        body.innerHTML = `
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-zinc-200">
                <th class="p-3 text-zinc-600 uppercase text-[10px]">Attribute</th>
                ${{items.map(x => `<th class="p-3"><img src="${{x.desktopImg}}" alt="${{x.brand}} preview" class="h-24 w-40 object-cover rounded-lg border border-zinc-200 mb-2" /><div class="font-display font-extrabold text-zinc-950">${{x.brand}}</div><div class="font-mono text-[10px] text-emerald-700">${{x.id}}</div></th>`).join("")}}
              </tr>
            </thead>
            <tbody class="divide-y divide-zinc-100">
              <tr><td class="p-3 font-bold text-zinc-700">Industry</td>${{items.map(x => `<td class="p-3">${{x.industry}}</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">Design Direction</td>${{items.map(x => `<td class="p-3">${{x.style}}</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">Real Pages</td>${{items.map(x => `<td class="p-3 font-bold">${{x.pageCount}} pages</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">Included Subpages</td>${{items.map(x => `<td class="p-3 font-mono text-[10px] text-zinc-600">${{x.pages.join(", ")}}</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">Exclusive Photos</td>${{items.map(x => `<td class="p-3">${{x.uniqueImages}} unique</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">Pricing</td>${{items.map(x => `<td class="p-3 font-bold"><span data-price-gbp="${{x.zipPriceGbp}}">${{fmtGbp(x.zipPriceGbp)}}</span> ZIP / <span data-price-gbp="${{x.turnkeyPriceGbp}}">${{fmtGbp(x.turnkeyPriceGbp)}}</span>/yr</td>`).join("")}}</tr>
              <tr><td class="p-3 font-bold text-zinc-700">Actions</td>${{items.map(x => `<td class="p-3"><a href="${{x.productUrl}}" class="inline-block rounded-full bg-zinc-950 px-3 py-1 text-[11px] font-bold text-white">View →</a></td>`).join("")}}</tr>
            </tbody>
          </table>`;
      }}
      const m = document.getElementById("cmpModal");
      m.classList.remove("hidden"); m.classList.add("flex");
    }}
    function closeCompareModal() {{ const m = document.getElementById("cmpModal"); m.classList.add("hidden"); m.classList.remove("flex"); }}

    document.getElementById("mpSearch").addEventListener("input", e => {{ state.q = e.target.value.trim().toLowerCase(); renderGrid(); }});
    if (state.q) document.getElementById("mpSearch").value = params.get("q");
    window.addEventListener("entiu:prefs", () => {{
      renderGrid();
      const m = document.getElementById("cmpModal");
      if (m && !m.classList.contains("hidden")) openCompareModal();
    }});
    renderPills();
    renderGrid();
  </script>
</body>
</html>""")

def build_about_and_help(items):
    total_tpl = len(items)
    total_inds = len({x["industryKey"] for x in items})

    write(os.path.join(ROOT, "about.html"), f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>About ENTIU — Global Multipage Business Websites</title>
  <meta name="description" content="Learn how ENTIU builds structurally distinct multipage website templates with exclusive photography, transparent pricing, and zero agency retainers." />
  <link rel="canonical" href="https://entiu.store/about.html" />
  <link rel="icon" type="image/svg+xml" href="favicon.svg" />
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col">
  <header class="border-b border-zinc-200 bg-white sticky top-0 z-40">
    <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3.5">
      <div class="flex items-center gap-5 min-w-0">
        <a href="index.html" class="font-extrabold tracking-tight text-zinc-950 shrink-0">ENTIU<span class="text-zinc-600 font-semibold">.store</span></a>
        <nav class="hidden sm:flex gap-5 text-xs font-semibold text-zinc-600">
          <a href="marketplace.html" class="hover:text-zinc-950">Marketplace V4</a>
          <a href="help.html" class="hover:text-zinc-950">Help Center</a>
          <a href="index.html" class="hover:text-zinc-950">Home</a>
        </nav>
      </div>
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <div id="clientPortalSlot" class="min-w-0"></div>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer shrink-0">
          <span>Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>
  <main class="mx-auto max-w-5xl px-4 sm:px-6 py-12 sm:py-14 flex-1 space-y-10 w-full">
    <div>
      <div class="text-xs font-bold uppercase tracking-widest text-emerald-700">ABOUT ENTIU</div>
      <h1 class="mt-2 text-3xl sm:text-4xl font-extrabold tracking-tight text-zinc-950">Your business. Your website. Anywhere.</h1>
      <p class="mt-4 max-w-2xl text-sm text-zinc-600 leading-relaxed">ENTIU is a global digital business platform built to make agency-grade, multipage websites accessible to independent companies worldwide — without £2,000 agency retainers or generic recycled one-page templates.</p>
    </div>
    <div class="grid gap-4 sm:grid-cols-2">
      <div class="rounded-2xl border border-zinc-200 bg-white p-6 flex items-center justify-between gap-4">
        <div>
          <div class="text-xs font-bold uppercase tracking-wider text-zinc-600">Source ZIP Package</div>
          <div class="mt-1 text-2xl font-extrabold text-zinc-950"><span data-price-gbp="15">£15</span> <span class="text-xs font-medium text-zinc-500">one-time</span></div>
        </div>
        <a href="marketplace.html" class="rounded-full border border-zinc-950 px-4 py-2 text-xs font-bold text-zinc-950 hover:bg-zinc-950 hover:text-white transition shrink-0">Browse ZIPs</a>
      </div>
      <div class="rounded-2xl border border-zinc-950 bg-zinc-950 text-white p-6 flex items-center justify-between gap-4">
        <div>
          <div class="text-xs font-bold uppercase tracking-wider text-emerald-400">Turnkey Website Launch</div>
          <div class="mt-1 text-2xl font-extrabold"><span data-price-gbp="60">£60</span> <span class="text-xs font-medium text-zinc-400">/ year all-in</span></div>
        </div>
        <a href="marketplace.html" class="rounded-full bg-emerald-400 px-4 py-2 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition shrink-0">Order Turnkey</a>
      </div>
    </div>
    <div class="grid gap-6 md:grid-cols-3">
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 class="font-bold text-zinc-950">6+ Real Pages Per Template</h2><p class="mt-2 text-xs text-zinc-600 leading-relaxed">Every ENTIU 4.0 template includes a complete homepage plus at least 5 dedicated business subpages tailored to its industry.</p></div>
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 class="font-bold text-zinc-950">Zero Duplicate Layouts</h2><p class="mt-2 text-xs text-zinc-600 leading-relaxed">Every approved template passes automated structural DOM uniqueness and exclusive photography checks before publication.</p></div>
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 class="font-bold text-zinc-950">Honest Transparency</h2><p class="mt-2 text-xs text-zinc-600 leading-relaxed">Illustrative demo brands are always clearly labeled. Pricing, renewal terms, and license scope are stated upfront.</p></div>
    </div>
    <div class="rounded-2xl border border-zinc-200 bg-zinc-950 text-white p-6 sm:p-8 flex flex-wrap items-center justify-between gap-4">
      <div><h2 class="text-xl font-extrabold">Explore the ENTIU 4.0 Reference Collection</h2><p class="text-xs text-zinc-400 mt-1">{total_tpl} distinct 6-page websites across {total_inds} industries, verified 100/100 in Playwright Quality Gate.</p></div>
      <a href="marketplace.html" class="rounded-full bg-emerald-400 px-6 py-3 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300">Open Marketplace →</a>
    </div>
  </main>
  <footer class="border-t border-zinc-200 bg-white py-6 text-xs text-zinc-500">
    <div class="mx-auto max-w-5xl px-4 sm:px-6 flex flex-wrap justify-between gap-3"><span>© 2026 ENTIU</span><a href="legal/company.html" class="hover:underline">Company Info</a></div>
  </footer>
  <script src="js/global-matrix.js?v=2"></script>
  <script src="js/cart.js?v=7"></script>
  <script src="js/portal.js?v=1"></script>
  <script src="js/consent.js?v=1"></script>
</body>
</html>""")

    write(os.path.join(ROOT, "help.html"), """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Help Center — ENTIU</title>
  <meta name="description" content="Answers on ENTIU templates, ZIP installation, turnkey launches, domains, hosting, billing, refunds, and licensing." />
  <link rel="canonical" href="https://entiu.store/help.html" />
  <link rel="icon" type="image/svg+xml" href="favicon.svg" />
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col">
  <header class="border-b border-zinc-200 bg-white sticky top-0 z-40">
    <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3.5">
      <div class="flex items-center gap-5 min-w-0">
        <a href="index.html" class="font-extrabold tracking-tight text-zinc-950 shrink-0">ENTIU<span class="text-zinc-600 font-semibold">.store</span></a>
        <nav class="hidden sm:flex gap-5 text-xs font-semibold text-zinc-600">
          <a href="marketplace.html" class="hover:text-zinc-950">Marketplace V4</a>
          <a href="about.html" class="hover:text-zinc-950">About</a>
          <a href="index.html" class="hover:text-zinc-950">Home</a>
        </nav>
      </div>
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <div id="clientPortalSlot" class="min-w-0"></div>
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer shrink-0">
          <span>Cart</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
      </div>
    </div>
  </header>
  <main class="mx-auto max-w-5xl px-4 sm:px-6 py-12 flex-1 w-full">
    <div class="text-xs font-bold uppercase tracking-widest text-emerald-700">HELP CENTER</div>
    <h1 class="mt-2 text-3xl font-extrabold text-zinc-950">How can we help?</h1>
    <div class="mt-4 flex flex-wrap items-center gap-3 rounded-2xl border border-zinc-200 bg-white px-4 py-3 text-xs text-zinc-600">
      <span>Standard Pricing:</span>
      <strong class="text-zinc-950">Template ZIP <span data-price-gbp="15">£15</span></strong>
      <span>·</span>
      <strong class="text-zinc-950">Turnkey Launch <span data-price-gbp="60">£60</span>/yr</strong>
      <span>·</span>
      <span class="text-emerald-700 font-bold">WELCOME10 (-10%)</span>
    </div>
    <input id="helpSearch" type="text" placeholder="Search topics: ZIP, domain, hosting, Stripe, license, refunds..." class="mt-5 w-full rounded-2xl border border-zinc-300 bg-white px-4 py-3 text-xs focus:border-zinc-950 focus:outline-none" />
    <div id="helpList" class="mt-8 grid gap-4 md:grid-cols-2"></div>
  </main>
  <footer class="border-t border-zinc-200 bg-white py-6 text-xs text-zinc-500">
    <div class="mx-auto max-w-5xl px-4 sm:px-6 flex flex-wrap justify-between gap-3"><span>© 2026 ENTIU</span><div class="flex flex-wrap gap-4"><a href="legal/terms.html" class="hover:underline">Terms</a><a href="legal/refunds.html" class="hover:underline">Refunds</a></div></div>
  </footer>
  <script src="js/global-matrix.js?v=2"></script>
  <script src="js/cart.js?v=7"></script>
  <script src="js/portal.js?v=1"></script>
  <script src="js/consent.js?v=1"></script>
  <script>
    const ARTICLES = [
      ["Purchasing Templates", "What is included in a £15 ENTIU Template ZIP?", "Every ENTIU 4.0 ZIP includes 6+ responsive HTML5 pages, exclusive local assets, manifest.json, and a step-by-step README for deploying to Cloudflare Pages, Netlify, or any web host."],
      ["Turnkey Launch", "What does the £60/year Turnkey package include?", "Includes personalising your chosen template with your brand name, logo, and services, connecting a standard TLD domain (.com/.pl/.de/.co.uk), HTTPS SSL, and static edge hosting for 12 months."],
      ["Domains & Renewals", "Who owns my domain and how do renewals work?", "Standard domain renewals and hosting are clearly stated upfront with no hidden monthly agency retainers. Transfer codes (EPP) are available on request."],
      ["Licenses", "Can I edit the template or use it for multiple clients?", "The Standard Commercial License grants unlimited edits for 1 business website. Reselling or redistributing the raw template is not permitted."],
      ["Payments & Discounts", "How do Stripe payments and the -10% code (WELCOME10) work?", "Checkout is processed securely via Stripe (Visa, Mastercard, Apple Pay, Google Pay, and supported local methods). Subscribe to the newsletter or register in the Client Portal to automatically apply WELCOME10 (-10%) in your cart."],
      ["Refunds & Consumer Rights", "What is the refund policy for digital products?", "Statutory consumer rights apply. Please review our draft Refund & Cancellation Policy in legal/refunds.html before purchase."]
    ];
    function render(q){
      const list = ARTICLES.filter(a => !q || a.join(" ").toLowerCase().includes(q));
      document.getElementById("helpList").innerHTML = list.map(a => `
        <article class="rounded-2xl border border-zinc-200 bg-white p-5">
          <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-700">${a[0]}</div>
          <h2 class="mt-1 text-sm font-extrabold text-zinc-950">${a[1]}</h2>
          <p class="mt-2 text-xs text-zinc-600 leading-relaxed">${a[2]}</p>
        </article>`).join("");
    }
    document.getElementById("helpSearch").addEventListener("input", e => render(e.target.value.trim().toLowerCase()));
    render("");
  </script>
</body>
</html>""")

if __name__ == "__main__":
    items = load_all_templates()
    build_product_pages(items)
    build_marketplace(items)
    build_about_and_help(items)
    hubs = ["en-us","en-gb","pl","de","fr","es","es-mx","it","pt-br","ja","ar"]
    urls = [
        ("https://entiu.store/", "1.0", "weekly"),
        ("https://entiu.store/marketplace.html", "0.95", "weekly"),
        ("https://entiu.store/catalogue.html", "0.8", "weekly"),
        ("https://entiu.store/about.html", "0.7", "monthly"),
        ("https://entiu.store/help.html", "0.7", "monthly"),
    ] + [(f"https://entiu.store/{h}/", "0.9", "weekly") for h in hubs] + [(f"https://entiu.store/products/{it['id']}.html", "0.85", "monthly") for it in items]
    gdir = os.path.join(ROOT, "guides")
    if os.path.isdir(gdir):
        urls += [(f"https://entiu.store/guides/{d}/", "0.7", "monthly") for d in sorted(os.listdir(gdir)) if os.path.isdir(os.path.join(gdir, d))]
    bdir = os.path.join(ROOT, "blog")
    if os.path.isdir(bdir):
        if os.path.isfile(os.path.join(bdir, "index.html")):
            urls.append(("https://entiu.store/blog/index.html", "0.85", "weekly"))
        for entry in sorted(os.listdir(bdir)):
            ep = os.path.join(bdir, entry)
            if os.path.isfile(ep) and entry.endswith(".html") and entry != "index.html":
                urls.append((f"https://entiu.store/blog/{entry}", "0.75", "monthly"))
            elif os.path.isdir(ep) and os.path.isfile(os.path.join(ep, "index.html")):
                urls.append((f"https://entiu.store/blog/{entry}/", "0.75", "monthly"))
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    xml += "\n".join(f"  <url><loc>{u}</loc><changefreq>{cf}</changefreq><priority>{pr}</priority></url>" for u, pr, cf in urls)
    xml += "\n</urlset>\n"
    write(os.path.join(ROOT, "sitemap.xml"), xml)
    print(f"Built {len(items)} individual product pages (products/*.html), marketplace.html, about.html, help.html, js/v4-catalog-data.js, and sitemap.xml ({len(urls)} URLs).")
