#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Scalable V4 Template Localization Pipeline (34 Languages).

Produces a standalone, 100%-translated 6-page localized copy of any of the 60 V4
templates in ``templates/v4/ENTIU-*`` for any of the 34 canonical locales (plus
legacy aliases) without duplicating image assets or inflating the 60-layout count.

Translates & processes:
  - Strips ``<script src="...template-i18n.js...">`` so standalone ZIPs have zero external dependencies
  - ``<html lang="..." dir="...">`` (automatic ``dir="rtl"`` for ``ar``/``he``)
  - Non-Latin Google Font injection & enhanced RTL CSS aligned with ``css/rtl.css``
  - ``<title>`` (exact pack lookup) and ``<meta name="description">``
  - ALL visible text nodes across ``index.html`` and all 5 subpages (``<li>``, ``<td>``, ``<th>``, ``<h4>..<h6>``, ``<strong>``, nested tags)
  - Attributes: ``placeholder``, ``aria-label``, ``title``, ``data-success-msg``
  - Localized ``README.md``, ``LICENSE.txt``, ``ATTRIBUTIONS.md``, and ``manifest.json`` (``counts_as_new_layout: false``)
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT: Path = Path(__file__).resolve().parent.parent
V4_DIR: Path = ROOT / "templates" / "v4"
LOCALES_DIR: Path = ROOT / "locales"
LOCALES_MANIFEST_PATH: Path = LOCALES_DIR / "manifest.json"

ALL_34_CANONICAL: Tuple[str, ...] = (
    "en-gb", "en-us", "pl", "de", "fr", "fr-ca", "es", "es-mx",
    "it", "pt", "pt-br", "nl", "cs", "sk", "ro", "hu",
    "sv", "no", "da", "fi", "el", "tr", "uk", "ru",
    "ar", "he", "hi", "zh-cn", "zh-tw", "ja", "ko", "id", "vi", "th",
)

ALIASES: Dict[str, str] = {
    "en": "en-gb",
    "fr-fr": "fr",
    "es-es": "es",
    "pt-pt": "pt",
    "nb": "no",
    "zh": "zh-cn",
    "ua": "uk",
    "gr": "el",
    "jp": "ja",
    "kr": "ko",
    "iw": "he",
}

CANONICAL_TO_LEGACY: Dict[str, str] = {
    "fr": "fr-fr",
    "es": "es-es",
    "pt": "pt-pt",
    "no": "nb",
}

CANONICAL_LOCALE_META: Dict[str, dict] = {
    "en-gb": {"code": "en-gb", "bcp47": "en-GB", "name": "English (UK)", "dir": "ltr", "fontUrl": ""},
    "en-us": {"code": "en-us", "bcp47": "en-US", "name": "English (US)", "dir": "ltr", "fontUrl": ""},
    "pl": {"code": "pl", "bcp47": "pl-PL", "name": "Polski", "dir": "ltr", "fontUrl": ""},
    "de": {"code": "de", "bcp47": "de-DE", "name": "Deutsch", "dir": "ltr", "fontUrl": ""},
    "fr": {"code": "fr", "bcp47": "fr-FR", "name": "Français", "dir": "ltr", "fontUrl": ""},
    "fr-ca": {"code": "fr-ca", "bcp47": "fr-CA", "name": "Français (Canada)", "dir": "ltr", "fontUrl": ""},
    "es": {"code": "es", "bcp47": "es-ES", "name": "Español", "dir": "ltr", "fontUrl": ""},
    "es-mx": {"code": "es-mx", "bcp47": "es-MX", "name": "Español (México)", "dir": "ltr", "fontUrl": ""},
    "it": {"code": "it", "bcp47": "it-IT", "name": "Italiano", "dir": "ltr", "fontUrl": ""},
    "pt": {"code": "pt", "bcp47": "pt-PT", "name": "Português (Portugal)", "dir": "ltr", "fontUrl": ""},
    "pt-br": {"code": "pt-br", "bcp47": "pt-BR", "name": "Português (Brasil)", "dir": "ltr", "fontUrl": ""},
    "nl": {"code": "nl", "bcp47": "nl-NL", "name": "Nederlands", "dir": "ltr", "fontUrl": ""},
    "cs": {"code": "cs", "bcp47": "cs-CZ", "name": "Čeština", "dir": "ltr", "fontUrl": ""},
    "sk": {"code": "sk", "bcp47": "sk-SK", "name": "Slovenčina", "dir": "ltr", "fontUrl": ""},
    "ro": {"code": "ro", "bcp47": "ro-RO", "name": "Română", "dir": "ltr", "fontUrl": ""},
    "hu": {"code": "hu", "bcp47": "hu-HU", "name": "Magyar", "dir": "ltr", "fontUrl": ""},
    "sv": {"code": "sv", "bcp47": "sv-SE", "name": "Svenska", "dir": "ltr", "fontUrl": ""},
    "no": {"code": "no", "bcp47": "nb-NO", "name": "Norsk", "dir": "ltr", "fontUrl": ""},
    "da": {"code": "da", "bcp47": "da-DK", "name": "Dansk", "dir": "ltr", "fontUrl": ""},
    "fi": {"code": "fi", "bcp47": "fi-FI", "name": "Suomi", "dir": "ltr", "fontUrl": ""},
    "el": {"code": "el", "bcp47": "el-GR", "name": "Ελληνικά", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap"},
    "tr": {"code": "tr", "bcp47": "tr-TR", "name": "Türkçe", "dir": "ltr", "fontUrl": ""},
    "uk": {"code": "uk", "bcp47": "uk-UA", "name": "Українська", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap"},
    "ru": {"code": "ru", "bcp47": "ru-RU", "name": "Русский", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap"},
    "ar": {"code": "ar", "bcp47": "ar-AE", "name": "العربية", "dir": "rtl", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;600;700;800&display=swap"},
    "he": {"code": "he", "bcp47": "he-IL", "name": "עברית", "dir": "rtl", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+Hebrew:wght@400;600;700;800&display=swap"},
    "hi": {"code": "hi", "bcp47": "hi-IN", "name": "हिन्दी", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&display=swap"},
    "zh-cn": {"code": "zh-cn", "bcp47": "zh-CN", "name": "中文简体", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700;800&display=swap"},
    "zh-tw": {"code": "zh-tw", "bcp47": "zh-TW", "name": "中文繁體", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;600;700;800&display=swap"},
    "ja": {"code": "ja", "bcp47": "ja-JP", "name": "日本語", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;600;700;800&display=swap"},
    "ko": {"code": "ko", "bcp47": "ko-KR", "name": "한국어", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap"},
    "id": {"code": "id", "bcp47": "id-ID", "name": "Bahasa Indonesia", "dir": "ltr", "fontUrl": ""},
    "vi": {"code": "vi", "bcp47": "vi-VN", "name": "Tiếng Việt", "dir": "ltr", "fontUrl": ""},
    "th": {"code": "th", "bcp47": "th-TH", "name": "ไทย", "dir": "ltr", "fontUrl": "https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;600;700;800&display=swap"},
}

DEFAULT_EN_GLOSSARY: Dict[str, str] = {
    "demo_banner_tpl": "ENTIU 4.2 Reference Demo ({tid}) — Illustrative brand & sample pricing. Replace with your business details.",
    "demo_title_tag": "(ENTIU Demo)",
    "demo_meta_prefix": "Localized 6-page ENTIU template ({industry}) — {page_label}.",
    "readme_heading": "Localized 6-Page HTML5 Template (ENTIU GLOBAL 4.2)",
    "readme_meta_title": "Localization Metadata",
    "readme_install_title": "Installation & Deployment",
    "readme_install_body": "Open `index.html` locally or deploy directly to Cloudflare Pages, Netlify, GitHub Pages, or any static host.",
    "readme_custom_title": "Customization & Forms",
    "readme_custom_body": "Replace sample business details, pricing, and connect form actions to your email or booking backend.",
    "readme_license_title": "License & Photo Attributions",
    "readme_license_body": "See `LICENSE.txt` for commercial template terms and `ATTRIBUTIONS.md` for all 8 SHA-256 verified image credits. Localization does not duplicate image binaries or inflate ENTIU's 60 unique template count.",
}

# Chrome/README localizations for all 34 languages
LOCALE_GLOSSARIES: Dict[str, Dict[str, str]] = {
    "en-gb": dict(DEFAULT_EN_GLOSSARY),
    "en-us": {
        **DEFAULT_EN_GLOSSARY,
        "readme_custom_title": "Customization & Forms",
        "readme_heading": "Localized 6-Page HTML5 Template — US English (ENTIU GLOBAL 4.2)",
    },
    "pl": {
        "demo_banner_tpl": "Demo referencyjne ENTIU 4.2 ({tid}) — Przykładowa marka i orientacyjny cennik. Zastąp danymi swojej firmy.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Zlokalizowany 6-stronicowy szablon ENTIU ({industry}) — {page_label}.",
        "readme_heading": "Zlokalizowany 6-stronicowy szablon HTML5 (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadane lokalizacji",
        "readme_install_title": "Instalacja i publikacja",
        "readme_install_body": "Otwórz `index.html` lokalnie lub opublikuj katalog bezpośrednio na Cloudflare Pages, Netlify, GitHub Pages albo dowolnym hostingu statycznym.",
        "readme_custom_title": "Personalizacja i formularze",
        "readme_custom_body": "Zastąp przykładową nazwę firmy, dane kontaktowe i orientacyjny cennik swoimi danymi. Podłącz atrybut `action` formularza do własnego backendu e-mail lub Formsubmit.",
        "readme_license_title": "Licencja i atrybucje zdjęć",
        "readme_license_body": "Zasady licencji komercyjnej szablonu znajdziesz w `LICENSE.txt`, a pełne atrybucje 8 zweryfikowanych zdjęć wraz z sumami SHA-256 w `ATTRIBUTIONS.md`. Lokalizacja nie duplikuje zasobów obrazowych ani nie zwiększa liczby 60 unikalnych architektur katalogu ENTIU.",
    },
    "ar": {
        "demo_banner_tpl": "عرض تجريبي مرجعي ENTIU 4.2 ({tid}) — علامة تجارية توضيحية وأسعار استرشادية. استبدلها ببيانات عملك.",
        "demo_title_tag": "(عرض ENTIU)",
        "demo_meta_prefix": "قالب ENTIU متعدد الصفحات مترجم ({industry}) — {page_label}.",
        "readme_heading": "قالب HTML5 مترجم من 6 صفحات (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "بيانات التعريب والاتجاه (RTL)",
        "readme_install_title": "التثبيت والنشر",
        "readme_install_body": "افتح `index.html` محلياً أو انشر المجلد مباشرة على Cloudflare Pages أو Netlify أو GitHub Pages.",
        "readme_custom_title": "التخصيص وربط النماذج",
        "readme_custom_body": "استبدل اسم العلامة التجارية التجريبية وبيانات الاتصال والأسعار الاسترشادية ببيانات عملك الفعلية، ثم اربط النموذج بخدمة البريد أو نظام الحجز.",
        "readme_license_title": "الترخيص وإسناد الصور",
        "readme_license_body": "راجع `LICENSE.txt` و`ATTRIBUTIONS.md` لشروط الترخيص وقائمة الصور الموثقة ببصمات SHA-256.",
    },
    "he": {
        "demo_banner_tpl": "הדגמת ייחוס ENTIU 4.2 ({tid}) — מותג להמחשה ומחירים לדוגמה. החלף בפרטי העסק שלך.",
        "demo_title_tag": "(הדגמת ENTIU)",
        "demo_meta_prefix": "תבנית ENTIU מתורגמת בת 6 עמודים ({industry}) — {page_label}.",
        "readme_heading": "תבנית HTML5 מתורגמת בת 6 עמודים (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "נתוני לוקליזציה (RTL)",
        "readme_install_title": "התקנה ופריסה",
        "readme_install_body": "פתח את `index.html` מקומית או פרוס ישירות ב-Cloudflare Pages, Netlify או GitHub Pages.",
        "readme_custom_title": "התאמה אישית וטפסים",
        "readme_custom_body": "החלף פרטי עסק ומחירים לדוגמה וחבר את הטופס לשרת המייל או מערכת ההזמנות שלך.",
        "readme_license_title": "רישיון וקרדיטים",
        "readme_license_body": "עיין ב-`LICENSE.txt` וב-`ATTRIBUTIONS.md` לקבלת תנאי הרישיון ופירוט 8 התמונות המאומתות.",
    },
    "de": {
        "demo_banner_tpl": "ENTIU 4.2 Referenz-Demo ({tid}) — Beispielmarke & Richtpreise. Durch eigene Firmendaten ersetzen.",
        "demo_title_tag": "(ENTIU Demo)",
        "demo_meta_prefix": "Lokalisierte 6-seitige ENTIU-Vorlage ({industry}) — {page_label}.",
        "readme_heading": "Lokalisierte 6-seitige HTML5-Vorlage (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Lokalisierungsdaten",
        "readme_install_title": "Installation & Deployment",
        "readme_install_body": "Öffnen Sie `index.html` lokal oder veröffentlichen Sie den Ordner direkt auf Cloudflare Pages, Netlify oder GitHub Pages.",
        "readme_custom_title": "Anpassung & Formulare",
        "readme_custom_body": "Ersetzen Sie Beispielmarke, Kontaktdaten und Richtpreise und verbinden Sie das Formular mit Ihrem E-Mail-Backend.",
        "readme_license_title": "Lizenz & Bildnachweise",
        "readme_license_body": "Siehe `LICENSE.txt` und `ATTRIBUTIONS.md` für Lizenzbedingungen und SHA-256-Nachweise aller 8 Bilder.",
    },
    "fr": {
        "demo_banner_tpl": "Démo de référence ENTIU 4.2 ({tid}) — Marque et tarifs illustratifs. Remplacez par vos informations.",
        "demo_title_tag": "(Démo ENTIU)",
        "demo_meta_prefix": "Modèle ENTIU localisé de 6 pages ({industry}) — {page_label}.",
        "readme_heading": "Modèle HTML5 localisé de 6 pages (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Métadonnées de localisation",
        "readme_install_title": "Installation et déploiement",
        "readme_install_body": "Ouvrez `index.html` localement ou déployez directement sur Cloudflare Pages, Netlify ou GitHub Pages.",
        "readme_custom_title": "Personnalisation et formulaires",
        "readme_custom_body": "Remplacez les informations de démonstration par celles de votre entreprise et connectez le formulaire à votre backend e-mail.",
        "readme_license_title": "Licence et attributions",
        "readme_license_body": "Consultez `LICENSE.txt` et `ATTRIBUTIONS.md` pour la licence commerciale et les 8 images vérifiées par SHA-256.",
    },
    "fr-ca": {
        "demo_banner_tpl": "Démo de référence ENTIU 4.2 ({tid}) — Marque et tarifs indicatifs. Remplacez par vos coordonnées.",
        "demo_title_tag": "(Démo ENTIU)",
        "demo_meta_prefix": "Modèle ENTIU localisé de 6 pages ({industry}) — {page_label}.",
        "readme_heading": "Modèle HTML5 localisé de 6 pages — Français (Canada) (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Métadonnées de localisation",
        "readme_install_title": "Installation et déploiement",
        "readme_install_body": "Ouvrez `index.html` localement ou déployez sur Cloudflare Pages, Netlify ou GitHub Pages.",
        "readme_custom_title": "Personnalisation et formulaires",
        "readme_custom_body": "Remplacez les données fictives par celles de votre entreprise et reliez les formulaires à votre serveur courriel.",
        "readme_license_title": "Licence et attributions",
        "readme_license_body": "Consultez `LICENSE.txt` et `ATTRIBUTIONS.md` pour la licence commerciale et les 8 images vérifiées.",
    },
    "es": {
        "demo_banner_tpl": "Demo de referencia ENTIU 4.2 ({tid}) — Marca y precios ilustrativos. Sustitúyalos por los de su empresa.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Plantilla ENTIU localizada de 6 páginas ({industry}) — {page_label}.",
        "readme_heading": "Plantilla HTML5 localizada de 6 páginas (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadatos de localización",
        "readme_install_title": "Instalación y despliegue",
        "readme_install_body": "Abra `index.html` localmente o despliegue directamente en Cloudflare Pages, Netlify o GitHub Pages.",
        "readme_custom_title": "Personalización y formularios",
        "readme_custom_body": "Reemplace los datos de ejemplo con los de su negocio y conecte el formulario a su backend de correo.",
        "readme_license_title": "Licencia y atribuciones",
        "readme_license_body": "Consulte `LICENSE.txt` y `ATTRIBUTIONS.md` para la licencia comercial y las 8 imágenes verificadas.",
    },
    "es-mx": {
        "demo_banner_tpl": "Demo de referencia ENTIU 4.2 ({tid}) — Marca y precios ilustrativos. Reemplázalos con los de tu negocio.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Plantilla ENTIU localizada de 6 páginas ({industry}) — {page_label}.",
        "readme_heading": "Plantilla HTML5 localizada de 6 páginas — Español (México) (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadatos de localización",
        "readme_install_title": "Instalación y publicación",
        "readme_install_body": "Abre `index.html` localmente o publica en Cloudflare Pages, Netlify o GitHub Pages.",
        "readme_custom_title": "Personalización y formularios",
        "readme_custom_body": "Reemplaza los datos de muestra por los de tu empresa y conecta tus formularios a tu servicio de correo.",
        "readme_license_title": "Licencia y atribuciones",
        "readme_license_body": "Consulta `LICENSE.txt` y `ATTRIBUTIONS.md` para términos de licencia e imágenes verificadas.",
    },
    "it": {
        "demo_banner_tpl": "Demo di riferimento ENTIU 4.2 ({tid}) — Marchio e prezzi indicativi. Sostituisci con i tuoi dati aziendali.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Modello ENTIU localizzato di 6 pagine ({industry}) — {page_label}.",
        "readme_heading": "Modello HTML5 localizzato di 6 pagine (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadati di localizzazione",
        "readme_install_title": "Installazione e pubblicazione",
        "readme_install_body": "Apri `index.html` in locale o pubblica su Cloudflare Pages, Netlify o GitHub Pages.",
        "readme_custom_title": "Personalizzazione e moduli",
        "readme_custom_body": "Sostituisci dati aziendali e prezzi indicativi con i tuoi e collega i moduli al tuo backend e-mail.",
        "readme_license_title": "Licenza e attribuzioni",
        "readme_license_body": "Consulta `LICENSE.txt` e `ATTRIBUTIONS.md` per la licenza commerciale e le 8 immagini verificate.",
    },
    "pt": {
        "demo_banner_tpl": "Demonstração de referência ENTIU 4.2 ({tid}) — Marca e preços ilustrativos. Substitua pelos seus dados.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Modelo ENTIU localizado de 6 páginas ({industry}) — {page_label}.",
        "readme_heading": "Modelo HTML5 localizado de 6 páginas (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadados de localização",
        "readme_install_title": "Instalação e publicação",
        "readme_install_body": "Abra `index.html` localmente ou publique no Cloudflare Pages, Netlify ou GitHub Pages.",
        "readme_custom_title": "Personalização e formulários",
        "readme_custom_body": "Substitua os dados ilustrativos pelos da sua empresa e ligue os formulários ao seu backend de e-mail.",
        "readme_license_title": "Licença e atribuições",
        "readme_license_body": "Consulte `LICENSE.txt` e `ATTRIBUTIONS.md` para os termos da licença comercial e as 8 imagens verificadas.",
    },
    "pt-br": {
        "demo_banner_tpl": "Demonstração de referência ENTIU 4.2 ({tid}) — Marca e preços ilustrativos. Substitua pelos dados da sua empresa.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Template ENTIU localizado de 6 páginas ({industry}) — {page_label}.",
        "readme_heading": "Template HTML5 localizado de 6 páginas — Português (Brasil) (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadados de localização",
        "readme_install_title": "Instalação e publicação",
        "readme_install_body": "Abra `index.html` localmente ou publique no Cloudflare Pages, Netlify ou GitHub Pages.",
        "readme_custom_title": "Personalização e formulários",
        "readme_custom_body": "Substitua os dados de exemplo pelos da sua empresa e conecte os formulários ao seu backend de e-mail.",
        "readme_license_title": "Licença e atribuições",
        "readme_license_body": "Consulte `LICENSE.txt` e `ATTRIBUTIONS.md` para a licença comercial e as 8 imagens verificadas.",
    },
    "nl": {
        "demo_banner_tpl": "ENTIU 4.2 Referentiedemo ({tid}) — Illustratief merk en richtprijzen. Vervang door uw bedrijfsgegevens.",
        "demo_title_tag": "(ENTIU Demo)",
        "demo_meta_prefix": "Gelokaliseerde ENTIU-template van 6 pagina's ({industry}) — {page_label}.",
        "readme_heading": "Gelokaliseerde HTML5-template van 6 pagina's (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Lokalisatiemetadata",
        "readme_install_title": "Installatie en publicatie",
        "readme_install_body": "Open `index.html` lokaal of publiceer rechtstreeks op Cloudflare Pages, Netlify of GitHub Pages.",
        "readme_custom_title": "Aanpassing en formulieren",
        "readme_custom_body": "Vervang voorbeeldgegevens en richtprijzen door uw eigen gegevens en koppel formulieren aan uw e-mailbackend.",
        "readme_license_title": "Licentie en foto-attributies",
        "readme_license_body": "Raadpleeg `LICENSE.txt` en `ATTRIBUTIONS.md` voor licentievoorwaarden en 8 SHA-256-geverifieerde afbeeldingen.",
    },
    "cs": {
        "demo_banner_tpl": "Referenční demo ENTIU 4.2 ({tid}) — Ilustrační značka a orientační ceny. Nahraďte údaji své firmy.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Lokalizovaná 6stránková šablona ENTIU ({industry}) — {page_label}.",
        "readme_heading": "Lokalizovaná 6stránková HTML5 šablona (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadata lokalizace",
        "readme_install_title": "Instalace a nasazení",
        "readme_install_body": "Otevřete `index.html` lokálně nebo nasaďte na Cloudflare Pages, Netlify či GitHub Pages.",
        "readme_custom_title": "Úpravy a formuláře",
        "readme_custom_body": "Nahraďte ukázkové údaje a ceny vlastními a napojte formuláře na svůj e-mailový backend.",
        "readme_license_title": "Licence a atribuce fotografií",
        "readme_license_body": "Viz `LICENSE.txt` a `ATTRIBUTIONS.md` pro licenční podmínky a 8 ověřených snímků.",
    },
    "sk": {
        "demo_banner_tpl": "Referenčné demo ENTIU 4.2 ({tid}) — Ilustračná značka a orientačné ceny. Nahraďte údajmi vašej firmy.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Lokalizovaná 6-stranová šablóna ENTIU ({industry}) — {page_label}.",
        "readme_heading": "Lokalizovaná 6-stranová HTML5 šablóna (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadáta lokalizácie",
        "readme_install_title": "Inštalácia a nasadenie",
        "readme_install_body": "Otvorte `index.html` lokálne alebo nasaďte na Cloudflare Pages, Netlify či GitHub Pages.",
        "readme_custom_title": "Prispôsobenie a formuláre",
        "readme_custom_body": "Nahraďte ukážkové údaje a ceny vlastnými a prepojte formuláre s vaším e-mailovým backendom.",
        "readme_license_title": "Licencia a atribúcie fotografií",
        "readme_license_body": "Pozrite si `LICENSE.txt` a `ATTRIBUTIONS.md` pre licenčné podmienky a 8 overených snímok.",
    },
    "ro": {
        "demo_banner_tpl": "Demo de referință ENTIU 4.2 ({tid}) — Brand și prețuri ilustrative. Înlocuiți cu datele companiei dvs.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Șablon ENTIU localizat cu 6 pagini ({industry}) — {page_label}.",
        "readme_heading": "Șablon HTML5 localizat cu 6 pagini (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadate de localizare",
        "readme_install_title": "Instalare și publicare",
        "readme_install_body": "Deschideți `index.html` local sau publicați pe Cloudflare Pages, Netlify ori GitHub Pages.",
        "readme_custom_title": "Personalizare și formulare",
        "readme_custom_body": "Înlocuiți datele demonstrative și prețurile cu ale companiei dvs. și conectați formularele la backend.",
        "readme_license_title": "Licență și atribuiri foto",
        "readme_license_body": "Consultați `LICENSE.txt` și `ATTRIBUTIONS.md` pentru licența comercială și cele 8 imagini verificate.",
    },
    "hu": {
        "demo_banner_tpl": "ENTIU 4.2 referenciademó ({tid}) — Szemléltető márka és irányárak. Cserélje le saját cégadataira.",
        "demo_title_tag": "(ENTIU Demó)",
        "demo_meta_prefix": "Honosított 6 oldalas ENTIU sablon ({industry}) — {page_label}.",
        "readme_heading": "Honosított 6 oldalas HTML5 sablon (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Honosítási metaadatok",
        "readme_install_title": "Telepítés és közzététel",
        "readme_install_body": "Nyissa meg az `index.html` fájlt helyben, vagy tegye közzé a Cloudflare Pages, Netlify vagy GitHub Pages segítségével.",
        "readme_custom_title": "Testreszabás és űrlapok",
        "readme_custom_body": "Cserélje le a mintaadatokat és árakat a sajátjaira, majd csatlakoztassa az űrlapokat az e-mail háttérrendszeréhez.",
        "readme_license_title": "Licenc és képhivatkozások",
        "readme_license_body": "A kereskedelmi licencfeltételeket lásd a `LICENSE.txt`, a 8 ellenőrzött képet az `ATTRIBUTIONS.md` fájlban.",
    },
    "sv": {
        "demo_banner_tpl": "ENTIU 4.2 Referensdemo ({tid}) — Illustrativt varumärke & riktpriser. Ersätt med dina företagsuppgifter.",
        "demo_title_tag": "(ENTIU Demo)",
        "demo_meta_prefix": "Lokaliserad 6-sidig ENTIU-mall ({industry}) — {page_label}.",
        "readme_heading": "Lokaliserad 6-sidig HTML5-mall (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Lokaliseringsmetadata",
        "readme_install_title": "Installation och publicering",
        "readme_install_body": "Öppna `index.html` lokalt eller publicera direkt till Cloudflare Pages, Netlify eller GitHub Pages.",
        "readme_custom_title": "Anpassning och formulär",
        "readme_custom_body": "Ersätt exempeluppgifter och priser med dina egna och koppla formulär till din e-postbackend.",
        "readme_license_title": "Licens och bildkrediter",
        "readme_license_body": "Se `LICENSE.txt` och `ATTRIBUTIONS.md` för kommersiell licens och 8 SHA-256-verifierade bilder.",
    },
    "no": {
        "demo_banner_tpl": "ENTIU 4.2 Referansedemo ({tid}) — Illustrativt varemerke og veiledende priser. Erstatt med dine firmadata.",
        "demo_title_tag": "(ENTIU Demo)",
        "demo_meta_prefix": "Lokalisert 6-siders ENTIU-mal ({industry}) — {page_label}.",
        "readme_heading": "Lokalisert 6-siders HTML5-mal (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Lokaliseringsmetadata",
        "readme_install_title": "Installasjon og publisering",
        "readme_install_body": "Åpne `index.html` lokalt eller publiser direkte til Cloudflare Pages, Netlify eller GitHub Pages.",
        "readme_custom_title": "Tilpasning og skjemaer",
        "readme_custom_body": "Erstatt eksempeldata og priser med dine egne og koble skjemaene til din e-postbackend.",
        "readme_license_title": "Lisens og bildekreditering",
        "readme_license_body": "Se `LICENSE.txt` og `ATTRIBUTIONS.md` for lisensvilkår og 8 SHA-256-verifiserte bilder.",
    },
    "da": {
        "demo_banner_tpl": "ENTIU 4.2 Referencedemo ({tid}) — Illustrativt brand & vejledende priser. Erstat med dine firmaoplysninger.",
        "demo_title_tag": "(ENTIU Demo)",
        "demo_meta_prefix": "Lokaliseret 6-siders ENTIU-skabelon ({industry}) — {page_label}.",
        "readme_heading": "Lokaliseret 6-siders HTML5-skabelon (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Lokaliseringsmetadata",
        "readme_install_title": "Installation og udgivelse",
        "readme_install_body": "Åbn `index.html` lokalt, eller udgiv direkte på Cloudflare Pages, Netlify eller GitHub Pages.",
        "readme_custom_title": "Tilpasning og formularer",
        "readme_custom_body": "Erstat eksempeloplysninger og priser med dine egne og forbind formularer til din e-mail-backend.",
        "readme_license_title": "Licens og billedkreditter",
        "readme_license_body": "Se `LICENSE.txt` og `ATTRIBUTIONS.md` for licensvilkår og 8 SHA-256-verificerede billeder.",
    },
    "fi": {
        "demo_banner_tpl": "ENTIU 4.2 Referenssidemo ({tid}) — Esimerkkibrändi ja suuntaa-antavat hinnat. Korvaa yrityksesi tiedoilla.",
        "demo_title_tag": "(ENTIU Demo)",
        "demo_meta_prefix": "Lokalisoitu 6-sivuinen ENTIU-malli ({industry}) — {page_label}.",
        "readme_heading": "Lokalisoitu 6-sivuinen HTML5-malli (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Lokalisoinnin metatiedot",
        "readme_install_title": "Asennus ja julkaisu",
        "readme_install_body": "Avaa `index.html` paikallisesti tai julkaise suoraan Cloudflare Pagesissa, Netlifyssä tai GitHub Pagesissa.",
        "readme_custom_title": "Mukautus ja lomakkeet",
        "readme_custom_body": "Korvaa esimerkkibrändi ja hinnat omillasi ja yhdistä lomakkeet sähköpostitaustapalveluusi.",
        "readme_license_title": "Lisenssi ja kuvatiedot",
        "readme_license_body": "Katso kaupallisen lisenssin ehdot tiedostosta `LICENSE.txt` ja 8 vahvistettua kuvaa tiedostosta `ATTRIBUTIONS.md`.",
    },
    "el": {
        "demo_banner_tpl": "Επίδειξη αναφοράς ENTIU 4.2 ({tid}) — Ενδεικτική επωνυμία και τιμές. Αντικαταστήστε με τα στοιχεία σας.",
        "demo_title_tag": "(Επίδειξη ENTIU)",
        "demo_meta_prefix": "Εξελληνισμένο πρότυπο ENTIU 6 σελίδων ({industry}) — {page_label}.",
        "readme_heading": "Εξελληνισμένο πρότυπο HTML5 6 σελίδων (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Μεταδεδομένα τοπικοποίησης",
        "readme_install_title": "Εγκατάσταση και δημοσίευση",
        "readme_install_body": "Ανοίξτε το `index.html` τοπικά ή δημοσιεύστε σε Cloudflare Pages, Netlify ή GitHub Pages.",
        "readme_custom_title": "Προσαρμογή και φόρμες",
        "readme_custom_body": "Αντικαταστήστε τα ενδεικτικά στοιχεία και τις τιμές με τα δικά σας και συνδέστε τις φόρμες.",
        "readme_license_title": "Άδεια και αποδόσεις εικόνων",
        "readme_license_body": "Δείτε τα `LICENSE.txt` και `ATTRIBUTIONS.md` για τους όρους άδειας και τις 8 επαληθευμένες εικόνες.",
    },
    "tr": {
        "demo_banner_tpl": "ENTIU 4.2 Referans Demosu ({tid}) — Örnek marka ve fiyatlandırma. Kendi işletme bilgilerinizle değiştirin.",
        "demo_title_tag": "(ENTIU Demo)",
        "demo_meta_prefix": "Yerelleştirilmiş 6 sayfalık ENTIU şablonu ({industry}) — {page_label}.",
        "readme_heading": "Yerelleştirilmiş 6 Sayfalık HTML5 Şablonu (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Yerelleştirme Meta Verileri",
        "readme_install_title": "Kurulum ve Yayınlama",
        "readme_install_body": "`index.html` dosyasını yerel olarak açın veya Cloudflare Pages, Netlify ya da GitHub Pages üzerinden yayınlayın.",
        "readme_custom_title": "Özelleştirme ve Formlar",
        "readme_custom_body": "Örnek firma bilgilerini ve fiyatları kendi bilgilerinizle değiştirip formları e-posta sunucunuza bağlayın.",
        "readme_license_title": "Lisans ve Görsel Atıfları",
        "readme_license_body": "Ticari lisans koşulları için `LICENSE.txt`, 8 doğrulanmış görsel için `ATTRIBUTIONS.md` dosyasına bakın.",
    },
    "uk": {
        "demo_banner_tpl": "Демо-шаблон ENTIU 4.2 ({tid}) — Приклад бренду та орієнтовних цін. Замініть даними вашої компанії.",
        "demo_title_tag": "(Демо ENTIU)",
        "demo_meta_prefix": "Локалізований 6-сторінковий шаблон ENTIU ({industry}) — {page_label}.",
        "readme_heading": "Локалізований 6-сторінковий HTML5-шаблон (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Метадані локалізації",
        "readme_install_title": "Встановлення та публікація",
        "readme_install_body": "Відкрийте `index.html` локально або опублікуйте на Cloudflare Pages, Netlify чи GitHub Pages.",
        "readme_custom_title": "Налаштування та форми",
        "readme_custom_body": "Замініть тестові дані та ціни на власні й підключіть форми до свого поштового бекенду.",
        "readme_license_title": "Ліцензія та атрибуція фото",
        "readme_license_body": "Див. `LICENSE.txt` та `ATTRIBUTIONS.md` для умов ліцензії та переліку 8 перевірених зображень.",
    },
    "ru": {
        "demo_banner_tpl": "Демонстрационный шаблон ENTIU 4.2 ({tid}) — Пример бренда и ориентировочных цен. Замените своими данными.",
        "demo_title_tag": "(Демо ENTIU)",
        "demo_meta_prefix": "Локализованный 6-страничный шаблон ENTIU ({industry}) — {page_label}.",
        "readme_heading": "Локализованный 6-страничный HTML5-шаблон (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Метаданные локализации",
        "readme_install_title": "Установка и публикация",
        "readme_install_body": "Откройте `index.html` локально или разместите на Cloudflare Pages, Netlify или GitHub Pages.",
        "readme_custom_title": "Настройка и формы",
        "readme_custom_body": "Замените демонстрационные данные и цены на свои и подключите формы к своему почтовому серверу.",
        "readme_license_title": "Лицензия и атрибуция изображений",
        "readme_license_body": "См. `LICENSE.txt` и `ATTRIBUTIONS.md` для условий лицензии и 8 проверенных изображений.",
    },
    "hi": {
        "demo_banner_tpl": "ENTIU 4.2 संदर्भ डेमो ({tid}) — उदाहरण ब्रांड और सांकेतिक मूल्य। कृपया अपनी व्यावसायिक जानकारी से बदलें।",
        "demo_title_tag": "(ENTIU डेमो)",
        "demo_meta_prefix": "स्थानीयकृत 6-पृष्ठ ENTIU टेम्पलेट ({industry}) — {page_label}।",
        "readme_heading": "स्थानीयकृत 6-पृष्ठ HTML5 टेम्पलेट (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "स्थानीयकरण मेटाडेटा",
        "readme_install_title": "इंस्टॉलेशन और परिनियोजन",
        "readme_install_body": "`index.html` को स्थानीय रूप से खोलें या Cloudflare Pages, Netlify या GitHub Pages पर प्रकाशित करें।",
        "readme_custom_title": "अनुकूलन और फ़ॉर्म",
        "readme_custom_body": "उदाहरण विवरण और मूल्य को अपने व्यवसाय विवरण से बदलें और फ़ॉर्म को अपने ईमेल बैकएंड से जोड़ें।",
        "readme_license_title": "लाइसेंस और फोटो श्रेय",
        "readme_license_body": "व्यावसायिक लाइसेंस शर्तों के लिए `LICENSE.txt` और 8 सत्यापित छवियों के लिए `ATTRIBUTIONS.md` देखें।",
    },
    "zh-cn": {
        "demo_banner_tpl": "ENTIU 4.2 参考演示 ({tid}) — 示例品牌与参考价格。请替换为您自己的企业信息。",
        "demo_title_tag": "(ENTIU 演示)",
        "demo_meta_prefix": "本地化 6 页 ENTIU 模板 ({industry}) — {page_label}。",
        "readme_heading": "本地化 6 页 HTML5 模板 (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "本地化元数据",
        "readme_install_title": "安装与部署",
        "readme_install_body": "在本地打开 `index.html`，或直接部署到 Cloudflare Pages、Netlify 或 GitHub Pages。",
        "readme_custom_title": "自定义与表单",
        "readme_custom_body": "将示例品牌、联系方式和参考价格替换为您的实际信息，并将表单连接至您的邮件或预约后端。",
        "readme_license_title": "许可证与图片署名",
        "readme_license_body": "商业许可条款请见 `LICENSE.txt`，8 张经 SHA-256 验证的图片署名请见 `ATTRIBUTIONS.md`。",
    },
    "zh-tw": {
        "demo_banner_tpl": "ENTIU 4.2 參考示範 ({tid}) — 範例品牌與參考價格。請替換為您的企業資訊。",
        "demo_title_tag": "(ENTIU 示範)",
        "demo_meta_prefix": "在地化 6 頁 ENTIU 範本 ({industry}) — {page_label}。",
        "readme_heading": "在地化 6 頁 HTML5 範本 (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "在地化中繼資料",
        "readme_install_title": "安裝與部署",
        "readme_install_body": "在本機開啟 `index.html`，或直接部署至 Cloudflare Pages、Netlify 或 GitHub Pages。",
        "readme_custom_title": "自訂與表單",
        "readme_custom_body": "將範例品牌、聯絡方式與參考價格替換為您的實際資訊，並將表單連接至您的郵件或預約後端。",
        "readme_license_title": "授權與圖片出處",
        "readme_license_body": "商業授權條款請參閱 `LICENSE.txt`，8 張經 SHA-256 驗證的圖片出處請參閱 `ATTRIBUTIONS.md`。",
    },
    "ja": {
        "demo_banner_tpl": "ENTIU 4.2 リファレンスデモ ({tid}) — サンプルブランドと参考価格です。貴社情報に置き換えてご利用ください。",
        "demo_title_tag": "(ENTIU デモ)",
        "demo_meta_prefix": "日本語ローカライズ済み6ページENTIUテンプレート ({industry}) — {page_label}。",
        "readme_heading": "日本語ローカライズ済み6ページHTML5テンプレート (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "ローカライズメタデータ",
        "readme_install_title": "インストールと公開",
        "readme_install_body": "`index.html` をローカルで開くか、Cloudflare Pages / Netlify / GitHub Pages へそのまま公開できます。",
        "readme_custom_title": "カスタマイズとフォーム設定",
        "readme_custom_body": "サンプルの会社情報や価格を貴社の情報に書き換え、フォーム送信先をメールまたは予約バックエンドに接続してください。",
        "readme_license_title": "ライセンスと画像クレジット",
        "readme_license_body": "商用ライセンス条件は `LICENSE.txt`、SHA-256検証済み画像8点の出典は `ATTRIBUTIONS.md` をご確認ください。",
    },
    "ko": {
        "demo_banner_tpl": "ENTIU 4.2 레퍼런스 데모 ({tid}) — 예시 브랜드 및 참고 가격입니다. 실제 사업체 정보로 교체해 주세요.",
        "demo_title_tag": "(ENTIU 데모)",
        "demo_meta_prefix": "한국어 현지화 6페이지 ENTIU 템플릿 ({industry}) — {page_label}.",
        "readme_heading": "현지화된 6페이지 HTML5 템플릿 (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "현지화 메타데이터",
        "readme_install_title": "설치 및 배포",
        "readme_install_body": "`index.html`을 로컬에서 열거나 Cloudflare Pages, Netlify, GitHub Pages에 바로 배포하세요.",
        "readme_custom_title": "사용자 지정 및 폼 연결",
        "readme_custom_body": "예시 브랜드, 연락처 및 가격을 실제 정보로 교체하고 폼을 이메일 또는 예약 백엔드에 연결하세요.",
        "readme_license_title": "라이선스 및 사진 출처",
        "readme_license_body": "상업적 라이선스 조건은 `LICENSE.txt`, SHA-256 검증 이미지 8종 출처는 `ATTRIBUTIONS.md`를 참조하세요.",
    },
    "id": {
        "demo_banner_tpl": "Demo Referensi ENTIU 4.2 ({tid}) — Merek ilustrasi & harga contoh. Ganti dengan detail bisnis Anda.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Templat ENTIU 6 halaman terlokalisasi ({industry}) — {page_label}.",
        "readme_heading": "Templat HTML5 6 Halaman Terlokalisasi (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadata Lokalisasi",
        "readme_install_title": "Instalasi & Publikasi",
        "readme_install_body": "Buka `index.html` secara lokal atau publikasikan langsung ke Cloudflare Pages, Netlify, atau GitHub Pages.",
        "readme_custom_title": "Kustomisasi & Formulir",
        "readme_custom_body": "Ganti detail bisnis contoh dan harga dengan milik Anda serta hubungkan formulir ke backend email Anda.",
        "readme_license_title": "Lisensi & Atribusi Foto",
        "readme_license_body": "Lihat `LICENSE.txt` untuk ketentuan lisensi komersial dan `ATTRIBUTIONS.md` untuk 8 gambar terverifikasi SHA-256.",
    },
    "vi": {
        "demo_banner_tpl": "Bản demo tham chiếu ENTIU 4.2 ({tid}) — Thương hiệu minh họa & giá tham khảo. Hãy thay bằng thông tin doanh nghiệp của bạn.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Mẫu ENTIU 6 trang đã bản địa hóa ({industry}) — {page_label}.",
        "readme_heading": "Mẫu HTML5 6 trang đã bản địa hóa (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Siêu dữ liệu bản địa hóa",
        "readme_install_title": "Cài đặt & Triển khai",
        "readme_install_body": "Mở `index.html` cục bộ hoặc triển khai trực tiếp lên Cloudflare Pages, Netlify hoặc GitHub Pages.",
        "readme_custom_title": "Tùy chỉnh & Biểu mẫu",
        "readme_custom_body": "Thay thế thông tin doanh nghiệp mẫu và giá tham khảo bằng dữ liệu của bạn và kết nối biểu mẫu với máy chủ email.",
        "readme_license_title": "Giấy phép & Nguồn ảnh",
        "readme_license_body": "Xem `LICENSE.txt` để biết điều khoản giấy phép thương mại và `ATTRIBUTIONS.md` cho 8 ảnh đã xác minh SHA-256.",
    },
    "th": {
        "demo_banner_tpl": "เดโมอ้างอิง ENTIU 4.2 ({tid}) — แบรนด์ตัวอย่างและราคาประมาณการ โปรดแทนที่ด้วยข้อมูลธุรกิจของคุณ",
        "demo_title_tag": "(เดโม ENTIU)",
        "demo_meta_prefix": "เทมเพลต ENTIU 6 หน้าภาษาไทย ({industry}) — {page_label}",
        "readme_heading": "เทมเพลต HTML5 6 หน้าฉบับแปล (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "ข้อมูลเมตาการแปลภาษา",
        "readme_install_title": "การติดตั้งและเผยแพร่",
        "readme_install_body": "เปิด `index.html` ในเครื่อง หรือเผยแพร่ไปยัง Cloudflare Pages, Netlify หรือ GitHub Pages ได้ทันที",
        "readme_custom_title": "การปรับแต่งและแบบฟอร์ม",
        "readme_custom_body": "แทนที่ข้อมูลธุรกิจตัวอย่างและราคาด้วยข้อมูลของคุณ และเชื่อมต่อแบบฟอร์มกับระบบอีเมลของคุณ",
        "readme_license_title": "สัญญาอนุญาตและเครดิตภาพ",
        "readme_license_body": "ดูเงื่อนไขสัญญาอนุญาตเชิงพาณิชย์ใน `LICENSE.txt` และเครดิตภาพทั้ง 8 รายการใน `ATTRIBUTIONS.md`",
    },
}

INDUSTRY_GLOSSARIES: Dict[str, Dict[str, str]] = {
    "ar": {
        "AUTO": "السيارات وورش الصيانة", "GASTRO": "المطاعم والضيافة", "BUILD": "الهندسة والبناء",
        "HOTEL": "الفنادق والإقامة", "BEAUTY": "التجميل والعناية", "ESTATE": "العقارات",
        "PHOTO": "التصوير الفوتوغرافي والفيديو", "LAW": "القانون والاستشارات", "CLINIC": "العيادات والطب",
        "AGENCY": "الوكالات الإبداعية والتقنية", "PLUMB": "السباكة والتدفئة", "SOLAR": "الطاقة الشمسية والنظيفة",
        "BARBER": "صالونات الحلاقة", "VET": "العيادات البيطرية", "FINANCE": "المحاسبة والمالية",
        "LOGISTICS": "النقل واللوجستيات", "FITNESS": "اللياقة البدنية والنوادي", "ACADEMY": "التعليم والأكاديميات",
        "BAKERY": "المخابز والمقاهي", "EVENTS": "الفعاليات والأعراس",
    },
    "he": {
        "AUTO": "רכב ומוסכים", "GASTRO": "מסעדנות וקולינריה", "BUILD": "אדריכלות ובנייה",
        "HOTEL": "מלונאות ואירוח", "BEAUTY": "יופי וטיפוח", "ESTATE": "נדל\"ן",
        "PHOTO": "צילום ווידאו", "LAW": "משפטים וייעוץ", "CLINIC": "מרפאות ורפואה",
        "AGENCY": "סוכנויות קריאייטיב וטכנולוגיה", "PLUMB": "אינסטלציה וחימום", "SOLAR": "אנרגיה סולארית",
        "BARBER": "מספרות וטיפוח", "VET": "מרפאות וטרינריות", "FINANCE": "חשבונאות ופיננסים",
        "LOGISTICS": "הובלה ולוגיסטיקה", "FITNESS": "כושר וחדרי כושר", "ACADEMY": "חינוך והדרכה",
        "BAKERY": "מאפיות ובתי קפה", "EVENTS": "אירועים וחתונות",
    },
}

SUCCESS_MSG_MAP: Dict[str, Dict[str, str]] = {"en-gb":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nomination validated locally for Aethelgard Executive Academy (Sample).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Placement diagnostic request validated locally for LinguaBridge Studio (Sample).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling."},"en-us":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Enrollment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nomination validated locally for Aethelgard Executive Academy (Sample).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Placement diagnostic request validated locally for LinguaBridge Studio (Sample).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling."},"ar":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"طلب نشرة الإصدار التجريبي مسجل محليًا لمعهد كلارندون للغات (نموذج). قم بتوصيل نقطة نهاية القبول المباشر قبل الإطلاق.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"تم التحقق من صحة ملخص التسجيل محليًا لمعهد كلارندون للغات (نموذج). قم بتوصيل خطاف القبول المباشر على الويب قبل الإطلاق.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"تم التحقق من صحة طلب الملف التنفيذي محليًا لأكاديمية Aethelgard التنفيذية (نموذج). قم بتوصيل نقطة نهاية CRM مباشرة قبل الإطلاق.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"تم التحقق من صحة الترشيح التنفيذي محليًا لأكاديمية Aethelgard التنفيذية (نموذج).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"تم التحقق من صحة طلب تشخيص الموضع محليًا لـ LinguaBridge Studio (نموذج).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"تم التحقق من صحة فحص الموضع السريع محليًا لـ LinguaBridge Studio (نموذج). تفضل بزيارة placement-test.html للحصول على الجدولة الكاملة."},"cs":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Žádost o demo prospekt zaznamenaná lokálně pro Clarendon Language Institute (vzor). Před spuštěním připojte koncový bod živého příjmu.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Stručný zápis ověřen místně pro Clarendon Language Institute (ukázka). Před spuštěním připojte webhook živého příjmu.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Žádost o výkonnou dokumentaci ověřená místně pro Aethelgard Executive Academy (vzor). Před spuštěním připojte živý koncový bod CRM.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominace na výkonného pracovníka ověřená místně pro Aethelgard Executive Academy (ukázka).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Požadavek na diagnostiku umístění ověřen lokálně pro LinguaBridge Studio (ukázka).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Rychlá kontrola umístění ověřená lokálně pro LinguaBridge Studio (ukázka). Úplné plánování naleznete na adrese placement-test.html."},"da":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Anmodning om demoprospekt optaget lokalt for Clarendon Language Institute (prøve). Tilslut et live-admissionsslutpunkt før lancering.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Tilmeldingsoversigt valideret lokalt for Clarendon Language Institute (eksempel). Tilslut en live-admissions-webhook før lancering.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier anmodning valideret lokalt for Aethelgard Executive Academy (prøve). Tilslut et live CRM-slutpunkt før lancering.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nominering valideret lokalt for Aethelgard Executive Academy (prøve).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Anmodning om placeringsdiagnose valideret lokalt for LinguaBridge Studio (prøve).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Hurtig placeringskontrol valideret lokalt for LinguaBridge Studio (prøve). Besøg placement-test.html for fuld planlægning."},"de":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo-Prospektanforderung, lokal für das Clarendon Language Institute aufgezeichnet (Beispiel). Verbinden Sie vor dem Start einen Live-Zulassungsendpunkt.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Vor Ort validierte Anmeldeunterlagen für das Clarendon Language Institute (Beispiel). Verbinden Sie vor dem Start einen Live-Zulassungs-Webhook.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Anforderung eines Executive-Dossiers vor Ort für die Aethelgard Executive Academy validiert (Beispiel). Verbinden Sie vor dem Start einen Live-CRM-Endpunkt.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Vor Ort validierte Executive-Nominierung für die Aethelgard Executive Academy (Beispiel).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Platzierungsdiagnoseanforderung lokal für LinguaBridge Studio (Beispiel) validiert.","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Lokal validierte schnelle Platzierungsprüfung für LinguaBridge Studio (Beispiel). Für eine vollständige Planung besuchen Sie placement-test.html."},"el":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Αίτημα επίδειξης ενημερωτικού δελτίου καταγράφηκε τοπικά για το Clarendon Language Institute (Δείγμα). Συνδέστε ένα ζωντανό τελικό σημείο εισδοχής πριν από την κυκλοφορία.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Η σύνοψη εγγραφής επικυρώθηκε τοπικά για το Clarendon Language Institute (Δείγμα). Συνδέστε ένα webhook ζωντανών εισαγωγών πριν από την κυκλοφορία.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Το αίτημα εκτελεστικού φακέλου επικυρώθηκε τοπικά για την Aethelgard Executive Academy (Δείγμα). Συνδέστε ένα ζωντανό τελικό σημείο CRM πριν από την εκκίνηση.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Η υποψηφιότητα για στελέχη επικυρώθηκε τοπικά για την Aethelgard Executive Academy (Δείγμα).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Το διαγνωστικό αίτημα τοποθέτησης επικυρώθηκε τοπικά για το LinguaBridge Studio (Δείγμα).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Ο γρήγορος έλεγχος τοποθέτησης επικυρώθηκε τοπικά για το LinguaBridge Studio (Δείγμα). Επισκεφτείτε το placement-test.html για πλήρη προγραμματισμό."},"es":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitud de prospecto de demostración registrada localmente para Clarendon Language Institute (muestra). Conecte un punto final de admisiones en vivo antes del lanzamiento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumen de inscripción validado localmente para Clarendon Language Institute (muestra). Conecte un webhook de admisiones en vivo antes del lanzamiento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitud de expediente ejecutivo validada localmente para Aethelgard Executive Academy (muestra). Conecte un punto final de CRM en vivo antes del lanzamiento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominación ejecutiva validada localmente para Aethelgard Executive Academy (muestra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitud de diagnóstico de ubicación validada localmente para LinguaBridge Studio (muestra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Comprobación de ubicación rápida validada localmente para LinguaBridge Studio (muestra). Visite placement-test.html para conocer la programación completa."},"es-mx":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitud de prospecto de demostración registrada localmente para Clarendon Language Institute (muestra). Conecte un punto final de admisiones en vivo antes del lanzamiento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumen de inscripción validado localmente para Clarendon Language Institute (muestra). Conecte un webhook de admisiones en vivo antes del lanzamiento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitud de expediente ejecutivo validada localmente para Aethelgard Executive Academy (muestra). Conecte un punto final de CRM en vivo antes del lanzamiento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominación ejecutiva validada localmente para Aethelgard Executive Academy (muestra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitud de diagnóstico de ubicación validada localmente para LinguaBridge Studio (muestra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Comprobación de ubicación rápida validada localmente para LinguaBridge Studio (muestra). Visite placement-test.html para conocer la programación completa."},"fi":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Esittelyesitepyyntö tallennettu paikallisesti Clarendon Language Institutelle (näyte). Yhdistä reaaliaikainen pääsypäätepiste ennen käynnistämistä.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Ilmoittautumistiedot vahvistettu paikallisesti Clarendon Language Institutelle (näyte). Yhdistä live-haku Webhook ennen julkaisua.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive-aineistopyyntö validoitu paikallisesti Aethelgard Executive Academylle (näyte). Yhdistä toimiva CRM-päätepiste ennen käynnistämistä.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive-ehdokkuuden vahvistaminen paikallisesti Aethelgard Executive Academylle (näyte).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Sijoittelun diagnostiikkapyyntö vahvistettiin paikallisesti LinguaBridge Studiolle (näyte).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Nopea sijoittelutarkistus vahvistettu paikallisesti LinguaBridge Studiolle (näyte). Katso täydelliset aikataulut osoitteesta placement-test.html."},"fr":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demande de prospectus de démonstration enregistrée localement pour le Clarendon Language Institute (exemple). Connectez un point de terminaison d’admissions en direct avant le lancement.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Dossier d'inscription validé localement pour le Clarendon Language Institute (exemple). Connectez un webhook d'admission en direct avant le lancement.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Demande de dossier exécutif validée localement pour Aethelgard Executive Academy (exemple). Connectez un point de terminaison CRM en direct avant le lancement.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomination exécutive validée localement pour Aethelgard Executive Academy (exemple).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Demande de diagnostic de placement validée localement pour LinguaBridge Studio (exemple).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Vérification de placement rapide validée localement pour LinguaBridge Studio (exemple). Visitez placement-test.html pour la planification complète."},"fr-ca":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demande de prospectus de démonstration enregistrée localement pour le Clarendon Language Institute (exemple). Branchez un point de terminaison d’admission en direct avant le lancement.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Dossier d'inscription validé localement pour le Clarendon Language Institute (exemple). Branchez un webhook d'admission en direct avant le lancement.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Demande de dossier exécutif validée localement pour Aethelgard Executive Academy (exemple). Connectez un point de terminaison CRM en direct avant le lancement.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomination exécutive validée localement pour Aethelgard Executive Academy (exemple).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Demande de diagnostic de placement validée localement pour LinguaBridge Studio (exemple).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Vérification de placement rapide validée localement pour LinguaBridge Studio (exemple). Visitez placement-test.html pour la planification complète."},"he":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"בקשת תשקיף הדגמה נרשמה באופן מקומי עבור Clarendon Language Institute (דוגמה). חבר נקודת קצה קבלה חיה לפני ההשקה.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"תקציר הרשמה מאומת מקומית עבור Clarendon Language Institute (דוגמה). חבר חיבור אינטרנט לכניסה חי לפני ההשקה.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"בקשת תיק מנהלים מאומתת באופן מקומי עבור האקדמיה למנהלים של Aethelgard (דוגמה). חבר נקודת קצה CRM חיה לפני ההשקה.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"מועמדות למנהלים מאומתת באופן מקומי עבור האקדמיה המנהלת של Aethelgard (דוגמה).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"בקשת אבחון מיקום מאומתת באופן מקומי עבור LinguaBridge Studio (דוגמה).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"בדיקת מיקום מהירה מאומתת באופן מקומי עבור LinguaBridge Studio (דוגמה). בקר ב-placement-test.html לתזמון מלא."},"hi":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"क्लेरेंडन लैंग्वेज इंस्टीट्यूट (नमूना) के लिए स्थानीय स्तर पर डेमो प्रॉस्पेक्टस अनुरोध रिकॉर्ड किया गया। लॉन्च से पहले एक लाइव प्रवेश समापन बिंदु कनेक्ट करें।","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"क्लेरेंडन भाषा संस्थान (नमूना) के लिए स्थानीय स्तर पर मान्य नामांकन संक्षिप्त विवरण। लॉन्च से पहले एक लाइव प्रवेश वेबहुक कनेक्ट करें।","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"ऐथेलगार्ड एक्जीक्यूटिव अकादमी (नमूना) के लिए स्थानीय स्तर पर कार्यकारी डोजियर अनुरोध को मान्य किया गया। लॉन्च से पहले एक लाइव सीआरएम एंडपॉइंट कनेक्ट करें।","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"एथेलगार्ड कार्यकारी अकादमी (नमूना) के लिए स्थानीय स्तर पर कार्यकारी नामांकन मान्य।","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"लिंग्वाब्रिज स्टूडियो (नमूना) के लिए स्थानीय स्तर पर प्लेसमेंट डायग्नोस्टिक अनुरोध मान्य किया गया।","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"लिंग्वाब्रिज स्टूडियो (नमूना) के लिए स्थानीय स्तर पर मान्य त्वरित प्लेसमेंट जांच। पूर्ण शेड्यूलिंग के लिए placement-test.html पर जाएँ।"},"hu":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"A Clarendon Language Institute helyben rögzített bemutató tájékoztató kérelme (minta). Az indítás előtt csatlakoztasson egy élő felvételi végpontot.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"A Clarendon Language Institute számára helyileg érvényesített beiratkozási tájékoztató (minta). Indítás előtt csatlakoztasson egy élő felvételi webhookot.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Vezetői dokumentációkérés helyben érvényesítve az Aethelgard Executive Academy számára (minta). Indítás előtt csatlakoztasson egy élő CRM-végpontot.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Helyben érvényesített vezetői jelölés az Aethelgard Executive Academy számára (minta).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Az elhelyezésdiagnosztikai kérés helyben érvényesítve a LinguaBridge Studio számára (minta).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Gyors elhelyezés-ellenőrzés helyben érvényesítve a LinguaBridge Studio számára (minta). A teljes ütemezésért látogasson el a placement-test.html oldalra."},"id":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Permintaan prospektus demo direkam secara lokal untuk Institut Bahasa Clarendon (Contoh). Hubungkan titik akhir penerimaan langsung sebelum peluncuran.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Ringkasan pendaftaran divalidasi secara lokal untuk Clarendon Language Institute (Contoh). Hubungkan webhook penerimaan langsung sebelum peluncuran.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Permintaan berkas eksekutif divalidasi secara lokal untuk Aethelgard Executive Academy (Contoh). Hubungkan titik akhir CRM langsung sebelum peluncuran.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominasi eksekutif divalidasi secara lokal untuk Aethelgard Executive Academy (Contoh).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Permintaan diagnostik penempatan divalidasi secara lokal untuk LinguaBridge Studio (Contoh).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Pemeriksaan penempatan cepat divalidasi secara lokal untuk LinguaBridge Studio (Contoh). Kunjungi placement-test.html untuk penjadwalan penuh."},"it":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Richiesta di prospetto dimostrativo registrata localmente per il Clarendon Language Institute (esempio). Connetti un endpoint di ammissione in tempo reale prima del lancio.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Brief di iscrizione convalidato localmente per il Clarendon Language Institute (esempio). Connetti un webhook di ammissione in tempo reale prima del lancio.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Richiesta di dossier esecutivo convalidata localmente per Aethelgard Executive Academy (esempio). Connetti un endpoint CRM live prima del lancio.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomina esecutiva convalidata localmente per l'Aethelgard Executive Academy (campione).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Richiesta diagnostica di posizionamento convalidata localmente per LinguaBridge Studio (esempio).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Controllo rapido del posizionamento convalidato localmente per LinguaBridge Studio (esempio). Visita placement-test.html per la pianificazione completa."},"ja":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon Language Institute 用にローカルで記録されたデモ目論見書リクエスト (サンプル)。起動前にライブ アドミッション エンドポイントに接続します。","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon Language Institute のローカルで検証された登録概要 (サンプル)。起動前にライブアドミッション Webhook を接続します。","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy (サンプル) に関してローカルで検証されたエグゼクティブドシエリクエスト。起動前にライブ CRM エンドポイントに接続します。","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy (サンプル) の幹部候補がローカルで検証されました。","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge Studio (サンプル) に対してローカルで検証された配置診断リクエスト。","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge Studio (サンプル) のクイック配置チェックがローカルで検証されました。完全なスケジュールについては、placement-test.html にアクセスしてください。"},"ko":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon Language Institute(샘플)에 대해 현지에서 기록된 데모 안내서 요청입니다. 출시 전에 실시간 입학 엔드포인트를 연결하세요.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon Language Institute(샘플)에 대해 현지에서 검증된 등록 개요. 출시 전에 실시간 입학 웹훅을 연결하세요.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy(샘플)에 대해 현지에서 검증된 임원 서류 요청. 출시 전에 라이브 CRM 엔드포인트를 연결하세요.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy(샘플)에 대해 현지에서 검증된 임원 후보.","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge Studio(샘플)에 대해 로컬에서 검증된 배치 진단 요청입니다.","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge Studio(샘플)에 대해 로컬에서 검증된 빠른 배치 확인. 전체 일정을 보려면 placement-test.html을 방문하세요."},"nl":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo-prospectusverzoek lokaal opgenomen voor Clarendon Language Institute (voorbeeld). Verbind vóór de lancering een eindpunt voor live opnames.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Inschrijvingsoverzicht lokaal gevalideerd voor Clarendon Language Institute (voorbeeld). Sluit vóór de lancering een webhook voor live-opnamen aan.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Uitvoerend dossierverzoek lokaal gevalideerd voor Aethelgard Executive Academy (voorbeeld). Verbind vóór de lancering een live CRM-eindpunt.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive-nominatie lokaal gevalideerd voor Aethelgard Executive Academy (voorbeeld).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Diagnostisch verzoek voor plaatsing lokaal gevalideerd voor LinguaBridge Studio (voorbeeld).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Snelle plaatsingscontrole lokaal gevalideerd voor LinguaBridge Studio (voorbeeld). Ga naar placement-test.html voor de volledige planning."},"no":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Forespørsel om demoprospekt registrert lokalt for Clarendon Language Institute (eksempel). Koble til et direkte opptaksendepunkt før lansering.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Påmeldingsskjema validert lokalt for Clarendon Language Institute (eksempel). Koble til en live opptakswebhook før lansering.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier-forespørsel validert lokalt for Aethelgard Executive Academy (prøve). Koble til et live CRM-endepunkt før lansering.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Ledernominasjon validert lokalt for Aethelgard Executive Academy (eksempel).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Plasseringsdiagnoseforespørsel validert lokalt for LinguaBridge Studio (eksempel).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Rask plasseringssjekk validert lokalt for LinguaBridge Studio (prøve). Gå til placement-test.html for full planlegging."},"pl":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Żądanie prospektu demonstracyjnego zarejestrowane lokalnie dla Clarendon Language Institute (przykład). Połącz punkt końcowy przyjęć na żywo przed uruchomieniem.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Dokument rejestracyjny zatwierdzony lokalnie dla Clarendon Language Institute (przykład). Podłącz webhook przyjęć na żywo przed uruchomieniem.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Żądanie dokumentacji wykonawczej zatwierdzone lokalnie dla Akademii Wykonawczej Aethelgard (Przykład). Połącz aktywny punkt końcowy CRM przed uruchomieniem.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominacja na stanowisko dyrektora wykonawczego zatwierdzona lokalnie dla Akademii Wykonawczej Aethelgard (przykład).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Żądanie diagnostyki umiejscowienia zweryfikowane lokalnie dla LinguaBridge Studio (przykład).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Szybka kontrola rozmieszczenia sprawdzona lokalnie dla LinguaBridge Studio (przykład). Pełny harmonogram znajdziesz na stronie placement-test.html."},"pt":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Pedido de prospeto de demonstração registado localmente para Clarendon Language Institute (amostra). Ligue um endpoint de admissão ao vivo antes do lançamento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumo de candidatura validado localmente para o Clarendon Language Institute (amostra). Ligue um webhook de admissões ao vivo antes do lançamento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Pedido de dossier executivo validado localmente à Aethelgard Executive Academy (Amostra). Ligue um endpoint de CRM ativo antes do lançamento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomeação executiva validada localmente para Aethelgard Executive Academy (Amostra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Pedido de diagnóstico de posicionamento validado localmente para o LinguaBridge Studio (Amostra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Verificação rápida de posicionamento validada localmente para o LinguaBridge Studio (Amostra). Visite placement-test.html para agendamento completo."},"pt-br":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitação de prospecto de demonstração registrada localmente para Clarendon Language Institute (amostra). Conecte um endpoint de admissão ao vivo antes do lançamento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumo de inscrição validado localmente para o Clarendon Language Institute (amostra). Conecte um webhook de admissões ao vivo antes do lançamento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitação de dossiê executivo validado localmente para Aethelgard Executive Academy (Amostra). Conecte um endpoint de CRM ativo antes do lançamento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomeação executiva validada localmente para Aethelgard Executive Academy (Amostra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitação de diagnóstico de posicionamento validada localmente para LinguaBridge Studio (Amostra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Verificação rápida de posicionamento validada localmente para LinguaBridge Studio (Amostra). Visite placement-test.html para agendamento completo."},"ro":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitare de prospect demonstrativ înregistrată local pentru Clarendon Language Institute (Eșantion). Conectați un punct final de admitere live înainte de lansare.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Rezumat de înscriere validat la nivel local pentru Clarendon Language Institute (Eșantion). Conectați un webhook de admitere live înainte de lansare.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitare dosar executiv validată local pentru Aethelgard Executive Academy (Eșantion). Conectați un punct final CRM live înainte de lansare.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominalizare executiv validată la nivel local pentru Aethelgard Executive Academy (Eșantion).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitare de diagnostic de plasare validată local pentru LinguaBridge Studio (Eșantion).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Verificare rapidă a plasării validată local pentru LinguaBridge Studio (Eșantion). Accesați placement-test.html pentru o programare completă."},"ru":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Запрос на демонстрационный проспект, записанный локально для Института языка Кларендон (образец). Подключите действующую конечную точку приема до запуска.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Заявление о зачислении в Институт языка Кларендон, утвержденное на местном уровне (образец). Перед запуском подключите веб-перехватчик для приема в режиме реального времени.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Запрос исполнительного досье подтвержден на местном уровне для Executive Academy Aethelgard (образец). Подключите действующую конечную точку CRM перед запуском.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Номинация на должность руководителя утверждена на местном уровне для Executive Academy Aethelgard (образец).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Запрос на диагностику места размещения проверен локально для LinguaBridge Studio (пример).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Быстрая проверка размещения, проверенная локально для LinguaBridge Studio (образец). Посетите placement-test.html для получения полного расписания."},"sk":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Žiadosť o demo prospekt zaznamenaná lokálne pre Clarendon Language Institute (vzor). Pred spustením pripojte koncový bod živého prijímania.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Stručný popis zápisu potvrdený lokálne pre Clarendon Language Institute (vzor). Pred spustením pripojte živý vstupný webhook.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Žiadosť o výkonnú dokumentáciu overená lokálne pre Aethelgard Executive Academy (vzor). Pred spustením pripojte živý koncový bod CRM.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Výkonná nominácia potvrdená lokálne pre Aethelgard Executive Academy (vzor).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Požiadavka na diagnostiku umiestnenia overená lokálne pre LinguaBridge Studio (vzor).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Rýchla kontrola umiestnenia overená lokálne pre LinguaBridge Studio (vzor). Úplné plánovanie nájdete na stránke placement-test.html."},"sv":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Begäran om demoprospekt inspelad lokalt för Clarendon Language Institute (prov). Anslut en slutpunkt för live-antagning före lansering.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Anmälan valideras lokalt för Clarendon Language Institute (exempel). Anslut en live antagningswebhook före lansering.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Begäran om verkställande underlag validerad lokalt för Aethelgard Executive Academy (prov). Anslut en live CRM-slutpunkt före lansering.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nominering validerad lokalt för Aethelgard Executive Academy (prov).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Begäran om placeringsdiagnostik validerad lokalt för LinguaBridge Studio (exempel).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Snabb placeringskontroll validerad lokalt för LinguaBridge Studio (prov). Besök placement-test.html för fullständig schemaläggning."},"th":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"คำขอหนังสือชี้ชวนสาธิตที่บันทึกไว้ในเครื่องสำหรับ Clarendon Language Institute (ตัวอย่าง) เชื่อมต่อจุดสิ้นสุดการรับเข้าเรียนแบบสดก่อนที่จะเปิดตัว","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"ข้อมูลสรุปการลงทะเบียนได้รับการตรวจสอบภายในท้องถิ่นสำหรับ Clarendon Language Institute (ตัวอย่าง) เชื่อมต่อเว็บฮุคการรับเข้าเรียนแบบสดก่อนเปิดตัว","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"คำขอเอกสารผู้บริหารได้รับการตรวจสอบภายในเครื่องสำหรับ Aethelgard Executive Academy (ตัวอย่าง) เชื่อมต่อตำแหน่งข้อมูล CRM แบบสดก่อนเปิดตัว","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"การเสนอชื่อผู้บริหารได้รับการตรวจสอบแล้วในท้องถิ่นสำหรับ Aethelgard Executive Academy (ตัวอย่าง)","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"คำขอวินิจฉัยตำแหน่งที่ได้รับการตรวจสอบภายในเครื่องสำหรับ LinguaBridge Studio (ตัวอย่าง)","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"การตรวจสอบตำแหน่งอย่างรวดเร็วได้รับการตรวจสอบภายในเครื่องสำหรับ LinguaBridge Studio (ตัวอย่าง) ไปที่ placement-test.html เพื่อดูกำหนดการทั้งหมด"},"tr":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon Dil Enstitüsü için yerel olarak kaydedilen demo broşür talebi (Örnek). Lansmandan önce canlı bir kabul uç noktasına bağlanın.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon Dil Enstitüsü için yerel olarak doğrulanmış kayıt özeti (Örnek). Lansmandan önce canlı bir kabul web kancası bağlayın.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy için yerel olarak doğrulanmış yönetici dosyası talebi (Örnek). Lansmandan önce canlı bir CRM uç noktası bağlayın.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy (Örnek) için yerel olarak doğrulanan yönetici adaylığı.","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge Studio (Örnek) için yerel olarak doğrulanan yerleşim teşhis isteği.","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge Studio (Örnek) için yerel olarak doğrulanan hızlı yerleştirme kontrolü. Tam planlama için placement-test.html adresini ziyaret edin."},"uk":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Запит на демонстраційний проспект, записаний локально для Clarendon Language Institute (зразок). Перед запуском підключіть живу кінцеву точку доступу.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Заява про реєстрацію, перевірена на місці для Clarendon Language Institute (зразок). Перед запуском підключіть живий вебхук вступу.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Запит виконавчого досьє перевірено на місцевому рівні для Aethelgard Executive Academy (зразок). Перед запуском підключіть живу кінцеву точку CRM.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Номінація керівника, затверджена на місцевому рівні для Академії керівників Aethelgard (зразок).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Запит на діагностику розміщення перевірено локально для LinguaBridge Studio (зразок).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Швидка перевірка розміщення перевірена локально для LinguaBridge Studio (зразок). Відвідайте placement-test.html для повного планування."},"vi":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Yêu cầu bản cáo bạch demo được ghi lại cục bộ cho Học viện Ngôn ngữ Clarendon (Mẫu). Kết nối điểm cuối tuyển sinh trực tiếp trước khi ra mắt.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Bản tóm tắt đăng ký được xác nhận tại địa phương cho Học viện Ngôn ngữ Clarendon (Mẫu). Kết nối webhook tuyển sinh trực tiếp trước khi ra mắt.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Yêu cầu hồ sơ điều hành được xác thực cục bộ cho Học viện điều hành Aethelgard (Mẫu). Kết nối điểm cuối CRM trực tiếp trước khi khởi chạy.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Đề cử điều hành được xác thực tại địa phương cho Học viện điều hành Aethelgard (Mẫu).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Yêu cầu chẩn đoán vị trí được xác thực cục bộ cho LinguaBridge Studio (Mẫu).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Kiểm tra vị trí nhanh được xác thực cục bộ cho LinguaBridge Studio (Mẫu). Hãy truy cập vào placement-test.html để biết lịch trình đầy đủ."},"zh-cn":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"克拉伦登语言学院本地录制的演示招股说明书请求（样本）。在启动之前连接实时招生端点。","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"克拉伦登语言学院的注册简介（样本）已在当地验证。在启动前连接实时招生 Webhook。","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy 本地验证的高管档案请求（样本）。在启动前连接实时 CRM 端点。","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy 的高管提名在当地经过验证（样本）。","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"针对 LinguaBridge Studio（示例）进行本地验证的放置诊断请求。","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"针对 LinguaBridge Studio（示例）进行本地验证的快速放置检查。请访问placement-test.html 了解完整的安排。"},"zh-tw":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon 語言學院（範例）的示範招生簡章請求已在本地記錄。啟動前請連接實時招生端點。","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon 語言學院（範例）的入學簡報已在本地驗證。啟動前請連接實時招生網路掛勾。","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard 高級管理學院（範例）的行政檔案請求已在本地驗證。啟動前請連接實時 CRM 端點。","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard 高級管理學院（範例）的行政提名已在本地驗證。","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge 工作室（範例）的職位診斷請求已在本地驗證。","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge 工作室（範例）的快速職位檢查已在本地驗證。請訪問 placement-test.html 以進行完整排程。"}}

TEMPLATE_I18N_SCRIPT_RX = re.compile(
    r"""\s*<script\b[^>]*\bsrc\s*=\s*["'][^"']*template-i18n\.js[^"']*["'][^>]*>\s*</script>""",
    re.I,
)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def normalize_locale_code(raw: str) -> str:
    c = (raw or "").strip().lower().replace("_", "-")
    if c in CANONICAL_LOCALE_META:
        return c
    if c in ALIASES:
        return ALIASES[c]
    base = c.split("-")[0]
    if base in CANONICAL_LOCALE_META:
        return base
    if base in ALIASES:
        return ALIASES[base]
    supported = ", ".join(ALL_34_CANONICAL)
    raise ValueError(f"Unsupported locale {raw!r}. Supported: {supported}")


def load_locale_entry(locale_arg: str) -> dict:
    canon = normalize_locale_code(locale_arg)
    meta = dict(CANONICAL_LOCALE_META[canon])
    if LOCALES_MANIFEST_PATH.is_file():
        manifest = json.loads(LOCALES_MANIFEST_PATH.read_text(encoding="utf-8"))
        for entry in manifest.get("locales", []):
            ecode = entry.get("code", "").lower()
            resolved = ALIASES.get(ecode, ecode)
            if resolved == canon or entry.get("bcp47", "").lower() == canon:
                merged = dict(entry)
                merged["code"] = canon
                if not merged.get("fontUrl") and meta.get("fontUrl"):
                    merged["fontUrl"] = meta["fontUrl"]
                return merged
    return meta


def load_locale_dictionary(locale_entry: dict) -> Tuple[Dict[str, str], Optional[Path]]:
    code = locale_entry["code"].lower()
    base_lang = code.split("-")[0]

    merged: Dict[str, str] = dict(DEFAULT_EN_GLOSSARY)
    if code in SUCCESS_MSG_MAP:
        merged.update(SUCCESS_MSG_MAP[code])
    if base_lang in LOCALE_GLOSSARIES:
        merged.update(LOCALE_GLOSSARIES[base_lang])
    if code in LOCALE_GLOSSARIES:
        merged.update(LOCALE_GLOSSARIES[code])

    # Load storefront locales/<code_or_legacy>.json for industry labels ind_*
    loaded_json_path: Optional[Path] = None
    json_cands = [LOCALES_DIR / f"{code}.json"]
    if code in CANONICAL_TO_LEGACY:
        json_cands.append(LOCALES_DIR / f"{CANONICAL_TO_LEGACY[code]}.json")
    for locale_json_path in json_cands:
        if locale_json_path.is_file():
            loaded_json_path = locale_json_path
            loc_json = json.loads(locale_json_path.read_text(encoding="utf-8"))
            for k, v in loc_json.items():
                if k.startswith("ind_"):
                    merged[k] = str(v)
            break

    ind_map = INDUSTRY_GLOSSARIES.get(code) or INDUSTRY_GLOSSARIES.get(base_lang) or {}
    for ind_code, label in ind_map.items():
        merged.setdefault(f"ind_{ind_code}", label)

    # Load full 10,688-string template pack (canonical or legacy fallback)
    tpl_src_path = LOCALES_DIR / "templates" / "source.json"
    tpl_cands = [LOCALES_DIR / "templates" / f"{code}.json"]
    if code in CANONICAL_TO_LEGACY:
        tpl_cands.append(LOCALES_DIR / "templates" / f"{CANONICAL_TO_LEGACY[code]}.json")
    tpl_tgt_path = next((p for p in tpl_cands if p.is_file()), None)

    if tpl_src_path.is_file() and tpl_tgt_path is not None:
        src_arr = json.loads(tpl_src_path.read_text(encoding="utf-8"))
        tgt_arr = json.loads(tpl_tgt_path.read_text(encoding="utf-8"))
        if isinstance(src_arr, list) and isinstance(tgt_arr, list):
            for s_item, t_item in zip(src_arr, tgt_arr):
                if isinstance(s_item, str) and isinstance(t_item, str) and s_item.strip() and t_item.strip():
                    merged[s_item] = t_item
                    ns = norm(s_item)
                    if ns:
                        merged[ns] = t_item
        loaded_json_path = tpl_tgt_path

    return merged, loaded_json_path


def industry_code_from_tid(tid: str) -> str:
    parts = tid.split("-")
    return parts[1] if len(parts) >= 3 else "GENERAL"


def _rewrite_starttag_attrs(
    raw_tag: str,
    attrs: List[Tuple[str, Optional[str]]],
    glossary: Dict[str, str],
    stats: Dict[str, int],
) -> str:
    """Update translatable attributes (placeholder, aria-label, title, data-success-msg) inside raw_tag."""
    out = raw_tag
    target_attrs = {"placeholder", "aria-label", "title", "data-success-msg"}
    for attr_name, attr_val in attrs:
        if not attr_val or attr_name.lower() not in target_attrs:
            continue
        nv = norm(attr_val)
        tr = glossary.get(attr_val) or glossary.get(nv)
        if not tr or tr == attr_val:
            continue
        esc_tr = html.escape(tr, quote=True)
        # Replace exact double- or single-quoted attribute value in raw_tag
        rx = re.compile(
            rf"""(\b{re.escape(attr_name)}\s*=\s*)(?:"[^"]*"|'[^']*')""",
            re.I,
        )
        new_out, n = rx.subn(lambda m: f'{m.group(1)}"{esc_tr}"', out, count=1)
        if n > 0:
            out = new_out
            if attr_name.lower() == "placeholder":
                stats["placeholder_translations"] += 1
            else:
                stats["attr_translations"] += 1
    return out


class LocalizingHTMLRewriter(HTMLParser):
    """HTMLParser token rewriter matching VisibleTextExtractor & js/template-i18n.js."""

    def __init__(self, glossary: Dict[str, str], skip_text_translation: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.glossary = glossary
        self.skip_text_translation = skip_text_translation
        self.out: List[str] = []
        self.skip_stack: List[str] = []
        self.in_title = False
        self.title_chunks: List[str] = []
        self.stats = {
            "tag_translations": 0,
            "placeholder_translations": 0,
            "attr_translations": 0,
            "banner_translated": 0,
        }

    def handle_decl(self, decl: str) -> None:
        self.out.append(f"<!{decl}>")

    def handle_comment(self, data: str) -> None:
        self.out.append(f"<!--{data}-->")

    def handle_pi(self, data: str) -> None:
        self.out.append(f"<?{data}>")

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        raw = self.get_starttag_text() or f"<{tag}>"
        if t in ("script", "style", "noscript", "svg", "template"):
            self.skip_stack.append(t)
            self.out.append(raw)
            return
        if t == "title" and not self.skip_stack:
            self.in_title = True
            self.title_chunks = []
            self.out.append(raw)
            return
        if not self.skip_stack and not self.skip_text_translation:
            raw = _rewrite_starttag_attrs(raw, attrs, self.glossary, self.stats)
        self.out.append(raw)

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        raw = self.get_starttag_text() or f"<{tag} />"
        if not self.skip_stack and not self.skip_text_translation:
            raw = _rewrite_starttag_attrs(raw, attrs, self.glossary, self.stats)
        self.out.append(raw)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self.skip_stack and self.skip_stack[-1] == t:
            self.skip_stack.pop()
            self.out.append(f"</{tag}>")
            return
        if t == "title" and self.in_title:
            self.in_title = False
            orig_title = "".join(self.title_chunks)
            nt = norm(orig_title)
            if not self.skip_text_translation:
                tr = self.glossary.get(orig_title) or self.glossary.get(nt)
                if tr:
                    self.out.append(html.escape(tr, quote=False))
                    self.stats["tag_translations"] += 1
                else:
                    self.out.append(html.escape(orig_title, quote=False))
            else:
                self.out.append(html.escape(orig_title, quote=False))
            self.out.append(f"</{tag}>")
            return
        self.out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_chunks.append(data)
            return
        if self.skip_stack:
            self.out.append(data)
            return
        if self.skip_text_translation or not data.strip():
            self.out.append(html.escape(data, quote=False))
            return
        key = norm(data)
        tr = self.glossary.get(data) or self.glossary.get(key)
        if tr and tr != key:
            lead = data[: len(data) - len(data.lstrip())]
            trail = data[len(data.rstrip()) :]
            self.out.append(f"{lead}{html.escape(tr, quote=False)}{trail}")
            self.stats["tag_translations"] += 1
        else:
            self.out.append(html.escape(data, quote=False))


def localize_html_page(
    html_text: str,
    page_name: str,
    tid: str,
    manifest: dict,
    locale_entry: dict,
    glossary: Dict[str, str],
) -> Tuple[str, Dict[str, int]]:
    bcp47 = locale_entry["bcp47"]
    direction = locale_entry.get("dir", "ltr")
    font_url = locale_entry.get("fontUrl", "")
    code = locale_entry["code"].lower()
    ind_code = industry_code_from_tid(tid)
    localized_industry = glossary.get(f"ind_{ind_code}", manifest.get("industry", ind_code))

    # 1. Strip external template-i18n.js runtime script (zero ../../../ dependency in standalone output)
    out = TEMPLATE_I18N_SCRIPT_RX.sub("", html_text)

    # 2. Update <html lang="..." dir="...">
    if re.search(r"<html\b[^>]*>", out, re.I):
        def _html_tag(m: re.Match[str]) -> str:
            tag = m.group(0)
            if re.search(r'\blang\s*=', tag, re.I):
                tag = re.sub(r'\blang\s*=\s*["\'][^"\']*["\']', f'lang="{bcp47}"', tag, flags=re.I)
            else:
                tag = tag[:-1] + f' lang="{bcp47}">'
            if re.search(r'\bdir\s*=', tag, re.I):
                tag = re.sub(r'\bdir\s*=\s*["\'][^"\']*["\']', f'dir="{direction}"', tag, flags=re.I)
            else:
                tag = tag[:-1] + f' dir="{direction}">'
            return tag

        out = re.sub(r"<html\b[^>]*>", _html_tag, out, count=1, flags=re.I)

    # 3. Inject script Google Font & enhanced RTL CSS matching css/rtl.css
    head_injections: List[str] = []
    if font_url and font_url not in out:
        head_injections.append(f'  <link rel="stylesheet" href="{font_url}" />')
    if direction == "rtl" and 'data-entiu-rtl="true"' not in out:
        script_font = "'Noto Sans Arabic'" if code == "ar" else "'Noto Sans Hebrew'"
        head_injections.append(
            '  <style data-entiu-rtl="true">\n'
            f'    html[dir="rtl"] body {{ font-family: {script_font}, system-ui, sans-serif; direction: rtl; text-align: right; }}\n'
            f'    html[dir="rtl"] .f-disp {{ font-family: {script_font}, system-ui, sans-serif; }}\n'
            '    html[dir="rtl"] .skip-link, html[dir="rtl"] .skip-to-main, html[dir="rtl"] .skip-main { left: auto !important; right: -9999px !important; }\n'
            '    html[dir="rtl"] .skip-link:focus, html[dir="rtl"] .skip-to-main:focus, html[dir="rtl"] .skip-main:focus { left: auto !important; right: 1rem !important; }\n'
            '    html[dir="rtl"] table th, html[dir="rtl"] table td, html[dir="rtl"] .text-left { text-align: right !important; }\n'
            '    html[dir="rtl"] input[type="email"], html[dir="rtl"] input[type="tel"], html[dir="rtl"] input[type="url"], '
            'html[dir="rtl"] .f-mono, html[dir="rtl"] .font-mono, html[dir="rtl"] code, '
            'html[dir="rtl"] a[href^="mailto:"], html[dir="rtl"] a[href^="tel:"], html[dir="rtl"] .ltr-keep { direction: ltr; unicode-bidi: isolate; }\n'
            '    html[dir="rtl"] input[type="email"], html[dir="rtl"] input[type="tel"], html[dir="rtl"] input[type="url"] { text-align: left; }\n'
            "  </style>"
        )
    if 'data-entiu-wrap="true"' not in out:
        head_injections.append(
            '  <style data-entiu-wrap="true">\n'
            '    @media (max-width: 1023px) {\n'
            '      main h1, main h2, main h3, main h4, main h5, main h6,\n'
            '      main p, main li, main span, main label, main td, main th, main dt, main dd,\n'
            '      main figcaption, main blockquote, main div, header h1, header div, footer div, footer p, footer a {\n'
            '        overflow-wrap: anywhere;\n'
            '      }\n'
            '      .grid > *, .flex:not(nav) > *:not(.shrink-0):not(.whitespace-nowrap) {\n'
            '        min-width: 0;\n'
            '      }\n'
            '    }\n'
            '  </style>'
        )
    if head_injections:
        inject_block = "\n".join(head_injections) + "\n</head>"
        out = re.sub(r"</head>", inject_block, out, count=1, flags=re.I)

    # 4. Run full HTMLParser DOM & attribute translation (1:1 with VisibleTextExtractor + template-i18n.js)
    rewriter = LocalizingHTMLRewriter(glossary, skip_text_translation=(code == "en-gb"))
    rewriter.feed(out)
    rewriter.close()
    out = "".join(rewriter.out)
    stats = rewriter.stats

    # 5. Localize <meta name="description"> cleanly (unless en-gb)
    if code != "en-gb":
        m_title = re.search(r"<title>(.*?)</title>", out, re.S | re.I)
        page_label = page_name.replace(".html", "").replace("-", " ").title()
        if m_title:
            cur_title = html.unescape(m_title.group(1)).strip()
            page_label = cur_title.split("—")[0].strip() if "—" in cur_title else cur_title
        localized_meta_desc = glossary["demo_meta_prefix"].format(
            industry=localized_industry,
            page_label=page_label,
        )
        out = re.sub(
            r'<meta\s+name=["\']description["\']\s+content=["\'][^"\']*["\']\s*/?>',
            f'<meta name="description" content="{html.escape(localized_meta_desc, quote=True)}" />',
            out,
            count=1,
            flags=re.I,
        )

    # 6. Translate inline JS validation literals if present
    if code != "en-gb":
        for literal in (
            "Demo request validated (connect form backend on deployment).",
        ):
            if literal in glossary and literal in out:
                out = out.replace(literal, glossary[literal])
                stats["tag_translations"] += 1

    return out, stats


def build_localized_readme(
    tid: str,
    manifest: dict,
    locale_entry: dict,
    glossary: Dict[str, str],
) -> str:
    ind_code = industry_code_from_tid(tid)
    localized_industry = glossary.get(f"ind_{ind_code}", manifest.get("industry", ind_code))
    pages = manifest.get("pages", [])

    return (
        f"# {tid} ({locale_entry['bcp47']}) — {manifest.get('demo_brand', tid)}\n\n"
        f"**{glossary['readme_heading']}**\n\n"
        f"## {glossary['readme_meta_title']}\n\n"
        f"- **Base Template ID:** `{tid}`\n"
        f"- **Locale:** `{locale_entry['code']}` (`{locale_entry['bcp47']}` — {locale_entry['name']})\n"
        f"- **Text Direction:** `{locale_entry['dir']}`\n"
        f"- **Industry:** {localized_industry}\n"
        f"- **Included Pages ({len(pages)}):** {', '.join(f'`{p}`' for p in pages)}\n"
        f"- **Catalog Count Policy:** Localized derivative copy (`counts_as_new_layout: false`; does not inflate ENTIU's 60 unique templates or duplicate image assets).\n\n"
        f"## {glossary['readme_install_title']}\n\n"
        f"{glossary['readme_install_body']}\n\n"
        f"## {glossary['readme_custom_title']}\n\n"
        f"{glossary['readme_custom_body']}\n\n"
        f"## {glossary['readme_license_title']}\n\n"
        f"{glossary['readme_license_body']}\n"
    )


def link_or_reference_assets(src_assets: Path, dst_assets: Path) -> Tuple[int, str]:
    """Attach local assets/ without duplicating bytes on disk (hardlink on same volume, fallback copy)."""
    if not src_assets.is_dir():
        return 0, "remote_cdn"
    dst_assets.mkdir(parents=True, exist_ok=True)
    count = 0
    mode_used = "hardlink"
    for item in sorted(src_assets.iterdir()):
        if not item.is_file():
            continue
        target = dst_assets / item.name
        if target.exists():
            target.unlink()
        try:
            os.link(item, target)
        except OSError:
            shutil.copy2(item, target)
            mode_used = "copy_fallback"
        count += 1
    return count, mode_used


def verify_localized_output(
    out_dir: Path,
    tid: str,
    locale_entry: dict,
    expected_pages: Sequence[str],
    page_stats: Optional[Dict[str, Dict[str, int]]] = None,
) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    bcp47 = locale_entry["bcp47"]
    expected_dir = locale_entry["dir"]
    code = locale_entry["code"].lower()

    html_files = sorted(p.name for p in out_dir.glob("*.html"))
    if len(html_files) != 6 or sorted(expected_pages) != html_files:
        errors.append(f"Expected 6 pages {sorted(expected_pages)}, found {html_files}")

    for page in html_files:
        text = (out_dir / page).read_text(encoding="utf-8", errors="replace")
        if f'lang="{bcp47}"' not in text:
            errors.append(f"{page}: missing lang=\"{bcp47}\"")
        if f'dir="{expected_dir}"' not in text:
            errors.append(f"{page}: missing dir=\"{expected_dir}\"")
        if expected_dir == "rtl" and 'data-entiu-rtl="true"' not in text:
            errors.append(f"{page}: missing RTL style rules")
        if 'data-entiu-wrap="true"' not in text:
            errors.append(f"{page}: missing responsive wrap style rules")
        if "template-i18n.js" in text or "../../../" in text:
            errors.append(f"{page}: residual external template-i18n.js / ../../../ reference")
        # Verify internal .html links resolve inside output directory
        for href in re.findall(r'href="([^"]+\.html)"', text, re.I):
            if href.startswith(("http://", "https://")):
                continue
            if not (out_dir / href).is_file():
                errors.append(f"{page}: broken local link {href}")

    if not code.startswith("en-") and page_stats:
        total_hits = sum(
            s.get("tag_translations", 0) + s.get("placeholder_translations", 0) + s.get("attr_translations", 0)
            for s in page_stats.values()
        )
        if total_hits < 60:
            errors.append(f"Low translation coverage for {code}: only {total_hits} DOM/attr replacements")

    for doc_name in ("LICENSE.txt", "ATTRIBUTIONS.md"):
        if not (out_dir / doc_name).is_file():
            errors.append(f"Missing {doc_name}")

    manifest_path = out_dir / "manifest.json"
    if not manifest_path.is_file():
        errors.append("Missing manifest.json")
    else:
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        loc = m.get("localization", {})
        if loc.get("base_template_id") != tid or loc.get("locale") != locale_entry["code"] or loc.get("dir") != expected_dir:
            errors.append("manifest.json localization block mismatch")
        if loc.get("counts_as_new_layout") is not False:
            errors.append("manifest.json localization.counts_as_new_layout must be false")

    readme_path = out_dir / "README.md"
    if not readme_path.is_file() or tid not in readme_path.read_text(encoding="utf-8"):
        errors.append("Missing or invalid localized README.md")

    return len(errors) == 0, errors


def localize_template(tid: str, locale_code: str, out_dir: Path) -> Tuple[bool, dict]:
    src_dir = V4_DIR / tid
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Template not found: {src_dir}")

    locale_entry = load_locale_entry(locale_code)
    glossary, locale_json_used = load_locale_dictionary(locale_entry)
    manifest = json.loads((src_dir / "manifest.json").read_text(encoding="utf-8"))
    pages: List[str] = list(manifest["pages"])

    if out_dir.exists():
        for attempt in range(5):
            try:
                shutil.rmtree(out_dir)
                break
            except (PermissionError, OSError):
                if attempt == 4:
                    raise
                time.sleep(0.1 * (attempt + 1))
    out_dir.mkdir(parents=True, exist_ok=True)

    page_stats: Dict[str, Dict[str, int]] = {}
    for page in pages:
        raw_html = (src_dir / page).read_text(encoding="utf-8", errors="replace")
        loc_html, st = localize_html_page(raw_html, page, tid, manifest, locale_entry, glossary)
        (out_dir / page).write_text(loc_html, encoding="utf-8", newline="\n")
        page_stats[page] = st

    assets_count, assets_mode = link_or_reference_assets(src_dir / "assets", out_dir / "assets")

    for doc_name in ("LICENSE.txt", "ATTRIBUTIONS.md"):
        src_doc = src_dir / doc_name
        if src_doc.is_file():
            shutil.copy2(src_doc, out_dir / doc_name)

    readme_text = build_localized_readme(tid, manifest, locale_entry, glossary)
    (out_dir / "README.md").write_text(readme_text, encoding="utf-8", newline="\n")

    loc_manifest = dict(manifest)
    loc_manifest["localization"] = {
        "base_template_id": tid,
        "locale": locale_entry["code"],
        "bcp47": locale_entry["bcp47"],
        "dir": locale_entry["dir"],
        "assets_mode": assets_mode,
        "counts_as_new_layout": False,
        "locale_json_source": locale_json_used.relative_to(ROOT).as_posix() if locale_json_used else "built_in_glossary",
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(loc_manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    ok, errors = verify_localized_output(out_dir, tid, locale_entry, pages, page_stats=page_stats)
    summary = {
        "ok": ok,
        "template_id": tid,
        "locale": locale_entry["code"],
        "bcp47": locale_entry["bcp47"],
        "dir": locale_entry["dir"],
        "out_dir": str(out_dir),
        "pages_verified": len(pages),
        "assets_count": assets_count,
        "assets_mode": assets_mode,
        "locale_json_source": loc_manifest["localization"]["locale_json_source"],
        "page_stats": page_stats,
        "errors": errors,
    }
    return ok, summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="ENTIU GLOBAL 4.2 scalable 6-page template localization CLI.")
    parser.add_argument("--template", required=True, help="V4 template ID (e.g., ENTIU-AUTO-001)")
    parser.add_argument("--locale", required=True, help="Target locale code or alias (e.g., pl, fr, fr-fr, ar, he, en-us)")
    parser.add_argument("--out", required=True, help="Output directory for the localized 6-page template")
    parser.add_argument("--json", action="store_true", help="Print JSON verification summary")
    args = parser.parse_args(argv)

    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path

    ok, summary = localize_template(args.template, args.locale, out_path)

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        total_tags = sum(s["tag_translations"] for s in summary["page_stats"].values())
        total_ph = sum(s["placeholder_translations"] for s in summary["page_stats"].values())
        total_attr = sum(s.get("attr_translations", 0) for s in summary["page_stats"].values())
        print(
            f"[LOCALIZE] template={summary['template_id']} locale={summary['locale']} ({summary['bcp47']}, dir={summary['dir']}) "
            f"pages={summary['pages_verified']}/6 assets_mode={summary['assets_mode']} "
            f"dom_hits={total_tags} placeholders={total_ph} attrs={total_attr}"
        )
        if summary["errors"]:
            for e in summary["errors"]:
                print(f"[ERROR] {e}", file=sys.stderr)
        print(f"[SUMMARY] {'PASS' if ok else 'FAIL'} -> {out_path}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
