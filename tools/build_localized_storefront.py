"""
ENTIU GLOBAL 4.2 — 34-Language Static Storefront, International SEO/GEO/AEO & Legacy Migration Builder

Generates:
  1. tools/storefront_i18n_data.json (--init-i18n) using deep-translator + locales/templates/*.json
  2. 34 canonical localized storefront trees (34 x 70 = 2,380 HTML pages):
       /<lang>/index.html
       /<lang>/<catalogue_slug>/index.html
       /<lang>/<products_slug>/ENTIU-<CAT>-<NNN>.html  (60 pages)
       /<lang>/<portal_slug>/index.html               (noindex, nofollow)
       /<lang>/<blog_slug>/index.html
       /<lang>/<blog_slug>/<article>.html             (5 articles)
       /<lang>/<about_slug>/index.html
       /<lang>/<help_slug>/index.html
  3. 4 legacy alias redirect stubs (/fr-fr/, /es-es/, /pt-pt/, /nb/) + /catalogue.html + /preview.html
  4. Root storefront updates (35-way hreflang on marketplace/about/help/products/blog; region-engine+portal on products/blog/404/500)
  5. International SEO/GEO/AEO files: sitemap.xml, sitemap_index.xml, sitemap-core.xml, 34 sitemap-<lang>.xml, robots.txt, llms.txt, _redirects
  6. Updated tools/tailwind.config.js scanning all 34 canonical directories
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Tuple

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
LOCALES_DIR = os.path.join(ROOT, "locales")
TPL_LOCALES_DIR = os.path.join(LOCALES_DIR, "templates")
I18N_DATA_PATH = os.path.join(ROOT, "tools", "storefront_i18n_data.json")
LASTMOD = "2026-12-16"

ROUTE_SLUGS: Dict[str, Dict[str, str]] = {
    "en-gb": {"catalogue": "catalogue", "products": "products", "portal": "portal", "blog": "blog", "about": "about", "help": "help"},
    "en-us": {"catalogue": "catalogue", "products": "products", "portal": "portal", "blog": "blog", "about": "about", "help": "help"},
    "pl":    {"catalogue": "katalog", "products": "produkty", "portal": "konto", "blog": "blog", "about": "o-nas", "help": "pomoc"},
    "de":    {"catalogue": "katalog", "products": "produkte", "portal": "kundenportal", "blog": "blog", "about": "ueber-uns", "help": "hilfe"},
    "fr":    {"catalogue": "catalogue", "products": "produits", "portal": "portail", "blog": "blog", "about": "a-propos", "help": "aide"},
    "fr-ca": {"catalogue": "catalogue", "products": "produits", "portal": "portail", "blog": "blog", "about": "a-propos", "help": "aide"},
    "es":    {"catalogue": "catalogo", "products": "productos", "portal": "portal", "blog": "blog", "about": "nosotros", "help": "ayuda"},
    "es-mx": {"catalogue": "catalogo", "products": "productos", "portal": "portal", "blog": "blog", "about": "nosotros", "help": "ayuda"},
    "it":    {"catalogue": "catalogo", "products": "prodotti", "portal": "portale", "blog": "blog", "about": "chi-siamo", "help": "assistenza"},
    "pt":    {"catalogue": "catalogo", "products": "produtos", "portal": "portal", "blog": "blog", "about": "sobre", "help": "ajuda"},
    "pt-br": {"catalogue": "catalogo", "products": "produtos", "portal": "portal", "blog": "blog", "about": "sobre", "help": "ajuda"},
    "nl":    {"catalogue": "catalogus", "products": "producten", "portal": "portaal", "blog": "blog", "about": "over-ons", "help": "hulp"},
    "cs":    {"catalogue": "katalog", "products": "produkty", "portal": "portal", "blog": "blog", "about": "o-nas", "help": "napoveda"},
    "sk":    {"catalogue": "katalog", "products": "produkty", "portal": "portal", "blog": "blog", "about": "o-nas", "help": "pomoc"},
    "ro":    {"catalogue": "catalog", "products": "produse", "portal": "portal", "blog": "blog", "about": "despre-noi", "help": "ajutor"},
    "hu":    {"catalogue": "katalogus", "products": "termekek", "portal": "ugyfelkapu", "blog": "blog", "about": "rolunk", "help": "sugo"},
    "sv":    {"catalogue": "katalog", "products": "produkter", "portal": "portal", "blog": "blog", "about": "om-oss", "help": "hjalp"},
    "no":    {"catalogue": "katalog", "products": "produkter", "portal": "portal", "blog": "blog", "about": "om-oss", "help": "hjelp"},
    "da":    {"catalogue": "katalog", "products": "produkter", "portal": "portal", "blog": "blog", "about": "om-os", "help": "hjaelp"},
    "fi":    {"catalogue": "luettelo", "products": "tuotteet", "portal": "portaali", "blog": "blogi", "about": "meista", "help": "ohje"},
    "el":    {"catalogue": "katalogos", "products": "proionta", "portal": "pyli", "blog": "blog", "about": "schetika", "help": "voitheia"},
    "tr":    {"catalogue": "katalog", "products": "urunler", "portal": "portal", "blog": "blog", "about": "hakkimizda", "help": "yardim"},
    "uk":    {"catalogue": "kataloh", "products": "produkty", "portal": "portal", "blog": "blog", "about": "pro-nas", "help": "dopomoha"},
    "ru":    {"catalogue": "katalog", "products": "produkty", "portal": "portal", "blog": "blog", "about": "o-nas", "help": "pomoshch"},
    "ar":    {"catalogue": "katalog", "products": "muntajat", "portal": "bawaba", "blog": "mudawwana", "about": "man-nahnu", "help": "musaada"},
    "he":    {"catalogue": "katalog", "products": "mutzarim", "portal": "portal", "blog": "blog", "about": "odot", "help": "ezra"},
    "hi":    {"catalogue": "katalog", "products": "utpad", "portal": "portal", "blog": "blog", "about": "hamare-bare-mein", "help": "sahayata"},
    "zh-cn": {"catalogue": "mulu", "products": "chanpin", "portal": "menhu", "blog": "boke", "about": "guanyu", "help": "bangzhu"},
    "zh-tw": {"catalogue": "mulu", "products": "chanpin", "portal": "menhu", "blog": "buluoge", "about": "guanyu", "help": "bangzhu"},
    "ja":    {"catalogue": "katarogu", "products": "seihin", "portal": "potaru", "blog": "burogu", "about": "kaisha", "help": "herupu"},
    "ko":    {"catalogue": "katalrogeu", "products": "jepum", "portal": "poteol", "blog": "beullogeu", "about": "sogae", "help": "doum"},
    "id":    {"catalogue": "katalog", "products": "produk", "portal": "portal", "blog": "blog", "about": "tentang", "help": "bantuan"},
    "vi":    {"catalogue": "danh-muc", "products": "san-pham", "portal": "cong-khach-hang", "blog": "blog", "about": "gioi-thieu", "help": "tro-giup"},
    "th":    {"catalogue": "katalok", "products": "sinkha", "portal": "photan", "blog": "blok", "about": "kiao-kap-rao", "help": "chuai-luea"},
}

FX: Dict[str, Tuple[str, str, float, bool]] = {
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

GTRANS_MAP: Dict[str, str] = {
    "pl": "pl", "de": "de", "fr": "fr", "fr-ca": "fr", "es": "es", "es-mx": "es",
    "it": "it", "pt": "pt", "pt-br": "pt", "nl": "nl", "cs": "cs", "sk": "sk",
    "ro": "ro", "hu": "hu", "sv": "sv", "no": "no", "da": "da", "fi": "fi",
    "el": "el", "tr": "tr", "uk": "uk", "ru": "ru", "ar": "ar", "he": "iw",
    "hi": "hi", "zh-cn": "zh-CN", "zh-tw": "zh-TW", "ja": "ja", "ko": "ko",
    "id": "id", "vi": "vi", "th": "th",
}

ARTICLE_ORDER = [
    "multipage-website-architecture-vs-single-page.html",
    "static-html-deployment-dns-tls-checklist.html",
    "multilingual-multi-currency-ux-for-global-smbs.html",
    "wcag-accessibility-mobile-first-business-websites.html",
    "schema-org-structured-data-and-image-licensing.html",
]

BASE_EN_STRINGS: Dict[str, str] = {
    "home_title": "ENTIU {lang_name} — {nav_marketplace} ({zip} / {turnkey})",
    "org_desc": "Global digital business platform offering 60 multipage website templates across 20 industries, 34 languages, 33 currencies, domains and static hosting.",
    "cat_title": "ENTIU 4.2 — 60 Multipage Website Templates (360 Real Pages)",
    "cat_desc": "Explore 60 multipage website templates across 20 industries. Zero duplicates, verified photography, 6 real business pages per template, 34 languages and 33 currencies.",
    "prod_title_tpl": "{brand} ({id}) — {industry} {count}-Page Website Template | ENTIU",
    "prod_desc_tpl": "{brand} ({id}): {count}-page {industry} website template in {style} style with {images} verified photos. Instant ZIP or Turnkey launch.",
    "prod_ld_name_tpl": "{brand} — {industry} Multipage Website Template ({id})",
    "prod_ld_desc_tpl": "{count}-page responsive HTML5 website template ({style}) with {images} verified photos, documentation, and commercial licence.",
    "prod_ld_offer_zip": "Template ZIP Source Package",
    "prod_ld_offer_tk": "Turnkey Launch (1 Year Eligible Domain + Hosting + SSL)",
    "portal_title": "Client Portal — ENTIU",
    "about_title": "About ENTIU — Global Multipage Business Websites",
    "about_desc": "Learn how ENTIU builds structurally distinct 6-page business website templates across 20 industries, 34 languages and 33 currencies.",
    "about_card3_desc": "Independent language and currency preferences worldwide with 34 localized storefronts and 33 FX currencies.",
    "help_title": "Help Centre — ENTIU",
    "help_desc": "Answers on ENTIU templates, ZIP installation, turnkey launches, domains, hosting, Stripe billing, refunds, and licensing.",
    "help_topic_stripe": "Stripe & WELCOME10",
    "help_topic_domain": "Domains & Hosting",
    "featured_kicker": "Featured 6-Page Editions",
    "featured_h2": "Start with verified 6-page flagship concepts",
    "featured_sub": "Inspect full product specifications, switch delivery language independently, or add directly to cart.",
    "blog_title": "ENTIU Guides & Engineering Playbooks — Multipage Business Websites",
    "blog_desc": "Practical architecture, deployment, multilingual UX, WCAG AA accessibility, and Schema.org structured-data guides for independent businesses launching static multipage websites.",
    "blog_kicker": "ENTIU 4.2 EDITORIAL & ENGINEERING GUIDES",
    "blog_h1": "Practical playbooks for multipage business websites",
    "blog_sub": "Clear technical and operational guides written for independent businesses, studios, and clinics launching static HTML5 websites — covering information architecture, edge DNS and TLS, global currency UX, WCAG AA accessibility, and Schema.org compliance.",
    "blog_search_lbl": "Filter guides by topic or keyword",
    "blog_search_ph": "Search DNS, WCAG, Schema.org, RTL...",
    "blog_read_btn": "Read Guide →",
    "blog_back_btn": "← All Guides",
    "blog_all_cat": "All",
    "blog_min_read": "min read",
    "blog_toc_title": "On This Page",
    "blog_key_takeaway": "Key Takeaway",
    "blog_empty": "No guides match that filter.",
    "blog_show_all": "Show all 5 guides",
    "blog_guides_count": "{shown} of {total} guides",
    "blog_cta_kicker": "HONEST TRANSPARENT PRICING",
    "blog_cta_h2": "Launch your 6-page website without agency retainers",
    "blog_cta_sub": "Every ENTIU template includes 6 dedicated HTML5 pages, exclusive local photography, a structured manifest.json, and step-by-step deployment instructions. Register in the Client Portal or join the newsletter for WELCOME10 (-10%).",
    "blog_with_welcome10": "With WELCOME10 (-10%):",
    "blog_next_btn": "Next Guide →",
}

BASE_EN_ARTICLES: Dict[str, Dict[str, Any]] = {
    "multipage-website-architecture-vs-single-page.html": {
        "category": "Information Architecture",
        "read_time": "6",
        "title": "Why 6-Page Website Architecture Outperforms Single-Page Sites for Service Businesses",
        "meta_desc": "How splitting services, diagnostics, pricing, credentials, and booking into 6 dedicated HTML5 pages sharpens search intent, ad deep-linking, and buyer clarity.",
        "lead": "Single-page landing templates are fast to publish, yet service businesses quickly outgrow a single scrolling document. Splitting core customer workflows across six focused HTML5 pages improves topical clarity, direct campaign linking, and buyer confidence without adding server complexity.",
        "takeaway": "Every distinct buyer question deserves its own dedicated URL, title, H1 heading, and structured layout. A six-page static architecture preserves the speed and zero-maintenance simplicity of static HTML while giving search engines and prospective clients clear entry points for services, credentials, pricing, and booking.",
        "sections": [
            {
                "h2": "1. Search Intent Separation and Semantic Focus",
                "p": [
                    "When an automotive workshop, dental practice, or law firm packs its company story, service catalogue, diagnostic capabilities, pricing tiers, and booking form into one long index page, every topic competes for relevance inside a single document.",
                    "Search crawlers rely on document-level signals — URL slug, page title, meta description, canonical tag, and primary H1 — to understand what a page answers. A six-page site assigns one concrete intent per HTML document so prospective clients land directly on services, pricing, or booking without scrolling past unrelated sections."
                ]
            },
            {
                "h2": "2. Navigation, Asset Weight, and Editing Isolation",
                "p": [
                    "Splitting content across dedicated pages keeps mobile vertical height predictable and ensures visitors only load the images and markup needed for the current view.",
                    "Updating pricing or team credentials edits a single isolated HTML file without risking layout shifts across unrelated homepage bands."
                ]
            },
            {
                "h2": "3. Real 6-Page Blueprints Across 20 Industries",
                "p": [
                    "A six-page layout should mirror how real buyers evaluate each profession: automotive workshops highlight diagnostics and booking, dental clinics feature treatments and doctors, and legal firms present practice areas and consultation pages."
                ]
            },
            {
                "h2": "4. Choosing Your Launch Path",
                "p": [
                    "Static HTML5 multi-page packages require no CMS database or monthly agency retainer. Choose the standalone Template ZIP for instant self-hosting on Cloudflare Pages or Netlify, or select the Turnkey Launch for managed domain registration, HTTPS SSL, and customisation within 24 hours."
                ]
            }
        ]
    },
    "static-html-deployment-dns-tls-checklist.html": {
        "category": "Web Engineering",
        "read_time": "7",
        "title": "Deploying a Static HTML5 Business Website: DNS, TLS, and Edge Hosting Checklist",
        "meta_desc": "Practical deployment checklist for static HTML5 business websites: ZIP package verification, edge hosting setup, DNS records, Full (strict) TLS, and form endpoints.",
        "lead": "A self-contained static HTML5 website needs no PHP runtime, database server, or build pipeline. Follow this four-part operational checklist to inspect your template package, deploy to an edge host, configure DNS and HTTPS cleanly, and connect your lead forms before going live.",
        "takeaway": "Vanilla HTML5 templates deploy directly as static files. Your launch checklist comes down to four predictable steps: verifying local relative asset paths, uploading the folder to an edge host, enforcing canonical HTTPS DNS routing, and wiring form submissions to an active endpoint.",
        "sections": [
            {
                "h2": "1. Pre-Flight Package Inspection",
                "p": [
                    "After extracting a static website ZIP, confirm that the extracted root directory contains index.html directly at the top level alongside the local assets folder, manifest.json, and README documentation.",
                    "Verify that all internal links and image paths use relative references and add a root robots.txt and sitemap.xml listing your production domain URLs."
                ]
            },
            {
                "h2": "2. Static Edge Hosting Setup",
                "p": [
                    "Static HTML5 sites run cleanly on Cloudflare Pages, Netlify, GitHub Pages, or traditional web hosts without a Node.js build step. Leave the build command empty, set the publish directory to the folder containing index.html, and smoke-test over local HTTP before pushing live."
                ]
            },
            {
                "h2": "3. DNS Records and TLS/HTTPS Cutover",
                "p": [
                    "Configure apex CNAME flattening or A records alongside a www CNAME with a single canonical 301 redirect so there is no duplicate host.",
                    "Always enable Full (strict) TLS encryption with automatic HTTP-to-HTTPS redirects rather than Flexible mode to avoid redirect loops."
                ]
            },
            {
                "h2": "4. Static Form and Lead Handling",
                "p": [
                    "Browser validation attributes validate inputs on the client, while submitting enquiries requires connecting the form action to a static form processor, Cloudflare Worker endpoint, or verified mailto fallback."
                ]
            }
        ]
    },
    "multilingual-multi-currency-ux-for-global-smbs.html": {
        "category": "Global UX & i18n",
        "read_time": "6",
        "title": "Designing Multilingual and Multi-Currency Storefronts Without Breaking Layout or SEO",
        "meta_desc": "Engineering patterns for decoupling language from currency, implementing bidirectional hreflang and canonical tags, and supporting right-to-left (RTL) layouts cleanly.",
        "lead": "International visitors rarely fit inside rigid country-equals-language assumptions. Decoupling language selection from currency display, implementing reciprocal hreflang tags, and writing layout-safe RTL rules let independent businesses serve cross-border customers cleanly.",
        "takeaway": "Treat country, language, and display currency as independent axes. A traveller browsing in English may prefer EUR or JPY pricing, while an Arabic-speaking customer in London may want an RTL interface paired with GBP.",
        "sections": [
            {
                "h2": "1. Decoupling Locale from Currency and Formatting Rules",
                "p": [
                    "Hard-coupling currency to language creates friction for expats, remote teams, and international buyers. Prices should recalculate deterministically from an authoritative server baseline using locale-aware number formatting and proper handling of zero-decimal currencies such as JPY, KRW, and VND."
                ]
            },
            {
                "h2": "2. Reciprocal hreflang and Canonical Hygiene",
                "p": [
                    "Each localized storefront prefix needs a self-referencing canonical URL and full reciprocal hreflang alternate links plus x-default so search engines serve the right regional page without duplicate-content flags.",
                    "Never force automatic IP redirects that prevent search bots or travellers from accessing another language version."
                ]
            },
            {
                "h2": "3. Supporting Right-to-Left (RTL) Without CSS Breakage",
                "p": [
                    "Languages such as Arabic and Hebrew mirror reading flow when dir='rtl' is active. Using CSS logical properties (margin-inline-start, text-start) instead of physical left/right offsets keeps navigation, cards, and forms balanced in both directions."
                ]
            },
            {
                "h2": "4. Cross-Border Industry Applications",
                "p": [
                    "Hospitality, real estate, and dining businesses benefit immediately from independent language and currency controls because international clients evaluate bookings before arrival."
                ]
            }
        ]
    },
    "wcag-accessibility-mobile-first-business-websites.html": {
        "category": "Accessibility & UX",
        "read_time": "6",
        "title": "Mobile-First & WCAG AA Accessibility Checklist for Small Business Websites",
        "meta_desc": "Practical frontend engineering standards for zero horizontal overflow from 320px to 1440px, WCAG 2.2 AA contrast in light and dark palettes, semantic landmarks, and reduced motion.",
        "lead": "Readable typography, predictable mobile wrapping, keyboard navigation, and verified colour contrast turn a small business site into an accessible storefront across narrow smartphones and wide desktop monitors alike.",
        "takeaway": "Every template is engineered across 320px, 375px, 768px, and 1440px viewports for zero horizontal overflow and WCAG 2.2 AA contrast ratios (>= 4.5:1 for body copy, >= 3.0:1 for large headings).",
        "sections": [
            {
                "h2": "1. Eliminating Horizontal Overflow from 320px to 1440px",
                "p": [
                    "Apply min-w-0 on grid and flex children, allow compact navigation bars to wrap cleanly, wrap wide tables inside overflow-x-auto containers, and constrain images fluidly with max-width: 100%."
                ]
            },
            {
                "h2": "2. WCAG 2.2 AA Contrast in Light and Dark Palettes",
                "p": [
                    "Pair light surfaces with high-contrast dark slate ink and deep emerald accents, reserving lighter zinc and mint tones strictly for deep dark backgrounds so body copy always exceeds the 4.5:1 contrast threshold."
                ]
            },
            {
                "h2": "3. Semantic Landmarks, Headings, and Reduced Motion",
                "p": [
                    "Use semantic header, nav, main, and footer landmarks, preserve one primary H1 per page followed by ordered H2/H3 sections, label every input control, and respect prefers-reduced-motion."
                ]
            },
            {
                "h2": "4. Pre-Launch Accessibility Verification",
                "p": [
                    "Verify keyboard tab order, alt descriptions, contrast ratios, and mobile viewport fit before publishing your production website."
                ]
            }
        ]
    },
    "schema-org-structured-data-and-image-licensing.html": {
        "category": "Technical SEO & Compliance",
        "read_time": "7",
        "title": "Structured Data (Schema.org) and Exclusive Image Licensing for Commercial Websites",
        "meta_desc": "How to match Schema.org JSON-LD types to page roles honestly without fabricated ratings, and verify commercial image provenance under CC0, Public Domain, and CC BY.",
        "lead": "Two technical disciplines protect a commercial website long after launch: honest machine-readable Schema.org JSON-LD that reflects visible page content, and locally bundled photography with verifiable open commercial licensing.",
        "takeaway": "Structured data must describe what is genuinely visible on the page — never invented review scores or ratings — and every photograph shipped in your package should carry a verifiable licence, author credit, and local file hash.",
        "sections": [
            {
                "h2": "1. Choosing Honest Schema.org Types by Page Role",
                "p": [
                    "Use WebSite and Organization on storefronts, Product and Offer on template pages with real prices and currencies, and Blog or Article on editorial guides. Never attach fabricated review counts or star-rating markup."
                ]
            },
            {
                "h2": "2. Validating JSON-LD Before Deployment",
                "p": [
                    "Always parse every application/ld+json script block programmatically during pre-release checks so trailing commas or unescaped quotes never invalidate your structured data."
                ]
            },
            {
                "h2": "3. Image Provenance and Commercial Licensing",
                "p": [
                    "Bundling local verified photographs under CC0, Public Domain, or CC BY 4.0 with a recorded attribution ledger prevents broken hotlinks and guarantees commercial compliance."
                ]
            },
            {
                "h2": "4. Single-Site Commercial Licence Clarity",
                "p": [
                    "Under the ENTIU Standard Commercial Licence, each Template ZIP or Turnkey purchase grants unlimited customisation for one commercial business website while prohibiting raw template redistribution."
                ]
            }
        ]
    }
}


def load_catalog() -> List[Dict[str, Any]]:
    with open(os.path.join(ROOT, "js", "v4-catalog-data.js"), "r", encoding="utf-8") as f:
        txt = f.read()
    m = re.search(r"window\.ENTIU_V4_CATALOG\s*=\s*(\[.*\]);?\s*$", txt, re.S)
    if not m:
        raise RuntimeError("Could not parse window.ENTIU_V4_CATALOG")
    return json.loads(m.group(1))


def load_manifest() -> Dict[str, Any]:
    with open(os.path.join(LOCALES_DIR, "manifest.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def fmt_price(gbp: float, ccy: str) -> str:
    sym, pos, rate, zero_dec = FX.get(ccy, FX["GBP"])
    val = round(gbp * rate)
    num = f"{val:,}"
    return f"{sym}{num}" if pos == "pre" else f"{num}{sym}"


def interp(s: str, vars_map: Dict[str, Any]) -> str:
    for k, v in vars_map.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def esc(v: Any) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def protect_placeholders(text: str) -> Tuple[str, List[str]]:
    tokens: List[str] = []
    def repl(m: re.Match) -> str:
        idx = len(tokens)
        tokens.append(m.group(0))
        return f"[[PH{idx}]]"
    pattern = (
        r"\{[a-zA-Z0-9_]+\}|ENTIU|WELCOME10|HTML5|Schema\.org|JSON-LD|WCAG 2\.2 AA|WCAG AA|"
        r"Cloudflare Pages|Cloudflare Worker|GitHub Pages|Netlify|Stripe|Public Domain|CC BY 4\.0|CC0|"
        r"manifest\.json|README\.md|index\.html|robots\.txt|sitemap\.xml|dir='rtl'|min-w-0|overflow-x-auto|"
        r"max-width: 100%|x-default|hreflang|HTTPS|DNS|TLS|SSL|ZIP|RTL|CMS|JPY|KRW|VND|EUR|GBP|H1|H2|H3"
    )
    protected = re.sub(pattern, repl, text)
    return protected, tokens


def restore_placeholders(text: str, tokens: List[str]) -> str:
    for idx, tok in enumerate(tokens):
        text = re.sub(rf"\[\[\s*PH\s*{idx}\s*\]\]", tok, text, flags=re.I)
    return text


def gtx_translate(text: str, target_lang: str) -> str:
    import urllib.request, urllib.parse
    url = "https://translate.googleapis.com/translate_a/single"
    params = urllib.parse.urlencode({
        "client": "gtx", "sl": "en", "tl": target_lang, "dt": "t"
    })
    body = urllib.parse.urlencode({"q": text}).encode("utf-8")
    req = urllib.request.Request(
        f"{url}?{params}", data=body,
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"}
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return "".join(seg[0] for seg in (payload[0] or []) if seg and seg[0])


def gtx_translate_strict(text: str, target_lang: str, context_label: str) -> str:
    last_err: Exception | None = None
    for attempt in range(4):
        try:
            res = (gtx_translate(text, target_lang) or "").strip()
            if res:
                return res
            last_err = RuntimeError("Empty translation response")
        except Exception as exc:
            last_err = exc
        time.sleep(0.8 * (2 ** attempt))
    raise RuntimeError(f"Translation failed for {context_label} (tl={target_lang}): {last_err}")


def translate_locale_bundle(code: str, flat_items: List[Tuple[str, str]]) -> Tuple[str, Dict[str, str]]:
    target = GTRANS_MAP[code]
    sep = "\n"
    out: Dict[str, str] = {}

    batches: List[List[Tuple[str, str, List[str]]]] = []
    cur_batch: List[Tuple[str, str, List[str]]] = []
    cur_len = 0
    for k, v in flat_items:
        clean_v = v.replace("\n", " ").strip()
        p, toks = protect_placeholders(clean_v)
        if cur_batch and (cur_len + len(p) + 1 > 2800 or len(cur_batch) >= 20):
            batches.append(cur_batch)
            cur_batch = []
            cur_len = 0
        cur_batch.append((k, p, toks))
        cur_len += len(p) + 1
    if cur_batch:
        batches.append(cur_batch)

    for batch in batches:
        joined = sep.join(x[1] for x in batch)
        translated_parts: List[str] = []
        for attempt in range(3):
            try:
                res = gtx_translate(joined, target)
                parts = [ln.strip() for ln in (res or "").splitlines() if ln.strip()]
                if len(parts) == len(batch):
                    translated_parts = parts
                    break
            except Exception:
                time.sleep(0.8 * (2 ** attempt))
        if len(translated_parts) != len(batch):
            mid = max(1, len(batch) // 2)
            for sub in (batch[:mid], batch[mid:]):
                if not sub:
                    continue
                sub_parts: List[str] = []
                for attempt in range(2):
                    try:
                        res = gtx_translate(sep.join(x[1] for x in sub), target)
                        parts = [ln.strip() for ln in (res or "").splitlines() if ln.strip()]
                        if len(parts) == len(sub):
                            sub_parts = parts
                            break
                    except Exception:
                        time.sleep(0.8 * (2 ** attempt))
                if len(sub_parts) != len(sub):
                    sub_parts = [
                        gtx_translate_strict(p, target, f"{code}:{item_k}")
                        for item_k, p, _ in sub
                    ]
                translated_parts.extend(sub_parts)
        for (k, orig_p, toks), tr_txt in zip(batch, translated_parts):
            restored = restore_placeholders(tr_txt, toks)
            orig_phs = re.findall(r"\{[a-zA-Z0-9_]+\}", restore_placeholders(orig_p, toks))
            if any(ph not in restored for ph in orig_phs) or not restored.strip():
                raise RuntimeError(f"Placeholder mismatch or empty translation for {code}:{k}: {restored!r}")
            out[k] = restored
        time.sleep(0.15)

    return code, out


def init_i18n_data() -> Dict[str, Any]:
    manifest = load_manifest()
    catalog = load_catalog()
    with open(os.path.join(TPL_LOCALES_DIR, "source.json"), "r", encoding="utf-8") as f:
        tpl_src = json.load(f)
    src_idx = {s: i for i, s in enumerate(tpl_src)}
    styles_en = [item["style"] for item in catalog]

    # Flatten English strings + articles into (key, text)
    flat_items: List[Tuple[str, str]] = [(f"s.{k}", v) for k, v in BASE_EN_STRINGS.items()]
    for slug, art in BASE_EN_ARTICLES.items():
        flat_items.append((f"a.{slug}.category", art["category"]))
        flat_items.append((f"a.{slug}.title", art["title"]))
        flat_items.append((f"a.{slug}.meta_desc", art["meta_desc"]))
        flat_items.append((f"a.{slug}.lead", art["lead"]))
        flat_items.append((f"a.{slug}.takeaway", art["takeaway"]))
        for si, sec in enumerate(art["sections"]):
            flat_items.append((f"a.{slug}.sec{si}.h2", sec["h2"]))
            for pi, ptxt in enumerate(sec["p"]):
                flat_items.append((f"a.{slug}.sec{si}.p{pi}", ptxt))

    existing: Dict[str, Any] = {}
    if os.path.isfile(I18N_DATA_PATH):
        try:
            with open(I18N_DATA_PATH, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            existing = {}

    data: Dict[str, Any] = {}

    # English locales (en-gb & en-us)
    for en_code in ("en-gb", "en-us"):
        strings_en = dict(BASE_EN_STRINGS)
        if en_code == "en-us":
            for k in list(strings_en.keys()):
                strings_en[k] = (
                    strings_en[k]
                    .replace("Centre", "Center")
                    .replace("Licence", "License")
                    .replace("licence", "license")
                    .replace("customisation", "customization")
                    .replace("Customisation", "Customization")
                )
        data[en_code] = {
            "slugs": ROUTE_SLUGS[en_code],
            "styles": {s: s for s in styles_en},
            "strings": strings_en,
            "articles": BASE_EN_ARTICLES,
        }

    # Non-English 32 locales
    to_translate: List[str] = []
    for loc in manifest["locales"]:
        c = loc["code"]
        if c in ("en-gb", "en-us"):
            continue
        # Reuse existing translated entry if complete
        if c in existing and len(existing[c].get("strings", {})) == len(BASE_EN_STRINGS) and len(existing[c].get("articles", {})) == len(BASE_EN_ARTICLES):
            tpl_pack = json.load(open(os.path.join(TPL_LOCALES_DIR, f"{c}.json"), "r", encoding="utf-8"))
            existing[c]["slugs"] = ROUTE_SLUGS[c]
            existing[c]["styles"] = {s: tpl_pack[src_idx[s]] for s in styles_en}
            data[c] = existing[c]
        else:
            to_translate.append(c)

    if to_translate:
        print(f"Translating storefront i18n data for {len(to_translate)} locales via gtx...", flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = {pool.submit(translate_locale_bundle, c, flat_items): c for c in to_translate}
            for fut in as_completed(futs):
                code, tr_map = fut.result()
                tpl_pack = json.load(open(os.path.join(TPL_LOCALES_DIR, f"{code}.json"), "r", encoding="utf-8"))
                strings_loc = {k: tr_map[f"s.{k}"] for k in BASE_EN_STRINGS}
                articles_loc: Dict[str, Any] = {}
                for slug, art in BASE_EN_ARTICLES.items():
                    secs = []
                    for si, sec in enumerate(art["sections"]):
                        secs.append({
                            "h2": tr_map[f"a.{slug}.sec{si}.h2"],
                            "p": [tr_map[f"a.{slug}.sec{si}.p{pi}"] for pi in range(len(sec["p"]))],
                        })
                    articles_loc[slug] = {
                        "category": tr_map[f"a.{slug}.category"],
                        "read_time": art["read_time"],
                        "title": tr_map[f"a.{slug}.title"],
                        "meta_desc": tr_map[f"a.{slug}.meta_desc"],
                        "lead": tr_map[f"a.{slug}.lead"],
                        "takeaway": tr_map[f"a.{slug}.takeaway"],
                        "sections": secs,
                    }
                data[code] = {
                    "slugs": ROUTE_SLUGS[code],
                    "styles": {s: tpl_pack[src_idx[s]] for s in styles_en},
                    "strings": strings_loc,
                    "articles": articles_loc,
                }
                with open(I18N_DATA_PATH, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print(f"  translated {code} ({len(tr_map)} strings)", flush=True)

    # Verify zero verbatim English article fallbacks across all 32 non-English locales
    en_leaks: List[str] = []
    for loc in manifest["locales"]:
        c = loc["code"]
        if c in ("en-gb", "en-us"):
            continue
        for slug, art in data[c]["articles"].items():
            ea = BASE_EN_ARTICLES[slug]
            for field in ("category", "title", "meta_desc", "lead", "takeaway"):
                if art[field].strip() == ea[field].strip():
                    en_leaks.append(f"{c}:{slug}.{field}")
            for si, sec in enumerate(art["sections"]):
                esec = ea["sections"][si]
                if sec["h2"].strip() == esec["h2"].strip():
                    en_leaks.append(f"{c}:{slug}.sec{si}.h2")
                for pi, ptxt in enumerate(sec["p"]):
                    if ptxt.strip() == esec["p"][pi].strip():
                        en_leaks.append(f"{c}:{slug}.sec{si}.p{pi}")
    if en_leaks:
        raise RuntimeError(f"Untranslated English article strings detected: {en_leaks}")

    # Preserve manifest order
    ordered = {loc["code"]: data[loc["code"]] for loc in manifest["locales"]}
    with open(I18N_DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(ordered, f, indent=2, ensure_ascii=False)
    print(f"Saved {I18N_DATA_PATH} ({len(ordered)} locales).")
    return ordered


def write_file(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.rstrip() + "\n")


def build_hreflang_tags(locales: List[Dict[str, Any]], x_default_url: str, url_for_loc) -> str:
    lines = [f'  <link rel="alternate" hreflang="x-default" href="{esc(x_default_url)}" />']
    for l in locales:
        lines.append(f'  <link rel="alternate" hreflang="{esc(l["bcp47"])}" href="{esc(url_for_loc(l))}" />')
    return "\n".join(lines)


def build_header(
    d: Dict[str, str],
    depth: int,
    slugs: Dict[str, str],
    active_route: str,
    extra_buttons: str = "",
) -> str:
    home_href = "./" if depth == 1 else "../"
    prefix_rel = "" if depth == 1 else "../"
    cat_href = f"{prefix_rel}{slugs['catalogue']}/"
    blog_href = f"{prefix_rel}{slugs['blog']}/"
    portal_href = f"{prefix_rel}{slugs['portal']}/"
    about_href = f"{prefix_rel}{slugs['about']}/"
    help_href = f"{prefix_rel}{slugs['help']}/"

    def nav_cls(route: str) -> str:
        if route == active_route:
            return "text-zinc-950 font-bold whitespace-nowrap"
        return "hover:text-zinc-950 transition whitespace-nowrap"

    return f"""  <header class="sticky top-0 z-40 border-b border-zinc-200/80 bg-white/95 backdrop-blur-xl">
    <div class="mx-auto flex max-w-[1400px] flex-wrap xl:flex-nowrap items-center justify-between gap-2.5 px-4 sm:px-5 py-2.5 min-w-0">
      <div class="flex items-center gap-4 min-w-0">
        <a href="{esc(home_href)}" class="flex items-center gap-2 shrink-0">
          <span class="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-950 font-display text-xs font-extrabold text-white">ES</span>
          <span class="font-display text-[15px] font-extrabold tracking-tight text-zinc-950">Entiu<span class="text-zinc-600 font-semibold">.store</span></span>
        </a>
        <nav aria-label="Primary navigation" class="hidden md:flex items-center gap-4 text-[13px] font-medium text-zinc-600 min-w-0">
          <a href="{esc(home_href)}" data-t="nav_home" class="{nav_cls('home')}">{esc(d['nav_home'])}</a>
          <a href="{esc(cat_href)}" data-t="nav_marketplace" class="inline-flex items-center gap-1.5 font-bold text-emerald-700 hover:text-zinc-950 transition whitespace-nowrap">{esc(d['nav_marketplace'])}</a>
          <a href="{esc(blog_href)}" data-t="nav_blog" class="{nav_cls('blog')}">{esc(d['nav_blog'])}</a>
          <a href="{esc(portal_href)}" data-t="nav_portal" class="{nav_cls('portal')}">{esc(d['nav_portal'])}</a>
          <a href="{esc(about_href)}" data-t="nav_about" class="{nav_cls('about')} hidden xl:inline">{esc(d['nav_about'])}</a>
          <a href="{esc(help_href)}" data-t="nav_help" class="{nav_cls('help')} hidden xl:inline">{esc(d['nav_help'])}</a>
        </nav>
      </div>
      <div class="flex flex-wrap xl:flex-nowrap items-center gap-1.5 sm:gap-2 min-w-0 max-w-full">
        <div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>
        <div id="clientPortalSlot" class="min-w-0"></div>
        {extra_buttons}
        <button type="button" onclick="EntiuCart.open()" class="inline-flex items-center gap-1.5 rounded-full bg-zinc-950 px-3 sm:px-4 py-1.5 sm:py-2 text-xs font-semibold text-white hover:bg-zinc-800 transition cursor-pointer shrink-0 whitespace-nowrap">
          <span data-t="nav_cart">{esc(d['nav_cart'])}</span>
          <span id="bagCount" class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[10px] font-extrabold text-zinc-950">0</span>
        </button>
        <button id="mobileNavBtn" type="button" data-t-aria="nav_menu_open" aria-label="{esc(d['nav_menu_open'])}" onclick="document.getElementById('mobileNavDrawer').classList.toggle('hidden')" class="md:hidden rounded-full border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-bold text-zinc-800 cursor-pointer shrink-0">☰</button>
      </div>
    </div>
    <div id="mobileNavDrawer" class="hidden md:hidden border-t border-zinc-200 bg-white px-4 py-3 space-y-2 text-xs font-semibold text-zinc-700">
      <div class="flex flex-wrap gap-2">
        <a href="{esc(home_href)}" data-t="nav_home" class="rounded-full bg-zinc-100 px-3 py-1.5 text-zinc-900">{esc(d['nav_home'])}</a>
        <a href="{esc(cat_href)}" data-t="nav_marketplace" class="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-emerald-800 font-bold">{esc(d['nav_marketplace'])}</a>
        <a href="{esc(blog_href)}" data-t="nav_blog" class="rounded-full bg-zinc-100 px-3 py-1.5 text-zinc-900">{esc(d['nav_blog'])}</a>
        <a href="{esc(portal_href)}" data-t="nav_portal" class="rounded-full bg-zinc-100 px-3 py-1.5 text-zinc-900">{esc(d['nav_portal'])}</a>
        <a href="{esc(about_href)}" data-t="nav_about" class="rounded-full bg-zinc-100 px-3 py-1.5 text-zinc-900">{esc(d['nav_about'])}</a>
        <a href="{esc(help_href)}" data-t="nav_help" class="rounded-full bg-zinc-100 px-3 py-1.5 text-zinc-900">{esc(d['nav_help'])}</a>
      </div>
    </div>
  </header>"""


def build_footer(d: Dict[str, str], depth: int, slugs: Dict[str, str]) -> str:
    asset_prefix = "../" if depth == 1 else "../../"
    home_href = "./" if depth == 1 else "../"
    prefix_rel = "" if depth == 1 else "../"
    return f"""  <footer class="border-t border-zinc-200 bg-white py-8 text-xs text-zinc-600">
    <div class="mx-auto flex max-w-[1400px] flex-col items-center justify-between gap-3 px-4 sm:px-5 sm:flex-row">
      <span data-t="footer_copy">{esc(d['footer_copy'])}</span>
      <div class="flex flex-wrap items-center justify-center gap-4 text-[11px] font-medium text-zinc-600">
        <a href="{esc(home_href)}" data-t="nav_home" class="hover:text-zinc-950 hover:underline">{esc(d['nav_home'])}</a>
        <a href="{esc(prefix_rel + slugs['catalogue'] + '/')}" data-t="nav_marketplace" class="hover:text-zinc-950 hover:underline">{esc(d['nav_marketplace'])}</a>
        <a href="{esc(prefix_rel + slugs['blog'] + '/')}" data-t="nav_blog" class="hover:text-zinc-950 hover:underline">{esc(d['nav_blog'])}</a>
        <a href="{esc(prefix_rel + slugs['portal'] + '/')}" data-t="nav_portal" class="hover:text-zinc-950 hover:underline">{esc(d['nav_portal'])}</a>
        <a href="{esc(prefix_rel + slugs['about'] + '/')}" data-t="nav_about" class="hover:text-zinc-950 hover:underline">{esc(d['nav_about'])}</a>
        <a href="{esc(prefix_rel + slugs['help'] + '/')}" data-t="nav_help" class="hover:text-zinc-950 hover:underline">{esc(d['nav_help'])}</a>
        <a href="{asset_prefix}legal/terms.html" data-t="legal_terms" class="hover:text-zinc-950 hover:underline">{esc(d['legal_terms'])}</a>
        <a href="{asset_prefix}legal/privacy.html" data-t="legal_privacy" class="hover:text-zinc-950 hover:underline">{esc(d['legal_privacy'])}</a>
        <a href="{asset_prefix}legal/cookies.html" data-t="legal_cookies" class="hover:text-zinc-950 hover:underline">{esc(d['legal_cookies'])}</a>
        <a href="{asset_prefix}legal/refunds.html" data-t="legal_refunds" class="hover:text-zinc-950 hover:underline">{esc(d['legal_refunds'])}</a>
        <a href="{asset_prefix}legal/license.html" data-t="legal_license" class="hover:text-zinc-950 hover:underline">{esc(d['legal_license'])}</a>
        <a href="{asset_prefix}legal/company.html" data-t="legal_company" class="hover:text-zinc-950 hover:underline">{esc(d['legal_company'])}</a>
        <button type="button" onclick="if(window.EntiuConsent)window.EntiuConsent.open()" data-t="legal_cookie_settings" class="hover:text-zinc-950 hover:underline cursor-pointer">{esc(d['legal_cookie_settings'])}</button>
      </div>
      <span><span data-t="footer_contact">{esc(d['footer_contact'])}</span> <a href="mailto:hello@entiu.store" class="font-semibold text-zinc-900 hover:underline ltr-keep">hello@entiu.store</a></span>
    </div>
  </footer>"""


def build_head_common(
    *,
    title: str,
    desc: str,
    bcp47: str,
    canonical_url: str | None,
    hreflang_block: str,
    asset_prefix: str,
    font_url: str,
    direction: str,
    og_type: str = "website",
    og_url_override: str | None = None,
    robots: str = "index, follow, max-image-preview:large",
    json_ld: Any = None,
) -> str:
    canon_tag = f'  <link rel="canonical" href="{esc(canonical_url)}" />\n' if canonical_url else ""
    hl_block = (hreflang_block + "\n") if hreflang_block else ""
    font_tag = f'  <link rel="stylesheet" href="{esc(font_url)}" />\n' if font_url else ""
    rtl_tag = f'  <link rel="stylesheet" href="{asset_prefix}css/rtl.css?v=4.2" />\n' if direction == "rtl" else ""
    ld_tag = f'  <script type="application/ld+json">\n{json.dumps(json_ld, indent=2, ensure_ascii=False)}\n  </script>\n' if json_ld else ""
    og_url = og_url_override or canonical_url or "https://entiu.store/"
    return f"""  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="robots" content="{esc(robots)}" />
{canon_tag}{hl_block}  <link rel="icon" type="image/svg+xml" href="{asset_prefix}favicon.svg" />
  <meta property="og:type" content="{esc(og_type)}" />
  <meta property="og:site_name" content="ENTIU" />
  <meta property="og:locale" content="{esc(bcp47.replace('-', '_'))}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{esc(og_url)}" />
  <meta property="og:image" content="https://entiu.store/og-cover.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="https://entiu.store/og-cover.png" />
{ld_tag}  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />
{font_tag}{rtl_tag}  <link rel="stylesheet" href="{asset_prefix}css/entiu-tw.min.css?v=4.2" />
  <style>body{{background:#f6f6f7;color:#111113;font-family:'Inter',sans-serif;-webkit-font-smoothing:antialiased;}}.font-editorial{{font-family:'Instrument Serif',serif;}}.font-display{{font-family:'Plus Jakarta Sans',sans-serif;}}</style>"""


def build_home_page(
    loc: Dict[str, Any],
    locales: List[Dict[str, Any]],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
    catalog: List[Dict[str, Any]],
) -> str:
    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    ccy = loc["defaultCcy"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]
    styles = i18n_loc["styles"]
    articles = i18n_loc["articles"]

    zip_p = fmt_price(15, ccy)
    tk_p = fmt_price(60, ccy)
    vmap = {"zip": zip_p, "turnkey": tk_p, "count": len(catalog), "currency": ccy, "lang_name": loc["name"], "nav_marketplace": d["nav_marketplace"]}

    title = interp(strings["home_title"], vmap)
    desc = interp(d["hero_sub"], vmap)
    canonical = f"https://entiu.store/{code}/"
    hl_block = build_hreflang_tags(locales, "https://entiu.store/", lambda l: f"https://entiu.store/{l['code']}/")

    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "ENTIU",
                "inLanguage": bcp47,
                "url": canonical,
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": f"https://entiu.store/{code}/{slugs['catalogue']}/?q={{search_term_string}}",
                    "query-input": "required name=search_term_string",
                },
            },
            {
                "@type": "Organization",
                "name": "ENTIU",
                "url": "https://entiu.store/",
                "email": "hello@entiu.store",
                "description": strings["org_desc"],
            },
            {
                "@type": "WebPage",
                "name": title,
                "description": desc,
                "inLanguage": bcp47,
                "url": canonical,
            },
        ],
    }

    head_html = build_head_common(
        title=title, desc=desc, bcp47=bcp47, canonical_url=canonical,
        hreflang_block=hl_block, asset_prefix="../", font_url=loc.get("fontUrl", ""),
        direction=direction, json_ld=json_ld,
    )
    header_html = build_header(d, depth=1, slugs=slugs, active_route="home")
    footer_html = build_footer(d, depth=1, slugs=slugs)

    # Featured flagship cards (must include ENTIU-AUTO-001 inside /{code}/{products}/!)
    featured_ids = ["ENTIU-AUTO-001", "ENTIU-AGENCY-001", "ENTIU-GASTRO-002"]
    cat_by_id = {x["id"]: x for x in catalog}
    featured_cards = []
    for fid in featured_ids:
        it = cat_by_id.get(fid)
        if not it:
            continue
        loc_ind = d.get("ind_" + it["industryKey"], it["industry"])
        loc_style = styles.get(it["style"], it["style"])
        featured_cards.append(f"""        <article class="rounded-2xl border border-zinc-200 bg-white overflow-hidden shadow-2xs hover:border-zinc-950 hover:shadow-lg transition flex flex-col min-w-0">
          <a href="{esc(slugs['products'])}/{esc(fid)}.html" class="block relative h-44 overflow-hidden bg-zinc-900 border-b border-zinc-100">
            <img src="../{esc(it['desktopImg'])}" alt="{esc(it['brand'])}" class="h-full w-full object-cover" loading="lazy" />
            <span class="absolute left-3 top-3 rounded-full bg-zinc-950/85 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-300 ltr-keep">{esc(fid)} · {it['pageCount']}P</span>
          </a>
          <div class="p-4 flex-1 flex flex-col justify-between gap-3">
            <div class="min-w-0">
              <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600">{esc(loc_ind)}</div>
              <a href="{esc(slugs['products'])}/{esc(fid)}.html" class="mt-0.5 block font-display text-base font-extrabold text-zinc-950 hover:underline truncate">{esc(it['brand'])}</a>
              <p class="mt-1 text-xs text-zinc-600 line-clamp-2">{esc(loc_style)}</p>
            </div>
            <div class="flex flex-wrap items-center gap-2 pt-2 border-t border-zinc-100">
              <a href="{esc(slugs['products'])}/{esc(fid)}.html" data-t="btn_product_details" class="rounded-full bg-zinc-950 px-3.5 py-1.5 text-[11px] font-bold text-white hover:bg-zinc-800">{esc(d['btn_product_details'])}</a>
              <a href="../{esc(it['demoUrl'])}?tpl_lang={esc(code)}" target="_blank" data-t="btn_live" class="rounded-full border border-zinc-200 px-3 py-1.5 text-[11px] font-bold text-zinc-800 hover:border-zinc-950">{esc(d['btn_live'])} ↗</a>
              <button type="button" onclick="EntiuCart.addItem('{esc(fid)}','zip',false)" class="rounded-full border border-zinc-950 px-2.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white cursor-pointer">{esc(interp(d['btn_add_zip'], {'price': zip_p}))}</button>
            </div>
          </div>
        </article>""")

    # 20 Industries static grid (zero ?lang=, links strictly to /{code}/{catalogue}/?industry=...)
    seen_ind = set()
    ind_cards = []
    meta_txt = d["industries_concepts_meta"]
    for it in catalog:
        ik = it["industryKey"]
        if ik in seen_ind:
            continue
        seen_ind.add(ik)
        loc_ind = d.get("ind_" + ik, it["industry"])
        ind_cards.append(f"""        <a href="{esc(slugs['catalogue'])}/?industry={esc(ik)}" class="group rounded-2xl border border-zinc-200 bg-white overflow-hidden hover:border-zinc-950 hover:shadow-md transition block min-w-0">
          <div class="h-24 overflow-hidden bg-zinc-900 border-b border-zinc-100">
            <img src="../{esc(it['desktopImg'])}" alt="{esc(loc_ind)}" class="h-full w-full object-cover group-hover:scale-105 transition duration-500" loading="lazy" />
          </div>
          <div class="p-3.5">
            <div class="font-display text-sm font-extrabold text-zinc-950 truncate">{esc(loc_ind)}</div>
            <div class="mt-0.5 text-[11px] font-semibold text-emerald-700">{esc(meta_txt)}</div>
          </div>
        </a>""")

    # 5 Localized blog article links
    guide_links = "\n".join(
        f'              <a href="{esc(slugs["blog"])}/{esc(ag)}" class="hover:text-zinc-950 hover:underline">{esc(articles[ag]["title"])}</a>'
        for ag in ARTICLE_ORDER
    )

    # Regional market pills (direct canonical paths)
    hub_pills = "\n".join(
        f'            <a href="../{esc(l["code"])}/" class="rounded-full border border-zinc-200 bg-white px-3 py-1.5 text-zinc-800 hover:border-zinc-900">{esc(l["name"])}</a>'
        for l in locales
    )

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="home">
<head>
{head_html}
</head>
<body class="min-h-screen overflow-x-hidden flex flex-col">
{header_html}

  <section class="relative overflow-hidden border-b border-zinc-800 bg-[#090b10] text-white">
    <div class="pointer-events-none absolute inset-0" style="background: radial-gradient(circle at 18% 20%, rgba(16,185,129,0.16), transparent 42%), radial-gradient(circle at 82% 15%, rgba(56,189,248,0.14), transparent 44%), linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px); background-size: 100% 100%, 100% 100%, 48px 48px, 48px 48px;"></div>
    <div class="relative mx-auto max-w-[1400px] px-4 sm:px-5 py-10 md:py-16">
      <div class="grid gap-10 lg:grid-cols-12 lg:items-center">
        <div class="lg:col-span-7 min-w-0">
          <div class="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3.5 py-1 text-[11px] font-semibold tracking-wide text-zinc-200">
            <span class="h-1.5 w-1.5 rounded-full bg-emerald-400"></span>
            <span data-t="hero_badge">{esc(interp(d['hero_badge'], vmap))}</span>
          </div>
          <h1 class="mt-5 font-display text-3xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-[52px] leading-[1.08] break-words">
            <span data-t="hero_h1_top">{esc(interp(d['hero_h1_top'], vmap))}</span><br />
            <span data-t="hero_h1_em" class="font-editorial italic font-normal text-emerald-300">{esc(interp(d['hero_h1_em'], vmap))}</span>
          </h1>
          <p data-t="hero_sub" class="mt-5 max-w-xl text-sm sm:text-[15px] leading-relaxed text-zinc-300">{esc(desc)}</p>
          <div class="mt-5 inline-flex flex-wrap items-center gap-x-4 gap-y-1.5 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-xs text-zinc-300">
            <span><span data-t="pkg_zip_name">{esc(d['pkg_zip_name'])}</span>: <strong class="text-white ltr-keep"><span data-price-gbp="15">{esc(zip_p)}</span></strong> <span data-t="pkg_zip_sub" class="text-zinc-400">{esc(d['pkg_zip_sub'])}</span></span>
            <span class="text-zinc-500">·</span>
            <span><span data-t="pkg_turnkey_name">{esc(d['pkg_turnkey_name'])}</span>: <strong class="text-emerald-300 ltr-keep"><span data-price-gbp="60">{esc(tk_p)}</span></strong></span>
            <span class="text-zinc-500">·</span>
            <span data-t="promo_pill" class="text-emerald-300 font-semibold ltr-keep">{esc(d['promo_pill'])}</span>
          </div>
          <div class="mt-7 flex flex-wrap items-center gap-3">
            <a href="{esc(slugs['catalogue'])}/" class="inline-flex items-center gap-2 rounded-full bg-emerald-400 px-6 py-3.5 text-sm font-extrabold text-zinc-950 hover:bg-emerald-300 transition">
              <span data-t="cta_explore_marketplace">{esc(d['cta_explore_marketplace'])}</span>
            </a>
            <button type="button" onclick="EntiuCart.addItem('ENTIU-AUTO-001','turnkey',true)" class="inline-flex items-center gap-2 rounded-full bg-white px-5 py-3.5 text-sm font-extrabold text-zinc-950 hover:bg-zinc-200 transition cursor-pointer">
              <span data-t="cta_order_turnkey">{esc(interp(d['cta_order_turnkey'], vmap))}</span>
            </button>
            <a href="#pricing" class="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/5 px-5 py-3.5 text-sm font-bold text-white hover:border-white hover:bg-white/10 transition">
              <span data-t="nav_pricing">{esc(d['nav_pricing'])}</span>
            </a>
          </div>
          <div class="mt-8 grid grid-cols-1 sm:grid-cols-2 lg:flex lg:flex-wrap lg:items-center gap-x-6 gap-y-2.5 text-xs font-medium text-zinc-300">
            <span class="inline-flex items-center gap-1.5"><span class="text-emerald-400">✓</span><span data-t="trust_stripe">{esc(d['trust_stripe'])}</span></span>
            <span class="inline-flex items-center gap-1.5"><span class="text-emerald-400">✓</span><span data-t="trust_24h">{esc(d['trust_24h'])}</span></span>
            <span class="inline-flex items-center gap-1.5"><span class="text-emerald-400">✓</span><span data-t="trust_domain_ssl">{esc(d['trust_domain_ssl'])}</span></span>
            <span class="inline-flex items-center gap-1.5"><span class="text-emerald-400">✓</span><span data-t="trust_global">{esc(d['trust_global'])}</span></span>
          </div>
        </div>

        <div class="lg:col-span-5 space-y-4 min-w-0">
          <div class="group block overflow-hidden rounded-2xl border border-white/15 bg-zinc-900 shadow-2xl transition hover:border-emerald-400/50">
            <div class="flex items-center justify-between gap-2 border-b border-white/10 bg-zinc-950/90 px-3.5 py-2">
              <div class="flex items-center gap-1.5 shrink-0"><span class="h-2.5 w-2.5 rounded-full bg-zinc-700"></span><span class="h-2.5 w-2.5 rounded-full bg-zinc-700"></span><span class="h-2.5 w-2.5 rounded-full bg-zinc-700"></span></div>
              <a href="{esc(slugs['products'])}/ENTIU-AGENCY-001.html" class="rounded-md bg-white/5 px-2.5 py-0.5 font-mono text-[10px] text-zinc-300 hover:text-white transition truncate ltr-keep">ENTIU-AGENCY-001</a>
              <a id="heroCardDemoLink" href="../templates/v4/ENTIU-AGENCY-001/index.html?tpl_lang={esc(code)}" target="_blank" data-t="hero_card_demo" class="text-[10px] font-bold text-emerald-400 hover:underline shrink-0">{esc(d['hero_card_demo'])}</a>
            </div>
            <div class="relative h-52 w-full overflow-hidden">
              <img src="../templates/v4/ENTIU-AGENCY-001/screenshots/desktop_1440.webp" alt="KINETIK STUDIO" class="h-full w-full object-cover opacity-85 transition duration-500 group-hover:scale-105" />
              <div class="absolute inset-0 bg-gradient-to-t from-zinc-950 via-zinc-950/50 to-transparent"></div>
              <div class="absolute inset-x-4 bottom-4 flex flex-wrap items-end justify-between gap-3">
                <div class="min-w-0">
                  <span data-t="hero_card_badge" class="inline-block rounded bg-emerald-500/20 border border-emerald-400/30 px-2 py-0.5 text-[10px] font-bold text-emerald-300">{esc(d['hero_card_badge'])}</span>
                  <div class="mt-1 font-display text-lg font-extrabold text-white leading-tight">KINETIK STUDIO</div>
                  <div data-t="hero_card_sub" class="text-[11px] text-zinc-300">{esc(d['hero_card_sub'])}</div>
                </div>
                <a href="{esc(slugs['products'])}/ENTIU-AGENCY-001.html" data-t="btn_details" class="shrink-0 rounded-full bg-white px-3.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-emerald-300 transition">{esc(d['btn_details'])}</a>
              </div>
            </div>
          </div>

          <div class="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
            <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] font-semibold text-zinc-300 mb-2">
              <span data-t="checker_title" class="tracking-wider uppercase">{esc(d['checker_title'])}</span>
              <span data-t="checker_badge" class="text-emerald-400 font-bold">{esc(interp(d['checker_badge'], vmap))}</span>
            </div>
            <form onsubmit="checkHeroDomain(event)" class="flex gap-2 min-w-0">
              <input id="heroDomainInput" type="text" data-t-placeholder="checker_placeholder" placeholder="{esc(d['checker_placeholder'])}" class="min-w-0 flex-1 rounded-xl border border-white/15 bg-zinc-950/80 px-3.5 py-2.5 text-sm text-white placeholder-zinc-400 focus:border-emerald-400 focus:outline-none ltr-keep" />
              <button type="submit" data-t="checker_btn" class="shrink-0 rounded-xl bg-emerald-400 px-4 py-2.5 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer">{esc(d['checker_btn'])}</button>
            </form>
            <div id="heroDomainResult" data-t="checker_hint" class="mt-2 min-h-[16px] text-xs text-zinc-400">{esc(d['checker_hint'])}</div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <main class="flex-1 w-full">
    <section class="border-b border-zinc-200 bg-white py-12">
      <div class="mx-auto max-w-[1400px] px-4 sm:px-5">
        <div class="flex flex-wrap items-end justify-between gap-4 mb-6">
          <div class="min-w-0">
            <span class="text-[11px] font-bold uppercase tracking-widest text-emerald-700">{esc(strings['featured_kicker'])}</span>
            <h2 class="mt-1 font-display text-2xl sm:text-3xl font-extrabold tracking-tight text-zinc-950">{esc(strings['featured_h2'])}</h2>
            <p class="mt-1.5 text-xs sm:text-sm text-zinc-600">{esc(strings['featured_sub'])}</p>
          </div>
          <a href="{esc(slugs['catalogue'])}/" data-t="showcase_open_all" class="rounded-full bg-zinc-950 px-5 py-2.5 text-xs font-extrabold text-white hover:bg-zinc-800 transition shrink-0">{esc(d['showcase_open_all'])}</a>
        </div>
        <div class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
{chr(10).join(featured_cards)}
        </div>
      </div>
    </section>

    <section class="border-b border-zinc-200/80 bg-[#f6f6f7] py-12">
      <div class="mx-auto max-w-[1400px] px-4 sm:px-5">
        <div class="flex flex-wrap items-end justify-between gap-4 mb-6">
          <div class="min-w-0">
            <span data-t="industries_kicker" class="text-[11px] font-bold uppercase tracking-widest text-zinc-600">{esc(d['industries_kicker'])}</span>
            <h2 data-t="industries_h2" class="mt-1 font-display text-2xl font-extrabold tracking-tight text-zinc-950">{esc(d['industries_h2'])}</h2>
          </div>
          <a href="{esc(slugs['catalogue'])}/" data-t="industries_view_all" class="rounded-full border border-zinc-950 bg-white px-5 py-2.5 text-xs font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition shrink-0">{esc(d['industries_view_all'])}</a>
        </div>
        <div class="grid gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
{chr(10).join(ind_cards)}
        </div>
      </div>
    </section>

    <section id="pricing" class="border-t border-zinc-200 bg-white py-14 sm:py-16">
      <div class="mx-auto max-w-[1400px] px-4 sm:px-5">
        <div class="grid gap-10 lg:grid-cols-12">
          <div class="lg:col-span-5 min-w-0">
            <span data-t="how_kicker" class="text-[11px] font-bold uppercase tracking-widest text-zinc-600">{esc(d['how_kicker'])}</span>
            <h2 data-t="how_h2" class="mt-3 font-display text-3xl font-extrabold tracking-tight text-zinc-950 sm:text-4xl">{esc(d['how_h2'])}</h2>
            <p data-t="how_sub" class="mt-4 text-sm leading-relaxed text-zinc-600">{esc(d['how_sub'])}</p>
          </div>
          <div class="grid gap-5 sm:grid-cols-3 lg:col-span-7 min-w-0">
            <div class="rounded-2xl border border-zinc-200 bg-[#fafafa] p-6"><div data-t="step_01" class="font-mono text-xs font-bold text-emerald-700">{esc(d['step_01'])}</div><h3 data-t="step1_t" class="mt-3 font-display text-base font-bold text-zinc-950">{esc(d['step1_t'])}</h3><p data-t="step1_d" class="mt-2 text-xs leading-relaxed text-zinc-600">{esc(interp(d['step1_d'], vmap))}</p></div>
            <div class="rounded-2xl border border-zinc-200 bg-[#fafafa] p-6"><div data-t="step_02" class="font-mono text-xs font-bold text-emerald-700">{esc(d['step_02'])}</div><h3 data-t="step2_t" class="mt-3 font-display text-base font-bold text-zinc-950">{esc(d['step2_t'])}</h3><p data-t="step2_d" class="mt-2 text-xs leading-relaxed text-zinc-600">{esc(d['step2_d'])}</p></div>
            <div class="rounded-2xl border border-zinc-200 bg-[#fafafa] p-6"><div data-t="step_03" class="font-mono text-xs font-bold text-emerald-700">{esc(d['step_03'])}</div><h3 data-t="step3_t" class="mt-3 font-display text-base font-bold text-zinc-950">{esc(d['step3_t'])}</h3><p data-t="step3_d" class="mt-2 text-xs leading-relaxed text-zinc-600">{esc(d['step3_d'])}</p></div>
          </div>
        </div>

        <div class="mt-12 grid gap-6 lg:grid-cols-2">
          <div class="rounded-3xl border border-zinc-200 bg-[#fafafa] p-7 sm:p-10 flex flex-col justify-between gap-6 min-w-0">
            <div>
              <span data-t="p_zip_badge" class="inline-flex rounded-full border border-zinc-200 bg-white px-3 py-1 text-[11px] font-bold text-zinc-700">{esc(d['p_zip_badge'])}</span>
              <h3 class="mt-4 font-display text-3xl font-extrabold text-zinc-950 ltr-keep"><span data-price-gbp="15">{esc(zip_p)}</span> <span data-t="pkg_zip_sub" class="text-base font-medium text-zinc-600">{esc(d['pkg_zip_sub'])}</span></h3>
              <p data-t="p_zip_desc" class="mt-2 text-sm text-zinc-600">{esc(d['p_zip_desc'])}</p>
              <ul class="mt-5 space-y-2 text-xs text-zinc-700">
                <li>✓ <span data-t="p_zip_l1">{esc(d['p_zip_l1'])}</span></li>
                <li>✓ <span data-t="p_zip_l2">{esc(d['p_zip_l2'])}</span></li>
                <li>✓ <span data-t="p_zip_l3">{esc(d['p_zip_l3'])}</span></li>
                <li>✓ <span data-t="p_zip_l4">{esc(d['p_zip_l4'])}</span></li>
              </ul>
            </div>
            <button type="button" onclick="EntiuCart.addItem('ENTIU-AUTO-001','zip',true)" data-t="price_zip_btn" class="w-full rounded-full border border-zinc-950 bg-white py-3.5 px-4 text-sm font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer">{esc(interp(d['price_zip_btn'], vmap))}</button>
          </div>
          <div class="rounded-3xl bg-zinc-950 p-7 text-white sm:p-10 flex flex-col justify-between gap-6 min-w-0">
            <div>
              <span data-t="p_tk_badge" class="inline-flex rounded-full bg-white/10 px-3 py-1 text-[11px] font-semibold text-emerald-300">{esc(d['p_tk_badge'])}</span>
              <h3 class="mt-4 font-display text-3xl font-extrabold ltr-keep"><span data-price-gbp="60">{esc(tk_p)}</span> <span data-t="pkg_turnkey_sub" class="text-base font-medium text-zinc-400">{esc(d['pkg_turnkey_sub'])}</span></h3>
              <p data-t="p_tk_desc" class="mt-2 text-sm text-zinc-300">{esc(d['p_tk_desc'])}</p>
              <ul class="mt-5 space-y-2 text-xs text-zinc-300">
                <li>✓ <span data-t="p_tk_l1">{esc(d['p_tk_l1'])}</span></li>
                <li>✓ <span data-t="p_tk_l2">{esc(d['p_tk_l2'])}</span></li>
                <li>✓ <span data-t="p_tk_l3">{esc(d['p_tk_l3'])}</span></li>
                <li>✓ <span data-t="p_tk_l4">{esc(d['p_tk_l4'])}</span></li>
              </ul>
            </div>
            <button type="button" onclick="EntiuCart.addItem('ENTIU-AUTO-001','turnkey',true)" data-t="price_tk_btn" class="w-full rounded-full bg-emerald-400 py-3.5 px-4 text-sm font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer">{esc(interp(d['price_tk_btn'], vmap))}</button>
          </div>
        </div>
      </div>
    </section>

    <section class="border-t border-zinc-200 bg-[#f6f6f7] py-14">
      <div class="mx-auto max-w-[1400px] px-4 sm:px-5 space-y-12">
        <div class="grid gap-6 lg:grid-cols-2">
          <div class="rounded-3xl border border-zinc-200 bg-white p-7 sm:p-8 flex flex-col justify-between gap-6 min-w-0">
            <div>
              <span data-t="card_blog_badge" class="inline-flex rounded-full bg-emerald-100 px-3 py-1 text-[10px] font-extrabold uppercase tracking-wider text-emerald-800">{esc(d['card_blog_badge'])}</span>
              <h2 data-t="card_blog_h2" class="mt-3 font-display text-2xl font-extrabold text-zinc-950">{esc(d['card_blog_h2'])}</h2>
              <p data-t="card_blog_sub" class="mt-2 text-xs sm:text-sm text-zinc-600 leading-relaxed">{esc(d['card_blog_sub'])}</p>
            </div>
            <div class="flex flex-wrap items-center gap-3">
              <a href="{esc(slugs['blog'])}/" data-t="card_blog_btn" class="rounded-full bg-zinc-950 px-5 py-2.5 text-xs font-extrabold text-white hover:bg-zinc-800 transition">{esc(d['card_blog_btn'])}</a>
              <a href="{esc(slugs['help'])}/" data-t="nav_help" class="rounded-full border border-zinc-300 bg-white px-5 py-2.5 text-xs font-bold text-zinc-900 hover:border-zinc-950 transition">{esc(d['nav_help'])}</a>
            </div>
          </div>
          <div class="rounded-3xl border border-zinc-950 bg-[#090b10] p-7 sm:p-8 text-white flex flex-col justify-between gap-6 min-w-0">
            <div>
              <span data-t="card_portal_badge" class="inline-flex rounded-full bg-white/10 px-3 py-1 text-[10px] font-extrabold uppercase tracking-wider text-emerald-300">{esc(d['card_portal_badge'])}</span>
              <h2 data-t="card_portal_h2" class="mt-3 font-display text-2xl font-extrabold">{esc(d['card_portal_h2'])}</h2>
              <p data-t="card_portal_sub" class="mt-2 text-xs sm:text-sm text-zinc-300 leading-relaxed">{esc(d['card_portal_sub'])}</p>
            </div>
            <div class="flex flex-wrap items-center gap-3">
              <a href="{esc(slugs['portal'])}/" data-t="card_portal_btn" class="rounded-full bg-emerald-400 px-5 py-2.5 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition">{esc(d['card_portal_btn'])}</a>
              <button type="button" onclick="if(window.EntiuPortal)window.EntiuPortal.open('register')" data-t="card_portal_reg" class="rounded-full border border-white/25 bg-white/5 px-5 py-2.5 text-xs font-bold text-white hover:bg-white/10 transition cursor-pointer">{esc(d['card_portal_reg'])}</button>
            </div>
          </div>
        </div>

        <div class="border-t border-zinc-200 pt-12 grid gap-10 lg:grid-cols-12">
          <div class="lg:col-span-6 min-w-0">
            <span data-t="faq_kicker" class="text-[11px] font-bold uppercase tracking-widest text-zinc-600">{esc(d['faq_kicker'])}</span>
            <h2 data-t="faq_h2" class="mt-2 font-display text-2xl font-extrabold text-zinc-950">{esc(d['faq_h2'])}</h2>
            <div class="mt-5 space-y-3 text-xs text-zinc-700">
              <details open class="rounded-2xl border border-zinc-200 bg-white p-4"><summary data-t="faq_q1" class="cursor-pointer font-bold text-zinc-950">{esc(d['faq_q1'])}</summary><p data-t="faq_a1" class="mt-2 leading-relaxed">{esc(d['faq_a1'])}</p></details>
              <details class="rounded-2xl border border-zinc-200 bg-white p-4"><summary data-t="faq_q2" class="cursor-pointer font-bold text-zinc-950">{esc(d['faq_q2'])}</summary><p data-t="faq_a2" class="mt-2 leading-relaxed">{esc(d['faq_a2'])}</p></details>
              <details class="rounded-2xl border border-zinc-200 bg-white p-4"><summary data-t="faq_q3" class="cursor-pointer font-bold text-zinc-950">{esc(d['faq_q3'])}</summary><p data-t="faq_a3" class="mt-2 leading-relaxed">{esc(d['faq_a3'])}</p></details>
            </div>
          </div>
          <div class="lg:col-span-6 min-w-0">
            <span data-t="hubs_kicker" class="text-[11px] font-bold uppercase tracking-widest text-zinc-600">{esc(d['hubs_kicker'])}</span>
            <h2 data-t="hubs_h2" class="mt-2 font-display text-2xl font-extrabold text-zinc-950">{esc(d['hubs_h2'])}</h2>
            <div class="mt-4 flex flex-wrap gap-2 text-[11px] font-semibold">
{hub_pills}
            </div>
            <div class="mt-6 border-t border-zinc-200 pt-5">
              <div data-t="guides_kicker" class="text-[11px] font-bold uppercase tracking-widest text-zinc-600 mb-2.5">{esc(d['guides_kicker'])}</div>
              <div class="flex flex-col gap-1.5 text-xs font-semibold text-zinc-700">
{guide_links}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="border-t border-zinc-800 bg-[#090b10] py-12 text-white">
      <div class="mx-auto max-w-[1400px] px-4 sm:px-5">
        <div class="grid gap-8 lg:grid-cols-12 lg:items-center rounded-3xl border border-white/10 bg-white/[0.03] p-6 sm:p-10">
          <div class="lg:col-span-7 min-w-0">
            <span id="newsKicker" data-t="news_kicker" class="inline-flex rounded-full bg-emerald-400/15 border border-emerald-400/30 px-3 py-1 text-[10px] font-extrabold uppercase tracking-widest text-emerald-300">{esc(d['news_kicker'])}</span>
            <h2 id="newsH2" data-t="news_h2" class="mt-3 font-display text-2xl sm:text-3xl font-extrabold tracking-tight text-white">{esc(d['news_h2'])}</h2>
            <p id="newsSub" data-t="news_sub" class="mt-2 max-w-xl text-xs sm:text-sm text-zinc-300">{esc(d['news_sub'])}</p>
          </div>
          <div class="lg:col-span-5 min-w-0">
            <form onsubmit="EntiuPortal.submitNewsletter(event)" class="flex flex-col sm:flex-row gap-2.5 min-w-0">
              <input id="newsEmailInput" type="email" required data-t-placeholder="news_ph" placeholder="{esc(d['news_ph'])}" class="min-w-0 flex-1 rounded-full border border-white/15 bg-zinc-950 px-4 py-3 text-xs text-white placeholder-zinc-400 focus:border-emerald-400 focus:outline-none" />
              <button id="newsBtn" type="submit" data-t="news_btn" class="rounded-full bg-emerald-400 px-6 py-3 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer whitespace-nowrap shrink-0">{esc(d['news_btn'])}</button>
            </form>
            <div id="newsStatus" class="mt-2.5 min-h-[18px] text-xs"></div>
          </div>
        </div>
      </div>
    </section>
  </main>

{footer_html}

  <script src="../js/v4-catalog-data.js"></script>
  <script src="../js/lang-engine.js?v=4.2"></script>
  <script src="../js/global-matrix.js?v=4.2"></script>
  <script src="../js/region-engine.js?v=4.2"></script>
  <script src="../js/cart.js?v=9"></script>
  <script src="../js/portal.js?v=3"></script>
  <script src="../js/consent.js?v=4.2"></script>
  <script>
    async function checkHeroDomain(e) {{
      e.preventDefault();
      const out = document.getElementById("heroDomainResult");
      let d = (document.getElementById("heroDomainInput").value || "").trim().toLowerCase().replace(/^https?:\\/\\//, "").replace(/^www\\./, "").replace(/\\/.*$/, "");
      if (!d) return;
      if (!d.includes(".")) d = d + ".com";
      out.textContent = "RDAP · " + d + "...";
      try {{
        const res = await fetch(`https://rdap.org/domain/${{encodeURIComponent(d)}}`);
        if (res.status === 404) {{
          const sp = document.createElement("span");
          sp.className = "text-emerald-400 font-bold ltr-keep";
          sp.textContent = "✓ " + d;
          out.replaceChildren(sp);
        }} else if (res.status === 200) {{
          const sp = document.createElement("span");
          sp.className = "text-rose-400 font-semibold ltr-keep";
          sp.textContent = "✕ " + d;
          out.replaceChildren(sp);
        }} else out.textContent = d + " (RDAP " + res.status + ")";
      }} catch {{
        out.textContent = d + " — hello@entiu.store";
      }}
    }}
  </script>
</body>
</html>"""


def build_catalogue_page(
    loc: Dict[str, Any],
    locales: List[Dict[str, Any]],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
    catalog: List[Dict[str, Any]],
) -> str:
    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    ccy = loc["defaultCcy"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]
    styles = i18n_loc["styles"]

    zip_p = fmt_price(15, ccy)
    tk_p = fmt_price(60, ccy)
    vmap = {"zip": zip_p, "turnkey": tk_p, "count": len(catalog), "currency": ccy}
    title = strings["cat_title"]
    desc = interp(d["mkt_sub"], vmap)
    canonical = f"https://entiu.store/{code}/{slugs['catalogue']}/"
    hl_block = build_hreflang_tags(
        locales,
        "https://entiu.store/marketplace.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['catalogue']}/",
    )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": title,
        "description": desc,
        "inLanguage": bcp47,
        "url": canonical,
        "numberOfItems": len(catalog),
    }

    extra_btns = f"""<button id="favFilterBtn" type="button" onclick="toggleFavOnly()" class="rounded-full border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer shrink-0 whitespace-nowrap">♥ <span data-t="btn_favorites">{esc(d['btn_favorites'])}</span> (<span id="favCount">0</span>)</button>
        <button id="cmpOpenBtn" type="button" onclick="openCompareModal()" class="rounded-full border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-bold text-zinc-900 hover:border-zinc-950 cursor-pointer shrink-0 whitespace-nowrap">⇄ <span data-t="btn_compare">{esc(d['btn_compare'])}</span> (<span id="cmpCount">0</span>)</button>"""

    head_html = build_head_common(
        title=title, desc=desc, bcp47=bcp47, canonical_url=canonical,
        hreflang_block=hl_block, asset_prefix="../../", font_url=loc.get("fontUrl", ""),
        direction=direction, json_ld=json_ld,
    )
    header_html = build_header(d, depth=2, slugs=slugs, active_route="catalogue", extra_buttons=extra_btns)
    footer_html = build_footer(d, depth=2, slugs=slugs)
    styles_json = json.dumps(styles, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="catalogue">
<head>
{head_html}
</head>
<body class="min-h-screen overflow-x-hidden flex flex-col">
{header_html}

  <section class="border-b border-zinc-800 bg-[#090b10] text-white">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-10 flex flex-wrap items-end justify-between gap-6">
      <div class="min-w-0 max-w-full">
        <div data-t="mkt_kicker" class="text-[11px] font-bold uppercase tracking-widest text-emerald-400 break-words">{esc(d['mkt_kicker'])}</div>
        <h1 data-t="mkt_h1" class="mt-2 font-display text-2xl sm:text-4xl font-extrabold tracking-tight break-words">{esc(d['mkt_h1'])}</h1>
        <p data-t="mkt_sub" class="mt-2 max-w-2xl text-xs sm:text-sm text-zinc-300 break-words">{esc(desc)}</p>
      </div>
      <div class="w-full sm:w-80 min-w-0">
        <input id="mpSearch" type="text" data-t-placeholder="mkt_search_ph" placeholder="{esc(d['mkt_search_ph'])}" class="w-full rounded-full border border-white/15 bg-zinc-900 px-4 py-2.5 text-xs text-white placeholder-zinc-400 focus:border-emerald-400 focus:outline-none" />
      </div>
    </div>
  </section>

  <section class="md:sticky md:top-[60px] z-30 border-b border-zinc-200 bg-[#f6f6f7]/95 backdrop-blur-md">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-3 flex flex-wrap items-center justify-between gap-3">
      <div id="indPills" class="flex flex-wrap gap-1.5 min-w-0 max-w-full min-h-[76px]"></div>
      <div class="flex flex-wrap items-center gap-2 text-xs min-w-0 max-w-full">
        <label for="mpSort" data-t="mkt_sort_label" class="font-semibold text-zinc-600">{esc(d['mkt_sort_label'])}</label>
        <select id="mpSort" class="rounded-full border border-zinc-300 bg-white px-3 py-1 text-xs font-bold text-zinc-800 cursor-pointer min-w-0 max-w-full">
          <option value="default" data-t="mkt_sort_default">{esc(d['mkt_sort_default'])}</option>
          <option value="az" data-t="mkt_sort_az">{esc(d['mkt_sort_az'])}</option>
          <option value="industry" data-t="mkt_sort_industry">{esc(d['mkt_sort_industry'])}</option>
        </select>
        <span id="mpCount" class="font-semibold text-zinc-600">60</span>
        <button type="button" onclick="resetAll()" data-t="mkt_reset" class="rounded-full border border-zinc-300 bg-white px-3 py-1 font-bold text-zinc-700 hover:text-zinc-950 cursor-pointer max-w-full">{esc(d['mkt_reset'])}</button>
      </div>
    </div>
  </section>

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-8 flex-1 w-full">
    <div id="mpGrid" class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 min-h-[1400px]"></div>
    <div id="mpEmpty" class="hidden rounded-2xl border border-dashed border-zinc-300 bg-white p-12 text-center text-sm text-zinc-600">
      <div data-t="mkt_empty_title" class="font-bold text-zinc-900">{esc(d['mkt_empty_title'])}</div>
      <p data-t="mkt_empty_sub" class="mt-1 text-xs text-zinc-500">{esc(d['mkt_empty_sub'])}</p>
      <button type="button" onclick="resetAll()" data-t="mkt_reset" class="mt-3 rounded-full bg-zinc-950 px-4 py-1.5 text-xs font-bold text-white cursor-pointer">{esc(d['mkt_reset'])}</button>
    </div>
  </main>

  <div id="cmpModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-black/60 p-4 backdrop-blur-xs">
    <div class="w-full max-w-5xl max-h-[88vh] overflow-y-auto rounded-3xl bg-white p-5 sm:p-6 shadow-2xl">
      <div class="flex items-center justify-between gap-3 border-b border-zinc-200 pb-4">
        <div class="min-w-0"><h2 data-t="compare_title" class="font-display text-xl font-extrabold text-zinc-950">{esc(d['compare_title'])}</h2></div>
        <div class="flex items-center gap-2 shrink-0">
          <button type="button" onclick="clearCompare()" data-t="compare_clear" class="rounded-full border border-zinc-200 px-3 py-1 text-xs font-bold text-zinc-600 hover:text-rose-600 cursor-pointer">{esc(d['compare_clear'])}</button>
          <button type="button" onclick="closeCompareModal()" class="rounded-full border border-zinc-200 px-2.5 py-1 text-xs font-bold text-zinc-600 hover:text-zinc-950 cursor-pointer">✕</button>
        </div>
      </div>
      <div id="cmpBody" class="mt-5 overflow-x-auto"></div>
    </div>
  </div>

{footer_html}

  <script src="../../js/v4-catalog-data.js"></script>
  <script src="../../js/lang-engine.js?v=4.2"></script>
  <script src="../../js/global-matrix.js?v=4.2"></script>
  <script src="../../js/region-engine.js?v=4.2"></script>
  <script src="../../js/template-i18n.js?v=4.2"></script>
  <script src="../../js/cart.js?v=9"></script>
  <script src="../../js/portal.js?v=3"></script>
  <script src="../../js/consent.js?v=4.2"></script>
  <script>
    window.__ENTIU_LOCAL_STYLES__ = {styles_json};
    const DATA = window.ENTIU_V4_CATALOG || [];
    const PROD_PREFIX = "../{esc(slugs['products'])}/";
    const params = new URLSearchParams(window.location.search);
    const state = {{ industry: params.get("industry") || "ALL", q: (params.get("q") || "").toLowerCase(), favOnly: false, sort: "default" }};

    function escHtml(v) {{ return String(v == null ? "" : v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;"); }}
    function tr(key, vars, fb) {{
      if (window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady()) {{
        const v = window.EntiuLang.t(key, vars);
        if (v && v !== "[" + key + "]") return v;
      }}
      return fb;
    }}
    function indLabel(key, fb) {{ return tr("ind_" + key, null, fb); }}
    function styleLabel(s) {{ return (window.__ENTIU_LOCAL_STYLES__ && window.__ENTIU_LOCAL_STYLES__[s]) || s; }}
    function prodHref(id) {{ return PROD_PREFIX + encodeURIComponent(id) + ".html"; }}
    function getList(k){{try{{const v=JSON.parse(localStorage.getItem(k)||"[]");return Array.isArray(v)?v:[];}}catch{{return [];}}}}
    function setList(k,v){{try{{localStorage.setItem(k,JSON.stringify(v));}}catch{{}}}}
    function fmtGbp(g) {{
      if (window.EntiuGlobal && typeof window.EntiuGlobal.formatPrice === "function") return window.EntiuGlobal.formatPrice(g);
      if (window.EntiuGlobalMatrix && typeof window.EntiuGlobalMatrix.convertFromGbp === "function") return window.EntiuGlobalMatrix.convertFromGbp(g).formatted;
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
          const locSty = styleLabel(x.style);
          const hay = `${{x.id}} ${{x.brand}} ${{x.industry}} ${{locInd}} ${{x.style}} ${{locSty}} ${{x.pages.join(" ")}}`.toLowerCase();
          if (!hay.includes(state.q)) return false;
        }}
        return true;
      }});
      if (state.sort === "az") filtered = filtered.slice().sort((a, b) => a.brand.localeCompare(b.brand));
      else if (state.sort === "industry") filtered = filtered.slice().sort((a, b) => indLabel(a.industryKey, a.industry).localeCompare(indLabel(b.industryKey, b.industry)));

      document.getElementById("mpCount").textContent = tr("mkt_showing_count", {{ shown: filtered.length, total: DATA.length }}, `${{filtered.length}} of ${{DATA.length}}`);
      document.getElementById("mpEmpty").classList.toggle("hidden", filtered.length > 0);
      const detLbl = tr("btn_details", null, "Details");
      const liveLbl = tr("btn_live", null, "Live");
      const favTitle = tr("btn_favorites", null, "Saved");
      const cmpTitle = tr("btn_compare", null, "Compare");
      const tplLoc = (window.EntiuGlobal && window.EntiuGlobal.getState && window.EntiuGlobal.getState().templateLocale) || "{esc(code)}";

      document.getElementById("mpGrid").innerHTML = filtered.map(x => `
        <article class="rounded-2xl border border-zinc-200 bg-white overflow-hidden shadow-2xs hover:shadow-xl hover:border-zinc-900 transition flex flex-col min-w-0">
          <a href="${{prodHref(x.id)}}" class="block relative h-52 overflow-hidden bg-zinc-900 border-b border-zinc-100">
            <img src="../../${{x.desktopImg}}" alt="${{escHtml(x.brand)}}" class="h-full w-full object-cover" loading="lazy" />
            <span class="absolute left-3 top-3 rounded-full bg-zinc-950/85 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-300 ltr-keep">${{escHtml(x.id)}} · ${{escHtml(tr("mkt_pages_badge", {{ count: x.pageCount }}, x.pageCount + " PAGES"))}}</span>
          </a>
          <div class="p-4 flex-1 flex flex-col justify-between gap-3">
            <div>
              <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600">${{escHtml(indLabel(x.industryKey, x.industry))}}</div>
              <a href="${{prodHref(x.id)}}" class="mt-0.5 block font-display text-base font-extrabold text-zinc-950 hover:underline">${{escHtml(x.brand)}}</a>
              <p class="mt-1 text-xs text-zinc-600"><span>${{escHtml(styleLabel(x.style))}}</span> · ${{escHtml(tr("mkt_photos_meta", {{ count: x.uniqueImages }}, x.uniqueImages + " photos"))}}</p>
            </div>
            <div class="space-y-2.5 pt-3 border-t border-zinc-100">
              <div class="grid grid-cols-2 gap-1.5">
                <button type="button" onclick="EntiuCart.addItem('${{x.id}}','zip',false)" class="rounded-full border border-zinc-900 bg-white px-2.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer">${{tr("btn_add_zip", {{ price: fmtGbp(x.zipPriceGbp) }}, "+ ZIP " + fmtGbp(x.zipPriceGbp))}}</button>
                <button type="button" onclick="EntiuCart.addItem('${{x.id}}','turnkey',false)" class="rounded-full bg-emerald-400 px-2.5 py-1.5 text-[11px] font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer">${{tr("btn_add_turnkey", {{ price: fmtGbp(x.turnkeyPriceGbp) }}, "+ Turnkey " + fmtGbp(x.turnkeyPriceGbp))}}</button>
              </div>
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex flex-wrap gap-1.5">
                  <a href="${{prodHref(x.id)}}" class="rounded-full bg-zinc-950 px-3.5 py-1.5 text-[11px] font-bold text-white hover:bg-zinc-800">${{detLbl}}</a>
                  <a href="../../${{x.demoUrl}}?tpl_lang=${{encodeURIComponent(tplLoc)}}" target="_blank" class="rounded-full border border-zinc-200 px-3 py-1.5 text-[11px] font-bold text-zinc-800 hover:border-zinc-950">${{liveLbl}} ↗</a>
                </div>
                <div class="flex gap-1 shrink-0">
                  <button type="button" data-action="fav" onclick="toggleFav('${{x.id}}')" title="${{favTitle}}" class="rounded-full border px-2.5 py-1 text-xs cursor-pointer ${{favs.includes(x.id)?'border-rose-500 text-rose-600 bg-rose-50':'border-zinc-200 text-zinc-500 hover:text-zinc-950'}}">${{favs.includes(x.id)?'♥':'♡'}}</button>
                  <button type="button" data-action="compare" onclick="toggleCompare('${{x.id}}')" title="${{cmpTitle}}" class="rounded-full border px-2.5 py-1 text-[11px] font-bold cursor-pointer ${{cmp.includes(x.id)?'border-emerald-600 bg-emerald-50 text-emerald-800':'border-zinc-200 text-zinc-600 hover:text-zinc-950'}}">⇄</button>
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
        body.innerHTML = `<div class="p-8 text-center text-xs text-zinc-600">${{tr("compare_empty", null, "Select up to 4 templates.")}}</div>`;
      }} else {{
        body.innerHTML = `<table class="w-full text-left text-xs border-collapse"><thead><tr class="border-b border-zinc-200"><th class="p-3 text-zinc-600 uppercase text-[10px]">${{tr("cmp_col1", null, "Feature")}}</th>${{items.map(x => `<th class="p-3"><img src="../../${{x.desktopImg}}" alt="${{x.brand}}" class="h-24 w-40 object-cover rounded-lg border border-zinc-200 mb-2" /><div class="font-display font-extrabold text-zinc-950">${{x.brand}}</div><div class="font-mono text-[10px] text-emerald-700 ltr-keep">${{x.id}}</div></th>`).join("")}}</tr></thead><tbody class="divide-y divide-zinc-100"><tr><td class="p-3 font-bold text-zinc-700">${{tr("mkt_sort_industry", null, "Industry")}}</td>${{items.map(x => `<td class="p-3">${{indLabel(x.industryKey, x.industry)}}</td>`).join("")}}</tr><tr><td class="p-3 font-bold text-zinc-700">${{tr("mkt_pages_badge", {{ count: 6 }}, "6 PAGES")}}</td>${{items.map(x => `<td class="p-3 font-mono text-[10px] text-zinc-600 ltr-keep">${{x.pages.join(", ")}}</td>`).join("")}}</tr><tr><td class="p-3 font-bold text-zinc-700">${{tr("nav_pricing", null, "Pricing")}}</td>${{items.map(x => `<td class="p-3 font-bold ltr-keep">${{fmtGbp(x.zipPriceGbp)}} ZIP / ${{fmtGbp(x.turnkeyPriceGbp)}}</td>`).join("")}}</tr><tr><td class="p-3 font-bold text-zinc-700">${{tr("btn_details", null, "Details")}}</td>${{items.map(x => `<td class="p-3"><a href="${{prodHref(x.id)}}" class="inline-block rounded-full bg-zinc-950 px-3 py-1 text-[11px] font-bold text-white">${{tr("btn_details", null, "Details")}}</a></td>`).join("")}}</tr></tbody></table>`;
      }}
      const m = document.getElementById("cmpModal"); m.classList.remove("hidden"); m.classList.add("flex");
    }}
    function closeCompareModal() {{ const m = document.getElementById("cmpModal"); m.classList.add("hidden"); m.classList.remove("flex"); }}
    document.getElementById("cmpModal")?.addEventListener("click", (e) => {{
      if (e.target && e.target.id === "cmpModal") closeCompareModal();
    }});
    document.addEventListener("keydown", (e) => {{
      if (e.key === "Escape") {{
        const m = document.getElementById("cmpModal");
        if (m && !m.classList.contains("hidden")) closeCompareModal();
      }}
    }});
    document.getElementById("mpSearch").addEventListener("input", e => {{ state.q = e.target.value.trim().toLowerCase(); renderGrid(); }});
    document.getElementById("mpSort").addEventListener("change", e => {{ state.sort = e.target.value; renderGrid(); }});
    if (state.q) document.getElementById("mpSearch").value = params.get("q");
    function refreshMarketplace() {{
      renderPills(); renderGrid();
      const m = document.getElementById("cmpModal");
      if (m && !m.classList.contains("hidden")) openCompareModal();
    }}
    window.addEventListener("entiu:prefs", refreshMarketplace);
    window.addEventListener("entiu:lang", refreshMarketplace);
    window.addEventListener("entiu:template-locale", refreshMarketplace);
    renderPills();
    renderGrid();
  </script>
</body>
</html>"""


def build_product_page(
    loc: Dict[str, Any],
    locales: List[Dict[str, Any]],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
    it: Dict[str, Any],
    related: List[Dict[str, Any]],
) -> str:
    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    ccy = loc["defaultCcy"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]
    styles = i18n_loc["styles"]

    tid = it["id"]
    loc_ind = d.get("ind_" + it["industryKey"], it["industry"])
    loc_style = styles.get(it["style"], it["style"])
    zip_p = fmt_price(15, ccy)
    tk_p = fmt_price(60, ccy)

    vmap = {
        "brand": it["brand"], "id": tid, "industry": loc_ind,
        "count": it["pageCount"], "style": loc_style, "images": it["uniqueImages"],
    }
    title = interp(strings["prod_title_tpl"], vmap)
    desc = interp(strings["prod_desc_tpl"], vmap)
    canonical = f"https://entiu.store/{code}/{slugs['products']}/{tid}.html"
    hl_block = build_hreflang_tags(
        locales,
        f"https://entiu.store/products/{tid}.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['products']}/{tid}.html",
    )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": interp(strings["prod_ld_name_tpl"], vmap),
        "sku": tid,
        "category": loc_ind,
        "inLanguage": bcp47,
        "description": interp(strings["prod_ld_desc_tpl"], vmap),
        "image": f"https://entiu.store/{it['desktopImg']}",
        "brand": {"@type": "Brand", "name": "ENTIU"},
        "offers": [
            {"@type": "Offer", "name": strings["prod_ld_offer_zip"], "price": "15.00", "priceCurrency": "GBP", "availability": "https://schema.org/InStock"},
            {"@type": "Offer", "name": strings["prod_ld_offer_tk"], "price": "60.00", "priceCurrency": "GBP", "availability": "https://schema.org/InStock"},
        ],
    }

    head_html = build_head_common(
        title=title, desc=desc, bcp47=bcp47, canonical_url=canonical,
        hreflang_block=hl_block, asset_prefix="../../", font_url=loc.get("fontUrl", ""),
        direction=direction, json_ld=json_ld,
    )
    header_html = build_header(d, depth=2, slugs=slugs, active_route="product")
    footer_html = build_footer(d, depth=2, slugs=slugs)

    pages_html = "".join(
        f'<a href="../../templates/v4/{esc(tid)}/{esc(p)}" data-tpl-link="../../templates/v4/{esc(tid)}/{esc(p)}" target="_blank" class="flex items-center justify-between rounded-xl border border-zinc-200 bg-white px-4 py-2.5 text-xs font-semibold text-zinc-800 hover:border-zinc-950 transition min-w-0"><span class="truncate ltr-keep">{esc(p)}</span><span data-t="btn_live" class="text-emerald-700 shrink-0 ml-2">{esc(d["btn_live"])}</span></a>'
        for p in it["pages"]
    )
    rel_html = "".join(f"""
        <a href="{esc(r['id'])}.html" class="group rounded-2xl border border-zinc-200 bg-white overflow-hidden hover:border-zinc-950 hover:shadow-lg transition block min-w-0">
          <img src="../../{esc(r['desktopImg'])}" alt="{esc(r['brand'])}" class="h-44 w-full object-cover border-b border-zinc-100" loading="lazy" />
          <div class="p-4">
            <div class="font-mono text-[10px] font-bold text-emerald-700 ltr-keep">{esc(r['id'])} · {r['pageCount']}P</div>
            <div class="mt-1 font-display text-sm font-extrabold text-zinc-950">{esc(r['brand'])}</div>
            <div class="text-[11px] text-zinc-500">{esc(styles.get(r['style'], r['style']))}</div>
          </div>
        </a>""" for r in related)

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="product">
<head>
{head_html}
</head>
<body class="min-h-screen overflow-x-hidden flex flex-col">
{header_html}

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-8 sm:py-10 flex-1 w-full">
    <nav aria-label="Breadcrumb" class="mb-6 text-xs text-zinc-600 flex flex-wrap items-center gap-2">
      <a href="../" data-t="nav_home" class="hover:text-zinc-950">{esc(d['nav_home'])}</a><span>/</span>
      <a href="../{esc(slugs['catalogue'])}/" data-t="nav_marketplace" class="hover:text-zinc-950">{esc(d['nav_marketplace'])}</a><span>/</span>
      <a href="../{esc(slugs['catalogue'])}/?industry={esc(it['industryKey'])}" data-t="ind_{esc(it['industryKey'])}" class="hover:text-zinc-950">{esc(loc_ind)}</a><span>/</span>
      <span class="font-semibold text-zinc-900 ltr-keep">{esc(tid)}</span>
    </nav>

    <div class="grid gap-8 lg:gap-10 lg:grid-cols-12 items-start">
      <div class="lg:col-span-8 space-y-6 min-w-0">
        <div class="rounded-2xl border border-zinc-200 bg-white overflow-hidden shadow-sm">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 px-4 py-2.5 bg-zinc-50 text-xs">
            <span class="font-mono font-bold text-zinc-700 min-w-0 truncate"><span class="ltr-keep">{esc(tid)}</span> · <span>{esc(loc_style)}</span></span>
            <div class="flex flex-wrap gap-1.5 shrink-0">
              <button type="button" onclick="showView('desktop')" id="btnDesk" data-t="view_desktop" class="rounded-full bg-zinc-950 text-white px-3 py-1 text-[11px] font-bold cursor-pointer">{esc(d['view_desktop'])}</button>
              <button type="button" onclick="showView('tablet')" id="btnTab" data-t="view_tablet" class="rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer">{esc(d['view_tablet'])}</button>
              <button type="button" onclick="showView('mobile')" id="btnMob" data-t="view_mobile" class="rounded-full border border-zinc-200 bg-white text-zinc-700 px-3 py-1 text-[11px] font-bold cursor-pointer">{esc(d['view_mobile'])}</button>
            </div>
          </div>
          <div id="viewDesk" dir="ltr" class="bg-white relative overflow-hidden" style="height:640px;">
            <iframe id="liveDeskFrame" title="{esc(it['brand'])}" src="../../{esc(it['demoUrl'])}?tpl_lang={esc(code)}" style="position:absolute;top:0;left:0;width:1440px;height:1100px;border:0;transform-origin:top left;display:block;background:#fff;"></iframe>
          </div>
          <div id="viewTab" class="hidden bg-zinc-100 py-6 px-4 flex justify-center">
            <iframe id="liveTabFrame" title="{esc(it['brand'])}" data-src="../../{esc(it['demoUrl'])}" class="w-[768px] max-w-full h-[580px] rounded-2xl border border-zinc-300 bg-white shadow-lg"></iframe>
          </div>
          <div id="viewMob" class="hidden bg-zinc-100 py-8 px-4 flex justify-center">
            <iframe id="liveMobFrame" title="{esc(it['brand'])}" data-src="../../{esc(it['demoUrl'])}" class="w-[375px] max-w-full h-[640px] rounded-2xl border border-zinc-300 bg-white shadow-xl"></iframe>
          </div>
        </div>

        <section class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6">
          <h2 data-t="prod_subpages_h2" data-t-vars='{{"count":{it["pageCount"]}}}' class="font-display text-lg font-extrabold text-zinc-950">{esc(interp(d['prod_subpages_h2'], {'count': it['pageCount']}))}</h2>
          <p data-t="prod_delivery_note" class="mt-1 text-xs text-zinc-600">{esc(d['prod_delivery_note'])}</p>
          <div class="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">{pages_html}</div>
        </section>

        <section class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6 grid gap-6 sm:grid-cols-2 text-xs text-zinc-600">
          <div class="min-w-0">
            <h3 data-t="prod_specs_h2" class="font-display text-sm font-extrabold text-zinc-950 mb-2">{esc(d['prod_specs_h2'])}</h3>
            <ul class="space-y-1.5">
              <li>✓ <span data-t="p_zip_l1">{esc(d['p_zip_l1'])}</span></li>
              <li>✓ <span data-t="p_zip_l2">{esc(d['p_zip_l2'])}</span></li>
              <li>✓ <span data-t="p_zip_l3">{esc(d['p_zip_l3'])}</span></li>
              <li>✓ <span data-t="p_zip_l4">{esc(d['p_zip_l4'])}</span></li>
            </ul>
          </div>
          <div class="min-w-0">
            <h3 data-t="pkg_turnkey_name" class="font-display text-sm font-extrabold text-zinc-950 mb-2">{esc(d['pkg_turnkey_name'])}</h3>
            <p data-t="prod_hosting_note" class="leading-relaxed">{esc(d['prod_hosting_note'])}</p>
          </div>
        </section>
      </div>

      <aside class="lg:col-span-4 space-y-5 lg:sticky lg:top-20 min-w-0">
        <div class="rounded-2xl border border-zinc-200 bg-white p-5 sm:p-6 shadow-sm">
          <span class="inline-flex rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-800 ltr-keep">{esc(tid)} · ENTIU 4.2</span>
          <h1 class="mt-3 font-display text-2xl font-extrabold text-zinc-950">{esc(it['brand'])}</h1>
          <p class="mt-1 text-xs text-zinc-600"><span data-t="ind_{esc(it['industryKey'])}">{esc(loc_ind)}</span> · <span>{esc(loc_style)}</span></p>

          <div class="mt-4 rounded-xl border border-zinc-200 bg-zinc-50 p-3">
            <label for="tplLangSelect" data-t="prod_lang_label" class="block text-[11px] font-bold text-zinc-800">{esc(d['prod_lang_label'])}</label>
            <select id="tplLangSelect" class="mt-1.5 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs font-semibold text-zinc-900"></select>
            <p data-t="prod_lang_note" class="mt-1.5 text-[11px] text-zinc-600 leading-snug">{esc(d['prod_lang_note'])}</p>
          </div>

          <div class="mt-4 space-y-3 border-t border-zinc-200 pt-4">
            <div class="rounded-xl border border-zinc-200 p-4">
              <div class="flex items-center justify-between gap-2"><span data-t="pkg_zip_name" class="text-xs font-bold text-zinc-900">{esc(d['pkg_zip_name'])}</span><strong class="font-display text-lg text-zinc-950 ltr-keep"><span data-price-gbp="15">{esc(zip_p)}</span></strong></div>
              <p data-t="p_zip_desc" class="mt-1 text-[11px] text-zinc-600">{esc(d['p_zip_desc'])}</p>
            </div>
            <div class="rounded-xl border-2 border-zinc-950 bg-zinc-950 text-white p-4">
              <div class="flex items-center justify-between gap-2"><span data-t="pkg_turnkey_name" class="text-xs font-bold">{esc(d['pkg_turnkey_name'])}</span><strong class="font-display text-lg text-emerald-300 ltr-keep"><span data-price-gbp="60">{esc(tk_p)}</span></strong></div>
              <p data-t="p_tk_desc" class="mt-1 text-[11px] text-zinc-300">{esc(d['p_tk_desc'])}</p>
            </div>
          </div>

          <div class="mt-5 space-y-2.5">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button type="button" onclick="addProductToCart('zip')" class="rounded-full border border-zinc-950 bg-white py-2.5 px-3 text-xs font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer"><span data-t="btn_add_zip" data-t-price-gbp="15">{esc(interp(d['btn_add_zip'], {'price': zip_p}))}</span></button>
              <button type="button" onclick="addProductToCart('turnkey')" class="rounded-full bg-emerald-400 py-2.5 px-3 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition cursor-pointer"><span data-t="btn_add_turnkey" data-t-price-gbp="60">{esc(interp(d['btn_add_turnkey'], {'price': tk_p}))}</span></button>
            </div>
            <a id="openDemoBtn" href="../../{esc(it['demoUrl'])}?tpl_lang={esc(code)}" data-tpl-link="../../{esc(it['demoUrl'])}" target="_blank" data-t="btn_open_demo" class="block w-full rounded-full bg-zinc-950 py-3 text-center text-xs font-extrabold text-white hover:bg-zinc-800 transition">{esc(d['btn_open_demo'])}</a>
            <div class="grid grid-cols-2 gap-2">
              <button type="button" onclick="toggleFav('{esc(tid)}')" id="favBtn" class="rounded-full border border-zinc-300 bg-white py-2.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer">♡ <span data-t="btn_favorites">{esc(d['btn_favorites'])}</span></button>
              <button type="button" onclick="addToCompare('{esc(tid)}')" id="cmpBtn" class="rounded-full border border-zinc-300 bg-white py-2.5 text-xs font-bold text-zinc-800 hover:border-zinc-950 cursor-pointer">⇄ <span data-t="btn_compare">{esc(d['btn_compare'])}</span></button>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <section class="mt-16 border-t border-zinc-200 pt-10">
      <h2 data-t="prod_related_h2" class="font-display text-xl font-extrabold text-zinc-950 mb-6">{esc(d['prod_related_h2'])}</h2>
      <div class="grid gap-6 sm:grid-cols-2">{rel_html}</div>
    </section>
  </main>

{footer_html}

  <script src="../../js/v4-catalog-data.js"></script>
  <script src="../../js/lang-engine.js?v=4.2"></script>
  <script src="../../js/global-matrix.js?v=4.2"></script>
  <script src="../../js/region-engine.js?v=4.2"></script>
  <script src="../../js/template-i18n.js?v=4.2"></script>
  <script src="../../js/cart.js?v=9"></script>
  <script src="../../js/portal.js?v=3"></script>
  <script src="../../js/consent.js?v=4.2"></script>
  <script>
    let currentTplLang = '{esc(code)}';
    function getEffectiveTplLang() {{
      const sel = document.getElementById('tplLangSelect');
      if (sel && sel.value) return sel.value;
      if (window.EntiuGlobal && window.EntiuGlobal.getState) {{
        const gs = window.EntiuGlobal.getState();
        if (gs && gs.templateLocale) return gs.templateLocale;
      }}
      if (window.EntiuGlobalMatrix && window.EntiuGlobalMatrix.getPrefs) {{
        const p = window.EntiuGlobalMatrix.getPrefs();
        if (p && p.templateLocale) return p.templateLocale;
      }}
      return '{esc(code)}';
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
      const baseSrc = frame.getAttribute('data-src') || frame.getAttribute('src') || '../../{esc(it['demoUrl'])}';
      const cleanBase = baseSrc.split('?')[0];
      const nextSrc = cleanBase + '?tpl_lang=' + encodeURIComponent(lang);
      if (!frame.getAttribute('src')) {{ frame.setAttribute('src', nextSrc); return; }}
      try {{ if (frame.contentWindow) frame.contentWindow.postMessage({{ type: 'entiu:tpl_lang', lang }}, '*'); }} catch (_) {{}}
      if (frame.getAttribute('src') !== nextSrc && !frame.dataset.loadedOnce) frame.setAttribute('src', nextSrc);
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
        if (f && !f.getAttribute('src')) f.setAttribute('src', (f.getAttribute('data-src') || '../../{esc(it['demoUrl'])}') + '?tpl_lang=' + encodeURIComponent(currentTplLang));
        else pushLangToFrame(f, currentTplLang);
      }}
      if (v === 'mobile') {{
        const f = document.getElementById('liveMobFrame');
        if (f && !f.getAttribute('src')) f.setAttribute('src', (f.getAttribute('data-src') || '../../{esc(it['demoUrl'])}') + '?tpl_lang=' + encodeURIComponent(currentTplLang));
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
      const initial = urlTpl || ((gs && gs.explicitTemplateLocale && gs.templateLocale) ? gs.templateLocale : (prefs.templateLocale || '{esc(code)}'));
      sel.innerHTML = window.EntiuGlobalMatrix.LOCALES.map(l => `<option value="${{l.code}}" ${{l.code===initial?'selected':''}}>${{l.name}}</option>`).join('');
      sel.addEventListener('change', () => {{
        userPickedTplLang = true;
        if (window.EntiuGlobal && window.EntiuGlobal.setTemplateLocale) window.EntiuGlobal.setTemplateLocale(sel.value);
        else window.EntiuGlobalMatrix.setPrefs({{ templateLocale: sel.value }});
        syncPreviewLang(sel.value);
      }});
      const desk = document.getElementById('liveDeskFrame');
      if (desk) desk.addEventListener('load', () => {{ desk.dataset.loadedOnce = '1'; pushLangToFrame(desk, currentTplLang); }});
      syncPreviewLang(initial);
    }}
    function addProductToCart(plan) {{
      const sel = document.getElementById('tplLangSelect');
      const tplLoc = sel ? sel.value : '{esc(code)}';
      window.EntiuCart.addItem('{esc(tid)}', plan, true, {{ templateLocale: tplLoc }});
    }}
    function getList(k){{try{{const v=JSON.parse(localStorage.getItem(k)||'[]');return Array.isArray(v)?v:[];}}catch{{return [];}}}}
    function setList(k,v){{try{{localStorage.setItem(k,JSON.stringify(v));}}catch{{}}}}
    function syncBtns(){{
      const favs = getList('entiu_v4_favs');
      const cmp = getList('entiu_v4_compare');
      const favLbl = window.EntiuLang && window.EntiuLang.isReady() ? window.EntiuLang.t('btn_favorites') : '{esc(d["btn_favorites"])}';
      const cmpLbl = window.EntiuLang && window.EntiuLang.isReady() ? window.EntiuLang.t('btn_compare') : '{esc(d["btn_compare"])}';
      document.getElementById('favBtn').textContent = (favs.includes('{esc(tid)}') ? '♥ ' : '♡ ') + favLbl;
      document.getElementById('cmpBtn').textContent = (cmp.includes('{esc(tid)}') ? '✓ ' + cmpLbl + ' ('+cmp.length+')' : '⇄ ' + cmpLbl);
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


def pre_render_data_t(html_chunk: str, d: Dict[str, str]) -> str:
    def repl_text(m: re.Match) -> str:
        open_tag, key, inner, close_tag = m.group(1), m.group(3), m.group(4), m.group(5)
        if "<" in inner or key not in d:
            return m.group(0)
        return f"{open_tag}{esc(d[key])}{close_tag}"

    html_chunk = re.sub(
        r'(<([a-zA-Z0-9]+)\b[^>]*\bdata-t="([a-zA-Z0-9_]+)"[^>]*>)([^<]*)(</\2>)',
        repl_text,
        html_chunk,
    )

    def repl_ph(m: re.Match) -> str:
        full = m.group(0)
        km = re.search(r'(?<![-\w])data-t-placeholder="([a-zA-Z0-9_]+)"', full)
        if not km or km.group(1) not in d:
            return full
        val = esc(d[km.group(1)])
        return re.sub(r'(?<![-\w])placeholder="[^"]*"', f'placeholder="{val}"', full)

    html_chunk = re.sub(r'<input\b[^>]*data-t-placeholder="[^"]+"[^>]*>', repl_ph, html_chunk)
    html_chunk = re.sub(r'<textarea\b[^>]*data-t-placeholder="[^"]+"[^>]*>', repl_ph, html_chunk)

    def repl_aria(m: re.Match) -> str:
        full = m.group(0)
        km = re.search(r'(?<![-\w])data-t-aria="([a-zA-Z0-9_]+)"', full)
        if not km or km.group(1) not in d:
            return full
        val = esc(d[km.group(1)])
        return re.sub(r'(?<![-\w])aria-label="[^"]*"', f'aria-label="{val}"', full)

    html_chunk = re.sub(r'<[^>]*data-t-aria="[^"]+"[^>]*>', repl_aria, html_chunk)
    return html_chunk


def build_portal_page(
    loc: Dict[str, Any],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
) -> str:
    # Read root portal.html body/script and adapt cleanly with localized header/footer/depth-2 paths
    with open(os.path.join(ROOT, "portal.html"), "r", encoding="utf-8") as f:
        root_portal = f.read()

    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]

    # Extract <main>...</main> and inline <script> from root portal.html
    main_m = re.search(r"(<main\b.*?</main>)", root_portal, re.S)
    script_m = re.search(r"<script src=\"js/consent\.js\?v=4\.2\"></script>\s*(<script>.*?</script>)", root_portal, re.S)
    if not main_m or not script_m:
        raise RuntimeError("Could not parse root portal.html structure")

    main_html = main_m.group(1)
    # Replace internal links inside <main> so nothing points to root marketplace.html
    main_html = main_html.replace('href="marketplace.html"', f'href="../{slugs["catalogue"]}/"')
    main_html = main_html.replace(' data-preserve-lang="1"', "")
    main_html = pre_render_data_t(main_html, d)

    inline_js = script_m.group(1)

    head_html = build_head_common(
        title=strings["portal_title"],
        desc=d["auth_login_required"],
        bcp47=bcp47,
        canonical_url=None,
        og_url_override=f"https://entiu.store/{code}/{slugs['portal']}/",
        hreflang_block="",
        asset_prefix="../../",
        font_url=loc.get("fontUrl", ""),
        direction=direction,
        robots="noindex, nofollow",
        json_ld=None,
    )
    extra_btns = f'<button id="headerSignOutBtn" type="button" onclick="handleLogout()" data-t="auth_sign_out" class="hidden rounded-full border border-zinc-900 px-3.5 py-1.5 font-bold text-zinc-950 hover:bg-zinc-950 hover:text-white cursor-pointer whitespace-nowrap">{esc(d["auth_sign_out"])}</button>'
    header_html = build_header(d, depth=2, slugs=slugs, active_route="portal", extra_buttons=extra_btns)
    footer_html = build_footer(d, depth=2, slugs=slugs)

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="portal">
<head>
{head_html}
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col overflow-x-hidden">
{header_html}

{main_html}

{footer_html}

  <script src="../../js/lang-engine.js?v=4.2"></script>
  <script src="../../js/global-matrix.js?v=4.2"></script>
  <script src="../../js/region-engine.js?v=4.2"></script>
  <script src="../../js/cart.js?v=9"></script>
  <script src="../../js/consent.js?v=4.2"></script>
  {inline_js}
</body>
</html>"""


def build_about_page(
    loc: Dict[str, Any],
    locales: List[Dict[str, Any]],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
) -> str:
    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    ccy = loc["defaultCcy"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]
    zip_p = fmt_price(15, ccy)
    tk_p = fmt_price(60, ccy)
    vmap = {"zip": zip_p, "turnkey": tk_p, "count": 60, "currency": ccy}
    canonical = f"https://entiu.store/{code}/{slugs['about']}/"
    hl_block = build_hreflang_tags(
        locales,
        "https://entiu.store/about.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['about']}/",
    )
    json_ld = {
        "@context": "https://schema.org",
        "@type": "AboutPage",
        "name": strings["about_title"],
        "description": strings["about_desc"],
        "inLanguage": bcp47,
        "url": canonical,
    }
    head_html = build_head_common(
        title=strings["about_title"], desc=strings["about_desc"], bcp47=bcp47,
        canonical_url=canonical, hreflang_block=hl_block, asset_prefix="../../",
        font_url=loc.get("fontUrl", ""), direction=direction, json_ld=json_ld,
    )
    header_html = build_header(d, depth=2, slugs=slugs, active_route="about")
    footer_html = build_footer(d, depth=2, slugs=slugs)

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="about">
<head>
{head_html}
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col overflow-x-hidden">
{header_html}
  <main class="mx-auto max-w-5xl px-4 sm:px-6 py-12 sm:py-14 flex-1 space-y-10 w-full">
    <div>
      <div data-t="nav_about" class="text-xs font-bold uppercase tracking-widest text-emerald-700">{esc(d['nav_about'])}</div>
      <h1 data-t="hero_h1_top" class="mt-2 text-3xl sm:text-4xl font-extrabold tracking-tight text-zinc-950">{esc(d['hero_h1_top'])}</h1>
      <p data-t="hero_sub" class="mt-4 max-w-2xl text-sm text-zinc-600 leading-relaxed">{esc(interp(d['hero_sub'], vmap))}</p>
    </div>
    <div class="grid gap-4 sm:grid-cols-2">
      <div class="rounded-2xl border border-zinc-200 bg-white p-6 flex items-center justify-between gap-4">
        <div>
          <div data-t="pkg_zip_name" class="text-xs font-bold uppercase tracking-wider text-zinc-600">{esc(d['pkg_zip_name'])}</div>
          <div class="mt-1 text-2xl font-extrabold text-zinc-950 ltr-keep"><span data-price-gbp="15">{esc(zip_p)}</span> <span data-t="pkg_zip_sub" class="text-xs font-medium text-zinc-600">{esc(d['pkg_zip_sub'])}</span></div>
        </div>
        <a href="../{esc(slugs['catalogue'])}/" data-t="cta_explore_marketplace" class="rounded-full border border-zinc-950 px-4 py-2 text-xs font-bold text-zinc-950 hover:bg-zinc-950 hover:text-white transition shrink-0">{esc(d['cta_explore_marketplace'])}</a>
      </div>
      <div class="rounded-2xl border border-zinc-950 bg-zinc-950 text-white p-6 flex items-center justify-between gap-4">
        <div>
          <div data-t="pkg_turnkey_name" class="text-xs font-bold uppercase tracking-wider text-emerald-400">{esc(d['pkg_turnkey_name'])}</div>
          <div class="mt-1 text-2xl font-extrabold ltr-keep"><span data-price-gbp="60">{esc(tk_p)}</span> <span data-t="pkg_turnkey_sub" class="text-xs font-medium text-zinc-400">{esc(d['pkg_turnkey_sub'])}</span></div>
        </div>
        <a href="../{esc(slugs['catalogue'])}/" data-t="cta_explore_marketplace" class="rounded-full bg-emerald-400 px-4 py-2 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300 transition shrink-0">{esc(d['cta_explore_marketplace'])}</a>
      </div>
    </div>
    <div class="grid gap-6 md:grid-cols-3">
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 data-t="p_zip_l1" class="font-bold text-zinc-950">{esc(d['p_zip_l1'])}</h2><p data-t="prod_delivery_note" class="mt-2 text-xs text-zinc-600 leading-relaxed">{esc(d['prod_delivery_note'])}</p></div>
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 data-t="p_zip_l2" class="font-bold text-zinc-950">{esc(d['p_zip_l2'])}</h2><p data-t="p_zip_desc" class="mt-2 text-xs text-zinc-600 leading-relaxed">{esc(d['p_zip_desc'])}</p></div>
      <div class="rounded-2xl border border-zinc-200 bg-white p-6"><h2 data-t="trust_global" class="font-bold text-zinc-950">{esc(d['trust_global'])}</h2><p class="mt-2 text-xs text-zinc-600 leading-relaxed">{esc(strings['about_card3_desc'])}</p></div>
    </div>
  </main>
{footer_html}
  <script src="../../js/lang-engine.js?v=4.2"></script>
  <script src="../../js/global-matrix.js?v=4.2"></script>
  <script src="../../js/region-engine.js?v=4.2"></script>
  <script src="../../js/cart.js?v=9"></script>
  <script src="../../js/portal.js?v=3"></script>
  <script src="../../js/consent.js?v=4.2"></script>
</body>
</html>"""


def build_help_page(
    loc: Dict[str, Any],
    locales: List[Dict[str, Any]],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
) -> str:
    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    ccy = loc["defaultCcy"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]
    zip_p = fmt_price(15, ccy)
    tk_p = fmt_price(60, ccy)
    canonical = f"https://entiu.store/{code}/{slugs['help']}/"
    hl_block = build_hreflang_tags(
        locales,
        "https://entiu.store/help.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['help']}/",
    )
    articles_data = [
        [d["pkg_zip_name"], d["faq_q1"], d["faq_a1"]],
        [d["pkg_turnkey_name"], d["faq_q2"], d["faq_a2"]],
        [strings["help_topic_stripe"], d["step1_t"], interp(d["step1_d"], {"zip": zip_p, "turnkey": tk_p})],
        [strings["help_topic_domain"], d["step3_t"], d["step3_d"]],
        [d["legal_license"], d["prod_specs_h2"], d["p_zip_desc"]],
        [d["legal_refunds"], d["faq_q3"], d["faq_a3"]],
    ]
    json_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "inLanguage": bcp47,
        "url": canonical,
        "mainEntity": [
            {"@type": "Question", "name": a[1], "acceptedAnswer": {"@type": "Answer", "text": a[2]}}
            for a in articles_data
        ],
    }
    head_html = build_head_common(
        title=strings["help_title"], desc=strings["help_desc"], bcp47=bcp47,
        canonical_url=canonical, hreflang_block=hl_block, asset_prefix="../../",
        font_url=loc.get("fontUrl", ""), direction=direction, json_ld=json_ld,
    )
    header_html = build_header(d, depth=2, slugs=slugs, active_route="help")
    footer_html = build_footer(d, depth=2, slugs=slugs)
    articles_json = json.dumps(articles_data, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="help">
<head>
{head_html}
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col overflow-x-hidden">
{header_html}
  <main class="mx-auto max-w-5xl px-4 sm:px-6 py-12 flex-1 w-full">
    <div data-t="nav_help" class="text-xs font-bold uppercase tracking-widest text-emerald-700">{esc(d['nav_help'])}</div>
    <h1 data-t="faq_h2" class="mt-2 text-3xl font-extrabold text-zinc-950">{esc(d['faq_h2'])}</h1>
    <div class="mt-4 flex flex-wrap items-center gap-3 rounded-2xl border border-zinc-200 bg-white px-4 py-3 text-xs text-zinc-600">
      <strong class="text-zinc-950"><span data-t="pkg_zip_name">{esc(d['pkg_zip_name'])}</span> <span data-price-gbp="15" class="ltr-keep">{esc(zip_p)}</span></strong>
      <span>·</span>
      <strong class="text-zinc-950"><span data-t="pkg_turnkey_name">{esc(d['pkg_turnkey_name'])}</span> <span data-price-gbp="60" class="ltr-keep">{esc(tk_p)}</span></strong>
      <span>·</span>
      <span class="text-emerald-700 font-bold ltr-keep">WELCOME10 (-10%)</span>
    </div>
    <input id="helpSearch" type="text" data-t-placeholder="help_search_ph" placeholder="{esc(d['help_search_ph'])}" class="mt-5 w-full rounded-2xl border border-zinc-300 bg-white px-4 py-3 text-xs focus:border-zinc-950 focus:outline-none" />
    <div id="helpList" class="mt-8 grid gap-4 md:grid-cols-2"></div>
  </main>
{footer_html}
  <script src="../../js/lang-engine.js?v=4.2"></script>
  <script src="../../js/global-matrix.js?v=4.2"></script>
  <script src="../../js/region-engine.js?v=4.2"></script>
  <script src="../../js/cart.js?v=9"></script>
  <script src="../../js/portal.js?v=3"></script>
  <script src="../../js/consent.js?v=4.2"></script>
  <script>
    const HELP_ARTICLES = {articles_json};
    function render(q){{
      const list = HELP_ARTICLES.filter(a => !q || a.join(" ").toLowerCase().includes(q));
      document.getElementById("helpList").innerHTML = list.map(a => `
        <article class="rounded-2xl border border-zinc-200 bg-white p-5">
          <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-700">${{a[0]}}</div>
          <h2 class="mt-1 text-sm font-extrabold text-zinc-950">${{a[1]}}</h2>
          <p class="mt-2 text-xs text-zinc-600 leading-relaxed">${{a[2]}}</p>
        </article>`).join("");
    }}
    document.getElementById("helpSearch").addEventListener("input", e => render(e.target.value.trim().toLowerCase()));
    render("");
  </script>
</body>
</html>"""


def build_blog_index_page(
    loc: Dict[str, Any],
    locales: List[Dict[str, Any]],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
) -> str:
    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    ccy = loc["defaultCcy"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]
    articles = i18n_loc["articles"]
    zip_p = fmt_price(15, ccy)
    tk_p = fmt_price(60, ccy)

    canonical = f"https://entiu.store/{code}/{slugs['blog']}/"
    hl_block = build_hreflang_tags(
        locales,
        "https://entiu.store/blog/index.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/",
    )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": strings["blog_title"],
        "description": strings["blog_desc"],
        "inLanguage": bcp47,
        "url": canonical,
        "publisher": {"@type": "Organization", "name": "ENTIU", "url": "https://entiu.store/"},
        "blogPost": [
            {
                "@type": "BlogPosting",
                "headline": articles[ag]["title"],
                "url": f"https://entiu.store/{code}/{slugs['blog']}/{ag}",
                "datePublished": "2026-11-27",
            }
            for ag in ARTICLE_ORDER
        ],
    }

    head_html = build_head_common(
        title=strings["blog_title"], desc=strings["blog_desc"], bcp47=bcp47,
        canonical_url=canonical, hreflang_block=hl_block, asset_prefix="../../",
        font_url=loc.get("fontUrl", ""), direction=direction, json_ld=json_ld,
    )
    header_html = build_header(d, depth=2, slugs=slugs, active_route="blog")
    footer_html = build_footer(d, depth=2, slugs=slugs)

    guides_payload = [
        {
            "slug": ag,
            "category": articles[ag]["category"],
            "readTime": f"{articles[ag]['read_time']} {strings['blog_min_read']}",
            "date": "2026-11-27",
            "title": articles[ag]["title"],
            "summary": articles[ag]["meta_desc"],
        }
        for ag in ARTICLE_ORDER
    ]
    guides_json = json.dumps(guides_payload, ensure_ascii=False)
    cats_json = json.dumps([strings["blog_all_cat"]] + [articles[ag]["category"] for ag in ARTICLE_ORDER], ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="blog">
<head>
{head_html}
</head>
<body class="min-h-screen overflow-x-hidden flex flex-col bg-[#f6f6f7] text-[#111113]">
{header_html}

  <section class="relative overflow-hidden border-b border-zinc-800 bg-[#090b10] text-white">
    <div class="relative mx-auto max-w-7xl px-4 sm:px-5 py-12 sm:py-16">
      <div class="grid gap-8 lg:grid-cols-12 lg:items-end">
        <div class="lg:col-span-8 min-w-0">
          <div class="inline-flex items-center rounded-full border border-emerald-400/35 bg-emerald-400/15 px-3 py-1 text-[11px] font-bold uppercase tracking-widest text-emerald-300">{esc(strings['blog_kicker'])}</div>
          <h1 class="mt-4 font-display text-3xl sm:text-5xl font-extrabold tracking-tight text-white break-words">{esc(strings['blog_h1'])}</h1>
          <p class="mt-4 max-w-2xl text-sm sm:text-base text-zinc-300 leading-relaxed">{esc(strings['blog_sub'])}</p>
          <div class="mt-6 flex flex-wrap items-center gap-3 text-xs">
            <span class="rounded-full border border-white/20 bg-zinc-900 px-3.5 py-1.5 font-semibold text-zinc-200"><span data-t="pkg_zip_name">{esc(d['pkg_zip_name'])}</span>: <strong class="text-white ltr-keep" data-price-gbp="15">{esc(zip_p)}</strong></span>
            <span class="rounded-full border border-white/20 bg-zinc-900 px-3.5 py-1.5 font-semibold text-zinc-200"><span data-t="pkg_turnkey_name">{esc(d['pkg_turnkey_name'])}</span>: <strong class="text-white ltr-keep" data-price-gbp="60">{esc(tk_p)}</strong></span>
            <a href="../{esc(slugs['portal'])}/" class="rounded-full border border-emerald-400/40 bg-emerald-400/15 px-3.5 py-1.5 font-bold text-emerald-300 hover:bg-emerald-400/25 ltr-keep">WELCOME10 (-10%) →</a>
          </div>
        </div>
        <div class="lg:col-span-4 min-w-0">
          <label for="blogSearch" class="block text-xs font-semibold text-zinc-300 mb-2">{esc(strings['blog_search_lbl'])}</label>
          <input id="blogSearch" type="text" placeholder="{esc(strings['blog_search_ph'])}" class="w-full rounded-full border border-white/20 bg-zinc-900 px-4 py-2.5 text-xs text-white placeholder-zinc-300 focus:border-emerald-400 focus:outline-none" />
        </div>
      </div>
    </div>
  </section>

  <section class="border-b border-zinc-200 bg-white">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
      <div id="catPills" class="flex flex-wrap gap-2"></div>
      <div class="text-xs font-semibold text-zinc-700"><span id="guideCount">5</span></div>
    </div>
  </section>

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-10 flex-1 w-full">
    <div id="guidesGrid" class="grid gap-6 md:grid-cols-2 lg:grid-cols-3"></div>
    <div id="guidesEmpty" class="hidden rounded-2xl border border-dashed border-zinc-300 bg-white p-10 text-center text-sm text-zinc-700">
      <span>{esc(strings['blog_empty'])}</span>
      <button type="button" onclick="resetBlogFilters()" class="ml-1 font-bold text-zinc-950 underline cursor-pointer">{esc(strings['blog_show_all'])}</button>
    </div>

    <section class="mt-14 rounded-3xl border border-zinc-800 bg-[#090b10] p-6 sm:p-10 text-white">
      <div class="grid gap-6 lg:grid-cols-12 lg:items-center">
        <div class="lg:col-span-8 min-w-0">
          <div class="text-[11px] font-bold uppercase tracking-widest text-emerald-300">{esc(strings['blog_cta_kicker'])}</div>
          <h2 class="mt-2 font-display text-2xl sm:text-3xl font-extrabold tracking-tight text-white">{esc(strings['blog_cta_h2'])}</h2>
          <p class="mt-2 max-w-2xl text-xs sm:text-sm text-zinc-300 leading-relaxed">{esc(strings['blog_cta_sub'])}</p>
        </div>
        <div class="lg:col-span-4 flex flex-wrap gap-3 lg:justify-end min-w-0">
          <a href="../{esc(slugs['catalogue'])}/" data-t="nav_marketplace" class="rounded-full bg-emerald-400 px-5 py-2.5 text-xs font-extrabold text-zinc-950 hover:bg-emerald-300">{esc(d['nav_marketplace'])} →</a>
          <a href="../{esc(slugs['portal'])}/" data-t="nav_portal" class="rounded-full border border-white/25 bg-zinc-900 px-5 py-2.5 text-xs font-bold text-white hover:border-white">{esc(d['nav_portal'])}</a>
        </div>
      </div>
    </section>
  </main>

{footer_html}

  <script src="../../js/lang-engine.js?v=4.2"></script>
  <script src="../../js/global-matrix.js?v=4.2"></script>
  <script src="../../js/region-engine.js?v=4.2"></script>
  <script src="../../js/cart.js?v=9"></script>
  <script src="../../js/portal.js?v=3"></script>
  <script src="../../js/consent.js?v=4.2"></script>
  <script>
    (function () {{
      "use strict";
      const GUIDES = {guides_json};
      const CATEGORIES = {cats_json};
      const ALL_CAT = CATEGORIES[0];
      const READ_BTN = {json.dumps(strings['blog_read_btn'], ensure_ascii=False)};
      const COUNT_TPL = {json.dumps(strings['blog_guides_count'], ensure_ascii=False)};
      let activeCat = ALL_CAT;
      let query = "";
      function renderPills() {{
        const c = document.getElementById("catPills");
        c.innerHTML = CATEGORIES.map(cat => {{
          const cnt = cat === ALL_CAT ? GUIDES.length : GUIDES.filter(g => g.category === cat).length;
          const on = activeCat === cat;
          return `<button type="button" data-cat="${{cat}}" class="rounded-full px-3.5 py-1.5 text-xs font-bold transition cursor-pointer ${{on ? 'bg-zinc-950 text-white' : 'border border-zinc-300 bg-white text-zinc-700 hover:border-zinc-950'}}">${{cat}} (${{cnt}})</button>`;
        }}).join("");
        c.querySelectorAll("button[data-cat]").forEach(b => b.addEventListener("click", () => {{ activeCat = b.dataset.cat; renderPills(); renderGrid(); }}));
      }}
      function renderGrid() {{
        const list = GUIDES.filter(g => {{
          if (activeCat !== ALL_CAT && g.category !== activeCat) return false;
          if (query && !(`${{g.title}} ${{g.summary}} ${{g.category}}`).toLowerCase().includes(query)) return false;
          return true;
        }});
        document.getElementById("guideCount").textContent = COUNT_TPL.replace("{{shown}}", list.length).replace("{{total}}", GUIDES.length);
        document.getElementById("guidesEmpty").classList.toggle("hidden", list.length > 0);
        document.getElementById("guidesGrid").innerHTML = list.map(g => `
          <article class="rounded-2xl border border-zinc-200 bg-white p-6 flex flex-col justify-between transition hover:border-zinc-950 hover:shadow-lg min-w-0">
            <div class="min-w-0">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="inline-flex rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-emerald-800">${{g.category}}</span>
                <span class="text-xs font-medium text-zinc-600">${{g.readTime}}</span>
              </div>
              <h2 class="mt-4 font-display text-lg font-extrabold tracking-tight text-zinc-950 leading-snug break-words"><a href="${{g.slug}}" class="hover:underline">${{g.title}}</a></h2>
              <p class="mt-3 text-xs sm:text-sm text-zinc-700 leading-relaxed">${{g.summary}}</p>
            </div>
            <div class="mt-6 pt-4 border-t border-zinc-200 flex items-center justify-between gap-3 text-xs">
              <time datetime="${{g.date}}" class="font-medium text-zinc-600 ltr-keep">${{g.date}}</time>
              <a href="${{g.slug}}" class="font-bold text-emerald-800 hover:text-zinc-950 hover:underline">${{READ_BTN}}</a>
            </div>
          </article>`).join("");
      }}
      window.resetBlogFilters = function () {{ activeCat = ALL_CAT; query = ""; document.getElementById("blogSearch").value = ""; renderPills(); renderGrid(); }};
      document.getElementById("blogSearch").addEventListener("input", e => {{ query = e.target.value.trim().toLowerCase(); renderGrid(); }});
      renderPills();
      renderGrid();
    }})();
  </script>
</body>
</html>"""


def build_blog_article_page(
    loc: Dict[str, Any],
    locales: List[Dict[str, Any]],
    d: Dict[str, str],
    i18n_loc: Dict[str, Any],
    post_slug: str,
    next_slug: str,
) -> str:
    code = loc["code"]
    bcp47 = loc["bcp47"]
    direction = loc["dir"]
    ccy = loc["defaultCcy"]
    slugs = i18n_loc["slugs"]
    strings = i18n_loc["strings"]
    art = i18n_loc["articles"][post_slug]
    zip_p = fmt_price(15, ccy)
    tk_p = fmt_price(60, ccy)

    canonical = f"https://entiu.store/{code}/{slugs['blog']}/{post_slug}"
    hl_block = build_hreflang_tags(
        locales,
        f"https://entiu.store/blog/{post_slug}",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/{post_slug}",
    )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": art["title"],
        "description": art["meta_desc"],
        "inLanguage": bcp47,
        "image": "https://entiu.store/og-cover.png",
        "datePublished": "2026-11-27",
        "dateModified": LASTMOD,
        "author": {"@type": "Organization", "name": "ENTIU", "url": f"https://entiu.store/{code}/{slugs['about']}/"},
        "publisher": {"@type": "Organization", "name": "ENTIU", "url": "https://entiu.store/", "logo": {"@type": "ImageObject", "url": "https://entiu.store/favicon.svg"}},
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
    }

    head_html = build_head_common(
        title=f"{art['title']} — ENTIU", desc=art["meta_desc"], bcp47=bcp47,
        canonical_url=canonical, hreflang_block=hl_block, asset_prefix="../../",
        font_url=loc.get("fontUrl", ""), direction=direction, og_type="article", json_ld=json_ld,
    )
    header_html = build_header(d, depth=2, slugs=slugs, active_route="blog")
    footer_html = build_footer(d, depth=2, slugs=slugs)

    secs_html = "\n".join(
        f"""        <section id="sec-{idx+1}" class="rounded-2xl border border-zinc-200 bg-white p-6 sm:p-8 space-y-4">
          <h2 class="font-display text-2xl font-extrabold text-zinc-950">{esc(sec['h2'])}</h2>
{chr(10).join(f'          <p class="text-sm text-zinc-700 leading-relaxed">{esc(p)}</p>' for p in sec['p'])}
        </section>"""
        for idx, sec in enumerate(art["sections"])
    )
    toc_links = "\n".join(
        f'              <li><a href="#sec-{idx+1}" class="hover:text-zinc-950 hover:underline">{esc(sec["h2"])}</a></li>'
        for idx, sec in enumerate(art["sections"])
    )

    return f"""<!DOCTYPE html>
<html lang="{esc(bcp47)}" dir="{esc(direction)}" data-locale="{esc(code)}" data-entiu-route="blog-post">
<head>
{head_html}
</head>
<body class="min-h-screen overflow-x-hidden flex flex-col bg-[#f6f6f7] text-[#111113]">
{header_html}

  <section class="border-b border-zinc-800 bg-[#090b10] text-white">
    <div class="mx-auto max-w-7xl px-4 sm:px-5 py-10 sm:py-14">
      <div class="flex flex-wrap items-center gap-2 text-xs text-zinc-300">
        <a href="./" data-t="nav_blog" class="font-semibold text-emerald-300 hover:underline">{esc(d['nav_blog'])}</a>
        <span aria-hidden="true">/</span>
        <span>{esc(art['category'])}</span>
        <span aria-hidden="true">·</span>
        <span>{esc(art['read_time'])} {esc(strings['blog_min_read'])}</span>
        <span aria-hidden="true">·</span>
        <time datetime="2026-11-27" class="ltr-keep">2026-11-27</time>
      </div>
      <h1 class="mt-4 max-w-4xl font-display text-3xl sm:text-5xl font-extrabold tracking-tight text-white break-words">{esc(art['title'])}</h1>
      <p class="mt-4 max-w-3xl text-sm sm:text-base text-zinc-300 leading-relaxed">{esc(art['lead'])}</p>
    </div>
  </section>

  <main class="mx-auto max-w-7xl px-4 sm:px-5 py-10 flex-1 w-full">
    <div class="grid gap-8 lg:grid-cols-12">
      <article class="lg:col-span-8 space-y-8 min-w-0">
        <div class="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 sm:p-6">
          <div class="text-xs font-extrabold uppercase tracking-wider text-emerald-800">{esc(strings['blog_key_takeaway'])}</div>
          <p class="mt-2 text-sm text-zinc-800 leading-relaxed">{esc(art['takeaway'])}</p>
        </div>
{secs_html}
        <div class="pt-2 flex flex-wrap gap-3">
          <a href="../{esc(slugs['catalogue'])}/" data-t="nav_marketplace" class="rounded-full bg-zinc-950 px-5 py-2.5 text-xs font-bold text-white hover:bg-zinc-800">{esc(d['nav_marketplace'])} →</a>
          <a href="{esc(next_slug)}" class="rounded-full border border-zinc-300 bg-white px-5 py-2.5 text-xs font-bold text-zinc-900 hover:border-zinc-950">{esc(strings['blog_next_btn'])}</a>
        </div>
      </article>

      <aside class="lg:col-span-4 space-y-6 min-w-0">
        <div class="lg:sticky lg:top-24 space-y-6">
          <div class="rounded-2xl border border-zinc-200 bg-white p-5 space-y-3">
            <div class="text-xs font-extrabold uppercase tracking-wider text-zinc-950">{esc(strings['blog_toc_title'])}</div>
            <ul class="space-y-2 text-xs font-semibold text-zinc-700">
{toc_links}
            </ul>
            <div class="pt-2 border-t border-zinc-100">
              <a href="./" class="text-xs font-bold text-emerald-800 hover:underline">{esc(strings['blog_back_btn'])}</a>
            </div>
          </div>

          <div class="rounded-2xl border border-zinc-800 bg-[#090b10] p-5 text-white space-y-3">
            <div class="text-[11px] font-bold uppercase tracking-widest text-emerald-300">ENTIU 4.2</div>
            <div class="flex items-baseline justify-between border-b border-white/15 pb-2 text-xs">
              <span data-t="pkg_zip_name" class="text-zinc-300">{esc(d['pkg_zip_name'])}</span>
              <strong class="text-base font-extrabold text-white ltr-keep" data-price-gbp="15">{esc(zip_p)}</strong>
            </div>
            <div class="flex items-baseline justify-between border-b border-white/15 pb-2 text-xs">
              <span data-t="pkg_turnkey_name" class="text-zinc-300">{esc(d['pkg_turnkey_name'])}</span>
              <strong class="text-base font-extrabold text-white ltr-keep" data-price-gbp="60">{esc(tk_p)}</strong>
            </div>
            <div class="text-xs text-emerald-300 font-semibold ltr-keep">{esc(strings['blog_with_welcome10'])} WELCOME10 (-10%)</div>
            <a href="../{esc(slugs['catalogue'])}/" data-t="cta_explore_marketplace" class="block w-full rounded-full bg-emerald-400 py-2.5 text-center text-xs font-extrabold text-zinc-950 hover:bg-emerald-300">{esc(d['cta_explore_marketplace'])} →</a>
          </div>
        </div>
      </aside>
    </div>
  </main>

{footer_html}

  <script src="../../js/lang-engine.js?v=4.2"></script>
  <script src="../../js/global-matrix.js?v=4.2"></script>
  <script src="../../js/region-engine.js?v=4.2"></script>
  <script src="../../js/cart.js?v=9"></script>
  <script src="../../js/portal.js?v=3"></script>
  <script src="../../js/consent.js?v=4.2"></script>
</body>
</html>"""


def build_legacy_lang_resolver_js() -> str:
    canon_map = {c: [s["catalogue"], s["portal"]] for c, s in ROUTE_SLUGS.items()}
    alias_map = {
        "fr-fr": "fr", "es-es": "es", "pt-pt": "pt", "nb": "no",
        "en": "en-gb", "zh": "zh-cn", "jp": "ja", "ua": "uk", "iw": "he",
    }
    return (
        f"var C={json.dumps(canon_map, separators=(',', ':'))};"
        f"var A={json.dumps(alias_map, separators=(',', ':'))};"
        "function res(v){if(!v)return null;var s=String(v).trim().toLowerCase().replace(/_/g,'-');"
        "if(Object.prototype.hasOwnProperty.call(C,s))return s;"
        "if(Object.prototype.hasOwnProperty.call(A,s))return A[s];"
        "var b=s.split('-')[0];"
        "if(Object.prototype.hasOwnProperty.call(C,b))return b;"
        "if(Object.prototype.hasOwnProperty.call(A,b))return A[b];return null;}"
    )


def build_root_lang_migration_block(route_idx: int) -> str:
    resolver = build_legacy_lang_resolver_js()
    return (
        "  <!-- ENTIU-LEGACY-LANG-MIGRATION-START -->\n"
        "  <script>\n"
        "    (function(){\n"
        "      var sp=new URLSearchParams(window.location.search||'');\n"
        "      var prot={order:1,status:1,checkout:1,token:1,verify:1,reset:1,session_id:1};\n"
        "      var hasProt=false;sp.forEach(function(_,k){if(Object.prototype.hasOwnProperty.call(prot,String(k).toLowerCase()))hasProt=true;});\n"
        "      if(hasProt)return;\n"
        "      var rawLang=sp.get('lang');if(!rawLang)return;\n"
        f"      {resolver}\n"
        "      var c=res(rawLang);if(!c)return;\n"
        "      sp.delete('lang');var qs=sp.toString();\n"
        f"      window.location.replace('/'+c+'/'+C[c][{route_idx}]+'/'+(qs?'?'+qs:'')+(window.location.hash||''));\n"
        "    })();\n"
        "  </script>\n"
        "  <!-- ENTIU-LEGACY-LANG-MIGRATION-END -->"
    )


def write_legacy_redirect_stubs() -> None:
    aliases = [
        ("fr-fr", "/fr/", "https://entiu.store/fr/", "Français"),
        ("es-es", "/es/", "https://entiu.store/es/", "Español"),
        ("pt-pt", "/pt/", "https://entiu.store/pt/", "Português"),
        ("nb",    "/no/", "https://entiu.store/no/", "Norsk"),
    ]
    for old_dir, rel_target, canon_url, label in aliases:
        stub = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Redirecting to {esc(canon_url)} — ENTIU</title>
  <meta name="robots" content="noindex, follow" />
  <link rel="canonical" href="{esc(canon_url)}" />
  <meta http-equiv="refresh" content="0;url={esc(rel_target)}" />
  <link rel="stylesheet" href="../css/entiu-tw.min.css?v=4.2" />
  <script>window.location.replace("{rel_target}" + (window.location.search || "") + (window.location.hash || ""));</script>
</head>
<body class="bg-[#090b10] text-zinc-100 font-sans min-h-screen flex items-center justify-center p-6 text-center">
  <main class="max-w-md space-y-4">
    <h1 class="text-xl font-extrabold text-white">ENTIU · {esc(label)}</h1>
    <p class="text-xs text-zinc-300">This address has moved to its canonical URL.</p>
    <a href="{esc(rel_target)}" class="inline-block rounded-full bg-emerald-400 px-5 py-2.5 text-xs font-extrabold text-zinc-950">{esc(canon_url)} →</a>
  </main>
</body>
</html>"""
        write_file(os.path.join(ROOT, old_dir, "index.html"), stub)

    resolver = build_legacy_lang_resolver_js()

    # Replace legacy catalogue.html & preview.html (eliminating cdn.tailwindcss.com & 11,520)
    cat_stub = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Template Catalogue — ENTIU</title>
  <meta name="robots" content="noindex, follow" />
  <link rel="canonical" href="https://entiu.store/marketplace.html" />
  <meta http-equiv="refresh" content="0;url=/marketplace.html" />
  <link rel="stylesheet" href="css/entiu-tw.min.css?v=4.2" />
  <script>
    (function(){{
      var sp = new URLSearchParams(window.location.search || "");
      var out = new URLSearchParams();
      if (sp.get("q")) out.set("q", sp.get("q"));
      if (sp.get("trade")) out.set("q", sp.get("trade"));
      if (sp.get("industry")) out.set("industry", sp.get("industry"));
      if (sp.get("currency")) out.set("currency", sp.get("currency"));
      if (sp.get("tpl_lang")) out.set("tpl_lang", sp.get("tpl_lang"));
      {resolver}
      var c = res(sp.get("lang"));
      var qs = out.toString();
      var dest = c ? ("/" + c + "/" + C[c][0] + "/") : "/marketplace.html";
      window.location.replace(dest + (qs ? "?" + qs : "") + (window.location.hash || ""));
    }})();
  </script>
</head>
<body class="bg-[#090b10] text-zinc-100 font-sans min-h-screen flex items-center justify-center p-6 text-center">
  <main class="max-w-md space-y-4">
    <h1 class="text-xl font-extrabold text-white">ENTIU Template Catalogue</h1>
    <p class="text-xs text-zinc-300">Redirecting to the ENTIU 4.2 Multipage Template Catalogue.</p>
    <a href="/marketplace.html" class="inline-block rounded-full bg-emerald-400 px-5 py-2.5 text-xs font-extrabold text-zinc-950">Open Template Catalogue →</a>
  </main>
</body>
</html>"""
    write_file(os.path.join(ROOT, "catalogue.html"), cat_stub)

    prev_stub = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Live Preview — ENTIU</title>
  <meta name="robots" content="noindex, follow" />
  <link rel="canonical" href="https://entiu.store/marketplace.html" />
  <meta http-equiv="refresh" content="0;url=/marketplace.html" />
  <link rel="stylesheet" href="css/entiu-tw.min.css?v=4.2" />
  <script>
    (function(){{
      var sp = new URLSearchParams(window.location.search || "");
      var out = new URLSearchParams();
      if (sp.get("q")) out.set("q", sp.get("q"));
      if (sp.get("trade")) out.set("q", sp.get("trade"));
      if (sp.get("id")) out.set("q", sp.get("id"));
      if (sp.get("currency")) out.set("currency", sp.get("currency"));
      if (sp.get("tpl_lang")) out.set("tpl_lang", sp.get("tpl_lang"));
      {resolver}
      var c = res(sp.get("lang"));
      var qs = out.toString();
      var dest = c ? ("/" + c + "/" + C[c][0] + "/") : "/marketplace.html";
      window.location.replace(dest + (qs ? "?" + qs : "") + (window.location.hash || ""));
    }})();
  </script>
</head>
<body class="bg-[#090b10] text-zinc-100 font-sans min-h-screen flex items-center justify-center p-6 text-center">
  <main class="max-w-md space-y-4">
    <h1 class="text-xl font-extrabold text-white">ENTIU Live Demo Catalogue</h1>
    <p class="text-xs text-zinc-300">Redirecting to the ENTIU 4.2 Template Catalogue.</p>
    <a href="/marketplace.html" class="inline-block rounded-full bg-emerald-400 px-5 py-2.5 text-xs font-extrabold text-zinc-950">Open Template Catalogue →</a>
  </main>
</body>
</html>"""
    write_file(os.path.join(ROOT, "preview.html"), prev_stub)


def inject_hreflang_into_html(txt: str, hreflang_block: str) -> str:
    # Remove any existing alternate hreflang tags cleanly
    txt = re.sub(r'[ \t]*<link\b[^>]*rel=["\']alternate["\'][^>]*hreflang=[^>]*>\r?\n?', "", txt, flags=re.I)
    m = re.search(r'([ \t]*<link\b[^>]*rel=["\']canonical["\'][^>]*>)', txt, flags=re.I)
    if m:
        return txt.replace(m.group(1), m.group(1) + "\n" + hreflang_block, 1)
    return txt.replace("</head>", hreflang_block + "\n</head>", 1)


def inject_legacy_lang_migration(txt: str, route_idx: int) -> str:
    txt = re.sub(
        r'[ \t]*<!-- ENTIU-LEGACY-LANG-MIGRATION-START -->.*?<!-- ENTIU-LEGACY-LANG-MIGRATION-END -->\r?\n?',
        "",
        txt,
        flags=re.S,
    )
    block = build_root_lang_migration_block(route_idx)
    return txt.replace("</head>", block + "\n</head>", 1)


def update_root_storefront_pages(locales: List[Dict[str, Any]], catalog: List[Dict[str, Any]]) -> None:
    # 1. marketplace.html
    mp_path = os.path.join(ROOT, "marketplace.html")
    mp_txt = open(mp_path, "r", encoding="utf-8").read()
    mp_hl = build_hreflang_tags(
        locales,
        "https://entiu.store/marketplace.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['catalogue']}/",
    )
    mp_txt = inject_hreflang_into_html(mp_txt, mp_hl)
    mp_txt = inject_legacy_lang_migration(mp_txt, 0)
    write_file(mp_path, mp_txt)

    # 1b. portal.html (legacy ?lang=<loc> migration while preserving Stripe/auth params)
    pt_path = os.path.join(ROOT, "portal.html")
    pt_txt = open(pt_path, "r", encoding="utf-8").read()
    pt_txt = inject_legacy_lang_migration(pt_txt, 1)
    write_file(pt_path, pt_txt)

    # 2. about.html
    ab_path = os.path.join(ROOT, "about.html")
    ab_txt = open(ab_path, "r", encoding="utf-8").read()
    ab_hl = build_hreflang_tags(
        locales,
        "https://entiu.store/about.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['about']}/",
    )
    write_file(ab_path, inject_hreflang_into_html(ab_txt, ab_hl))

    # 3. help.html
    hp_path = os.path.join(ROOT, "help.html")
    hp_txt = open(hp_path, "r", encoding="utf-8").read()
    hp_hl = build_hreflang_tags(
        locales,
        "https://entiu.store/help.html",
        lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['help']}/",
    )
    write_file(hp_path, inject_hreflang_into_html(hp_txt, hp_hl))

    # 4. 60 products/*.html -> add 35-way hreflang, #clientPortalSlot, region-engine.js?v=4.2, portal.js?v=3, cart.js?v=9, and explicitTemplateLocale guard!
    for it in catalog:
        tid = it["id"]
        pp = os.path.join(ROOT, "products", f"{tid}.html")
        txt = open(pp, "r", encoding="utf-8").read()
        p_hl = build_hreflang_tags(
            locales,
            f"https://entiu.store/products/{tid}.html",
            lambda l, t=tid: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['products']}/{t}.html",
        )
        txt = inject_hreflang_into_html(txt, p_hl)
        if 'id="clientPortalSlot"' not in txt:
            txt = txt.replace(
                '<div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>',
                '<div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>\n        <div id="clientPortalSlot" class="min-w-0"></div>',
                1,
            )
        if "js/region-engine.js" not in txt:
            txt = txt.replace(
                '<script src="../js/global-matrix.js?v=4.2"></script>',
                '<script src="../js/global-matrix.js?v=4.2"></script>\n  <script src="../js/region-engine.js?v=4.2"></script>',
                1,
            )
        txt = txt.replace('<script src="../js/cart.js?v=8"></script>', '<script src="../js/cart.js?v=9"></script>')
        if "js/portal.js" not in txt:
            txt = txt.replace(
                '<script src="../js/cart.js?v=9"></script>',
                '<script src="../js/cart.js?v=9"></script>\n  <script src="../js/portal.js?v=3"></script>',
                1,
            )
        # Ensure explicitTemplateLocale from EntiuGlobal takes priority over EntiuGlobalMatrix & entiu:lang
        old_get_eff = """    function getEffectiveTplLang() {
      const sel = document.getElementById('tplLangSelect');
      if (sel && sel.value) return sel.value;
      if (window.EntiuGlobalMatrix && window.EntiuGlobalMatrix.getPrefs) {
        const p = window.EntiuGlobalMatrix.getPrefs();
        if (p && p.templateLocale) return p.templateLocale;
      }"""
        new_get_eff = """    function getEffectiveTplLang() {
      const sel = document.getElementById('tplLangSelect');
      if (sel && sel.value) return sel.value;
      if (window.EntiuGlobal && window.EntiuGlobal.getState) {
        const gs = window.EntiuGlobal.getState();
        if (gs && gs.templateLocale) return gs.templateLocale;
      }
      if (window.EntiuGlobalMatrix && window.EntiuGlobalMatrix.getPrefs) {
        const p = window.EntiuGlobalMatrix.getPrefs();
        if (p && p.templateLocale) return p.templateLocale;
      }"""
        txt = txt.replace(old_get_eff, new_get_eff)

        old_init = """      const prefs = window.EntiuGlobalMatrix.getPrefs();
      const storeLoc = (window.EntiuLang && window.EntiuLang.getLocale && window.EntiuLang.getLocale()) || prefs.locale || 'en-gb';
      const initial = prefs.templateLocale || storeLoc;
      sel.innerHTML = window.EntiuGlobalMatrix.LOCALES.map(l => `<option value="${l.code}" ${l.code===initial?'selected':''}>${l.name}</option>`).join('');
      sel.addEventListener('change', () => {
        userPickedTplLang = true;
        window.EntiuGlobalMatrix.setPrefs({ templateLocale: sel.value });
        syncPreviewLang(sel.value);
      });"""
        new_init = """      const urlTplRaw = new URLSearchParams(window.location.search || '').get('tpl_lang');
      const urlTpl = (urlTplRaw && window.EntiuGlobal && window.EntiuGlobal.normalizeLocale)
        ? window.EntiuGlobal.normalizeLocale(urlTplRaw)
        : (urlTplRaw && window.EntiuLang && window.EntiuLang.normalizeLocale ? window.EntiuLang.normalizeLocale(urlTplRaw) : '');
      const gs = (window.EntiuGlobal && window.EntiuGlobal.getState) ? window.EntiuGlobal.getState() : null;
      const prefs = window.EntiuGlobalMatrix.getPrefs();
      const storeLoc = (window.EntiuLang && window.EntiuLang.getLocale && window.EntiuLang.getLocale()) || prefs.locale || 'en-gb';
      const initial = urlTpl || ((gs && gs.explicitTemplateLocale && gs.templateLocale) ? gs.templateLocale : (prefs.templateLocale || storeLoc));
      sel.innerHTML = window.EntiuGlobalMatrix.LOCALES.map(l => `<option value="${l.code}" ${l.code===initial?'selected':''}>${l.name}</option>`).join('');
      sel.addEventListener('change', () => {
        userPickedTplLang = true;
        if (window.EntiuGlobal && window.EntiuGlobal.setTemplateLocale) window.EntiuGlobal.setTemplateLocale(sel.value);
        else window.EntiuGlobalMatrix.setPrefs({ templateLocale: sel.value });
        syncPreviewLang(sel.value);
      });"""
        mid_init = """      const gs = (window.EntiuGlobal && window.EntiuGlobal.getState) ? window.EntiuGlobal.getState() : null;
      const prefs = window.EntiuGlobalMatrix.getPrefs();
      const storeLoc = (window.EntiuLang && window.EntiuLang.getLocale && window.EntiuLang.getLocale()) || prefs.locale || 'en-gb';
      const initial = (gs && gs.explicitTemplateLocale && gs.templateLocale) ? gs.templateLocale : (prefs.templateLocale || storeLoc);
      sel.innerHTML = window.EntiuGlobalMatrix.LOCALES.map(l => `<option value="${l.code}" ${l.code===initial?'selected':''}>${l.name}</option>`).join('');
      sel.addEventListener('change', () => {
        userPickedTplLang = true;
        if (window.EntiuGlobal && window.EntiuGlobal.setTemplateLocale) window.EntiuGlobal.setTemplateLocale(sel.value);
        else window.EntiuGlobalMatrix.setPrefs({ templateLocale: sel.value });
        syncPreviewLang(sel.value);
      });"""
        if old_init in txt:
            txt = txt.replace(old_init, new_init)
        elif mid_init in txt:
            txt = txt.replace(mid_init, new_init)

        old_lang_ev = """    window.addEventListener('entiu:lang', (ev) => {
      syncBtns();
      const loc = ev && ev.detail && ev.detail.locale;
      if (loc && !userPickedTplLang) {
        const sel = document.getElementById('tplLangSelect');
        if (sel) sel.value = loc;
        if (window.EntiuGlobalMatrix) window.EntiuGlobalMatrix.setPrefs({ templateLocale: loc });
        syncPreviewLang(loc);
      }
    });"""
        new_lang_ev = """    window.addEventListener('entiu:lang', (ev) => {
      syncBtns();
      const gs = (window.EntiuGlobal && window.EntiuGlobal.getState) ? window.EntiuGlobal.getState() : null;
      const loc = ev && ev.detail && ev.detail.locale;
      if (loc && !userPickedTplLang && !(gs && gs.explicitTemplateLocale)) {
        const sel = document.getElementById('tplLangSelect');
        if (sel) sel.value = loc;
        if (window.EntiuGlobalMatrix) window.EntiuGlobalMatrix.setPrefs({ templateLocale: loc });
        syncPreviewLang(loc);
      }
    });
    window.addEventListener('entiu:template-locale', (ev) => {
      const tl = ev && ev.detail && ev.detail.templateLocale;
      if (tl) {
        const sel = document.getElementById('tplLangSelect');
        if (sel) sel.value = tl;
        syncPreviewLang(tl);
      }
    });"""
        txt = txt.replace(old_lang_ev, new_lang_ev)
        write_file(pp, txt)

    # 5. blog/index.html + 5 blog articles
    blog_files = ["index.html"] + ARTICLE_ORDER
    for bf in blog_files:
        bp = os.path.join(ROOT, "blog", bf)
        txt = open(bp, "r", encoding="utf-8").read()
        if bf == "index.html":
            b_hl = build_hreflang_tags(
                locales,
                "https://entiu.store/blog/index.html",
                lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/",
            )
        else:
            b_hl = build_hreflang_tags(
                locales,
                f"https://entiu.store/blog/{bf}",
                lambda l, fn=bf: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/{fn}",
            )
        txt = inject_hreflang_into_html(txt, b_hl)
        if 'id="globalMatrixSlot"' not in txt:
            txt = txt.replace(
                '<label class="sr-only" for="blogCurrencySelect">Currency</label>',
                '<div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>\n        <div id="clientPortalSlot" class="min-w-0"></div>\n        <label class="sr-only" for="blogCurrencySelect">Currency</label>',
                1,
            )
            txt = txt.replace(
                'id="blogCurrencySelect" aria-label="Currency" class="rounded-full',
                'id="blogCurrencySelect" aria-label="Currency" class="hidden rounded-full',
                1,
            )
        elif 'id="clientPortalSlot"' not in txt:
            txt = txt.replace(
                '<div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>',
                '<div id="globalMatrixSlot" class="min-w-0 max-w-full"></div>\n        <div id="clientPortalSlot" class="min-w-0"></div>',
                1,
            )
        txt = re.sub(
            r'\s*<script src="\.\./js/lang-engine\.js[^"]*"></script>\s*\n?', "\n", txt
        )
        txt = re.sub(
            r'\s*<script src="\.\./js/global-matrix\.js[^"]*"></script>\s*\n?', "\n", txt
        )
        txt = re.sub(
            r'\s*<script src="\.\./js/region-engine\.js[^"]*"></script>\s*\n?', "\n", txt
        )
        txt = re.sub(
            r'\s*<script src="\.\./js/cart\.js[^"]*"></script>\s*\n?', "\n", txt
        )
        txt = re.sub(
            r'\s*<script src="\.\./js/portal\.js[^"]*"></script>\s*\n?', "\n", txt
        )
        txt = re.sub(
            r'\s*<script src="\.\./js/consent\.js[^"]*"></script>\s*\n?', "\n", txt
        )
        stack = (
            '  <script src="../js/lang-engine.js?v=4.2"></script>\n'
            '  <script src="../js/global-matrix.js?v=4.2"></script>\n'
            '  <script src="../js/region-engine.js?v=4.2"></script>\n'
            '  <script src="../js/cart.js?v=9"></script>\n'
            '  <script src="../js/portal.js?v=3"></script>\n'
            '  <script src="../js/consent.js?v=4.2"></script>\n'
        )
        if "<script>\n    (function () {" in txt:
            txt = txt.replace("<script>\n    (function () {", stack + "  <script>\n    (function () {", 1)
        elif "</body>" in txt:
            txt = txt.replace("</body>", stack + "</body>", 1)
        write_file(bp, txt)

    # 6. 404.html & 500.html
    for err_name in ("404.html", "500.html"):
        ep = os.path.join(ROOT, err_name)
        txt = open(ep, "r", encoding="utf-8").read()
        if 'id="clientPortalSlot"' not in txt:
            txt = txt.replace(
                '<div id="globalMatrixSlot"></div>',
                '<div class="flex flex-wrap items-center gap-2 min-w-0 max-w-full"><div id="globalMatrixSlot" class="min-w-0 max-w-full"></div><div id="clientPortalSlot" class="min-w-0"></div></div>',
                1,
            )
        if "js/region-engine.js" not in txt:
            txt = txt.replace(
                '<script src="js/global-matrix.js?v=4.2"></script>',
                '<script src="js/global-matrix.js?v=4.2"></script>\n  <script src="js/region-engine.js?v=4.2"></script>\n  <script src="js/cart.js?v=9"></script>\n  <script src="js/portal.js?v=3"></script>\n  <script src="js/consent.js?v=4.2"></script>',
                1,
            )
        write_file(ep, txt)


def write_seo_geo_aeo_files(locales: List[Dict[str, Any]], catalog: List[Dict[str, Any]]) -> None:
    def urlset_entry(loc_url: str, changefreq: str, priority: str, x_def: str, alt_fn) -> str:
        alts = [f'    <xhtml:link rel="alternate" hreflang="x-default" href="{esc(x_def)}" />']
        for l in locales:
            alts.append(f'    <xhtml:link rel="alternate" hreflang="{esc(l["bcp47"])}" href="{esc(alt_fn(l))}" />')
        return (
            f"  <url>\n"
            f"    <loc>{esc(loc_url)}</loc>\n"
            f"    <lastmod>{LASTMOD}</lastmod>\n"
            f"    <changefreq>{changefreq}</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            + "\n".join(alts) + "\n"
            f"  </url>"
        )

    def wrap_urlset(entries: List[str]) -> str:
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
            '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(entries)
            + "\n</urlset>"
        )

    # 1. sitemap-core.xml (71 canonical root English URLs)
    core_entries: List[str] = [
        urlset_entry("https://entiu.store/", "weekly", "1.0", "https://entiu.store/", lambda l: f"https://entiu.store/{l['code']}/"),
        urlset_entry("https://entiu.store/marketplace.html", "weekly", "0.95", "https://entiu.store/marketplace.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['catalogue']}/"),
        urlset_entry("https://entiu.store/about.html", "monthly", "0.7", "https://entiu.store/about.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['about']}/"),
        urlset_entry("https://entiu.store/help.html", "monthly", "0.7", "https://entiu.store/help.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['help']}/"),
        urlset_entry("https://entiu.store/blog/index.html", "weekly", "0.8", "https://entiu.store/blog/index.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/"),
    ]
    for ag in ARTICLE_ORDER:
        core_entries.append(
            urlset_entry(f"https://entiu.store/blog/{ag}", "monthly", "0.75", f"https://entiu.store/blog/{ag}", lambda l, a=ag: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/{a}")
        )
    for it in catalog:
        tid = it["id"]
        core_entries.append(
            urlset_entry(f"https://entiu.store/products/{tid}.html", "monthly", "0.85", f"https://entiu.store/products/{tid}.html", lambda l, t=tid: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['products']}/{t}.html")
        )
    write_file(os.path.join(ROOT, "sitemap-core.xml"), wrap_urlset(core_entries))

    # 2. 34 regional sitemaps sitemap-<lang>.xml (70 URLs each)
    for loc in locales:
        c = loc["code"]
        s = ROUTE_SLUGS[c]
        entries: List[str] = [
            urlset_entry(f"https://entiu.store/{c}/", "weekly", "0.9", "https://entiu.store/", lambda l: f"https://entiu.store/{l['code']}/"),
            urlset_entry(f"https://entiu.store/{c}/{s['catalogue']}/", "weekly", "0.9", "https://entiu.store/marketplace.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['catalogue']}/"),
            urlset_entry(f"https://entiu.store/{c}/{s['about']}/", "monthly", "0.7", "https://entiu.store/about.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['about']}/"),
            urlset_entry(f"https://entiu.store/{c}/{s['help']}/", "monthly", "0.7", "https://entiu.store/help.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['help']}/"),
            urlset_entry(f"https://entiu.store/{c}/{s['blog']}/", "weekly", "0.8", "https://entiu.store/blog/index.html", lambda l: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/"),
        ]
        for ag in ARTICLE_ORDER:
            entries.append(
                urlset_entry(f"https://entiu.store/{c}/{s['blog']}/{ag}", "monthly", "0.75", f"https://entiu.store/blog/{ag}", lambda l, a=ag: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['blog']}/{a}")
            )
        for it in catalog:
            tid = it["id"]
            entries.append(
                urlset_entry(f"https://entiu.store/{c}/{s['products']}/{tid}.html", "monthly", "0.85", f"https://entiu.store/products/{tid}.html", lambda l, t=tid: f"https://entiu.store/{l['code']}/{ROUTE_SLUGS[l['code']]['products']}/{t}.html")
            )
        write_file(os.path.join(ROOT, f"sitemap-{c}.xml"), wrap_urlset(entries))

    # 3. Dual identical <sitemapindex> at sitemap.xml and sitemap_index.xml
    sm_items = [
        f"  <sitemap>\n    <loc>https://entiu.store/sitemap-core.xml</loc>\n    <lastmod>{LASTMOD}</lastmod>\n  </sitemap>"
    ] + [
        f"  <sitemap>\n    <loc>https://entiu.store/sitemap-{loc['code']}.xml</loc>\n    <lastmod>{LASTMOD}</lastmod>\n  </sitemap>"
        for loc in locales
    ]
    sm_index_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(sm_items)
        + "\n</sitemapindex>"
    )
    write_file(os.path.join(ROOT, "sitemap.xml"), sm_index_xml)
    write_file(os.path.join(ROOT, "sitemap_index.xml"), sm_index_xml)

    # 4. robots.txt
    robots_txt = """User-agent: Googlebot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: Bingbot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: OAI-SearchBot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: GPTBot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: ChatGPT-User
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: ClaudeBot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: Claude-Web
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: PerplexityBot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: Google-Extended
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: Applebot-Extended
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: Amazonbot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: DuckAssistBot
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

User-agent: *
Allow: /
Disallow: /api/
Disallow: /admin.html
Disallow: /dist/

Sitemap: https://entiu.store/sitemap.xml
Sitemap: https://entiu.store/sitemap_index.xml"""
    write_file(os.path.join(ROOT, "robots.txt"), robots_txt)

    # 5. llms.txt (GEO/AEO 2027)
    llms_txt = """# ENTIU (entiu.store)

> Global multipage business website template platform offering 60 architecturally distinct 6-page HTML5 website editions (360 real pages, 480 unique verified images) across 20 industries, 34 languages, and 33 currencies, with instant ZIP download (£15) or 24-hour turnkey domain + hosting + HTTPS SSL launch (£60/yr).

## Verified Core Facts
- **Catalog:** 60 multipage HTML5 website templates (`ENTIU-<INDUSTRY>-001..003`), 6 real business pages per template (360 pages total), 20 business industries.
- **Photography & Licensing:** 480 verified local images with commercial provenance (CC0, Public Domain, CC BY 4.0); zero duplicate images across templates.
- **Pricing (Authoritative GBP Baseline):** £15 one-time for Template ZIP; £60/year all-inclusive for Turnkey Website Launch (eligible standard domain + edge hosting + HTTPS SSL + logo/content setup, £0/month retainer). First-order promo code `WELCOME10` applies -10% (£13.50 ZIP / £54 Turnkey).
- **FX Parity & Currencies:** 33 display/settlement currencies anchored at `GBP -> PLN = 5.3497` (`80 zł` / `321 zł`), max ±3.0% drift.
- **Languages & Regional Architecture:** 34 canonical localized storefront trees (including RTL support for `ar` and `he`), independent 4-axis Country / Store Language / Currency / Purchased Website Language (`templateLocale`) selection.
- **Contact:** `hello@entiu.store`, `support@entiu.store`.

## Canonical Entry Points
- [Global Storefront (x-default)](https://entiu.store/): Root landing page with interactive 60-template showcase and RDAP domain checker.
- [Template Catalogue](https://entiu.store/marketplace.html): Searchable 60-template catalogue across 20 industries.
- [Product Specifications](https://entiu.store/products/ENTIU-AUTO-001.html): Individual template product pages (`ENTIU-<INDUSTRY>-<001..003>.html`).
- [Engineering & SEO Guides](https://entiu.store/blog/index.html): 5 technical playbooks on 6-page architecture, DNS/TLS deployment, global i18n/RTL, WCAG 2.2 AA, and Schema.org compliance.
- [About ENTIU](https://entiu.store/about.html) & [Help Centre](https://entiu.store/help.html).

## 34 Canonical Localized Storefronts
`/pl/`, `/de/`, `/en-gb/`, `/en-us/`, `/fr/`, `/fr-ca/`, `/es/`, `/es-mx/`, `/it/`, `/pt/`, `/pt-br/`, `/nl/`, `/cs/`, `/sk/`, `/ro/`, `/hu/`, `/sv/`, `/no/`, `/da/`, `/fi/`, `/el/`, `/tr/`, `/uk/`, `/ru/`, `/ar/`, `/he/`, `/hi/`, `/zh-cn/`, `/zh-tw/`, `/ja/`, `/ko/`, `/id/`, `/vi/`, `/th/`

## Machine-Readable Discovery
- [Sitemap Index](https://entiu.store/sitemap_index.xml) (`https://entiu.store/sitemap.xml`)
- [Core Sitemap](https://entiu.store/sitemap-core.xml)
- Regional sitemaps: `https://entiu.store/sitemap-<lang>.xml`
- Currency matrix API: `https://entiu-global-api.agentaiuk90.workers.dev/api/currencies`"""
    write_file(os.path.join(ROOT, "llms.txt"), llms_txt)

    # 6. _redirects (Cloudflare Pages 301 rules + Stripe / API / auth protection notes)
    redirects_txt = """# ENTIU GLOBAL 4.2 — Legacy URL Migration & Protected Endpoint Rules
# Protected Endpoints (NEVER redirect to HTML; handled directly by entiu-global-api Worker & static origin):
#   /api/*                    -> Cloudflare Worker API (GET /api/geo, /api/currencies, /api/auth/*, /api/checkout, /api/webhooks/stripe, /api/downloads/*, /api/me, /api/tickets, /api/gdpr/*, /api/admin/*)
#   /portal.html              -> Preserved when Stripe Checkout callbacks (?order=...&status=paid&currency=..., ?checkout=..., ?session_id=...) or auth tokens (?token=..., ?verify=..., ?reset=...) are present; legacy ?lang=<loc> without protected params migrates cleanly via location.replace to /<loc>/<portal-slug>/
#   /marketplace.html         -> Legacy ?lang=<loc> migrates cleanly via location.replace to /<loc>/<catalogue-slug>/ (preserving ?q=, ?industry=, ?currency=, ?tpl_lang=)
#   /catalogue.html, /preview.html -> Legacy ?lang=<loc> migrates directly to /<loc>/<catalogue-slug>/ (or /marketplace.html if no valid lang)
#   /googledf19aedd5e739935.html -> Preserved 200 OK for Google Search Console verification

# Legacy regional alias prefixes -> 34 canonical R5 prefixes (301 Permanent)
/fr-fr                      /fr/        301
/fr-fr/                     /fr/        301
/fr-fr/*                    /fr/:splat  301
/es-es                      /es/        301
/es-es/                     /es/        301
/es-es/*                    /es/:splat  301
/pt-pt                      /pt/        301
/pt-pt/                     /pt/        301
/pt-pt/*                    /pt/:splat  301
/nb                         /no/        301
/nb/                        /no/        301
/nb/*                       /no/:splat  301

# Legacy V1/V2 catalogue & preview URLs -> V4 Template Catalogue
/catalogue.html             /marketplace.html 301
/preview.html               /marketplace.html 301

# Canonicalize /<lang>/index.html -> /<lang>/
/pl/index.html              /pl/        301
/de/index.html              /de/        301
/en-gb/index.html           /en-gb/     301
/en-us/index.html           /en-us/     301
/fr/index.html              /fr/        301
/fr-ca/index.html           /fr-ca/     301
/es/index.html              /es/        301
/es-mx/index.html           /es-mx/     301
/it/index.html              /it/        301
/pt/index.html              /pt/        301
/pt-br/index.html           /pt-br/     301
/nl/index.html              /nl/        301
/cs/index.html              /cs/        301
/sk/index.html              /sk/        301
/ro/index.html              /ro/        301
/hu/index.html              /hu/        301
/sv/index.html              /sv/        301
/no/index.html              /no/        301
/da/index.html              /da/        301
/fi/index.html              /fi/        301
/el/index.html              /el/        301
/tr/index.html              /tr/        301
/uk/index.html              /uk/        301
/ru/index.html              /ru/        301
/ar/index.html              /ar/        301
/he/index.html              /he/        301
/hi/index.html              /hi/        301
/zh-cn/index.html           /zh-cn/     301
/zh-tw/index.html           /zh-tw/     301
/ja/index.html              /ja/        301
/ko/index.html              /ko/        301
/id/index.html              /id/        301
/vi/index.html              /vi/        301
/th/index.html              /th/        301"""
    write_file(os.path.join(ROOT, "_redirects"), redirects_txt)


def update_tailwind_config(locales: List[Dict[str, Any]]) -> None:
    globs = [
        '"./*.html"',
        '"./js/**/*.js"',
        '"./products/**/*.html"',
        '"./legal/**/*.html"',
        '"./blog/**/*.html"',
    ] + [f'"./{l["code"]}/**/*.html"' for l in locales]
    cfg = (
        "/** @type {import('tailwindcss').Config} */\n"
        "module.exports = {\n"
        "  content: [\n    "
        + ",\n    ".join(globs)
        + ",\n  ],\n"
        "  theme: {\n"
        "    extend: {},\n"
        "  },\n"
        "  plugins: [],\n"
        "};\n"
    )
    write_file(os.path.join(ROOT, "tools", "tailwind.config.js"), cfg)


def build_all() -> None:
    manifest = load_manifest()
    locales = manifest["locales"]
    catalog = load_catalog()
    i18n_data = init_i18n_data()

    by_ind: Dict[str, List[Dict[str, Any]]] = {}
    for it in catalog:
        by_ind.setdefault(it["industryKey"], []).append(it)

    total_pages = 0
    for loc in locales:
        code = loc["code"]
        with open(os.path.join(LOCALES_DIR, f"{code}.json"), "r", encoding="utf-8") as f:
            d = json.load(f)
        i18n_loc = i18n_data[code]
        slugs = i18n_loc["slugs"]

        # 1. Home hub
        write_file(os.path.join(ROOT, code, "index.html"), build_home_page(loc, locales, d, i18n_loc, catalog))
        total_pages += 1

        # 2. Catalogue
        write_file(os.path.join(ROOT, code, slugs["catalogue"], "index.html"), build_catalogue_page(loc, locales, d, i18n_loc, catalog))
        total_pages += 1

        # 3. 60 Products
        for it in catalog:
            related = [x for x in by_ind[it["industryKey"]] if x["id"] != it["id"]]
            write_file(
                os.path.join(ROOT, code, slugs["products"], f"{it['id']}.html"),
                build_product_page(loc, locales, d, i18n_loc, it, related),
            )
            total_pages += 1

        # 4. Portal (noindex, nofollow)
        write_file(os.path.join(ROOT, code, slugs["portal"], "index.html"), build_portal_page(loc, d, i18n_loc))
        total_pages += 1

        # 5. About & Help
        write_file(os.path.join(ROOT, code, slugs["about"], "index.html"), build_about_page(loc, locales, d, i18n_loc))
        write_file(os.path.join(ROOT, code, slugs["help"], "index.html"), build_help_page(loc, locales, d, i18n_loc))
        total_pages += 2

        # 6. Blog Index + 5 Articles
        write_file(os.path.join(ROOT, code, slugs["blog"], "index.html"), build_blog_index_page(loc, locales, d, i18n_loc))
        total_pages += 1
        for idx, post_slug in enumerate(ARTICLE_ORDER):
            next_slug = ARTICLE_ORDER[(idx + 1) % len(ARTICLE_ORDER)]
            write_file(
                os.path.join(ROOT, code, slugs["blog"], post_slug),
                build_blog_article_page(loc, locales, d, i18n_loc, post_slug, next_slug),
            )
            total_pages += 1

    write_legacy_redirect_stubs()
    update_root_storefront_pages(locales, catalog)
    write_seo_geo_aeo_files(locales, catalog)
    update_tailwind_config(locales)
    print(f"Built {total_pages} localized pages across {len(locales)} canonical storefronts + 4 legacy alias stubs + SEO/GEO/AEO files + Tailwind config.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--init-i18n", action="store_true", help="Generate/update storefront_i18n_data.json only")
    args = parser.parse_args()
    if args.init_i18n:
        init_i18n_data()
    else:
        build_all()


if __name__ == "__main__":
    main()
