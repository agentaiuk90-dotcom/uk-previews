"""
ENTIU GLOBAL 4.0 — INTERNATIONAL URL STRUCTURE & HREFLANG GENERATOR (Section 46)
Creates 11 indexable regional landing hubs with full reciprocal hreflang + x-default + canonical:
  /en-us/, /en-gb/, /pl/, /de/, /fr/, /es/, /es-mx/, /it/, /pt-br/, /ja/, /ar/
"""
import os

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"

HUBS = [
    ("en-us", "en-US", "ltr", "USD", "$19", "$75/yr", "ENTIU USA — Multipage Business Website Templates ($19 ZIP / $75/yr)", "Professional 6-page business website templates for US companies. Exclusive photography, zero duplicates, instant ZIP or Turnkey launch.", "Your business. Your website. Anywhere.", "Explore 60 Multipage Templates"),
    ("en-gb", "en-GB", "ltr", "GBP", "£15", "£60/yr", "ENTIU UK — Multipage Business Website Templates (£15 ZIP / £60/yr)", "Professional 6-page business website templates for UK companies. Zero duplicate layouts, exclusive imagery, and transparent pricing.", "Your business. Your website. Anywhere.", "Explore 60 Multipage Templates"),
    ("pl",    "pl-PL", "ltr", "PLN", "75 zł", "299 zł/rok", "ENTIU Polska — Gotowe Strony Wielostronicowe dla Firm (75 zł / 299 zł/rok)", "Profesjonalne 6-stronicowe szablony stron internetowych dla polskich firm. Zero duplikatów, indywidualne zdjęcia i przejrzysty cennik.", "Twój biznes. Twoja strona. Na całym świecie.", "Zobacz 60 projektów V4"),
    ("de",    "de-DE", "ltr", "EUR", "18 €", "69 €/Jahr", "ENTIU Deutschland — Mehrseitige Firmen-Websites (18 € ZIP / 69 €/Jahr)", "Professionelle 6-seitige Website-Vorlagen für Unternehmen in Deutschland. Keine Duplikate, exklusive Fotos und transparente Preise.", "Ihr Unternehmen. Ihre Website. Weltweit.", "60 V4-Vorlagen entdecken"),
    ("fr",    "fr-FR", "ltr", "EUR", "18 €", "69 €/an", "ENTIU France — Sites Web Multipages Professionnels (18 € ZIP / 69 €/an)", "Modèles de sites web professionnels de 6 pages pour entreprises. Zéro doublon, photographie exclusive et tarification transparente.", "Votre entreprise. Votre site web. Partout.", "Découvrir les 60 modèles V4"),
    ("es",    "es-ES", "ltr", "EUR", "18 €", "69 €/año", "ENTIU España — Sitios Web Multipágina para Empresas (18 € ZIP / 69 €/año)", "Plantillas web profesionales de 6 páginas sin duplicados y con fotografía exclusiva para empresas en España.", "Tu negocio. Tu web. En cualquier lugar.", "Explorar 60 plantillas V4"),
    ("es-mx", "es-MX", "ltr", "MXN", "MX$385", "MX$1,530/año", "ENTIU México — Sitios Web Multipágina para Negocios", "Plantillas web profesionales de 6 páginas para empresas en México y LATAM. Cero duplicados y fotografía exclusiva.", "Tu negocio. Tu sitio web. En todo el mundo.", "Ver 60 plantillas V4"),
    ("it",    "it-IT", "ltr", "EUR", "18 €", "69 €/anno", "ENTIU Italia — Siti Web Multipagina per Aziende (18 € ZIP / 69 €/anno)", "Template web aziendali di 6 pagine senza duplicati e con fotografie esclusive per professionisti e aziende in Italia.", "La tua azienda. Il tuo sito. Ovunque.", "Esplora i 60 template V4"),
    ("pt-br", "pt-BR", "ltr", "BRL", "R$ 109", "R$ 429/ano", "ENTIU Brasil — Sites Multipáginas Profissionais para Empresas", "Modelos profissionais de sites com 6 páginas reais para empresas no Brasil. Zero duplicatas e fotografia exclusiva.", "Seu negócio. Seu site. Em qualquer lugar.", "Explorar 60 modelos V4"),
    ("ja",    "ja-JP", "ltr", "JPY", "¥2,900", "¥11,500/年", "ENTIU 日本 — マルチページ企業サイトテンプレート", "6ページ構成のプロ品質ビジネスサイトテンプレート。重複ゼロ・専用写真付きで透明な料金体系。", "あなたのビジネスサイトを、世界基準で。", "60種類のV4テンプレートを見る"),
    ("ar",    "ar-AE", "rtl", "AED", "70 AED", "279 AED/سنة", "ENTIU الإمارات والشرق الأوسط — قوالب مواقع شركات متعددة الصفحات", "قوالب مواقع أعمال احترافية من 6 صفحات حقيقية مع صور حصرية وتصميم فريد بدون تكرار.", "أعمالك. موقعك الإلكتروني. في أي مكان.", "تصفح 60 تصميماً احترافياً"),
]

HREFLANG_BLOCK = "\n".join(
    f'  <link rel="alternate" hreflang="{hlang}" href="https://entiu.store/{slug}/" />'
    for slug, hlang, *_ in HUBS
) + '\n  <link rel="alternate" hreflang="x-default" href="https://entiu.store/" />'

for slug, hlang, direction, ccy, zip_p, tk_p, title, desc, h1, cta in HUBS:
    out_dir = os.path.join(ROOT, slug)
    os.makedirs(out_dir, exist_ok=True)
    html = f"""<!DOCTYPE html>
<html lang="{hlang}" dir="{direction}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <meta name="description" content="{desc}" />
  <link rel="canonical" href="https://entiu.store/{slug}/" />
{HREFLANG_BLOCK}
  <link rel="icon" type="image/svg+xml" href="../favicon.svg" />
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#090b10] text-zinc-100 font-sans antialiased min-h-screen flex flex-col">
  <header class="border-b border-white/10 px-6 py-4">
    <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 min-w-0 max-w-full">
      <a href="../index.html?lang={slug.split('-')[0]}" class="font-extrabold text-white tracking-tight">ENTIU<span class="text-zinc-400">.store</span></a>
      <nav class="flex flex-wrap items-center gap-3 sm:gap-5 min-w-0 text-xs font-semibold text-zinc-300">
        <a href="../marketplace.html" class="hover:text-white">Marketplace V4 (60)</a>
        <a href="../portal.html" class="hover:text-white">Portal</a>
        <a href="../about.html" class="hover:text-white">About</a>
        <a href="../help.html" class="hover:text-white">Help</a>
      </nav>
    </div>
  </header>
  <main class="mx-auto max-w-5xl px-6 py-20 flex-1 text-center">
    <span class="inline-flex rounded-full border border-emerald-400/30 bg-emerald-400/10 px-3 py-1 text-[11px] font-bold text-emerald-300">ENTIU GLOBAL 4.0 · {hlang} · {ccy}</span>
    <h1 class="mt-5 text-4xl sm:text-6xl font-extrabold tracking-tight text-white">{h1}</h1>
    <p class="mt-5 max-w-2xl mx-auto text-sm sm:text-base text-zinc-400">{desc}</p>
    <div class="mt-8 inline-flex flex-wrap justify-center gap-4 text-xs">
      <div class="rounded-2xl border border-white/15 bg-white/5 px-6 py-4"><div class="text-zinc-400">Template ZIP (6+ Pages)</div><strong class="text-2xl text-white">{zip_p}</strong></div>
      <div class="rounded-2xl border border-emerald-400/40 bg-emerald-400/10 px-6 py-4"><div class="text-emerald-300">Turnkey Launch</div><strong class="text-2xl text-white">{tk_p}</strong></div>
    </div>
    <div class="mt-10 flex flex-wrap justify-center gap-4">
      <a href="../marketplace.html" class="rounded-full bg-white px-7 py-3.5 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition">{cta} →</a>
      <a href="../index.html?lang={slug.split('-')[0]}" class="rounded-full border border-white/25 px-7 py-3.5 text-xs font-bold text-white hover:bg-white/10 transition">Full Storefront</a>
    </div>
  </main>
  <footer class="border-t border-white/10 py-6 text-center text-xs text-zinc-500">
    © 2026 ENTIU · <a href="mailto:hello@entiu.store" class="text-zinc-300 hover:underline">hello@entiu.store</a> · <a href="../legal/terms.html" class="hover:underline">Terms</a> · <a href="../legal/privacy.html" class="hover:underline">Privacy</a>
  </footer>
</body>
</html>
"""
    open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8").write(html)

print(f"Generated {len(HUBS)} international hreflang regional URL hubs.")
