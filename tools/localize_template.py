#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Scalable V4 Template Localization Pipeline.

Produces a verified 6-page localized copy of any of the 60 V4 templates in
``templates/v4/ENTIU-*`` for any of the 34 locales defined in
``locales/manifest.json`` without duplicating image assets or inflating the
catalog's 60 unique layout count.

Translates:
  - HTML ``<html lang="..." dir="...">`` (automatic ``dir="rtl"`` for ``ar``/``he``)
  - Non-Latin Google Font injection & RTL CSS support from ``locales/manifest.json``
  - ``<title>`` and ``<meta name="description">``
  - Demo disclaimer banner
  - Navigation chrome & footer section chrome
  - Form labels, placeholders, select options, submit CTAs, and validation text
  - Localized ``README.md`` and localization-annotated ``manifest.json``
    (explicitly recording ``counts_as_new_layout: false``)

Usage:
    python tools/localize_template.py --template ENTIU-AUTO-001 --locale pl --out dist/localized/ENTIU-AUTO-001-pl
    python tools/localize_template.py --template ENTIU-AUTO-001 --locale ar --out dist/localized/ENTIU-AUTO-001-ar
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import sys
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

# Built-in template UI chrome, form, and industry glossaries (supplementing locales/<locale>.json)
LOCALE_GLOSSARIES: Dict[str, Dict[str, str]] = {
    "pl": {
        "demo_banner_tpl": "Demo referencyjne ENTIU 4.2 ({tid}) — Przykładowa marka i orientacyjny cennik. Zastąp danymi swojej firmy.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Zlokalizowany 6-stronicowy szablon ENTIU ({industry}) — {page_label}.",
        # Navigation & common chrome
        "Overview": "Przegląd",
        "Home": "Start",
        "Workshop": "Warsztat",
        "About": "O nas",
        "About Us": "O nas",
        "Services": "Usługi",
        "Diagnostics": "Diagnostyka",
        "Pricing": "Cennik",
        "Rates": "Cennik",
        "Menu": "Menu",
        "Gallery": "Galeria",
        "Portfolio": "Realizacje",
        "Projects": "Projekty",
        "Team": "Zespół",
        "Rooms": "Pokoje",
        "Treatments": "Zabiegi",
        "Listings": "Oferty",
        "Cases": "Sprawy",
        "Courses": "Kursy",
        "Classes": "Zajęcia",
        "Book Bay": "Rezerwacja",
        "Booking": "Rezerwacja",
        "Book Now": "Zarezerwuj",
        "Contact": "Kontakt",
        "Reserve Bay →": "Zarezerwuj stanowisko →",
        "Book Workshop Bay →": "Zarezerwuj termin w warsztacie →",
        "Explore Services": "Poznaj usługi",
        "View Sample Pricing →": "Zobacz przykładowy cennik →",
        "Read technical scope →": "Zobacz zakres techniczny →",
        "Inspect diagnostics lab →": "Poznaj pracownię diagnostyki →",
        # Page titles
        "Precision Vehicle Engineering": "Precyzyjna inżynieria pojazdów",
        "About Our Workshop": "O naszym warsztacie",
        "Workshop Services": "Usługi warsztatowe",
        "OEM Diagnostics Lab": "Pracownia diagnostyki OEM",
        "Guide Pricing": "Przykładowy cennik",
        "Book a Workshop Bay": "Zarezerwuj stanowisko serwisowe",
        # Footer headings & labels
        "Pages": "Podstrony",
        "Workshop Hours": "Godziny otwarcia",
        "Opening Hours": "Godziny otwarcia",
        "Template Metadata": "Metadane szablonu",
        "All photos exclusive to this template.": "Zero powtórzeń zdjęć w katalogu ENTIU (szczegóły w ATTRIBUTIONS.md).",
        "Mon–Fri:": "Pon–Pt:",
        "Saturday:": "Sobota:",
        "Phone (Sample):": "Telefon (przykład):",
        # Forms
        "Schedule Your Vehicle": "Umów wizytę pojazdu",
        "Interactive demo form — connect to your preferred email endpoint or booking backend upon launch.": "Interaktywny formularz demo — podłącz własny endpoint e-mail lub system rezerwacji przy publikacji.",
        "Full Name": "Imię i nazwisko",
        "Email": "Adres e-mail",
        "Email Address": "Adres e-mail",
        "Phone": "Telefon",
        "Phone Number": "Numer telefonu",
        "Vehicle Make & Model": "Marka i model pojazdu",
        "Service Type": "Rodzaj usługi",
        "Symptoms / Notes": "Objawy / uwagi",
        "Message": "Wiadomość",
        "Preferred Date": "Preferowany termin",
        "Diagnostics Lab": "Pracownia diagnostyki",
        "Interim / Major Service": "Przegląd okresowy / pełny",
        "Brakes & Suspension": "Hamulce i zawieszenie",
        "Request Bay Slot →": "Wyślij prośbę o termin →",
        "Send Enquiry": "Wyślij zapytanie",
        "Submit": "Wyślij",
        "Alex Mercer": "Jan Kowalski",
        "name@example.com": "kontakt@twojafirma.pl",
        "e.g. BMW M340i (2022)": "np. BMW M340i (2022)",
        "Describe your service requirements...": "Opisz zakres potrzebnego serwisu lub objawy...",
        "Demo request validated (connect form backend on deployment).": "Zgłoszenie demo zweryfikowane (podłącz backend formularza przy wdrożeniu).",
        # README sections
        "readme_heading": "Zlokalizowany 6-stronicowy szablon HTML5 (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadane lokalizacji",
        "readme_install_title": "Instalacja i publikacja",
        "readme_install_body": "Otwórz `index.html` lokalnie lub opublikuj katalog bezpośrednio na Cloudflare Pages, Netlify, GitHub Pages albo dowolnym hostingu statycznym (0 zł/mies.).",
        "readme_custom_title": "Personalizacja i formularze",
        "readme_custom_body": "Zastąp przykładową nazwę firmy, dane kontaktowe i orientacyjny cennik swoimi danymi. Podłącz atrybut `action` formularza (np. na `booking.html`) do własnego backendu e-mail lub Formsubmit.",
        "readme_license_title": "Licencja i atrybucje zdjęć",
        "readme_license_body": "Zasady licencji komercyjnej szablonu znajdziesz w `LICENSE.txt`, a pełne atrybucje 8 zweryfikowanych zdjęć wraz z sumami SHA-256 w `ATTRIBUTIONS.md`. Lokalizacja nie duplikuje zasobów obrazowych ani nie zwiększa liczby 60 unikalnych architektur katalogu ENTIU.",
    },
    "ar": {
        "demo_banner_tpl": "عرض تجريبي مرجعي ENTIU 4.2 ({tid}) — علامة تجارية توضيحية وأسعار استرشادية. استبدلها ببيانات عملك.",
        "demo_title_tag": "(عرض ENTIU)",
        "demo_meta_prefix": "قالب ENTIU متعدد الصفحات مترجم ({industry}) — {page_label}.",
        # Navigation & common chrome
        "Overview": "نظرة عامة",
        "Home": "الرئيسية",
        "Workshop": "الورشة",
        "About": "من نحن",
        "About Us": "من نحن",
        "Services": "الخدمات",
        "Diagnostics": "التشخيص",
        "Pricing": "الأسعار",
        "Rates": "الأسعار",
        "Menu": "القائمة",
        "Gallery": "المعرض",
        "Portfolio": "الأعمال",
        "Projects": "المشاريع",
        "Team": "الفريق",
        "Rooms": "الغرف",
        "Treatments": "العلاجات",
        "Listings": "العقارات",
        "Cases": "القضايا",
        "Courses": "الدورات",
        "Classes": "الحصص",
        "Book Bay": "حجز موعد",
        "Booking": "الحجز",
        "Book Now": "احجز الآن",
        "Contact": "اتصل بنا",
        "Reserve Bay →": "احجز موعداً ←",
        "Book Workshop Bay →": "احجز منصة صيانة ←",
        "Explore Services": "استكشف الخدمات",
        "View Sample Pricing →": "عرض الأسعار الاسترشادية ←",
        "Read technical scope →": "عرض التفاصيل الفنية ←",
        "Inspect diagnostics lab →": "استكشف مختبر التشخيص ←",
        # Page titles
        "Precision Vehicle Engineering": "هندسة وصيانة السيارات بدقة",
        "About Our Workshop": "عن ورشتنا الفنية",
        "Workshop Services": "خدمات الورشة",
        "OEM Diagnostics Lab": "مختبر التشخيص القياسي OEM",
        "Guide Pricing": "الأسعار الاسترشادية",
        "Book a Workshop Bay": "احجز موعد صيانة في الورشة",
        # Footer headings & labels
        "Pages": "الصفحات",
        "Workshop Hours": "ساعات العمل",
        "Opening Hours": "ساعات العمل",
        "Template Metadata": "بيانات القالب",
        "All photos exclusive to this template.": "لا يوجد تكرار للصور داخل كتالوج ENTIU (راجع ATTRIBUTIONS.md).",
        "Mon–Fri:": "الإثنين–الجمعة:",
        "Saturday:": "السبت:",
        "Phone (Sample):": "الهاتف (نموذج):",
        # Forms
        "Schedule Your Vehicle": "احجز موعداً لسيارتك",
        "Interactive demo form — connect to your preferred email endpoint or booking backend upon launch.": "نموذج تجريبي تفاعلي — اربطه بخادم البريد الإلكتروني أو نظام الحجز الخاص بك عند الإطلاق.",
        "Full Name": "الاسم الكامل",
        "Email": "البريد الإلكتروني",
        "Email Address": "البريد الإلكتروني",
        "Phone": "رقم الهاتف",
        "Phone Number": "رقم الهاتف",
        "Vehicle Make & Model": "نوع وطراز السيارة",
        "Service Type": "نوع الخدمة",
        "Symptoms / Notes": "الملاحظات / الأعطال",
        "Message": "الرسالة",
        "Preferred Date": "التاريخ المفضل",
        "Diagnostics Lab": "مختبر التشخيص",
        "Interim / Major Service": "صيانة دورية / شاملة",
        "Brakes & Suspension": "المكابح ونظام التعليق",
        "Request Bay Slot →": "طلب موعد صيانة ←",
        "Send Enquiry": "إرسال استفسار",
        "Submit": "إرسال",
        "Alex Mercer": "أحمد المنصور",
        "name@example.com": "contact@yourbusiness.ae",
        "e.g. BMW M340i (2022)": "مثال: BMW M340i (2022)",
        "Describe your service requirements...": "صف متطلبات الصيانة أو الأعطال الملاحظة...",
        "Demo request validated (connect form backend on deployment).": "تم التحقق من الطلب التجريبي (اربط النموذج بالخادم عند النشر).",
        # README sections
        "readme_heading": "قالب HTML5 مترجم من 6 صفحات (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "بيانات التعريب والاتجاه (RTL)",
        "readme_install_title": "التثبيت والنشر",
        "readme_install_body": "افتح `index.html` محلياً أو انشر المجلد مباشرة على Cloudflare Pages أو Netlify أو GitHub Pages أو أي استضافة ثابتة.",
        "readme_custom_title": "التخصيص وربط النماذج",
        "readme_custom_body": "استبدل اسم العلامة التجارية التجريبية وبيانات الاتصال والأسعار الاسترشادية ببيانات عملك الفعلية، ثم اربط نموذج الحجز بخدمة البريد أو نظام الحجز الخاص بك.",
        "readme_license_title": "الترخيص وإسناد الصور",
        "readme_license_body": "راجع ملف `LICENSE.txt` لشروط الترخيص التجاري وملف `ATTRIBUTIONS.md` لقائمة الصور الثمانية الموثقة ببصمات SHA-256. لا يؤدي التعريب إلى تكرار ملفات الصور أو زيادة عدد القوالب الفريدة (60 قالباً).",
    },
    "he": {
        "demo_banner_tpl": "הדגמת ייחוס ENTIU 4.2 ({tid}) — מותג להמחשה ומחירים לדוגמה. החלף בפרטי העסק שלך.",
        "demo_title_tag": "(הדגמת ENTIU)",
        "demo_meta_prefix": "תבנית ENTIU מתורגמת בת 6 עמודים ({industry}) — {page_label}.",
        "Overview": "סקירה",
        "Home": "דף הבית",
        "Workshop": "המוסך",
        "About": "אודות",
        "Services": "שירותים",
        "Diagnostics": "אבחון",
        "Pricing": "מחירון",
        "Book Bay": "קביעת תור",
        "Booking": "הזמנה",
        "Contact": "צור קשר",
        "Reserve Bay →": "הזמן תור ←",
        "Pages": "עמודים",
        "Workshop Hours": "שעות פעילות",
        "Template Metadata": "מטא-דאטה של התבנית",
        "Full Name": "שם מלא",
        "Email": "אימייל",
        "Vehicle Make & Model": "יצרן ודגם רכב",
        "Service Type": "סוג שירות",
        "Symptoms / Notes": "הערות",
        "Request Bay Slot →": "שלח בקשה לתור ←",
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
        "Overview": "Übersicht",
        "Home": "Startseite",
        "Workshop": "Werkstatt",
        "About": "Über uns",
        "Services": "Leistungen",
        "Diagnostics": "Diagnose",
        "Pricing": "Preise",
        "Book Bay": "Termin buchen",
        "Contact": "Kontakt",
        "Reserve Bay →": "Termin reservieren →",
        "Pages": "Seiten",
        "Workshop Hours": "Öffnungszeiten",
        "Template Metadata": "Vorlagen-Metadaten",
        "Full Name": "Vollständiger Name",
        "Email": "E-Mail-Adresse",
        "Vehicle Make & Model": "Fahrzeugmarke & Modell",
        "Service Type": "Leistungsart",
        "Symptoms / Notes": "Hinweise / Beschreibung",
        "Request Bay Slot →": "Termin anfragen →",
        "readme_heading": "Lokalisierte 6-seitige HTML5-Vorlage (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Lokalisierungsdaten",
        "readme_install_title": "Installation & Deployment",
        "readme_install_body": "Öffnen Sie `index.html` lokal oder veröffentlichen Sie den Ordner direkt auf Cloudflare Pages, Netlify oder GitHub Pages.",
        "readme_custom_title": "Anpassung & Formulare",
        "readme_custom_body": "Ersetzen Sie Beispielmarke, Kontaktdaten und Richtpreise und verbinden Sie das Formular mit Ihrem E-Mail-Backend.",
        "readme_license_title": "Lizenz & Bildnachweise",
        "readme_license_body": "Siehe `LICENSE.txt` und `ATTRIBUTIONS.md` für Lizenzbedingungen und SHA-256-Nachweise aller 8 Bilder.",
    },
    "fr-fr": {
        "demo_banner_tpl": "Démo de référence ENTIU 4.2 ({tid}) — Marque et tarifs illustratifs. Remplacez par vos informations.",
        "demo_title_tag": "(Démo ENTIU)",
        "demo_meta_prefix": "Modèle ENTIU localisé de 6 pages ({industry}) — {page_label}.",
        "Overview": "Aperçu",
        "Home": "Accueil",
        "Workshop": "Atelier",
        "About": "À propos",
        "Services": "Services",
        "Diagnostics": "Diagnostic",
        "Pricing": "Tarifs",
        "Book Bay": "Réserver",
        "Contact": "Contact",
        "Reserve Bay →": "Réserver un créneau →",
        "Pages": "Pages",
        "Workshop Hours": "Horaires d'ouverture",
        "Template Metadata": "Métadonnées du modèle",
        "Full Name": "Nom complet",
        "Email": "Adresse e-mail",
        "Vehicle Make & Model": "Marque et modèle du véhicule",
        "Service Type": "Type de service",
        "Symptoms / Notes": "Notes / symptômes",
        "Request Bay Slot →": "Demander un créneau →",
        "readme_heading": "Modèle HTML5 localisé de 6 pages (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Métadonnées de localisation",
        "readme_install_title": "Installation et déploiement",
        "readme_install_body": "Ouvrez `index.html` localement ou déployez directement sur Cloudflare Pages, Netlify ou GitHub Pages.",
        "readme_custom_title": "Personnalisation et formulaires",
        "readme_custom_body": "Remplacez les informations de démonstration par celles de votre entreprise et connectez le formulaire à votre backend e-mail.",
        "readme_license_title": "Licence et attributions",
        "readme_license_body": "Consultez `LICENSE.txt` et `ATTRIBUTIONS.md` pour la licence commerciale et les 8 images vérifiées par SHA-256.",
    },
    "es-es": {
        "demo_banner_tpl": "Demo de referencia ENTIU 4.2 ({tid}) — Marca y precios ilustrativos. Sustitúyalos por los de su empresa.",
        "demo_title_tag": "(Demo ENTIU)",
        "demo_meta_prefix": "Plantilla ENTIU localizada de 6 páginas ({industry}) — {page_label}.",
        "Overview": "Resumen",
        "Home": "Inicio",
        "Workshop": "Taller",
        "About": "Nosotros",
        "Services": "Servicios",
        "Diagnostics": "Diagnóstico",
        "Pricing": "Precios",
        "Book Bay": "Reservar cita",
        "Contact": "Contacto",
        "Reserve Bay →": "Reservar plaza →",
        "Pages": "Páginas",
        "Workshop Hours": "Horario",
        "Template Metadata": "Metadatos de la plantilla",
        "Full Name": "Nombre completo",
        "Email": "Correo electrónico",
        "Vehicle Make & Model": "Marca y modelo del vehículo",
        "Service Type": "Tipo de servicio",
        "Symptoms / Notes": "Notas / síntomas",
        "Request Bay Slot →": "Solicitar cita →",
        "readme_heading": "Plantilla HTML5 localizada de 6 páginas (ENTIU GLOBAL 4.2)",
        "readme_meta_title": "Metadatos de localización",
        "readme_install_title": "Instalación y despliegue",
        "readme_install_body": "Abra `index.html` localmente o despliegue directamente en Cloudflare Pages, Netlify o GitHub Pages.",
        "readme_custom_title": "Personalización y formularios",
        "readme_custom_body": "Reemplace los datos de ejemplo con los de su negocio y conecte el formulario a su backend de correo.",
        "readme_license_title": "Licencia y atribuciones",
        "readme_license_body": "Consulte `LICENSE.txt` y `ATTRIBUTIONS.md` para la licencia comercial y las 8 imágenes verificadas.",
    },
}

INDUSTRY_GLOSSARIES: Dict[str, Dict[str, str]] = {
    "ar": {
        "AUTO": "السيارات وورش الصيانة",
        "GASTRO": "المطاعم والضيافة",
        "BUILD": "الهندسة والبناء",
        "HOTEL": "الفنادق والإقامة",
        "BEAUTY": "التجميل والعناية",
        "ESTATE": "العقارات",
        "PHOTO": "التصوير الفوتوغرافي والفيديو",
        "LAW": "القانون والاستشارات",
        "CLINIC": "العيادات والطب",
        "AGENCY": "الوكالات الإبداعية والتقنية",
        "PLUMB": "السباكة والتدفئة",
        "SOLAR": "الطاقة الشمسية والنظيفة",
        "BARBER": "صالونات الحلاقة",
        "VET": "العيادات البيطرية",
        "FINANCE": "المحاسبة والمالية",
        "LOGISTICS": "النقل واللوجستيات",
        "FITNESS": "اللياقة البدنية والنوادي",
        "ACADEMY": "التعليم والأكاديميات",
        "BAKERY": "المخابز والمقاهي",
        "EVENTS": "الفعاليات والأعراس",
    },
    "he": {
        "AUTO": "רכב ומוסכים",
        "GASTRO": "מסעדנות וקולינריה",
        "BUILD": "אדריכלות ובנייה",
        "HOTEL": "מלונאות ואירוח",
        "BEAUTY": "יופי וטיפוח",
        "ESTATE": "נדל\"ן",
        "PHOTO": "צילום ווידאו",
        "LAW": "משפטים וייעוץ",
        "CLINIC": "מרפאות ורפואה",
        "AGENCY": "סוכנויות קריאייטיב וטכנולוגיה",
        "PLUMB": "אינסטלציה וחימום",
        "SOLAR": "אנרגיה סולארית",
        "BARBER": "מספרות וטיפוח",
        "VET": "מרפאות וטרינריות",
        "FINANCE": "חשבונאות ופיננסים",
        "LOGISTICS": "הובלה ולוגיסטיקה",
        "FITNESS": "כושר וחדרי כושר",
        "ACADEMY": "חינוך והדרכה",
        "BAKERY": "מאפיות ובתי קפה",
        "EVENTS": "אירועים וחתונות",
    },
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


def load_locale_entry(locale_arg: str) -> dict:
    manifest = json.loads(LOCALES_MANIFEST_PATH.read_text(encoding="utf-8"))
    target = locale_arg.strip().lower()
    for entry in manifest.get("locales", []):
        if entry["code"].lower() == target or entry["bcp47"].lower() == target:
            return entry
    supported = [e["code"] for e in manifest.get("locales", [])]
    raise ValueError(f"Unsupported locale {locale_arg!r}. Supported: {', '.join(supported)}")


def load_locale_dictionary(locale_entry: dict) -> Tuple[Dict[str, str], Optional[Path]]:
    code = locale_entry["code"].lower()
    merged: Dict[str, str] = dict(DEFAULT_EN_GLOSSARY)

    # Pull from built-in glossary (exact code or base language prefix)
    base_lang = code.split("-")[0]
    if base_lang in LOCALE_GLOSSARIES:
        merged.update(LOCALE_GLOSSARIES[base_lang])
    if code in LOCALE_GLOSSARIES:
        merged.update(LOCALE_GLOSSARIES[code])

    # Load locales/<code>.json if available and merge compatible keys
    locale_json_path = LOCALES_DIR / f"{code}.json"
    loaded_json_path: Optional[Path] = None
    if locale_json_path.is_file():
        loaded_json_path = locale_json_path
        loc_json = json.loads(locale_json_path.read_text(encoding="utf-8"))
        # Map store locale keys into template chrome keys when not already more specific
        key_map = {
            "nav_home": "Home",
            "nav_pricing": "Pricing",
            "nav_about": "About Us",
            "auth_email": "Email Address",
            "auth_full_name": "Full Name",
        }
        for src_k, dst_k in key_map.items():
            if src_k in loc_json and dst_k not in merged:
                merged[dst_k] = str(loc_json[src_k])
        # Copy industry keys ind_*
        for k, v in loc_json.items():
            if k.startswith("ind_"):
                merged[k] = str(v)

    # Merge built-in industry glossary for non-JSON locales (e.g., ar, he)
    ind_map = INDUSTRY_GLOSSARIES.get(code) or INDUSTRY_GLOSSARIES.get(base_lang) or {}
    for ind_code, label in ind_map.items():
        merged.setdefault(f"ind_{ind_code}", label)

    # Merge full ENTIU 4.2 template translation pack (locales/templates/_source.json + <code>.json)
    tpl_src_path = LOCALES_DIR / "templates" / "_source.json"
    tpl_tgt_path = LOCALES_DIR / "templates" / f"{code}.json"
    if tpl_src_path.is_file() and tpl_tgt_path.is_file():
        try:
            src_arr = json.loads(tpl_src_path.read_text(encoding="utf-8"))
            tgt_arr = json.loads(tpl_tgt_path.read_text(encoding="utf-8"))
            if isinstance(src_arr, list) and isinstance(tgt_arr, list):
                for s_item, t_item in zip(src_arr, tgt_arr):
                    if isinstance(s_item, str) and isinstance(t_item, str) and s_item.strip() and t_item.strip():
                        merged[s_item] = t_item
        except Exception:
            pass

    return merged, loaded_json_path


def industry_code_from_tid(tid: str) -> str:
    parts = tid.split("-")
    return parts[1] if len(parts) >= 3 else "GENERAL"


def replace_exact_tag_text(html_text: str, tag_names: Sequence[str], glossary: Dict[str, str]) -> Tuple[str, int]:
    """Translate exact text nodes inside specified tags (preserving HTML structure and attributes)."""
    replacements = 0
    tags_pattern = "|".join(re.escape(t) for t in tag_names)
    rx = re.compile(rf"(<(?:{tags_pattern})\b[^>]*>)([^<>]+)(</(?:{tags_pattern})>)", re.I)

    def _sub(m: re.Match[str]) -> str:
        nonlocal replacements
        open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
        raw_unesc = html.unescape(inner).strip()
        if raw_unesc in glossary:
            lead = inner[: len(inner) - len(inner.lstrip())]
            trail = inner[len(inner.rstrip()) :]
            translated = html.escape(glossary[raw_unesc], quote=False)
            replacements += 1
            return f"{open_tag}{lead}{translated}{trail}{close_tag}"
        return m.group(0)

    return rx.sub(_sub, html_text), replacements


def translate_placeholders(html_text: str, glossary: Dict[str, str]) -> Tuple[str, int]:
    replacements = 0
    rx = re.compile(r'(placeholder\s*=\s*")([^"]*)(")', re.I)

    def _sub(m: re.Match[str]) -> str:
        nonlocal replacements
        raw = html.unescape(m.group(2)).strip()
        if raw in glossary:
            replacements += 1
            return f'{m.group(1)}{html.escape(glossary[raw], quote=True)}{m.group(3)}'
        return m.group(0)

    return rx.sub(_sub, html_text), replacements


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
    ind_code = industry_code_from_tid(tid)
    localized_industry = glossary.get(f"ind_{ind_code}", manifest.get("industry", ind_code))

    stats = {"tag_translations": 0, "placeholder_translations": 0, "banner_translated": 0}
    out = html_text

    # 1. Update <html lang="..." dir="...">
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

    # 2. Inject non-Latin Google Font & RTL support CSS in <head>
    head_injections: List[str] = []
    if font_url and font_url not in out:
        head_injections.append(f'  <link rel="stylesheet" href="{font_url}" />')
    if direction == "rtl":
        script_font = "'Noto Sans Arabic'" if locale_entry["code"] == "ar" else "'Noto Sans Hebrew'"
        head_injections.append(
            "  <style data-entiu-rtl=\"true\">\n"
            f"    html[dir=\"rtl\"] body {{ font-family: {script_font}, system-ui, sans-serif; direction: rtl; text-align: right; }}\n"
            f"    html[dir=\"rtl\"] .f-disp {{ font-family: {script_font}, system-ui, sans-serif; }}\n"
            "    html[dir=\"rtl\"] table th, html[dir=\"rtl\"] table td { text-align: right; }\n"
            "  </style>"
        )
    if head_injections:
        inject_block = "\n".join(head_injections) + "\n</head>"
        out = re.sub(r"</head>", inject_block, out, count=1, flags=re.I)

    # 3. Localize <title>
    m_title = re.search(r"<title>(.*?)</title>", out, re.S | re.I)
    page_label = page_name.replace(".html", "").replace("-", " ").title()
    if m_title:
        orig_title = html.unescape(m_title.group(1)).strip()
        new_title = orig_title
        for src_phrase, dst_phrase in sorted(glossary.items(), key=lambda kv: -len(kv[0])):
            if len(src_phrase) >= 4 and src_phrase in new_title:
                new_title = new_title.replace(src_phrase, dst_phrase)
        new_title = new_title.replace("(ENTIU Demo)", glossary["demo_title_tag"])
        page_label = new_title.split("—")[0].strip() if "—" in new_title else new_title
        out = re.sub(
            r"<title>.*?</title>",
            f"<title>{html.escape(new_title, quote=False)}</title>",
            out,
            count=1,
            flags=re.S | re.I,
        )

    # 4. Localize <meta name="description">
    localized_meta_desc = glossary["demo_meta_prefix"].format(
        industry=localized_industry,
        page_label=page_label,
    )
    out = re.sub(
        r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
        f'<meta name="description" content="{html.escape(localized_meta_desc, quote=True)}" />',
        out,
        count=1,
        flags=re.I,
    )

    # 5. Localize demo disclaimer banner (-001 style and -002/-003 .demo-strip style)
    banner_text = html.escape(glossary["demo_banner_tpl"].format(tid=tid), quote=False)
    banner_re_001 = re.compile(
        r'(<div\s+class="[^"]*border-b[^"]*text-center[^"]*">)\s*ENTIU\s+4\.\d+\s+Reference\s+Demo.*?(</div>)',
        re.S | re.I,
    )
    if banner_re_001.search(out):
        out = banner_re_001.sub(rf"\1\n    {banner_text}\n  \2", out, count=1)
        stats["banner_translated"] = 1
    else:
        banner_re_strip = re.compile(r'(<div\s+class="demo-strip"[^>]*>).*?(</div>)', re.S | re.I)
        if banner_re_strip.search(out):
            out = banner_re_strip.sub(rf"\1{banner_text}\2", out, count=1)
            stats["banner_translated"] = 1

    # 6. Translate navigation chrome, buttons, headings, labels, options, and footer titles
    out, n_tags = replace_exact_tag_text(
        out,
        ("a", "label", "button", "option", "h1", "h2", "h3", "div", "p", "span"),
        glossary,
    )
    stats["tag_translations"] += n_tags

    # 7. Translate form placeholders
    out, n_ph = translate_placeholders(out, glossary)
    stats["placeholder_translations"] += n_ph

    # 8. Translate inline demo form validation text & footer metadata snippets
    for literal in (
        "Demo request validated (connect form backend on deployment).",
        "All photos exclusive to this template.",
        "Mon–Fri:",
        "Saturday:",
        "Phone (Sample):",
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
) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    bcp47 = locale_entry["bcp47"]
    expected_dir = locale_entry["dir"]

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
        # Verify internal .html links resolve inside output directory
        for href in re.findall(r'href="([^"]+\.html)"', text, re.I):
            if href.startswith(("http://", "https://")):
                continue
            if not (out_dir / href).is_file():
                errors.append(f"{page}: broken local link {href}")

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
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    page_stats: Dict[str, Dict[str, int]] = {}
    for page in pages:
        raw_html = (src_dir / page).read_text(encoding="utf-8", errors="replace")
        loc_html, st = localize_html_page(raw_html, page, tid, manifest, locale_entry, glossary)
        (out_dir / page).write_text(loc_html, encoding="utf-8", newline="\n")
        page_stats[page] = st

    # Attach assets without duplicating bytes (hardlink local assets or keep remote CDN URLs)
    assets_count, assets_mode = link_or_reference_assets(src_dir / "assets", out_dir / "assets")

    # Copy LICENSE.txt & ATTRIBUTIONS.md if present (zero image duplication)
    for doc_name in ("LICENSE.txt", "ATTRIBUTIONS.md"):
        src_doc = src_dir / doc_name
        if src_doc.is_file():
            shutil.copy2(src_doc, out_dir / doc_name)

    # Write localized README.md
    readme_text = build_localized_readme(tid, manifest, locale_entry, glossary)
    (out_dir / "README.md").write_text(readme_text, encoding="utf-8", newline="\n")

    # Write manifest.json with explicit non-inflating localization metadata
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

    ok, errors = verify_localized_output(out_dir, tid, locale_entry, pages)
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
    parser.add_argument("--locale", required=True, help="Target locale code from locales/manifest.json (e.g., pl, ar, he, de)")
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
        print(
            f"[LOCALIZE] template={summary['template_id']} locale={summary['locale']} ({summary['bcp47']}, dir={summary['dir']}) "
            f"pages={summary['pages_verified']}/6 assets_mode={summary['assets_mode']} "
            f"chrome_hits={total_tags} placeholders={total_ph}"
        )
        if summary["errors"]:
            for e in summary["errors"]:
                print(f"[ERROR] {e}", file=sys.stderr)
        print(f"[SUMMARY] {'PASS' if ok else 'FAIL'} -> {out_path}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
