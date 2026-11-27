"""
ENTIU GLOBAL 4.0 — T-005 GLOBALIZATION CLEANUP
Removes remaining UK-only (.co.uk, UK City, UK-00001) form/UI restrictions from:
  - index.html
  - catalogue.html
  - preview.html
  - js/chat-widget.js
  - js/cart.js
Preserves legitimate en-GB region config in js/i18n.js.
"""
import os
import re

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"

REPLACEMENTS = {
    "index.html": [
        ("Desired .co.uk Domain (Included in £60/yr)", "Desired Domain (.com / .pl / .de / .co.uk)"),
        ("mybusiness.co.uk", "yourbusiness.com"),
        ("UK City &amp; Postcode *", "City &amp; Postal Code *"),
        ("UK Town / City *", "City / Location *"),
        ("Your UK Trade *", "Your Industry *"),
        ("Desired .co.uk Domain:", "Desired Domain:"),
        ("(Desired .co.uk)", "(Desired Domain)"),
        ("Ask about a custom website, .co.uk domain or free preview", "Ask about a custom website, domain or free preview"),
        ("Tell us your UK trade, city, or any question about the £60/yr turnkey website...", "Tell us your industry, city, or any question..."),
        ("for your exact UK trade in 3 seconds.", "for your business industry in 3 seconds."),
        ('id="orderRef" class="font-bold text-emerald-700">UK-00001</code>', 'id="orderRef" class="font-bold text-emerald-700">ENT-NEW</code>'),
        ("placeholder=\"yourbusiness.co.uk\"", "placeholder=\"yourbusiness.com\""),
        ("14 High St, Manchester", "14 Main Street, Your City"),
        ("Manchester, M1 1AE", "City & Postal Code"),
    ],
    "catalogue.html": [
        ("Offer &amp; Website Catalogue — Entiu Store UK (11,520 Exclusive Designs)", "Website Catalogue — ENTIU"),
        ("Browse Entiu Store's full offer of 11,520 exclusive, non-repeating UK websites by trade subcategory. £15 instant ZIP or £60/yr turnkey with .co.uk domain &amp; SSL.", "Browse ENTIU's global catalogue of ready-to-launch business websites by industry."),
        ("Desired .co.uk Domain (Included in £60/yr)", "Desired Domain (.com / .pl / .de / .co.uk)"),
        ("mybusiness.co.uk", "yourbusiness.com"),
        ("UK City &amp; Postcode *", "City &amp; Postal Code *"),
        ("Includes .co.uk domain + 1-year hosting + HTTPS SSL", "Includes domain registration + 1-year hosting + HTTPS SSL"),
        ("14 High St, Manchester", "14 Main Street, Your City"),
        ("Manchester, M1 1AE", "City & Postal Code"),
    ],
    "preview.html": [
        ('id="codeBadge" class="rounded-md bg-zinc-950 px-2.5 py-1 font-mono font-bold text-white">UK-00001</span>',
         'id="codeBadge" class="rounded-md bg-zinc-950 px-2.5 py-1 font-mono font-bold text-white">ENT-PREVIEW</span>'),
    ],
    os.path.join("js", "chat-widget.js"): [
        ("Entiu Store AI Concierge", "ENTIU Assistant"),
        ("Instant answers · Live .co.uk checker", "Instant answers · Global domain &amp; design guide"),
        ('type any <strong>.co.uk domain</strong> to check it live!', 'ask about any <strong>business industry or domain</strong> (.com, .pl, .de, .co.uk)!'),
        ("Ask anything or type your trade / .co.uk...", "Ask anything or type your industry / domain..."),
        ("our UK studio team", "the ENTIU support team"),
        ("What type of UK business do you run", "What type of business do you run"),
        ("a <code>.co.uk</code> domain", "a domain (<code>.com</code>, <code>.pl</code>, <code>.de</code>, <code>.co.uk</code>)"),
        ("with your <code>.co.uk</code> domain", "with your custom domain"),
        ("on your <code>.co.uk</code> domain", "on your custom domain"),
        ("domena <code>.co.uk</code>", "domena (<code>.pl</code> / <code>.com</code> / <code>.de</code>)"),
        ("domenę <code>.co.uk</code>", "domenę (<code>.pl</code> / <code>.com</code>)"),
    ],
    os.path.join("js", "cart.js"): [
        ('code: "UK-00001"', 'code: "ENT-LAYOUT"'),
        ('? E.formatId(i.idx) : "UK-00001"', '? E.formatId(i.idx) : "ENT-LAYOUT"'),
    ]
}

total = 0
for rel, pairs in REPLACEMENTS.items():
    p = os.path.join(ROOT, rel)
    if not os.path.isfile(p):
        continue
    txt = open(p, "r", encoding="utf-8").read()
    orig = txt
    for old, new in pairs:
        if old in txt:
            txt = txt.replace(old, new)
            total += 1
    if txt != orig:
        open(p, "w", encoding="utf-8").write(txt)

print(f"T-005 Globalization cleanup applied ({total} replacements across core files).")
