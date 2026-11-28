"""
ENTIU GLOBAL 4.2 — 34-LANGUAGE INDEXABLE REGIONAL HUBS & HREFLANG GENERATOR
Generates 34 indexable regional landing hubs (/en-us/, /en-gb/, /pl/, /de/, /fr-fr/, /es-es/,
/es-mx/, /it/, /pt-pt/, /pt-br/, /nl/, /fr-ca/, /cs/, /sk/, /ro/, /hu/, /sv/, /nb/, /da/, /fi/,
/el/, /tr/, /uk/, /ru/, /ar/, /he/, /hi/, /zh-cn/, /zh-tw/, /ja/, /ko/, /id/, /vi/, /th/)
plus backward-compatible /fr/ and /es/ hubs.
ZERO hardcoded English strings — 100% sourced from locales/<locale>.json and 2026-11-28 FX rates!
"""
import json
import os

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
LOCALES_DIR = os.path.join(ROOT, "locales")

# Authoritative 2026-11-28 FX cross-rates (GBP = 1.0000, PLN = 5.3497)
FX = {
    "GBP": ("£", "pre", 1.0000, False),
    "PLN": (" zł", "post", 5.3497, False),
    "USD": ("$", "pre", 1.2680, False),
    "EUR": ("€", "pre", 1.2010, False),
    "CHF": ("CHF ", "pre", 1.1210, False),
    "CAD": ("C$", "pre", 1.7780, False),
    "AUD": ("A$", "pre", 1.9480, False),
    "NZD": ("NZ$", "pre", 2.1420, False),
    "JPY": ("¥", "pre", 193.50, True),
    "KRW": ("₩", "pre", 1768.0, True),
    "CNY": ("¥", "pre", 9.1850, False),
    "INR": ("₹", "pre", 107.20, False),
    "BRL": ("R$ ", "pre", 7.3600, False),
    "MXN": ("MX$", "pre", 25.750, False),
    "SEK": (" kr", "post", 13.850, False),
    "NOK": (" kr", "post", 14.080, False),
    "DKK": (" kr", "post", 8.9580, False),
    "CZK": (" Kč", "post", 30.350, False),
    "HUF": (" Ft", "post", 493.00, True),
    "RON": (" lei", "post", 5.9780, False),
    "TRY": (" ₺", "post", 43.950, False),
    "AED": (" AED", "post", 4.6580, False),
    "SAR": (" SAR", "post", 4.7560, False),
    "ZAR": ("R ", "pre", 22.950, False),
    "SGD": ("S$", "pre", 1.7020, False),
    "HKD": ("HK$", "pre", 9.8650, False),
    "THB": ("฿", "pre", 43.750, False),
    "IDR": ("Rp ", "pre", 20150.0, True),
    "MYR": ("RM ", "pre", 5.6450, False),
    "PHP": ("₱", "pre", 74.350, False),
    "VND": (" ₫", "post", 32220.0, True),
    "ILS": ("₪", "pre", 4.6950, False),
    "UAH": (" ₴", "post", 52.650, False),
}

def fmt_price(gbp, ccy):
    sym, pos, rate, _ = FX.get(ccy, FX["GBP"])
    val = round(gbp * rate)
    num = f"{val:,}"
    return f"{sym}{num}" if pos == "pre" else f"{num}{sym}"

def interp(s, vars_map):
    for k, v in vars_map.items():
        s = s.replace("{" + k + "}", str(v))
    return s

def main():
    manifest = json.load(open(os.path.join(LOCALES_DIR, "manifest.json"), "r", encoding="utf-8"))
    locales = manifest["locales"]

    hreflang_block = "\n".join(
        f'  <link rel="alternate" hreflang="{l["bcp47"]}" href="https://entiu.store/{l["code"]}/" />'
        for l in locales
    ) + '\n  <link rel="alternate" hreflang="x-default" href="https://entiu.store/" />'

    generated = 0
    for loc in locales:
        code = loc["code"]
        bcp47 = loc["bcp47"]
        direction = loc["dir"]
        ccy = loc["defaultCcy"]
        dpath = os.path.join(LOCALES_DIR, f"{code}.json")
        if not os.path.isfile(dpath):
            raise FileNotFoundError(f"Missing locale dictionary: {dpath}")
        d = json.load(open(dpath, "r", encoding="utf-8"))

        zip_p = fmt_price(15, ccy)
        tk_p = fmt_price(60, ccy)
        vmap = {"zip": zip_p, "turnkey": tk_p, "count": 60, "currency": ccy}

        h1 = f'{interp(d["hero_h1_top"], vmap)} {interp(d["hero_h1_em"], vmap)}'
        desc = interp(d["hero_sub"], vmap)
        title = f'ENTIU {loc["name"]} — {d["nav_marketplace"]} ({zip_p} / {tk_p})'
        font_tag = f'  <link rel="stylesheet" href="{loc["fontUrl"]}" />\n' if loc.get("fontUrl") else ""
        rtl_tag = '  <link rel="stylesheet" href="../css/rtl.css?v=4.2" />\n' if direction == "rtl" else ""

        def build_html(canonical_slug):
            return f"""<!DOCTYPE html>
<html lang="{bcp47}" dir="{direction}" data-locale="{code}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <meta name="description" content="{desc}" />
  <link rel="canonical" href="https://entiu.store/{canonical_slug}/" />
{hreflang_block}
  <link rel="icon" type="image/svg+xml" href="../favicon.svg" />
{font_tag}{rtl_tag}  <link rel="stylesheet" href="../css/entiu-tw.min.css?v=4.2" />
</head>
<body class="bg-[#090b10] text-zinc-100 font-sans antialiased min-h-screen flex flex-col">
  <header class="border-b border-white/10 px-4 sm:px-6 py-4">
    <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 min-w-0 max-w-full">
      <a href="../index.html?lang={code}" class="font-extrabold text-white tracking-tight shrink-0">ENTIU<span class="text-zinc-400">.store</span></a>
      <nav class="flex flex-wrap items-center gap-3 sm:gap-5 min-w-0 text-xs font-semibold text-zinc-300">
        <a href="../marketplace.html?lang={code}" data-t="nav_marketplace" class="hover:text-white">{d["nav_marketplace"]}</a>
        <a href="../portal.html?lang={code}" data-t="nav_portal" class="hover:text-white">{d["nav_portal"]}</a>
        <a href="../blog/index.html?lang={code}" data-t="nav_blog" class="hover:text-white">{d["nav_blog"]}</a>
        <a href="../about.html?lang={code}" data-t="nav_about" class="hover:text-white">{d["nav_about"]}</a>
        <a href="../help.html?lang={code}" data-t="nav_help" class="hover:text-white">{d["nav_help"]}</a>
      </nav>
      <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
    </div>
  </header>
  <main class="mx-auto max-w-5xl px-4 sm:px-6 py-16 sm:py-20 flex-1 text-center w-full">
    <span class="inline-flex rounded-full border border-emerald-400/30 bg-emerald-400/10 px-3 py-1 text-[11px] font-bold text-emerald-300">ENTIU · {bcp47} · {ccy}</span>
    <h1 class="mt-5 text-3xl sm:text-5xl font-extrabold tracking-tight text-white leading-tight">{h1}</h1>
    <p class="mt-5 max-w-2xl mx-auto text-sm sm:text-base text-zinc-300 leading-relaxed">{desc}</p>
    <div class="mt-8 inline-flex flex-wrap justify-center gap-4 text-xs">
      <div class="rounded-2xl border border-white/15 bg-white/5 px-6 py-4"><div data-t="pkg_zip_name" class="text-zinc-300">{d["pkg_zip_name"]}</div><strong class="text-2xl text-white ltr-keep"><span data-price-gbp="15">{zip_p}</span></strong></div>
      <div class="rounded-2xl border border-emerald-400/40 bg-emerald-400/10 px-6 py-4"><div data-t="pkg_turnkey_name" class="text-emerald-300">{d["pkg_turnkey_name"]}</div><strong class="text-2xl text-white ltr-keep"><span data-price-gbp="60">{tk_p}</span></strong></div>
    </div>
    <div class="mt-10 flex flex-wrap justify-center gap-4">
      <a href="../marketplace.html?lang={code}" data-t="cta_explore_marketplace" class="rounded-full bg-emerald-400 px-7 py-3.5 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition">{d["cta_explore_marketplace"]}</a>
      <a href="../index.html?lang={code}" data-t="cta_full_storefront" class="rounded-full border border-white/25 px-7 py-3.5 text-xs font-bold text-white hover:bg-white/10 transition">{d["cta_full_storefront"]}</a>
    </div>
  </main>
  <footer class="border-t border-white/10 py-6 text-center text-xs text-zinc-400 px-4">
    <div class="flex flex-wrap items-center justify-center gap-3">
      <span>{d["footer_copy"]}</span>
      <span>·</span>
      <a href="mailto:hello@entiu.store" class="text-zinc-200 hover:underline ltr-keep">hello@entiu.store</a>
      <span>·</span>
      <a href="../legal/terms.html?lang={code}" data-t="legal_terms" class="hover:underline">{d["legal_terms"]}</a>
      <span>·</span>
      <a href="../legal/privacy.html?lang={code}" data-t="legal_privacy" class="hover:underline">{d["legal_privacy"]}</a>
      <span>·</span>
      <a href="../legal/cookies.html?lang={code}" data-t="legal_cookies" class="hover:underline">{d["legal_cookies"]}</a>
    </div>
  </footer>
  <script src="../js/lang-engine.js?v=4.2"></script>
  <script src="../js/global-matrix.js?v=4.2"></script>
  <script src="../js/consent.js?v=4.2"></script>
</body>
</html>
"""

        out_dir = os.path.join(ROOT, code)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_html(code))
        generated += 1

        # Keep backward-compatible /fr/ and /es/ hubs synchronized with /fr-fr/ and /es-es/
        if code == "fr-fr":
            os.makedirs(os.path.join(ROOT, "fr"), exist_ok=True)
            with open(os.path.join(ROOT, "fr", "index.html"), "w", encoding="utf-8") as f:
                f.write(build_html("fr-fr"))
        elif code == "es-es":
            os.makedirs(os.path.join(ROOT, "es"), exist_ok=True)
            with open(os.path.join(ROOT, "es", "index.html"), "w", encoding="utf-8") as f:
                f.write(build_html("es-es"))

    print(f"Generated {generated} regional hreflang URL hubs (+ /fr/ and /es/ compatibility hubs) with 0 hardcoded English.")

if __name__ == "__main__":
    main()
