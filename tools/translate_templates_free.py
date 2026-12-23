#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.2 — Free (£0) Resumable Template Corpus Translator & Auditor (M3).

Translates indices 3925..10687 (6,763 subpage strings) and repairs untranslated
non-invariant English entries in 0..3924 across all 32 non-English languages
using ONLY free endpoints (clients5.google.com/translate_a/t primary,
www.bing.com/ttranslatev3 secondary/regional fallback, MyMemory last resort).

Also generates:
  - Canonical R5 packs: fr.json, es.json, pt.json, no.json (+ other 28 = 32)
  - Synced legacy aliases: fr-fr.json, es-es.json, pt-pt.json, nb.json
  - English variants: en-gb.json (copy of source.json) & en-us.json (US spellings)
  - Updated locales/templates/meta.json

Usage:
  python tools/translate_templates_free.py --workers 4
  python tools/translate_templates_free.py --langs pl,de,ar --workers 2
  python tools/translate_templates_free.py --build-en
  python tools/translate_templates_free.py --audit
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import random
import re
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
TPL_LOC_DIR = ROOT / "locales" / "templates"
SOURCE_PATH = TPL_LOC_DIR / "source.json"
META_PATH = TPL_LOC_DIR / "meta.json"
DEFAULT_CKPT_DIR = Path(tempfile.gettempdir()) / "entiu_m3_ckpt"
CKPT_DIR = DEFAULT_CKPT_DIR

CANONICAL_NON_EN: Tuple[str, ...] = (
    "ar", "cs", "da", "de", "el", "es", "es-mx", "fi",
    "fr", "fr-ca", "he", "hi", "hu", "id", "it", "ja",
    "ko", "nl", "no", "pl", "pt", "pt-br", "ro", "ru",
    "sk", "sv", "th", "tr", "uk", "vi", "zh-cn", "zh-tw",
)

ALL_34_CANONICAL: Tuple[str, ...] = ("en-gb", "en-us") + CANONICAL_NON_EN

LEGACY_SOURCE_FOR_CANONICAL: Dict[str, str] = {
    "fr": "fr-fr",
    "es": "es-es",
    "pt": "pt-pt",
    "no": "nb",
}

ALIAS_EXPORTS: Dict[str, str] = {
    "fr-fr": "fr",
    "es-es": "es",
    "pt-pt": "pt",
    "nb": "no",
}

CLIENTS5_LANG_MAP: Dict[str, str] = {
    "ar": "ar",
    "cs": "cs",
    "da": "da",
    "de": "de",
    "el": "el",
    "es": "es",
    "es-mx": "es-MX",
    "fi": "fi",
    "fr": "fr",
    "fr-ca": "fr-CA",
    "he": "iw",
    "hi": "hi",
    "hu": "hu",
    "id": "id",
    "it": "it",
    "ja": "ja",
    "ko": "ko",
    "nl": "nl",
    "no": "no",
    "pl": "pl",
    "pt": "pt-PT",
    "pt-br": "pt-BR",
    "ro": "ro",
    "ru": "ru",
    "sk": "sk",
    "sv": "sv",
    "th": "th",
    "tr": "tr",
    "uk": "uk",
    "vi": "vi",
    "zh-cn": "zh-CN",
    "zh-tw": "zh-TW",
}

BING_LANG_MAP: Dict[str, str] = {
    "ar": "ar",
    "cs": "cs",
    "da": "da",
    "de": "de",
    "el": "el",
    "es": "es",
    "es-mx": "es",
    "fi": "fi",
    "fr": "fr",
    "fr-ca": "fr-CA",
    "he": "he",
    "hi": "hi",
    "hu": "hu",
    "id": "id",
    "it": "it",
    "ja": "ja",
    "ko": "ko",
    "nl": "nl",
    "no": "nb",
    "pl": "pl",
    "pt": "pt-pt",
    "pt-br": "pt",
    "ro": "ro",
    "ru": "ru",
    "sk": "sk",
    "sv": "sv",
    "th": "th",
    "tr": "tr",
    "uk": "uk",
    "vi": "vi",
    "zh-cn": "zh-Hans",
    "zh-tw": "zh-Hant",
}

NON_LATIN_LANGS = {"ar", "el", "he", "hi", "ja", "ko", "ru", "th", "uk", "zh-cn", "zh-tw"}
RTL_LANGS = {"ar", "he"}

# Exact known person names & brand tokens that are valid unchanged in Latin scripts
PERSON_NAMES_EXACT = {
    "Alex Morgan", "Amélie Laurent", "Arthur Pendelton", "Beatrice Bramwell KC",
    "Claire Abbott", "Claire Beaumont", "Claire Bennett", "Claire Dawson",
    "Claire Laurent", "Claire Whitfield", "Clara Bennett", "Clara Whitfield",
    "Daniela Ortiz, Studio Ortiz", "David Chen", "Dominic Bellamy",
    "Dr. Elena Vance", "Dr. Nadia Patel", "Edward Harrington", "Eleanor Vance",
    "Freja Lind", "Gideon Mercer KC", "Hannah Abbott", "Hannah Gallagher",
    "Hannah Wallace", "Henrik Lindqvist", "Jordan Ellis", "Julian Vance",
    "Julianna Morales", "Kenji Takahashi", "Liam Byrne", "Lukas Weber",
    "Marcus Halstead", "Marcus Thorne", "Mateo Silva", "Maya Sato",
    "Nadia Okafor", "Oliver Bennett", "Oliver Grant", "Priya Deshmukh",
    "Priya Nair", "Samuel Harrison", "Sarah Jenkins", "Sofia Rossi",
    "Sora Takahashi", "Soren Lind", "Soren Lindqvist", "Victoria Chen, MRICS",
    "Alex Mercer",
}

LATIN_INVARIANT_EXACT = {
    "KINETIK STUDIO", "MONOLITH DESIGN CO.", "PARALLAX LAB", "CANAL FOUNDRY LAB",
    "NORDHAUS", "KORSAK", "AUREOLE", "VEKTOR", "Aethelgard", "Clarendon",
    "LinguaBridge", "LedgerPulse", "Menu", "Studio", "Atelier", "Atelier Gallery",
    "Viennoiserie", "OEM", "ISO 45001", "ISO-7", "3D CBCT", "HTML5", "JSON-LD",
    "WCAG 2.2 AA", "CEFR", "WebGL / WebGPU", "SHADER · GLSL", "LEED Plat.",
    "RIBA 1–2", "RIBA 3", "RIBA 4", "RIBA 5–6", "PL · DE · NL · UK", "AdobeRGB + CMYK",
    "< 12 mV", "< 450 KB gzip", "-42 t CO₂", "~41 t CO₂", "140–220 mm · C24",
    "FRS 102 · IFRS · UK GAAP", "ZUS A1 & UK RTI", "HMRC", "HMRC MTD",
    "RFP", "CRE", "HB", "PLN", "GBP", "EUR", "USD", "CHF", "CAD", "AUD", "JPY",
    "PLA", "AKE (LD3)", "PMC (P6P)", "Baguette", "Croissant", "Pain au Chocolat",
}

MENU_LOANWORD_LANGS = {"pl", "fr", "fr-ca", "nl", "da", "no", "sv", "id", "it", "pt", "pt-br"}
MENU_OVERRIDES = {
    "ar": "القائمة",
    "cs": "Menu",
    "da": "Menu",
    "de": "Menü",
    "el": "Μενού",
    "es": "Menú",
    "es-mx": "Menú",
    "fi": "Valikko",
    "fr": "Menu",
    "fr-ca": "Menu",
    "he": "תפריט",
    "hi": "मेनू",
    "hu": "Menü",
    "id": "Menu",
    "it": "Menu",
    "ja": "メニュー",
    "ko": "메뉴",
    "nl": "Menu",
    "no": "Meny",
    "pl": "Menu",
    "pt": "Menu",
    "pt-br": "Menu",
    "ro": "Meniu",
    "ru": "Меню",
    "sk": "Menu",
    "sv": "Meny",
    "th": "เมนู",
    "tr": "Menü",
    "uk": "Меню",
    "vi": "Thực đơn",
    "zh-cn": "菜单",
    "zh-tw": "選單",
}

# Workshop/Bay overrides for ambiguous "Bay" / "Book" UI phrases across all 32 languages
BAY_PHRASE_OVERRIDES: Dict[str, Dict[str, str]] = {
    "ar": {
        "Book Bay": "احجز موعداً",
        "Book Workshop Bay →": "احجز موعداً بالورشة ←",
        "Bay Duration": "مدة الخدمة",
        "Bay Time": "وقت الموعد",
        "Bay Turnaround Summary": "ملخص إنجاز الورشة",
        "Book →": "احجز ←",
        "01 · BOOK": "01 · احجز",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "احجز محطة الغرفة النظيفة — Voltcraft EV والتفصيل (نموذج)",
        "Book a pallet or automated storage bay": "احجز منصة نقالة أو مساحة تخزين آلية",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "احجز موعداً بالورشة — أداء كورساك (عرض ENTIU)",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // حجز الورشة (نموذج تجريبي)",
        "Request Bay Slot →": "اطلب موعد ورشة ←",
    },
    "cs": {
        "Book Bay": "Rezervovat stání",
        "Book Workshop Bay →": "Rezervovat dílnu →",
        "Bay Duration": "Doba servisu",
        "Bay Time": "Čas termínu",
        "Bay Turnaround Summary": "Přehled doby servisu",
        "Book →": "Rezervovat →",
        "01 · BOOK": "01 · REZERVACE",
        "Bay 4, Old Track Precinct": "Stanoviště 4, areál Staré dráhy",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Rezervovat čisté pracoviště — Voltcraft EV & Detailing (ukázka)",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Rezervovat termín v dílně — Korsak Performance (demo ENTIU)",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // REZERVACE DÍLNY (DEMO FORMULÁŘ)",
        "Request Bay Slot →": "Vyžádat termín v dílně →",
    },
    "da": {
        "Book Bay": "Book værksted",
        "Book Workshop Bay →": "Book værkstedstid →",
        "Bay Duration": "Servicetid",
        "Bay Time": "Tidspunkt",
        "Bay Turnaround Summary": "Oversigt over servicetid",
        "Book →": "Book →",
        "01 · BOOK": "01 · BOOK",
        "Bay 4, Old Track Precinct": "Værkstedsplads 4, Gammel Bane-kvarteret",
        "HV Telemetry // ISO Cleanroom Bay": "HV-telemetri // ISO-renrumsplads",
        "Bay 9, Metro EV Park (Illustrative)": "Værkstedsplads 9, Metro EV Park (illustrativ)",
        "Book a pallet or automated storage bay": "Book en palle eller automatiseret lagerplads",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Book værkstedstid — Korsak Performance (ENTIU-demo)",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // VÆRKSTEDSRESERVATION (DEMOFORMULAR)",
        "Request Bay Slot →": "Anmod om værkstedstid →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Reserver renrumsplads — Voltcraft EV & Detailing (eksempel)",
        "— Cleanroom Bay Booking Form (Sample).": "— Reservationsformular til renrumsplads (eksempel).",
        "Conditioning Bays & Recovery Protocols": "Konditioneringsstationer og restitutionsprotokoller",
        "Oxygen & Shock Bay": "Ilt- og chokbehandlingsstation",
        "Unlimited classes + open erg & bag bay": "Ubegrænset holdtræning + fri adgang til ergometer & boksepude-station",
        "Bag Bay North": "Boksepude-station Nord",
    },
    "de": {
        "Book Bay": "Werkstattplatz buchen",
        "Reserve Bay →": "Werkstattplatz reservieren →",
        "Book Workshop Bay →": "Werkstatttermin buchen →",
        "Request Bay Slot →": "Termin anfragen →",
        "Request a Preliminary Bay Estimate": "Vorläufigen Werkstatt-Kostenvoranschlag anfordern",
        "Bay Duration": "Werkstattzeit",
        "Bay Time": "Terminzeit",
        "Bay Turnaround Summary": "Durchlauf-Übersicht",
        "Book →": "Buchen →",
        "01 · BOOK": "01 · BUCHEN",
        "Bay Allocation": "Werkstattplatz-Zuteilung",
        "Reserve Cleanroom Bay": "Reinraum-Arbeitsplatz reservieren",
        "Reserve a Cleanroom Bay": "Reinraum-Arbeitsplatz reservieren",
        "ISO-7 BAY": "ISO-7-BEREICH",
        "Bay 4, Old Track Precinct": "Arbeitsplatz 4, Viertel Alte Strecke",
        "Bay 9, Metro EV Park (Illustrative)": "Arbeitsplatz 9, Metro EV Park (illustrativ)",
        "Fulfillment Bay Storage": "Fulfillment-Regallagerung",
        "Book a pallet or automated storage bay": "Palette oder automatisierten Lagerplatz buchen",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Werkstatttermin buchen – Korsak Performance (ENTIU-Demo)",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // WERKSTATTRESERVIERUNG (DEMO-FORMULAR)",
        "From bare-chassis metallurgy and traditional cellulose finishing to hand-skived Connolly leather trim, our six-bay Weybridge atelier returns significant twentieth-century motorcars to authentic factory specification.": "Von blanker Fahrgestell-Metallurgie und traditioneller Zellulose-Lackierung bis hin zu handgespaltenem Connolly-Lederbezug bringt unser Weybridge-Atelier mit sechs Arbeitsplätzen bedeutende Kraftfahrzeuge des 20. Jahrhunderts in den authentischen Werkszustand zurück.",
        "Typical bay allocation 180–260 hours (Sample). Includes pattern archival, walnut dash re-veneering, and hand-stitched wool carpets.": "Typische Werkstattzeit 180–260 Stunden (Beispiel). Beinhaltet Musternachbildung, Erneuerung des Nussbaum-Armaturenbretts und handgenähte Wollteppiche.",
        "Founded as a two-bay ash-frame & panel workshop": "Gegründet als Eschenrahmen- und Karosseriewerkstatt mit zwei Arbeitsplätzen",
    },
    "el": {
        "Book Bay": "Κράτηση θέσης",
        "Book Workshop Bay →": "Κράτηση συνεργείου →",
        "Bay Duration": "Διάρκεια εργασίας",
        "Bay Time": "Ώρα ραντεβού",
        "Bay Turnaround Summary": "Σύνοψη χρόνου εργασίας",
        "Book →": "Κράτηση →",
        "01 · BOOK": "01 · ΚΡΑΤΗΣΗ",
        "Bay 4, Old Track Precinct": "Θέση εργασίας 4, Περιοχή Παλιάς Πίστας",
        "HV Telemetry // ISO Cleanroom Bay": "Τηλεμετρία ΥΤ // Χώρος καθαρού δωματίου ISO",
        "Reserve a Cleanroom Bay": "Κράτηση χώρου καθαρού δωματίου",
        "Reserve Cleanroom Bay": "Κράτηση καθαρού δωματίου",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Κράτηση θέσης συνεργείου — Korsak Performance (Δείγμα ENTIU)",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Κράτηση καθαρού δωματίου — Voltcraft EV & Detailing (Δείγμα)",
        "— Cleanroom Bay Booking Form (Sample).": "— Φόρμα κράτησης καθαρού δωματίου (Δείγμα).",
    },
    "es": {
        "Book Bay": "Reservar cita en taller",
        "Reserve Bay →": "Reservar plaza →",
        "Book Workshop Bay →": "Reservar plaza de taller →",
        "Request Bay Slot →": "Solicitar cita →",
        "Request a Preliminary Bay Estimate": "Solicitar presupuesto preliminar de taller",
        "Bay Duration": "Duración en taller",
        "Bay Time": "Hora de la cita",
        "Bay Turnaround Summary": "Resumen de plazos",
        "Book →": "Reservar →",
        "01 · BOOK": "01 · RESERVAR",
        "Bay Allocation": "Asignación de plaza",
        "Bay 4, Old Track Precinct": "Estación de trabajo 4, Recinto de la Vía Antigua",
        "Bay 9, Metro EV Park (Illustrative)": "Estación de trabajo 9, Metro EV Park (Ilustrativo)",
        "Reserve a Cleanroom Bay": "Reservar puesto de sala limpia",
        "Reserve Cleanroom Bay": "Reservar puesto de sala limpia",
        "Book a pallet or automated storage bay": "Reservar un palé o espacio de almacenaje automatizado",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Reservar plaza de taller — Korsak Performance (demo ENTIU)",
        "Typical bay allocation 180–260 hours (Sample). Includes pattern archival, walnut dash re-veneering, and hand-stitched wool carpets.": "Asignación típica de taller de 180 a 260 horas (ejemplo). Incluye archivo de patrones, rechapado de salpicadero en nogal y alfombrillas de lana cosidas a mano.",
    },
    "es-mx": {
        "Book Bay": "Agendar cita de taller",
        "Reserve Bay →": "Reservar lugar →",
        "Book Workshop Bay →": "Reservar espacio en taller →",
        "Request Bay Slot →": "Solicitar cita →",
        "Bay Duration": "Duración en taller",
        "Bay Time": "Hora de la cita",
        "Bay Turnaround Summary": "Resumen de entrega",
        "Book →": "Agendar →",
        "01 · BOOK": "01 · RESERVAR",
        "Bay 4, Old Track Precinct": "Estación de trabajo 4, Recinto de la Vía Antigua",
        "Bay 9, Metro EV Park (Illustrative)": "Estación de trabajo 9, Metro EV Park (Ilustrativo)",
        "Reserve a Cleanroom Bay": "Reservar espacio de sala limpia",
        "Reserve Cleanroom Bay": "Reservar espacio de sala limpia",
        "Book a pallet or automated storage bay": "Reservar un tarima o espacio de almacenaje automatizado",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Agendar espacio de taller — Korsak Performance (demo ENTIU)",
    },
    "fi": {
        "Book Bay": "Varaa huoltopaikka",
        "Book Workshop Bay →": "Varaa korjaamoaika →",
        "Bay Duration": "Huollon kesto",
        "Bay Time": "Aika",
        "Bay Turnaround Summary": "Työajan yhteenveto",
        "Book →": "Varaa →",
        "01 · BOOK": "01 · VARAA",
        "Bay 4, Old Track Precinct": "Huoltopiste 4, Vanhan radan alue",
        "HV Telemetry // ISO Cleanroom Bay": "HV-telemetria // ISO-puhdastilapiste",
        "Bay 9, Metro EV Park (Illustrative)": "Huoltopiste 9, Metro EV Park (esimerkki)",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Varaa korjaamopaikka — Korsak Performance (ENTIU-demo)",
        "Oxygen & Shock Bay": "Happi- ja shokkihoitopiste",
    },
    "fr": {
        "Book Bay": "Réserver un poste",
        "Reserve Bay →": "Réserver un créneau →",
        "Book Workshop Bay →": "Réserver un poste d'atelier →",
        "Request Bay Slot →": "Demander un créneau →",
        "Request a Preliminary Bay Estimate": "Demander une estimation préliminaire d'atelier",
        "Bay Duration": "Durée d'intervention",
        "Bay Time": "Heure du créneau",
        "Bay Turnaround Summary": "Résumé des délais",
        "Book →": "Réserver →",
        "01 · BOOK": "01 · RÉSERVER",
        "Bay Allocation": "Allocation de poste",
        "Bay 4, Old Track Precinct": "Poste 4, quartier de l'Ancienne Piste",
        "Bay 9, Metro EV Park (Illustrative)": "Poste 9, Metro EV Park (à titre d'illustration)",
        "Book a pallet or automated storage bay": "Réserver une palette ou un espace de stockage automatisé",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Réserver un poste d'atelier — Korsak Performance (Démo ENTIU)",
        "Typical bay allocation 180–260 hours (Sample). Includes pattern archival, walnut dash re-veneering, and hand-stitched wool carpets.": "Allocation de poste typique de 180 à 260 heures (exemple). Comprend l'archivage des gabarits, le replaquage du tableau de bord en noyer et les tapis de laine cousus main.",
    },
    "fr-ca": {
        "Book Bay": "Réserver un poste",
        "Reserve Bay →": "Réserver un créneau →",
        "Book Workshop Bay →": "Réserver un poste d'atelier →",
        "Request Bay Slot →": "Demander un créneau →",
        "Bay Duration": "Durée d'intervention",
        "Bay Time": "Heure du créneau",
        "Bay Turnaround Summary": "Résumé des délais",
        "Book →": "Réserver →",
        "01 · BOOK": "01 · RÉSERVER",
        "Bay 4, Old Track Precinct": "Poste 4, secteur de l'Ancienne Piste",
        "Bay 9, Metro EV Park (Illustrative)": "Poste 9, Métro EV Park (à titre d'illustration)",
        "Book a pallet or automated storage bay": "Réserver une palette ou un espace d'entreposage automatisé",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Réserver un poste d'atelier — Korsak Performance (Démo ENTIU)",
    },
    "he": {
        "Book Bay": "הזמן עמדה",
        "Book Workshop Bay →": "הזמנת מועד בסדנה ←",
        "Bay Duration": "משך הטיפול",
        "Bay Time": "שעת התור",
        "Bay Turnaround Summary": "סיכום זמני טיפול",
        "Book →": "הזמן ←",
        "01 · BOOK": "01 · הזמנה",
        "HV Telemetry // ISO Cleanroom Bay": "טלמטריית מתח גבוה // עמדת חדר נקי ISO",
        "Book a pallet or automated storage bay": "הזמינו משטח או תא אחסון אוטומטי",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "הזמנת עמדת סדנה — Korsak Performance (הדגמת ENTIU)",
        "Request Bay Slot →": "בקש תור בסדנה ←",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "הזמנת עמדת חדר נקי — Voltcraft EV & Detailing (דוגמה)",
    },
    "hi": {
        "Book Bay": "सर्विस स्लॉट बुक करें",
        "Book Workshop Bay →": "वर्कशॉप समय बुक करें →",
        "Bay Duration": "सर्विस अवधि",
        "Bay Time": "अपॉइंटमेंट समय",
        "Bay Turnaround Summary": "सर्विस समय सारांश",
        "Book →": "बुक करें →",
        "01 · BOOK": "01 · बुकिंग",
        "Book a pallet or automated storage bay": "पैलेट या स्वचालित स्टोरेज स्थान बुक करें",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "वर्कशॉप सेवा स्थान बुक करें — कोर्साक परफॉर्मेंस (ENTIU डेमो)",
        "Request Bay Slot →": "वर्कशॉप अपॉइंटमेंट का अनुरोध करें →",
    },
    "hu": {
        "Book Bay": "Időpontfoglalás",
        "Book Workshop Bay →": "Műhelyidőpont foglalása →",
        "Bay Duration": "Szervizidő",
        "Bay Time": "Időpont",
        "Bay Turnaround Summary": "Átfutási összefoglaló",
        "Book →": "Foglalás →",
        "01 · BOOK": "01 · FOGLALÁS",
        "Bay 4, Old Track Precinct": "4-es műhelyállás, Régi Pálya negyed",
        "Bay 9, Metro EV Park (Illustrative)": "9-es műhelyállás, Metro EV Park (illusztráció)",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Műhelyállás foglalása — Korsak Performance (ENTIU demó)",
        "Request Bay Slot →": "Műhelyidőpont kérése →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Tisztatéri munkaállás foglalása — Voltcraft EV & Detailing (minta)",
    },
    "id": {
        "Book Bay": "Pesan Tempat",
        "Book Workshop Bay →": "Pesan Jadwal Bengkel →",
        "Bay Duration": "Durasi Servis",
        "Bay Time": "Waktu Jadwal",
        "Bay Turnaround Summary": "Ringkasan Waktu Servis",
        "Book →": "Pesan →",
        "01 · BOOK": "01 · PESAN",
        "Bay 4, Old Track Precinct": "Area Servis 4, Kawasan Jalur Lama",
        "HV Telemetry // ISO Cleanroom Bay": "Telemetri HV // Ruang Bersih ISO",
        "Reserve a Cleanroom Bay": "Pesan Area Ruang Bersih",
        "Reserve Cleanroom Bay": "Pesan Area Ruang Bersih",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Pesan Area Bengkel — Korsak Performance (Demo ENTIU)",
        "Request Bay Slot →": "Minta Jadwal Bengkel →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Pesan Area Ruang Bersih — Voltcraft EV & Detailing (Contoh)",
        "— Cleanroom Bay Booking Form (Sample).": "— Formulir Pemesanan Ruang Bersih (Contoh).",
        "Container Destuffing Bays": "Dermaga Bongkar Muat Kontainer",
    },
    "it": {
        "Book Bay": "Prenota postazione",
        "Book Workshop Bay →": "Prenota in officina →",
        "Bay Duration": "Durata intervento",
        "Bay Time": "Orario",
        "Bay Turnaround Summary": "Riepilogo tempi",
        "Book →": "Prenota →",
        "01 · BOOK": "01 · PRENOTA",
        "Bay 4, Old Track Precinct": "Postazione 4, quartiere Pista Vecchia",
        "Bay 9, Metro EV Park (Illustrative)": "Postazione 9, Metro EV Park (Illustrativo)",
        "Book a pallet or automated storage bay": "Prenota un pallet o uno spazio di stoccaggio automatizzato",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Prenota una postazione officina — Korsak Performance (Demo ENTIU)",
        "Request Bay Slot →": "Richiedi appuntamento in officina →",
        "Container Destuffing Bays": "Banchine di scarico container",
    },
    "ja": {
        "Book Bay": "作業枠を予約",
        "Book Workshop Bay →": "ワークショップ予約 →",
        "Bay Duration": "作業時間",
        "Bay Time": "予約時間",
        "Bay Turnaround Summary": "作業所要時間サマリー",
        "Book →": "予約する →",
        "01 · BOOK": "01・予約",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "整備作業スペースを予約 — コルサック・パフォーマンス（ENTIU デモ）",
        "Request Bay Slot →": "作業予約をリクエスト →",
        "Container Destuffing Bays": "コンテナ荷降ろしドック",
    },
    "ko": {
        "Book Bay": "정비 예약",
        "Book Workshop Bay →": "워크숍 예약 →",
        "Bay Duration": "작업 시간",
        "Bay Time": "예약 시간",
        "Bay Turnaround Summary": "작업 소요 요약",
        "Book →": "예약하기 →",
        "01 · BOOK": "01 · 예약",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "정비 작업 공간 예약 — Korsak Performance (ENTIU 데모)",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "클린룸 작업 공간 예약 — Voltcraft EV 및 디테일링 (샘플)",
        "Container Destuffing Bays": "컨테이너 적하역 도크",
    },
    "nl": {
        "Book Bay": "Werkplaats boeken",
        "Book Workshop Bay →": "Werkplaatsafspraak boeken →",
        "Bay Duration": "Duur behandeling",
        "Bay Time": "Tijdstip",
        "Bay Turnaround Summary": "Overzicht doorlooptijd",
        "Book →": "Boek nu →",
        "01 · BOOK": "01 · BOEKEN",
        "Bay 4, Old Track Precinct": "Werkstation 4, wijk Oude Baan",
        "HV Telemetry // ISO Cleanroom Bay": "HV-telemetrie // ISO-cleanroomwerkplek",
        "Reserve a Cleanroom Bay": "Reserveer een cleanroomwerkplek",
        "Reserve Cleanroom Bay": "Cleanroomwerkplek reserveren",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Werkplaatsafspraak boeken — Korsak Performance (ENTIU-demo)",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // WERKPLAATSRESERVERING (DEMOFORMULIER)",
        "Request Bay Slot →": "Werkplaatsafspraak aanvragen →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Cleanroomwerkplek reserveren — Voltcraft EV & Detailing (voorbeeld)",
        "— Cleanroom Bay Booking Form (Sample).": "— Reserveringsformulier cleanroomwerkplek (voorbeeld).",
    },
    "no": {
        "Book Bay": "Bestill verkstedplass",
        "Reserve Bay →": "Reserver arbeidsplass →",
        "Book Workshop Bay →": "Bestill verkstedplass →",
        "Bay Duration": "Verkstedtid",
        "Bay Time": "Tidspunkt",
        "Bay Turnaround Summary": "Oversikt over omløpstid",
        "Book →": "Bestill →",
        "01 · BOOK": "01 · BESTILL",
        "Bay 4, Old Track Precinct": "Arbeidsstasjon 4, Gamle Bane-kvartalet",
        "HV Telemetry // ISO Cleanroom Bay": "HV-telemetri // ISO-renromsplass",
        "Book a pallet or automated storage bay": "Bestill en pall eller automatisert lagerplass",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Bestill verkstedplass — Korsak Performance (ENTIU-demo)",
        "Request Bay Slot →": "Be om verkstedtime →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Reserver renromsplass — Voltcraft EV & Detailing (eksempel)",
        "Conditioning Bays & Recovery Protocols": "Kondisjoneringsstasjoner og restitusjonsprotokoller",
        "Container Destuffing Bays": "Lastebrygger for tømming av containere",
        "109 Station Approach, Reading · Ambulance Bay Open 24/7": "109 Station Approach, Reading · Ambulanseinngang døgnåpen",
    },
    "pl": {
        "Book Bay": "Rezerwacja stanowiska",
        "Reserve Bay →": "Zarezerwuj stanowisko →",
        "Book Workshop Bay →": "Zarezerwuj termin w warsztacie →",
        "Request Bay Slot →": "Wyślij prośbę o termin →",
        "Request a Preliminary Bay Estimate": "Poproś o wstępną wycenę stanowiska",
        "Bay Duration": "Czas pracy na stanowisku",
        "Bay Time": "Godzina wizyty",
        "Bay Turnaround Summary": "Podsumowanie czasu realizacji",
        "Book →": "Rezerwuj →",
        "01 · BOOK": "01 · REZERWACJA",
        "Bay Allocation": "Przydział stanowiska",
        "Reserve Cleanroom Bay": "Zarezerwuj stanowisko cleanroom",
        "Reserve a Cleanroom Bay": "Zarezerwuj stanowisko cleanroom",
        "Class & Bay Access": "Dostęp do zajęć i strefy sprzętu",
        "ISO-7 BAY": "STANOWISKO ISO-7",
        "Bay 4, Old Track Precinct": "Stanowisko 4, kwartał Stary Tor",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Zarezerwuj stanowisko warsztatowe — Korsak Performance (Demo ENTIU)",
    },
    "pt": {
        "Book Bay": "Reservar posto",
        "Book Workshop Bay →": "Reservar vaga na oficina →",
        "Bay Duration": "Duração do serviço",
        "Bay Time": "Horário",
        "Bay Turnaround Summary": "Resumo de prazos",
        "Book →": "Reservar →",
        "01 · BOOK": "01 · RESERVAR",
        "Bay 4, Old Track Precinct": "Estação de Trabalho 4, Bairro da Pista Antiga",
        "Book a pallet or automated storage bay": "Reserve uma palete ou um espaço de armazenamento automatizado",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Reservar vaga na oficina — Korsak Performance (Demo ENTIU)",
        "Request Bay Slot →": "Solicitar agendamento na oficina →",
    },
    "pt-br": {
        "Book Bay": "Agendar vaga",
        "Book Workshop Bay →": "Agendar horário na oficina →",
        "Bay Duration": "Duração do serviço",
        "Bay Time": "Horário",
        "Bay Turnaround Summary": "Resumo de prazos",
        "Book →": "Agendar →",
        "01 · BOOK": "01 · AGENDAR",
        "Bay 4, Old Track Precinct": "Estação de Trabalho 4, Bairro da Pista Antiga",
        "Book a pallet or automated storage bay": "Reserve um palete ou um espaço de armazenamento automatizado",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Agendar horário na oficina — Korsak Performance (Demo ENTIU)",
        "Request Bay Slot →": "Solicitar agendamento na oficina →",
    },
    "ro": {
        "Book Bay": "Rezervă post",
        "Book Workshop Bay →": "Rezervă programare →",
        "Bay Duration": "Durată service",
        "Bay Time": "Ora programării",
        "Bay Turnaround Summary": "Rezumat timp execuție",
        "Book →": "Rezervă →",
        "01 · BOOK": "01 · REZERVARE",
        "Book a pallet or automated storage bay": "Rezervați un palet sau un spațiu de depozitare automatizat",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Rezervați un post de atelier — Korsak Performance (Demo ENTIU)",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Rezervați postul de cameră curată — Voltcraft EV & Detailing (Eșantion)",
    },
    "ru": {
        "Book Bay": "Запись на пост",
        "Book Workshop Bay →": "Записаться в мастерскую →",
        "Bay Duration": "Длительность работ",
        "Bay Time": "Время записи",
        "Bay Turnaround Summary": "Сводка сроков работ",
        "Book →": "Записаться →",
        "01 · BOOK": "01 · БРОНЬ",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Запись на пост мастерской — Korsak Performance (Демо ENTIU)",
        "Request Bay Slot →": "Запросить время в мастерской →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Забронировать пост чистой зоны — Voltcraft EV & Detailing (Образец)",
    },
    "sk": {
        "Book Bay": "Rezervovať miesto",
        "Book Workshop Bay →": "Rezervovať dielňu →",
        "Bay Duration": "Doba servisu",
        "Bay Time": "Čas termínu",
        "Bay Turnaround Summary": "Prehľad doby servisu",
        "Book →": "Rezervovať →",
        "01 · BOOK": "01 · REZERVÁCIA",
        "Bay 4, Old Track Precinct": "Pracovisko 4, areál Starej dráhy",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Rezervovať termín v dielni — Korsak Performance (demo ENTIU)",
        "Request Bay Slot →": "Požiadať o termín v dielni →",
    },
    "sv": {
        "Book Bay": "Boka verkstadsplats",
        "Book Workshop Bay →": "Boka verkstadstid →",
        "Bay Duration": "Servicetid",
        "Bay Time": "Tidpunkt",
        "Bay Turnaround Summary": "Översikt av ledtid",
        "Book →": "Boka →",
        "01 · BOOK": "01 · BOKA",
        "Bay 4, Old Track Precinct": "Arbetsstation 4, Gamla Banans område",
        "HV Telemetry // ISO Cleanroom Bay": "HV-telemetri // ISO-renrumsplats",
        "Bay 9, Metro EV Park (Illustrative)": "Arbetsstation 9, Metro EV Park (illustrativ)",
        "Book a pallet or automated storage bay": "Boka en pall eller automatiserat lagerutrymme",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Boka verkstadsplats — Korsak Performance (ENTIU-demo)",
        "Request Bay Slot →": "Begär verkstadstid →",
        "Container Destuffing Bays": "Lastkajer för tömning av containrar",
        "Oxygen & Shock Bay": "Syrgas- och chockbehandlingsstation",
        "Unlimited classes + open erg & bag bay": "Obegränsade pass + öppen roddmaskins- & slagpåse-station",
        "Fulfillment Bay Storage": "Lagerställ för orderhantering",
        "Transparent Bay Scheduling · Quarterly Build Reviews": "Transparent verkstadsplanering · Kvartalsvisa bygggenomgångar",
    },
    "th": {
        "Book Bay": "จองคิวซ่อม",
        "Book Workshop Bay →": "จองเวลางานช่าง →",
        "Bay Duration": "ระยะเวลาบริการ",
        "Bay Time": "เวลานัดหมาย",
        "Bay Turnaround Summary": "สรุปเวลาดำเนินการ",
        "Book →": "จองเลย →",
        "01 · BOOK": "01 · จอง",
        "Bay 4, Old Track Precinct": "ช่องบริการ 4 เขต Old Track",
        "HV Telemetry // ISO Cleanroom Bay": "ระบบวัดระยะไกล HV // พื้นที่คลีนรูม ISO",
        "Book a pallet or automated storage bay": "จองพาเลทหรือช่องจัดเก็บอัตโนมัติ",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "จองช่องซ่อม — Korsak Performance (ตัวอย่าง ENTIU)",
        "Request Bay Slot →": "ขอนัดหมายคิวช่าง →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "จองพื้นที่คลีนรูม — Voltcraft EV & Detailing (ตัวอย่าง)",
        "— Cleanroom Bay Booking Form (Sample).": "— แบบฟอร์มจองพื้นที่คลีนรูม (ตัวอย่าง)",
    },
    "tr": {
        "Book Bay": "İstasyon Ayırt",
        "Book Workshop Bay →": "Atölye Randevusu Al →",
        "Bay Duration": "İşlem Süresi",
        "Bay Time": "Randevu Saati",
        "Bay Turnaround Summary": "İşlem Süresi Özeti",
        "Book →": "Ayırt →",
        "01 · BOOK": "01 · REZERVASYON",
        "Book a pallet or automated storage bay": "Palet veya otomatik depolama alanı ayırtın",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Atölye İstasyonu Ayırtın — Korsak Performance (ENTIU Demo)",
        "Request Bay Slot →": "Atölye Randevusu Talep Et →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Temiz Oda İstasyonu Ayırt — Voltcraft EV & Detailing (Örnek)",
    },
    "uk": {
        "Book Bay": "Запис на пост",
        "Book Workshop Bay →": "Записатися в майстерню →",
        "Bay Duration": "Тривалість робіт",
        "Bay Time": "Час запису",
        "Bay Turnaround Summary": "Підсумок термінів",
        "Book →": "Записатися →",
        "01 · BOOK": "01 · БРОНЬ",
        "HV Telemetry // ISO Cleanroom Bay": "Високовольтна телеметрія // Чиста зона ISO",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Запис на пост майстерні — Korsak Performance (Демо ENTIU)",
        "Request Bay Slot →": "Запросити час у майстерні →",
    },
    "vi": {
        "Book Bay": "Đặt lịch xưởng",
        "Book Workshop Bay →": "Đặt lịch xưởng dịch vụ →",
        "Bay Duration": "Thời lượng dịch vụ",
        "Bay Time": "Giờ hẹn",
        "Bay Turnaround Summary": "Tóm tắt tiến độ",
        "Book →": "Đặt lịch →",
        "01 · BOOK": "01 · ĐẶT LỊCH",
        "Reserve Cleanroom Bay": "Đặt khu vực phòng sạch",
        "Book a pallet or automated storage bay": "Đặt pallet hoặc vị trí lưu trữ tự động",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "Đặt lịch xưởng dịch vụ — Korsak Performance (Demo ENTIU)",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // ĐẶT LỊCH XƯỞNG (MẪU DEMO)",
        "Request Bay Slot →": "Yêu cầu lịch hẹn xưởng →",
        "Reserve Cleanroom Bay — Voltcraft EV & Detailing (Sample)": "Đặt khu vực phòng sạch — Voltcraft EV & Detailing (Mẫu)",
    },
    "zh-cn": {
        "Book Bay": "预约工位",
        "Book Workshop Bay →": "预约车间服务 →",
        "Bay Duration": "服务时长",
        "Bay Time": "预约时间",
        "Bay Turnaround Summary": "维修周期摘要",
        "Book →": "立即预约 →",
        "01 · BOOK": "01 · 预约",
        "Book a pallet or automated storage bay": "预订托盘或自动存储空间",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "预约车间工位 — Korsak Performance（ENTIU 演示）",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // 车间预约（演示表格）",
        "Request Bay Slot →": "申请车间预约 →",
    },
    "zh-tw": {
        "Book Bay": "預約工位",
        "Book Workshop Bay →": "預約車間服務 →",
        "Bay Duration": "服務時長",
        "Bay Time": "預約時間",
        "Bay Turnaround Summary": "維修週期摘要",
        "Book →": "立即預約 →",
        "01 · BOOK": "01 · 預約",
        "Book a pallet or automated storage bay": "預訂托盤或自動倉儲空間",
        "Book a Workshop Bay — Korsak Performance (ENTIU Demo)": "預約車間工位 — Korsak Performance（ENTIU 演示）",
        "06 // BAY RESERVATION (DEMO FORM)": "06 // 車間預約（演示表格）",
        "Request Bay Slot →": "申請車間預約 →",
    },
}

UI_TERM_OVERRIDES: Dict[str, Dict[str, str]] = {
    "ar": {
        "Health, Safety & CDM 2015": "الصحة والسلامة ولوائح CDM 2015",
        "Book Collection — Albion Express Haulage (Sample)": "حجز استلام الشحنة — Albion Express Haulage (عينة)",
        "Book Collection →": "حجز استلام الشحنة ←",
        "Book Pallet Collection →": "حجز استلام المنصات ←",
        "Book Ocean Slot →": "احجز شحنة بحرية ←",
        "Book Diagnostic Slot": "احجز موعد فحص تشخيصي",
        "We reconcile Stripe, Chargebee, payroll, and corporate cards into clean GAAP financials every single month.": "نقوم بتوفيق مدفوعات Stripe وChargebee وكشوف المرتبات وبطاقات الشركات في بيانات مالية نظيفة وفق مبادئ المحاسبة المقبولة عموماً كل شهر.",
        "Slots": "المواعيد",
        "Northport Freight Lines (Sample) coordinates FCL ocean slots, Euro-6 road linehaul, priority air charter, and CDS customs brokerage under unified milestone tracking.": "تنسق خطوط شحن نورثبورت (نموذج) مواعيد الشحن البحري FCL، والنقل البري Euro-6، والشحن الجوي ذو الأولوية، والتخليص الجمركي CDS تحت تتبع موحد للمراحل.",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "cs": {
        "03 · MEP": "03 · TZB (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Objednat svoz zásilky — Albion Express Haulage (ukázka)",
        "Book Collection →": "Objednat svoz →",
        "Book Ocean Slot →": "Rezervovat námořní přepravu →",
        "Book Diagnostic Slot": "Rezervovat diagnostiku",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
        "Instructing Chambers & Clerks' Room — Bramwell Chambers (Sample)": "Zadání advokátní komoře a kancelář tajemníka — Bramwell Chambers (ukázka)",
    },
    "da": {
        "Book Placement Assessment →": "Book niveautest →",
        "Book Collection — Albion Express Haulage (Sample)": "Bestil afhentning — Albion Express Haulage (eksempel)",
        "Book Collection →": "Bestil afhentning →",
        "Book Ocean Slot →": "Book søfragtplads →",
        "Linear Slot Gullies": "Lineære drænrender",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "Medlemskab — Månedlige klippekort, prioriterede tider og personalefordele — Fade District Studio (eksempel)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Månedlige klippekort, prioriterede tider og personalefordele.",
        "PULSEWAVE ENDURANCE LAB (Sample)": "PULSEWAVE ENDURANCE LAB (eksempel)",
        "Pulsewave Endurance Lab (Sample)": "Pulsewave Endurance Lab (eksempel)",
        "Pulsewave Endurance Lab (Sample) · ENTIU-FITNESS-003": "Pulsewave Endurance Lab (eksempel) · ENTIU-FITNESS-003",
        "HIIT & Boxing Classes — Pulsewave Endurance Lab (Sample)": "HIIT- og boksehold — Pulsewave Endurance Lab (eksempel)",
        "Session Packs — Pulsewave Endurance Lab (Sample)": "Sessionspakker — Pulsewave Endurance Lab (eksempel)",
        "Recovery & Conditioning Bays — Pulsewave Endurance Lab (Sample)": "Restitutions- og konditioneringsstationer — Pulsewave Endurance Lab (eksempel)",
        "VO2 & Zone Testing — Pulsewave Endurance Lab (Sample)": "VO2- og zonetest — Pulsewave Endurance Lab (eksempel)",
    },
    "de": {
        "Lounge": "Aufenthaltsbereich",
        "Book Placement Assessment →": "Einstufungstest buchen →",
        "06 · Book Visit": "06 · Termin buchen",
        "Barrow & Blade · Book Chair": "Barrow & Blade · Stuhl buchen",
        "Book Collection — Albion Express Haulage (Sample)": "Abholung buchen — Albion Express Haulage (Beispiel)",
        "Book Collection →": "Abholung buchen →",
        "Book Ocean Slot →": "Seefrachtplatz buchen →",
        "Book Diagnostic Slot": "Diagnosetermin buchen",
        "Slots": "Zeitfenster",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00, 12:30 oder 18:00 Uhr Studio- und Hybrid-Termine.",
        "PULSEWAVE ENDURANCE LAB (Sample)": "PULSEWAVE ENDURANCE LAB (Beispiel)",
    },
    "el": {
        "03 · MEP": "03 · Η/Μ ΕΓΚΑΤΑΣΤΑΣΕΙΣ (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Κράτηση παραλαβής φορτίου — Albion Express Haulage (Δείγμα)",
        "Book Collection →": "Κράτηση παραλαβής →",
        "Book Pallet Collection →": "Κράτηση παραλαβής παλετών →",
        "Book Ocean Slot →": "Κράτηση θαλάσσιου φορτίου →",
        "Book Diagnostic Slot": "Κράτηση διαγνωστικού ραντεβού",
        "Academic Parchment & Oxford Crimson · 6 Pages · 8 Local Assets": "Ακαδημαϊκή Περγαμηνή & Βυσσινί της Οξφόρδης · 6 Σελίδες · 8 Τοπικά Στοιχεία",
        "Birch Paper, Nordic Blueberry & Ochre · 6 Business Pages": "Χαρτί Σημύδας, Σκανδιναβικό Μύρτιλο & Ώχρα · 6 Επιχειρηματικές Σελίδες",
        "01 · SQUAT & HINGE": "01 · ΚΑΘΙΣΜΑ & ΑΡΘΡΩΣΗ ΙΣΧΙΟΥ",
        "Bramwell Chambers (Sample) is an illustrative set of trial and appellate barristers advising instructing solicitors, corporate boards, and Direct Access clients before the Commercial Court, Chancery Division, and Court of Appeal.": "Το Bramwell Chambers (Δείγμα) είναι ένα ενδεικτικό δικηγορικό σώμα που συμβουλεύει νομικούς, εταιρικά συμβούλια και πελάτες Άμεσης Πρόσβασης ενώπιον του Εμπορικού Δικαστηρίου, του Τμήματος Chancery και του Εφετείου.",
        "Illustrative annual": "Ενδεικτικά ετήσια",
        "yield benchmarks": "σημεία αναφοράς απόδοσης",
        "02 · DC Curve & Derating Trace": "02 · Καμπύλη DC & Ίχνος Μείωσης Ισχύος",
        "Gallery — Savile Passage Shopfront, Vintage Chairs & Heritage Archive — Barrow & Blade Barbers (Sample)": "Συλλογή — Πρόσοψη Savile Passage, Κλασικές Καρέκλες & Αρχείο Κληρονομιάς — Barrow & Blade Barbers (Δείγμα)",
        "Sovereign Wet Shave": "Κλασικό Υγρό Ξύρισμα Sovereign",
        "Sovereign Lounge · Tonics & Blades": "Σαλόνι Sovereign · Τονωτικά & Λεπίδες",
        "Notary & Escrow Milestones": "Ορόσημα Συμβολαιογράφου & Μεσεγγύησης",
        "3D Vectorworks rigging, sightline, and power phase drawings issued 21 days out.": "Σχέδια ανάρτησης 3D Vectorworks, οπτικής γωνίας και φάσεων ισχύος εκδίδονται 21 ημέρες νωρίτερα.",
        "PARTNER, ANTITRUST & FDI · LONDON (SAMPLE)": "ΕΤΑΙΡΟΣ, ΑΝΤΑΓΩΝΙΣΜΟΣ & ΑΜΕΣΕΣ ΞΕΝΕΣ ΕΠΕΝΔΥΣΕΙΣ · ΛΟΝΔΙΝΟ (ΔΕΙΓΜΑ)",
        "Nikon FE Chrome + 50mm f/1.4": "Nikon FE Chrome + 50mm f/1.4",
        "True off-grid islands never export to the public network, avoiding costly rural transformer upgrades while keeping clean generator fallback.": "Τα αυτόνομα συστήματα εκτός δικτύου δεν εξάγουν ποτέ στο δημόσιο δίκτυο, αποφεύγοντας δαπανηρές αναβαθμίσεις αγροτικών μετασχηματιστών και διατηρώντας καθαρή εφεδρεία γεννήτριας.",
        "Pre-Arrival Triage Intake — Beacon 24/7 Animal Hospital (Sample)": "Προ-άφιξη Διαλογή Επειγόντων — Beacon 24/7 Animal Hospital (Δείγμα)",
        "Slots": "Χρονοθυρίδες",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00, 12:30 ή 18:00 δια ζώσης και υβριδικές συνεδρίες.",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "Συνδρομή — Μηνιαία πάσα κουρέματος, προτεραιότητα ραντεβού και προνόμια ομάδας — Fade District Studio (Δείγμα)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Μηνιαία πάσα κουρέματος, προτεραιότητα ραντεβού και προνόμια ομάδας.",
        "Northport Freight Lines (Sample) coordinates FCL ocean slots, Euro-6 road linehaul, priority air charter, and CDS customs brokerage under unified milestone tracking.": "Η Northport Freight Lines (Δείγμα) συντονίζει θαλάσσιες θέσεις φορτίου FCL, οδικές μεταφορές Euro-6, αεροπορική ναύλωση προτεραιότητας και τελωνειακή μεσιτεία CDS υπό ενοποιημένη παρακολούθηση ορόσημων.",
        "Book a Chair Slot at Mercer Alley, Brooklyn — 88 Mercer Alley, Brooklyn, NY.": "Κλείστε ραντεβού καρέκλας στο Mercer Alley, Brooklyn — 88 Mercer Alley, Brooklyn, NY.",
        "11:00 – 19:00 by slot": "11:00 – 19:00 κατόπιν ραντεβού",
        "Driver-based 3-statement forecasts, Series A/B dataroom preparation, and SaaS cohort unit economics updated every month.": "Προβλέψεις 3 καταστάσεων βάσει παραγόντων, προετοιμασία dataroom Series A/B και οικονομικά μονάδας ανά κοόρτη SaaS που ενημερώνονται κάθε μήνα.",
        "3 HARCOURT YARD, INNER TEMPLE, LONDON EC4Y 9BX (SAMPLE)": "3 HARCOURT YARD, INNER TEMPLE, LONDON EC4Y 9BX (ΔΕΙΓΜΑ)",
        "Seeded Campagne & Spelt": "Ψωμί Campagne με σπόρους & όλυρα",
        "Containerized BESS Microgrid": "Κοντεϊνεροποιημένο Μικροδίκτυο BESS",
        "Sample Showcase — Grand tourer cockpit trimmed in vegetable-tanned hide and French-polished burr walnut.": "Δείγμα Παρουσίασης — Καμπίνα grand tourer επενδεδυμένη με δέρμα φυτικής δέψης και γυαλισμένη ριζοκαρυδιά.",
        "Weekend Box (2 Boules + 4 Buns · £18)": "Κουτί Σαββατοκύριακου (2 καρβέλια & 4 ψωμάκια · £18)",
        "Book Chair — Reserve a Chair or Walk-In Waitlist Slot in Soho — Barrow & Blade Barbers (Sample)": "Κράτηση καρέκλας — Κάντε κράτηση καρέκλας ή θέσης αναμονής στο Soho — Barrow & Blade Barbers (Δείγμα)",
        "Flown Line-Array & Sub Arcs": "Αναρτημένα συστήματα Line-Array & Sub Arcs",
        "Nordic Larder, Coastal Foraging & Growers": "Σκανδιναβικό Κελάρι, Παράκτια Τροφοσυλλογή & Καλλιεργητές",
        "Larder Preservation": "Συντήρηση Τροφίμων Κελαριού",
        "Immersion Programmes — Clarendon Language Institute (Sample)": "Προγράμματα Εμβάθυνσης — Clarendon Language Institute (Δείγμα)",
        "04 · PRODUCT UI": "04 · UI ΠΡΟΪΟΝΤΟΣ",
        "06 · PRODUCT UI": "06 · UI ΠΡΟΪΟΝΤΟΣ",
    },
    "es": {
        "Book Ocean Slot →": "Reservar flete marítimo →",
        "Book Diagnostic Slot": "Reservar cita diagnóstica",
        "Book Collection — Albion Express Haulage (Sample)": "Reservar recogida — Albion Express Haulage (muestra)",
        "Book Collection →": "Reservar recogida →",
        "Book Pallet Collection →": "Reservar recogida de palés →",
        "Slots": "Horarios",
    },
    "es-mx": {
        "Clear Process": "Proceso claro",
        "03 · MEP": "03 · INSTALACIONES (MEP)",
        "Book Ocean Slot →": "Reservar flete marítimo →",
        "Book Diagnostic Slot": "Agendar cita diagnóstica",
        "Book Collection — Albion Express Haulage (Sample)": "Programar recolección — Albion Express Haulage (muestra)",
        "Book Collection →": "Programar recolección →",
        "Book Pallet Collection →": "Programar recolección de tarimas →",
        "Slots": "Horarios",
    },
    "fi": {
        "Book Ocean Slot →": "Varaa merirahtipaikka →",
        "Book Collection — Albion Express Haulage (Sample)": "Tilaa nouto — Albion Express Haulage (esimerkki)",
        "Book Collection →": "Tilaa nouto →",
        "Book Pallet Collection →": "Tilaa lavanouto →",
        "Linear Slot Gullies": "Lineaariset lattiakaivot",
        "02 · DC Curve & Derating Trace": "02 · DC-käyrä ja tehon alenemiskäyrä",
        "Slots": "Ajanvarausajat",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00, 12:30 tai 18:00 studio- ja hybridiajat.",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "Jäsenyys — Kuukausikortit, ensisijaiset ajat ja tiimiedut — Fade District Studio (esimerkki)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Kuukausikortit, ensisijaiset ajat ja tiimiedut.",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "fr": {
        "03 · MEP": "03 · LOTS TECHNIQUES (MEP)",
        "Book Ocean Slot →": "Réserver un fret maritime →",
        "Book Diagnostic Slot": "Réserver un rendez-vous diagnostique",
        "QuickBooks Online / Xero": "QuickBooks en ligne / Xero",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
    },
    "fr-ca": {
        "03 · MEP": "03 · MÉCANIQUE ET ÉLECTRICITÉ (MEP)",
        "Book Ocean Slot →": "Réserver un fret maritime →",
        "Book Diagnostic Slot": "Réserver un rendez-vous diagnostique",
        "QuickBooks Online / Xero": "QuickBooks en ligne / Xero",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
    },
    "he": {
        "Sandalwood soaps, badger brushes & bay rum.": "סבוני אלגום, מברשות גילוח משיער גירית ורום מפרץ.",
        "Book Collection — Albion Express Haulage (Sample)": "הזמן איסוף משלוח — Albion Express Haulage (דוגמה)",
        "Book Collection →": "הזמן איסוף ←",
        "Book Ocean Slot →": "הזמן משלוח ימי ←",
        "Book Diagnostic Slot": "קבע תור לאבחון",
        "01 · Trim & Saddlery": "01 · ריפוד ועבודות עור",
        "Every morning at Hearth & Crumb Bakehouse (Sample), our stone-milled heritage wheat and rye doughs rest for thirty-six hours before meeting a steam-injected hearth at 250°C.": "בכל בוקר ב-Hearth & Crumb Bakehouse (דוגמה), בצקי החיטה והשיפון המסורתיים שלנו נחים במשך שלושים ושש שעות לפני כניסתם לתנור אבן עם הזרקת קיטור ב-250°C.",
        "MERCER ALLEY LOOKBOOK ARCHIVE": "ארכיון הקולקציות של MERCER ALLEY",
        "Shokkenki Ticket-Booth Builder (Sample)": "ממשק הזמנות וכרטיסים Shokkenki (דוגמה)",
        "480 electrified reefer gantry slots with automated shore-power fault telemetry and customs inspection bays.": "480 עמדות קירור מחושמלות למכולות עם ניטור תקלות אוטומטי בחיבור חוף ועמדות ביקורת מכס.",
        "45 min — Forest Steam & Scalp (£75)": "45 דקות — אדי יער וטיפול קרקפת (£75)",
        "Cedarwood Scalp Press (+20 min, £32)": "עיסוי קרקפת בעץ ארז (+20 דקות, £32)",
        "Curved fine-pitch LED backdrop, dual-console line array, stage confidence monitors, and dedicated showcaller.": "רקע LED קעור בצפיפות גבוהה, מערך רמקולים דו-קונסולי, מוניטורי במה ומנהל מופע ייעודי.",
        "Øland Sourdough & Cultured Butter": "לחם מחמצת אולנד וחמאה מתורבתת",
        "Kitting & Re-Palletising": "אריזת ערכות וסידור מחדש על משטחים",
        "1500V String Inverter Skids": "ממירי מחרוזת 1500V על משטחי ציוד",
        "Slots": "מועדים",
        "studio slot": "משבצת סטודיו",
        "Calculate Indicative Transit & Slot": "חשב זמן מעבר ומועד משוער",
        "Request Collection Slot →": "בקש מועד איסוף ←",
        "Request Atelier Slot": "בקש מועד באטלייה",
        "Northport Freight Lines (Sample) coordinates FCL ocean slots, Euro-6 road linehaul, priority air charter, and CDS customs brokerage under unified milestone tracking.": "Northport Freight Lines (דוגמה) מתאמת מועדי הובלה ימית FCL, הובלה יבשתית Euro-6, שכר אווירי בעדיפות ועמילות מכס CDS תחת מעקב אבני דרך אחיד.",
        "PULSEWAVE ENDURANCE LAB (Sample)": "מעבדת סיבולת PULSEWAVE (דוגמה)",
        "Most Seed and Series A clean-ups complete historical accrual restatement within 3–4 weeks.": "רוב ניקויי ה-Seed וה-Series A משלימים תיקון צבירה היסטורית בתוך 3–4 שבועות.",
        "Marque, Model & Year": "יצרן, דגם ושנה",
        "East Rose Terrace & Herbal Tea Conservatory": "מרפסת הוורדים המזרחית וחממת תה הצמחים",
        "84% butterfat sheets are locked into chilled détrempe at 14°C for crisp honeycomb layers.": "יריעות 84% שומן חמאה ננעלות בבצק détrempe צונן ב-14°C לשכבות חלת דבש פריכות.",
        "Triage Tier": "דרגת מיון",
        "CEFR Benchmarking": "השוואת תקני CEFR",
        "Upper Hypertrophy & Press": "היפרטרופיה ולחיצה עליונה",
        "Training Floor & Recovery Suite": "רצפת אימונים וסוויטת התאוששות",
    },
    "hi": {
        "ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-001) — Clarendon Language Institute (Sample). Illustrative academic prospectus.": "ENTIU 4.0 संदर्भ डेमो (ENTIU-ACADEMY-001) — क्लेरेंडन भाषा संस्थान (नमूना)। वर्णनात्मक शैक्षणिक विवरणिका।",
        "Book Collection — Albion Express Haulage (Sample)": "पिकअप बुक करें — Albion Express Haulage (नमूना)",
        "Book Collection →": "पिकअप बुक करें →",
        "Book Pallet Collection →": "पैलेट पिकअप बुक करें →",
        "Book Ocean Slot →": "समुद्री माल स्थान बुक करें →",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "hu": {
        "Book Collection — Albion Express Haulage (Sample)": "Felvétel foglalása — Albion Express Haulage (minta)",
        "Book Collection →": "Felvétel foglalása →",
        "Book Pallet Collection →": "Raklapfelvétel foglalása →",
        "Book Ocean Slot →": "Tengeri fuvarhely foglalása →",
        "Linear Slot Gullies": "Lineáris résfolyókák",
        "sACN / Art-Net": "sACN / Art-Net",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00, 12:30 vagy 18:00 stúdió- és hibrid időpontok.",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "Tagság – havi bérletek, elsőbbségi időpontok és személyzeti kedvezmények – Fade District Studio (minta)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Havi bérletek, elsőbbségi időpontok és személyzeti kedvezmények.",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "id": {
        "03 · MEP": "03 · MEP (MEKANIKAL & ELEKTRIKAL)",
        "Narrow-aisle pallet racking and dock-leveler container destuffing for inbound wholesale imports.": "Rak palet lorong sempit dan pembongkaran kontainer dengan perata dermaga untuk impor grosir masuk.",
        "Book Collection — Albion Express Haulage (Sample)": "Pesan Penjemputan — Albion Express Haulage (Contoh)",
        "Book Collection →": "Pesan Penjemputan →",
        "Book Pallet Collection →": "Pesan Penjemputan Palet →",
        "Book Ocean Slot →": "Pesan Ruang Kargo Laut →",
        "Book Diagnostic Slot": "Pesan Jadwal Diagnostik",
        "Slots": "Jadwal",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "Sesi studio & hibrida pukul 08:00, 12:30, atau 18:00.",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "it": {
        "03 · MEP": "03 · IMPIANTI (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Prenota ritiro — Albion Express Haulage (campione)",
        "Book Collection →": "Prenota ritiro →",
        "Book Ocean Slot →": "Prenota spazio marittimo →",
        "Book Diagnostic Slot": "Prenota visita diagnostica",
        "Speaker mic checks, slide deck ingest, and cue-to-cue showcaller run-through.": "Controlli microfoni relatori, acquisizione slide e prova tecnica cue-to-cue con il direttore di scena.",
        "Slots": "Fasce orarie",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "Sessioni in studio e ibride alle 08:00, 12:30 o 18:00.",
    },
    "ja": {
        "Real-time worlds crafted in code and light.": "コードと光で創り出されたリアルタイムの世界。",
        "Book Collection — Albion Express Haulage (Sample)": "集荷を予約 — Albion Express Haulage（サンプル）",
        "Book Collection →": "集荷を予約 →",
        "Book Ocean Slot →": "海上輸送枠を予約 →",
        "Book Diagnostic Slot": "診断予約をする",
        "Silver Gelatin Darkroom & Print Estimator — Silvergrain Documentary (Sample)": "銀塩ゼラチン暗室・プリント見積もり — Silvergrain Documentary（サンプル）",
        "Helios AI — Brand & Web Platform — KINETIK STUDIO (ENTIU Demo)": "Helios AI — ブランド & Web プラットフォーム — KINETIK STUDIO (ENTIU デモ)",
        "New Project Brief (Demo) — KINETIK STUDIO (ENTIU Demo)": "新しいプロジェクト概要（デモ）— KINETIK STUDIO (ENTIU デモ)",
        "Wisycom / Axient": "Wisycom / Axient",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "ko": {
        "Four House Soup Profiles (Sample)": "네 가지 하우스 수프 프로필(샘플)",
        "Book Collection — Albion Express Haulage (Sample)": "픽업 예약 — Albion Express Haulage(샘플)",
        "Book Collection →": "픽업 예약 →",
        "Book Pallet Collection →": "팔레트 픽업 예약 →",
        "Book Ocean Slot →": "해상 운송 예약 →",
        "Book Diagnostic Slot": "진단 예약하기",
        "ETSF Bonded Warehousing": "ETSF 보세 창고 보관",
        "Coachbuilt Preservation for Historic Grand Tourers": "역사적인 그랜드 투어러를 위한 코치빌트(Coachbuilt) 보존",
    },
    "nl": {
        "A1 — Beginner": "A1 — Basisniveau",
        "03 · MEP": "03 · INSTALLATIETECHNIEK (MEP)",
        "Book Stay": "Verblijf boeken",
        "Book Collection": "Afhaling boeken",
        "Book Same-Day Collection": "Afhaling op dezelfde dag boeken",
        "Book Collection — Albion Express Haulage (Sample)": "Afhaling boeken — Albion Express Haulage (voorbeeld)",
        "Book Collection →": "Afhaling boeken →",
        "Book Pallet Collection →": "Palletafhaling boeken →",
        "Book Placement Assessment →": "Niveautest inplannen →",
        "Book Physician Consult": "Artsconsult inplannen",
        "Book Ocean Slot →": "Zeevrachtplaats boeken →",
        "Book Diagnostic Slot": "Diagnose-afspraak boeken",
        "06 · Book Visit": "06 · Bezoek boeken",
        "Barrow & Blade · Book Chair": "Barrow & Blade · Stoel boeken",
        "Book Selection": "Selectie boeken",
        "Book Counsel Briefing": "Adviesgesprek boeken",
        "Book Brooklyn Slot": "Brooklyn-afspraak boeken",
        "Book Priority Slot →": "Prioriteitsafspraak boeken →",
        "Book Smile Assessment": "Lachbeoordeling boeken",
        "Book Survey — Helios Roof & Storage (Sample)": "Inspectie boeken — Helios Dak & Opslag (Voorbeeld)",
        "Book an illustrative": "Boek een vrijblijvende",
        "Book Survey / Assessment →": "Inspectie / Beoordeling boeken →",
        "Book Site Assessment →": "Locatiebeoordeling boeken →",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00, 12:30 of 18:00 studio- en hybride sessies.",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "no": {
        "Book Placement Assessment →": "Bestill nivåvurdering →",
        "Book Collection — Albion Express Haulage (Sample)": "Bestill henting — Albion Express Haulage (eksempel)",
        "Book Collection →": "Bestill henting →",
        "Book Ocean Slot →": "Bestill sjøfraktplass →",
        "Request Calm Slot": "Be om rolig time",
        "Linear Slot Gullies": "Lineære slissrenner",
        "Slots": "Tidspunkt",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08.00, 12.30 eller 18.00 studio- og hybridøkter.",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "Medlemskap – månedlige klippekort, prioriterte tider og mannskapsfordeler – Fade District Studio (eksempel)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Månedlige klippekort, prioriterte tider og mannskapsfordeler.",
        "Book a Chair Slot at Mercer Alley, Brooklyn — 88 Mercer Alley, Brooklyn, NY.": "Bestill time på stol hos Mercer Alley, Brooklyn – 88 Mercer Alley, Brooklyn, NY.",
        "11:00 – 19:00 by slot": "11:00 – 19:00 etter avtale",
        "HIIT & Boxing Classes — Pulsewave Endurance Lab (Sample)": "HIIT- og boksekurs – Pulsewave Endurance Lab (eksempel)",
        "Recovery & Conditioning Bays — Pulsewave Endurance Lab (Sample)": "Restitusjons- og kondisjoneringsstasjoner — Pulsewave Endurance Lab (eksempel)",
        "VO2 & Zone Testing — Pulsewave Endurance Lab (Sample)": "VO2- og sonetesting — Pulsewave Endurance Lab (eksempel)",
    },
    "pl": {
        "03 · MEP": "03 · INSTALACJE (MEP)",
        "06 · Book Visit": "06 · Umów wizytę",
        "Book Collection — Albion Express Haulage (Sample)": "Zamów odbiór — Albion Express Haulage (próbka)",
        "Book Collection →": "Zamów odbiór →",
        "Book Ocean Slot →": "Zarezerwuj fracht morski →",
        "22 crew + Showcaller": "22 osoby ekipy + inspicjent (Showcaller)",
        "Curved fine-pitch LED backdrop, dual-console line array, stage confidence monitors, and dedicated showcaller.": "Zakrzywiony ekran LED o drobnym skoku piksela, system liniowy z dwiema konsolami, monitory odsłuchowe i dedykowany inspicjent (showcaller).",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00, 12:30 lub 18:00 — terminy stacjonarne i hybrydowe.",
        "Northport Freight Lines (Sample) coordinates FCL ocean slots, Euro-6 road linehaul, priority air charter, and CDS customs brokerage under unified milestone tracking.": "Northport Freight Lines (Przykładowe) koordynuje fracht morski FCL, liniowe przewozy drogowe Euro-6, priorytetowy czarter lotniczy i obsługę celną CDS w ramach zunifikowanego śledzenia kamieni milowych.",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "pt": {
        "03 · MEP": "03 · INSTALAÇÕES (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Reservar recolha — Albion Express Haulage (amostra)",
        "Book Collection →": "Reservar recolha →",
        "Book Pallet Collection →": "Reservar recolha de paletes →",
        "Book Ocean Slot →": "Reservar frete marítimo →",
        "Book Diagnostic Slot": "Reservar consulta de diagnóstico",
        "Slots": "Horários",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08h00, 12h30 ou 18h00 — sessões presenciais e híbridas.",
    },
    "pt-br": {
        "03 · MEP": "03 · INSTALAÇÕES (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Agendar coleta — Albion Express Haulage (amostra)",
        "Book Collection →": "Agendar coleta →",
        "Book Pallet Collection →": "Agendar coleta de paletes →",
        "Book Ocean Slot →": "Reservar frete marítimo →",
        "Book Diagnostic Slot": "Agendar consulta diagnóstica",
        "Slots": "Horários",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08h00, 12h30 ou 18h00 — sessões presenciais e híbridas.",
    },
    "ro": {
        "Belvedere Glass Residence — Vanguard Prime Estates (ENTIU Demo)": "Reședința de sticlă Belvedere — Vanguard Prime Estates (Demo ENTIU)",
        "03 · MEP": "03 · INSTALAȚII (MEP)",
        "Book Placement Assessment →": "Programează testul de plasare →",
        "Book Collection — Albion Express Haulage (Sample)": "Programează ridicarea — Albion Express Haulage (eșantion)",
        "Book Collection →": "Programează ridicarea →",
        "Book Ocean Slot →": "Rezervă transport maritim →",
        "Book Diagnostic Slot": "Rezervă programare diagnostic",
    },
    "ru": {
        "Book Collection — Albion Express Haulage (Sample)": "Заказать забор груза — Albion Express Haulage (образец)",
        "Book Collection →": "Заказать забор груза →",
        "Book Pallet Collection →": "Заказать забор паллет →",
        "Book Ocean Slot →": "Забронировать морскую перевозку →",
        "Book Diagnostic Slot": "Записаться на диагностику",
        "SHEET 04 / MECHANICAL FIELD KIT · CLA LOGGED": "ЛИСТ 04 / ПОЛЕВОЙ МЕХАНИЧЕСКИЙ КОМПЛЕКТ · ЖУРНАЛ CLA",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "sk": {
        "03 · MEP": "03 · TZB (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Objednať zvoz zásielky — Albion Express Haulage (ukážka)",
        "Book Collection →": "Objednať zvoz →",
        "Book Pallet Collection →": "Objednať paletový zvoz →",
        "Book Ocean Slot →": "Rezervovať námornú prepravu →",
        "Book Diagnostic Slot": "Rezervovať diagnostiku",
        "Reserve a Chair or Walk-In Waitlist Slot in Soho — 11 Savile Passage, Soho, London.": "Rezervujte si kreslo alebo miesto na čakacej listine bez objednania v Soho – 11 Savile Passage, Soho, Londýn.",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "sv": {
        "Book Placement Assessment →": "Boka nivåbedömning →",
        "Book Collection — Albion Express Haulage (Sample)": "Boka upphämtning — Albion Express Haulage (exempel)",
        "Book Collection →": "Boka upphämtning →",
        "Book Ocean Slot →": "Boka sjöfraktplats →",
        "Curved fine-pitch LED backdrop, dual-console line array, stage confidence monitors, and dedicated showcaller.": "Böjd högupplöst LED-fond, dubbla konsoler med line array, scenmonitorer och dedikerad showcaller.",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "Medlemskap — Månatliga klippkort, prioriterade tider och personalförmåner — Fade District Studio (exempel)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Månatliga klippkort, prioriterade tider och personalförmåner.",
        "11:00 – 19:00 by slot": "11:00 – 19:00 efter tidsbokning",
        "PULSEWAVE ENDURANCE LAB (Sample)": "PULSEWAVE ENDURANCE LAB (exempel)",
        "Pulsewave Endurance Lab (Sample)": "Pulsewave Endurance Lab (exempel)",
        "Recovery & Conditioning Bays — Pulsewave Endurance Lab (Sample)": "Återställnings- och konditioneringsstationer — Pulsewave Endurance Lab (exempel)",
        "VO2 & Zone Testing — Pulsewave Endurance Lab (Sample)": "VO2- och zontestning — Pulsewave Endurance Lab (exempel)",
    },
    "th": {
        "Health, Safety & CDM 2015": "สุขภาพ ความปลอดภัย และ CDM 2015",
        "03 · MEP": "03 · งานระบบวิศวกรรม (MEP)",
        "NBS-Aligned Tender Schedules · Open-Book Preliminaries · +44 20 7946 0392": "ตารางการประมูลที่สอดคล้องกับ NBS · รายการงานเบื้องต้นแบบเปิดเผยต้นทุน · +44 20 7946 0392",
        "Book Ocean Slot →": "จองพื้นที่ขนส่งทางเรือ →",
        "Book Collection — Albion Express Haulage (Sample)": "จองรถเข้ารับสินค้า — Albion Express Haulage (ตัวอย่าง)",
        "Book Collection →": "จองรถเข้ารับสินค้า →",
        "Book Pallet Collection →": "จองรถเข้ารับพาเลท →",
        "Book Diagnostic Slot": "จองคิวตรวจวินิจฉัย",
        "Ardèche chestnut purée folded into whipped mascarpone cream ($7.50).": "น้ำซุปข้นเกาลัด Ardèche ผสมครีมมาสคาร์โปเนวิป ($7.50)",
        "Seeded Rugbrød": "ขนมปังเมล็ดธัญพืช Rugbrød",
        "Whole & pre-sliced seeded rugbrød tins": "ขนมปัง Rugbrød เมล็ดธัญพืชแบบทั้งก้อนและสไลซ์",
        "Charred Leek & Hazelnut Velouté": "ซุปข้นต้นกระเทียมย่างและเฮเซลนัต Velouté",
        "Poolish Baguette de Tradition": "ขนมปัง Baguette de Tradition สูตร Poolish",
        "Slots": "ช่วงเวลา",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "สมาชิก — บัตรตัดผมรายเดือน สิทธิ์จองเวลาพิเศษ และสิทธิประโยชน์ทีม — Fade District Studio (ตัวอย่าง)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "บัตรตัดผมรายเดือน สิทธิ์จองเวลาพิเศษ และสิทธิประโยชน์ทีม",
        "11:00 – 19:00 by slot": "11:00 – 19:00 น. ตามรอบนัดหมาย",
        "CAA Known Consignor or dual-view X-ray screening at airport shed.": "ผู้ส่งสินค้าที่ได้รับการรับรอง CAA (Known Consignor) หรือการตรวจเอกซเรย์แบบสองมุมมองที่คลังสินค้าสนามบิน",
    },
    "tr": {
        "03 · MEP": "03 · MEKANİK & ELEKTRİK (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Alım Ayırt — Albion Express Haulage (Örnek)",
        "Book Collection →": "Alım Ayırt →",
        "Book Pallet Collection →": "Palet Alımı Ayırt →",
        "Book Ocean Slot →": "Deniz Yükü Yeri Ayırt →",
        "Book Diagnostic Slot": "Tanı Randevusu Al",
        "Slots": "Zaman Dilimleri",
    },
    "uk": {
        "03 · MEP": "03 · ІНЖЕНЕРНІ МЕРЕЖІ (MEP)",
        "Book Collection — Albion Express Haulage (Sample)": "Замовити забір вантажу — Albion Express Haulage (зразок)",
        "Book Collection →": "Замовити забір →",
        "Book Pallet Collection →": "Замовити забір палет →",
        "Book Ocean Slot →": "Забронювати морське перевезення →",
        "Book Diagnostic Slot": "Записатися на діагностику",
        "Full UK / Euro Pallet": "Повна UK / Євро палета",
        "Illustrative Studio Contact": "Ілюстративні контакти студії",
        "Instructing Chambers & Clerks' Room — Bramwell Chambers (Sample)": "Доручення колегії адвокатів та канцелярія — Bramwell Chambers (зразок)",
        "HV Cell SoH & Thermal Printout": "Звіт SOH високовольтних комірок та тепловізійна роздруківка",
        "Fade District · Fade Menu": "Fade District · Меню стрижок Fade",
        "Tech & IP · R&D Centre": "Технології та IP · Центр досліджень і розробок (R&D)",
        "Mult-box XLR press split": "Сплітер-бокс Multi-box XLR для преси",
        "QuickBooks Online / Xero": "QuickBooks Online / Xero",
    },
    "vi": {
        "Email *": "Thư điện tử *",
        "Book Collection — Albion Express Haulage (Sample)": "Đặt lịch lấy hàng — Albion Express Haulage (Mẫu)",
        "Book Collection →": "Đặt lịch lấy hàng →",
        "Book Pallet Collection →": "Đặt lịch lấy pallet →",
        "Book Ocean Slot →": "Đặt chỗ vận chuyển đường biển →",
        "Book Diagnostic Slot": "Đặt lịch chẩn đoán",
        "Slots": "Khung giờ",
    },
    "zh-cn": {
        "Henrik Lindqvist": "亨里克·林德奎斯特",
        "Select assortment...": "选择品类组合...",
        "Active contiguous mandates (Sample)": "活跃连片委托项目（示例）",
        "Black-tie fundraising dinners staged inside listed galleries with conservation-grade lighting rigs.": "在配有文物保护级照明设备的一级保护画廊内举办的黑领结筹款晚宴。",
        "Preferred stock financings, secondary tender offers, and SAFE-to-priced-round conversions for AI and fintech issuers.": "面向人工智能和金融科技发行人的优先股融资、二级市场要约收购及 SAFE 转定价轮融资转换。",
        "Book Placement Assessment →": "预约分级评估 →",
        "06 · Book Visit": "06 · 预约到店",
        "Book Collection — Albion Express Haulage (Sample)": "预约取件 — Albion Express Haulage（样本）",
        "Book Collection →": "预约取件 →",
        "Book Pallet Collection →": "预约托盘取件 →",
        "Book Ocean Slot →": "预订海运舱位 →",
        "Book Diagnostic Slot": "预约诊断时段",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00、12:30 或 18:00 工作室与混合时段。",
        "Slots": "时段",
        "Meridian Cloud Infrastructure Acquisition": "Meridian 云基础设施收购",
        "sACN / Art-Net": "sACN / Art-Net",
        "Book Smile Assessment — Alignia Smile Studio (Sample)": "预约微笑评估 — Alignia Smile Studio（样本）",
    },
    "zh-tw": {
        "Fine-grain 100 ISO emulsions paired with overcast Yorkshire skylight across fourteen workshops.": "細顆粒 100 感光度乳劑，結合十四個工作坊中的陰天約克郡天光。",
        "Strategic maritime gateway hubs": "戰略性海運門戶樞紐",
        "Atlantic Container Gateway": "大西洋貨櫃門戶",
        "Book Placement Assessment →": "預約分級評估 →",
        "06 · Book Visit": "06 · 預約到店",
        "Book Collection — Albion Express Haulage (Sample)": "預約取件 — Albion Express Haulage（樣本）",
        "Book Collection →": "預約取件 →",
        "Book Pallet Collection →": "預約棧板取件 →",
        "Book Ocean Slot →": "預訂海運艙位 →",
        "Book Diagnostic Slot": "預約診斷時段",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "08:00、12:30 或 18:00 工作室與混合時段。",
        "Slots": "時段",
        "sACN / Art-Net": "sACN / Art-Net",
        "Book Smile Assessment — Alignia Smile Studio (Sample)": "預約微笑評估 — Alignia Smile Studio（範例）",
        "PL · DE · NL · UK": "PL · DE · NL · UK",
    },
}

_ITER8_UI_TERM_OVERRIDES: Dict[str, Dict[str, str]] = {
    "ar": {
        "Country Mill Boule (900g)": "خبز بول ريفي مطحون على الحجر (900 جم)",
        "CRE": "العقارات التجارية (CRE)",
        "Flagship CBD HQ": "المقر الرئيسي في منطقة الأعمال المركزية (CBD)",
        "SENIOR JUNIOR · CALL 2009 (SAMPLE)": "محامٍ أقدم (Junior Counsel) · استدعاء 2009 (نموذج)",
        "Senior Junior (10+ yrs Call)": "محامٍ أقدم (Junior Counsel · خبرة +10 سنوات)",
        "SENIOR JUNIOR · CALL 2012 (SAMPLE)": "محامٍ أقدم (Junior Counsel) · استدعاء 2012 (نموذج)",
        "Template ENTIU-PHOTO-002 · Contact-Sheet Paper & Darkroom Red · 6 Pages · 8 Local Assets": "قالب ENTIU-PHOTO-002 · ورق لوحة التلامس وأحمر الغرفة المظلمة · 6 صفحات · 8 أصول محلية",
        "250 kWp + 215 kWh BESS": "250 كيلوواط ذروة + 215 كيلوواط ساعة BESS",
        "800 kWp + 1.0 MWh BESS": "800 كيلوواط ذروة + 1.0 ميجاواط ساعة BESS",
        "2.5 MWp + 4.0 MWh BESS": "2.5 ميجاواط ذروة + 4.0 ميجاواط ساعة BESS",
        "BESS container": "حاوية BESS",
        "BESS Block": "وحدة BESS",
        "EPC & BESS": "EPC و BESS",
        "PVT thermal &": "الألواح الحرارية الكهروضوئية (PVT) و",
        "Site Safety & CDM Compliance — Foundry Works Contracting (Sample)": "سلامة الموقع والامتثال للوائح CDM — Foundry Works Contracting (نموذج)",
        "Three-pillar CDM protocol": "بروتوكول CDM ثلاثي الركائز",
        "Palette Board": "لوحة الألوان",
        "Billing processor (Stripe, Chargebee, manual)": "معالج الفوترة (Stripe، Chargebee، يدوي)",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Request Chair Slot": "طلب موعد كرسي",
        "Book Brooklyn Slot": "احجز موعد بروكلين",
        "studio slot": "موعد الاستوديو",
        "Request Calm Slot": "طلب موعد هادئ",
        "Request Site Survey Slot": "طلب موعد معاينة الموقع",
        "Request Assessment Slot": "طلب موعد تقييم",
        "Request Intro Slot": "طلب موعد تعريفي",
        "Calculate Indicative Transit & Slot": "احسب مدة العبور والموعد التقديري",
        "From heavy-duty skeletal container chassis to regional box-van distribution, our dispatch coordinators pre-book port VBS slots before vessel arrival to eliminate quay demurrage.": "من شاسيهات الحاويات الهيكلية الثقيلة إلى التوزيع الإقليمي بالشاحنات الصندوقية، يحجز منسقو الإرسال لدينا مواعيد نظام حجز المركبات (VBS) بالميناء مسبقاً قبل وصول السفينة لتفادي غرامات التأخير على الرصيف.",
        "480 electrified reefer gantry slots with automated shore-power fault telemetry and customs inspection bays.": "480 خانة رافعة جسرية مبردة مكهربة مزودة بقياس آلي لأعطال الطاقة الشاطئية ومحطات التفتيش الجمركي.",
        "Mixed-SKU pallet assembly, shrink-wrapping, and timed supermarket RDC slot delivery.": "تجميع منصات SKU المختلطة، والتغليف الحراري، والتوصيل وفق مواعيد مراكز توزيع السوبرماركت (RDC).",
        "Request Collection Slot →": "طلب موعد الاستلام ←",
        "Book Priority Slot →": "احجز موعد الأولوية ←",
        "Request Atelier Slot": "طلب موعد الأتيلييه",
        "Request Referral Slot": "طلب موعد إحالة",
        "Request Placement Slot →": "طلب موعد تحديد المستوى ←",
        "Reserve a Cleanroom or HV Lab Slot": "احجز موعداً في الغرفة النظيفة أو مختبر الجهد العالي",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "التسليم في نفس اليوم قياسي لفحوصات بطاريات الجهد العالي؛ وتشمل مواعيد السيراميك وحماية الطلاء PPF شحناً داخلياً بقدرة 11 كيلوواط قبل الاستلام.",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "خانات الحاويات المبردة ذات الجو المتحكم به (CA) النشطة مع قياس احتياطي للطاقة وأولوية التفريغ في الميناء.",
        "Share building address, primary facade bearing, and completion dates. Our producers verify solar azimuth windows and clear-sky weather standby slots.": "شارك عنوان المبنى واتجاه الواجهة الرئيسية وتواريخ الإنجاز. يتحقق منتجونا من نوافذ السمت الشمسي ومواعيد التصوير الاحتياطية في الطقس الصحو.",
        "Gondola Ski-In Suite (€420/nt)": "جناح Gondola Ski-In (420 €/لليلة)",
        "Quarter Loft ($340/nt)": "لوفت Quarter (340 $/لليلة)",
        "Arched Corner Studio ($470/nt)": "استوديو الزاوية المقوّس (470 $/لليلة)",
        "Penthouse Picture Suite ($590/nt)": "جناح Penthouse Picture (590 $/لليلة)",
    },
    "cs": {
        "Savile Passage": "Savile Passage",
        "ENTIU 4.0 Reference Demo (ENTIU-PHOTO-003) — Illustrative Commercial Architecture & Editorial brand. Replace with your business details.": "Referenční demo ENTIU 4.0 (ENTIU-PHOTO-003) — Ilustrativní značka komerční architektury a redakční fotografie. Nahraďte údaji vaší firmy.",
        "250 kWp + 215 kWh BESS": "250 kWp + 215 kWh BESS",
        "Slots": "Časové termíny",
        "MEP": "TZB (MEP)",
        "Exposed MEP Services": "Přiznané rozvody TZB (MEP)",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Book Trial Pass — Pulsewave Endurance Lab (Sample)": "Rezervace zkušebního vstupu — Pulsewave Endurance Lab (ukázka)",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Helios AI — Brand & Web Platform — KINETIK STUDIO (ENTIU Demo)": "Helios AI — Značka a webová platforma — KINETIK STUDIO (ENTIU Demo)",
        "Senior Property Advisors — Vanguard Prime Estates (ENTIU Demo)": "Seniorní realitní poradci — Vanguard Prime Estates (ENTIU Demo)",
        "Belvedere Glass Residence — Vanguard Prime Estates (ENTIU Demo)": "Prosklená rezidence Belvedere — Vanguard Prime Estates (ENTIU Demo)",
        "The Horizon Terrace Suite — Aurelia Coastal Hotel (ENTIU Demo)": "Apartmá Horizon Terrace — Aurelia Coastal Hotel (ENTIU Demo)",
        "NetSuite / Multi-Entity": "NetSuite / více entit",
    },
    "da": {
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Prime Residential Brokerage — Vanguard Prime Estates (ENTIU Demo)": "Eksklusiv boligmægler — Vanguard Prime Estates (ENTIU Demo)",
        "Helios AI — Brand & Web Platform — KINETIK STUDIO (ENTIU Demo)": "Helios AI — Brand & webplatform — KINETIK STUDIO (ENTIU Demo)",
        "Vehicle Diagnostics Lab — Korsak Performance (ENTIU Demo)": "Køretøjsdiagnoselaboratorium — Korsak Performance (ENTIU Demo)",
        "Belvedere Glass Residence — Vanguard Prime Estates (ENTIU Demo)": "Belvedere Glasresidens — Vanguard Prime Estates (ENTIU Demo)",
        "The Limestone Terrace — Aurelia Coastal Hotel (ENTIU Demo)": "Kalkstensterrassen — Aurelia Coastal Hotel (ENTIU Demo)",
        "Saltwater Spa & Wellness — Aurelia Coastal Hotel (ENTIU Demo)": "Saltvandsspa & Wellness — Aurelia Coastal Hotel (ENTIU Demo)",
        "NetSuite / Multi-Entity": "NetSuite / multi-enhed",
    },
    "de": {
        "Request Placement Slot →": "Einstufungstermin anfragen →",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "Die Übergabe am selben Tag ist bei HV-Batterieprüfungen Standard; Keramik- und PPF-Termine umfassen eine 11-kW-Innenladung vor der Abholung.",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Monatliche Cut-Pässe, Prioritätstermine und Crew-Vergünstigungen.",
        "MEP": "TGA (MEP)",
        "Two-day mirin-cured soft-yolk eggs plated with sesame-dressed sea greens.": "Zwei Tage lang in Mirin gebeiztes weiches Eigelb, angerichtet mit Sesam-Meeresgemüse.",
        "250 kWp + 215 kWh BESS": "250 kWp + 215 kWh BESS",
    },
    "el": {
        "Unified 40 enterprise modules under one accessible token grammar and Figma-to-CSS pipeline.": "Ενοποίησε 40 επιχειρηματικές ενότητες κάτω από μια προσβάσιμη γραμματική tokens και ροή Figma-to-CSS.",
        "Template ID: ENTIU-AUTO-002 — Illustrative classic restoration showcase. Replace all copy, sample rates, and contact records before deployment.": "Template ID: ENTIU-AUTO-002 — Ενδεικτική παρουσίαση κλασικής αναστήλωσης. Αντικαταστήστε όλα τα κείμενα, τις ενδεικτικές τιμές και τα στοιχεία επικοινωνίας πριν από τη δημοσίευση.",
        "Measured cheek geometry, moustache shears, and cedarwood conditioning oil massage.": "Μετρημένη γεωμετρία ζυγωματικών, ψαλίδι μουστακιού και μασάζ με μαλακτικό έλαιο κέδρου.",
        "Curl-by-curl dry shaping tailored for natural movement and air-dry longevity.": "Στεγνό φορμάρισμα μπούκλα με μπούκλα προσαρμοσμένο για φυσική κίνηση και διάρκεια στο φυσικό στέγνωμα.",
        "Passive-House Wall U-Value & Heating Estimator": "Υπολογιστής συντελεστή U τοίχου παθητικής κατοικίας & θέρμανσης",
        "Foundry Works Contracting (Sample) delivers heavy-gauge warehouse conversions, core MEP renewals, and high-spec commercial interiors under fixed-programme principal contracting.": "Η Foundry Works Contracting (Δείγμα) υλοποιεί μετατροπές βιομηχανικών αποθηκών, ανανεώσεις βασικών Η/Μ εγκαταστάσεων (MEP) και επαγγελματικούς χώρους υψηλών προδιαγραφών με εργολαβία σταθερού χρονοδιαγράμματος.",
        "Six Core Contracting Trades": "Έξι Βασικές Κατασκευαστικές Ειδικότητες",
        "Solmar Coastal": "Solmar Coastal",
        "Daylit conservatory vows framed by living olive trees and acoustic string trios.": "Όρκους θερμοκηπίου με φως ημέρας πλαισιωμένους από ελιές και ακουστικό τρίο εγχόρδων.",
        "24m curved ROE LED backdrop, 16-channel RF wireless, and live English/French simultaneous interpretation booths.": "Καμπύλη οθόνη ROE LED 24 μέτρων, ασύρματο σύστημα RF 16 καναλιών και καμπίνες ταυτόχρονης διερμηνείας αγγλικών/γαλλικών.",
        "Heart-Rate Driven Conditioning And Athletic Engine Lab": "Εργαστήριο Φυσικής Κατάστασης & Αθλητικής Απόδοσης βάσει Καρδιακού Ρυθμού",
        "Unlimited classes + open erg & bag bay": "Απεριόριστα μαθήματα + ελεύθερη πρόσβαση στη ζώνη εργομέτρων & σάκων πυγμαχίας",
        "Aurelia Coastal Hotel": "Aurelia Coastal Hotel",
        "Alpine Chalet Suite (€420/nt)": "Σουίτα Alpine Chalet (420 €/διανυκτέρευση)",
        "Forest Residence (€580/nt)": "Δασική Κατοικία (580 €/διανυκτέρευση)",
        "Bergblick Ridge Loft (€890/nt)": "Bergblick Ridge Loft (890 €/διανυκτέρευση)",
        "Calculate Indicative Transit & Slot": "Υπολογισμός Ενδεικτικού Χρόνου Μεταφοράς & Παραλαβής",
        "From heavy-duty skeletal container chassis to regional box-van distribution, our dispatch coordinators pre-book port VBS slots before vessel arrival to eliminate quay demurrage.": "Από βαρέα σασί μεταφοράς εμπορευματοκιβωτίων έως περιφερειακή διανομή με κλειστά φορτηγά, οι συντονιστές μας προκρατούν χρονοθυρίδες λιμένα VBS πριν από την άφιξη του πλοίου για την αποφυγή σταλιών προκυμαίας.",
        "Harbor Navy, Signal Orange & Manifest White · 6 Pages": "Ναυτικό Μπλε Λιμανιού, Πορτοκαλί Σήμανσης & Λευκό Δηλωτικού · 6 Σελίδες",
        "480 electrified reefer gantry slots with automated shore-power fault telemetry and customs inspection bays.": "480 ηλεκτροδοτούμενες θέσεις γερανογέφυρας ψυγείων με αυτοματοποιημένη τηλεμετρία σφαλμάτων ρεύματος ξηράς και σταθμούς τελωνειακού ελέγχου.",
        "Log your fault and postcode for an immediate duty-engineer callback (illustrative demo form).": "Καταχωρίστε τη βλάβη και τον ταχυδρομικό σας κώδικα για άμεση επανάκληση από τεχνικό υπηρεσίας (ενδεικτική φόρμα επίδειξης).",
        "Book Chassis Assessment — Brooklands Heritage Motors (Sample)": "Κράτηση ελέγχου πλαισίου — Brooklands Heritage Motors (Δείγμα)",
        "Reserve a Cleanroom or HV Lab Slot": "Κράτηση ραντεβού σε Cleanroom ή Εργαστήριο Υψηλής Τάσης",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "Η αυθημερόν παράδοση είναι στάνταρ για τους ελέγχους μπαταριών HV· τα ραντεβού κεραμικής επίστρωσης και PPF περιλαμβάνουν εσωτερική φόρτιση 11 kW πριν από την παραλαβή.",
        "Reserve a Chair or Walk-In Waitlist Slot in Soho — 11 Savile Passage, Soho, London.": "Κάντε κράτηση καρέκλας ή θέσης στη λίστα αναμονής στο Soho — 11 Savile Passage, Soho, Λονδίνο.",
        "Describe loading bay access, target start month, and tender deadline...": "Περιγράψτε την πρόσβαση στην αποβάθρα φόρτωσης, τον επιθυμητό μήνα έναρξης και την προθεσμία προσφοράς...",
        "MEP": "Η/Μ Εγκαταστάσεις (MEP)",
        "Exposed MEP Services": "Εμφανείς Η/Μ Εγκαταστάσεις (MEP)",
        "Book Smile Assessment — Alignia Smile Studio (Sample)": "Κράτηση αξιολόγησης χαμόγελου — Alignia Smile Studio (Δείγμα)",
        "Pre-treatment lipid replenishment preparing reactive skin for clinical peels or light-based sessions.": "Προ-θεραπευτική αναπλήρωση λιπιδίων που προετοιμάζει το ευαίσθητο δέρμα για κλινικά πίλινγκ ή θεραπείες φωτός.",
        "Villa Cala Serena Dossier — Solmar Coastal Properties (Sample)": "Φάκελος Villa Cala Serena — Solmar Coastal Properties (Δείγμα)",
        "Illustrative Profit Band": "Ενδεικτικό Εύρος Κέρδους",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Book Your Intro Reformer Or Private Session": "Κλείστε την εισαγωγική συνεδρία Reformer ή ιδιωτική συνεδρία",
        "Book Trial Pass — Pulsewave Endurance Lab (Sample)": "Κράτηση δοκιμαστικού πάσου — Pulsewave Endurance Lab (Δείγμα)",
        "Continue to Book Stay →": "Συνέχεια στην κράτηση διαμονής →",
        "Gondola Ski-In Suite (€420/nt)": "Σουίτα Gondola Ski-In (420 €/διανυκτέρευση)",
        "From quiet stone-lobby check-in to gallery passes and late checkout, our concierge desk prepares each stay personally.": "Από το ήσυχο check-in στο πέτρινο λόμπι έως τις κάρτες μουσείων και την καθυστερημένη αναχώρηση, το concierge μας οργανώνει κάθε διαμονή προσωπικά.",
        "Quarter Loft ($340/nt)": "Quarter Loft (340 $/διανυκτέρευση)",
        "Arched Corner Studio ($470/nt)": "Arched Corner Studio (470 $/διανυκτέρευση)",
        "Penthouse Picture Suite ($590/nt)": "Ρετιρέ Picture Suite (590 $/διανυκτέρευση)",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "Ενεργές θέσεις ψυγείων ελεγχόμενης ατμόσφαιρας (CA) με εφεδρική τηλεμετρία ισχύος και προτεραιότητα εκφόρτωσης λιμένα.",
        "Double-bath fixing, hypo clearing agent, and 60-minute archival slot washing on double-weight 255gsm Ilford Multigrade FB Classic and Warmtone.": "Διπλό λουτρό στερέωσης, παράγοντας καθαρισμού υποθειώδους (hypo) και αρχειακή πλύση 60 λεπτών σε χαρτί διπλού βάρους 255 gsm Ilford Multigrade FB Classic και Warmtone.",
        "Share building address, primary facade bearing, and completion dates. Our producers verify solar azimuth windows and clear-sky weather standby slots.": "Κοινοποιήστε τη διεύθυνση του κτιρίου, τον προσανατολισμό της κύριας όψης και τις ημερομηνίες ολοκλήρωσης. Οι παραγωγοί μας επαληθεύουν τα παράθυρα ηλιακού αζιμουθίου και τις εφεδρικές ημερομηνίες αίθριου καιρού.",
        "22mm & 28mm copper distribution lines lagged with fibreglass sleeves.": "Χάλκινες γραμμές διανομής 22 mm & 28 mm μονωμένες με περιβλήματα υαλοβάμβακα.",
        "Linear Slot Gullies": "Γραμμικά κανάλια απορροής σχισμής",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Stagecraft Live": "Stagecraft Live",
        "Force-curve stroke feedback for sustainable 500m pacing splits.": "Ανατροφοδότηση καμπύλης δύναμης για βιώσιμους ρυθμούς στα 500 m.",
        "Retail Stoneground Flour": "Αλεύρι πετρόμυλου λιανικής",
        "Asbestos R&D survey report (if warehouse pre-2000)": "Έκθεση ελέγχου αμιάντου R&D (εάν η αποθήκη είναι προ του 2000)",
        "Two guided high-ridge hikes, mountain-hut cheese lunch, and evening thermal spring soak.": "Δύο καθοδηγούμενες πεζοπορίες σε κορυφογραμμές, μεσημεριανό γεύμα με τυρί σε ορεινό καταφύγιο και βραδινό ιαματικό λουτρό.",
        "Lodge accommodation collection": "Συλλογή καταλυμάτων σαλέ",
        "Counsel Consultation & Matter Intake": "Συμβουλευτική Δικηγόρου & Παραλαβή Υποθέσεων",
        "TRANSACTION ARCHIVE · ILLUSTRATIVE MANDATES": "ΑΡΧΕΙΟ ΣΥΝΑΛΛΑΓΩΝ · ΕΝΔΕΙΚΤΙΚΕΣ ΕΝΤΟΛΕΣ",
        "Instructing Solicitor": "Εντολέας Δικηγόρος",
        "Illustrative grid-upgrade avoidance using co-located rooftop PV and containerized LFP storage.": "Ενδεικτική αποφυγή αναβάθμισης δικτύου με χρήση φωτοβολταϊκών στέγης και αποθήκευσης LFP σε κοντέινερ.",
    },
    "es": {
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "La entrega en el mismo día es estándar para auditorías de baterías de AT; las citas de cerámica y PPF incluyen recarga interior de 11 kW antes de la recogida.",
        "Three-pillar CDM protocol": "Protocolo CDM de tres pilares",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Linear Slot Gullies": "Canaletas de drenaje lineales",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "MEP": "Instalaciones (MEP)",
    },
    "es-mx": {
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "La entrega el mismo día es estándar para auditorías de baterías de AT; las citas de cerámica y PPF incluyen recarga interior de 11 kW antes de la entrega.",
        "Three-pillar CDM protocol": "Protocolo CDM de tres pilares",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Linear Slot Gullies": "Canaletas de drenaje lineales",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "MEP": "Instalaciones (MEP)",
    },
    "fi": {
        "Savile Passage": "Savile Passage",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Continue to Book Stay →": "Jatka majoituksen varaukseen →",
        "Quarter Loft ($340/nt)": "Quarter Loft (340 $/yö)",
        "Arched Corner Studio ($470/nt)": "Kaareva kulmastudio (470 $/yö)",
        "Penthouse Picture Suite ($590/nt)": "Penthouse Picture -sviitti (590 $/yö)",
    },
    "fr": {
        "Site Safety & CDM Compliance — Foundry Works Contracting (Sample)": "Sécurité du chantier et conformité CDM — Foundry Works Contracting (exemple)",
        "Three-pillar CDM protocol": "Protocole CDM à trois piliers",
        "Wisycom / Axient": "Wisycom / Axient",
        "430 kWh LFP": "430 kWh LFP",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "60 kWh LFP": "60 kWh LFP",
        "MEP": "Lots techniques (MEP)",
    },
    "fr-ca": {
        "Savile Passage": "Savile Passage",
        "30 kWh LFP": "30 kWh LFP",
        "Site Safety & CDM Compliance — Foundry Works Contracting (Sample)": "Sécurité du chantier et conformité CDM — Foundry Works Contracting (exemple)",
        "Three-pillar CDM protocol": "Protocole CDM à trois piliers",
        "Wisycom / Axient": "Wisycom / Axient",
        "Senior Junior": "Avocat senior junior",
        "430 kWh LFP": "430 kWh LFP",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "60 kWh LFP": "60 kWh LFP",
        "MEP": "Mécanique et électricité (MEP)",
    },
    "he": {
        "Atelier Heritage & Benchmark Timeline (Sample)": "מורשת הסדנה וציר זמן להשוואה (דוגמה)",
        "0.036 W/m·K · Vapour Open": "0.036 W/m·K · פתוח לאדי מים",
        "Bank & Stripe Sync": "סנכרון בנק ו-Stripe",
        "Saturday afternoon smørrebrød and chilled pet-nat service beneath the courtyard birches.": "שירות סמורברוד של שבת אחר הצהריים ופט-נאט מצונן מתחת לעצי השדר בחצר.",
        "22:00 HUB SORTATION": "22:00 מיון במרכז הלוגיסטי",
        "Mixed-SKU pallet assembly, shrink-wrapping, and timed supermarket RDC slot delivery.": "הרכבת משטחים מעורבי מק\"ט, עיטוף בכיווץ ואספקה מתוזמנת למועד קליטה במרכז הפצה של סופרמרקטים (RDC).",
        "Flushmount Porcelain": "פורצלן התקנה שטוחה (Flushmount)",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "מסירה באותו יום היא סטנדרטית בבדיקות סוללות מתח גבוה; מועדי ציפוי קרמי ו-PPF כוללים טעינה מקורה של 11 קילוואט לפני האיסוף.",
        "Book a structural & MEP site survey": "הזמינו סקר אתר הנדסי ומערכות (MEP)",
        "MEP": "מערכות אלקטרו-מכניות (MEP)",
        "Purchase Price (€M)": "מחיר רכישה (€M)",
        "Daylight & MEP Benchmarks": "מדדי אור יום ומערכות (MEP)",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Annual Base Compensation (EUR k)": "שכר בסיס שנתי (אלפי EUR)",
        "Continue to Book Stay →": "המשך להזמנת שהות ←",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "עמדות מכולות קירור CA פעילות עם טלמטריית חשמל יתירה ועדיפות פריקה בנמל.",
        "Share building address, primary facade bearing, and completion dates. Our producers verify solar azimuth windows and clear-sky weather standby slots.": "שתפו את כתובת הבניין, כיוון החזית הראשית ותאריכי הסיום. המפיקים שלנו מאמתים חלונות אזימוט סולאריים ומועדי גיבוי ליום בהיר.",
        "Linear Slot Gullies": "תעלות ניקוז חריץ ליניאריות",
        "Select a household demand profile to inspect recommended LFP storage and overnight reserve.": "בחרו פרופיל צריכה ביתי כדי לבדוק את קיבולת אחסון ה-LFP המומלצת ורזרבת הלילה.",
    },
    "hi": {
        "Automated Stripe/NetSuite reconciliation, multi-state sales tax nexus tracking, and clean accrual closes by business day 10.": "स्वचालित Stripe/NetSuite मिलान, बहु-राज्य बिक्री कर नेक्सस ट्रैकिंग, और कार्यदिवस 10 तक स्वच्छ उपार्जन समापन।",
        "Bank & Stripe Sync": "बैंक और Stripe सिंक",
        "2.5 MWp + 4.0 MWh BESS": "2.5 MWp + 4.0 MWh BESS",
        "PVT thermal &": "PVT थर्मल एवं",
        "Helios AI — Brand & Web Platform — KINETIK STUDIO (ENTIU Demo)": "Helios AI — ब्रांड और वेब प्लेटफ़ॉर्म — KINETIK STUDIO (ENTIU डेमो)",
        "New Project Brief (Demo) — KINETIK STUDIO (ENTIU Demo)": "नया प्रोजेक्ट संक्षिप्त (डेमो) — KINETIK STUDIO (ENTIU डेमो)",
        "Vehicle Diagnostics Lab — Korsak Performance (ENTIU Demo)": "वाहन डायग्नोस्टिक्स लैब — Korsak Performance (ENTIU डेमो)",
        "Technology & Sterilisation — Veridian Dental (ENTIU Demo)": "प्रौद्योगिकी और स्टरलाइज़ेशन — Veridian Dental (ENTIU डेमो)",
        "Current Residences — Vanguard Prime Estates (ENTIU Demo)": "वर्तमान आवास — Vanguard Prime Estates (ENTIU डेमो)",
        "Current accounting ledger (QBO, Xero, NetSuite)": "वर्तमान लेखा बहीखाता (QBO, Xero, NetSuite)",
        "Billing processor (Stripe, Chargebee, manual)": "बिलिंग प्रोसेसर (Stripe, Chargebee, मैनुअल)",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "We reconcile Stripe, Chargebee, payroll, and corporate cards into clean GAAP financials every single month.": "हम हर महीने Stripe, Chargebee, पेरोल और कॉरपोरेट कार्डों का स्वच्छ GAAP वित्तीय विवरणों में मिलान करते हैं।",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Automated invoice-to-cash tie-outs across Stripe and NetSuite/QBO": "Stripe और NetSuite/QBO में स्वचालित इनवॉइस-टू-कैश मिलान",
        "PVT collectors &": "PVT संग्राहक एवं",
        "Solar Thermal & PVT": "सोलर थर्मल एवं PVT",
        "Hereford Farmhouse PVT": "Hereford Farmhouse PVT",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "MEP": "यांत्रिक, विद्युत एवं प्लंबिंग (MEP)",
        "NetSuite / Multi-Entity": "NetSuite / मल्टी-एंटिटी",
    },
    "hu": {
        "480 electrified reefer gantry slots with automated shore-power fault telemetry and customs inspection bays.": "480 villamosított hűtőkonténer-állás automatizált partiáram-hiba telemetriával és vámvizsgálati állomásokkal.",
        "Reserve a Cleanroom or HV Lab Slot": "Tisztatéri vagy nagyfeszültségű labor-időpont foglalása",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "A nagyfeszültségű akkumulátor-vizsgálatoknál az aznapi átadás az alapértelmezett; a kerámia- és PPF-időpontok az átvétel előtt beltéri 11 kW-os rátöltést tartalmaznak.",
        "MEP": "Épületgépészet (MEP)",
        "Daylight & MEP Benchmarks": "Nappali fény és épületgépészeti (MEP) referenciaértékek",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Corridor Focus *": "Folyosó fókusz *",
        "Continue to Book Stay →": "Tovább a szállásfoglaláshoz →",
        "Gondola Ski-In Suite (€420/nt)": "Gondola Ski-In lakosztály (420 €/éj)",
        "Quarter Loft ($340/nt)": "Quarter Loft (340 $/éj)",
        "Arched Corner Studio ($470/nt)": "Íves sarokstúdió (470 $/éj)",
        "Penthouse Picture Suite ($590/nt)": "Penthouse Picture lakosztály (590 $/éj)",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "Aktív CA hűtőkonténer-helyek redundáns tápellátási telemetriával és elsőbbségi kikötői kirakodással.",
        "IOT HARDWARE & SENSOR STACK": "IOT HARDVER ÉS ÉRZÉKELŐ-ÖKOSZISZTÉMA",
        "Share building address, primary facade bearing, and completion dates. Our producers verify solar azimuth windows and clear-sky weather standby slots.": "Ossza meg az épület címét, a fő homlokzat tájolását és az elkészülési dátumokat. Producereink ellenőrzik a napazimut-ablakokat és a tiszta időjárási tartalék időpontokat.",
    },
    "id": {
        "CRE": "Properti Komersial (CRE)",
        "15–25°C CRT": "15–25°C Suhu Ruang (CRT)",
        "BESS RESPONSE LATENCY": "LATENSI RESPON BESS",
        "WebAudio + GLSL": "WebAudio + GLSL",
        "sACN / Art-Net": "sACN / Art-Net",
        "Wisycom / Axient": "Wisycom / Axient",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "MEP": "Mekanikal, Elektrikal & Plambing (MEP)",
        "Helios AI — Brand & Web Platform — KINETIK STUDIO (ENTIU Demo)": "Helios AI — Merek & Platform Web — KINETIK STUDIO (Demo ENTIU)",
        "New Project Brief (Demo) — KINETIK STUDIO (ENTIU Demo)": "Ringkasan Proyek Baru (Demo) — KINETIK STUDIO (Demo ENTIU)",
        "About Our Workshop — Korsak Performance (ENTIU Demo)": "Tentang Workshop Kami — Pertunjukan Korsak (Demo ENTIU)",
        "Vehicle Diagnostics Lab — Korsak Performance (ENTIU Demo)": "Lab Diagnostik Kendaraan - Kinerja Korsak (Demo ENTIU)",
        "Guide Pricing — Korsak Performance (ENTIU Demo)": "Panduan Harga - Performa Korsak (Demo ENTIU)",
        "Mechanical Services — Korsak Performance (ENTIU Demo)": "Servis Mekanik — Kinerja Korsak (Demo ENTIU)",
        "Reserve Appointment (Demo) — Lumière Atelier (ENTIU Demo)": "Reservasi Janji Temu (Demo) — Lumière Atelier (ENTIU Demo)",
        "Treatment Guide Prices — Lumière Atelier (ENTIU Demo)": "Harga Panduan Perawatan — Lumière Atelier (Demo ENTIU)",
        "Meet Our Aestheticians — Lumière Atelier (ENTIU Demo)": "Temui Ahli Kecantikan Kami — Lumière Atelier (Demo ENTIU)",
        "Signature Treatment Menu — Lumière Atelier (ENTIU Demo)": "Menu Perawatan Khas — Lumière Atelier (Demo ENTIU)",
        "Case Study: Villa K — Nordhaus Build (ENTIU Demo)": "Studi Kasus: Villa K — Nordhaus Build (Demo ENTIU)",
        "Request Project Quote — Nordhaus Build (ENTIU Demo)": "Minta Penawaran Proyek — Nordhaus Build (Demo ENTIU)",
        "Construction Services — Nordhaus Build (ENTIU Demo)": "Jasa Konstruksi — Nordhaus Build (Demo ENTIU)",
        "Book Dental Consultation (Demo) — Veridian Dental (ENTIU Demo)": "Jadwalkan Konsultasi Gigi (Demo) — Veridian Dental (Demo ENTIU)",
        "First Visit & Fee Guide — Veridian Dental (ENTIU Demo)": "Panduan Kunjungan & Biaya Pertama — Veridian Dental (Demo ENTIU)",
        "Senior Property Advisors — Vanguard Prime Estates (ENTIU Demo)": "Penasihat Properti Senior — Vanguard Prime Estates (Demo ENTIU)",
        "Private Viewing Request (Demo) — Vanguard Prime Estates (ENTIU Demo)": "Permintaan Menonton Pribadi (Demo) — Vanguard Prime Estates (Demo ENTIU)",
        "Current Residences — Vanguard Prime Estates (ENTIU Demo)": "Tempat Tinggal Saat Ini — Vanguard Prime Estates (Demo ENTIU)",
        "Belvedere Glass Residence — Vanguard Prime Estates (ENTIU Demo)": "Belvedere Glass Residence — Vanguard Prime Estates (Demo ENTIU)",
        "Private Valuation & Representation — Vanguard Prime Estates (ENTIU Demo)": "Penilaian & Representasi Swasta — Vanguard Prime Estates (Demo ENTIU)",
        "Our Story — Maison Verre (ENTIU Demo)": "Kisah Kami - Maison Verre (Demo ENTIU)",
        "Wine Cellar & Botanicals — Maison Verre (ENTIU Demo)": "Gudang Anggur & Botani — Maison Verre (Demo ENTIU)",
        "Private Dining & Events — Maison Verre (ENTIU Demo)": "Makan Malam & Acara Pribadi — Maison Verre (Demo ENTIU)",
        "Table Reservations — Maison Verre (ENTIU Demo)": "Reservasi Meja — Maison Verre (Demo ENTIU)",
        "Check Availability (Demo) — Aurelia Coastal Hotel (ENTIU Demo)": "Periksa Ketersediaan (Demo) — Aurelia Coastal Hotel (Demo ENTIU)",
        "The Limestone Terrace — Aurelia Coastal Hotel (ENTIU Demo)": "Teras Batu Kapur — Aurelia Coastal Hotel (Demo ENTIU)",
        "Suites & Pavilions — Aurelia Coastal Hotel (ENTIU Demo)": "Suite & Paviliun — Aurelia Coastal Hotel (Demo ENTIU)",
        "Saltwater Spa & Wellness — Aurelia Coastal Hotel (ENTIU Demo)": "Spa & Kesehatan Air Asin — Aurelia Coastal Hotel (Demo ENTIU)",
        "The Horizon Terrace Suite — Aurelia Coastal Hotel (ENTIU Demo)": "Suite Horizon Terrace — Aurelia Coastal Hotel (Demo ENTIU)",
        "Governance & Independence — Alder & Vance (ENTIU Demo)": "Pemerintahan & Kemandirian — Alder & Vance (Demo ENTIU)",
        "Core Legal Practices — Alder & Vance (ENTIU Demo)": "Praktik Hukum Inti — Alder & Vance (Demo ENTIU)",
        "Behind the Lens — Soren Lindqvist (ENTIU Demo)": "Di Balik Lensa — Soren Lindqvist (Demo ENTIU)",
        "Check Date Availability (Demo) — Soren Lindqvist (ENTIU Demo)": "Periksa Ketersediaan Tanggal (Demo) — Soren Lindqvist (Demo ENTIU)",
        "Commission Packages — Soren Lindqvist (ENTIU Demo)": "Paket Komisi — Soren Lindqvist (Demo ENTIU)",
        "Editorial Portraits & Campaigns — Soren Lindqvist (ENTIU Demo)": "Potret & Kampanye Editorial — Soren Lindqvist (Demo ENTIU)",
        "Destination Weddings — Soren Lindqvist (ENTIU Demo)": "Pernikahan Tujuan — Soren Lindqvist (Demo ENTIU)",
    },
    "it": {
        "Bank & Stripe Sync": "Sincronizzazione banca e Stripe",
        "15 kWh LFP": "15 kWh LFP",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "La consegna in giornata è standard per le verifiche delle batterie HV; gli appuntamenti per trattamento ceramico e PPF includono una ricarica interna da 11 kW prima del ritiro.",
        "Book Chair — Reserve a Chair or Walk-In Waitlist Slot in Soho — Barrow & Blade Barbers (Sample)": "Prenota poltrona — Prenota una poltrona o un posto in lista d'attesa a Soho — Barrow & Blade Barbers (campione)",
        "Double-bath fixing, hypo clearing agent, and 60-minute archival slot washing on double-weight 255gsm Ilford Multigrade FB Classic and Warmtone.": "Fissaggio a doppio bagno, agente chiarificante per iposolfito (hypo) e lavaggio d'archivio a fessura di 60 minuti su carta a doppio peso da 255 gsm Ilford Multigrade FB Classic e Warmtone.",
        "60 kWh LFP": "60 kWh LFP",
    },
    "ja": {
        "Clarendon Language Institute (Sample) — Modern Language School & Exam Academy": "Clarendon Language Institute（サンプル）— 現代語学・試験対策アカデミー",
        "Vistula & Crown Cross-Border Tax (Sample)": "Vistula & Crown クロスボーダー税務（サンプル）",
        "Bank & Stripe Sync": "銀行 & Stripe 同期",
        "15–25°C CRT": "15–25°C 管理室温 (CRT)",
        "SUBSYSTEM 01 · BESS": "サブシステム 01 · BESS",
        "MEP": "設備設計 (MEP)",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
    },
    "ko": {
        "Book Chair": "좌석 예약",
        "studio slot": "스튜디오 예약 시간",
        "Bank & Stripe Sync": "은행 및 Stripe 동기화",
        "CMA, EU, CFIUS, and UK National Security and Investment Act filings coordinated on tight deal timelines.": "촉박한 거래 일정에 맞춰 조율되는 CMA, EU, CFIUS 및 영국 국가안보투자법(NSIA) 신고.",
        "Barrow & Blade · Book Chair": "Barrow & Blade · 좌석 예약",
        "Book Chair &": "좌석 예약 &",
        "MEP": "기계·전기·배관(MEP)",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
    },
    "nl": {
        "Savile Passage": "Savile Passage",
        "Request Chair Slot": "Stoelafspraak aanvragen",
        "Request Calm Slot": "Rustige afspraak aanvragen",
        "Request Site Survey Slot": "Locatie-inspectie aanvragen",
        "Bank & Stripe Sync": "Bank- en Stripe-synchronisatie",
        "Request Intro Slot": "Kennismakingsafspraak aanvragen",
        "Request Atelier Slot": "Atelierafspraak aanvragen",
        "250 kWp + 215 kWh BESS": "250 kWp + 215 kWh BESS",
        "Request Referral Slot": "Verwijsafspraak aanvragen",
        "TouchDesigner + sACN": "TouchDesigner + sACN",
        "sACN / Art-Net": "sACN / Art-Net",
        "Reserve a Cleanroom or HV Lab Slot": "Reserveer een cleanroom- of HV-labafspraak",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "Overdracht op dezelfde dag is standaard bij HV-batterijcontroles; afspraken voor keramische coating en PPF omvatten binnen opladen met 11 kW vóór ophalen.",
        "Book Chair — Reserve a Chair or Walk-In Waitlist Slot in Soho — Barrow & Blade Barbers (Sample)": "Stoel boeken — Reserveer een stoel of wachtlijstplek in Soho — Barrow & Blade Barbers (voorbeeld)",
        "MEP": "Installatietechniek (MEP)",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Book Your Conditioning Trial Pass": "Boek uw proefpas voor conditietraining",
        "Two-day mirin-cured soft-yolk eggs plated with sesame-dressed sea greens.": "Twee dagen in mirin gepekelde eieren met zachte dooier, geserveerd met zeegroenten in sesamdressing.",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
    },
    "no": {
        "Open Interactive Session Estimator": "Åpne interaktiv øktkalkulator",
        "Continue to Book Visit →": "Fortsett til bestilling av besøk →",
        "Continue to Book Stay →": "Fortsett til bestilling av opphold →",
        "03 · LITIGATION PRACTICE": "03 · PROSESSPRAKSIS",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "NetSuite / Multi-Entity": "NetSuite / multi-enhet",
    },
    "pl": {
        "15–25°C CRT": "15–25°C temp. pokojowa kontrolowana (CRT)",
        "Slots": "Dostępne terminy",
        "MEP": "Instalacje (MEP)",
        "Exposed MEP Services": "Odsłonięte instalacje sanitarne i elektryczne (MEP)",
        "Daylight & MEP Benchmarks": "Wskaźniki światła dziennego i instalacji (MEP)",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "Aktywne stanowiska chłodnicze CA z redundantną telemetrią zasilania i priorytetowym rozładunkiem w porcie.",
        "IOT HARDWARE & SENSOR STACK": "SPRZĘT IOT I STOS CZUJNIKÓW",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Low-draft heated oxygen unit": "Podgrzewana jednostka tlenowa o niskim przepływie powietrza",
    },
    "pt": {
        "Savile Passage": "Savile Passage",
        "Site Safety & CDM Compliance — Foundry Works Contracting (Sample)": "Segurança do Local e Conformidade CDM — Foundry Works Contracting (Amostra)",
        "Three-pillar CDM protocol": "Protocolo CDM de três pilares",
        "Independent NEBOSH-qualified site inspections logged digitally for client and CDM Principal Designer review.": "Inspeções de obra independentes qualificadas pela NEBOSH registadas digitalmente para revisão do cliente e do Coordenador de Segurança CDM.",
        "MEP": "Instalações (MEP)",
        "Linear Slot Gullies": "Caleiras de drenagem lineares",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Vehicle Diagnostics Lab — Korsak Performance (ENTIU Demo)": "Laboratório de diagnóstico de veículos - Desempenho Korsak (demonstração ENTIU)",
        "Guide Pricing — Korsak Performance (ENTIU Demo)": "Preços de guia - Desempenho Korsak (demonstração ENTIU)",
        "Mechanical Services — Korsak Performance (ENTIU Demo)": "Serviços Mecânicos - Korsak Performance (demonstração ENTIU)",
        "Construction Services — Nordhaus Build (ENTIU Demo)": "Serviços de construção - Nordhaus Build (demonstração ENTIU)",
        "Book Dental Consultation (Demo) — Veridian Dental (ENTIU Demo)": "Marcar consulta de medicina dentária (demonstração) - Veridian Dental (demonstração ENTIU)",
        "Technology & Sterilisation — Veridian Dental (ENTIU Demo)": "Tecnologia e esterilização - Veridian Dental (demonstração ENTIU)",
        "Dental Specialists — Veridian Dental (ENTIU Demo)": "Especialistas em medicina dentária - Veridian Dental (demonstração ENTIU)",
        "First Visit & Fee Guide — Veridian Dental (ENTIU Demo)": "Guia de primeira visita e honorários - Veridian Dental (demonstração ENTIU)",
        "Clinical Treatments — Veridian Dental (ENTIU Demo)": "Tratamentos Clínicos - Veridian Dental (Demonstração ENTIU)",
        "Senior Property Advisors — Vanguard Prime Estates (ENTIU Demo)": "Consultores de propriedade sénior - Vanguard Prime Estates (demonstração ENTIU)",
        "Our Story — Maison Verre (ENTIU Demo)": "A nossa história - Maison Verre (demonstração ENTIU)",
        "Table Reservations — Maison Verre (ENTIU Demo)": "Reservas de mesa - Maison Verre (demonstração ENTIU)",
        "The Limestone Terrace — Aurelia Coastal Hotel (ENTIU Demo)": "The Limestone Terrace - Aurelia Coastal Hotel (demonstração ENTIU)",
        "Suites & Pavilions — Aurelia Coastal Hotel (ENTIU Demo)": "Suites e pavilhões - Aurelia Coastal Hotel (demonstração ENTIU)",
        "Saltwater Spa & Wellness — Aurelia Coastal Hotel (ENTIU Demo)": "Spa e bem-estar de água salgada - Aurelia Coastal Hotel (demonstração ENTIU)",
        "The Horizon Terrace Suite — Aurelia Coastal Hotel (ENTIU Demo)": "Suite Horizon Terrace - Aurelia Coastal Hotel (demonstração ENTIU)",
        "Leadership & Counsel — Alder & Vance (ENTIU Demo)": "Liderança e Conselho - Alder & Vance (demonstração ENTIU)",
        "Behind the Lens — Soren Lindqvist (ENTIU Demo)": "Atrás da lente - Soren Lindqvist (demonstração de ENTIU)",
        "Check Date Availability (Demo) — Soren Lindqvist (ENTIU Demo)": "Verifique a disponibilidade da data (demonstração) - Soren Lindqvist (demonstração da ENTIU)",
        "Commission Packages — Soren Lindqvist (ENTIU Demo)": "Pacotes de Comissão - Soren Lindqvist (demonstração ENTIU)",
        "Destination Weddings — Soren Lindqvist (ENTIU Demo)": "Casamentos de destino - Soren Lindqvist (demonstração de ENTIU)",
    },
    "pt-br": {
        "Site Safety & CDM Compliance — Foundry Works Contracting (Sample)": "Segurança de Obra e Conformidade CDM — Foundry Works Contracting (Amostra)",
        "Three-pillar CDM protocol": "Protocolo CDM de três pilares",
        "Independent NEBOSH-qualified site inspections logged digitally for client and CDM Principal Designer review.": "Inspeções de obra independentes qualificadas pela NEBOSH registradas digitalmente para análise do cliente e do Coordenador de Segurança CDM.",
        "MEP": "Instalações (MEP)",
        "Linear Slot Gullies": "Canaletas de drenagem lineares",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Guide Pricing — Korsak Performance (ENTIU Demo)": "Preços de guia - Desempenho Korsak (demonstração ENTIU)",
        "Mechanical Services — Korsak Performance (ENTIU Demo)": "Serviços Mecânicos - Desempenho Korsak (demonstração ENTIU)",
        "Construction Services — Nordhaus Build (ENTIU Demo)": "Serviços de construção - Nordhaus Build (demonstração ENTIU)",
        "Book Dental Consultation (Demo) — Veridian Dental (ENTIU Demo)": "Agendar consulta odontológica (demonstração) - Veridian Dental (demonstração ENTIU)",
        "Technology & Sterilisation — Veridian Dental (ENTIU Demo)": "Tecnologia e esterilização - Veridian Dental (demonstração ENTIU)",
        "Dental Specialists — Veridian Dental (ENTIU Demo)": "Especialistas em odontologia - Veridian Dental (demonstração ENTIU)",
        "First Visit & Fee Guide — Veridian Dental (ENTIU Demo)": "Guia de primeira visita e taxas - Veridian Dental (demonstração ENTIU)",
        "Clinical Treatments — Veridian Dental (ENTIU Demo)": "Tratamentos Clínicos - Veridian Dental (Demonstração ENTIU)",
        "Senior Property Advisors — Vanguard Prime Estates (ENTIU Demo)": "Consultores de propriedade sênior - Vanguard Prime Estates (demonstração ENTIU)",
        "Our Story — Maison Verre (ENTIU Demo)": "Nossa história - Maison Verre (demonstração ENTIU)",
        "Table Reservations — Maison Verre (ENTIU Demo)": "Reservas de mesa - Maison Verre (demonstração ENTIU)",
        "The Limestone Terrace — Aurelia Coastal Hotel (ENTIU Demo)": "The Limestone Terrace - Aurelia Coastal Hotel (demonstração ENTIU)",
        "Suites & Pavilions — Aurelia Coastal Hotel (ENTIU Demo)": "Suítes e pavilhões - Aurelia Coastal Hotel (demonstração ENTIU)",
        "Saltwater Spa & Wellness — Aurelia Coastal Hotel (ENTIU Demo)": "Spa e bem-estar de água salgada - Aurelia Coastal Hotel (demonstração ENTIU)",
        "The Horizon Terrace Suite — Aurelia Coastal Hotel (ENTIU Demo)": "Suíte Horizon Terrace - Aurelia Coastal Hotel (demonstração ENTIU)",
        "Leadership & Counsel — Alder & Vance (ENTIU Demo)": "Liderança e Conselho - Alder & Vance (demonstração ENTIU)",
        "Behind the Lens — Soren Lindqvist (ENTIU Demo)": "Atrás das lentes - Soren Lindqvist (demonstração de ENTIU)",
        "Check Date Availability (Demo) — Soren Lindqvist (ENTIU Demo)": "Verifique a disponibilidade da data (demonstração) - Soren Lindqvist (demonstração da ENTIU)",
        "Commission Packages — Soren Lindqvist (ENTIU Demo)": "Pacotes de Comissão - Soren Lindqvist (demonstração ENTIU)",
        "Destination Weddings — Soren Lindqvist (ENTIU Demo)": "Casamentos de destino - Soren Lindqvist (demonstração de ENTIU)",
    },
    "ro": {
        "Slots": "Intervale orare",
        "1982 Liftback Interior Preservation (Sample)": "Conservarea interiorului Liftback 1982 (Eșantion)",
        "MEP": "Instalații (MEP)",
        "NetSuite / Multi-Entity": "NetSuite / multi-entitate",
    },
    "ru": {
        "sACN / Art-Net": "sACN / Art-Net",
        "Combines HV battery SoH reporting with glass rain-repellent coating and charge-port sealing.": "Сочетает отчёт о состоянии высоковольтной батареи (SoH) с водоотталкивающим покрытием стёкол и герметизацией зарядного порта.",
        "NBS-Aligned Tender Schedules · Open-Book Preliminaries · +44 20 7946 0392": "Тендерные графики по стандарту NBS · Открытая смета подготовительных работ · +44 20 7946 0392",
        "MEP": "Инженерные системы (MEP)",
        "Wisycom / Axient": "Wisycom / Axient",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "15–25°C CRT Annex": "15–25°C Пристройка контролируемой комнатной температуры (CRT)",
        "Zone C — Ambient CRT": "Зона C — Контролируемая комнатная температура (CRT)",
        "Linear Slot Gullies": "Линейные щелевые дренажные трапы",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "BESS Microgrids": "Микросети BESS",
    },
    "sk": {
        "Savile Passage": "Savile Passage",
        "View Cut Lookbook": "Zobraziť katalóg strihov",
        "Slots": "Časové termíny",
        "Multi-theme semantic tokens, WCAG AA component specs, and interactive Storybook rules.": "Viac-témové sémantické tokeny, špecifikácie komponentov WCAG AA a interaktívne pravidlá Storybook.",
        "Book a structural & MEP site survey": "Objednajte si statickú a technickú (MEP) obhliadku objektu",
        "MEP": "TZB (MEP)",
        "Exposed MEP Services": "Priznané rozvody TZB (MEP)",
        "Daylight & MEP Benchmarks": "Referenčné hodnoty denného svetla a TZB (MEP)",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Book Trial Pass — Pulsewave Endurance Lab (Sample)": "Rezervácia skúšobného vstupu — Pulsewave Endurance Lab (ukážka)",
        "Book Showroom Session →": "Rezervovať návštevu showroomu →",
        "Hereford Farmhouse PVT": "Hereford Farmhouse PVT",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
    },
    "sv": {
        "JUNIOR COUNSEL · CALL 2016 (SAMPLE)": "BITRÄDANDE JURIST (JUNIOR COUNSEL) · ADVOKATEXAMEN 2016 (EXEMPEL)",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "Överlämning samma dag är standard vid HV-batteribesiktningar; tider för keramisk behandling och PPF inkluderar inomhusladdning på 11 kW före hämtning.",
        "TIER 03 · MULTI-DAY": "NIVÅ 03 · FLERDAGARS",
        "Add Spa Pass to Stay →": "Lägg till spapass i vistelsen →",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "The Limestone Terrace — Aurelia Coastal Hotel (ENTIU Demo)": "Kalkstensterrassen — Aurelia Coastal Hotel (ENTIU Demo)",
        "Saltwater Spa & Wellness — Aurelia Coastal Hotel (ENTIU Demo)": "Saltvattenspa & Wellness — Aurelia Coastal Hotel (ENTIU Demo)",
        "NetSuite / Multi-Entity": "NetSuite / multi-enhet",
    },
    "th": {
        "Illustrative Cross-Border Reference Demo — Zero regulated tax advice provided by this static preview.": "ตัวอย่างอ้างอิงด้านภาษีข้ามพรมแดน — ตัวอย่างแบบคงที่นี้ไม่ได้ให้คำแนะนำทางภาษีที่อยู่ภายใต้การกำกับดูแล",
        "Book Brooklyn Slot": "จองเวลานัดหมายบรูคลิน",
        "studio slot": "เวลานัดหมายสตูดิโอ",
        "Request Collection Slot →": "ขอเวลานัดรับสินค้า →",
        "08:00, 12:30, or 18:00 studio & hybrid slots.": "รอบเวลา 08:00, 12:30 หรือ 18:00 น. สำหรับสตูดิโอและไฮบริด",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "การส่งมอบภายในวันเดียวกันเป็นมาตรฐานสำหรับการตรวจแบตเตอรี่ HV ส่วนรอบนัดหมายเคลือบเซรามิกและ PPF รวมการชาร์จไฟในร่ม 11 กิโลวัตต์ก่อนรับรถ",
        "Linear Slot Gullies": "รางระบายน้ำแบบช่องเชิงเส้น",
        "Book Chair — Reserve a Chair or Walk-In Waitlist Slot in Soho — Barrow & Blade Barbers (Sample)": "จองเก้าอี้ตัดผม — จองเก้าอี้หรือลงชื่อคิวรอหน้าร้านในโซโห — Barrow & Blade Barbers (ตัวอย่าง)",
        "Please arrive 15 minutes ahead of your chosen time slot for herbal tea and warm cedar-basin foot preparation.": "กรุณามาถึงก่อนเวลานัดหมายที่คุณเลือก 15 นาที เพื่อจิบชาสมุนไพรและแช่เท้าในอ่างไม้ซีดาร์อุ่นๆ",
        "Bank & Stripe Sync": "ซิงค์ธนาคารและ Stripe",
        "BESS RESPONSE LATENCY": "ความหน่วงการตอบสนองของ BESS",
        "SUBSYSTEM 01 · BESS": "ระบบย่อย 01 · BESS",
        "BESS container": "ตู้คอนเทนเนอร์ BESS",
        "BESS Block": "ชุดแบตเตอรี่ BESS",
        "BESS Buffer": "บัฟเฟอร์ BESS",
        "EPC & BESS": "EPC และ BESS",
        "6.02 kWp + 10 kWh LFP": "6.02 kWp + 10 kWh LFP",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "BESS Microgrids": "ไมโครกริด BESS",
        "800 kWp + 1.0 MWh BESS": "800 kWp + 1.0 MWh BESS",
        "2.5 MWp + 4.0 MWh BESS": "2.5 MWp + 4.0 MWh BESS",
        "MEP": "งานระบบวิศวกรรม (MEP)",
    },
    "tr": {
        "Northport Freight Lines (Sample) coordinates FCL ocean slots, Euro-6 road linehaul, priority air charter, and CDS customs brokerage under unified milestone tracking.": "Northport Freight Lines (Örnek); FCL deniz taşımacılığı zaman dilimlerini, Euro-6 karayolu hat taşımacılığını, öncelikli hava kargo kiralamayı ve CDS gümrük müşavirliğini birleşik aşama takibi altında koordine eder.",
        "ROLL 01–04 · CONTACT STRIP": "RULO 01–04 · KONTAK BASKI ŞERİDİ",
        "Book Priority Slot →": "Öncelikli Randevu Al →",
        "Request Atelier Slot": "Atölye Randevusu İste",
        "250 kWp + 215 kWh BESS": "250 kWp + 215 kWh BESS",
        "Request Referral Slot": "Sevk Randevusu İste",
        "Request Placement Slot →": "Seviye Tespit Randevusu İste →",
        "Reserve a Cleanroom or HV Lab Slot": "Temiz Oda veya Yüksek Voltaj Laboratuvarı Randevusu Ayırtın",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "Yüksek voltajlı akü kontrollerinde aynı gün teslimat standarttır; seramik ve PPF randevuları teslim öncesinde kapalı alanda 11 kW ilave şarjı içerir.",
        "Book Chair — Reserve a Chair or Walk-In Waitlist Slot in Soho — Barrow & Blade Barbers (Sample)": "Koltuk Ayırt — Soho'da Koltuk veya Randevusuz Bekleme Listesi Sırası Ayırtın — Barrow & Blade Barbers (Örnek)",
        "Reserve a Chair or Walk-In Waitlist Slot in Soho — 11 Savile Passage, Soho, London.": "Soho'da Koltuk veya Randevusuz Bekleme Listesi Sırası Ayırtın — 11 Savile Passage, Soho, Londra.",
        "Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)": "Üyelik — Aylık Tıraş Paketleri, Öncelikli Randevular ve Ekip Ayrıcalıkları — Fade District Studio (Örnek)",
        "Monthly Cut Passes, Priority Slots & Crew Perks.": "Aylık Tıraş Paketleri, Öncelikli Randevular ve Ekip Ayrıcalıkları.",
        "480 electrified reefer gantry slots with automated shore-power fault telemetry and customs inspection bays.": "Otomatik kıyı elektriği arıza telemetrisi ve gümrük muayene istasyonlarına sahip 480 elektrikli soğutuculu vinç bölmesi.",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "Yedekli güç telemetrisi ve öncelikli liman tahliyesi sunan aktif CA soğutuculu konteyner yerleri.",
        "Share building address, primary facade bearing, and completion dates. Our producers verify solar azimuth windows and clear-sky weather standby slots.": "Bina adresini, ana cephe yönünü ve tamamlanma tarihlerini paylaşın. Yapımcılarımız güneş azimut pencerelerini ve açık gökyüzü yedek çekim zaman dilimlerini doğrular.",
        "11:00 – 19:00 by slot": "11:00 – 19:00 randevu ile",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Estimate Implied Burn Cap": "Tahmini Aylık Nakit Yakım Sınırı",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Select a stage below to inspect clinical milestones, chairside visits, and remote check-in cadence.": "Klinik kilometre taşlarını, klinik başı ziyaretlerini ve uzaktan kontrol sıklığını incelemek için aşağıdan bir aşama seçin.",
        "Acquiring coastal land in Spain, Italy, or Greece requires shoreline boundary verification, municipal licensing audits, and notary-held escrow. Our sample advisory tracks clarify each milestone before offer signing.": "İspanya, İtalya veya Yunanistan'da sahil arazisi edinmek kıyı şeridi sınırı doğrulaması, belediye ruhsat denetimleri ve noter onaylı emanet (escrow) gerektirir. Örnek danışmanlık rehberlerimiz teklif imzasından önce her kilometre taşını netleştirir.",
        "MEP": "Mekanik ve Elektrik (MEP)",
    },
    "uk": {
        "TouchDesigner + sACN": "TouchDesigner + sACN",
        "WebAudio + GLSL": "WebAudio + GLSL",
        "Tier III · Rotisserie Concours": "Рівень III · Конкурс у стилі ротисері",
        "1982 Liftback Interior Preservation (Sample)": "Збереження інтер'єру ліфтбека 1982 року (зразок)",
        "Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)": "Меню стрижок — Нульові скін-фейди, берст-фейди та стрижка ножицями — Fade District Studio (зразок)",
        "Lookbook — Filtered Cut Archive — Fades, Crops & Lineups — Fade District Studio (Sample)": "Лукбук — Архів стрижок за фільтром — Фейди, кропи та окантовки — Fade District Studio (зразок)",
        "Exposed MEP Services": "Відкриті інженерні мережі (MEP)",
        "Comprehensive Bite & Hybrid — £4,400": "Комплексне виправлення прикусу та гібридна система — £4 400",
        "Private Suites & Sanctuary — Aureole MedSpa & Derm (Sample)": "Приватні кабінети та простір відновлення — Aureole MedSpa & Derm (зразок)",
        "Speaker mic checks, slide deck ingest, and cue-to-cue showcaller run-through.": "Перевірка мікрофонів спікерів, завантаження презентацій і технічний прогін за командами шоу-колера.",
        "Summits — Stagecraft Live Production (Sample)": "Саміти — Stagecraft Live Production (зразок)",
        "VO2 & Zone Testing — Pulsewave Endurance Lab (Sample)": "Тестування VO2 і пульсових зон — Pulsewave Endurance Lab (зразок)",
        "ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — Izakaya Plates & Drinks (Sample).": "Демо-шаблон ENTIU 4.0 (ENTIU-GASTRO-003) — Страви ізакая та напої (зразок).",
        "7.3 kWp + 7.4 kW EV · Bath": "7,3 кВтп + 7,4 кВт EV · Бат",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "Rooftop Solar PV Only (4–8 kWp)": "Лише сонячна фотоелектрична панель на даху (4–8 кВтп)",
        "Clifton Terrace 5.2 kWp": "Clifton Terrace 5,2 кВтп",
        "5.2 kWp · Bristol BS8": "5,2 кВтп · Bristol BS8",
        "Chew Valley Barn 10.3 kWp": "Chew Valley Barn 10,3 кВтп",
        "10.3 kWp · Somerset": "10,3 кВтп · Сомерсет",
        "Henleaze Semi 4.3 kWp": "Henleaze Semi 4,3 кВтп",
        "4.3 kWp · Bristol BS9": "4,3 кВтп · Bristol BS9",
        "Portishead Flat-Roof 6.0 kWp": "Portishead з плоским дахом 6,0 кВтп",
        "6.0 kWp + EV · North Somerset": "6,0 кВтп + EV · Північний Сомерсет",
        "Cotswold Annex 5.6 kWp": "Cotswold Annex 5,6 кВтп",
        "5.6 kWp · Gloucestershire": "5,6 кВтп · Глостершир",
        "PV Only (4.3 kWp)": "Лише PV (4,3 кВтп)",
        "850 kWp · Preventive SLA": "850 кВтп · Профілактичний SLA",
        "620 kWp · Fleet O&M": "620 кВтп · Експлуатація та технічне обслуговування парку",
        "9.6 kWp · Off-Grid": "9,6 кВтп · Автономний",
        "5.4 kWp · Heated LFP": "5,4 кВтп · Обігрів LFP",
        "MEP": "Інженерні мережі (MEP)",
    },
    "vi": {
        "sACN / Art-Net": "sACN / Art-Net",
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "Bàn giao trong ngày là tiêu chuẩn cho kiểm tra pin HV; các lịch hẹn phủ gốm và dán PPF bao gồm sạc bổ sung trong nhà 11 kW trước khi nhận xe.",
        "Costa Blanca, Amalfi & Cyclades — Solmar Coastal Properties (Sample)": "Costa Blanca, Amalfi & Cyclades — Bất động sản ven biển Solmar (Mẫu)",
        "Henrik & Clara — Conservatory": "Henrik & Clara — Nhà kính",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "Các vị trí container lạnh CA đang hoạt động với đo từ xa nguồn điện dự phòng và ưu tiên dỡ hàng tại cảng.",
        "12 x PVT + ASHP": "12 × PVT + ASHP",
        "MEP": "Cơ điện (MEP)",
        "SENIOR JUNIOR · CALL 2012 (SAMPLE)": "LUẬT SƯ CẤP CAO (JUNIOR COUNSEL) · BỔ NHIỆM 2012 (MẪU)",
    },
    "zh-cn": {
        "Cold-fermented heritage dough folded with cold-pressed olive oil and flaky Maldon salt.": "冷发酵传统面团，拌入冷榨橄榄油和片状马尔登海盐。",
        "Every engagement ships with Vectorworks rigging plots, power phase schedules, and speaker cuesheet templates 21 days pre-doors.": "每个项目在开场前 21 天随附 Vectorworks 吊装图、电源相位表及演讲者提示单模板。",
        "Bank & Stripe Sync": "银行与 Stripe 同步",
        "BESS RESPONSE LATENCY": "BESS 响应延迟",
        "SUBSYSTEM 01 · BESS": "子系统 01 · BESS",
        "Barber Crew — Brooklyn Cutters, Shift Schedule & Guard Calibration — Fade District Studio (Sample)": "理发师团队 — Brooklyn Cutters、排班表与卡尺校准 — Fade District Studio（示例）",
        "Lookbook — Filtered Cut Archive — Fades, Crops & Lineups — Fade District Studio (Sample)": "造型画册 — 分类发型档案 — 渐变、短裁与修边 — Fade District Studio（示例）",
        "Site Safety & CDM Compliance — Foundry Works Contracting (Sample)": "现场安全与 CDM 合规 — Foundry Works Contracting（示例）",
        "NBS-Aligned Tender Schedules · Open-Book Preliminaries · +44 20 7946 0392": "符合 NBS 标准的招标进度表 · 透明开办费清单 · +44 20 7946 0392",
        "MEP": "机电工程 (MEP)",
        "Henrik & Clara — Conservatory": "Henrik & Clara — 玻璃花房",
        "Payroll & AP/AR management": "薪酬与应付/应收账款管理",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "配备冗余电源遥测与优先卸港权限的在用气调 (CA) 冷藏箱位。",
        "BESS container": "BESS 储能集装箱",
        "BESS Block": "BESS 储能单元",
        "BESS Buffer": "BESS 缓冲储能",
        "EPC & BESS": "EPC 与 BESS",
        "Twin-Stud Larch + Cellulose (0.13 W/m²K)": "双立柱落叶松 + 纤维素保温层 (0.13 W/m²K)",
        "True rugbrød continues setting for twelve hours after baking; we slice loaves thinly on our cast-iron slicer starting the following morning.": "正宗黑麦面包（rugbrød）在烘焙后还需静置定型十二小时；次日清晨起，我们便用铸铁切片机将其切成薄片。",
    },
    "zh-tw": {
        "Korn & Rye Nordisk Bageri (Sample)": "Korn & Rye Nordisk Bageri（範例）",
        "Barrow & Blade Barbers (Sample) · ENTIU-BARBER-001": "Barrow & Blade Barbers（範例）· ENTIU-BARBER-001",
        "Every engagement ships with Vectorworks rigging plots, power phase schedules, and speaker cuesheet templates 21 days pre-doors.": "每個專案在開場前 21 天隨附 Vectorworks 吊裝圖、電源相位表與講者提示單範本。",
        "Bank & Stripe Sync": "銀行與 Stripe 同步",
        "BESS RESPONSE LATENCY": "BESS 響應延遲",
        "SUBSYSTEM 01 · BESS": "子系統 01 · BESS",
        "Barber Crew — Brooklyn Cutters, Shift Schedule & Guard Calibration — Fade District Studio (Sample)": "理髮師團隊 — Brooklyn Cutters、排班表與電剪限位梳校準 — Fade District Studio（範例）",
        "Lookbook — Filtered Cut Archive — Fades, Crops & Lineups — Fade District Studio (Sample)": "造型圖鑑 — 分類髮型檔案 — 漸層、短裁與修邊 — Fade District Studio（範例）",
        "Site Safety & CDM Compliance — Foundry Works Contracting (Sample)": "現場安全與 CDM 法規遵循 — Foundry Works Contracting（範例）",
        "NBS-Aligned Tender Schedules · Open-Book Preliminaries · +44 20 7946 0392": "符合 NBS 標準的招標進度表 · 透明開辦費清單 · +44 20 7946 0392",
        "MEP": "機電工程 (MEP)",
        "Payroll & AP/AR management": "薪資與應付/應收帳款管理",
        "QBO / Xero / Rillet": "QBO / Xero / Rillet",
        "Stripe / Chargebee -> ERP": "Stripe / Chargebee -> ERP",
        "Active CA reefer slots with redundant power telemetry and priority port discharge.": "配備冗餘電源遙測與優先卸港權限的在用氣調 (CA) 冷藏箱位。",
        "5.12 kWh (LFP)": "5.12 kWh（磷酸鐵鋰 LFP）",
        "10.24 kWh (LFP)": "10.24 kWh（磷酸鐵鋰 LFP）",
        "6.02 kWp + 10 kWh LFP": "6.02 kWp + 10 kWh LFP",
        "BESS container": "BESS 儲能貨櫃",
        "BESS Block": "BESS 儲能單元",
        "BESS Buffer": "BESS 緩衝儲能",
        "6.8 kWp · 25 kWh LFP": "6.8 kWp · 25 kWh LFP",
        "Twin-Stud Larch + Cellulose (0.13 W/m²K)": "雙立柱落葉松 + 纖維素保溫層 (0.13 W/m²K)",
        "Bespoke truss scenography, acoustic shell integration, and theatrical follow-spot choreography.": "訂製桁架佈景、聲學外殼整合以及戲劇性追光燈燈光編排。",
        "True rugbrød continues setting for twelve hours after baking; we slice loaves thinly on our cast-iron slicer starting the following morning.": "正宗黑麥麵包（rugbrød）在烘焙後還需靜置定型十二小時；次日清晨起，我們便用鑄鐵切片機將其切成薄片。",
    },
}
for _i8_lang, _i8_map in _ITER8_UI_TERM_OVERRIDES.items():
    UI_TERM_OVERRIDES.setdefault(_i8_lang, {}).update(_i8_map)

_ITER9_UI_TERM_OVERRIDES: Dict[str, Dict[str, str]] = {
    "ar": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "تأسست كورشة من حجرتين لصناعة الهياكل والألواح من خشب الدردار",
        # [4292]
        "• 5-minute CEFR & cohort recommendation": "• توصية خلال 5 دقائق وفق الإطار الأوروبي المرجعي (CEFR) وتحديد المجموعة",
        # [5939]
        "Compact urban infill passive home with vertical-board heartwood cladding and acoustic courtyard glazing.": "منزل سلبي حضري مدمج مع كسوة عمودية من خشب القلب وزجاج فناء عازل للصوت.",
        # [6124]
        "Estimate Monthly EMI": "تقدير القسط الشهري",
        # [6958]
        "Mult-box XLR press split": "موزع إشارة صحفية XLR متعدد المخارج (Mult-box)",
    },
    "cs": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Založena jako dílna se dvěma stáními pro výrobu jasanových rámů a panelů",
        # [1643]
        "Vanguard Prime Estates": "Vanguard Prime Estates",
        # [2933]
        "Bonded Customs Desk": "Oddělení celních skladů",
        # [3220]
        "Send your editorial brief, shoot window, or negative reference. (Sample demo form — connect your studio inbox or backend before live deployment.)": "Pošlete svůj redakční brief, okno natáčení nebo negativní referenci. (Ukázkový formulář – před živým nasazením připojte svou studiovou schránku nebo backend.)",
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "Londýnská pohotovost 24/7 · Registrace Gas Safe (ukázka)",
        # [4195]
        "Hardware & STEM · B2": "Hardware a STEM · B2",
        # [6123]
        "• Digital tracking review every 8 weeks": "• Digitální kontrola průběhu každých 8 týdnů",
        # [6958]
        "Mult-box XLR press split": "Novinářský rozbočovač Multi-box XLR",
        # [8858]
        "ETSF Bonded Warehousing": "Celní sklady ETSF",
        # [9173]
        "04 · DROP": "04 · DROP",
    },
    "da": {
        # [1769]
        "£94 / sq ft": "94 £ / sq ft",
        # [1773]
        "£105 / sq ft": "105 £ / sq ft",
        # [3647]
        "2+ MWp Utility / BESS": "2+ MWp Forsyning / BESS",
        # [4195]
        "Hardware & STEM · B2": "Hardware & STEM · B2",
        # [6664]
        "£86 / sq ft": "86 £ / sq ft",
        # [8869]
        "UK Import (CDS H1)": "UK-import (CDS H1)",
        # [9583]
        "When weather-independent precision is required for architectural timber models, material samples, or architect portraits, we shoot inside our 1,800 sq ft Barbican cove studio.": "Når vejruafhængig præcision er påkrævet til arkitektoniske tømmermodeller, materialeprøver eller arkitektportrætter, skyder vi inde i vores 1.800 sq ft Barbican cove-studie.",
    },
    "de": {
        # [1782]
        "Victoria Chen, MRICS": "Victoria Chen, MRICS",
        # [2542]
        "Zero-Proof Shrubs": "Alkoholfreie Shrubs",
        # [5955]
        "Warehouse Loft · 28,000 sq ft · 18 Weeks": "Lager-Loft · 2.601 m² (28.000 sq ft) · 18 Wochen",
        # [5958]
        "Commercial Core · 44,000 sq ft · 26 Weeks": "Kommerzieller Kern · 4.088 m² (44.000 sq ft) · 26 Wochen",
        # [5961]
        "Refurbishment · 36,500 sq ft · 22 Weeks": "Sanierung · 3.391 m² (36.500 sq ft) · 22 Wochen",
        # [5964]
        "Commercial Core · 19,200 sq ft · 14 Weeks": "Kommerzieller Kern · 1.784 m² (19.200 sq ft) · 14 Wochen",
        # [6604]
        "2,500 – 25,000 sq ft": "2.500 – 25.000 sq ft",
        # [6688]
        "110,000 sq ft Life-Science / Flex · €42/m² (Sample)": "110.000 sq ft Life-Science / Flex · 42 €/m² (Beispiel)",
        # [8851]
        "BONDED CLEARANCE & TRADE COMPLIANCE": "ZOLLFREIGABE UND HANDELS-COMPLIANCE",
    },
    "el": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Ιδρύθηκε ως εργαστήριο δύο θέσεων για πλαίσια από ξύλο φλαμουριάς και πάνελ",
        # [2024]
        "Gallery Limestone, Deep Bordeaux & Matte Ink (Editorial Gallery Light) · 6 Business Pages": "Ασβεστόλιθος Γκαλερί, Βαθύ Μπορντό & Ματ Μελάνι (Φωτεινή Εκδοτική Γκαλερί) · 6 Επιχειρηματικές Σελίδες",
        # [3152]
        "ENTIU 4.0 Reference Demo (ENTIU-PHOTO-001) — Illustrative Editorial Photography brand. Replace with your business details.": "Επίδειξη Αναφοράς ENTIU 4.0 (ENTIU-PHOTO-001) — Ενδεικτική επωνυμία Φωτογραφίας Ρεπορτάζ & Εκδόσεων. Αντικαταστήστε με τα στοιχεία της επιχείρησής σας.",
        # [3235]
        "ENTIU 4.0 Reference Demo (ENTIU-PHOTO-003) — Illustrative Commercial Architecture & Editorial brand. Replace with your business details.": "Επίδειξη Αναφοράς ENTIU 4.0 (ENTIU-PHOTO-003) — Ενδεικτική επωνυμία Εμπορικής Αρχιτεκτονικής & Εκδοτικής Φωτογραφίας. Αντικαταστήστε με τα στοιχεία της επιχείρησής σας.",
        # [6023]
        "NBS-Aligned Tender Schedules · Open-Book Preliminaries · +44 20 7946 0392": "Πρότυπα Προδιαγραφών Διαγωνισμού κατά NBS · Προκαταρκτικά Open-Book · +44 20 7946 0392",
        # [6958]
        "Mult-box XLR press split": "Διανομέας ήχου Τύπου Multi-box XLR",
    },
    "es": {
        # [671]
        "Hearth Home": "Inicio — Hearth",
        # [1782]
        "Victoria Chen, MRICS": "Victoria Chen, MRICS",
        # [4195]
        "Hardware & STEM · B2": "Hardware y STEM · B2",
        # [10422]
        "Illustrative plans are non-insurance preventive care schedules; no live billing is active in this demo.": "Los planes ilustrativos son programas de atención preventiva que no están cubiertos por seguros; no hay facturación activa en esta demostración.",
    },
    "es-mx": {
        # [671]
        "Hearth Home": "Inicio — Hearth",
        # [1782]
        "Victoria Chen, MRICS": "Victoria Chen, MRICS",
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "Despacho en Londres 24/7 · Registro Gas Safe (muestra)",
        # [4195]
        "Hardware & STEM · B2": "Hardware y STEM · B2",
        # [10422]
        "Illustrative plans are non-insurance preventive care schedules; no live billing is active in this demo.": "Los planes ilustrativos son programas de atención preventiva que no están cubiertos por seguros; no hay facturación activa en esta demostración.",
    },
    "fi": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Perustettu kaksipaikkaiseksi saarnirunko- ja paneelityöpajaksi",
        # [6958]
        "Mult-box XLR press split": "Multi-box XLR -lehdistöjakaja",
        # [9225]
        "OVERNIGHT TRUNKING": "YÖLLINEN RUNKOKULJETUS",
    },
    "fr": {
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "Répartition Londres 24/7 · Agréé Gas Safe (échantillon)",
        # [3361]
        "Gas Safe G3:": "Agréé Gas Safe G3 :",
        # [4195]
        "Hardware & STEM · B2": "Matériel et STEM · B2",
        # [5087]
        "Frozen mousse entremets glazed at 33°C for an unbroken plum-chocolate reflection.": "Entremets mousse glacés à 33 °C pour un reflet prune-chocolat ininterrompu.",
        # [6688]
        "110,000 sq ft Life-Science / Flex · €42/m² (Sample)": "110 000 sq ft Life-Science / Flex · 42 €/m² (Échantillon)",
    },
    "fr-ca": {
        # [4195]
        "Hardware & STEM · B2": "Matériel et STIM · B2",
        # [5087]
        "Frozen mousse entremets glazed at 33°C for an unbroken plum-chocolate reflection.": "Entremets mousse glacé à 33 °C pour un reflet prune-chocolat ininterrompu.",
        # [6688]
        "110,000 sq ft Life-Science / Flex · €42/m² (Sample)": "110 000 sq ft Life-Science / Flex · 42 €/m² (échantillon)",
    },
    "he": {
        # [378]
        "Submit Quick Brief": "שלח תקציר מהיר",
        # [414]
        "Case Dossier": "תיק מקרה",
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "נוסדה כסדנה דו-מפרצית למסגרות עץ מילה ופאנלים",
        # [759]
        "Glazed entremets, cultured butter croissants, and midnight macarons.": "קינוחי אנטרה מזוגגים, קרואסוני חמאה מתורבתים ומקרוני חצות.",
        # [1742]
        "1.4M sq ft": "1.4 מיליון רגל רבוע",
        # [1747]
        "Benchmark prime net initial yield": "תשואה ראשונית נטו של מדד הפריים",
        # [1769]
        "£94 / sq ft": "94 פאונד / רגל רבוע",
        # [2024]
        "Gallery Limestone, Deep Bordeaux & Matte Ink (Editorial Gallery Light) · 6 Business Pages": "אבן גיר גלריה, בורדו עמוק ודיו מט (גלריה עריכתית בהירה) · 6 דפים עסקיים",
        # [2845]
        "3 HARCOURT YARD, INNER TEMPLE, LONDON EC4Y 9BX (SAMPLE)": "3 הארקורט יארד, אינר טמפל, לונדון EC4Y 9BX (דוגמה)",
        # [2857]
        "Inner Chambers Reference Library · Illustrative Heritage Setting": "ספריית העזר של הלשכות הפנימיות · סביבת מורשת להמחשה",
        # [3919]
        "Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.": "בית חולים וטרינרי לחירום 24/7 להמחשה, יחידה לטיפול נמרץ, חדר ניתוח רקמות רכות ושירות לחיות אקזוטיות.",
        # [3960]
        "Candidate Readiness Checklist": "רשימת תיוג למוכנות מועמדים",
        # [5308]
        "Signature Cut": "תספורת חתימה",
        # [5466]
        "Rituals — Signature Straight-Razor Shaves, Facials & Scalp Care — Sovereign Shave Lounge (Sample)": "טקסים - גילוח תער קלאסי, טיפולי פנים וטיפוח קרקפת - טרקלין Sovereign Shave (לדוגמה)",
        # [5854]
        "Stair treads, sills & cabinetry": "מדרכים למדרגות, אדני חלונות ונגרות",
        # [5955]
        "Warehouse Loft · 28,000 sq ft · 18 Weeks": "לופט מחסן · 2,601 מ\"ר (28,000 רגל רבוע) · 18 שבועות",
        # [5961]
        "Refurbishment · 36,500 sq ft · 22 Weeks": "שיפוץ · 3,391 מ\"ר (36,500 רגל רבוע) · 22 שבועות",
        # [6661]
        "$118 / sq ft": "118 דולר / רגל רבוע",
        # [6664]
        "£86 / sq ft": "86 פאונד / רגל רבוע",
        # [6684]
        "185,000 sq ft Flagship HQ · £112/sq ft (Sample)": "מטה דגל בשטח 185,000 רגל רבוע · £112/רגל רבוע (דוגמה)",
        # [6687]
        "92,000 sq ft Flagship HQ · $96/sq ft (Sample)": "מטה דגל בשטח 92,000 רגל רבוע · $96/רגל רבוע (דוגמה)",
        # [6690]
        "140,000 sq ft Waterfront Mixed-Use · $88/sq ft (Sample)": "מתחם עירוב שימושים על קו המים 140,000 רגל רבוע · $88/רגל רבוע (דוגמה)",
        # [6967]
        "RFP Pre-Production Checklist": "רשימת תיוג קדם-ייצור RFP",
        # [6995]
        "Synchronized lectern kits, ISO camera switching, and low-latency remote speaker injection across four halls.": "ערכות פודיום מסונכרנות, מיתוג מצלמות ISO והזרקת דוברים מרחוק בהשהיה נמוכה בארבעה אולמות.",
        # [7235]
        "Onboarding Checklist": "רשימת תיוג לקליטת לקוחות",
        # [7596]
        "6,800 Sq Ft Industrial Gym · Sheffield": "חדר כושר תעשייתי בשטח 6,800 רגל רבוע · שפילד",
        # [8265]
        "Counter Desk (Sample): +1 555-0188": "דלפק קבלה (דוגמה): +1 555-0188",
        # [8594]
        "Counsel Consultation & Matter Intake": "ייעוץ משפטי וקליטת תיק",
        # [8814]
        "Cross-examination of factual and expert witnesses, written closing submissions, and consequential costs or permission-to-appeal hearings.": "חקירה נגדית של עדים עובדתיים ועדים מומחים, סיכומים בכתב, ודיונים בהוצאות משפט או בבקשות רשות ערעור.",
        # [9175]
        "Tail-lift or pump-truck offload directly at dock.": "פריקה בדופן הידראולית או בעגלת משטחים ישירות ברציף.",
        # [9201]
        "Zero-emission indoor MHE handling up to 11.5m racking heights.": "שינוע פנים חשמלי ללא פליטות ב-MHE בגובה מדפים של עד 11.5 מטר.",
        # [9270]
        "Regional traffic planners pair outbound pallet trunks with inbound supplier collections to cut empty running.": "מתכנני תנועה אזוריים משלבים קווי משטחים יוצאים עם איסופי ספקים חוזרים כדי לצמצם נסיעות ריקות.",
        # [9385]
        "Brassed magnesium-copper body reserved for tight interior journalism and street framing.": "גוף מגנזיום-נחושת מצופה פליז השמור לצילום פנים ממוקד ולמסגור רחוב.",
        # [9547]
        "Plate 06 · Faceted Skylight Atrium": "לוח 06 · אטריום צוהר גג רב-צלעי",
        # [9583]
        "When weather-independent precision is required for architectural timber models, material samples, or architect portraits, we shoot inside our 1,800 sq ft Barbican cove studio.": "כאשר נדרש דיוק בלתי תלוי במזג האוויר עבור דגמי עץ אדריכליים, דגימות חומרים או דיוקנאות אדריכלים, אנו מצלמים בתוך סטודיו Barbican cove שלנו בשטח 1,800 רגל רבוע.",
        # [9957]
        "Browse illustrative South-West residential installations combining rooftop PV, home storage, and solar-diverting EV wallboxes.": "עיין במתקני מגורים מדגימים בדרום-מערב המשלבים מערכות PV על הגג, אחסון ביתי ומטעני EV חכמים להטיית עודפי שמש.",
        # [10160]
        "Illustrative grid-upgrade avoidance using co-located rooftop PV and containerized LFP storage.": "הימנעות להמחשה משדרוג רשת באמצעות PV במיקום משותף על הגג ואחסון LFP במכולות.",
    },
    "hi": {
        # [2932]
        "CDS / ETSF": "CDS / ETSF",
        # [8858]
        "ETSF Bonded Warehousing": "ETSF बॉन्डेड वेयरहाउसिंग",
        # [10331]
        "60 kWh LFP": "60 किलोवाट-घंटा एलएफपी",
    },
    "hu": {
        # [159]
        "OXFORD · GENEVA · BOSTON EXECUTIVE FELLOWSHIPS": "OXFORD · GENF · BOSTON VEZETŐI ÖSZTÖNDÍJAK",
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Kétállásos kőrisfaváz- és panelműhelyként alakult",
        # [7435]
        "Multi-currency FX revaluation locked at month-end close": "Többdevizás árfolyam-átértékelés a hónap végi záráskor rögzítve",
        # [7596]
        "6,800 Sq Ft Industrial Gym · Sheffield": "6 800 sq ft Ipari edzőterem · Sheffield",
        # [8646]
        "CO-CHAIR, VENTURE & AI · NEW YORK (SAMPLE)": "TÁRSELNÖK, KOCKÁZATI TŐKE ÉS AI · NEW YORK (MINTA)",
        # [8926]
        "20FT DRY VAN": "20 LÁBAS SZÁRAZ KONTÉNER",
        # [9957]
        "Browse illustrative South-West residential installations combining rooftop PV, home storage, and solar-diverting EV wallboxes.": "Böngésszen szemléltető délnyugati lakossági telepítések között, amelyek tetőtéri PV-t, otthoni energiatárolót és szolárvezérelt EV fali töltőket kombinálnak.",
    },
    "id": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Didirikan sebagai bengkel rangka kayu ash & panel dua ruang",
        # [737]
        "Roasted Cocoa & Dark Rye (£6.20)": "Kakao Panggang & Gandum Hitam Pekat (£6,20)",
        # [1742]
        "1.4M sq ft": "1,4 juta kaki persegi",
        # [1828]
        "04 · Evening Dining": "04 · Santap Malam",
        # [8372]
        "Peak Powder (Dec–Feb)": "Salju Terbaik Musim Puncak (Des–Feb)",
        # [9197]
        "Bonded and general-merchandise warehouses equipped with high-bay racking, electric forklifts, and direct motorway access.": "Gudang berikat dan gudang barang dagangan umum yang dilengkapi dengan rak bertingkat tinggi, forklift listrik, dan akses jalan tol langsung.",
        # [10136]
        "Pre-terminated MV step-up transformers and combiner skids reducing on-site commissioning time.": "Trafo step-up MV pra-terminasi dan skid penggabung yang mempercepat waktu komisioning di lokasi.",
    },
    "it": {
        # [1300]
        "0.11 W/m²K Wall Assembly": "Assemblaggio Parete 0,11 W/m²K",
        # [1782]
        "Victoria Chen, MRICS": "Victoria Chen, MRICS",
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "Spedizione a Londra 24/7 · Registrato Gas Safe (campione)",
        # [3361]
        "Gas Safe G3:": "Gas Safe G3:",
        # [6629]
        "Headline Rent (£/sq ft)": "Affitto principale (£/sq ft)",
    },
    "ja": {
        # [1359]
        "Verified ≤ 0.6 ACH50 airtightness": "検証済み気密性 ≤ 0.6 ACH50",
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "24時間365日ロンドン出動・Gas Safe登録済み（サンプル）",
        # [9929]
        "All flow capacities and build specifications are illustrative reference figures for Mercer & Brass Bathworks (Sample).": "すべての流量容量と製造仕様は、Mercer & Brass Bathworks（サンプル）の参考値です。",
    },
    "ko": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "2개의 작업 베이로 구성된 물푸레나무 프레임 및 패널 공방으로 설립",
        # [4787]
        "Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.": "물푸레나무 차체 프레임 복원, 수제작 머드가드 및 해안 랠리용 냉각 시스템 업그레이드.",
        # [2687]
        "Steaming alpine spring pools, 85°C Swiss stone-pine sauna, and glacial cold plunge overlooking twilight larch ridges.": "김이 모락모락 나는 고산 온천 풀, 85°C 스위스 잣나무 사우나, 황혼의 낙엽송 능선이 내려다보이는 빙하 냉탕.",
        # [2898]
        "3 Harcourt Yard, Inner Temple, London EC4Y 9BX (Sample) · +44 20 7946 0724": "영국 런던 이너템플 하코트 야드 3번지 EC4Y 9BX (샘플) · +44 20 7946 0724",
        # [4857]
        "Same-day handover is standard for HV battery audits; ceramic and PPF slots include indoor 11 kW top-up charging prior to collection.": "HV 배터리 점검 시 당일 인도가 표준이며, 세라믹 및 PPF 예약에는 출고 전 실내 11 kW 추가 충전이 포함됩니다.",
        # [5068]
        "Split warm baguette layered with cultured butter, comte cheese, cornichons, and bitter greens.": "따뜻한 바게트에 배양 버터, 콩테 치즈, 코니숑, 씁쓸한 채소를 겹겹이 쌓았습니다.",
        # [5350]
        "Book Appointment": "예약하기",
        # [5484]
        "Reserve Appointment (Demo) — Lumière Atelier (ENTIU Demo)": "예약 신청(데모) — Lumière Atelier(ENTIU 데모)",
        # [5486]
        "Reserve Appointment (Demo)": "예약 신청(데모)",
        # [5543]
        "Half-Day Conservatory Retreats": "반나절 온실 리트리트",
        # [7016]
        "Modular gallery display vitrines, matte plaster walls, and concealed power routing built off-site for 4-hour install.": "모듈형 갤러리 진열장, 무광 석고 벽체 및 매립형 전원 배선을 사전 제작하여 4시간 만에 현장 설치합니다.",
        # [8148]
        "Botanical Plant": "식물성 (비건)",
        # [8594]
        "Counsel Consultation & Matter Intake": "변호사 상담 및 사건 접수",
        # [9102]
        "Dual-redundant chillers with automated backup diesel generation.": "자동 백업 디젤 발전 기능을 갖춘 이중화 냉각기입니다.",
    },
    "nl": {
        # [1416]
        "Turnkey CAT-B (£165/sq ft)": "Kant-en-klare CAT-B (£ 165/sq ft)",
        # [1764]
        "£112 / sq ft": "£ 112 / sq ft",
        # [1769]
        "£94 / sq ft": "£ 94 / sq ft",
        # [1773]
        "£105 / sq ft": "£ 105 / sq ft",
        # [4195]
        "Hardware & STEM · B2": "Hardware & STEM · B2",
        # [5955]
        "Warehouse Loft · 28,000 sq ft · 18 Weeks": "Magazijnloft · 2.601 m² (28.000 sq ft) · 18 weken",
        # [5958]
        "Commercial Core · 44,000 sq ft · 26 Weeks": "Commerciële kern · 4.088 m² (44.000 sq ft) · 26 weken",
        # [5961]
        "Refurbishment · 36,500 sq ft · 22 Weeks": "Renovatie · 3.391 m² (36.500 sq ft) · 22 weken",
        # [5964]
        "Commercial Core · 19,200 sq ft · 14 Weeks": "Commerciële kern · 1.784 m² (19.200 sq ft) · 14 weken",
        # [6014]
        "Floor Area (sq ft) *": "Vloeroppervlak (sq ft) *",
        # [6585]
        "Comprehensive rent-free negotiation, fit-out capex allowances, and expansion option structuring for 50,000+ sq ft occupiers.": "Uitgebreide huurvrije onderhandelingen, toelagen voor aanpassingsinvesteringen en structurering van uitbreidingsopties voor gebruikers van meer dan 50.000 sq ft.",
        # [6624]
        "Net Internal (sq ft)": "Netto intern (sq ft)",
        # [6629]
        "Headline Rent (£/sq ft)": "Nominale huurprijs (£/sq ft)",
        # [6664]
        "£86 / sq ft": "£ 86 / sq ft",
        # [6684]
        "185,000 sq ft Flagship HQ · £112/sq ft (Sample)": "185.000 sq ft vlaggenschiphoofdkwartier · £ 112/sq ft (voorbeeld)",
        # [6687]
        "92,000 sq ft Flagship HQ · $96/sq ft (Sample)": "92.000 sq ft vlaggenschiphoofdkwartier · $ 96/sq ft (voorbeeld)",
        # [6688]
        "110,000 sq ft Life-Science / Flex · €42/m² (Sample)": "110.000 sq ft Life-Science / Flex · € 42/m² (voorbeeld)",
        # [6690]
        "140,000 sq ft Waterfront Mixed-Use · $88/sq ft (Sample)": "140.000 sq ft waterkant gemengd gebruik · $ 88/sq ft (voorbeeld)",
        # [9436]
        "Each clamshell box holds ten 11×14 inch signed silver gelatin prints interleaved with archival glassine tissue and colophon notes.": "Elke clamshell-doos bevat tien gesigneerde zilvergelatineafdrukken van 28 × 35 cm (11×14 inch), doorschoten met archiefpergamijn en colofonaantekeningen.",
        # [9583]
        "When weather-independent precision is required for architectural timber models, material samples, or architect portraits, we shoot inside our 1,800 sq ft Barbican cove studio.": "Wanneer weersonafhankelijke precisie vereist is voor architectonische houtmodellen, materiaalmonsters of architectenportretten, fotograferen we in onze Barbican Cove-studio van 1.800 sq ft.",
    },
    "no": {
        # [1764]
        "£112 / sq ft": "£112 / sq ft",
        # [6645]
        "15,800 sq ft (1,468 m²)": "15 800 sq ft (1 468 m²)",
        # [8851]
        "BONDED CLEARANCE & TRADE COMPLIANCE": "TOLLKLARERING OG HANDELSETTERLEVELSE",
    },
    "pl": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Założona jako dwustanowiskowa pracownia ram jesionowych i paneli",
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "Całodobowa dyspozytornia w Londynie · Rejestracja Gas Safe (próbka)",
        # [3361]
        "Gas Safe G3:": "Uprawnienia Gas Safe G3:",
        # [4976]
        "1.5 kg cotton bags of T85 Wheat and T130 Rye are packed each Thursday afternoon.": "Bawełniane worki 1,5 kg z pszenicą T85 i żytem T130 są pakowane w każdy czwartek po południu.",
        # [5978]
        "Outrigger ground-bearing calculations, exclusion zones, and banksman radio discipline on every steel lift.": "Obliczenia nośności gruntu pod podpory wysięgników, strefy wyłączone i dyscyplina radiowa sygnalisty przy każdym podnoszeniu stali.",
        # [6014]
        "Floor Area (sq ft) *": "Powierzchnia podłogi (sq ft) *",
        # [6629]
        "Headline Rent (£/sq ft)": "Czynsz bazowy (£/sq ft)",
        # [6684]
        "185,000 sq ft Flagship HQ · £112/sq ft (Sample)": "Flagowa siedziba o powierzchni 185 000 stóp kwadratowych · 112 GBP/sq ft (próbka)",
        # [6687]
        "92,000 sq ft Flagship HQ · $96/sq ft (Sample)": "Flagowa siedziba o powierzchni 92 000 stóp kwadratowych · 96 USD/sq ft (próbka)",
        # [6690]
        "140,000 sq ft Waterfront Mixed-Use · $88/sq ft (Sample)": "140 000 stóp kw. na nabrzeżu o mieszanym przeznaczeniu · 88 USD/sq ft (próbka)",
        # [6958]
        "Mult-box XLR press split": "Rozdzielacz sygnału prasowego Multi-box XLR",
        # [7596]
        "6,800 Sq Ft Industrial Gym · Sheffield": "Siłownia przemysłowa o powierzchni 6800 stóp kw. · Sheffield",
    },
    "pt": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Fundada como uma oficina de dois vãos de estrutura em freixo e painéis",
        # [5955]
        "Warehouse Loft · 28,000 sq ft · 18 Weeks": "Loft de armazém · 2 601 m² (28 000 sq ft) · 18 semanas",
        # [5958]
        "Commercial Core · 44,000 sq ft · 26 Weeks": "Núcleo Comercial · 4 088 m² (44 000 sq ft) · 26 semanas",
        # [5964]
        "Commercial Core · 19,200 sq ft · 14 Weeks": "Núcleo Comercial · 1 784 m² (19 200 sq ft) · 14 semanas",
    },
    "pt-br": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Fundada como uma oficina de dois vãos de estrutura em freixo e painéis",
    },
    "ro": {
        # [4195]
        "Hardware & STEM · B2": "Hardware și STEM · B2",
        # [6023]
        "NBS-Aligned Tender Schedules · Open-Book Preliminaries · +44 20 7946 0392": "Programe de licitație aliniate la NBS · Preliminarii cu carte deschisă · +44 20 7946 0392",
    },
    "ru": {
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "Круглосуточная диспетчерская по Лондону · Регистрация Gas Safe (образец)",
        # [3361]
        "Gas Safe G3:": "Регистрация Gas Safe G3:",
        # [8742]
        "Members accept instructions via traditional solicitor referral as well as Direct Public Access where appropriate. All figures below are illustrative demo estimates exclusive of VAT.": "Участники принимают поручения как по традиционному направлению от солиситоров, так и через прямой публичный доступ, где это применимо. Все приведенные ниже суммы являются примерными оценочными показателями без учета НДС.",
        # [9522]
        "Total Shared Package:": "Общий совместный пакет:",
        # [10541]
        "Every patient is tracked with thigh circumference, joint goniometry, and gait symmetry notes shared back to the referring DVM.": "У каждого пациента отслеживается окружность бедра, гониометрия суставов и показатели симметрии походки, которые передаются направившему ветеринарному врачу.",
    },
    "sk": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Založená ako dielňa s dvoma stániami na výrobu jaseňových rámov a panelov",
        # [3220]
        "Send your editorial brief, shoot window, or negative reference. (Sample demo form — connect your studio inbox or backend before live deployment.)": "Odošlite svoj redakčný brief, okno fotenia alebo referenciu negatívu. (Ukážkový formulár – pred živým nasadením prepojte svoju štúdiovú schránku alebo backend.)",
        # [6687]
        "92,000 sq ft Flagship HQ · $96/sq ft (Sample)": "Hlavné sídlo s rozlohou 92 000 štvorcových stôp · 96 USD/sq ft (vzorka)",
        # [6690]
        "140,000 sq ft Waterfront Mixed-Use · $88/sq ft (Sample)": "140 000 štvorcových stôp na nábreží na zmiešané použitie · 88 USD/sq ft (vzorka)",
        # [6958]
        "Mult-box XLR press split": "Novinársky rozbočovač Multi-box XLR",
    },
    "sv": {
        # [1455]
        "Pioneer Brick Warehouse — 28,000 sq ft Fit-Out": "Pioneer Brick Warehouse — 28 000 sq ft inredning",
        # [1625]
        "Bring current topical skincare & supplement list": "Ta med aktuell lista över hudvårdsprodukter & kosttillskott",
        # [1742]
        "1.4M sq ft": "1,4 miljoner sq ft",
        # [1762]
        "185,000 sq ft": "185 000 sq ft",
        # [1764]
        "£112 / sq ft": "112 £ / sq ft",
        # [1767]
        "124,000 sq ft": "124 000 sq ft",
        # [1769]
        "£94 / sq ft": "94 £ / sq ft",
        # [1772]
        "240,000 sq ft": "240 000 sq ft",
        # [1773]
        "£105 / sq ft": "105 £ / sq ft",
        # [1786]
        "25,000 – 75,000 sq ft": "25 000 – 75 000 sq ft",
        # [1787]
        "75,000 – 150,000 sq ft": "75 000 – 150 000 sq ft",
        # [5955]
        "Warehouse Loft · 28,000 sq ft · 18 Weeks": "Lagerloft · 2 601 m² (28 000 sq ft) · 18 veckor",
        # [5958]
        "Commercial Core · 44,000 sq ft · 26 Weeks": "Kommersiell kärna · 4 088 m² (44 000 sq ft) · 26 veckor",
        # [5961]
        "Refurbishment · 36,500 sq ft · 22 Weeks": "Renovering · 3 391 m² (36 500 sq ft) · 22 veckor",
        # [5964]
        "Commercial Core · 19,200 sq ft · 14 Weeks": "Kommersiell kärna · 1 784 m² (19 200 sq ft) · 14 veckor",
        # [6014]
        "Floor Area (sq ft) *": "Golvarea (sq ft) *",
        # [6604]
        "2,500 – 25,000 sq ft": "2 500 – 25 000 sq ft",
        # [6624]
        "Net Internal (sq ft)": "Netto internt (sq ft)",
        # [6657]
        "+410,000 sq ft": "+410 000 sq ft",
        # [6661]
        "$118 / sq ft": "118 USD / sq ft",
        # [6662]
        "+520,000 sq ft": "+520 000 sq ft",
        # [6664]
        "£86 / sq ft": "86 £ / sq ft",
        # [9583]
        "When weather-independent precision is required for architectural timber models, material samples, or architect portraits, we shoot inside our 1,800 sq ft Barbican cove studio.": "När väderoberoende precision krävs för arkitektoniska trämodeller, materialprover eller arkitektporträtt, fotograferar vi inne i vår 1 800 sq ft stora Barbican cove-studio.",
        # [10320]
        "Plan year-round rural energy independence around winter solstice irradiation and realistic household appliance loads.": "Planera energioberoende på landsbygden året runt utifrån vintersolståndets solinstrålning och realistiska hushållsbelastningar.",
    },
    "th": {
        # [379]
        "Monolith Design Co. (Sample Demo)": "Monolith Design Co. (ตัวอย่างเดโม)",
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "ก่อตั้งขึ้นเป็นเวิร์กช็อปโครงไม้แอชและแผงตัวถังขนาดสองช่องจอด",
        # [1214]
        "Verdant Botanical Spa (Sample Demo)": "Verdant Botanical Spa (ตัวอย่างเดโม)",
        # [1262]
        "Atelier Voss Hair Studio (Sample Demo)": "Atelier Voss Hair Studio (ตัวอย่างเดโม)",
        # [2408]
        "Warm Oat Linen, Terracotta Clay & Espresso · 6 Pages": "ผ้าลินินข้าวโอ๊ตอบอุ่น ดินเผา และเอสเปรสโซ · 6 หน้า",
        # [2932]
        "CDS / ETSF": "CDS / ETSF",
        # [3055]
        "Quick Cold-Chain Dispatch Telemetry Request": "คำขอข้อมูลเทเลเมทรีการจัดส่งแบบควบคุมความเย็นด่วน",
        # [3391]
        "Kaldor Hydronics (Sample) designs and commissions room-by-room underfloor heating loops, hydraulic separation buffers, and weather-compensated heat pump plant across Yorkshire and the North.": "Kaldor Hydronics (ตัวอย่าง) ออกแบบและติดตั้งระบบทำความร้อนใต้พื้นแบบแยกรายห้อง บัฟเฟอร์แยกแรงดันไฮดรอลิก และระบบปั๊มความร้อนชดเชยสภาพอากาศทั่วยอร์กเชียร์และภาคเหนือ",
        # [3789]
        "Illustrative sample schedule — no live medical booking": "ตารางตัวอย่างประกอบ — ไม่มีการจองทางการแพทย์จริง",
        # [4195]
        "Hardware & STEM · B2": "ฮาร์ดแวร์และ STEM · B2",
        # [4464]
        "Typographic editorial direction and archival monograph index.": "ทิศทางบรรณาธิการด้านการพิมพ์และดัชนีเอกสารวิชาการสำคัญ",
        # [4812]
        "Interactive Five-Stage Inspection Checklist": "รายการตรวจสอบ 5 ขั้นตอนแบบโต้ตอบ",
        # [5053]
        "Toasted Seed Campagne": "ขนมปังคัมปาญธัญพืชคั่ว",
        # [5252]
        "Scalded Cracked Rye · 24h Ferment": "ข้าวไรย์บดลวกน้ำร้อน · หมัก 24 ชม.",
        # [6958]
        "Mult-box XLR press split": "กล่องแยกสัญญาณเสียงสื่อมวลชน Multi-box XLR",
        # [7109]
        "All arches and columns use concealed steel baseplates wrapped in travertine or brushed bronze sleeves.": "ส่วนโค้งและเสาทั้งหมดใช้แผ่นฐานเหล็กแบบซ่อนที่หุ้มด้วยหินทราเวอร์ทีนหรือปลอกบรอนซ์ขัดเงา",
        # [8265]
        "Counter Desk (Sample): +1 555-0188": "เคาน์เตอร์ต้อนรับ (ตัวอย่าง): +1 555-0188",
        # [9338]
        "Our Clerkenwell wet lab processes black-and-white and C-41 negatives in small rotary and dip-and-dunk batches, followed by bespoke dodging, burning, and split-grade filtration under condenser enlargers.": "ห้องปฏิบัติการล้างฟิล์ม Clerkenwell ของเราล้างฟิล์มเนกาทีฟขาวดำและ C-41 ในชุดขนาดเล็กทั้งแบบหมุนและแบบจุ่มล้าง ตามด้วยการหลบแสง เพิ่มแสง และการกรองแยกเกรดเฉพาะจุดภายใต้เครื่องขยายคอนเดนเซอร์",
        # [9466]
        "Post-industrial brick depots and public libraries archived over four winter seasons.": "คลังอิฐยุคหลังอุตสาหกรรมและห้องสมุดสาธารณะที่บันทึกไว้ตลอด 4 ฤดูหนาว",
        # [9511]
        "Optional Add-On": "ตัวเลือกเสริม",
        # [10485]
        "Assisted harness buoyancy for proprioceptive retraining following spinal surgery.": "การช่วยพยุงตัวด้วยสายรัดในน้ำเพื่อฝึกฟื้นฟูการรับรู้ตำแหน่งข้อต่อหลังการผ่าตัดกระดูกสันหลัง",
    },
    "tr": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "İki bölmeli dişbudak ahşap iskelet ve panel atölyesi olarak kuruldu",
        # [1782]
        "Victoria Chen, MRICS": "Victoria Chen, MRICS",
        # [3308]
        "24/7 London Dispatch · Gas Safe Registered (Sample)": "7/24 Londra Sevkiyat · Gas Safe Kayıtlı (Örnek)",
        # [4729]
        "Engine & gearbox rebuild, wiring loom, full leather & veneer trim": "Motor ve şanzıman yenileme, kablo tesisatı, tam deri ve ahşap kaplama döşeme",
        # [6014]
        "Floor Area (sq ft) *": "Kat Alanı (sq ft) *",
        # [6687]
        "92,000 sq ft Flagship HQ · $96/sq ft (Sample)": "92.000 sq ft Amiral Gemisi Genel Merkezi · 96 $/ft² (Örnek)",
        # [6690]
        "140,000 sq ft Waterfront Mixed-Use · $88/sq ft (Sample)": "140.000 sq ft Sahil Karma Kullanım · 88 $/ft² (Örnek)",
        # [9880]
        "Deep soaking tub with concealed floor-level brass waste and spout.": "Zemin seviyesinde gizli pirinç gideri ve musluğu bulunan derin küvet.",
    },
    "uk": {
        # [5496]
        "Signature Treatment Menu — Lumière Atelier (ENTIU Demo)": "Меню фірмових процедур — Lumière Atelier (Демо ENTIU)",
        # [5831]
        "From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.": "Від фасадів із багатої на смолу серцевини модрини до блідих консольних сходинок із ясена — кожна поверхня в нашому студійному індексі підібрана для якості повітря в приміщенні з нульовим вмістом летких органічних сполук (VOC) і шляхетного старіння.",
        # [9172]
        "Real-time ETA updates shared with consignee warehouse.": "Оновлення орієнтовного часу прибуття (ETA) в реальному часі передаються на склад одержувача.",
        # [9901]
        "Indicative guide ranges cover first-fix copper, tanking, tiling, and certified handover.": "Орієнтовні діапазони охоплюють первинну розводку мідних труб, гідроізоляцію, укладання плитки та сертифіковану здачу.",
    },
    "vi": {
        # [536]
        "Founded as a two-bay ash-frame & panel workshop": "Được thành lập như một xưởng chế tác khung gỗ tần bì và thân vỏ gồm hai khoang",
        # [864]
        "We roast washed Kenyan and Ethiopian lots lightly so crisp stone-fruit acidity cuts cleanly through cultured butter and dark rye.": "Chúng tôi rang nhẹ các lô cà phê Kenya và Ethiopia sơ chế ướt để vị chua thanh của trái cây hạch hòa quyện sắc nét qua bơ lên men và bánh mì lúa mạch đen đậm vị.",
        # [1603]
        "Manual buccal release paired with cold-cryo microcurrent drainage for calm contour definition.": "Giải phóng cơ má thủ công kết hợp dẫn lưu dòng vi điện làm lạnh sâu giúp định hình đường nét thanh thoát.",
        # [2701]
        "Illustrative alpine chalet & thermal spa retreat. All seasonal rates and availability estimates are sample values.": "Khu nghỉ dưỡng chalet vùng núi cao & spa khoáng nóng minh họa. Mọi mức giá theo mùa và ước tính tình trạng phòng trống đều là số liệu mẫu.",
        # [3435]
        "9 Timber Mill Court, Leeds": "9 Timber Mill Court, Leeds",
        # [3606]
        "ILLUSTRATIVE FLEET YIELD": "SẢN LƯỢNG ĐỘI XE MINH HỌA",
        # [3686]
        "6.0 kWp steep-pitch array with 25 kWh storage and automatic backup generator integration for winter resilience.": "Hệ thống pin mái dốc cao 6,0 kWp kèm bộ lưu trữ 25 kWh và tích hợp máy phát điện dự phòng tự động cho mùa đông.",
        # [4999]
        "T130 Dark Danko Rye": "Lúa mạch đen đậm T130 Danko",
        # [5049]
        "Fragrant orchard olive oil laminated into the dough during coil folds for an ultra-silky interior.": "Dầu ô liu thơm được cán vào bột trong các lần gấp cuộn giúp ruột bánh siêu mềm mịn.",
        # [5051]
        "Dark malted rye paired with roasted cacao nibs and dried figs; balanced acidity and long keeping quality.": "Lúa mạch đen mạch nha sẫm màu kết hợp với hạt ca cao rang và sung khô; vị chua cân bằng và bảo quản được lâu.",
        # [5985]
        "Benchmark Standard": "Tiêu chuẩn đối chuẩn",
        # [6585]
        "Comprehensive rent-free negotiation, fit-out capex allowances, and expansion option structuring for 50,000+ sq ft occupiers.": "Đàm phán toàn diện về miễn phí thuê, trợ cấp vốn đầu tư hoàn thiện nội thất và cơ cấu tùy chọn mở rộng cho khách thuê từ 50.000 sq ft trở lên.",
        # [6958]
        "Mult-box XLR press split": "Bộ chia tín hiệu báo chí Multi-box XLR",
        # [8738]
        "Fee Transparency & Public Access Estimator — Bramwell Chambers (Sample)": "Công cụ ước tính mức độ minh bạch phí và quyền tiếp cận trực tiếp — Bramwell Chambers (Mẫu)",
        # [9157]
        "SAME-DAY POINT-TO-POINT": "GIAO NHẬN TRỰC TIẾP TRONG NGÀY",
        # [9401]
        "Titanium Copal": "Titan Copal",
        # [9408]
        "SHEET 05 / EXHIBITIONS & PRINTED MONOGRAPHS": "TỜ 05 / TRIỂN LÃM & CHUYÊN KHẢO IN",
        # [9583]
        "When weather-independent precision is required for architectural timber models, material samples, or architect portraits, we shoot inside our 1,800 sq ft Barbican cove studio.": "Khi cần độ chính xác không phụ thuộc thời tiết cho mô hình kiến trúc gỗ, mẫu vật liệu hoặc chân dung kiến trúc sư, chúng tôi chụp bên trong studio Barbican cove rộng 1.800 sq ft.",
        # [9923]
        "Linear Slot Gullies": "Rãnh thoát nước khe tuyến tính",
        # [10348]
        "1.8 kW": "1,8 kW",
    },
    "zh-cn": {
        # [30]
        "Institutional Navy, Alabaster & Heritage Slate": "机构海军蓝、雪花白与传统石板灰",
        # [31]
        "Modern Fintech Chalk, Deep Slate & Indigo": "现代金融科技粉白、深石板灰与靛蓝色",
        # [43]
        "Executive Midnight Navy & Steel Slate": "行政午夜海军蓝与钢石板灰",
        # [46]
        "Cryo Slate, Ice Mint & Telemetry Charcoal": "低温石板灰、冰薄荷绿与遥测炭灰色",
        # [51]
        "Emergency Brass, Slate & Steel Utility": "应急黄铜色、石板灰与钢铁实用风",
        # [57]
        "Warm Meadow Sage, Linen & Slate": "暖草地鼠尾草绿、亚麻色与石板灰",
        # [58]
        "Clean Nordic Sky, Soft Slate & Cobalt": "洁净北欧天蓝、柔和石板灰与钴蓝色",
        # [1434]
        "BCO Specification Aligned": "符合英国办公理事会（BCO）规范",
        # [2024]
        "Gallery Limestone, Deep Bordeaux & Matte Ink (Editorial Gallery Light) · 6 Business Pages": "画廊石灰岩、深波尔多红与哑光墨水黑（编辑画廊明亮风）· 6 个商业页面",
        # [2042]
        "Statutory Obligation (Illustrative)": "法定义务（示意）",
        # [2103]
        "Institutional Navy, Alabaster & Heritage Slate · 6 Business Pages": "机构海军蓝、雪花白与传统石板灰 · 6 个商业页面",
        # [2442]
        "Cadence-controlled sprint surges and aerobic recovery spins.": "节奏控制的冲刺爆发与有氧恢复骑行。",
        # [2842]
        "Template ENTIU-LAW-002 · Executive Midnight Navy & Steel Slate · 6 Pages · 8 Local Assets": "模板 ENTIU-LAW-002 · 行政午夜海军蓝与钢石板灰 · 6 个页面 · 8 个本地资产",
        # [2898]
        "3 Harcourt Yard, Inner Temple, London EC4Y 9BX (Sample) · +44 20 7946 0724": "伦敦内殿法学庭哈考特庭院 3 号 EC4Y 9BX（样本）· +44 20 7946 0724",
        # [3072]
        "Cryo Slate, Ice Mint & Telemetry Charcoal · 6 Pages": "低温石板灰、冰薄荷绿与遥测炭灰色 · 6 个页面",
        # [3493]
        "Request Atelier Slot": "预约工作室时段",
        # [5484]
        "Reserve Appointment (Demo) — Lumière Atelier (ENTIU Demo)": "预约申请（演示）— Lumière Atelier（ENTIU 演示）",
        # [5486]
        "Reserve Appointment (Demo)": "预约申请（演示）",
        # [5506]
        "Hydrosols are steam-distilled in filtered rainwater at 92°C to retain delicate chamomile azulene and eucalyptus cineole fractions. Stored in amber glass at 14°C.": "纯露在过滤后的雨水中于 92°C 下进行蒸汽蒸馏，以保留精致的洋甘菊薁和桉树脑成分。于 14°C 下储存在琥珀色玻璃瓶中。",
        # [6958]
        "Mult-box XLR press split": "多路 XLR 媒体新闻分线盒（Multi-box）",
        # [7622]
        "Stiff Power & Specialty Bars": "高刚性力量举杠铃与特种杠铃",
        # [8148]
        "Botanical Plant": "纯植物膳食",
        # [8591]
        "Conflict Check & Counsel Inquiry — Halcyon Legal Partners (Sample)": "利益冲突检查与律师咨询 — Halcyon Legal Partners（示例）",
        # [8951]
        "Ocean LCL Groupage": "海运拼箱（LCL）拼柜",
        # [9313]
        "Extended field reportage with archival darkroom work prints and bespoke licensing clearance. Guide fee: Custom Quote.": "扩展实地纪实报道，包含档案级暗房工作印样与定制授权许可。参考费用：定制报价。",
    },
    "zh-tw": {
        # [2898]
        "3 Harcourt Yard, Inner Temple, London EC4Y 9BX (Sample) · +44 20 7946 0724": "倫敦內殿哈科特庭院 3 號 EC4Y 9BX（範例）· +44 20 7946 0724",
        # [2932]
        "CDS / ETSF": "CDS / ETSF",
        # [2944]
        "Rotterdam Maasvlakte": "鹿特丹馬斯弗拉克特 (Maasvlakte)",
        # [5484]
        "Reserve Appointment (Demo) — Lumière Atelier (ENTIU Demo)": "預約申請（演示）— Lumière Atelier（ENTIU 演示）",
        # [5486]
        "Reserve Appointment (Demo)": "預約申請（演示）",
        # [5506]
        "Hydrosols are steam-distilled in filtered rainwater at 92°C to retain delicate chamomile azulene and eucalyptus cineole fractions. Stored in amber glass at 14°C.": "純露在過濾後的雨水中於 92°C 下進行蒸汽蒸餾，以保留精緻的洋甘菊薁和桉樹腦成分。於 14°C 下儲存在琥珀色玻璃瓶中。",
        # [6958]
        "Mult-box XLR press split": "多路 XLR 媒體新聞分線盒（Multi-box）",
        # [7573]
        "British Weight Lifting & Powerlifting Level 2+ Coaches": "英國舉重與健力二級以上認證教練",
        # [7622]
        "Stiff Power & Specialty Bars": "高剛性力量舉槓鈴與特種槓鈴",
        # [8148]
        "Botanical Plant": "純植物膳食",
        # [8591]
        "Conflict Check & Counsel Inquiry — Halcyon Legal Partners (Sample)": "利益衝突檢查與律師諮詢 — Halcyon Legal Partners（範例）",
        # [8951]
        "Ocean LCL Groupage": "海運拼箱（LCL）併櫃",
        # [9313]
        "Extended field reportage with archival darkroom work prints and bespoke licensing clearance. Guide fee: Custom Quote.": "擴展實地紀實報導，包含檔案級暗房工作印樣與客製化授權許可。參考費用：客製報價。",
    },
}
for _i9_lang, _i9_map in _ITER9_UI_TERM_OVERRIDES.items():
    UI_TERM_OVERRIDES.setdefault(_i9_lang, {}).update(_i9_map)

_ITER10_UI_TERM_OVERRIDES: Dict[str, Dict[str, str]] = {
    "ar": {
        "0% APR": "0% نسبة الفائدة السنوية",
        "Repayment Term (0% APR)": "مدة السداد (0% نسبة الفائدة السنوية)",
        "6 Months (0% APR)": "6 أشهر (0% نسبة الفائدة السنوية)",
        "12 Months (0% APR)": "12 شهرًا (0% نسبة الفائدة السنوية)",
        "18 Months (0% APR)": "18 شهرًا (0% نسبة الفائدة السنوية)",
        "24 Months (0% APR)": "24 شهرًا (0% نسبة الفائدة السنوية)",
        "Balance at 0% APR": "الرصيد عند 0% نسبة الفائدة السنوية",
        "GDP Compliance": "الامتثال لمعايير التوزيع الجيد (GDP)",
        "EU GDP 2013/C 343/01 · 21 CFR PART 11 TELEMETRY": "معايير التوزيع الجيد EU GDP 2013/C 343/01 · القياس عن بُعد 21 CFR الجزء 11",
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "الامتثال لمعايير التوزيع الجيد (GDP) — Vektor للوجستيات سلسلة التبريد (نموذج)",
        "EU GDP & CAPA Thermal Governance": "معايير EU GDP والحوكمة الحرارية CAPA",
        "Book GDP Shipment →": "حجز شحنة GDP ←",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "cs": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Soulad s GDP — Vektor Cold-Chain Logistics (ukázka)",
        "Book GDP Shipment →": "Zarezervujte si zásilku GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "LEED Platinum": "LEED Platinum",
    },
    "da": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "GDP-overholdelse — Vektor Cold-Chain Logistics (eksempel)",
        "EU GDP & CAPA Thermal Governance": "EU GDP & CAPA Termisk styring",
        "Book GDP Shipment →": "Book GDP-forsendelse →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "de": {
        "EU GDP & CAPA Thermal Governance": "EU-GDP und CAPA Thermal Governance",
        "EU GDP 2013/C 343/01": "EU-GDP 2013/C 343/01",
    },
    "el": {
        "0% APR": "0% ΣΕΠΕ",
        "Take home an itemised fee breakdown and 0% APR schedule with zero pressure.": "Πάρτε στο σπίτι μια αναλυτική κατανομή τελών και πρόγραμμα 0% ΣΕΠΕ με μηδενική πίεση.",
        "Repayment Term (0% APR)": "Προθεσμία αποπληρωμής (0% ΣΕΠΕ)",
        "6 Months (0% APR)": "6 μήνες (0% ΣΕΠΕ)",
        "12 Months (0% APR)": "12 μήνες (0% ΣΕΠΕ)",
        "18 Months (0% APR)": "18 μήνες (0% ΣΕΠΕ)",
        "24 Months (0% APR)": "24 μήνες (0% ΣΕΠΕ)",
        "Balance at 0% APR": "Υπόλοιπο σε 0% ΣΕΠΕ",
        "EU GDP 2013/C 343/01 · 21 CFR PART 11 TELEMETRY": "EU GDP 2013/C 343/01 · 21 CFR ΜΕΡΟΣ 11 ΤΗΛΕΜΕΤΡΙΑ",
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Συμμόρφωση με το GDP — Vektor Cold-Chain Logistics (Δείγμα)",
        "EU GDP & CAPA Thermal Governance": "Θερμική Διακυβέρνηση EU GDP και CAPA",
        "Book GDP Shipment →": "Κάντε κράτηση Αποστολής GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "Fleet & PPA Tiers →": "Στόλος & Επίπεδα PPA →",
        "Fleet Charging & PPA": "Φόρτιση στόλου & PPA",
        "PPA procurement tiers": "Επίπεδα προμήθειας PPA",
        "LEED Platinum": "LEED Platinum",
    },
    "es": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Cumplimiento de GDP: logística de cadena de frío Vektor (muestra)",
        "EU GDP & CAPA Thermal Governance": "GDP de la UE y gobernanza térmica CAPA",
        "Book GDP Shipment →": "Reservar envío GDP →",
        "EU GDP 2013/C 343/01": "GDP de la UE 2013/C 343/01",
        "PPA economics &": "Economía de PPA y",
        "35°C UFH Curve": "Curva UFH de 35°C",
    },
    "es-mx": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Cumplimiento de GDP: logística de cadena de frío Vektor (muestra)",
        "EU GDP & CAPA Thermal Governance": "GDP de la UE y gobernanza térmica CAPA",
        "Book GDP Shipment →": "Reservar envío GDP →",
        "EU GDP 2013/C 343/01": "GDP de la UE 2013/C 343/01",
        "PPA economics &": "Economía de PPA y",
        "35°C UFH Curve": "Curva UFH de 35°C",
    },
    "fi": {
        "Take home an itemised fee breakdown and 0% APR schedule with zero pressure.": "Ota kotiin eritelty maksuerittely ja 0 % todellisen vuosikoron aikataulu ilman painetta.",
        "Balance at 0% APR": "Saldo 0 % todellisella vuosikorolla",
        "EU GDP & CAPA Thermal Governance": "EU GDP ja CAPA lämpöhallinta",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "LEED Platinum": "LEED Platinum",
    },
    "fr": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Conformité GDP — Vektor Cold-Chain Logistics (exemple)",
        "EU GDP & CAPA Thermal Governance": "Gouvernance thermique EU GDP et CAPA",
        "Book GDP Shipment →": "Réserver l'expédition GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "fr-ca": {
        "GDP Compliance": "Conformité GDP",
        "Vektor Cold-Chain Logistics (Sample) unites active marine reefer containers, dual-probe IoT loggers, and GDP-certified portside cross-docks from origin lab to hospital depot.": "Vektor Cold-Chain Logistics (exemple) réunit des conteneurs frigorifiques maritimes actifs, des enregistreurs IoT à double sonde et des plateformes de transbordement portuaires certifiées GDP du laboratoire d'origine au dépôt hospitalier.",
        "Real-time probe readings, door-open tamper alarms, and automated GDP batch release PDFs.": "Lectures de sonde en temps réel, alarmes d'altération d'ouverture de porte et PDF de libération de lots GDP automatisés.",
        "GDP-validated maritime & intermodal corridors": "Corridors maritimes et intermodaux validés GDP",
        "Review GDP Protocol →": "Examiner le protocole GDP →",
        "EU GDP 2013/C 343/01 · 21 CFR PART 11 TELEMETRY": "EU GDP 2013/C 343/01 · TÉLÉMÉTRIE 21 CFR PART 11",
        "Illustrative maritime reefer, GDP pharmaceutical cold-chain, and intermodal telemetry template. Lane specs and thermal windows are sample copy.": "Modèle illustratif de conteneur frigorifique maritime, de chaîne du froid pharmaceutique GDP et de télémétrie intermodale. Les spécifications de voies et les fenêtres thermiques sont des exemples de textes.",
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Conformité GDP — Vektor Cold-Chain Logistics (exemple)",
        "EU GDP & CAPA Thermal Governance": "Gouvernance thermique EU GDP et CAPA",
        "Book GDP Shipment →": "Réserver l'expédition GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "he": {
        "0% APR": "0% ריבית שנתית",
        "Take home an itemised fee breakdown and 0% APR schedule with zero pressure.": "קח הביתה פירוט עמלות מפורט ולוח תשלומים ב-0% ריבית שנתית ללא לחץ.",
        "Repayment Term (0% APR)": "תקופת החזר (0% ריבית שנתית)",
        "6 Months (0% APR)": "6 חודשים (0% ריבית שנתית)",
        "12 Months (0% APR)": "12 חודשים (0% ריבית שנתית)",
        "18 Months (0% APR)": "18 חודשים (0% ריבית שנתית)",
        "24 Months (0% APR)": "24 חודשים (0% ריבית שנתית)",
        "Balance at 0% APR": "יתרה ב-0% ריבית שנתית",
        "EU GDP & CAPA Thermal Governance": "ממשל תרמי EU GDP ו-CAPA",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "hi": {
        "0% APR": "0% वार्षिक ब्याज दर (APR)",
        "6 Months (0% APR)": "6 महीने (0% एपीआर)",
        "12 Months (0% APR)": "12 महीने (0% एपीआर)",
        "18 Months (0% APR)": "18 महीने (0% एपीआर)",
        "24 Months (0% APR)": "24 महीने (0% एपीआर)",
        "GDP Compliance": "GDP अनुपालन",
        "Vektor Cold-Chain Logistics (Sample) unites active marine reefer containers, dual-probe IoT loggers, and GDP-certified portside cross-docks from origin lab to hospital depot.": "वेक्टर कोल्ड-चेन लॉजिस्टिक्स (नमूना) सक्रिय समुद्री रीफर कंटेनर, दोहरी जांच IoT लॉगर्स और मूल प्रयोगशाला से अस्पताल डिपो तक GDP-प्रमाणित पोर्टसाइड क्रॉस-डॉक्स को एकजुट करता है।",
        "Real-time probe readings, door-open tamper alarms, and automated GDP batch release PDFs.": "वास्तविक समय जांच रीडिंग, दरवाजा-खुला छेड़छाड़ अलार्म, और स्वचालित GDP बैच रिलीज पीडीएफ।",
        "GDP-validated maritime & intermodal corridors": "GDP-मान्य समुद्री और इंटरमॉडल गलियारे",
        "Review GDP Protocol →": "GDP प्रोटोकॉल की समीक्षा करें →",
        "EU GDP 2013/C 343/01 · 21 CFR PART 11 TELEMETRY": "EU GDP 2013/C 343/01 · 21 CFR भाग 11 टेलीमेट्री",
        "Illustrative maritime reefer, GDP pharmaceutical cold-chain, and intermodal telemetry template. Lane specs and thermal windows are sample copy.": "उदाहरणात्मक समुद्री रीफर, GDP फार्मास्युटिकल कोल्ड-चेन, और इंटरमॉडल टेलीमेट्री टेम्पलेट। लेन स्पेक्स और थर्मल विंडो नमूना प्रति हैं।",
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "GDP अनुपालन — वेक्टर कोल्ड-चेन लॉजिस्टिक्स (नमूना)",
        "EU GDP & CAPA Thermal Governance": "EU GDP और CAPA थर्मल गवर्नेंस",
        "Book GDP Shipment →": "GDP शिपमेंट बुक करें →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "id": {
        "6 Months (0% APR)": "6 Bulan (0% APR)",
        "12 Months (0% APR)": "12 Bulan (0% APR)",
        "18 Months (0% APR)": "18 Bulan (0% APR)",
        "24 Months (0% APR)": "24 Bulan (0% APR)",
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Kepatuhan GDP — Vektor Cold-Chain Logistics (Contoh)",
        "EU GDP & CAPA Thermal Governance": "EU GDP & Tata Kelola Termal CAPA",
        "Book GDP Shipment →": "Pesan Pengiriman GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "LEED Platinum": "LEED Platinum",
    },
    "it": {
        "Book GDP Shipment →": "Prenota Spedizione GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "PPA economics &": "Economia PPA e",
    },
    "ja": {
        "Book GDP Shipment →": "GDP配送を予約 →",
    },
    "ko": {
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "nl": {
        "0% APR": "0% JKP",
        "6 Months (0% APR)": "6 maanden (0% JKP)",
        "12 Months (0% APR)": "12 maanden (0% JKP)",
        "18 Months (0% APR)": "18 maanden (0% JKP)",
        "24 Months (0% APR)": "24 maanden (0% JKP)",
        "EU GDP & CAPA Thermal Governance": "EU-GDP en CAPA Thermisch bestuur",
        "Book GDP Shipment →": "GDP-zending boeken →",
        "EU GDP 2013/C 343/01": "EU-GDP 2013/C 343/01",
    },
    "no": {
        "GDP Compliance": "GDP-samsvar",
        "EU GDP & CAPA Thermal Governance": "EU GDP & CAPA Termisk styring",
        "Book GDP Shipment →": "Bestill GDP-forsendelse →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "LEED Platinum": "LEED Platinum",
    },
    "pl": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Zgodność z GDP — Vektor Cold-Chain Logistics (przykład)",
        "EU GDP & CAPA Thermal Governance": "Zarządzanie termiczne w zakresie EU GDP i CAPA",
        "Book GDP Shipment →": "Zarezerwuj przesyłkę GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "pt": {
        "0% APR": "0% TAEG",
        "18 Months (0% APR)": "18 meses (0% TAEG)",
        "GDP Compliance": "Conformidade GDP",
        "Vektor Cold-Chain Logistics (Sample) unites active marine reefer containers, dual-probe IoT loggers, and GDP-certified portside cross-docks from origin lab to hospital depot.": "Vektor Cold-Chain Logistics (Exemplo) une contentores frigoríficos marítimos ativos, registadores IoT de sonda dupla e plataformas portuárias certificadas em GDP desde o laboratório de origem até ao depósito hospitalar.",
        "Real-time probe readings, door-open tamper alarms, and automated GDP batch release PDFs.": "Leituras de sondas em tempo real, alarmes de adulteração de porta aberta e PDFs automatizados de libertação de lote GDP.",
        "GDP-validated maritime & intermodal corridors": "Corredores marítimos e intermodais validados por GDP",
        "Review GDP Protocol →": "Rever Protocolo GDP →",
        "Illustrative maritime reefer, GDP pharmaceutical cold-chain, and intermodal telemetry template. Lane specs and thermal windows are sample copy.": "Modelo ilustrativo de refrigeração marítima, cadeia de frio farmacêutica GDP e telemetria intermodal. As especificações de corredor e janelas térmicas são cópias de amostra.",
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Conformidade com o GDP — Vektor Cold-Chain Logistics (Amostra)",
        "EU GDP & CAPA Thermal Governance": "EU GDP e governação térmica CAPA",
        "Book GDP Shipment →": "Reservar Remessa GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "pt-br": {
        "18 Months (0% APR)": "18 meses (0% APR)",
        "EU GDP 2013/C 343/01 · 21 CFR PART 11 TELEMETRY": "EU GDP 2013/C 343/01 · 21 CFR PARTE 11 TELEMETRIA",
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Conformidade com o GDP — Vektor Cold-Chain Logistics (Amostra)",
        "EU GDP & CAPA Thermal Governance": "EU GDP e governança térmica CAPA",
        "Book GDP Shipment →": "Reservar Remessa GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "ro": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Conformitate GDP — Vektor Cold-Chain Logistics (Eșantion)",
        "EU GDP & CAPA Thermal Governance": "EU GDP și guvernanța termică CAPA",
        "Book GDP Shipment →": "Rezervați livrarea GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "ru": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Соответствие GDP — Vektor Cold-Chain Logistics (образец)",
        "EU GDP & CAPA Thermal Governance": "EU GDP и CAPA: тепловое управление",
        "Book GDP Shipment →": "Забронировать отгрузку GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "LEED Platinum": "LEED Platinum",
    },
    "sk": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "Súlad s GDP — Vektor Cold-Chain Logistics (vzorka)",
        "Book GDP Shipment →": "Zarezervujte si zásielku GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "sv": {
        "GDP Compliance — Vektor Cold-Chain Logistics (Sample)": "GDP-efterlevnad — Vektor Cold-Chain Logistics (exempel)",
        "EU GDP & CAPA Thermal Governance": "EU GDP & CAPA Termisk styrning",
        "Book GDP Shipment →": "Boka GDP-försändelse →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "Close SLA": "Bokslut-SLA",
    },
    "th": {
        "0% APR": "APR 0%",
        "6 Months (0% APR)": "6 เดือน (APR 0%)",
        "12 Months (0% APR)": "12 เดือน (APR 0%)",
        "18 Months (0% APR)": "18 เดือน (APR 0%)",
        "24 Months (0% APR)": "24 เดือน (APR 0%)",
        "99.6% SLA": "SLA 99.6%",
    },
    "tr": {
        "0% APR": "%0 APR",
        "Repayment Term (0% APR)": "Geri Ödeme Süresi (%0 APR)",
        "6 Months (0% APR)": "6 Ay (%0 APR)",
        "12 Months (0% APR)": "12 Ay (%0 APR)",
        "18 Months (0% APR)": "18 Ay (%0 APR)",
        "24 Months (0% APR)": "24 Ay (%0 APR)",
        "Balance at 0% APR": "%0 APR ile bakiye",
        "EU GDP & CAPA Thermal Governance": "AB GDP ve CAPA Termal Yönetişim",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
    },
    "uk": {
        "EU GDP 2013/C 343/01 · 21 CFR PART 11 TELEMETRY": "EU GDP 2013/C 343/01 · ТЕЛЕМЕТРІЯ 21 CFR PART 11",
        "EU GDP & CAPA Thermal Governance": "EU GDP і CAPA: теплове управління",
        "Book GDP Shipment →": "Забронювати відвантаження GDP →",
        "EU GDP 2013/C 343/01": "EU GDP 2013/C 343/01",
        "LEED Platinum": "LEED Platinum",
    },
    "vi": {
        "Gas Safe G3:": "Chứng nhận Gas Safe G3:",
        "Cuts & Shaves — Scissor Cuts, Hot-Towel Shaves & Beard Conditioning — Barrow & Blade Barbers (Sample)": "Cắt & Cạo — Cắt bằng kéo, Cạo bằng khăn nóng & Dưỡng râu — Thợ cắt tóc Barrow & Blade (Mẫu)",
    },
    "zh-cn": {
        "GDP Compliance": "GDP 合规",
        "Book GDP Shipment →": "预订 GDP 运输 →",
        "35°C UFH Curve": "35°C 地暖（UFH）曲线",
    },
    "zh-tw": {
        "35°C UFH Curve": "35°C 地暖（UFH）曲線",
    },
}
for _i10_lang, _i10_map in _ITER10_UI_TERM_OVERRIDES.items():
    UI_TERM_OVERRIDES.setdefault(_i10_lang, {}).update(_i10_map)

_ITER11_UI_TERM_OVERRIDES: Dict[str, Dict[str, str]] = {
    'ar': {
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'مقدّر السيولة النقدية ومعدل الحرق المباشر (توضيحي)',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + كامبو WRS',
        # [3892]
        'ICU, theatre & exotic': 'العناية المركزة وغرفة العمليات والحالات الغريبة',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'مستشفى طوارئ بيطري يعمل على مدار الساعة طوال أيام الأسبوع، ووحدة عناية مركزة، وغرفة عمليات الأنسجة الرخوة، وخدمة الأنواع الغريبة.',
        # [4349]
        'Product MVP (8 Weeks)': 'منتج أولي (MVP) (8 أسابيع)',
        # [4730]
        'Tier III · Rotisserie Concours': 'المستوى الثالث · ترميم الشاسيه الكامل (Rotisserie Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'المستوى الثالث — ترميم الشاسيه الكامل (14-20 شهرًا)',
        # [4757]
        'Tier III — Rotisserie Concours': 'المستوى الثالث — ترميم الشاسيه الكامل (Concours)',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'تجديد هيكل الجسم من خشب الدردار، وواقيات الطين المصنوعة يدويًا، وترقية نظام تبريد الرالي الساحلي.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'تسمح درجات السلم الكابولية المصنوعة من خشب الدردار الفاتح والبلوط المعلقة على قضبان فولاذية مقاومة للصدأ مصقولة بمرور ضوء النهار عموديًا عبر آبار السلالم مزدوجة الارتفاع.',
        # [5888]
        '300 mm EPS': '300 ملم EPS',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'درجات معلقة من خشب الدردار الفاتح مع قضبان فولاذية مصقولة',
        # [5996]
        '90-day PAT/RCD': 'فحص PAT/RCD كل 90 يومًا',
        # [6527]
        'Financing LTV (%)': 'نسبة القرض إلى القيمة للتمويل (LTV) (%)',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'إشعار تجريبي مرجعي: تعد عمليات محاكاة السيولة النقدية (Runway) ومعايير الإغلاق المالي وأسعار العقود الدائمة بيانات نموذجية توضيحية.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'سيناريوهات ديناميكية لعدد الموظفين تربط سعة الحصص وتكلفة البضائع السحابية (AWS/Cloud COGS) وحساسية السيولة النقدية (Runway).',
        # [7353]
        'Quarterly runway model refresh': 'تحديث ربع سنوي لنموذج السيولة النقدية (Runway)',
        # [7381]
        'Do you replace our year-end tax CPA?': 'هل تحلون محل محاسب الضرائب القانوني (CPA) لنهاية العام؟',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'سيناريوهات السيولة النقدية (Runway) والنمو — LedgerPulse Advisory (نموذج)',
        # [7533]
        '9% Small Taxpayer / Estonian CIT': '9% دافع الضرائب الصغير / ضريبة دخل الشركات الإستونية (CIT)',
        # [8025]
        'Wood-Fired Mains': 'الأطباق الرئيسية المشوية على الحطب',
        # [9733]
        'Illustrative SCOP &': 'معامل SCOP التوضيحي و',
        # [9737]
        'Indicative SCOP': 'SCOP الإرشادي',
        # [10113]
        'Solar Self-Consumption + TOU': 'الاستهلاك الذاتي للطاقة الشمسية + تعرفة وقت الاستخدام (TOU)',
        # [10211]
        'Submit a commercial': 'تقديم ملف تجاري:',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 تدفئة الغرف',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'فحص الموجات فوق الصوتية FAST وإدارة الألم والتجبير العظمي.',
        # [10630]
        'Critical Care & Theatre': 'الرعاية الحرجة وغرفة العمليات',
        # [10636]
        'Surgical Theatre': 'غرفة العمليات الجراحية',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'غرفة عمليات الطوارئ للأنسجة الرخوة',
    },
    'cs': {
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3637]
        'Request an EPC': 'Vyžádat si studii EPC',
        # [3892]
        'ICU, theatre & exotic': 'JIP, operační sál a exotická zvířata',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'Pohotovostní operační sál měkkých tkání 24/7',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Ilustrativní pohotovostní veterinární nemocnice 24/7, jednotka intenzivní péče, operační sál měkkých tkání a péče o exotické druhy.',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [6047]
        'NICEIC EICR & load bank test': 'NICEIC EICR a test zátěžové banky',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. Liam Novak, BDS MOrth',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referenční ukázkové upozornění: Simulace finanční udržitelnosti (cash runway), srovnávací testy uzávěrek a ceny paušálů jsou ilustrativní vzorová data.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynamické scénáře počtu zaměstnanců propojující kvótovou kapacitu, náklady na cloud AWS a citlivost finanční udržitelnosti (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Čtvrtletní aktualizace modelu finanční udržitelnosti (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Finanční udržitelnost (Cash Runway) a scénáře růstu — LedgerPulse Advisory (ukázka)',
        # [8025]
        'Wood-Fired Mains': 'Hlavní chody na dřevě',
        # [8347]
        'Complimentary EV': 'Bezplatný elektromobil',
        # [10211]
        'Submit a commercial': 'Odeslat komerční',
        # [10295]
        'Hereford Farmhouse PVT': 'Usedlost Hereford PVT',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Vrchní veterinární sestra koordinující pooperační péči na operačním sále, laboratorní práce a seniorské wellness kliniky.',
        # [10630]
        'Critical Care & Theatre': 'Kritická péče a operační sál',
        # [10636]
        'Surgical Theatre': 'Operační sál',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Pohotovostní operační sál měkkých tkání',
    },
    'da': {
        # [483]
        'Oscilloscope testing, CAN-bus fault isolation, DPF diagnostics, and sensor calibration.': 'Oscilloskop-test, CAN-bus fejlisolation, DPF-diagnostik og sensorkalibrering.',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2078]
        'ISQM (UK) 1 · ICAEW Reference Framework': 'ISQM (UK) 1 · ICAEW referenceramme',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'Intensiv, operationsstue og eksotiske dyr',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': '24/7 bløddels- og akutoperationsstue',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Illustrativt 24/7 akut dyrehospital, intensivafdeling, bløddels-operationsstue og service for eksotiske arter.',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4150]
        'Conservatory': 'Konservatorium',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Nedhængte trin i lys ask med børstede stålstænger',
        # [6251]
        'Dr. Hannah Patel, DDS': 'Dr. Hannah Patel, DDS',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. Liam Novak, BDS MOrth',
        # [6257]
        'Maya Chen, RDH': 'Maya Chen, RDH',
        # [6283]
        'Dr. / Ms. Evelyn Vance': 'Dr. / fru Evelyn Vance',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referencedemobemærkning: Kasse-runway-simuleringer, tætte benchmarks og retainerpriser er illustrative eksempeldata.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynamiske bemandingsscenarier, der forbinder kvotekapacitet, AWS/cloud-COGS og følsomhed for kasse-runway.',
        # [7353]
        'Quarterly runway model refresh': 'Kvartalsvis opdatering af kasse-runwaymodel',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Kasse-runway & vækstscenarier — LedgerPulse Advisory (eksempel)',
        # [8025]
        'Wood-Fired Mains': 'Brændefyrede hovedretter',
        # [8831]
        'Final Mile POD': 'Sidste mil POD',
        # [8906]
        'FORS Gold & DVS Vision': 'FORS Gold & DVS Vision',
        # [10211]
        'Submit a commercial': 'Indsend en kommerciel',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Overordnet veterinærsygeplejerske der koordinerer opvågning fra operationsstuen, laboratoriearbejde og seniorklinikker.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST-ultralydsscreening, smertebehandling og ortopædisk skinne.',
        # [10630]
        'Critical Care & Theatre': 'Kritisk pleje & operationsstue',
        # [10636]
        'Surgical Theatre': 'Kirurgisk operationsstue',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Akut operationsstue for blødt væv',
    },
    'de': {
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (Beispiel) integriert erfahrene SaaS-Controller und Fractional CFOs direkt in Ihren Abrechnungs-Stack, um prüfungsreife Monatsabschlüsse, ARR-Kohorten und Liquiditätsreichweiten-Modelle für den Vorstand zu liefern.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Live-Cash-Runway- & Burn-Schätzer (Illustrativ)',
        # [2124]
        'Calculate Runway Scenario': 'Cash-Runway-Szenario berechnen',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4004]
        'Dr. Thomas Reid': 'Dr. Thomas Reid',
        # [4150]
        'Conservatory': 'Konservatorium',
        # [6251]
        'Dr. Hannah Patel, DDS': 'Dr. med. dent. Hannah Patel, DDS',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. med. dent. Liam Novak, BDS MOrth',
        # [6257]
        'Maya Chen, RDH': 'Maya Chen, RDH',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. med. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. med. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referenz-Demo-Hinweis: Cash-Runway-Simulationen, Abschluss-Benchmarks und Retainer-Preise sind veranschaulichende Beispieldaten.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynamische Personalplanungsszenarien, die Quotenkapazität, AWS/Cloud-COGS und Cash-Runway-Sensitivität verknüpfen.',
        # [7353]
        'Quarterly runway model refresh': 'Vierteljährliche Aktualisierung des Cash-Runway-Modells',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Cash-Runway- & Wachstumsszenarien — LedgerPulse Advisory (Beispiel)',
        # [8025]
        'Wood-Fired Mains': 'Holzbefeuerte Hauptgerichte',
        # [10211]
        'Submit a commercial': 'Senden Sie eine kommerzielle',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST-Ultraschallscreening, Schmerztherapie und orthopädische Schienung.',
        # [10630]
        'Critical Care & Theatre': 'Intensivpflege & Operationssaal',
        # [10636]
        'Surgical Theatre': 'Chirurgischer Operationssaal',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Notfall-Weichteil-Operationssaal',
    },
    'el': {
        'The Mercer Quarter Hotel (Sample) — Urban Boutique Design Hotel': 'The Mercer Quarter Hotel (Δείγμα) — Αστικό Μπουτίκ Ντιζάιν Ξενοδοχείο',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'Η LedgerPulse Advisory (Δείγμα) ενσωματώνει έμπειρους ελεγκτές SaaS και fractional CFOs απευθείας στο σύστημα τιμολόγησής σας, παρέχοντας μηνιαία κλεισίματα έτοιμα για έλεγχο, ομάδες ARR και μοντέλα ταμειακής αντοχής (runway) για το διοικητικό συμβούλιο.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Ζωντανός Υπολογιστής Ταμειακής Αντοχής & Καύσης Κεφαλαίου (Επεξηγηματικός)',
        # [2124]
        'Calculate Runway Scenario': 'Υπολογισμός σεναρίου ταμειακής αντοχής',
        # [2805]
        'Preferred stock financings, secondary tender offers, and SAFE-to-priced-round conversions for AI and fintech issuers.': 'Προτιμώμενες χρηματοδοτήσεις μετοχών, δευτερεύουσες προσφορές εξαγοράς και μετατροπές SAFE σε γύρο αποτίμησης για εκδότες ΤΝ και fintech.',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'ΜΕΘ, χειρουργείο & εξωτικά είδη',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Επεξηγηματικό 24/7 νοσοκομείο ζώων έκτακτης ανάγκης, μονάδα εντατικής θεραπείας, χειρουργείο μαλακών μορίων και υπηρεσία εξωτικών ειδών.',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'Ανανέωση πλαισίου αμαξώματος από ξύλο φλαμουριάς, χειροποίητοι λασπωτήρες και αναβάθμιση συστήματος ψύξης παράκτιων ράλι.',
        # [5831]
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'Από προσόψεις εγκάρδιας πεύκης πλούσιας σε ρητίνη έως ανοιχτόχρωμα πρόβολα σκαλοπάτια από ξύλο φλαμουριάς, κάθε επιφάνεια στον δείκτη του στούντιό μας επιλέγεται για ποιότητα εσωτερικού αέρα μηδενικών VOC και αρμονική γήρανση.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Πρόβολα σκαλοπάτια από ανοιχτόχρωμο ξύλο φλαμουριάς και δρύινα, αναρτημένα σε βουρτσισμένες ανοξείδωτες ράβδους, επιτρέπουν στο φως της ημέρας να διαχέεται κατακόρυφα μέσα από κλιμακοστάσια διπλού ύψους.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Αναρτημένα σκαλοπάτια από ανοιχτόχρωμο ξύλο φλαμουριάς με βουρτσισμένες ατσάλινες ράβδους',
        # [7213]
        'Senior Accounting Officer (SAO) tax-control testing for large groups': 'Έλεγχος φορολογικών διαδικασιών Ανώτερου Λογιστή (SAO) για μεγάλους ομίλους',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Σημείωση επίδειξης αναφοράς: Οι προσομοιώσεις ταμειακής αντοχής (cash runway), τα κριτήρια κλεισίματος και οι τιμές συμβολαίων είναι ενδεικτικά δείγματα δεδομένων.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Δυναμικά σενάρια στελέχωσης που συνδέουν τη δυναμικότητα ποσοστώσεων, το κόστος AWS/cloud COGS και την ευαισθησία ταμειακής αντοχής.',
        # [7353]
        'Quarterly runway model refresh': 'Τριμηνιαία ανανέωση μοντέλου ταμειακής αντοχής',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Σενάρια Ταμειακής Αντοχής (Runway) & Ανάπτυξης — LedgerPulse Advisory (Δείγμα)',
        # [8025]
        'Wood-Fired Mains': 'Κύρια πιάτα στα ξύλα',
        # [10113]
        'Solar Self-Consumption + TOU': 'Ηλιακή Αυτοκατανάλωση + TOU',
        # [10211]
        'Submit a commercial': 'Υποβάλετε εμπορικό',
        # [10295]
        'Hereford Farmhouse PVT': 'Αγροικία Χέρεφορντ PVT',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Επικεφαλής Κτηνιατρικής Νοσηλεύτριας που συντονίζει την ανάρρωση από το χειρουργείο, τις εργαστηριακές εξετάσεις και τις κλινικές ευεξίας ηλικιωμένων ζώων.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Υπερηχογραφικός έλεγχος FAST, διαχείριση πόνου και ορθοπεδικός νάρθηκας.',
        # [10630]
        'Critical Care & Theatre': 'Εντατική Φροντίδα & Χειρουργείο',
        # [10636]
        'Surgical Theatre': 'Χειρουργείο',
    },
    'es': {
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Quirófano de emergencia para tejidos blandos',
        # [1071]
        'Signature': 'Emblemáticas',
        # [1072]
        'lounge ceremonies': 'ceremonias de salón',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [1482]
        'Gentle': 'Suave',
        # [1483]
        'Sedation Options': 'Opciones de sedación',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'UCI, quirófano y exóticos',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4004]
        'Dr. Thomas Reid': 'Dr. Thomas Reid',
        # [4730]
        'Tier III · Rotisserie Concours': 'Nivel III · Restauración integral en rotisserie (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Nivel III — Restauración integral en rotisserie (14–20 meses)',
        # [4757]
        'Tier III — Rotisserie Concours': 'Nivel III — Restauración integral en rotisserie (Concours)',
        # [6257]
        'Maya Chen, RDH': 'Maya Chen, RDH',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Aviso de demostración de referencia: las simulaciones de liquidez (runway), los puntos de referencia de cierre y los precios de igualas son datos de muestra ilustrativos.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Escenarios dinámicos de plantilla que vinculan la capacidad de cuotas, los costes AWS/nube (COGS) y la sensibilidad de liquidez (runway).',
        # [7353]
        'Quarterly runway model refresh': 'Actualización trimestral del modelo de liquidez (runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Escenarios de liquidez (runway) y crecimiento — LedgerPulse Advisory (muestra)',
        # [8025]
        'Wood-Fired Mains': 'Platos principales a la leña',
        # [10211]
        'Submit a commercial': 'Enviar una propuesta comercial —',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Calefacción de espacios',
        # [10630]
        'Critical Care & Theatre': 'Cuidados críticos y quirófano',
        # [10636]
        'Surgical Theatre': 'Quirófano quirúrgico',
    },
    'es-mx': {
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Quirófano de emergencia para tejidos blandos',
        # [1071]
        'Signature': 'Emblemáticas',
        # [1072]
        'lounge ceremonies': 'ceremonias de lounge',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (Muestra) integra controladores SaaS sénior y CFOs fraccionales directamente en su pila de facturación para ofrecer cierres mensuales listos para auditoría, cohortes ARR y modelos de liquidez (runway) para el consejo.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Estimador en vivo de liquidez (runway) y consumo de caja (Ilustrativo)',
        # [2124]
        'Calculate Runway Scenario': 'Calcular escenario de liquidez (runway)',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'UCI, quirófano y exóticos',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4004]
        'Dr. Thomas Reid': 'Dr. Thomas Reid',
        # [4730]
        'Tier III · Rotisserie Concours': 'Nivel III · Restauración integral en rotisserie (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Nivel III — Restauración integral en rotisserie (14–20 meses)',
        # [4757]
        'Tier III — Rotisserie Concours': 'Nivel III — Restauración integral en rotisserie (Concours)',
        # [6257]
        'Maya Chen, RDH': 'Maya Chen, RDH',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Aviso de demostración de referencia: las simulaciones de liquidez (runway), los puntos de referencia de cierre y las tarifas de retención son datos de muestra ilustrativos.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Escenarios dinámicos de plantilla que vinculan la capacidad de cuotas, los costos de AWS/nube (COGS) y la sensibilidad de liquidez (runway).',
        # [7353]
        'Quarterly runway model refresh': 'Actualización trimestral del modelo de liquidez (runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Escenarios de liquidez (runway) y crecimiento — LedgerPulse Advisory (muestra)',
        # [8025]
        'Wood-Fired Mains': 'Platos fuertes a la leña',
        # [10211]
        'Submit a commercial': 'Enviar una propuesta comercial —',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Calefacción de espacios',
        # [10630]
        'Critical Care & Theatre': 'Cuidados críticos y quirófano',
        # [10636]
        'Surgical Theatre': 'Quirófano quirúrgico',
    },
    'fi': {
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Pehmytkudosten päivystysleikkaussali',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'Teho-osasto, leikkaussali ja eksoottiset eläimet',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': '24/7 pehmytkudos- ja hätäleikkaussali',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Havainnollinen 24/7 ensiapueläinsairaala, tehohoitoyksikkö, pehmytkudosleikkaussali ja eksoottisten lajien palvelu.',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'Saarnirunkoisen korikehikon uusiminen, käsin muotoillut lokasuojat ja rannikkorallin jäähdytysjärjestelmän päivitys.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Harjattuihin ruostumattomiin tankoihin ripustetut vaaleat saarni- ja tammiaskelmat päästävät päivänvalon kulkemaan pystysuunnassa kaksinkertaisen korkeuden portaikoissa.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Ripustetut vaaleat saarniaskelmat harjatuilla terästangoilla',
        # [6527]
        'Financing LTV (%)': 'Rahoituksen LTV (%)',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Viitedemo-huomautus: Kassavirtariittävyyden (cash runway) simulaatiot, tilinpäätösvertailuarvot ja jatkuvien palvelujen hinnoittelu ovat havainnollistavia esimerkkitietoja.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynaamiset henkilöstömääräskenaariot, jotka yhdistävät kiintiökapasiteetin, AWS/pilvi-COGS:n ja kassavirtariittävyyden herkkyyden.',
        # [7353]
        'Quarterly runway model refresh': 'Neljännesvuosittainen kassavirtariittävyysmallin päivitys',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Kassavirtariittävyys- ja kasvuskenaariot — LedgerPulse Advisory (näyte)',
        # [8025]
        'Wood-Fired Mains': 'Puulämmitteiset pääruoat',
        # [8601]
        'Instructing Officer *': 'Toimeksiantaja *',
        # [8906]
        'FORS Gold & DVS Vision': 'FORS Gold & DVS Vision',
        # [10211]
        'Submit a commercial': 'Lähetä kaupallinen',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Johtava eläintenhoitaja, joka koordinoi leikkaussalista toipumista, laboratoriotöitä ja seniorilemmikkien hyvinvointiklinikoita.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST-ultraääniseulonta, kivunhallinta ja ortopedinen lastoitus.',
        # [10630]
        'Critical Care & Theatre': 'Tehohoito ja leikkaussali',
        # [10636]
        'Surgical Theatre': 'Kirurginen leikkaussali',
    },
    'fr': {
        # [483]
        'Oscilloscope testing, CAN-bus fault isolation, DPF diagnostics, and sensor calibration.': "Tests à l'oscilloscope, isolation des pannes du bus CAN, diagnostics FAP et étalonnage des capteurs.",
        # [1071]
        'Signature': 'Emblématiques',
        # [1072]
        'lounge ceremonies': 'cérémonies de salon',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'USI, bloc opératoire et exotiques',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': "Illustration d'un hôpital vétérinaire d'urgence 24h/24 et 7j/7, d'une unité de soins intensifs, d'un bloc opératoire des tissus mous et d'un service pour espèces exotiques.",
        # [4730]
        'Tier III · Rotisserie Concours': 'Niveau III · Restauration complète sur tournebroche (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Niveau III — Restauration complète sur tournebroche (14–20 mois)',
        # [4757]
        'Tier III — Rotisserie Concours': 'Niveau III — Restauration complète sur tournebroche (Concours)',
        # [6930]
        'FOH Control': 'Régie FOH',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': "Avis de démonstration de référence : les simulations d'autonomie financière (cash runway), les références de clôture et les tarifs d'honoraires sont des données d'exemple illustratives.",
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': "Scénarios d'effectifs dynamiques reliant la capacité de quotas, les coûts AWS/cloud (COGS) et la sensibilité de trésorerie (runway).",
        # [7353]
        'Quarterly runway model refresh': 'Actualisation trimestrielle du modèle de trésorerie (runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Scénarios de trésorerie (runway) et de croissance — LedgerPulse Advisory (exemple)',
        # [8025]
        'Wood-Fired Mains': 'Plats principaux au feu de bois',
        # [9396]
        'Last CLA': 'Dernier CLA',
        # [9397]
        'Leica M6 TTL': 'Leica M6 TTL',
        # [9737]
        'Indicative SCOP': 'SCOP indicatif',
        # [10211]
        'Submit a commercial': 'Soumettre un dossier commercial :',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Échographie de triage FAST, gestion de la douleur et attelle orthopédique.',
        # [10630]
        'Critical Care & Theatre': 'Soins intensifs et bloc opératoire',
        # [10636]
        'Surgical Theatre': 'Bloc opératoire chirurgical',
        # [10638]
        'Emergency Soft-Tissue Theatre': "Bloc opératoire d'urgence des tissus mous",
    },
    'fr-ca': {
        # [483]
        'Oscilloscope testing, CAN-bus fault isolation, DPF diagnostics, and sensor calibration.': "Tests à l'oscilloscope, isolation des pannes de bus CAN, diagnostics de FAP et étalonnage des capteurs.",
        # [1482]
        'Gentle': 'Douces',
        # [1483]
        'Sedation Options': 'Options de sédation',
        # [1527]
        'Open Interactive EMI Calculator': 'Ouvrir le calculateur EMI interactif',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': "LedgerPulse Advisory (Exemple) intègre des contrôleurs SaaS chevronnés et des directeurs financiers à temps partagé directement dans votre pile de facturation pour fournir des clôtures mensuelles prêtes pour l'audit, des cohortes ARR et des modèles d'autonomie financière pour le conseil d'administration.",
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': "Estimateur en direct d'autonomie financière et de consommation de trésorerie (à titre d'illustration)",
        # [2124]
        'Calculate Runway Scenario': "Calculer le scénario d'autonomie financière",
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'USI, bloc opératoire et exotiques',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': "Illustration d'un hôpital vétérinaire d'urgence 24 heures sur 24, 7 jours sur 7, d'une unité de soins intensifs, d'un bloc opératoire des tissus mous et d'un service pour espèces exotiques.",
        # [4730]
        'Tier III · Rotisserie Concours': 'Niveau III · Restauration complète sur rôtissoire (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Niveau III — Restauration complète sur rôtissoire (14–20 mois)',
        # [4757]
        'Tier III — Rotisserie Concours': 'Niveau III — Restauration complète sur rôtissoire (Concours)',
        # [6930]
        'FOH Control': 'Régie FOH',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': "Avis de démonstration de référence : les simulations d'autonomie financière, les références de clôture et les tarifs de rétention sont des données d'exemple illustratives.",
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': "Scénarios d'effectifs dynamiques reliant la capacité de quotas, les coûts AWS/infonuagiques (COGS) et la sensibilité de l'autonomie financière.",
        # [7353]
        'Quarterly runway model refresh': "Mise à jour trimestrielle du modèle d'autonomie financière",
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': "Scénarios d'autonomie financière et de croissance — LedgerPulse Advisory (exemple)",
        # [8025]
        'Wood-Fired Mains': 'Plats principaux au feu de bois',
        # [9396]
        'Last CLA': 'Dernier CLA',
        # [9397]
        'Leica M6 TTL': 'Leica M6 TTL',
        # [9737]
        'Indicative SCOP': 'SCOP indicatif',
        # [10211]
        'Submit a commercial': 'Soumettre un dossier commercial :',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Échographie de triage FAST, gestion de la douleur et attelle orthopédique.',
        # [10630]
        'Critical Care & Theatre': 'Soins intensifs et bloc opératoire',
        # [10636]
        'Surgical Theatre': 'Bloc opératoire chirurgical',
        # [10638]
        'Emergency Soft-Tissue Theatre': "Bloc opératoire d'urgence des tissus mous",
    },
    'he': {
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (דוגמה) משלב בקרי SaaS בכירים וסמנכ"לי כספים חלקיים ישירות במערך החיובים שלך כדי לספק סגירות חודשיות מוכנות לביקורת, קוהורטות ARR ומודלים של אורך נשימה פיננסי לדירקטוריון.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'מחשבון אורך נשימה פיננסי וקצב שריפת מזומנים חי (להמחשה)',
        # [2124]
        'Calculate Runway Scenario': 'חשב תרחיש אורך נשימה פיננסי',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'טיפול נמרץ, חדר ניתוח ואקזוטי',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'חדר ניתוח רקמות רכות וחירום 24/7',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'חידוש שלדת המרכב מעץ מילה, כנפיים בעבודת יד ושדרוג מערכת הקירור לראלי חופי.',
        # [5831]
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'החל מחזיתות ארזית עשירות בשרף ועד מדרגות עץ מילה בהירות התלויות בזיז, כל משטח במאגר הסטודיו שלנו נבחר לאיכות אוויר פנימית נטולת VOC ובלייה טבעית נאה.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'מדרגות עץ מילה בהיר ואלון תלויות בזיז על מוטות נירוסטה מוברשת מאפשרות לאור היום לחדור אנכית דרך חדרי מדרגות כפולי-גובה.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'מדרגות תלויות מעץ מילה בהיר עם מוטות פלדה מוברשת',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'הודעת הדגמה להמחשה: הדמיות אורך נשימה פיננסי (cash runway), אמות מידה לסגירת ספרים ותמחור ריטיינר הם נתוני דוגמה להמחשה.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'תרחישים דינמיים של מצבת עובדים המקשרים בין קיבולת מכסות, עלויות AWS/ענן (COGS) ורגישות אורך הנשימה הפיננסי.',
        # [7353]
        'Quarterly runway model refresh': 'רענון רבעוני של מודל אורך הנשימה הפיננסי',
        # [7381]
        'Do you replace our year-end tax CPA?': 'האם אתם מחליפים את רואה החשבון (CPA) שלנו לדוחות המס השנתיים?',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'תרחישי אורך נשימה פיננסי וצמיחה — LedgerPulse Advisory (דוגמה)',
        # [8025]
        'Wood-Fired Mains': 'מנות עיקריות בתנור עצים',
        # [8831]
        'Final Mile POD': 'הוכחת מסירה (POD) למייל האחרון',
        # [10211]
        'Submit a commercial': 'שלח מסמך מסחרי:',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'אחות וטרינרית ראשית המרכזת התאוששות מחדר ניתוח, עבודת מעבדה ומרפאות בריאות לגיל המבוגר.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'סריקת אולטרסאונד FAST, טיפול בכאב וקיבוע אורטופדי.',
        # [10630]
        'Critical Care & Theatre': 'טיפול נמרץ וחדר ניתוח',
        # [10636]
        'Surgical Theatre': 'חדר ניתוח כירורגי',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'חדר ניתוח חירום לרקמות רכות',
    },
    'hi': {
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (नमूना) ऑडिट-तैयार मासिक क्लोज़, ARR कोहोर्ट्स और बोर्ड कैश रनवे मॉडल प्रदान करने के लिए वरिष्ठ SaaS नियंत्रकों और फ्रैक्शनल CFOs को सीधे आपके बिलिंग स्टैक में एम्बेड करता है।',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'लाइव कैश रनवे और बर्न एस्टीमेटर (वर्णनात्मक)',
        # [2124]
        'Calculate Runway Scenario': 'कैश रनवे परिदृश्य की गणना करें',
        # [3892]
        'ICU, theatre & exotic': 'आईसीयू, ऑपरेशन थिएटर और विदेशी प्रजातियाँ',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': '24/7 सॉफ्ट-टिश्यू और इमरजेंसी ऑपरेशन थिएटर',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'वर्णनात्मक 24/7 आपातकालीन पशु अस्पताल, गहन चिकित्सा इकाई, सॉफ्ट-टिश्यू ऑपरेशन थिएटर और विदेशी प्रजाति सेवा।',
        # [4150]
        'Conservatory': 'संगीत विद्यालय (कंज़र्वेटरी)',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'ऐश की लकड़ी से बॉडी फ्रेमिंग नवीनीकरण, हाथ से बने मडगार्ड और तटीय रैली कूलिंग सिस्टम अपग्रेड।',
        # [5831]
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'राल-समृद्ध हार्टवुड लार्च अग्रभाग से लेकर हल्के कैंटिलीवर्ड ऐश की लकड़ी के पायदानों तक, हमारे स्टूडियो इंडेक्स में प्रत्येक सतह को शून्य-VOC इनडोर वायु गुणवत्ता और सुंदर मौसम प्रतिरोध के लिए चुना गया है।',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'ब्रश्ड स्टेनलेस छड़ों पर लटके हल्के ऐश की लकड़ी और ओक के कैंटिलीवर्ड पायदान दोहरी ऊँचाई वाली सीढ़ियों से दिन के प्रकाश को लंबवत गुज़रने देते हैं।',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'ब्रश्ड स्टील छड़ों के साथ निलंबित हल्के ऐश की लकड़ी के पायदान',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'संदर्भ डेमो नोटिस: कैश रनवे सिमुलेशन, क्लोज़ बेंचमार्क और रिटेनर मूल्य निर्धारण उदाहरणात्मक नमूना डेटा हैं।',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'कोटा क्षमता, AWS/क्लाउड COGS और कैश रनवे संवेदनशीलता को जोड़ने वाले गतिशील हेडकाउंट परिदृश्य।',
        # [7353]
        'Quarterly runway model refresh': 'त्रैमासिक कैश रनवे मॉडल रिफ्रेश',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'कैश रनवे और विकास परिदृश्य — लेजरपल्स एडवाइजरी (नमूना)',
        # [8025]
        'Wood-Fired Mains': 'लकड़ी की आंच पर पके मुख्य व्यंजन',
        # [10211]
        'Submit a commercial': 'वाणिज्यिक प्रस्तुत करें:',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 कक्ष तापन (Space Heat)',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'मुख्य पशु चिकित्सा नर्स जो ऑपरेशन थिएटर रिकवरी, लैब कार्य और वरिष्ठ कल्याण क्लीनिकों का समन्वय करती हैं।',
        # [10477]
        'hydrotherapy': 'हाइड्रोथेरेपी',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST अल्ट्रासाउंड स्क्रीनिंग, दर्द प्रबंधन और ऑर्थोपेडिक स्प्लिंटिंग।',
        # [10630]
        'Critical Care & Theatre': 'क्रिटिकल केयर और ऑपरेशन थिएटर',
        # [10636]
        'Surgical Theatre': 'सर्जिकल ऑपरेशन थिएटर',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'आपातकालीन सॉफ्ट-टिश्यू ऑपरेशन थिएटर',
    },
    'hu': {
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'A LedgerPulse Advisory (Minta) szenior SaaS-kontrollereket és részmunkaidős CFO-kat ágyaz be közvetlenül a számlázási rendszerébe, hogy auditkész havi zárásokat, ARR-kohorszokat és igazgatósági likviditási (cash runway) modelleket szállítson.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Élő likviditási tartalék (cash runway) és pénzégetési becslő (Szemléltető)',
        # [2124]
        'Calculate Runway Scenario': 'Likviditási (cash runway) forgatókönyv kiszámítása',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4150]
        'Conservatory': 'Konzervatórium',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'Kőrisfaváz-megújítás, kézzel formált sárvédők és a parti rali hűtőrendszerének frissítése.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Függesztett világos kőris lépcsőfokok szálcsiszolt acélrudakkal',
        # [6047]
        'NICEIC EICR & load bank test': 'NICEIC EICR és terhelésbank-teszt',
        # [6227]
        'Included Benefit': 'Tartalmazott előny',
        # [6251]
        'Dr. Hannah Patel, DDS': 'Dr. Hannah Patel, DDS',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referencia-demó megjegyzés: A likviditási tartalék (cash runway) szimulációk, zárási benchmarkok és átalánydíjak szemléltető mintaadatok.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dinamikus létszám-forgatókönyvek, amelyek összekapcsolják a kvótakapacitást, az AWS/felhő COGS-t és a likviditási tartalék (cash runway) érzékenységét.',
        # [7353]
        'Quarterly runway model refresh': 'Negyedéves likviditási tartalék (cash runway) modell frissítése',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Likviditási tartalék (Cash Runway) és növekedési forgatókönyvek — LedgerPulse Advisory (minta)',
        # [7529]
        'Headline CIT Rate': 'Alapértelmezett társasági adókulcs (CIT)',
        # [8025]
        'Wood-Fired Mains': 'Fatüzelésű főételek',
        # [8831]
        'Final Mile POD': 'Utolsó mérföld POD',
        # [8906]
        'FORS Gold & DVS Vision': 'FORS Gold és DVS Vision',
        # [10211]
        'Submit a commercial': 'Küldjön be kereskedelmi',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Vezető állatorvosi asszisztens, aki koordinálja a műtő utáni lábadozást, a labormunkát és az idősállat-klinikákat.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST ultrahangos szűrés, fájdalomcsillapítás és ortopédiai sínezés.',
        # [10636]
        'Surgical Theatre': 'Sebészeti műtő',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Sürgősségi lágyszöveti műtő',
    },
    'id': {
        # [483]
        'Oscilloscope testing, CAN-bus fault isolation, DPF diagnostics, and sensor calibration.': 'Pengujian osiloskop, isolasi kesalahan CAN-bus, diagnostik DPF, dan kalibrasi sensor.',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (Contoh) menyematkan controller SaaS senior dan CFO fraksional langsung ke dalam sistem penagihan Anda untuk menghasilkan penutupan bulanan siap audit, kohort ARR, dan model ketahanan kas (cash runway) dewan.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Estimator Ketahanan Kas (Cash Runway) & Burn Rate Langsung (Ilustratif)',
        # [2124]
        'Calculate Runway Scenario': 'Hitung Skenario Ketahanan Kas (Cash Runway)',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'ICU, ruang operasi & eksotik',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'Ruang Operasi Jaringan Lunak & Darurat 24/7',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Ilustrasi rumah sakit hewan darurat 24/7, unit perawatan intensif, ruang operasi jaringan lunak, dan layanan spesies eksotik.',
        # [3969]
        'DELF / Goethe': 'DELF / Goethe',
        # [3991]
        'Dr. Hannah Whitaker': 'Dr. Hannah Whitaker',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4004]
        'Dr. Thomas Reid': 'Dr. Thomas Reid',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'Pembaruan rangka bodi kayu ash, spatbor buatan tangan, dan peningkatan sistem pendingin reli pantai.',
        # [5831]
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'Mulai dari fasad kayu larch teras kaya resin hingga anak tangga kayu ash kantilever pucat, setiap permukaan dalam indeks studio kami dipilih untuk kualitas udara dalam ruangan nol-VOC dan pelapukan yang anggun.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Anak tangga kantilever dari kayu ash pucat dan kayu ek yang digantung pada batang baja tahan karat tersikat memungkinkan cahaya siang hari mengalir secara vertikal melalui tangga berketinggian ganda.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Anak tangga kayu ash pucat gantung dengan batang baja tersikat',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. Liam Novak, BDS MOrth',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Pemberitahuan Demo Referensi: Simulasi ketahanan kas (cash runway), tolok ukur penutupan, dan harga retainer adalah contoh data ilustratif.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Skenario jumlah karyawan dinamis yang menghubungkan kapasitas kuota, COGS AWS/cloud, dan sensitivitas ketahanan kas (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Pembaruan model ketahanan kas (cash runway) triwulanan',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Skenario Ketahanan Kas (Cash Runway) & Pertumbuhan — LedgerPulse Advisory (Contoh)',
        # [8025]
        'Wood-Fired Mains': 'Hidangan Utama Panggang Kayu',
        # [9396]
        'Last CLA': 'CLA Terakhir',
        # [9737]
        'Indicative SCOP': 'SCOP Indikatif',
        # [10211]
        'Submit a commercial': 'Kirimkan dokumen komersial:',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Kepala Perawat Hewan yang mengoordinasikan pemulihan pasca-operasi, pekerjaan laboratorium, dan klinik kesehatan senior.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Skrining USG FAST, manajemen nyeri, dan pembidaian ortopedi.',
        # [10630]
        'Critical Care & Theatre': 'Perawatan Kritis & Ruang Operasi',
        # [10636]
        'Surgical Theatre': 'Ruang Operasi Bedah',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Ruang Operasi Jaringan Lunak Darurat',
    },
    'it': {
        # [1071]
        'Signature': 'Esclusive',
        # [1072]
        'lounge ceremonies': 'cerimonie della lounge',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': "LedgerPulse Advisory (Esempio) integra controller SaaS senior e CFO frazionali direttamente nel tuo stack di fatturazione per fornire chiusure mensili pronte per l'audit, coorti ARR e modelli di autonomia finanziaria (cash runway) per il consiglio.",
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Stimatore in tempo reale di autonomia finanziaria (cash runway) e burn rate (Illustrativo)',
        # [2124]
        'Calculate Runway Scenario': 'Calcola scenario di autonomia finanziaria',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'Terapia intensiva, sala operatoria ed esotici',
        # [4730]
        'Tier III · Rotisserie Concours': 'Livello III · Restauro integrale su girarrosto (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Livello III — Restauro integrale su girarrosto (14–20 mesi)',
        # [4757]
        'Tier III — Rotisserie Concours': 'Livello III — Restauro integrale su girarrosto (Concours)',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Avviso demo di riferimento: le simulazioni di autonomia finanziaria (cash runway), i benchmark di chiusura e i prezzi di mantenimento sono dati campione illustrativi.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': "Scenari dinamici di organico che collegano capacità di quota, costi AWS/cloud (COGS) e sensibilità dell'autonomia finanziaria (cash runway).",
        # [7353]
        'Quarterly runway model refresh': 'Aggiornamento trimestrale del modello di autonomia finanziaria (runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Scenari di autonomia finanziaria (cash runway) e crescita — LedgerPulse Advisory (esempio)',
        # [8025]
        'Wood-Fired Mains': 'Secondi piatti cotti a legna',
        # [10113]
        'Solar Self-Consumption + TOU': 'Autoconsumo solare + TOU',
        # [10211]
        'Submit a commercial': 'Invia un progetto commerciale:',
        # [10630]
        'Critical Care & Theatre': 'Terapia intensiva e sala operatoria',
        # [10636]
        'Surgical Theatre': 'Sala operatoria chirurgica',
        # [10638]
        'Emergency Soft-Tissue Theatre': "Sala operatoria d'emergenza per i tessuti molli",
    },
    'ja': {
        # [1071]
        'Signature': 'シグネチャー',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory（サンプル）は、経験豊富なSaaSコントローラーおよびフラクショナルCFOを請求基盤に直接組み込み、監査対応の月次決算、ARRコホート、および取締役会向け資金ランウェイモデルを提供します。',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'リアルタイム資金ランウェイ＆バーンレート試算ツール（例）',
        # [2124]
        'Calculate Runway Scenario': '資金ランウェイシナリオを計算',
        # [3892]
        'ICU, theatre & exotic': 'ICU、手術室、エキゾチック',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': '24時間年中無休の救急動物病院、集中治療室、軟部組織手術室、外来種サービスの例。',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': '参考デモに関する注意：資金ランウェイシミュレーション、月次決算ベンチマーク、顧問料金は例示的なサンプルデータです。',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'クォータキャパシティ、AWS/クラウド原価（COGS）、および資金ランウェイ感度を連動させる動的な人員計画シナリオ。',
        # [7353]
        'Quarterly runway model refresh': '四半期ごとの資金ランウェイモデル更新',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': '資金ランウェイと成長シナリオ — LedgerPulse アドバイザリー (サンプル)',
        # [8025]
        'Wood-Fired Mains': '薪焼きのメインディッシュ',
        # [8831]
        'Final Mile POD': 'ファイナルマイル POD',
        # [9733]
        'Illustrative SCOP &': '参考 SCOP ＆',
        # [10211]
        'Submit a commercial': '商業用案件の',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 空間暖房',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': '手術室での回復、検査業務、シニアウェルネスクリニックを調整する主任動物看護師。',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST 超音波スクリーニング、疼痛管理、整形外科的副子固定。',
        # [10630]
        'Critical Care & Theatre': '救命救急と手術室',
        # [10636]
        'Surgical Theatre': '外科手術室',
        # [10638]
        'Emergency Soft-Tissue Theatre': '緊急軟部組織手術室',
    },
    'ko': {
        'XTOL 1+1 / Rodinal 1+50': 'XTOL 1+1 / Rodinal 1+50',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory(샘플)는 시니어 SaaS 컨트롤러와 프랙셔널 CFO를 청구 스택에 직접 통합하여 감사 대응 월간 마감, ARR 코호트 및 이사회용 자금 런웨이(cash runway) 모델을 제공합니다.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': '실시간 자금 런웨이 및 소진율(Burn) 추정기(예시)',
        # [2124]
        'Calculate Runway Scenario': '자금 런웨이 시나리오 계산',
        # [2658]
        'Reservations': '예약',
        # [3892]
        'ICU, theatre & exotic': 'ICU, 수술실 및 특수동물',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': '연중무휴 응급 동물병원, 중환자실, 연조직 수술실 및 특수동물 진료 서비스 예시입니다.',
        # [4150]
        'Conservatory': '음악원',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': '참조 데모 안내: 자금 런웨이(cash runway) 시뮬레이션, 마감 벤치마크 및 리테이너 요금은 예시용 샘플 데이터입니다.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': '할당량 역량, AWS/클라우드 매출원가(COGS) 및 자금 런웨이 민감도를 연결하는 동적 인력 계획 시나리오.',
        # [7353]
        'Quarterly runway model refresh': '분기별 자금 런웨이 모델 업데이트',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': '자금 런웨이 및 성장 시나리오 — LedgerPulse 자문(샘플)',
        # [8025]
        'Wood-Fired Mains': '장작 화덕 메인 요리',
        # [8831]
        'Final Mile POD': '파이널 마일 POD',
        # [10211]
        'Submit a commercial': '상업용 프로젝트',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 공간 난방',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': '수술실 회복, 검사실 업무 및 노령 동물 웰니스 클리닉을 조율하는 수석 수의테크니션.',
        # [10630]
        'Critical Care & Theatre': '중환자 치료 및 수술실',
        # [10636]
        'Surgical Theatre': '외과 수술실',
        # [10638]
        'Emergency Soft-Tissue Theatre': '응급 연조직 수술실',
    },
    'nl': {
        # [483]
        'Oscilloscope testing, CAN-bus fault isolation, DPF diagnostics, and sensor calibration.': 'Oscilloscooptests, CAN-bus foutisolatie, roetfilterdiagnostiek en sensorkalibratie.',
        # [1071]
        'Signature': 'Kenmerkende',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': "LedgerPulse Advisory (Voorbeeld) integreert ervaren SaaS-controllers en fractional CFO's rechtstreeks in uw facturatiesysteem voor auditklare maandafsluitingen, ARR-cohorten en cash-runwaymodellen voor het bestuur.",
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Live Cash-Runway- & Burn-calculator (Illustratief)',
        # [2124]
        'Calculate Runway Scenario': 'Cash-runwayscenario berekenen',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'IC, operatiekamer & exoten',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': '24/7 weke-delen- en spoedoperatiekamer',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Illustratief 24/7 spoeddierenziekenhuis, intensive care, operatiekamer voor weke delen en dienst voor exotische diersoorten.',
        # [3969]
        'DELF / Goethe': 'DELF / Goethe',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4150]
        'Conservatory': 'Conservatorium',
        # [6251]
        'Dr. Hannah Patel, DDS': 'Dr. Hannah Patel, DDS',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. Liam Novak, BDS MOrth',
        # [6257]
        'Maya Chen, RDH': 'Maya Chen, RDH',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referentiedemo-kennisgeving: Cash-runwaysimulaties, afsluitbenchmarks en provisieprijzen zijn illustratieve voorbeeldgegevens.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': "Dynamische personeelsscenario's die quotacapaciteit, AWS/cloud-COGS en cash-runwaygevoeligheid koppelen.",
        # [7353]
        'Quarterly runway model refresh': 'Driemaandelijkse vernieuwing van het cash-runwaymodel',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': "Cash-runway- en groeiscenario's — LedgerPulse Advisory (voorbeeld)",
        # [8025]
        'Wood-Fired Mains': 'Houtgestookte hoofdgerechten',
        # [8680]
        'Merger control notifications, UK NSIA mandatory sector screenings, and CFIUS mitigation agreements.': 'Meldingen van concentratiecontrole, verplichte sectorale UK NSIA-screeningen en CFIUS-mitigatieovereenkomsten.',
        # [9397]
        'Leica M6 TTL': 'Leica M6 TTL',
        # [10211]
        'Submit a commercial': 'Dien een commerciële',
        # [10386]
        'Dr. Owen Hargreaves (Sample)': 'Dr. Owen Hargreaves (voorbeeld)',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Hoofd paraveterinair die operatiekamerherstel, laboratoriumwerk en seniorenwelzijnsklinieken coördineert.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST-echografie, pijnbestrijding en orthopedische spalking.',
        # [10630]
        'Critical Care & Theatre': 'Intensieve zorg & operatiekamer',
        # [10636]
        'Surgical Theatre': 'Chirurgische operatiekamer',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Spoedoperatiekamer voor weke delen',
    },
    'no': {
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Live likviditets- og kontantforbruksestimator (Illustrativt)',
        # [2124]
        'Calculate Runway Scenario': 'Beregn likviditetsscenario',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'Intensiv, operasjonssal og eksotiske dyr',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': '24/7 bløtvevs- og akuttoperasjonssal',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Illustrativt døgnåpent dyresykehus, intensivavdeling, operasjonssal for bløtvev og tjeneste for eksotiske arter.',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4150]
        'Conservatory': 'Konservatorium',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Nedhengte trinn i lys ask med børstede stålstenger',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referansedemomerknad: Likviditetssimuleringer (cash runway), avslutningsbenchmarks og retainer-priser er illustrative eksempeldata.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynamiske bemanningsscenarier som kobler kvotekapasitet, AWS/sky-COGS og likviditetsfølsomhet (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Kvartalsvis oppdatering av likviditetsmodellen (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Likviditets- og vekstscenarier — LedgerPulse Advisory (eksempel)',
        # [8025]
        'Wood-Fired Mains': 'Vedfyrte hovedretter',
        # [10211]
        'Submit a commercial': 'Send inn en kommersiell',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Ledende dyrepleier som koordinerer restitusjon etter operasjonssalen, laboratoriearbeid og seniorhelseklinikker.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST-ultralydscreening, smertebehandling og ortopedisk skinne.',
        # [10630]
        'Critical Care & Theatre': 'Kritisk behandling og operasjonssal',
        # [10636]
        'Surgical Theatre': 'Kirurgisk operasjonssal',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Akutt operasjonssal for bløtvev',
    },
    'pl': {
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'OIOM, sala operacyjna i egzotyka',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'Całodobowa sala operacyjna tkanek miękkich i nagłych przypadków',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Przykładowy całodobowy szpital dla zwierząt w nagłych przypadkach, oddział intensywnej terapii, sala operacyjna tkanek miękkich i opieka nad gatunkami egzotycznymi.',
        # [4730]
        'Tier III · Rotisserie Concours': 'Poziom III · Renowacja na obrotnicy (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Poziom III — Renowacja na obrotnicy (14–20 miesięcy)',
        # [4757]
        'Tier III — Rotisserie Concours': 'Poziom III — Renowacja na obrotnicy (Concours)',
        # [5888]
        '300 mm EPS': '300 mm EPS',
        # [6259]
        'Leads putty-free digital scanning, attachment hygiene coaching, and transparent 0% EMI planning.': 'Prowadzi skanowanie cyfrowe bez masy wyciskowej, instruktaż higieny zaczepów oraz przejrzyste planowanie rat 0% (EMI).',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Informacja o wersji demonstracyjnej: Symulacje płynności finansowej (cash runway), wskaźniki zamknięcia miesiąca i ceny abonamentów stanowią przykładowe dane ilustracyjne.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynamiczne scenariusze zatrudnienia łączące limity sprzedażowe, koszty chmury AWS (COGS) i wrażliwość płynności finansowej (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Kwartalna aktualizacja modelu płynności finansowej (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Scenariusze płynności finansowej (cash runway) i wzrostu — LedgerPulse Advisory (przykład)',
        # [8025]
        'Wood-Fired Mains': 'Dania główne z pieca opalanego drewnem',
        # [8576]
        'UK NSIA & EU FDI Screening in Dual-Use Compute': 'Kontrola UK NSIA i BIZ UE w zakresie obliczeń podwójnego zastosowania',
        # [10211]
        'Submit a commercial': 'Prześlij komercyjne',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Ogrzewanie pomieszczeń',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Główna pielęgniarka weterynaryjna koordynująca rekonwalescencję pooperacyjną, prace laboratoryjne i kliniki profilaktyczne dla seniorów.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Badanie USG FAST, leczenie bólu i szynowanie ortopedyczne.',
        # [10630]
        'Critical Care & Theatre': 'Intensywna terapia i sala operacyjna',
        # [10636]
        'Surgical Theatre': 'Sala operacyjna',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Ratunkowa sala operacyjna tkanek miękkich',
    },
    'pt': {
        # [1071]
        'Signature': 'Exclusivas',
        # [1072]
        'lounge ceremonies': 'cerimónias de lounge',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'A LedgerPulse Advisory (Amostra) integra controladores SaaS seniores e CFOs fracionários diretamente no seu sistema de faturação para entregar fechos mensais prontos para auditoria, coortes ARR e modelos de autonomia financeira (runway) para o conselho.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Estimador de Autonomia Financeira (Runway) e Consumo ao Vivo (Ilustrativo)',
        # [2124]
        'Calculate Runway Scenario': 'Calcular cenário de autonomia financeira (runway)',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'UCI, bloco operatório e exóticos',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'Bloco operatório de tecidos moles e emergência 24/7',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Hospital veterinário de emergência ilustrativo 24 horas por dia, 7 dias por semana, unidade de cuidados intensivos, bloco operatório de tecidos moles e serviço de espécies exóticas.',
        # [3991]
        'Dr. Hannah Whitaker': 'Dra. Hannah Whitaker',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4004]
        'Dr. Thomas Reid': 'Dr. Thomas Reid',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'Renovação da estrutura da carroçaria em madeira de freixo, guarda-lamas moldados à mão e atualização do sistema de refrigeração de ralis costeiro.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Degraus em balanço de madeira de freixo clara e carvalho suspensos em varões de aço inoxidável escovado deixam a luz natural atravessar verticalmente caixas de escadas de pé-direito duplo.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Degraus suspensos em madeira de freixo clara com varões de aço escovado',
        # [6251]
        'Dr. Hannah Patel, DDS': 'Dra. Hannah Patel, DDS',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. Liam Novak, BDS MOrth',
        # [6283]
        'Dr. / Ms. Evelyn Vance': 'Dra. / Sra. Evelyn Vance',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dra. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Aviso de demonstração de referência: simulações de autonomia financeira (cash runway), benchmarks de fecho e preços de avença são dados de amostra ilustrativos.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Cenários dinâmicos de efetivos que ligam a capacidade de quota, custos AWS/cloud (COGS) e sensibilidade da autonomia financeira (runway).',
        # [7353]
        'Quarterly runway model refresh': 'Atualização trimestral do modelo de autonomia financeira (runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Cenários de autonomia financeira (runway) e crescimento — LedgerPulse Advisory (amostra)',
        # [8025]
        'Wood-Fired Mains': 'Pratos principais a lenha',
        # [8576]
        'UK NSIA & EU FDI Screening in Dual-Use Compute': 'Rastreio de NSIA do Reino Unido e IDE da UE em computação de utilização dupla',
        # [10211]
        'Submit a commercial': 'Envie uma proposta comercial —',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Aquecimento ambiente',
        # [10386]
        'Dr. Owen Hargreaves (Sample)': 'Dr. Owen Hargreaves (amostra)',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Enfermeira veterinária chefe que coordena a recuperação pós-operatória no bloco, o trabalho laboratorial e as clínicas de bem-estar sénior.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Rastreio ecográfico FAST, controlo da dor e imobilização ortopédica.',
        # [10630]
        'Critical Care & Theatre': 'Cuidados Críticos e Bloco Operatório',
        # [10636]
        'Surgical Theatre': 'Bloco Operatório Cirúrgico',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Bloco operatório de emergência de tecidos moles',
    },
    'pt-br': {
        # [1071]
        'Signature': 'Exclusivas',
        # [1072]
        'lounge ceremonies': 'cerimônias de lounge',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (Amostra) integra controllers SaaS seniores e CFOs fracionários diretamente na sua pilha de faturamento para entregar fechamentos mensais prontos para auditoria, coortes ARR e modelos de fôlego financeiro (cash runway) para a diretoria.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Estimador de Fôlego Financeiro (Cash Runway) e Burn Rate ao Vivo (Ilustrativo)',
        # [2124]
        'Calculate Runway Scenario': 'Calcular cenário de fôlego financeiro (cash runway)',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3637]
        'Request an EPC': 'Solicitar um dossiê EPC',
        # [3892]
        'ICU, theatre & exotic': 'UTI, centro cirúrgico e exóticos',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'Centro cirúrgico de tecidos moles e emergência 24/7',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Hospital veterinário de emergência ilustrativo 24 horas por dia, 7 dias por semana, unidade de terapia intensiva, centro cirúrgico de tecidos moles e serviço de espécies exóticas.',
        # [3991]
        'Dr. Hannah Whitaker': 'Dra. Hannah Whitaker',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4004]
        'Dr. Thomas Reid': 'Dr. Thomas Reid',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'Renovação da estrutura da carroceria em madeira de freixo, para-lamas moldados à mão e atualização do sistema de refrigeração de rali costeiro.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Degraus em balanço de madeira de freixo clara e carvalho suspensos em hastes de aço inoxidável escovado permitem que a luz do dia atravesse verticalmente escadas de pé-direito duplo.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Degraus suspensos em madeira de freixo clara com hastes de aço escovado',
        # [6251]
        'Dr. Hannah Patel, DDS': 'Dra. Hannah Patel, DDS',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. Liam Novak, BDS MOrth',
        # [6283]
        'Dr. / Ms. Evelyn Vance': 'Dra. / Sra. Evelyn Vance',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dra. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Aviso de demonstração de referência: simulações de fôlego financeiro (cash runway), benchmarks de fechamento e preços de retenção são dados de amostra ilustrativos.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Cenários dinâmicos de equipe que vinculam capacidade de cota, custos AWS/nuvem (COGS) e sensibilidade do fôlego financeiro (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Atualização trimestral do modelo de fôlego financeiro (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Cenários de fôlego financeiro (cash runway) e crescimento — LedgerPulse Advisory (amostra)',
        # [8025]
        'Wood-Fired Mains': 'Pratos principais a lenha',
        # [8576]
        'UK NSIA & EU FDI Screening in Dual-Use Compute': 'Triagem de NSIA do Reino Unido e IDE da UE em computação de uso duplo',
        # [10211]
        'Submit a commercial': 'Envie uma proposta comercial —',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Aquecimento ambiente',
        # [10386]
        'Dr. Owen Hargreaves (Sample)': 'Dr. Owen Hargreaves (amostra)',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Enfermeira veterinária chefe que coordena a recuperação pós-operatória no centro cirúrgico, o trabalho laboratorial e as clínicas de bem-estar sênior.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Triagem ultrassonográfica FAST, controle da dor e imobilização ortopédica.',
        # [10630]
        'Critical Care & Theatre': 'Cuidados Intensivos e Centro Cirúrgico',
        # [10636]
        'Surgical Theatre': 'Centro Cirúrgico',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Centro cirúrgico de emergência de tecidos moles',
    },
    'ro': {
        # [1071]
        'Signature': 'Distinctive',
        # [1072]
        'lounge ceremonies': 'ceremonii de lounge',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'ATI, sală de operație și exotice',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'Sală de operație pentru țesuturi moi și urgențe 24/7',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Spital veterinar de urgență ilustrativ 24/7, unitate de terapie intensivă, sală de operație pentru țesuturi moi și serviciu pentru specii exotice.',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Notă demonstrativă de referință: simulările de autonomie financiară (cash runway), reperele de închidere și tarifele de abonament sunt date demonstrative ilustrative.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Scenarii dinamice ale numărului de angajați care leagă capacitatea de cotă, costurile AWS/cloud (COGS) și sensibilitatea fluxului de numerar (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Actualizare trimestrială a modelului de autonomie financiară (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Scenarii de autonomie financiară (cash runway) și creștere — LedgerPulse Advisory (Eșantion)',
        # [8025]
        'Wood-Fired Mains': 'Feluri principale la foc de lemne',
        # [10211]
        'Submit a commercial': 'Trimiteți o propunere comercială —',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Încălzirea spațiilor',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Asistentă veterinară șefă care coordonează recuperarea postoperatorie din sala de operație, munca de laborator și clinicile de sănătate pentru seniori.',
        # [10630]
        'Critical Care & Theatre': 'Terapie intensivă și sală de operație',
        # [10636]
        'Surgical Theatre': 'Sală de operație chirurgicală',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Sală de operație de urgență pentru țesuturi moi',
    },
    'ru': {
        'XTOL 1+1 / Rodinal 1+50': 'XTOL 1+1 / Rodinal 1+50',
        # [3892]
        'ICU, theatre & exotic': 'ОРИТ, операционная и экзотические животные',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'Круглосуточная операционная мягких тканей и неотложной помощи',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Показательная круглосуточная ветеринарная больница скорой помощи, отделение интенсивной терапии, операционная мягких тканей и служба экзотических видов.',
        # [4645]
        'e.g. BMW M340i (2022)': 'напр. BMW M340i (2022)',
        # [4730]
        'Tier III · Rotisserie Concours': 'Уровень III · Полная реставрация на стапеле (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Уровень III — Полная реставрация на стапеле (14–20 месяцев)',
        # [4757]
        'Tier III — Rotisserie Concours': 'Уровень III — Полная реставрация на стапеле (Concours)',
        # [6259]
        'Leads putty-free digital scanning, attachment hygiene coaching, and transparent 0% EMI planning.': 'Проводит цифровое сканирование без слепочной массы, инструктаж по гигиене аттачментов и прозрачное планирование рассрочки 0% (EMI).',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Примечание к демонстрационной версии: моделирование запаса денежных средств (cash runway), показатели закрытия периода и стоимость абонентского обслуживания являются иллюстративными примерами.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Динамические сценарии численности персонала, связывающие квотную мощность, затраты AWS/облака (COGS) и чувствительность запаса денежных средств.',
        # [7353]
        'Quarterly runway model refresh': 'Ежеквартальное обновление модели запаса денежных средств (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Сценарии запаса денежных средств (cash runway) и роста — LedgerPulse Advisory (пример)',
        # [7590]
        'Auto-Regulated RPE': 'Авторегулирование нагрузки по RPE',
        # [8025]
        'Wood-Fired Mains': 'Основные блюда на дровах',
        # [8576]
        'UK NSIA & EU FDI Screening in Dual-Use Compute': 'Проверка UK NSIA и ПИИ ЕС в сфере вычислений двойного назначения',
        # [8906]
        'FORS Gold & DVS Vision': 'FORS Gold и DVS Vision',
        # [9737]
        'Indicative SCOP': 'Ориентировочный SCOP',
        # [10211]
        'Submit a commercial': 'Отправьте коммерческий',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Отопление помещений',
        # [10351]
        'DNO-free vs.': 'Без DNO против',
        # [10630]
        'Critical Care & Theatre': 'Реанимация и операционная',
        # [10636]
        'Surgical Theatre': 'Хирургическая операционная',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Экстренная операционная мягких тканей',
    },
    'sk': {
        # [1071]
        'Signature': 'Exkluzívne',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'JIS, operačná sála a exotika',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Ilustračná pohotovostná veterinárna nemocnica 24/7, jednotka intenzívnej starostlivosti, operačná sála mäkkých tkanív a služba pre exotické druhy.',
        # [4730]
        'Tier III · Rotisserie Concours': 'Úroveň III · Kompletná renovácia na stolici (Concours)',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': 'Úroveň III — Kompletná renovácia na stolici (14–20 mesiacov)',
        # [6047]
        'NICEIC EICR & load bank test': 'NICEIC EICR a test záťažovej banky',
        # [6254]
        'Dr. Liam Novak, BDS MOrth': 'Dr. Liam Novak, BDS MOrth',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referenčné demonštračné upozornenie: Simulácie finančnej udržateľnosti (cash runway), referenčné hodnoty uzávierky a ceny paušálov sú ilustratívne vzorové údaje.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynamické scenáre počtu zamestnancov spájajúce kvótovú kapacitu, náklady AWS/cloud COGS a citlivosť finančnej udržateľnosti.',
        # [7353]
        'Quarterly runway model refresh': 'Štvrťročná aktualizácia modelu finančnej udržateľnosti',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Finančná udržateľnosť (Cash Runway) a scenáre rastu — LedgerPulse Advisory (ukážka)',
        # [8025]
        'Wood-Fired Mains': 'Hlavné jedlá na dreve',
        # [8831]
        'Final Mile POD': 'Posledná míľa POD',
        # [10017]
        'All battery specifications are illustrative engineering templates ready for DNO G98/G99 submission.': 'Všetky špecifikácie batérie sú ilustračné technické šablóny pripravené na odoslanie DNO G98/G99.',
        # [10211]
        'Submit a commercial': 'Odošlite komerčnú',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Hlavná veterinárna sestra koordinujúca zotavenie po operačnej sále, laboratórne práce a seniorské wellness kliniky.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Ultrazvukový skríning FAST, liečba bolesti a ortopedická dlaha.',
        # [10630]
        'Critical Care & Theatre': 'Kritická starostlivosť a operačná sála',
        # [10636]
        'Surgical Theatre': 'Chirurgická operačná sála',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Núdzová operačná sála mäkkých tkanív',
    },
    'sv': {
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'IVA, operationssal & exotiska djur',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': '24/7 operationssal för mjukdels- & akutkirurgi',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Illustrativt 24/7 akutsjukhus för djur, intensivvårdsavdelning, operationssal för mjukdelskirurgi och service för exotiska arter.',
        # [4150]
        'Conservatory': 'Konservatorium',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referensdemomeddelande: Kassaflödessimuleringar (cash runway), bokslutsbenchmarks och arvodespriser är illustrativa exempeldata.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Dynamiska personalscenarier som kopplar samman kvotkapacitet, AWS/moln-COGS och kassaflödeskänslighet (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Kvartalsvis uppdatering av likviditetsmodell (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Likviditets- & tillväxtscenarier — LedgerPulse Advisory (exempel)',
        # [8025]
        'Wood-Fired Mains': 'Vedeldade huvudrätter',
        # [8906]
        'FORS Gold & DVS Vision': 'FORS Gold & DVS Vision',
        # [10211]
        'Submit a commercial': 'Skicka in en kommersiell',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Rumsuppvärmning',
        # [10295]
        'Hereford Farmhouse PVT': 'Hereford bondgård PVT',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Chefsdjursjuksköterska som koordinerar återhämtning från operationssal, labbarbete och seniorkliniker.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST-ultraljudsscreening, smärtlindring och ortopedisk skena.',
        # [10630]
        'Critical Care & Theatre': 'Intensivvård & operationssal',
        # [10636]
        'Surgical Theatre': 'Kirurgisk operationssal',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Akut operationssal för mjukdelskirurgi',
    },
    'th': {
        # [1071]
        'Signature': 'ซิกเนเจอร์',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (ตัวอย่าง) ผสานผู้ควบคุมบัญชี SaaS อาวุโสและ CFO แบบพาร์ทไทม์เข้ากับระบบเรียกเก็บเงินของคุณโดยตรง เพื่อส่งมอบการปิดบัญชีรายเดือนที่พร้อมตรวจสอบ กลุ่ม ARR และโมเดลระยะเวลาการใช้เงินสด (Cash Runway) สำหรับคณะกรรมการ',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'เครื่องคำนวณระยะเวลาการใช้เงินสด (Cash Runway) และอัตราการเผาผลาญเงินสดแบบสด (ตัวอย่าง)',
        # [2124]
        'Calculate Runway Scenario': 'คำนวณสถานการณ์ระยะเวลาการใช้เงินสด (Cash Runway)',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'ไอซียู ห้องผ่าตัด และสัตว์แปลก',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': 'ห้องผ่าตัดเนื้อเยื่ออ่อนและฉุกเฉิน 24 ชั่วโมง',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'โรงพยาบาลสัตว์ฉุกเฉิน 24 ชั่วโมง ห้องผู้ป่วยหนัก ห้องผ่าตัดเนื้อเยื่ออ่อน และบริการสัตว์แปลก (ตัวอย่าง)',
        # [4150]
        'Conservatory': 'วิทยาลัยดนตรี (Conservatory)',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'การบูรณะโครงตัวถังไม้แอช บังโคลนขึ้นรูปด้วยมือ และการอัปเกรดระบบระบายความร้อนสำหรับแรลลี่ชายฝั่ง',
        # [5888]
        '300 mm EPS': 'EPS 300 มม.',
        # [6047]
        'NICEIC EICR & load bank test': 'NICEIC EICR และการทดสอบโหลดแบงก์ (Load Bank)',
        # [6312]
        'Dr. Clara Hua, MD': 'พญ. คลารา หัว, MD',
        # [7213]
        'Senior Accounting Officer (SAO) tax-control testing for large groups': 'การทดสอบการควบคุมภาษีโดยเจ้าหน้าที่บัญชีอาวุโส (SAO) สำหรับกลุ่มบริษัทขนาดใหญ่',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'ประกาศสาธิตอ้างอิง: การจำลองระยะเวลาการใช้เงินสด (Cash Runway) เกณฑ์มาตรฐานการปิดบัญชี และค่าบริการรายเดือนเป็นข้อมูลตัวอย่างประกอบ',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'สถานการณ์จำนวนพนักงานแบบไดนามิกที่เชื่อมโยงขีดความสามารถโควตา ต้นทุน AWS/คลาวด์ (COGS) และความอ่อนไหวของระยะเวลาการใช้เงินสด (Cash Runway)',
        # [7353]
        'Quarterly runway model refresh': 'อัปเดตโมเดลระยะเวลาการใช้เงินสด (Cash Runway) รายไตรมาส',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'สถานการณ์ระยะเวลาการใช้เงินสด (Cash Runway) และการเติบโต — LedgerPulse Advisory (ตัวอย่าง)',
        # [8025]
        'Wood-Fired Mains': 'อาหารจานหลักย่างเตาฟืน',
        # [9403]
        'Mechanical Cloth': 'ผ้าชัตเตอร์กลไก',
        # [9690]
        'Three Annual': 'รายปี 3 ระดับ',
        # [10211]
        'Submit a commercial': 'ส่งข้อเสนอเชิงพาณิชย์',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 ทำความร้อนภายในอาคาร',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'หัวหน้าพยาบาลสัตว์ประสานงานการพักฟื้นหลังห้องผ่าตัด งานห้องปฏิบัติการ และคลินิกสุขภาพสัตว์สูงวัย',
        # [10630]
        'Critical Care & Theatre': 'การดูแลวิกฤตและห้องผ่าตัด',
        # [10636]
        'Surgical Theatre': 'ห้องผ่าตัดศัลยกรรม',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'ห้องผ่าตัดเนื้อเยื่ออ่อนฉุกเฉิน',
    },
    'tr': {
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'Yoğun bakım, ameliyathane ve egzotik türler',
        # [3894]
        '24/7 Soft-Tissue & Emergency Theatre': '7/24 Yumuşak Doku ve Acil Ameliyathane',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Örnek 7/24 acil hayvan hastanesi, yoğun bakım ünitesi, yumuşak doku ameliyathanesi ve egzotik türler hizmeti.',
        # [3991]
        'Dr. Hannah Whitaker': 'Dr. Hannah Whitaker',
        # [3998]
        'Dr. Alistair Finch': 'Dr. Alistair Finch',
        # [4004]
        'Dr. Thomas Reid': 'Dr. Thomas Reid',
        # [5888]
        '300 mm EPS': '300 mm EPS',
        # [6251]
        'Dr. Hannah Patel, DDS': 'Dr. Hannah Patel, DDS',
        # [6309]
        'Dr. Julian Lin, MD MRCP': 'Dr. Julian Lin, MD MRCP',
        # [6312]
        'Dr. Clara Hua, MD': 'Dr. Clara Hua, MD',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Referans Demo Bildirimi: Nakit akışı ömrü (cash runway) simülasyonları, kapanış kıyaslamaları ve aylık danışmanlık ücretleri açıklayıcı örnek verilerdir.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Kota kapasitesini, AWS/bulut maliyetlerini (COGS) ve nakit akışı ömrü (cash runway) hassasiyetini birbirine bağlayan dinamik kadro senaryoları.',
        # [7353]
        'Quarterly runway model refresh': 'Üç aylık nakit akışı ömrü (cash runway) modeli güncellemesi',
        # [7381]
        'Do you replace our year-end tax CPA?': 'Yıl sonu vergi mali müşavirimizi (CPA) değiştiriyor musunuz?',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Nakit Akışı Ömrü (Cash Runway) ve Büyüme Senaryoları — LedgerPulse Advisory (Örnek)',
        # [8025]
        'Wood-Fired Mains': 'Odun Ateşinde Ana Yemekler',
        # [10113]
        'Solar Self-Consumption + TOU': 'Güneş Enerjisi Öz Tüketimi + TOU',
        # [10211]
        'Submit a commercial': 'Ticari bir',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Mekan Isıtma',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'FAST ultrason taraması, ağrı yönetimi ve ortopedik atel uygulaması.',
        # [10630]
        'Critical Care & Theatre': 'Yoğun Bakım ve Ameliyathane',
        # [10636]
        'Surgical Theatre': 'Cerrahi Ameliyathane',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Acil Yumuşak Doku Ameliyathanesi',
    },
    'uk': {
        # [1071]
        'Signature': 'Фірмові',
        # [1106]
        'Suite Preference': 'Вибір люкса',
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'Реанімація, операційна та екзотика',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Ілюстративна цілодобова лікарня невідкладної допомоги тваринам, відділення інтенсивної терапії, операційна м’яких тканин і служба екзотичних видів.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Підвісні сходинки зі світлого ясена зі сталевими шліфованими прутами',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Довідкове демо-повідомлення: симуляції запасу фінансової міцності (cash runway), показники закриття періоду та вартість абонентського обслуговування є ілюстративними зразками.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Динамічні сценарії чисельності персоналу, що пов’язують квотну спроможність, витрати AWS/хмари (COGS) і чутливість запасу фінансової міцності.',
        # [7353]
        'Quarterly runway model refresh': 'Щоквартальне оновлення моделі запасу фінансової міцності (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Сценарії запасу фінансової міцності (cash runway) та зростання — LedgerPulse Advisory (зразок)',
        # [8025]
        'Wood-Fired Mains': 'Основні страви на дровах',
        # [9120]
        'Zone C — Ambient CRT': 'Зона C — Контрольована кімнатна температура (CRT)',
        # [9201]
        'Zero-emission indoor MHE handling up to 11.5m racking heights.': 'Беземісійна внутрішня техніка MHE для стелажів заввишки до 11,5 м.',
        # [10103]
        '500 kW Grid-Forming': '500 кВт формування мережі',
        # [10113]
        'Solar Self-Consumption + TOU': 'Сонячне власне споживання + TOU',
        # [10211]
        'Submit a commercial': 'Надішліть комерційний',
        # [10389]
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Головна ветеринарна медсестра, яка координує післяопераційне відновлення, лабораторні аналізи та клініки здоров’я для літніх тварин.',
        # [10401]
        'Annual RHD/Myxomatosis vaccination, twice-yearly dental checks, and nail clipping.': 'Щорічна вакцинація проти RHD/міксоматозу, огляди зубів двічі на рік та підстригання кігтів.',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'УЗД-скринінг FAST, знеболення та ортопедична іммобілізація.',
        # [10630]
        'Critical Care & Theatre': 'Реанімація та операційна',
        # [10636]
        'Surgical Theatre': 'Хірургічна операційна',
        # [10638]
        'Emergency Soft-Tissue Theatre': "Екстрена операційна м'яких тканин",
    },
    'vi': {
        # [1407]
        '06 · CAT-B': '06 · CAT-B',
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory (Mẫu) tích hợp các kiểm soát viên SaaS cấp cao và CFO bán thời gian trực tiếp vào hệ thống thanh toán của bạn để cung cấp báo cáo khóa sổ hàng tháng sẵn sàng kiểm toán, nhóm ARR và mô hình dòng tiền duy trì (cash runway) cho hội đồng quản trị.',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': 'Công cụ ước tính thời gian duy trì dòng tiền (Cash Runway) & tốc độ đốt tiền trực tiếp (Minh họa)',
        # [2124]
        'Calculate Runway Scenario': 'Tính toán kịch bản dòng tiền duy trì (Cash Runway)',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': 'Phase One IQ4 150MP + Cambo WRS',
        # [3892]
        'ICU, theatre & exotic': 'ICU, phòng phẫu thuật & động vật ngoại lai',
        # [3919]
        'Illustrative 24/7 emergency animal hospital, intensive care unit, soft-tissue theatre, and exotic species service.': 'Minh họa bệnh viện thú y cấp cứu 24/7, đơn vị chăm sóc đặc biệt, phòng phẫu thuật mô mềm và dịch vụ các loài ngoại lai.',
        # [4730]
        'Tier III · Rotisserie Concours': 'Cấp III · Phục chế khung xoay Rotisserie Concours',
        # [4757]
        'Tier III — Rotisserie Concours': 'Cấp III — Phục chế khung xoay Rotisserie Concours',
        # [4787]
        'Ash body framing renewal, hand-formed mudguards, and coastal rally cooling system upgrade.': 'Phục chế khung thân xe bằng gỗ tần bì, chắn bùn gò thủ công và nâng cấp hệ thống làm mát đường đua ven biển.',
        # [5831]
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'Từ mặt tiền gỗ thông larch lõi giàu nhựa đến các bậc thang gỗ tần bì đúc hẫng màu sáng, mọi bề mặt trong danh mục studio của chúng tôi đều được chọn vì chất lượng không khí trong nhà không VOC và độ bền đẹp theo thời gian.',
        # [5842]
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Các bậc thang gỗ tần bì sáng màu và gỗ sồi đúc hẫng treo trên thanh thép không gỉ xước cho phép ánh sáng ban ngày truyền thẳng đứng qua giếng thang thông tầng.',
        # [5917]
        'Suspended pale ash treads with brushed steel rods': 'Các bậc thang gỗ tần bì sáng màu treo với thanh thép xước',
        # [6047]
        'NICEIC EICR & load bank test': 'Kiểm tra NICEIC EICR & tải giả (load bank)',
        # [6257]
        'Maya Chen, RDH': 'Maya Chen, RDH',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': 'Thông báo bản demo tham khảo: Mô phỏng thời gian duy trì dòng tiền (cash runway), chuẩn đối chiếu khóa sổ và mức phí duy trì là dữ liệu mẫu minh họa.',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': 'Các kịch bản nhân sự linh hoạt liên kết năng lực hạn mức, chi phí AWS/đám mây (COGS) và độ nhạy của thời gian duy trì dòng tiền (cash runway).',
        # [7353]
        'Quarterly runway model refresh': 'Cập nhật hàng quý mô hình dòng tiền duy trì (cash runway)',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': 'Kịch bản dòng tiền duy trì (Cash Runway) và tăng trưởng — LedgerPulse Advisory (Mẫu)',
        # [8025]
        'Wood-Fired Mains': 'Món chính nướng củi',
        # [8906]
        'FORS Gold & DVS Vision': 'FORS Gold & DVS Vision',
        # [10211]
        'Submit a commercial': 'Gửi hồ sơ thương mại:',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 Sưởi ấm không gian',
        # [10351]
        'DNO-free vs.': 'Không cần DNO so với',
        # [10592]
        'FAST ultrasound screening, pain management, and orthopaedic splinting.': 'Siêu âm sàng lọc FAST, kiểm soát cơn đau và nẹp chỉnh hình.',
        # [10630]
        'Critical Care & Theatre': 'Chăm sóc tích cực & Phòng phẫu thuật',
        # [10636]
        'Surgical Theatre': 'Phòng phẫu thuật',
        # [10638]
        'Emergency Soft-Tissue Theatre': 'Phòng phẫu thuật mô mềm khẩn cấp',
    },
    'zh-cn': {
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory（示例）将资深 SaaS 财务总监和兼职 CFO 直接嵌入您的计费系统，提供可审计的月度结账、ARR 群组分析以及董事会现金跑道（资金续航）模型。',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': '实时现金跑道与烧钱率估算器（示意）',
        # [2124]
        'Calculate Runway Scenario': '计算现金跑道场景',
        # [3892]
        'ICU, theatre & exotic': '重症监护室、手术室和异宠',
        # [4150]
        'Conservatory': '音乐学院',
        # [4730]
        'Tier III · Rotisserie Concours': '第三级 · 车架旋转翻转台竞赛级修复',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': '第三级 — 车架旋转翻转台竞赛级修复（14–20 个月）',
        # [4757]
        'Tier III — Rotisserie Concours': '第三级 — 车架旋转翻转台竞赛级修复',
        # [5716]
        'Book Selection': '预约所选项目',
        # [6527]
        'Financing LTV (%)': '融资贷款价值比 (LTV) (%)',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': '参考演示说明：现金跑道模拟、结账基准和顾问费率均为示意性样本数据。',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': '将销售配额产能、AWS/云端销售成本 (COGS) 与现金跑道敏感度关联的动态人员规划方案。',
        # [7353]
        'Quarterly runway model refresh': '每季度更新现金跑道模型',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': '现金跑道与增长场景 — LedgerPulse 咨询（示例）',
        # [8025]
        'Wood-Fired Mains': '柴火烤制主菜',
        # [10211]
        'Submit a commercial': '提交商业',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 空间供暖',
        # [10351]
        'DNO-free vs.': '无需 DNO 对比',
        # [10630]
        'Critical Care & Theatre': '重症监护和手术室',
    },
    'zh-tw': {
        # [2116]
        'LedgerPulse Advisory (Sample) embeds senior SaaS controllers and fractional CFOs directly inside your billing stack to deliver audit-ready monthly closes, ARR cohorts, and board runway models.': 'LedgerPulse Advisory（範例）將資深 SaaS 財務總監與兼職 CFO 直接嵌入您的計費系統，提供可審計的月度結帳、ARR 群組分析以及董事會現金跑道（資金續航）模型。',
        # [2119]
        'Live Runway & Burn Estimator (Illustrative)': '即時現金跑道與燒錢率估算器（示意）',
        # [2124]
        'Calculate Runway Scenario': '計算現金跑道情境',
        # [3276]
        'Phase One IQ4 150MP + Cambo WRS': '飛思 Phase One IQ4 150MP + Cambo WRS',
        # [4150]
        'Conservatory': '音樂學院',
        # [4730]
        'Tier III · Rotisserie Concours': '第三級 · 車架旋轉翻轉台競賽級修復',
        # [4737]
        'Tier III — Rotisserie Concours (14–20 months)': '第三級 — 車架旋轉翻轉台競賽級修復（14–20 個月）',
        # [4757]
        'Tier III — Rotisserie Concours': '第三級 — 車架旋轉翻轉台競賽級修復',
        # [5716]
        'Book Selection': '預約所選項目',
        # [6527]
        'Financing LTV (%)': '融資貸款價值比 (LTV) (%)',
        # [7326]
        'Reference Demo Notice: Runway simulations, close benchmarks, and retainer pricing are illustrative sample data.': '參考展示說明：現金跑道模擬、結帳基準與顧問費率皆為示意性範例資料。',
        # [7337]
        'Dynamic headcount scenarios linking quota capacity, AWS/cloud COGS, and runway sensitivity.': '將銷售配額產能、AWS/雲端銷貨成本 (COGS) 與現金跑道敏感度連結的動態人員規劃情境。',
        # [7353]
        'Quarterly runway model refresh': '每季更新現金跑道模型',
        # [7383]
        'Runway & Growth Scenarios — LedgerPulse Advisory (Sample)': '現金跑道與成長情境 — LedgerPulse 諮詢（範例）',
        # [8025]
        'Wood-Fired Mains': '柴火烤製主菜',
        # [10211]
        'Submit a commercial': '提交商業',
        # [10242]
        'COP 3.4 – 4.2 Space Heat': 'COP 3.4 – 4.2 空間供暖',
        # [10351]
        'DNO-free vs.': '無需 DNO 對比',
        # [10630]
        'Critical Care & Theatre': '重症監護與手術室',
    },
}

for _i11_lang, _i11_map in _ITER11_UI_TERM_OVERRIDES.items():
    UI_TERM_OVERRIDES.setdefault(_i11_lang, {}).update(_i11_map)

_ITER12_UI_TERM_OVERRIDES: Dict[str, Dict[str, str]] = {
    'ar': {
        'XTOL 1+1 / Rodinal 1+50': 'XTOL 1+1 / Rodinal 1+50',
        'Sandalwood soaps, badger brushes & bay rum.': 'صابون خشب الصندل، وفرش الغرير، وكولونيا باي رام.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'تدرج متقن لمؤخرة الرقبة، وتوازن قمة الرأس، وحلاقة للرقبة بالرغوة الدافئة تُختتم بتونيك باي رام.',
        'Request a Soho': 'اطلب حجز كرسي',
        'chair reservation': 'في سوهو',
        '2 Floor Coaches': 'مدربان في الصالة',
        'Compact Plant Rooms & Press Turnaround': 'غرف المعدات المدمجة وسرعة تسليم المواد الصحفية',
        'Printed CO/CO₂ ratio docket supplied per repair': 'يتم توفير سجل مطبوع لنسبة CO/CO₂ لكل عملية إصلاح',
        'Kaldor Hydronics (Sample) designs and commissions room-by-room underfloor heating loops, hydraulic separation buffers, and weather-compensated heat pump plant across Yorkshire and the North.': 'تقوم شركة Kaldor Hydronics (نموذج) بتصميم وتنفيذ دوائر التدفئة تحت الأرضية لكل غرفة وخزانات الفصل الهيدروليكي وأنظمة المضخات الحرارية المعوضة للطقس في يوركشاير والشمال.',
        'Replacing high-temperature steel radiators with a 12-port stainless manifold and weather-compensated air-source plant achieved a seasonal COP of 4.1 across winter quarters.': 'أدى استبدال مشعات الفولاذ عالية الحرارة بمجمع فولاذي مقاوم للصدأ من 12 منفذاً ونظام مضخة حرارية هوائية معوضة للطقس إلى تحقيق معامل أداء موسمي 4.1 خلال فصول الشتاء.',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'تطعيمات سنوية مخصصة، ووقاية من الطفيليات، وفحوصات دم للحيوانات المسنّة، ودعم الشرائح الإلكترونية.',
        'Senior Pets (7+ yrs):': 'الحيوانات الأليفة المسنّة (7+ سنوات):',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'إغلاق إيبوكسي من ست مراحل، وتقنيع خطوط التزيين الجانبية (coach-line)، وإعادة طلاء المصدات النحاسية والفولاذية بثلاث طبقات كروم.',
        '11 kW Three-Phase AC': 'تيار متردد (AC) ثلاثي الطور بقدرة 11 كيلوواط',
        '50 kW Urban DC': 'شحن سريع حضري بالتيار المستمر (DC) بقدرة 50 كيلوواط',
        '150 kW Highway DC': 'شحن سريع على الطرق السريعة بالتيار المستمر (DC) بقدرة 150 كيلوواط',
        '01 · AC Fleet Baseline Audit': '01 · التدقيق الأساسي لأسطول الشحن بالتيار المتردد (AC)',
        'Submit a': 'إرسال',
        'Chair Request': 'طلب حجز كرسي',
        'Reserve &': 'احجز و',
        'Exploratory / Plot Search': 'بحث استكشافي / بحث قطعة أرض',
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'بدءًا من واجهات خشب الأرز الغنية بالراتنج وحتى درجات السلم الكابولية من خشب الدردار الفاتح، يتم اختيار كل سطح في فهرس الاستوديو لدينا لجودة هواء داخلي خالية من المركبات العضوية المتطايرة (VOC) ومقاومة أنيقة للعوامل الجوية.',
        '-780 kg CO₂e / m³': '-780 كجم CO₂e / م³',
        '-725 kg CO₂e / m³': '-725 كجم CO₂e / م³',
        'Stair treads, sills & cabinetry': 'درجات السلم والعتبات والخزائن الخشبية',
        '-890 kg CO₂e / m³': '-890 كجم CO₂e / م³',
        '-260 kg CO₂e / m³': '-260 كجم CO₂e / م³',
        'BS 7671 18th Edition': 'المعيار البريطاني BS 7671 الإصدار الثامن عشر',
        'Certified Box-Truss & Hoist Plots': 'مخططات تروس ورافعات معتمدة',
        'CAD Plot': 'مخطط CAD',
        'Are CAD rigging plots stamped for union/convention halls?': 'هل مخططات تجهيزات التعليق CAD معتمدة لقاعات النقابات والمؤتمرات؟',
        'Rig Plot & Gear Spec': 'مخطط التجهيزات ومواصفات المعدات',
        'Upper Hypertrophy & Press': 'تضخيم الجزء العلوي وتمارين الدفع',
        'All Floor Coaches': 'جميع مدربي الصالة',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'مرق مطهو 18 ساعة وتتبيلة التاري — بار كوروهانا رامين (عينة)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'العرض المرجعي ENTIU 4.0 (ENTIU-GASTRO-003) — مرق مطهو 18 ساعة وتتبيلة التاري (عينة).',
        'Eighteen-Hour Stocks & Aged Tare': 'مرق مطهو ثماني عشرة ساعة وتتبيلة تاري معتقة',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'تعمل قدور المرق لدينا طوال الليل على درجة 96 مئوية لمرق تشينتان الصافي وعلى غليان مستمر عند 102 درجة مئوية لأطباق بايتان الكريمية. يُمزج تاري الملح البحري (شيو تاري) وصلصة الصويا المعتقة بخشب الأرز عند الطلب في أوانٍ خزفية دافئة.',
        'Tare Salt & Dashi Aging Specs': 'مواصفات تعتيق ملح التاري والداشي',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'يرتاح تاري الملح البحري (شيو تاري) في أوانٍ خزفية مزججة لمدة 14 يوماً مع الاسقلوب المجفف وملح البحر المجفف بالشمس قبل التقديم. استفسارات الكاونتر (نموذج): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'تُسقط كل حصة نودلز عند الطلب وتُهز بقوة لتجف تماماً حتى لا يخفف النشا الزائد نكهة التاري أبداً.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'تُغلق قدور المرق قبل 20 دقيقة من جرس الإغلاق الأخير أو عند نفاد حصة منتصف الليل البالغة 40 وعاءً. اتصل بمكتب الاستقبال (نموذج): +1 555-0188.',
        'Pork broth + tare': 'مرق لحم الخنزير + صلصة التاري',
        'KC · CALL 1998 (SAMPLE)': 'KC · استدعاء 1998 (عينة)',
        'Re Alderney Maritime': 'في قضية: Alderney Maritime',
        'Hydrotreated vegetable oil fueling available for contracted port-to-DC lanes with quarterly CO2e statements.': 'يتوفر التزود بالوقود بالزيت النباتي المعالج بالهيدروجين للمسارات المتعاقد عليها من الميناء إلى مركز التوزيع (DC) مع بيانات ربع سنوية عن CO2e.',
        'External Wired + BLE': 'سلكي خارجي + BLE',
        'Quarterly consignment-level CO2e summaries provided for customer Scope 3 audits.': 'ملخصات ربع سنوية لمكافئ ثاني أكسيد الكربون (CO2e) على مستوى الشحنة مقدمة لعمليات تدقيق النطاق 3 للعملاء.',
        'CO/CO₂ Ratio Target: < 0.0040 (manufacturer spec)': 'هدف نسبة CO/CO₂: < 0.0040 (مواصفات الشركة المصنعة)',
        '7.3 kWp + 7.4 kW EV · Bath': '7.3 kWp + 7.4 kW شاحن سيارة كهربائية · باث',
        'Non-penetrating ballasted array linked to CT-monitored garage EV charging point.': 'مصفوفة صابورة غير مخترقة للسقف متصلة بنقطة شحن سيارة كهربائية في المرآب مراقَبة بمحول تيار (CT).',
        'Submit a commercial': 'تقديم طلب عروض',
        'engineering RFP': 'هندسي تجاري',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'رئيسة الممرضات البيطريات لتنسيق الإفاقة بعد الجراحة وأعمال المختبر وعيادات صحة الحيوانات المسنّة.',
        'Senior Vitality Plan': 'خطة حيوية الحيوانات المسنّة',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'التغطية الأساسية بالإضافة إلى فحص الدم السنوي للحيوانات المسنّة وتحليل البول وفحص ضغط الدم.',
        'Senior Vitality': 'حيوية الحيوانات المسنّة',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'بروتوكولات تطعيم منظمة، وفحص الطفيليات، وفحوصات صحة الحيوانات المسنّة المصممة للمخاطر الخارجية المحلية.',
        'Senior Pet (7+ yrs)': 'حيوان أليف مسنّ (7+ سنوات)',
        'Senior Companion (7+ Years)': 'رفيق أليف مسنّ (+7 سنوات)',
        'Nurse Weight & Senior Clinics': 'عيادات الوزن والحيوانات المسنّة بإشراف الممرضات',
        'Senior Osteoarthritis': 'التهاب المفاصل لدى الحيوانات المسنّة',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'قم بتصفية برامج إعادة التأهيل حسب الهدف السريري — من التعافي الجراحي الحاد إلى راحة الحيوانات المسنّة.',
        'Senior Joint Comfort Plan': 'خطة راحة المفاصل للحيوانات المسنّة',
        'AC Port & Seal Service': 'صيانة منفذ الشحن بالتيار المتردد (AC) والعزل',
        'Spatial moodboard and preliminary rig plot': 'لوحة الإلهام المكانية ومخطط التجهيزات الأولي',
        'Yes. Our dual-cue lighting plot shifts from crisp 4000K press illumination to 2700K evening warmth in one cue.': 'نعم. يتحول مخطط الإضاءة المزدوج الخاص بنا من إضاءة الصحافة الساطعة 4000 كلفن إلى دفء المساء 2700 كلفن بإشارة واحدة.',
    },
    'cs': {
        'Gas Safe G3:': 'Registrace Gas Safe G3:',
        'Submit a': 'Odeslat',
        'Chair Request': 'žádost o křeslo',
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'Od fasád z jádrového modřínu bohatého na pryskyřici až po světlé konzolové jasanové stupně schodiště – každý povrch v našem indexu je vybrán pro nulové emise VOC a ušlechtilé stárnutí.',
        'Suspended pale ash treads with brushed steel rods': 'Závěsné stupně ze světlého jasanu s pruty z kartáčované oceli',
        'Certified Box-Truss & Hoist Plots': 'Certifikované plány příhradových konstrukcí a kladkostrojů',
        'CAD Plot': 'CAD výkres',
        'Are CAD rigging plots stamped for union/convention halls?': 'Jsou výkresy zavěšení (rigging) v CAD opatřeny razítkem pro odborové a kongresové sály?',
        'Rig Plot & Gear Spec': 'Plán zavěšení a specifikace techniky',
        'Upper Hypertrophy & Press': 'Hypertrofie horní části těla a tlaky',
        'All Floor Coaches': 'Všichni trenéři na ploše',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18hodinové vývary a omáčka tare — Kurohana Ramen Bar (ukázka)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Referenční demo ENTIU 4.0 (ENTIU-GASTRO-003) — 18hodinové vývary a omáčka tare (ukázka).',
        'Eighteen-Hour Stocks & Aged Tare': 'Osmnáctihodinové vývary a vyzrálá omáčka tare',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Naše kotle na vývar jedou přes noc na 96 °C pro čiré vývary chintan a na 102 °C pro emulgované misky paitan. Mořská sůl shio tare a shoyu zrající v cedru se mísí na objednávku v nahřátých keramických miskách.',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare zraje před podáváním 14 dní v glazovaných kameninových nádobách se sušenými hřebenatkami a na slunci sušenou mořskou solí. Dotazy na pult (ukázka): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Každá porce se vaří na objednávku a důkladně se protřepe dosucha, aby přebytečný škrob nikdy nezředil omáčku tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Kotle na vývar se zavírají 20 minut před posledním zvoněním nebo po vyprodání půlnoční dávky 40 misek. Zavolejte na pult (ukázka): +1 555-0188.',
        'Pork broth + tare': 'Vepřový vývar + omáčka tare',
        'XTOL 1+1 / Rodinal 1+50': 'XTOL 1+1 / Rodinal 1+50',
        'Heat Pump Plant Pair': 'Dvojice instalací tepelných čerpadel',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': 'Citlivé umístění v památkových zónách na historických kočárovnách a zahradních studiích s pancéřovaným podzemním vedením SWA.',
        'engineering RFP': 'inženýrskou poptávku (RFP)',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Vrchní veterinární sestra koordinující pooperační péči, laboratorní práce a kliniky pro stárnoucí zvířata.',
        'Nurse Weight & Senior Clinics': 'Sesterské poradny pro hmotnost a starší zvířata',
        'Senior Joint Comfort Plan': 'Plán pohodlí kloubů pro starší zvířata',
    },
    'da': {
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Udkragede trappetrin i lys ask og eg ophængt på børstede rustfrie stænger lader dagslyset bevæge sig lodret gennem dobbelthøje trapperum.',
        'Certified Box-Truss & Hoist Plots': 'Certificerede box-truss- og taljeplaner',
        'Are CAD rigging plots stamped for union/convention halls?': 'Er CAD-riggingtegninger stemplet til fagforenings- og kongreshaller?',
        'Upper Hypertrophy & Press': 'Overkropshypertrofi & pres',
        'All Floor Coaches': 'Alle gulvtrænere',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18-timers bouillon og tare-sauce — Kurohana Ramen Bar (prøve)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0-referencedemo (ENTIU-GASTRO-003) — 18-timers bouillon og tare-sauce (prøve).',
        'Eighteen-Hour Stocks & Aged Tare': 'Atten-timers fonder og lagret tare-sauce',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare hviler i glaserede stentøjskrukker i 14 dage med tørrede kammuslinger og soltørret havsalt før servering. Forespørgsler ved disken (prøve): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Hver portion tilberedes på bestilling og rystes kraftigt tør, så overskydende stivelse aldrig fortynder tare-saucen.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Suppegryderne lukker 20 minutter før sidste klokke, eller når midnatspartiet på 40 skåle er udsolgt. Ring til disken (prøve): +1 555-0188.',
        'Pork broth + tare': 'Svinebouillon + tare-sauce',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'BESS container': 'BESS-container',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Ledende veterinærsygeplejerske der koordinerer opvågning efter operation, laboratoriearbejde og klinikker for ældre kæledyr.',
        'Nurse Weight & Senior Clinics': 'Sygeplejerske-vægt- og seniorklinikker for kæledyr',
        'Compact Plant Rooms & Press Turnaround': 'Kompakte teknikrum & hurtig presseafvikling',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Vores bouillongryder simrer natten over ved 96 °C til klare chintan-bouilloner og koger ved 102 °C til emulgerede paitan-skåle. Havsalt-shio tare og cederlagret shoyu blandes på bestilling i opvarmede keramikskåle.',
        'Senior Joint Comfort Plan': 'Ledkomfortplan for ældre kæledyr',
    },
    'de': {
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Sechsstufige Epoxidversiegelung, Abkleben der Zierlinien (Coachline) und dreifach verchromte Messing- und Stahlstoßstangen-Neuverchromung.',
        'Certified Box-Truss & Hoist Plots': 'Zertifizierte Box-Traversen- und Hubpläne',
        'Upper Hypertrophy & Press': 'Oberkörper-Hypertrophie & Drücken',
        'All Floor Coaches': 'Alle Hallentrainer',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18-Stunden-Brühen und Tare-Würzsauce – Kurohana Ramen Bar (Beispiel)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 Referenzdemo (ENTIU-GASTRO-003) – 18-Stunden-Brühen und Tare-Sauce (Beispiel).',
        'Eighteen-Hour Stocks & Aged Tare': '18-Stunden-Fonds und gereifte Tare-Sauce',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Unsere Suppenkessel köcheln über Nacht bei 96 °C für klare Chintan-Brühen und sprudeln bei 102 °C für emulgierte Paitan-Schalen. Meersalz-Shio-Tare und im Zedernfass gereifte Shoyu werden frisch in vorgewärmten Keramikschalen gemischt.',
        'Tare Salt & Dashi Aging Specs': 'Reifungsspezifikationen für Tare-Salz & Dashi',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Jede Portion wird frisch auf Bestellung gekocht und kräftig ausgeschüttelt, damit überschüssige Stärke niemals die Tare-Sauce verwässert.',
        'Pork broth + tare': 'Schweinebrühe + Tare-Sauce',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Leitende Tiermedizinische Fachangestellte zur Koordination von OP-Nachsorge, Laborarbeit und Sprechstunden für ältere Tiere.',
        'Senior Osteoarthritis': 'Arthrose bei älteren Tieren',
        'Senior Joint Comfort Plan': 'Gelenkkomfortplan für ältere Tiere',
        'Feline & Senior Mobility': 'Mobilität von Katzen und älteren Tieren',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Die Suppenkessel schließen 20 Minuten vor der letzten Glocke oder wenn das Mitternachtskontingent von 40 Schalen ausverkauft ist. Rufen Sie unsere Theke (Beispiel) an: +1 555-0188.',
    },
    'el': {
        'The Mercer Quarter Hotel (Sample) — Urban Boutique Design Hotel': 'The Mercer Quarter Hotel (Δείγμα) — Αστικό Μπουτίκ Ντιζάιν Ξενοδοχείο',
        'Sample Showcase — Grand tourer cockpit trimmed in vegetable-tanned hide and French-polished burr walnut.': 'Δείγμα Παρουσίασης — Καμπίνα σπορ τουριστικού κουπέ επενδεδυμένη με δέρμα φυτικής δέψης και γυαλισμένη ριζοκαρυδιά.',
        '1970s–1990s analogue grand tourers & saloons': 'Αναλογικά κουπέ μεγάλου τουρισμού & σεντάν δεκαετίας 1970–1990',
        'Non-glossy ceramic topcoats formulated for satin stealth films without streaks or sheen alteration.': 'Μη γυαλιστερές κεραμικές επιστρώσεις σχεδιασμένες για σατινέ ματ μεμβράνες προστασίας χωρίς ραβδώσεις ή αλλοίωση γυαλάδας.',
        'Haute Patisserie · Laminated Viennoiserie': 'Υψηλή Ζαχαροπλαστική · Σφολιατοειδή Βιεννουαζερί',
        '70% Guanaja dark ganache crisp tart crowned with macerated berries ($9.50).': 'Τάρτα τραγανής μαύρης γκανάζ σοκολάτας Guanaja 70% με μαριναρισμένα μούρα ($9.50).',
        'Crisp craquelin choux piped with roasted chestnut and espresso crème ($7.50).': 'Τραγανά σου κρακελέν γεμισμένα με ψητό κάστανο και κρέμα εσπρέσο ($7.50).',
        'Seamless 0.0mm foil transition into textured matte crown work.': 'Απρόσκοπτο σβήσιμο 0.0mm σε ανάγλυφη ματ υφή στην κορυφή.',
        'Warm eucalyptus globulus vapor opens respiratory pathways before a cool rosewater mist compress.': 'Ζεστός ατμός ευκαλύπτου (Eucalyptus globulus) ανοίγει τις αναπνευστικές οδούς πριν από δροσερή κομπρέσα ροδόνερου.',
        'Ammonia-free acid demi gloss that seals cuticle reflection and neutralizes brass.': 'Όξινο ημι-γυαλιστερό τόνερ χωρίς αμμωνία που σφραγίζει την αντανάκλαση και εξουδετερώνει τους θερμούς τόνους.',
        '48 dB Rw double-glazed crittall partitions and fire-rated EI60 lobby screens.': 'Διπλής υάλωσης μεταλλικά διαχωριστικά τύπου Crittall 48 dB Rw και πυράντοχα υαλοστάσια λόμπι EI60.',
        'Illustrative technical conference production, truss rigging, multi-camera broadcast, and exhibition engineering. All SLA windows and capacities are sample figures.': 'Ενδεικτική τεχνική παραγωγή συνεδρίων, ανάρτηση ζευκτών, μετάδοση πολλαπλών καμερών και μηχανική εκθέσεων. Όλα τα παράθυρα SLA και οι χωρητικότητες είναι ενδεικτικά μεγέθη.',
        'Whitmore & Sterling LLP (Sample) advises UK mid-market groups, regulated subsidiaries, and international holding companies on statutory audit, transfer pricing, and HMRC compliance from Bishopsgate.': 'Η Whitmore & Sterling LLP (Sample) συμβουλεύει μεσαίου μεγέθους ομίλους του ΗΒ, εποπτευόμενες θυγατρικές και διεθνείς εταιρείες συμμετοχών για υποχρεωτικούς ελέγχους, ενδοομιλικές τιμολογήσεις και συμμόρφωση HMRC από το Bishopsgate.',
        'Independent statutory audits under ISAs (UK), group consolidations, and audit-committee governance packs.': 'Ανεξάρτητοι υποχρεωτικοί έλεγχοι βάσει ISAs (UK), ενοποιήσεις ομίλων και πακέτα διακυβέρνησης επιτροπής ελέγχου.',
        'Twelve-week peaking blocks calibrated to IPF-standard paused bench, squat depth, and lockout speed.': 'Κύκλοι κορύφωσης δώδεκα εβδομάδων βαθμονομημένοι σε πιέσεις πάγκου με παύση προτύπου IPF, βάθος καθίσματος και ταχύτητα κλειδώματος.',
        'Synchronized 2,000m threshold intervals and partner relay heats.': 'Συγχρονισμένα διαλειμματικά 2.000m στο κατώφλι και σειρές σκυταλοδρομίας σε ζευγάρια.',
        '45-minute sub-max treadmill & erg baseline test': 'Υπομέγιστη δοκιμή βάσης 45 λεπτών σε διάδρομο & εργόμετρο',
        'Small-batch roasted bone and kelp broths, alkaline spring-water noodles cut each morning, and charcoal-seared izakaya skewers served across fourteen counter seats.': 'Ζωμοί από ψημένα κόκαλα και φύκια μικρών παρτίδων, αλκαλικά ζυμαρικά πηγής κομμένα κάθε πρωί και ψητά σουβλάκια ιζακάγια στα κάρβουνα σε δεκατέσσερις θέσεις πάγκου.',
        'ENTIU-GASTRO-003 Reference Demo. Illustrative ramen & izakaya concept.': 'Επίδειξη Αναφοράς ENTIU-GASTRO-003. Ενδεικτική ιδέα ράμεν & ιζακάγια.',
        'ENTIU 4.0 Reference Demo (ENTIU-HOTEL-003) — The Mercer Quarter Hotel (Sample). Illustrative urban boutique hotel.': 'Επίδειξη Αναφοράς ENTIU 4.0 (ENTIU-HOTEL-003) — The Mercer Quarter Hotel (Sample). Ενδεικτικό αστικό μπουτίκ ξενοδοχείο.',
        'South-west arched windows with teak stereo credenza.': 'Νοτιοδυτικά τοξωτά παράθυρα με στερεοφωνικό μπουφέ από ξύλο τικ.',
        'Illustrative urban boutique design hotel. All rates, exhibition dates, and concierge notes are sample data.': 'Ενδεικτικό αστικό μπουτίκ ντιζάιν ξενοδοχείο. Όλες οι τιμές, οι ημερομηνίες εκθέσεων και οι σημειώσεις θυρωρείου είναι ενδεικτικά δεδομένα.',
        'Concealed valve plumbing, tanked stone wetrooms, and bespoke brassware specification from our Clerkenwell studio. Sample reference demo.': 'Εντοιχισμένες βαλβίδες υδραυλικών, στεγανοποιημένα πέτρινα μπάνια δαπέδου και εξατομικευμένα ορειχάλκινα είδη από το στούντιό μας στο Clerkenwell. Ενδεικτικό δείγμα αναφοράς.',
        '210 Industrial Parkway, Austin, TX': '210 Industrial Parkway, Όστιν, Τέξας',
        '2.4 kWp array with 10 kWh heated LFP bank for off-grid retreats, glamping cabins, and forestry workshops.': 'Συστοιχία 2.4 kWp με θερμαινόμενη συστοιχία LFP 10 kWh για αυτόνομα καταφύγια εκτός δικτύου, καμπίνες glamping και δασοκομικά εργαστήρια.',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Εξατομικευμένοι ετήσιοι εμβολιασμοί, αντιπαρασιτική προστασία, αιματολογικοί έλεγχοι ηλικιωμένων ζώων και τοποθέτηση μικροτσίπ.',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Πόρτλαντ, OR',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Εποξειδική σφράγιση έξι σταδίων, μασκάρισμα διακοσμητικής γραμμής αμαξώματος (coachline) και επαναχρωμίωση προφυλακτήρων ορείχαλκου και χάλυβα τριπλής επιμετάλλωσης.',
        'Dialled twice daily for balanced sweetness across ristretto, flat white, and iced oat cortado orders.': 'Ρυθμίζεται δύο φορές ημερησίως για ισορροπημένη γλυκύτητα σε παραγγελίες ristretto, flat white και παγωμένου cortado βρώμης.',
        'Submit a': 'Υποβολή',
        'Chair Request': 'αιτήματος καρέκλας',
        'Senior': 'Ανώτερος',
        'Specializes in seamless dimensional balayage, cool brunette correction, and gloss chemistry.': 'Εξειδικεύεται στο αρμονικό πολυδιάστατο balayage, τη διόρθωση ψυχρού καστανού και τη χημεία λάμψης.',
        'Exploratory / Plot Search': 'Διερευνητική / Αναζήτηση οικοπέδου',
        'EC1V / Manchester NQ': 'EC1V / Μάντσεστερ NQ',
        'All-inclusive orthodontic pricing with 0% monthly plans.': 'Ορθοδοντικές τιμές όλα περιλαμβανόμενα με άτοκα μηνιαία προγράμματα 0%.',
        'Certified Box-Truss & Hoist Plots': 'Πιστοποιημένα σχέδια Box-Truss & ανυψωτικών',
        'CAD Plot': 'Σχέδιο CAD',
        'Speaker mic checks, slide deck ingest, and cue-to-cue showcaller run-through.': 'Έλεγχοι μικροφώνων ομιλητών, παραλαβή παρουσιάσεων και τεχνική πρόβα από cue-to-cue με τον υπεύθυνο σκηνής.',
        'Are CAD rigging plots stamped for union/convention halls?': 'Είναι τα σχέδια ανάρτησης (rigging) CAD σφραγισμένα για αίθουσες συνδικάτων και συνεδρίων;',
        'Bespoke floral runners, pin-spotted table numbers, and discreet auctioneer audio reinforcement.': 'Εξατομικευμένες ανθοσυνθέσεις τραπεζιών, σημειακά φωτισμένοι αριθμοί τραπεζιών και διακριτική ηχητική ενίσχυση δημοπράτη.',
        'Adjust daily top sets around sleep and recovery without abandoning the cycle.': 'Προσαρμόστε τα καθημερινά βαριά σετ γύρω από τον ύπνο και την αποκατάσταση χωρίς να εγκαταλείψετε τον κύκλο.',
        'RPE-regulated singles, paused bench commands, and meet-day attempt selection coached on calibrated competition combo racks.': 'Μονές επαναλήψεις ρυθμιζόμενες με RPE, εντολές πάγκου με παύση και επιλογή προσπαθειών αγώνα σε βαθμονομημένους αγωνιστικούς σκελετούς.',
        'Upper Hypertrophy & Press': 'Υπερτροφία Άνω Μέρους & Πιέσεις',
        'All Floor Coaches': 'Όλοι οι προπονητές δαπέδου',
        '8-minute progressive mobility and easy treadmill or erg spin-up.': 'Προοδευτική κινητικότητα 8 λεπτών και ήπια προθέρμανση σε διάδρομο ή εργόμετρο.',
        'Bone marrow jus, rosemary pommes Anna, charred greens.': 'Σάλτσα μεδουλιού, πατάτες Anna με δεντρολίβανο, ψητά χόρτα.',
        'Eighteen-Hour Stocks & Aged Tare': 'Ζωμοί δεκαοκτώ ωρών & παλαιωμένο tare',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Το shio tare ξεκουράζεται σε εφυαλωμένα πήλινα δοχεία για 14 ημέρες με αποξηραμένα χτένια και θαλασσινό αλάτι. Πληροφορίες πάγκου (Δείγμα): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Κάθε μερίδα βράζεται κατά παραγγελία και τινάζεται δυνατά για να στεγνώσει, ώστε το περίσσιο άμυλο να μην αραιώνει ποτέ το tare.',
        'Pork broth + tare': 'Χοιρινός ζωμός + σάλτσα tare',
        'Re Alderney Maritime': 'Υπόθεση Alderney Maritime',
        'Hydrotreated vegetable oil fueling available for contracted port-to-DC lanes with quarterly CO2e statements.': 'Διατίθεται καύσιμο υδροεπεξεργασμένου φυτικού ελαίου για συμβεβλημένες διαδρομές από λιμάνι προς κέντρο διανομής (DC) με τριμηνιαίες δηλώσεις CO2e.',
        'RIBA / AIA Award Dossier': 'Φάκελος Βραβείων RIBA / AIA',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Μπαθ',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': 'Τοποθέτηση με σεβασμό στην πολιτιστική κληρονομιά σε παλαιά αμαξοστάσια κατοικιών (coach houses) και στούντιο κήπου με θωρακισμένη υπόγεια γραμμή SWA.',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Επικεφαλής κτηνιατρική νοσηλεύτρια που συντονίζει την ανάρρωση από το χειρουργείο, τις εργαστηριακές εξετάσεις και τα ιατρεία ευεξίας ηλικιωμένων ζώων.',
        'Senior Vitality Plan': 'Πρόγραμμα ζωτικότητας ηλικιωμένων ζώων',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Βασική κάλυψη συν ετήσιος αιματολογικός έλεγχος ηλικιωμένων ζώων, ανάλυση ούρων και μέτρηση πίεσης.',
        'Senior Vitality': 'Ζωτικότητα ηλικιωμένων ζώων',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Δομημένα πρωτόκολλα εμβολιασμού, έλεγχος παρασίτων και έλεγχοι ευεξίας ηλικιωμένων ζώων προσαρμοσμένοι στους τοπικούς κινδύνους.',
        'Senior Pet (7+ yrs)': 'Ηλικιωμένο κατοικίδιο (7+ ετών)',
        'Senior Companion (7+ Years)': 'Ηλικιωμένος σύντροφος (7+ ετών)',
        'Nurse Weight & Senior Clinics': 'Ιατρεία βάρους & ηλικιωμένων ζώων από νοσηλεύτριες',
        'Senior Osteoarthritis': 'Οστεοαρθρίτιδα ηλικιωμένων ζώων',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Φιλτράρετε τα προγράμματα αποκατάστασης ανά κλινικό στόχο — από οξεία μετεγχειρητική ανάρρωση έως άνεση ηλικιωμένων ζώων.',
        'Senior & Arthritis': 'Ηλικιωμένα ζώα & Αρθρίτιδα',
        'Senior Joint Comfort Plan': 'Πρόγραμμα Άνεσης Αρθρώσεων για Ηλικιωμένα Ζώα',
        'Feline & Senior Mobility': 'Κινητικότητα γατών & ηλικιωμένων ζώων',
        'Albion Express Haulage (Sample) moves quarter, half, and full UK/Euro pallets through nightly hub-and-spoke sortation with automated forklift bay turnaround.': 'Η Albion Express Haulage (Δείγμα) μεταφέρει παλέτες τετάρτου, μισού και πλήρους φορτίου UK/Euro μέσω νυχτερινής διαλογής ακτινωτού δικτύου με αυτοματοποιημένη εναλλαγή αποβαθρών περονοφόρων.',
        'Trace-and-access leak isolation, soldered 15mm–54mm copper replacements, and lagging against frost damage.': 'Απομόνωση διαρροής με ιχνηλάτηση και πρόσβαση, συγκολλημένες αντικαταστάσεις χαλκού 15mm–54mm και μόνωση έναντι ζημιάς από παγετό.',
        'AC Port & Seal Service': 'Συντήρηση θύρας φόρτισης & στεγανοποίησης AC',
        'Spatial moodboard and preliminary rig plot': 'Χωρικό moodboard και προκαταρκτικό σχέδιο ανάρτησης (rig plot)',
        'Ten three-minute rounds alternating structured jab-cross-hook drills with core and sled recovery.': 'Δέκα τρίλεπτοι γύροι με εναλλαγή δομημένων συνδυασμών ντιρέκτ, κρος και κροσέ με ασκήσεις κορμού και έλκηθρου αποκατάστασης.',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Οι χύτρες ζωμού μας σιγοβράζουν όλη τη νύχτα στους 96 °C για διαυγείς ζωμούς chintan και βράζουν στους 102 °C για κρεμώδη μπολ paitan. Το shio tare με θαλασσινό αλάτι και η σάλτσα shoyu παλαιωμένη σε κέδρο αναμειγνύονται κατά παραγγελία σε ζεσταμένα κεραμικά μπολ.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Οι χύτρες ζωμού κλείνουν 20 λεπτά πριν από το τελευταίο κουδούνι ή όταν εξαντληθεί η διάθεση των 40 μπολ των μεσανύχτων. Καλέστε στον πάγκο μας (Δείγμα): +1 555-0188.',
    },
    'es': {
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Refuerzos anuales personalizados, protección antiparasitaria, análisis de sangre para mascotas mayores y microchip.',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': 'Programas estructurados de acondicionamiento post-TPLO, IVDD y osteoartritis en mascotas mayores.',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Sellado epóxico de seis etapas, enmascarado de fileteado lateral (coach-line) y recromado de parachoques de acero y latón de triple revestimiento.',
        '01 · AC Fleet Baseline Audit': '01 · Auditoría de referencia de flota de CA (AC)',
        'Exploratory / Plot Search': 'Búsqueda exploratoria / de parcela',
        'Certified Box-Truss & Hoist Plots': 'Planos certificados de truss y polipastos',
        'Rig Plot & Gear Spec': 'Plano de montaje y especificaciones de equipo',
        'Practical guidance and transparent': 'Orientación práctica y',
        'annual fee tiers': 'niveles transparentes de tarifas anuales',
        'Upper Hypertrophy & Press': 'Hipertrofia superior y press',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'Caldos de 18 horas y salsa tare: Kurohana Ramen Bar (muestra)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Demostración de referencia ENTIU 4.0 (ENTIU-GASTRO-003): caldos de 18 horas y salsa tare (muestra).',
        'Eighteen-Hour Stocks & Aged Tare': 'Fondos de dieciocho horas y salsa tare añejada',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'El shio tare reposa en tinajas de gres vidriado durante 14 días con vieiras secas y sal marina curada al sol antes de servir. Consultas en barra (Muestra): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Cada ración se cuece al momento y se escurre con vigor para que el exceso de almidón nunca diluya la salsa tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Las marmitas de caldo cierran 20 minutos antes de la última campanada o cuando se agota la asignación de medianoche de 40 tazones. Llame a barra (muestra): +1 555-0188.',
        'Pork broth + tare': 'Caldo de cerdo + salsa tare',
        'Book a stonework & plumbing': 'Reservar un recorrido de',
        'walkthrough': 'albañilería y fontanería',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Submit a commercial': 'Enviar una solicitud',
        'engineering RFP': 'comercial de RFP de ingeniería',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Enfermera veterinaria jefe que coordina la recuperación quirúrgica, el laboratorio y las clínicas de bienestar para mascotas mayores.',
        'Senior Vitality Plan': 'Plan de vitalidad para mascotas mayores',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Cobertura básica más análisis de sangre anual para mascotas mayores, análisis de orina y control de presión arterial.',
        'Senior Vitality': 'Vitalidad para mascotas mayores',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocolos estructurados de vacunación, detección de parásitos y controles de bienestar para mascotas mayores adaptados a los riesgos locales.',
        'Nurse Weight & Senior Clinics': 'Clínicas de control de peso y mascotas mayores',
        'Senior Osteoarthritis': 'Osteoartritis en mascotas mayores',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Filtre nuestros programas de rehabilitación por objetivo clínico, desde la recuperación quirúrgica aguda hasta el confort de las mascotas mayores.',
        'Senior & Arthritis': 'Mascotas mayores y artritis',
        'Senior Joint Comfort Plan': 'Plan de Confort Articular para Mascotas Mayores',
        'Modular stage risers and flown lighting plots engineered to flip from daytime conference to evening gala in 90 minutes.': 'Tarimas modulares de escenario y planos de iluminación suspendida diseñados para pasar de conferencia diurna a gala nocturna en 90 minutos.',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Nuestras marmitas de caldo cuecen durante la noche a 96 °C para caldos chintan claros y hierven a 102 °C para cuencos de paitan emulsionado. El shio tare de sal marina y el shoyu añejado en cedro se mezclan al momento en cuencos de cerámica templados.',
        'Tare Salt & Dashi Aging Specs': 'Especificaciones de maduración de sal tare y dashi',
    },
    'es-mx': {
        'Sandalwood soaps, badger brushes & bay rum.': 'Jabones de sándalo, brochas de tejón y tónico bay rum.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'Trabajo graduado de nuca, equilibrio de coronilla y rasurado de cuello con espuma tibia terminado con tónico bay rum.',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Refuerzos anuales personalizados, protección antiparasitaria, análisis de sangre para mascotas mayores y apoyo con microchip.',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': 'Programas estructurados de acondicionamiento post-TPLO, IVDD y osteoartritis en mascotas mayores.',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Sellado epóxico de seis etapas, enmascarado de fileteado lateral (coach-line) y recromado de defensas de acero y latón de triple chapa.',
        '01 · AC Fleet Baseline Audit': '01 · Auditoría de referencia de flota de CA (AC)',
        'Exploratory / Plot Search': 'Búsqueda exploratoria / de parcela',
        'Certified Box-Truss & Hoist Plots': 'Planos certificados de truss y polipastos',
        'Rig Plot & Gear Spec': 'Plano de montaje y especificaciones de equipo',
        'Practical guidance and transparent': 'Orientación práctica y',
        'annual fee tiers': 'niveles transparentes de tarifas anuales',
        'Upper Hypertrophy & Press': 'Hipertrofia superior y press',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'Caldos de 18 horas y salsa tare: Kurohana Ramen Bar (muestra)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Demostración de referencia ENTIU 4.0 (ENTIU-GASTRO-003): caldos de 18 horas y salsa tare (muestra).',
        'Eighteen-Hour Stocks & Aged Tare': 'Fondos de dieciocho horas y salsa tare añejada',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'El shio tare reposa en tinajas de gres vidriado durante 14 días con callos de hacha secos y sal marina curada al sol antes de servir. Consultas en barra (Muestra): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Cada porción se cuece al momento y se sacude con vigor para que el exceso de almidón nunca diluya la salsa tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Las ollas de caldo cierran 20 minutos antes de la última campana o cuando se agota la asignación de medianoche de 40 tazones. Llame a barra (muestra): +1 555-0188.',
        'Pork broth + tare': 'Caldo de cerdo + salsa tare',
        'Book a stonework & plumbing': 'Reservar un recorrido de',
        'walkthrough': 'albañilería y plomería',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Submit a commercial': 'Enviar una solicitud',
        'engineering RFP': 'comercial de RFP de ingeniería',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Enfermera veterinaria jefe que coordina la recuperación quirúrgica, el laboratorio y las clínicas de bienestar para mascotas mayores.',
        'Senior Vitality Plan': 'Plan de vitalidad para mascotas mayores',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Cobertura básica más análisis de sangre anual para mascotas mayores, examen de orina y control de presión arterial.',
        'Senior Vitality': 'Vitalidad para mascotas mayores',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocolos estructurados de vacunación, detección de parásitos y controles de bienestar para mascotas mayores adaptados a los riesgos locales.',
        'Nurse Weight & Senior Clinics': 'Clínicas de control de peso y mascotas mayores',
        'Senior Osteoarthritis': 'Osteoartritis en mascotas mayores',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Filtre nuestros programas de rehabilitación por objetivo clínico, desde recuperación quirúrgica aguda hasta comodidad para mascotas mayores.',
        'Senior & Arthritis': 'Mascotas mayores y artritis',
        'Senior Joint Comfort Plan': 'Plan de Confort Articular para Mascotas Mayores',
        'Modular stage risers and flown lighting plots engineered to flip from daytime conference to evening gala in 90 minutes.': 'Tarimas modulares de escenario y planos de iluminación suspendida diseñados para pasar de conferencia diurna a gala nocturna en 90 minutos.',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Nuestras ollas de caldo cuecen durante la noche a 96 °C para caldos chintan claros y hierven a 102 °C para tazones de paitan emulsionado. El shio tare de sal marina y el shoyu añejado en cedro se mezclan al momento en tazones de cerámica tibios.',
        'Tare Salt & Dashi Aging Specs': 'Especificaciones de maduración de sal tare y dashi',
    },
    'fi': {
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Räätälöidyt vuotuiset tehosterokotukset, loistorjunta, ikääntyvien lemmikkien veripaneelit ja mikrosirutustuki.',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': 'Jäsennellyt kuntoutusohjelmat TPLO-leikkauksen, IVDD:n ja ikääntyvien eläinten nivelrikon hoitoon.',
        'Commercial': 'Kaupallinen',
        'Submit a': 'Lähetä',
        'Chair Request': 'tuolivarauspyyntö',
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'Pihkapitoisista sydänlehtikuusijulkisivuista vaaleisiin ulokkeisiin saarniportaisiin – jokainen studioindeksimme pinta on valittu nolla-VOC-sisäilman ja tyylikkään säänkestävyyden perusteella.',
        'Certified Box-Truss & Hoist Plots': 'Sertifioidut box-truss- ja nostinsuunnitelmat',
        'Are CAD rigging plots stamped for union/convention halls?': 'Ovatko CAD-ripustuspiirustukset leimattu ammattiliitto- ja kongressisaleja varten?',
        'Upper Hypertrophy & Press': 'Ylävartalon hypertrofia ja punnerrus',
        'Eighteen-Hour Stocks & Aged Tare': 'Kahdeksantoista tunnin liemet ja kypsytetty tare-kastike',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Liemipadamme hautuvat yön yli 96 °C:ssa kirkkaalle chintan-liemelle ja poreilevat 102 °C:ssa emulgoiduille paitan-kulhoille. Merisuolainen shio tare ja setripuussa kypsytetty shoyu sekoitetaan tilauksesta lämmitettyihin keraamisiin kulhoihin.',
        'Tare Salt & Dashi Aging Specs': 'Tare-suolan ja dashin kypsytystiedot',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare lepää lasitetuissa kivitavara-astioissa 14 päivää kuivattujen kampasimpukoiden ja aurinkokuivatun merisuolan kanssa ennen tarjoilua. Tiskitiedustelut (näyte): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Jokainen annos keitetään tilauksesta ja ravistetaan voimakkaasti kuivaksi, jottei ylimääräinen tärkkelys koskaan laimenna tare-kastiketta.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Liemipadat suljetaan 20 minuuttia ennen viimeistä kelloa tai kun keskiyön 40 kulhon erä myydään loppuun. Soita tiskille (näyte): +1 555-0188.',
        'Pork broth + tare': 'Porsaanliemi + tare-kastike',
        'Euro-6 / ULEZ': 'Euro-6 / ULEZ',
        'Hydrotreated vegetable oil fueling available for contracted port-to-DC lanes with quarterly CO2e statements.': 'Vetykäsiteltyä kasviöljyä saatavilla sopimuspohjaisille satamasta jakelukeskukseen (DC) -reiteille neljännesvuosittaisin CO2e-raportein.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Johtava eläintenhoitaja, joka koordinoi leikkauksesta toipumista, laboratoriotöitä ja ikääntyvien lemmikkien hyvinvointiklinikoita.',
        'Senior Vitality Plan': 'Ikääntyvän lemmikin elinvoimaohjelma',
        'Senior Vitality': 'Ikääntyvän lemmikin elinvoima',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Strukturoidut rokotusprotokollat, loisseulonta ja ikääntyvien lemmikkien terveystarkastukset paikallisiin ulkoilmariskeihin räätälöityinä.',
        'Nurse Weight & Senior Clinics': 'Hoitajien paino- ja seniorilemmikkiklinikat',
        'Senior Osteoarthritis': 'Ikääntyvien lemmikkien nivelrikko',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Suodata kuntoutusohjelmamme kliinisen tavoitteen mukaan – akuutista leikkaustoipumisesta ikääntyvän lemmikin mukavuuteen.',
        'Senior & Arthritis': 'Ikääntyvät lemmikit ja niveltulehdus',
        'Senior Joint Comfort Plan': 'Ikääntyvän lemmikin nivelmukavuussuunnitelma',
        'Feline & Senior Mobility': 'Kissojen ja ikääntyvien lemmikkien liikkuvuus',
    },
    'fr': {
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Scellement époxy en six étapes, masquage des filets de carrosserie (coachline) et rechromage triple couche des pare-chocs en laiton et acier.',
        'Reserve &': 'Réserver et',
        'Certified Box-Truss & Hoist Plots': 'Plans certifiés de ponts et palans',
        'Are CAD rigging plots stamped for union/convention halls?': 'Les plans de montage CAO sont-ils estampillés pour les salles syndicales et de congrès ?',
        'Rig Plot & Gear Spec': "Plan d'accroche et fiche technique",
        'Upper Hypertrophy & Press': 'Hypertrophie du haut du corps et développé',
        'All Floor Coaches': 'Tous les coachs de salle',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Les marmites ferment 20 minutes avant le dernier service ou lorsque les 40 bols de minuit sont épuisés. Appelez le comptoir (exemple) : +1 555-0188.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWc + 7,4 kW VE · Bath',
        'Submit a commercial': 'Soumettre un',
        'engineering RFP': "appel d'offres d'ingénierie commerciale",
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Infirmière vétérinaire en chef coordonnant le réveil chirurgical, les analyses de laboratoire et les consultations pour animaux âgés.',
        'Senior Vitality Plan': 'Plan Vitalité Animaux Seniors',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocoles de vaccination structurés, dépistage des parasites et bilans de santé pour animaux âgés adaptés aux risques locaux.',
        'Nurse Weight & Senior Clinics': 'Consultations poids et animaux seniors',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Filtrez nos programmes de rééducation par objectif clinique — de la récupération postopératoire aiguë au confort des animaux âgés.',
        'Senior & Arthritis': 'Animaux seniors et arthrite',
        'Senior Joint Comfort Plan': 'Plan Confort Articulaire Animaux Seniors',
        'Every patient is tracked with thigh circumference, joint goniometry, and gait symmetry notes shared back to the referring DVM.': 'Chaque patient est suivi avec des mesures de tour de cuisse, de goniométrie articulaire et de symétrie de la marche partagées avec le vétérinaire référent (DVM).',
        'Feline & Senior Mobility': 'Mobilité féline et animaux seniors',
        'Sandalwood soaps, badger brushes & bay rum.': 'Savons au santal, blaireaux et bay rum.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'Dégradé soigné de la nuque, équilibre de la couronne et rasage du cou à la mousse chaude suivi d’un tonique au bay rum.',
        'Modular stage risers and flown lighting plots engineered to flip from daytime conference to evening gala in 90 minutes.': 'Podiums scéniques modulaires et plans d’éclairage suspendus conçus pour passer d’une conférence de jour à un gala en soirée en 90 minutes.',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Nos marmites à bouillon mijotent toute la nuit à 96 °C pour les bouillons chintan limpides et bouillent à gros bouillons à 102 °C pour les bols de paitan émulsionné. Le shio tare au sel marin et le shoyu vieilli en cèdre sont assemblés à la commande dans des bols en céramique chauffés.',
    },
    'fr-ca': {
        '12 months post AP end': '12 mois après la fin de la période comptable (AP)',
        'e.g. BS8 4TH': 'p. ex. BS8 4TH',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Scellement époxy en six étapes, masquage des filets de carrosserie (coachline) et rechromage triple couche des pare-chocs en laiton et acier.',
        'Certified Box-Truss & Hoist Plots': 'Plans certifiés de ponts et palans',
        'Are CAD rigging plots stamped for union/convention halls?': 'Les plans de gréement CAO sont-ils estampillés pour les salles syndicales et de congrès ?',
        'Rig Plot & Gear Spec': 'Plan de gréement et fiche technique',
        'Upper Hypertrophy & Press': 'Hypertrophie du haut du corps et développé',
        'All Floor Coaches': 'Tous les entraîneurs de salle',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Les marmites ferment 20 minutes avant le dernier service ou lorsque les 40 bols de minuit sont épuisés. Appelez le comptoir (exemple) : +1 555-0188.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWc + 7,4 kW VE · Bath',
        'Submit a commercial': 'Soumettre un',
        'engineering RFP': "appel d'offres d'ingénierie commerciale",
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Infirmière vétérinaire en chef coordonnant le réveil chirurgical, les analyses de laboratoire et les cliniques pour animaux âgés.',
        'Senior Vitality Plan': 'Programme Vitalité pour animaux âgés',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocoles de vaccination structurés, dépistage des parasites et bilans de santé pour animaux âgés adaptés aux risques locaux.',
        'Senior Companion (7+ Years)': 'Compagnon animal âgé (7 ans et plus)',
        'Nurse Weight & Senior Clinics': "Cliniques de poids et d'animaux âgés",
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Filtrez nos programmes de réadaptation par objectif clinique — de la récupération postopératoire aiguë au confort des animaux âgés.',
        'Senior & Arthritis': 'Animaux âgés et arthrite',
        'Senior Joint Comfort Plan': 'Programme Confort Articulaire pour animaux âgés',
        'Every patient is tracked with thigh circumference, joint goniometry, and gait symmetry notes shared back to the referring DVM.': 'Chaque patient est suivi avec des mesures de tour de cuisse, de goniométrie articulaire et de symétrie de la marche partagées avec le vétérinaire référent (DVM).',
        'Feline & Senior Mobility': 'Mobilité féline et animaux âgés',
        'Sandalwood soaps, badger brushes & bay rum.': 'Savons au bois de santal, blaireaux et bay rum.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'Dégradé soigné de la nuque, équilibre de la couronne et rasage du cou à la mousse chaude suivi d’un tonique au bay rum.',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Rappels annuels sur mesure, protection antiparasitaire, bilans sanguins pour animaux âgés et micropuçage.',
        'Modular stage risers and flown lighting plots engineered to flip from daytime conference to evening gala in 90 minutes.': 'Podiums scéniques modulaires et plans d’éclairage suspendus conçus pour passer d’une conférence de jour à un gala en soirée en 90 minutes.',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Nos marmites à bouillon mijotent toute la nuit à 96 °C pour les bouillons chintan limpides et bouillent à gros bouillons à 102 °C pour les bols de paitan émulsionné. Le shio tare au sel marin et le shoyu vieilli en cèdre sont assemblés à la commande dans des bols en céramique chauffés.',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Couverture de base plus bilan sanguin annuel pour animaux âgés, analyse d’urine et contrôle de la tension artérielle.',
    },
    'he': {
        'Crisp craquelin choux piped with roasted chestnut and espresso crème ($7.50).': 'פחזנית קרקלין פריכה ממולאת קרם ערמונים קלויים ואספרסו ($7.50).',
        'Sandalwood soaps, badger brushes & bay rum.': 'סבוני אלגום, מברשות גילוח משיער גירית ואפטרשייב ביי רום.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'עבודת עורף מדורגת, איזון קודקוד וגילוח צוואר בקצף חם בסיומת טוניק ביי רום.',
        'Request a Soho': 'בקשו הזמנת כיסא',
        'chair reservation': 'בסוהו',
        'Lock a quick': 'שריינו במהירות',
        'Signature': 'סדרת הדגל:',
        'lounge ceremonies': 'טקסי הטרקלין',
        'Arrange a': 'תאמו',
        'BS 5975 Temporary Works': 'תקן BS 5975 לעבודות זמניות',
        'REF: SPOTMATIC SP II · 50MM TESSAR': 'סימוכין: SPOTMATIC SP II · 50MM TESSAR',
        'Commercial & Domestic Condensing Plant Diagnostics': 'אבחון מערכות עיבוי מסחריות וביתיות',
        'Kaldor Hydronics (Sample) designs and commissions room-by-room underfloor heating loops, hydraulic separation buffers, and weather-compensated heat pump plant across Yorkshire and the North.': 'חברת Kaldor Hydronics (דוגמה) מתכננת ומבצעת מעגלי חימום תת-רצפתי לכל חדר, מיכלי הפרדה הידראוליים ומערכות משאבות חום מותאמות מזג אוויר ברחבי יורקשייר והצפון.',
        'Replacing high-temperature steel radiators with a 12-port stainless manifold and weather-compensated air-source plant achieved a seasonal COP of 4.1 across winter quarters.': 'החלפת רדיאטורי פלדה בטמפרטורה גבוהה בסעפת נירוסטה בת 12 יציאות ובמערכת משאבת חום אוויר-מים מותאמת מזג אוויר השיגה מקדם יעילות עונתי (COP) של 4.1 בחודשי החורף.',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'חיסוני דחף שנתיים מותאמים, הגנה מטפילים, בדיקות דם לחיות מחמד מבוגרות ותמיכה בשבב אלקטרוני.',
        'Senior Pets (7+ yrs):': 'חיות מחמד מבוגרות (גיל 7+):',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': 'תוכניות שיקום מובנות לאחר TPLO, פריצת דיסק (IVDD) ודלקת מפרקים בחיות מחמד מבוגרות.',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'איטום אפוקסי בן שישה שלבים, מיסוך פסי העיטור (coach-line) וציפוי כרום משולש מחדש לפגושי פליז ופלדה.',
        'Submit a': 'שלח',
        'Chair Request': 'בקשה לכיסא',
        'Exploratory / Plot Search': 'חיפוש גישוש / איתור מגרש',
        'Request Plot Feasibility →': 'בקש היתכנות מגרש ←',
        'Certified Box-Truss & Hoist Plots': 'תוכניות מאושרות למסבכים ומנופי במה',
        'CAD Plot': 'שרטוט CAD',
        'Are CAD rigging plots stamped for union/convention halls?': 'האם שרטוטי התלייה (rigging) ב-CAD חתומים עבור אולמות איגודים וכנסים?',
        'Rig Plot & Gear Spec': 'שרטוט תלייה ומפרט ציוד',
        'Upper Hypertrophy & Press': 'היפרטרופיה פלג גוף עליון ולחיצות',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 הדגמת ייחוס (ENTIU-GASTRO-003) — ציר 18 שעות ורוטב טארה (דוגמה).',
        'Eighteen-Hour Stocks & Aged Tare': 'ציר מרק של שמונה עשרה שעות ורוטב טארה מיושן',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'שיו טארה נח בכדי חרס מזוגגים במשך 14 יום עם צדפות מיובשות ומלח ים מיובש בשמש לפני ההגשה. פניות לדלפק (דוגמה): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'כל מנה מבושלת לפי הזמנה ומנוערת היטב לייבוש כך שעודפי עמילן לעולם לא ידללו את רוטב הטארה.',
        'Showing all 3 illustrative pipework & plant installations.': 'מציג את כל 3 התקנות הצנרת והמערכות התרמיות להמחשה.',
        'Heat Pump Plant Pair': 'צמד מערכות משאבות חום',
        '7.3 kWp + 7.4 kW EV · Bath': "7.3 kWp + 7.4 kW טעינת EV · באת'",
        'Submit a commercial': 'שלח בקשת הצעת מחיר',
        'engineering RFP': 'להנדסה מסחרית (RFP)',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'אחות וטרינרית ראשית המתאמת התאוששות מניתוח, בדיקות מעבדה ומרפאות בריאות לחיות מחמד מבוגרות.',
        'Senior Vitality Plan': 'תוכנית חיוניות לחיות מחמד מבוגרות',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'כיסוי בסיסי בתוספת בדיקת דם שנתית לחיות מחמד מבוגרות, בדיקת שתן ומדידת לחץ דם.',
        'Senior Vitality': 'חיוניות לחיות מחמד מבוגרות',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'פרוטוקולי חיסונים מובנים, סקירת טפילים ובדיקות בריאות לחיות מחמד מבוגרות המותאמות לסיכונים בחוץ.',
        'Senior Companion (7+ Years)': 'חיית מחמד מבוגרת (7+ שנים)',
        'Nurse Weight & Senior Clinics': 'מרפאות משקל וחיות מחמד מבוגרות',
        'Senior Osteoarthritis': 'דלקת מפרקים בחיות מחמד מבוגרות',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'סננו את תוכניות השיקום לפי מטרה קלינית — מהתאוששות ניתוחית חריפה ועד נוחות לחיות מחמד מבוגרות.',
        'Senior & Arthritis': 'חיות מבוגרות ודלקת פרקים',
        'Senior Joint Comfort Plan': 'תוכנית נוחות מפרקים לחיות מחמד מבוגרות',
        'Feline & Senior Mobility': 'ניידות לחתולים ולחיות מחמד מבוגרות',
        'AC Port & Seal Service': 'שירות שקע טעינה ואטמים AC',
        'Yes. Vectorworks weight-load plots and electrical schematics are delivered 21 days prior to load-in.': 'כן. תוכניות עומס משקל ב-Vectorworks וסכמות חשמליות מסופקות 21 יום לפני ההקמה.',
        'Spatial moodboard and preliminary rig plot': 'לוח השראה מרחבי ותוכנית תלייה ראשונית',
        'Yes. Our dual-cue lighting plot shifts from crisp 4000K press illumination to 2700K evening warmth in one cue.': 'כן. תוכנית התאורה הכפולה שלנו עוברת מתאורת עיתונות חדה של 4000K לחמימות ערב של 2700K באות אחד.',
        'Full Expensing (Plant)': 'ניכוי הוצאות מלא (ציוד ומכונות)',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'סירי הציר שלנו מתבשלים לילה שלם ב-96 °C למרקי צ׳ינטן צלולים וברתיחה של 102 °C לקערות פייטן קטיפתיות. שיו טארה ממלח ים ורוטב שויו מיושן בארז מעורבבים לפי הזמנה בקערות קרמיקה מחוממות.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'סירי הציר נסגרים 20 דקות לפני הצלצול האחרון או כשהקצאת 40 הקערות של חצות אוזלת. התקשרו לדלפק (דוגמה): +1 555-0188.',
    },
    'hi': {
        'Request a Soho': 'सोहो चेयर आरक्षण',
        'chair reservation': 'का अनुरोध करें',
        'Signature': 'विशेष',
        'Joinery & Cantilever Treads': 'जॉइनरी और कैंटीलेवर सीढ़ी के पायदान',
        'From heavy-duty skeletal container chassis to regional box-van distribution, our dispatch coordinators pre-book port VBS slots before vessel arrival to eliminate quay demurrage.': 'हेवी-ड्यूटी स्केलेटल कंटेनर चेसिस से लेकर क्षेत्रीय बॉक्स-वैन वितरण तक, हमारे प्रेषण समन्वयक घाट विलंब शुल्क (डेमरेज) समाप्त करने के लिए जहाज़ के आगमन से पहले ही पोर्ट VBS स्लॉट प्री-बुक करते हैं।',
        'e.g. BS8 4TH': 'उदा. BS8 4TH',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'अनुकूलित वार्षिक बूस्टर, परजीवी सुरक्षा, वृद्ध पालतू पशुओं के रक्त पैनल और माइक्रोचिपिंग सहायता।',
        'Senior Pets (7+ yrs):': 'वृद्ध पालतू पशु (7+ वर्ष):',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': 'संरचित पोस्ट-TPLO, IVDD और वृद्ध पालतू पशुओं में ऑस्टियोआर्थराइटिस कंडीशनिंग कार्यक्रम।',
        'Submit a': 'प्रस्तुत करें:',
        'Chair Request': 'चेयर बुकिंग अनुरोध',
        'Reserve &': 'आरक्षित करें और',
        'Exploratory / Plot Search': 'खोजपूर्ण / भूखंड खोज',
        'Stair treads, sills & cabinetry': 'सीढ़ियों के पायदान, चौखट और कैबिनेटरी',
        'Dr. Liam Novak, BDS MOrth': 'डॉ. लियाम नोवाक, BDS MOrth',
        'Architectural & Plot Specifications': 'वास्तुकला एवं भूखंड विशिष्टताएँ',
        'Are CAD rigging plots stamped for union/convention halls?': 'क्या यूनियन/कन्वेंशन हॉल के लिए CAD रिगिंग प्लान स्टाम्प किए गए हैं?',
        'Upper Hypertrophy & Press': 'ऊपरी शरीर हाइपरट्रॉफी और पुश व्यायाम',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 संदर्भ डेमो (ENTIU-GASTRO-003) — 18 घंटे का शोरबा और तारे सॉस (नमूना)।',
        'Eighteen-Hour Stocks & Aged Tare': 'अठारह घंटे का शोरबा और परिपक्व तारे सॉस',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'प्रत्येक भाग ऑर्डर पर पकाया जाता है और ज़ोर से झटक कर सुखाया जाता है ताकि अतिरिक्त स्टार्च कभी भी तारे सॉस को पतला न करे।',
        '140 Bishopsgate, EC2N 4BA (Sample)': '140 बिशप्सगेट, EC2N 4BA (नमूना)',
        'Unit 4, Clerkenwell Workshops, London EC1R 0AT (Sample) · +44 20 7946 0182': 'यूनिट 4, क्लर्कनवेल वर्कशॉप्स, लंदन EC1R 0AT (नमूना) · +44 20 7946 0182',
        'Completed': 'पूर्ण',
        '7.3 kWp + 7.4 kW EV · Bath': '7.3 kWp + 7.4 kW ईवी · बाथ',
        'Submit a commercial': 'व्यावसायिक इंजीनियरिंग RFP',
        'engineering RFP': 'प्रस्तुत करें',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'मुख्य पशु चिकित्सा नर्स जो शल्यचिकित्सा रिकवरी, लैब कार्य और वृद्ध पालतू पशुओं के कल्याण क्लीनिकों का समन्वय करती हैं।',
        'Senior Vitality Plan': 'वृद्ध पालतू जीवन शक्ति योजना',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'कोर कवरेज के साथ वार्षिक वृद्ध पालतू रक्त जांच, मूत्र परीक्षण और रक्तचाप जांच।',
        'Senior Vitality': 'वृद्ध पालतू जीवन शक्ति',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'स्थानीय बाहरी जोखिमों के अनुरूप संरचित टीकाकरण प्रोटोकॉल, परजीवी जांच और वृद्ध पालतू पशुओं के स्वास्थ्य परीक्षण।',
        'Senior Pet (7+ yrs)': 'वृद्ध पालतू जानवर (7+ वर्ष)',
        'Senior Companion (7+ Years)': 'वृद्ध साथी पशु (7+ वर्ष)',
        'Nurse Weight & Senior Clinics': 'नर्स वजन एवं वृद्ध पालतू क्लीनिक',
        'Senior Osteoarthritis': 'वृद्ध पालतू ऑस्टियोआर्थराइटिस',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'नैदानिक लक्ष्य के अनुसार हमारे पुनर्वास कार्यक्रमों को फ़िल्टर करें — तीव्र शल्य चिकित्सा रिकवरी से लेकर वृद्ध पालतू आराम तक।',
        'Senior & Arthritis': 'वृद्ध पालतू एवं गठिया',
        'Senior Joint Comfort Plan': 'वृद्ध पालतू जोड़ आराम योजना',
        'Feline & Senior Mobility': 'बिल्ली एवं वृद्ध पालतू गतिशीलता',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'हमारे शोरबे के बड़े बर्तन स्पष्ट चिंतान शोरबा के लिए रात भर 96 °C पर धीमी आंच पर पकते हैं और क्रीमी पाइतान कटोरे के लिए 102 °C पर उबलते हैं। समुद्री नमक का शियो तारे सॉस और देवदार में पकी शोयू को गर्म सिरेमिक कटोरे में ऑर्डर पर मिलाया जाता है।',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'शोरबे के बड़े बर्तन अंतिम घंटी से 20 मिनट पहले या आधी रात के 40 कटोरों का कोटा समाप्त होने पर बंद हो जाते हैं। हमारे काउंटर डेस्क पर कॉल करें (नमूना): +1 555-0188।',
    },
    'hu': {
        'Submit a': 'Küldjön',
        'Chair Request': 'székfoglalási kérelmet',
        'Reserve &': 'Foglalás és',
        'Senior': 'Szenior',
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'A gyantában gazdag vörösfenyő homlokzatoktól a halvány konzolos kőris lépcsőfokokig stúdióindexünk minden felületét nulla VOC beltéri levegőminőségre és elegáns patinásodásra választottuk.',
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'A szálcsiszolt rozsdamentes rudakra függesztett, konzolos, világos kőris és tölgy lépcsőfokok lehetővé teszik a napfény függőleges áthaladását a dupla belmagasságú lépcsőházakban.',
        'Stair treads, sills & cabinetry': 'Lépcsőfokok, párkányok és asztalosbútorok',
        'Certified Box-Truss & Hoist Plots': 'Minősített rácsos tartó és emelő tervek',
        'Are CAD rigging plots stamped for union/convention halls?': 'A CAD függesztési tervek le vannak bélyegezve szakszervezeti és konferenciatermekhez?',
        'Upper Hypertrophy & Press': 'Felsőtest-hipertrófia és nyomás',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18 órás alaplevek és tare szósz – Kurohana Ramen bár (minta)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 referenciademó (ENTIU-GASTRO-003) – 18 órás alaplevek és tare szósz (minta).',
        'Eighteen-Hour Stocks & Aged Tare': 'Tizennyolc órás alaplevek és érlelt tare szósz',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Alaplé-üstjeink éjszaka 96 °C-on főzik a tiszta csintan húsleveseket, és 102 °C-on forralják az emulgeált paitan tálakat. A tengeri sós shio tare és a cédrusban érlelt shoyu rendelésre, melegített kerámiatálban keveredik.',
        'Tare Salt & Dashi Aging Specs': 'Tare só & dashi érlelési specifikációk',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'A shio tare mázas kőedényekben 14 napig pihen szárított fésűkagylóval és napon szárított tengeri sóval a tálalás előtt. Pultinformáció (minta): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Minden adagot rendelésre főznek ki és erőteljesen leráznak, hogy a felesleges keményítő soha ne hígítsa fel a tare szószt.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'A levesüstök 20 perccel záróra előtt zárnak, vagy amikor elfogy az éjféli 40 tálas adag. Hívja pultunkat (minta): +1 555-0188.',
        'Pork broth + tare': 'Sertés alaplé + tare szósz',
        'Hydrotreated vegetable oil fueling available for contracted port-to-DC lanes with quarterly CO2e statements.': 'Hidrokezelt növényi olajos üzemanyag érhető el a szerződött kikötő–elosztóközpont (DC) útvonalakra negyedéves CO2e kimutatásokkal.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Vezető állatorvosi asszisztens, aki koordinálja a műtét utáni lábadozást, a labormunkát és az idős állatok klinikáit.',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Alapellátás, valamint éves idősállat-vérvizsgálat, vizeletvizsgálat és vérnyomásmérés.',
        'Nurse Weight & Senior Clinics': 'Asszisztensi súly- és idősállat-klinikák',
        'Senior Joint Comfort Plan': 'Idősállat ízületi kényelmi terv',
    },
    'id': {
        'Sandalwood soaps, badger brushes & bay rum.': 'Sabun cendana, kuas bulu musang & tonik bay rum.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'Potongan tengkuk bertingkat, keseimbangan mahkota kepala, dan cukur leher busa hangat yang diakhiri tonik bay rum.',
        'Request a Soho': 'Ajukan reservasi',
        'chair reservation': 'kursi Soho',
        'private suite concierge': 'layanan concierge suite pribadi',
        'Joinery & Cantilever Treads': 'Pertukangan & Anak Tangga Kantilever',
        'Compact Plant Rooms & Press Turnaround': 'Ruang Mesin Kompak & Penyelesaian Cepat Pers',
        'Commercial & Domestic Condensing Plant Diagnostics': 'Diagnostik Sistem Kondensasi Komersial & Domestik',
        'Kaldor Hydronics (Sample) designs and commissions room-by-room underfloor heating loops, hydraulic separation buffers, and weather-compensated heat pump plant across Yorkshire and the North.': 'Kaldor Hydronics (Contoh) merancang dan mengoperasikan loop pemanas bawah lantai per ruangan, tangki pemisah hidraulik, dan instalasi pompa panas kompensasi cuaca di Yorkshire dan wilayah Utara.',
        'Replacing high-temperature steel radiators with a 12-port stainless manifold and weather-compensated air-source plant achieved a seasonal COP of 4.1 across winter quarters.': 'Mengganti radiator baja suhu tinggi dengan manifold tahan karat 12 port dan sistem pompa panas sumber udara kompensasi cuaca mencapai COP musiman 4,1 sepanjang musim dingin.',
        'Core clinical': 'Unit utama',
        'departments': 'departemen klinis',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Penyegelan epoksi enam tahap, masking garis bodi klasik (coach-line), dan pelapisan ulang krom tiga lapis pada bemper kuningan serta baja.',
        'Submit a': 'Kirimkan',
        'Chair Request': 'Permintaan Kursi',
        'Reserve &': 'Reservasi &',
        'Certified Box-Truss & Hoist Plots': 'Rencana Rangka Box-Truss & Kerekan Bersertifikat',
        'Are CAD rigging plots stamped for union/convention halls?': 'Apakah gambar teknis rigging CAD distempel untuk aula serikat pekerja dan konvensi?',
        'Upper Hypertrophy & Press': 'Hipertrofi Tubuh Atas & Latihan Press',
        'Eighteen-Hour Stocks & Aged Tare': 'Kaldu Delapan Belas Jam & Saus Tare Matang',
        'Pork broth + tare': 'Kaldu babi + saus tare',
        'Showing all 3 illustrative pipework & plant installations.': 'Menampilkan ketiga ilustrasi instalasi perpipaan & sistem pemanas.',
        'Heat Pump Plant Pair': 'Pasangan Sistem Pompa Panas',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': 'Penempatan peka warisan budaya pada bangunan rumah kereta (coach house) dan studio taman dengan galian kabel lapis baja SWA.',
        'Submit a commercial': 'Kirimkan RFP',
        'engineering RFP': 'rekayasa komersial',
        'Comprehensive clinical': 'Layanan lengkap',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Kepala Perawat Hewan yang mengoordinasikan pemulihan operasi, laboratorium, dan klinik kesehatan hewan peliharaan lanjut usia.',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protokol vaksinasi terstruktur, pemeriksaan parasit, dan pemeriksaan kesehatan hewan peliharaan lanjut usia yang disesuaikan dengan risiko luar ruang lokal.',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Saring program rehabilitasi kami berdasarkan tujuan klinis — mulai pemulihan bedah akut hingga kenyamanan hewan peliharaan lanjut usia.',
        'Senior Joint Comfort Plan': 'Rencana Kenyamanan Sendi Hewan Lanjut Usia',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Panci kaldu kami dimasak semalaman pada suhu 96 °C untuk kaldu chintan bening dan mendidih 102 °C untuk mangkuk paitan emulsi. Saus shio tare garam laut dan shoyu kayu cedar diracik sesuai pesanan dalam mangkuk keramik hangat.',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Saus shio tare didiamkan dalam guci keramik berlapis glasir selama 14 hari bersama kerang simping kering dan garam laut jemur sebelum disajikan. Pertanyaan di bar (Contoh): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Setiap porsi direbus sesuai pesanan dan dikocok kuat hingga tiris agar sisa pati tidak pernah mengencerkan saus tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Panci kaldu tutup 20 menit sebelum bel terakhir atau saat kuota tengah malam 40 mangkuk habis terjual. Hubungi meja bar kami (Contoh): +1 555-0188.',
    },
    'it': {
        '2 Floor Coaches': '2 coach di sala',
        'e.g. BS8 4TH': 'ad es. BS8 4TH',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Submit a': 'Invia una',
        'Chair Request': 'richiesta di poltrona',
        'Senior': 'Senior',
        'Exploratory / Plot Search': 'Ricerca esplorativa / terreno',
        'Dr. Liam Novak, BDS MOrth': 'Dott. Liam Novak, BDS MOrth',
        'Architectural & Plot Specifications': 'Specifiche architettoniche e di terreno',
        'Certified Box-Truss & Hoist Plots': 'Schemi certificati di tralicci box-truss e paranchi',
        'CAD Plot': 'Tavola tecnica CAD',
        'Are CAD rigging plots stamped for union/convention halls?': 'I disegni tecnici di rigging CAD sono timbrati per sale sindacali e centri congressi?',
        'Rig Plot & Gear Spec': 'Schema di rigging e specifiche attrezzatura',
        'Upper Hypertrophy & Press': 'Ipertrofia parte superiore e distensioni',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'Brodi di 18 ore e salsa tare — Kurohana Ramen Bar (esempio)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Demo di riferimento ENTIU 4.0 (ENTIU-GASTRO-003) — Brodi di 18 ore e salsa tare (esempio).',
        'Eighteen-Hour Stocks & Aged Tare': 'Brodi di diciotto ore e salsa tare invecchiata',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Il shio tare riposa in giare di gres smaltato per 14 giorni con capesante essiccate e sale marino essiccato al sole prima del servizio. Informazioni al banco (esempio): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': "Ogni porzione viene scolata all'istante e scossa energicamente affinché l'amido in eccesso non diluisca mai la salsa tare.",
        'Pork broth + tare': 'Brodo di maiale + salsa tare',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Submit a commercial': 'Invia una richiesta',
        'engineering RFP': 'RFP di ingegneria commerciale',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Capo infermiera veterinaria che coordina il recupero post-operatorio, il laboratorio e le cliniche per il benessere degli animali anziani.',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Copertura base più screening ematico annuale per animali anziani, analisi delle urine e controllo della pressione.',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocolli vaccinali strutturati, screening parassitario e controlli del benessere per animali anziani adattati ai rischi locali.',
        'Nurse Weight & Senior Clinics': 'Cliniche infermieristiche per peso e animali anziani',
        'Senior Osteoarthritis': 'Artrosi negli animali anziani',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Filtra i nostri programmi di riabilitazione per obiettivo clinico: dal recupero chirurgico acuto al comfort per animali anziani.',
        'Senior & Arthritis': 'Animali anziani e artrite',
        'Senior Joint Comfort Plan': 'Piano comfort articolare per animali anziani',
        'Feline & Senior Mobility': 'Mobilità felina e per animali anziani',
        'Need a Vectorworks rig plot and crew hold?': 'Hai bisogno di uno schema di rigging Vectorworks e di una squadra?',
        'AC Port & Seal Service': 'Servizio porte di ricarica e guarnizioni AC',
        'Spatial moodboard and preliminary rig plot': 'Moodboard spaziale e schema preliminare di rigging',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'I nostri pentoloni per il brodo sobbollono tutta la notte a 96 °C per brodi chintan limpidi e bollono a 102 °C per ciotole di paitan emulsionato. Il shio tare al sale marino e lo shoyu invecchiato in cedro sono miscelati su ordinazione in ciotole di ceramica riscaldate.',
        'Tare Salt & Dashi Aging Specs': 'Specifiche di maturazione del sale tare e del dashi',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': "I pentoloni per il brodo chiudono 20 minuti prima dell'ultima campanella o all'esaurimento della quota notturna di 40 ciotole. Chiama il banco (esempio): +1 555-0188.",
    },
    'ja': {
        'Request a Soho': 'ソーホーの席を',
        'chair reservation': '予約リクエスト',
        'Arrange a': 'プライベートスイートの',
        'private suite concierge': 'コンシェルジュを手配する',
        '2 Floor Coaches': 'フロアコーチ2名',
        'Commercial': '商業施設',
        'Submit a': '席の予約リクエスト',
        'Chair Request': 'を送信する',
        'Suspended pale ash treads with brushed steel rods': 'ブラッシュ仕上げスチールロッドで吊り下げた淡いアッシュ材の踏み板',
        'Are CAD rigging plots stamped for union/convention halls?': '組合・コンベンションホール向けにCADリギング図面の承認印は取得できますか？',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18時間煮込みスープ＆タレ — 黒花ラーメンバー（サンプル）',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 リファレンスデモ (ENTIU-GASTRO-003) — 18時間煮込みスープとタレ（サンプル）。',
        'Eighteen-Hour Stocks & Aged Tare': '18時間煮込みスープと熟成タレ',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': '当店の寸胴鍋は澄んだ清湯スープを96℃で一晩炊き出し、乳化した白湯スープは102℃で沸騰させます。海塩の塩ダレと杉樽熟成醤油は、温めた陶器の丼で注文ごとに合わせます。',
        'Tare Salt & Dashi Aging Specs': '塩ダレ・出汁 熟成仕様',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': '麺は注文ごとに茹で上げ、余分な澱粉でタレが薄まらないよう力強く湯切りします。',
        'Pork broth + tare': '豚骨スープ + タレ',
        '7.3 kWp + 7.4 kW EV · Bath': '7.3 kWp + 7.4 kW EV・バース',
        'engineering RFP': 'エンジニアリングRFPを提出する',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': '手術後の回復、検査業務、シニアペット向けウェルネス診療を調整する主任動物看護師。',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': '基本補償に加え、シニアペットの年次血液検査・尿検査・血圧測定を実施。',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': '地域の屋外リスクに合わせた体系的なワクチン接種、寄生虫検査、シニアペットの健康診断。',
        'Nurse Weight & Senior Clinics': '看護師による体重管理・シニアペット診療',
        'Senior Osteoarthritis': 'シニアペットの変形性関節症',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': '急性期の手術後回復からシニアペットの快適さまで、臨床目標別にリハビリプログラムを絞り込めます。',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': '寸胴鍋は閉店20分前、または深夜限定40杯が完売した時点で終了します。店頭カウンター（サンプル）：+1 555-0188 までお電話ください。',
    },
    'ko': {
        'XTOL 1+1 / Rodinal 1+50': 'XTOL 1+1 / Rodinal 1+50',
        'Request a Soho': '소호 체어',
        'chair reservation': '예약 요청',
        'Lock a quick': '빠르게',
        'Joinery & Cantilever Treads': '목공 및 캔틸레버 계단 디딤판',
        '2 Floor Coaches': '플로어 코치 2명',
        'Silent radiant warmth engineered for': '조용한 복사 난방 설계 기준:',
        'Pawsitive Motion': 'Pawsitive Motion',
        'Cohort seats are limited to 16 senior participants per term.': '기수별 정원은 시니어 참가자 16명으로 제한됩니다.',
        'Commercial': '상업용',
        'Submit a': '체어 예약 요청',
        'Chair Request': '제출하기',
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': '수지가 풍부한 낙엽송 심재 파사드부터 밝은 캔틸레버 물푸레나무 계단 디딤판까지, 스튜디오 인덱스의 모든 표면은 제로 VOC 실내 공기질과 우아한 내후성을 위해 선정됩니다.',
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': '브러시드 스테인리스 봉에 매달린 캔틸레버식 옅은 물푸레나무와 참나무 계단 디딤판은 2층 높이의 계단실로 자연광이 수직으로 흐르게 합니다.',
        'Suspended pale ash treads with brushed steel rods': '브러시드 스틸 로드에 매달린 옅은 물푸레나무 계단 디딤판',
        'Embedded CFO guidance for': '내장된 CFO 지침 — 대상:',
        'Audit-ready monthly closes under': '감사 대비 월간 마감 기준:',
        'Upper Hypertrophy & Press': '상체 근비대 및 프레스',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18시간 육수 및 타레 소스 — 구로하나 라멘 바(샘플)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 참조 데모(ENTIU-GASTRO-003) — 18시간 육수 및 타레 소스(샘플).',
        'Eighteen-Hour Stocks & Aged Tare': '18시간 육수 및 숙성 타레 소스',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': '육수 솥은 맑은 친탄 육수를 위해 밤새 96°C로, 진한 파이탄 보울을 위해 102°C로 끓입니다. 바다 소금 시오 타레와 삼나무 숙성 쇼유는 데운 도자기 그릇에 주문 즉시 배합합니다.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': '각 1인분은 주문 즉시 삶아 전분이 타레 소스를 묽게 만들지 않도록 힘차게 물기를 털어냅니다.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': '육수 솥은 마감 종 20분 전 또는 자정 40그릇 할당량이 소진되면 마감합니다. 카운터 문의(샘플): +1 555-0188.',
        'Pork broth + tare': '돼지 육수 + 타레 소스',
        'Re Alderney Maritime': '사건: Alderney Maritime',
        'Specify manifolds for your': '귀하의 빌드 일정에 맞춰',
        'build schedule': '매니폴드를 지정하세요',
        '7.3 kWp + 7.4 kW EV · Bath': '7.3 kWp + 7.4 kW EV · 바스',
        'Submit a commercial': '상업용',
        'engineering RFP': '엔지니어링 RFP 제출하기',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': '수술 회복, 검사실 업무 및 노령 반려동물 건강 클리닉을 조율하는 수석 수의테크니션.',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': '기본 보장에 노령 반려동물 연간 혈액 검사, 소변 검사 및 혈압 측정 포함.',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': '지역 야외 위험에 맞춰 체계화된 예방 접종 프로토콜, 기생충 검사 및 노령 반려동물 건강 검진.',
        'Nurse Weight & Senior Clinics': '간호사 체중 관리 및 노령 반려동물 클리닉',
        'Senior Osteoarthritis': '노령 반려동물 골관절염',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': '급성 수술 회복부터 노령 반려동물의 편안함까지 임상 목표별로 재활 프로그램을 필터링하세요.',
        'Senior & Arthritis': '노령 반려동물 및 관절염',
        'Senior Joint Comfort Plan': '노령 반려동물 관절 편안함 플랜',
        'Feline & Senior Mobility': '고양이 및 노령 반려동물 이동성',
        'Refer a patient to': '환자를 다음 센터로 의뢰하세요:',
    },
    'nl': {
        'Compact Plant Rooms & Press Turnaround': 'Compacte technische ruimten & snelle persoplevering',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Certified Box-Truss & Hoist Plots': 'Gecertificeerde box-truss- en hijstekeningen',
        'Upper Hypertrophy & Press': 'Hypertrofie bovenlichaam & press',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18 uur bouillon en tare-saus — Kurohana Ramen Bar (voorbeeld)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0-referentiedemo (ENTIU-GASTRO-003) — 18 uur bouillon en tare-saus (voorbeeld).',
        'Eighteen-Hour Stocks & Aged Tare': 'Achttien-uurs bouillons en gerijpte tare-saus',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': "Onze bouillonketels draaien 's nachts op 96 °C voor heldere chintan-bouillons en koken op 102 °C voor geëmulgeerde paitan-kommen. Zeezout-shio-tare en op cederhout gerijpte shoyu worden op bestelling gemengd in verwarmde keramische kommen.",
        'Tare Salt & Dashi Aging Specs': 'Rijpingsspecificaties voor tare-zout & dashi',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare rust 14 dagen in geglazuurde aardewerken potten met gedroogde coquilles en zongedroogd zeezout vóór het serveren. Vragen aan de bar (voorbeeld): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Elke portie wordt op bestelling gekookt en krachtig uitgeschud zodat overtollig zetmeel de tare-saus nooit verdunt.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'De bouillonketels sluiten 20 minuten voor de laatste bel of zodra de nachtportie van 40 kommen is uitverkocht. Bel onze bar (voorbeeld): +1 555-0188.',
        'Pork broth + tare': 'Varkensbouillon + tare-saus',
        'Showing all 3 illustrative pipework & plant installations.': 'Toont alle 3 illustratieve leidingwerk- en verwarmingsinstallaties.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Hoofd paraveterinair voor herstel na operaties, laboratoriumwerk en spreekuren voor oudere huisdieren.',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': "Gestructureerde vaccinatieprotocollen, parasietenscreening en welzijnscontroles voor oudere huisdieren, afgestemd op lokale buitenrisico's.",
        'Nurse Weight & Senior Clinics': 'Gewichts- en seniorenspreekuren voor huisdieren',
        'Senior Joint Comfort Plan': 'Gewrichtscomfortplan voor oudere huisdieren',
        'AC Port & Seal Service': 'Service voor AC-laadpoorten en afdichtingen',
    },
    'no': {
        'Joinery & Cantilever Treads': 'Snekkerarbeid og utkragede trappetrinn',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Sekstrinns epoksyforsegling, maskering av dekorerte karosserilinjer (coachline) og trippelbelagt forkromming av messing- og stålstøtfangere.',
        'Certified Box-Truss & Hoist Plots': 'Sertifiserte box-truss- og taljeplaner',
        'Are CAD rigging plots stamped for union/convention halls?': 'Er CAD-riggingtegninger stemplet for fagforenings- og kongresshaller?',
        'Upper Hypertrophy & Press': 'Overkroppshypertrofi og press',
        'All Floor Coaches': 'Alle gulvtrenere',
        'Eighteen-Hour Stocks & Aged Tare': 'Atten-timers kraft og lagret tare-saus',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Hver porsjon kokes på bestilling og ristes kraftig tørr slik at overflødig stivelse aldri vanner ut tare-sausen.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Kraftkjelene stenger 20 minutter før siste klokke eller når midnattskvoten på 40 boller er utsolgt. Ring disken (eksempel): +1 555-0188.',
        'Pork broth + tare': 'Svinekraft + tare-saus',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Ledende dyrepleier som koordinerer oppvåkning etter kirurgi, laboratoriearbeid og helseklinikker for eldre kjæledyr.',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Kraftkjelene våre trekker over natten ved 96 °C for klar chintan-kraft og koker ved 102 °C for emulgerte paitan-boller. Havsalt-shio tare og sedertrelagret shoyu blandes på bestilling i oppvarmede keramikkboller.',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare hviler i glaserte steingodsrukker i 14 dager med tørkede kamskjell og soltørket havsalt før servering. Henvendelser ved disken (eksempel): +1 555-0188.',
        'Senior Joint Comfort Plan': 'Leddkomfortplan for eldre kjæledyr',
    },
    'pl': {
        'Sandalwood soaps, badger brushes & bay rum.': 'Mydła sandałowe, pędzle borsucze i woda po goleniu bay rum.',
        'Request a Soho': 'Poproś o rezerwację',
        'chair reservation': 'fotela w Soho',
        '12 crew + TD': '12 członków ekipy + realizator techniczny (TD)',
        'Compact Plant Rooms & Press Turnaround': 'Kompaktowe maszynownie i szybka realizacja dla prasy',
        'departments': 'oddziały kliniczne',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Sześciostopniowe uszczelnienie epoksydowe, maskowanie linii ozdobnych nadwozia (coachline) i potrójne chromowanie zderzaków z mosiądzu i stali.',
        'EC1V / Manchester NQ': 'EC1V / Manchester NQ',
        'Certified Box-Truss & Hoist Plots': 'Certyfikowane plany kratownic i wciągników',
        'Rig Plot & Gear Spec': 'Plan olinowania i specyfikacja sprzętu',
        'Role-based AP approval matrix with audit-trail retention': 'Matryca zatwierdzania zobowiązań (AP) oparta na rolach z zachowaniem ścieżki audytu',
        'Upper Hypertrophy & Press': 'Hipertrofia górnych partii i wyciskanie',
        'All Floor Coaches': 'Wszyscy trenerzy na sali',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18-godzinne buliony i sos tare — Kurohana Ramen Bar (przykład)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Demo referencyjne ENTIU 4.0 (ENTIU-GASTRO-003) — 18-godzinne buliony i sos tare (przykład).',
        'Eighteen-Hour Stocks & Aged Tare': 'Osiemnastogodzinne wywary i dojrzewający sos tare',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Nasze kotły bulionowe pracują przez noc w 96 °C dla klarownych bulionów chintan i wrzą w 102 °C dla kremowych misek paitan. Sos shio tare z solą morską i shoyu leżakowane w cedrze są mieszane na zamówienie w podgrzanych ceramicznych miskach.',
        'Tare Salt & Dashi Aging Specs': 'Specyfikacja dojrzewania soli tare i dashi',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Sos shio tare dojrzewa przed podaniem przez 14 dni w glazurowanych kamionkowych naczyniach z suszonymi przegrzebkami i suszoną na słońcu solą morską. Kontakt z barem (przykład): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Każda porcja jest gotowana na zamówienie i energicznie otrząsana do sucha, aby nadmiar skrobi nigdy nie rozcieńczył sosu tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Kotły z bulionem są zamykane 20 minut przed ostatnim dzwonkiem lub po wyprzedaniu nocnej puli 40 misek. Zadzwoń do baru (przykład): +1 555-0188.',
        'Pork broth + tare': 'Bulion wieprzowy + sos tare',
        'Re Alderney Maritime': 'Sprawa Alderney Maritime',
        'Showing all 3 illustrative pipework & plant installations.': 'Wyświetlanie wszystkich 3 przykładowych instalacji rurowych i grzewczych.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Non-penetrating ballasted array linked to CT-monitored garage EV charging point.': 'Nieinwazyjny układ balastowy połączony z garażowym punktem ładowania EV monitorowanym przekładnikiem prądowym (CT).',
        'engineering RFP': 'zapytanie ofertowe inżynieryjne',
        'Comprehensive clinical': 'Kompleksowe',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Główna pielęgniarka weterynaryjna koordynująca rekonwalescencję pooperacyjną, badania laboratoryjne i kliniki profilaktyczne dla starszych zwierząt.',
        'Senior Vitality Plan': 'Plan witalności starszego pupila',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Podstawowa opieka plus coroczne badania krwi starszego zwierzęcia, badanie moczu i kontrola ciśnienia.',
        'Senior Vitality': 'Witalność starszego pupila',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Ustrukturyzowane protokoły szczepień, badania w kierunku pasożytów i kontrole zdrowia starszych zwierząt dopasowane do lokalnych zagrożeń.',
        'Nurse Weight & Senior Clinics': 'Gabinety kontroli wagi i opieki nad starszymi zwierzętami',
        'Senior Osteoarthritis': 'Choroba zwyrodnieniowa stawów u starszych zwierząt',
        'Senior Joint Comfort Plan': 'Plan komfortu stawów starszego pupila',
        'Full Expensing (Plant)': 'Pełne odliczenie inwestycji (urządzenia i maszyny)',
    },
    'pt': {
        'Sandalwood soaps, badger brushes & bay rum.': 'Sabonetes de sândalo, pincéis de texugo e loção bay rum.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'Acabamento graduado na nuca, equilíbrio da coroa e barbear de pescoço com espuma quente finalizado com tónico bay rum.',
        'e.g. BS8 4TH': 'por ex. BS8 4TH',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Vedação epóxi de seis fases, mascaramento de filetes laterais (coach-line) e recromagem tripla de para-choques em latão e aço.',
        'Chair Request': 'pedido de cadeira',
        'Reserve &': 'Reservar e',
        'Exploratory / Plot Search': 'Pesquisa exploratória / de lote',
        'Certified Box-Truss & Hoist Plots': 'Planos certificados de treliças e talhas',
        'Are CAD rigging plots stamped for union/convention halls?': 'Os planos de rigging em CAD são carimbados para auditórios sindicais e centros de congressos?',
        'Rig Plot & Gear Spec': 'Plano de rigging e especificações de equipamento',
        'Upper Hypertrophy & Press': 'Hipertrofia Superior e Press',
        'All Floor Coaches': 'Todos os treinadores de sala',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'Caldos de 18 horas e molho tare — Kurohana Ramen Bar (amostra)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Demonstração de referência ENTIU 4.0 (ENTIU-GASTRO-003) — Caldos de 18 horas e molho tare (amostra).',
        'Eighteen-Hour Stocks & Aged Tare': 'Caldos de dezoito horas e molho tare envelhecido',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'As nossas marmitas de caldo cozinham durante a noite a 96 °C para caldos chintan límpidos e fervem a 102 °C para taças de paitan emulsionadas. O shio tare de sal marinho e o shoyu envelhecido em cedro são misturados na hora em taças de cerâmica aquecidas.',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'O shio tare repousa em potes de grés esmaltado durante 14 dias com vieiras secas e sal marinho curado ao sol antes de servir. Informações ao balcão (amostra): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Cada porção é cozida na hora e sacudida vigorosamente para que o excesso de amido nunca dilua o molho tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'As marmitas de caldo fecham 20 minutos antes do toque final ou quando a cota de 40 taças da meia-noite esgota. Ligue para o balcão (amostra): +1 555-0188.',
        'Pork broth + tare': 'Caldo de porco + molho tare',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Submit a commercial': 'Envie uma solicitação comercial',
        'engineering RFP': 'de RFP de engenharia',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Enfermeira veterinária chefe que coordina a recuperação cirúrgica, o laboratório e as consultas de bem-estar para animais seniores.',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Cobertura base mais exame anual de sangue para animais seniores, análise de urina e medição da pressão arterial.',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocolos de vacinação estruturados, rastreio de parasitas e consultas de bem-estar para animais seniores adaptadas aos riscos locais.',
        'Nurse Weight & Senior Clinics': 'Consultas de peso e animais seniores',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Filtre os nossos programas de reabilitação por objetivo clínico – da recuperação cirúrgica aguda ao conforto dos animais seniores.',
        'Senior Joint Comfort Plan': 'Plano de Conforto Articular Sénior',
    },
    'pt-br': {
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Vedação epóxi de seis estágios, mascaramento de frisos pintados (coach-line) e recromagem tripla de para-choques de latão e aço.',
        'Submit a': 'Envie uma',
        'Chair Request': 'solicitação de cadeira',
        'Exploratory / Plot Search': 'Pesquisa exploratória / de lote',
        'Certified Box-Truss & Hoist Plots': 'Planos certificados de treliças e talhas',
        'Are CAD rigging plots stamped for union/convention halls?': 'Os planos de rigging em CAD são carimbados para auditórios sindicais e centros de convenções?',
        'Rig Plot & Gear Spec': 'Plano de rigging e especificações de equipamento',
        'Upper Hypertrophy & Press': 'Hipertrofia Superior e Desenvolvimento',
        'All Floor Coaches': 'Todos os treinadores de piso',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'Caldos de 18 horas e molho tare — Kurohana Ramen Bar (amostra)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Demonstração de referência ENTIU 4.0 (ENTIU-GASTRO-003) — Caldos de 18 horas e molho tare (amostra).',
        'Eighteen-Hour Stocks & Aged Tare': 'Caldos de dezoito horas e molho tare envelhecido',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Nossos caldeirões de caldo cozinham durante a noite a 96 °C para caldos chintan límpidos e fervem a 102 °C para tigelas de paitan emulsionadas. O shio tare de sal marinho e o shoyu envelhecido em cedro são misturados na hora em tigelas de cerâmica aquecidas.',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'O shio tare repousa em potes de grés esmaltado por 14 dias com vieiras secas e sal marinho curado ao sol antes de servir. Dúvidas no balcão (amostra): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Cada porção é cozida na hora e sacudida vigorosamente para que o excesso de amido nunca dilua o molho tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Os caldeirões fecham 20 minutos antes do toque final ou quando a cota de 40 tigelas da meia-noite se esgota. Ligue para o balcão (amostra): +1 555-0188.',
        'Pork broth + tare': 'Caldo de porco + molho tare',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Submit a commercial': 'Envie uma solicitação comercial',
        'engineering RFP': 'de RFP de engenharia',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Enfermeira veterinária chefe que coordina a recuperação cirúrgica, o laboratório e as clínicas de bem-estar para pets idosos.',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Cobertura básica mais exame de sangue anual para pets idosos, exame de urina e aferição de pressão arterial.',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocolos estruturados de vacinação, triagem de parasitas e check-ups de bem-estar para pets idosos adaptados aos riscos locais.',
        'Nurse Weight & Senior Clinics': 'Clínicas de peso e pets idosos',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Filtre nossos programas de reabilitação por objetivo clínico – da recuperação cirúrgica aguda ao conforto de pets idosos.',
        'Senior Joint Comfort Plan': 'Plano de Conforto Articular Sênior',
    },
    'ro': {
        'Sandalwood soaps, badger brushes & bay rum.': 'Săpunuri de santal, pămătufuri din păr de bursuc și loțiune bay rum.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'Finisare gradată a cefei, echilibru al creștetului și bărbierit cu spumă caldă la gât, încheiat cu tonic bay rum.',
        'Signature': 'Speciale',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Etanșare epoxidică în șase trepte, mascare a dungii decorative de caroserie (coach-line) și recromare triplă a barelor din alamă și oțel.',
        'Submit a': 'Trimiteți o',
        'Chair Request': 'solicitare de scaun',
        'Certified Box-Truss & Hoist Plots': 'Planuri certificate pentru ferme și palane',
        'Are CAD rigging plots stamped for union/convention halls?': 'Sunt ștampilate planurile de ancorare (rigging) CAD pentru săli de sindicat și centre de congrese?',
        'Rig Plot & Gear Spec': 'Plan de ancorare și specificații echipament',
        'Upper Hypertrophy & Press': 'Hipertrofie superioară și împins',
        'All Floor Coaches': 'Toți antrenorii de sală',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'Supe fierte 18 ore și sos tare — Kurohana Ramen Bar (exemplu)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Demo de referință ENTIU 4.0 (ENTIU-GASTRO-003) — Supe de 18 ore și sos tare (exemplu).',
        'Eighteen-Hour Stocks & Aged Tare': 'Supe concentrate de optsprezece ore și sos tare maturat',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Cazanele noastre de supă fierb peste noapte la 96 °C pentru supe limpezi chintan și la 102 °C pentru boluri cremoase paitan. Sosul shio tare cu sare de mare și shoyu maturat în cedru se amestecă la comandă în boluri ceramice încălzite.',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Sosul shio tare se odihnește în vase din gresie smălțuită timp de 14 zile cu scoici uscate și sare de mare uscată la soare înainte de servire. Întrebări la tejghea (exemplu): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Fiecare porție este fiartă la comandă și scuturată energic pentru ca excesul de amidon să nu dilueze niciodată sosul tare.',
        'Pork broth + tare': 'Supă de porc + sos tare',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Submit a commercial': 'Trimiteți o solicitare comercială',
        'engineering RFP': 'de RFP de inginerie',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Asistentă veterinară șefă care coordonează recuperarea postoperatorie, analizele de laborator și clinicile pentru animale de companie vârstnice.',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Protocoale structurate de vaccinare, screening parazitar și controale pentru animale de companie vârstnice adaptate riscurilor locale.',
        'Nurse Weight & Senior Clinics': 'Cabinete de greutate și animale vârstnice',
        'Senior Joint Comfort Plan': 'Plan de confort articular pentru animale vârstnice',
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'Treptele în consolă din frasin palid și stejar, suspendate pe tije din inox periat, lasă lumina zilei să circule vertical prin casele scărilor cu înălțime dublă.',
        'Plant, Scaffolding & Rigging Logistics': 'Logistică de utilaje, schele și echipamente de ridicat',
        'Modular stage risers and flown lighting plots engineered to flip from daytime conference to evening gala in 90 minutes.': 'Estrade modulare de scenă și planuri de iluminat suspendat concepute pentru a trece de la conferința de zi la gala de seară în 90 de minute.',
        'Yes. Our dual-cue lighting plot shifts from crisp 4000K press illumination to 2700K evening warmth in one cue.': 'Da. Planul nostru dublu de iluminat trece de la iluminarea clară pentru presă de 4000K la căldura de seară de 2700K dintr-un singur semnal.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Cazanele de supă se închid cu 20 de minute înainte de ultimul clopoțel sau când se epuizează cota de 40 de boluri de la miezul nopții. Sunați la tejgheaua noastră (exemplu): +1 555-0188.',
    },
    'ru': {
        'XTOL 1+1 / Rodinal 1+50': 'XTOL 1+1 / Rodinal 1+50',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Индивидуальные ежегодные ревакцинации, защита от паразитов, анализы крови для пожилых питомцев и чипирование.',
        '01 · AC Fleet Baseline Audit': '01 · Базовый аудит парка зарядки переменного тока (AC)',
        'EC1V / Manchester NQ': 'EC1V / Манчестер NQ',
        'Dr. Liam Novak, BDS MOrth': 'Доктор Лиам Новак, BDS MOrth',
        'Architectural & Plot Specifications': 'Архитектурные и земельные характеристики',
        'Rig Plot & Gear Spec': 'Схема подвеса и характеристики оборудования',
        'Role-based AP approval matrix with audit-trail retention': 'Ролевая матрица согласования кредиторской задолженности (AP) с сохранением контрольного журнала',
        'Upper Hypertrophy & Press': 'Гипертрофия верха тела и жимы',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18-часовые бульоны и соус таре — Kurohana Ramen Bar (образец)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Эталонная демонстрация ENTIU 4.0 (ENTIU-GASTRO-003) — 18-часовые бульоны и соус таре (образец).',
        'Eighteen-Hour Stocks & Aged Tare': 'Восемнадцатичасовые бульоны и выдержанный соус таре',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Наши бульонные котлы работают всю ночь при 96 °C для прозрачных бульонов тинтан и кипят при 102 °C для насыщенного пайтана. Соус сио таре с морской солью и сёю, выдержанный в кедре, смешиваются по заказу в подогретых керамических пиалах.',
        'Tare Salt & Dashi Aging Specs': 'Спецификации выдержки соуса таре и даси',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Соус сио таре выдерживается перед подачей 14 дней в глазурованных керамических кувшинах с сушёными гребешками и морской солью. Вопросы у стойки (образец): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Каждая порция варится по заказу и энергично встряхивается досуха, чтобы лишний крахмал никогда не разбавил соус таре.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Бульонные котлы закрываются за 20 минут до последнего заказа или когда заканчивается полуночная порция из 40 пиал. Позвоните на стойку (образец): +1 555-0188.',
        'Pork broth + tare': 'Свиной бульон + соус таре',
        'KC · CALL 1998 (SAMPLE)': 'KC · ПРИЗВАНИЕ 1998 (ОБРАЗЕЦ)',
        'KC · CALL 2002 (SAMPLE)': 'KC · ПРИЗВАНИЕ 2002 (ОБРАЗЕЦ)',
        'Hydrotreated vegetable oil fueling available for contracted port-to-DC lanes with quarterly CO2e statements.': 'Доступна заправка гидроочищенным растительным маслом на контрактных маршрутах от порта до распределительного центра (DC) с ежеквартальными отчётами по CO2e.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 кВтп + 7,4 кВт EV · Бат',
        'Non-penetrating ballasted array linked to CT-monitored garage EV charging point.': 'Непроникающий балластный массив, подключённый к гаражной точке зарядки электромобилей с контролем по трансформатору тока (CT).',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Старшая ветеринарная медсестра, координирующая послеоперационное восстановление, лабораторные исследования и приём пожилых питомцев.',
        'Senior Vitality Plan': 'План долголетия для пожилых питомцев',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Базовое покрытие плюс ежегодный анализ крови пожилых питомцев, анализ мочи и измерение давления.',
        'Senior Vitality': 'Активность пожилых питомцев',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Структурированные протоколы вакцинации, скрининг на паразитов и профилактические осмотры пожилых питомцев с учётом местных рисков.',
        'Nurse Weight & Senior Clinics': 'Сестринский приём по контролю веса и для пожилых питомцев',
        'Senior Osteoarthritis': 'Остеоартрит у пожилых питомцев',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Фильтруйте программы реабилитации по клиническим целям — от острого послеоперационного восстановления до комфорта пожилых питомцев.',
        'Senior Joint Comfort Plan': 'План комфорта суставов для пожилых питомцев',
        'Feline & Senior Mobility': 'Мобильность кошек и пожилых питомцев',
        'Spatial moodboard and preliminary rig plot': 'Пространственный мудборд и предварительная схема подвеса',
    },
    'sk': {
        'Arrange a': 'Zabezpečte',
        'private suite concierge': 'concierge službu pre súkromnú suitu',
        '350 Howard Street, Suite 400, San Francisco, CA': '350 Howard Street, Suite 400, San Francisco, CA',
        'Gas Safe G3:': 'Registrácia Gas Safe G3:',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Submit a': 'Odoslať',
        'Chair Request': 'žiadosť o kreslo',
        'Exploratory / Plot Search': 'Prieskumné / Hľadanie pozemku',
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'Od fasád zo smrekovcového jadra bohatého na živicu až po svetlé konzolové jaseňové schodiskové stupne – každý povrch v našom indexe je vybraný pre nulové emisie VOC a ušľachtilé starnutie.',
        'Suspended pale ash treads with brushed steel rods': 'Závesné stupne zo svetlého jaseňa s tyčami z brúsenej ocele',
        'Certified Box-Truss & Hoist Plots': 'Certifikované plány priehradových konštrukcií a kladkostrojov',
        'Are CAD rigging plots stamped for union/convention halls?': 'Sú CAD výkresy zavesenia (rigging) opečiatkované pre odborové a kongresové sály?',
        'Rig Plot & Gear Spec': 'Plán zavesenia a špecifikácia techniky',
        'Upper Hypertrophy & Press': 'Hypertrofia hornej časti tela a tlaky',
        'All Floor Coaches': 'Všetci tréneri v posilňovni',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18-hodinové vývary a omáčka tare – Kurohana Ramen Bar (ukážka)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Referenčná ukážka ENTIU 4.0 (ENTIU-GASTRO-003) – 18-hodinové vývary a omáčka tare (ukážka).',
        'Eighteen-Hour Stocks & Aged Tare': 'Osemnásťhodinové vývary a vyzretá omáčka tare',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Naše kotly na vývar pracujú cez noc pri 96 °C pre číre vývary chintan a vrieť pri 102 °C pre emulgované misky paitan. Morská soľ shio tare a shoyu zrejúce v cédri sa miešajú na objednávku v zohriatych keramických miskách.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Každá porcia sa varí na objednávku a dôkladne sa otrasie dosucha, aby prebytočný škrob nikdy nezriedil omáčku tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Kotly na vývar sa zatvárajú 20 minút pred posledným zvonením alebo po vypredaní polnočnej dávky 40 misiek. Zavolajte na pult (ukážka): +1 555-0188.',
        'Pork broth + tare': 'Bravčový vývar + omáčka tare',
        'XTOL 1+1 / Rodinal 1+50': 'XTOL 1+1 / Rodinal 1+50',
        'Heat Pump Plant Pair': 'Dvojica zariadení tepelných čerpadiel',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': 'Citlivé umiestnenie v pamiatkových zónach na historických kočiarňach a záhradných štúdiách s pancierovým podzemným vedením SWA.',
        'BESS Buffer': 'BESS vyrovnávacia batéria',
        'engineering RFP': 'inžiniersku žiadosť o ponuku (RFP)',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Hlavná veterinárna sestra koordinujúca zotavenie po operácii, laboratórne práce a kliniky pre staršie zvieratá.',
        'Senior Vitality Plan': 'Plán vitality pre staršie zvieratá',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Základné krytie plus každoročné vyšetrenie krvi starších zvierat, analýza moču a kontrola krvného tlaku.',
        'Senior Companion (7+ Years)': 'Starší zvierací spoločník (7+ rokov)',
        'Nurse Weight & Senior Clinics': 'Sesterské poradne hmotnosti a starších zvierat',
        'Senior Joint Comfort Plan': 'Plán pohodlia pre kĺby starších zvierat',
        'Mon–Sat 07:30–18:30 · Referring DVM Portal Open Daily': 'Po – So 07:30 – 18:30 · Portál pre odosielajúcich veterinárov (DVM) otvorený denne',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare zreje pred podávaním 14 dní v glazovaných kameninových nádobách so sušenými hrebenatkami a na slnku sušenou morskou soľou. Dotazy pri pulte (ukážka): +1 555-0188.',
    },
    'sv': {
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Skräddarsydda årliga vaccinationer, parasitskydd, blodpaneler för äldre husdjur och mikrochipstöd.',
        '412 Oakridge Blvd, Portland, OR': '412 Oakridge Blvd, Portland, OR',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Sexstegs epoxiförsegling, maskering av karossens dekorlinje (coachline) och trippelpläterad omkromning av mässings- och stålstötfångare.',
        'Chair Request': 'stolsförfrågan',
        'Prime CBD Office Yields, Absorption & Rent Index.': 'Avkastnings-, absorptions- och hyresindex för förstklassiga CBD-kontor.',
        'Certified Box-Truss & Hoist Plots': 'Certifierade tross- och telferritningar',
        'CAD Plot': 'CAD-ritning',
        'Are CAD rigging plots stamped for union/convention halls?': 'Är CAD-riggningsritningar stämplade för fackförenings- och kongresshallar?',
        'Rig Plot & Gear Spec': 'Riggritning och utrustningsspecifikation',
        'Upper Hypertrophy & Press': 'Överkroppshypertrofi & press',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 Referensdemo (ENTIU-GASTRO-003) — 18-timmarsbuljonger och tare-sås (exempel).',
        'Eighteen-Hour Stocks & Aged Tare': 'Arton-timmarsfonder & lagrad tare-sås',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Våra buljonggrytor sjuder över natten vid 96 °C för klara chintan-buljonger och rullar vid 102 °C för emulgerade paitan-skålar. Havssalt-shio tare och cederträlagrad shoyu blandas på beställning i uppvärmda keramikskålar.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Varje portion kokas på beställning och skakas kraftigt torr så att överflödig stärkelse aldrig späder ut tare-såsen.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Buljonggrytorna stänger 20 minuter före sista ringningen eller när midnattstilldelningen på 40 skålar tar slut. Ring disken (exempel): +1 555-0188.',
        'Pork broth + tare': 'Fläskbuljong + tare-sås',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Chefsdjursjuksköterska som samordnar återhämtning efter operation, labbarbete och hälsomottagning för äldre husdjur.',
        'Senior Joint Comfort Plan': 'Ledkomfortplan för äldre husdjur',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare vilar i glaserade stengodskrus i 14 dagar med torkade pilgrimsmusslor och soltorkat havssalt före servering. Förfrågningar vid disken (exempel): +1 555-0188.',
    },
    'th': {
        'Request a Soho': 'ขอจองเก้าอี้',
        'chair reservation': 'สาขาโซโห',
        'Arrange a': 'จัดหา',
        '2 Floor Coaches': 'โค้ชประจำฟลอร์ 2 ท่าน',
        'Compact Plant Rooms & Press Turnaround': 'ห้องเครื่องจักรขนาดกะทัดรัดและงานส่งมอบสื่อแบบเร่งด่วน',
        'Commercial & Domestic Condensing Plant Diagnostics': 'การวินิจฉัยระบบหม้อไอน้ำควบแน่นเชิงพาณิชย์และที่อยู่อาศัย',
        'e.g. BS8 4TH': 'เช่น BS8 4TH',
        'Dual photovoltaic-thermal collectors pre-heat brine loops and domestic hot water cylinders simultaneously, raising winter heat-pump COP.': 'แผงรับพลังงานแสงอาทิตย์และความร้อนแบบคู่ช่วยอุ่นวงจรน้ำเกลือและถังน้ำร้อนในบ้านล่วงหน้าพร้อมกัน เพิ่มค่า COP ของปั๊มความร้อนในฤดูหนาว',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'วัคซีนกระตุ้นประจำปีเฉพาะตัว การป้องกันปรสิต โปรแกรมตรวจเลือดสัตว์เลี้ยงสูงวัย และบริการฝังไมโครชิป',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': 'โปรแกรมฟื้นฟูที่เป็นระบบหลังผ่าตัด TPLO, IVDD และโรคข้อเสื่อมในสัตว์เลี้ยงสูงวัย',
        'Weekend bread box pre-orders close every Thursday at 18:00 for Saturday morning collection.': 'ปิดรับจองชุดขนมปังสุดสัปดาห์ทุกวันพฤหัสบดี เวลา 18:00 น. สำหรับรับสินค้าเช้าวันเสาร์',
        'From resin-rich heartwood larch facades to pale cantilevered ash treads, every surface in our studio index is selected for zero-VOC indoor air quality and graceful weathering.': 'ตั้งแต่ฟาซาดไม้สนลาร์ชที่อุดมด้วยเรซินไปจนถึงขั้นบันไดไม้แอชสีอ่อนแบบยื่นลอย ทุกพื้นผิวในดัชนีสตูดิโอของเราคัดสรรเพื่ออากาศภายในอาคารที่ปลอดสาร VOC และความงดงามตามกาลเวลา',
        'Cantilevered pale ash and oak treads suspended on brushed stainless rods let daylight travel vertically through double-height stairwells.': 'ขั้นบันไดไม้แอชสีอ่อนและไม้โอ๊คแบบยื่นลอยที่แขวนด้วยแท่งสเตนเลสปัดเงาช่วยให้แสงธรรมชาติส่องผ่านโถงบันไดสองชั้นในแนวตั้ง',
        'Stair treads, sills & cabinetry': 'ขั้นบันได ขอบหน้าต่าง และงานตู้บิวท์อิน',
        'Suspended pale ash treads with brushed steel rods': 'ขั้นบันไดไม้แอชสีอ่อนแบบแขวนพร้อมแท่งเหล็กปัดเงา',
        'BS 7671 18th Edition': 'มาตรฐาน BS 7671 ฉบับที่ 18',
        'Certified Box-Truss & Hoist Plots': 'แผนผังโครงทรัสและรอกยกที่ผ่านการรับรอง',
        'Are CAD rigging plots stamped for union/convention halls?': 'แบบผังการแขวนอุปกรณ์ (rigging) บน CAD มีตราประทับรับรองสำหรับหอประชุมสหภาพและศูนย์การประชุมหรือไม่?',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': 'น้ำซุปเคี่ยว 18 ชั่วโมงและซอสทาเระ — Kurohana Ramen Bar (ตัวอย่าง)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'การสาธิตอ้างอิง ENTIU 4.0 (ENTIU-GASTRO-003) — น้ำซุป 18 ชั่วโมงและซอสทาเระ (ตัวอย่าง)',
        'Eighteen-Hour Stocks & Aged Tare': 'น้ำซุปเคี่ยวสิบแปดชั่วโมงและซอสทาเระบ่ม',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'หม้อต้มซุปของเราเคี่ยวข้ามคืนที่อุณหภูมิ 96 °C สำหรับซุปชินตันใส และต้มเดือดที่ 102 °C สำหรับซุปไพทันเนื้อเข้มข้น ซอสเกลือทะเลชิโอะทาเระและโชยุบ่มไม้ซีดาร์ปรุงผสมตามสั่งในชามเซรามิกอุ่น',
        'Tare Salt & Dashi Aging Specs': 'ข้อมูลจำเพาะการบ่มเกลือทาเระและดาชิ',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'เส้นแต่ละชามลวกตามสั่งและสะบัดน้ำออกอย่างแรงเพื่อไม่ให้แป้งส่วนเกินเจือจางซอสทาเระ',
        'Pork broth + tare': 'น้ำซุปหมู + ซอสทาเระ',
        'Showing all 3 illustrative pipework & plant installations.': 'แสดงตัวอย่างการติดตั้งท่อและระบบทำความร้อนทั้งหมด 3 รายการ',
        '7.3 kWp + 7.4 kW EV · Bath': '7.3 kWp + 7.4 kW EV · บาธ',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': 'การติดตั้งที่คำนึงถึงมรดกทางสถาปัตยกรรมบนเรือนรถม้าเก่า (coach houses) และสตูดิโอในสวนพร้อมการเดินสายเคเบิลหุ้มเกราะ SWA ใต้ดิน',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'หัวหน้าพยาบาลสัตว์ประสานงานการพักฟื้นหลังผ่าตัด งานห้องปฏิบัติการ และคลินิกสุขภาพสัตว์เลี้ยงสูงวัย',
        'Senior Vitality Plan': 'แผนเสริมพลังสัตว์เลี้ยงสูงวัย',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'ความคุ้มครองหลักพร้อมการตรวจเลือดประจำปีสำหรับสัตว์เลี้ยงสูงวัย ตรวจปัสสาวะ และตรวจความดันโลหิต',
        'Senior Vitality': 'พลังสัตว์เลี้ยงสูงวัย',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'แผนวัคซีนที่เป็นระบบ การตรวจคัดกรองปรสิต และการตรวจสุขภาพสัตว์เลี้ยงสูงวัยที่ปรับให้เหมาะกับความเสี่ยงกลางแจ้งในท้องถิ่น',
        'Senior Companion (7+ Years)': 'สัตว์เลี้ยงคู่ใจสูงวัย (7 ปีขึ้นไป)',
        'Nurse Weight & Senior Clinics': 'คลินิกควบคุมน้ำหนักและสัตว์เลี้ยงสูงวัยโดยพยาบาลสัตว์',
        'Senior Osteoarthritis': 'โรคข้อเสื่อมในสัตว์เลี้ยงสูงวัย',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'กรองโปรแกรมกายภาพบำบัดตามเป้าหมายทางคลินิก — ตั้งแต่การฟื้นตัวหลังผ่าตัดเฉียบพลันจนถึงความสบายของสัตว์เลี้ยงสูงวัย',
        'Senior & Arthritis': 'สัตว์เลี้ยงสูงวัยและโรคข้ออักเสบ',
        'Senior Joint Comfort Plan': 'แผนดูแลความสบายข้อต่อสำหรับสัตว์เลี้ยงสูงวัย',
        'Feline & Senior Mobility': 'การเคลื่อนไหวของแมวและสัตว์เลี้ยงสูงวัย',
        'Upper Hypertrophy & Press': 'การเสริมสร้างกล้ามเนื้อส่วนบนและท่าดัน (Press)',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'หม้อต้มซุปปิดรับออร์เดอร์ 20 นาทีก่อนระฆังรอบสุดท้ายหรือเมื่อโควตา 40 ชามรอบดึกหมด โทรติดต่อเคาน์เตอร์ (ตัวอย่าง): +1 555-0188',
    },
    'tr': {
        'Commercial': 'Ticari',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Altı aşamalı epoksi sızdırmazlık, karoser ince şerit (coachline) maskeleme ve üç kat kaplamalı pirinç ve çelik tamponların yeniden kromlanması.',
        '11 kW Three-Phase AC': '11 kW Üç Fazlı Alternatif Akım (AC)',
        'Reserve &': 'Rezervasyon ve',
        '-780 kg CO₂e / m³': '-780 kg CO₂e / m³',
        '-725 kg CO₂e / m³': '-725 kg CO₂e / m³',
        '-890 kg CO₂e / m³': '-890 kg CO₂e / m³',
        '-260 kg CO₂e / m³': '-260 kg CO₂e / m³',
        'Upper Hypertrophy & Press': 'Üst Vücut Hipertrofisi ve Press',
        'All Floor Coaches': 'Tüm Salon Antrenörleri',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18 Saatlik Et Suyu ve Tare Sosu — Kurohana Ramen Bar (Örnek)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 Referans Demosu (ENTIU-GASTRO-003) — 18 Saatlik Et Suyu ve Tare Sosu (Örnek).',
        'Eighteen-Hour Stocks & Aged Tare': 'On Sekiz Saatlik Kemik Suyu ve Olgunlaştırılmış Tare Sosu',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': "Et suyu kazanlarımız berrak chintan suları için gece boyunca 96 °C'de, emülsifiye paitan kaseleri için 102 °C'de kaynar. Deniz tuzlu shio tare ve sedir ağacında olgunlaştırılmış shoyu, ısıtılmış seramik kaselerde siparişe göre harmanlanır.",
        'Tare Salt & Dashi Aging Specs': 'Tare Tuzu ve Dashi Olgunlaştırma Özellikleri',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Shio tare, servis öncesinde kurutulmuş deniz tarağı ve güneşte kurutulmuş deniz tuzu ile 14 gün boyunca sırlı taş kaplarda dinlendirilir. Tezgah soruları (Örnek): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Her porsiyon sipariş üzerine haşlanır ve fazla nişastanın tare sosunu asla seyreltmemesi için kuvvetle süzülüp silkelenir.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Et suyu kazanları son zilden 20 dakika önce veya 40 kaselik gece yarısı kontenjanı tükendiğinde kapanır. Tezgahı arayın (Örnek): +1 555-0188.',
        'Pork broth + tare': 'Domuz suyu + tare sosu',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': 'Tarihi dokuya duyarlı olarak eski fayton evleri (coach houses) ve bahçe stüdyolarında zırhlı SWA yer altı kablo hattı yerleşimi.',
        'engineering RFP': 'mühendislik Teklif Talebi gönderin',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Baş Veteriner Hemşiresi; cerrahi iyileşmeyi, laboratuvar çalışmalarını ve yaşlı evcil hayvan sağlık kliniklerini koordine eder.',
        'Senior Vitality Plan': 'Yaşlı Evcil Hayvan Zindelik Planı',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Temel kapsam artı yaşlı evcil hayvanlar için yıllık kan taraması, idrar tahlili ve tansiyon kontrolü.',
        'Senior Vitality': 'Yaşlı Evcil Hayvan Zindeliği',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Yerel açık hava risklerine göre uyarlanmış yapılandırılmış aşılama protokolleri, parazit taraması ve yaşlı evcil hayvan sağlık kontrolleri.',
        'Senior Companion (7+ Years)': 'Yaşlı Refakatçi Hayvan (7+ Yaş)',
        'Nurse Weight & Senior Clinics': 'Hemşire Kilo ve Yaşlı Hayvan Klinikleri',
        'Senior Osteoarthritis': 'Yaşlı Evcil Hayvanlarda Osteoartrit',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Rehabilitasyon programlarımızı klinik hedefe göre filtreleyin — akut cerrahi iyileşmeden yaşlı evcil hayvan konforuna kadar.',
        'Senior & Arthritis': 'Yaşlı Hayvanlar ve Artrit',
        'Senior Joint Comfort Plan': 'Yaşlı Evcil Hayvan Eklem Konforu Planı',
        'Feline & Senior Mobility': 'Kedi ve Yaşlı Hayvan Hareketliliği',
        'AC Port & Seal Service': 'AC Şarj Portu ve Conta Bakımı',
    },
    'uk': {
        'Request a Soho': 'Замовити',
        'chair reservation': 'бронювання крісла в Сохо',
        'Arrange a': 'Організувати',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': 'Шестиетапне епоксидне герметизування, маскування декоративної лінії кузова (coach-line) та тришарове хромування бамперів з латуні й сталі.',
        'Weekend bread box pre-orders close every Thursday at 18:00 for Saturday morning collection.': 'Попередні замовлення на хлібний набір вихідного дня закриваються щочетверга о 18:00 для суботнього ранкового отримання.',
        'Submit a': 'Надіслати',
        'Chair Request': 'запит на крісло',
        'Reserve &': 'Бронювання та',
        'Exploratory / Plot Search': 'Дослідницький / Пошук ділянки',
        '28-day cube crush certificate': '28-денний сертифікат випробування кубів на стискання',
        'Certified Box-Truss & Hoist Plots': 'Сертифіковані схеми ферм і підйомників',
        'CAD Plot': 'Креслення CAD',
        'Rig Plot & Gear Spec': 'Схема підвісу та специфікація обладнання',
        'Upper Hypertrophy & Press': 'Гіпертрофія верху тіла та жими',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18-годинні бульйони та соус таре — Kurohana Ramen Bar (зразок)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Еталонна демонстрація ENTIU 4.0 (ENTIU-GASTRO-003) — 18-годинні бульйони та соус таре (зразок).',
        'Eighteen-Hour Stocks & Aged Tare': 'Вісімнадцятигодинні бульйони та витриманий соус таре',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Наші котли для бульйону працюють усю ніч за 96 °C для прозорих бульйонів чінтан і кип’ятять при 102 °C для насичених пайтан-боулів. Шіо-таре з морською сіллю та шою, витримане в кедрі, змішуються на замовлення в підігрітих керамічних піалах.',
        'Tare Salt & Dashi Aging Specs': 'Специфікація витримки соусу таре та даші',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Соус шіо таре настоюється у глазурованих керамічних глечиках 14 днів із сушеними гребінцями та морською сіллю перед подачею. Запити на стійку (зразок): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Кожна порція вариться на замовлення та енергійно струшується насухо, щоб надлишок крохмалю ніколи не розбавляв соус таре.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Бульйонні котли закриваються за 20 хвилин до останнього дзвінка або коли закінчується опівнічна квота у 40 порцій. Телефонуйте на стійку (зразок): +1 555-0188.',
        'Pork broth + tare': 'Свинячий бульйон + соус таре',
        'Hydrotreated vegetable oil fueling available for contracted port-to-DC lanes with quarterly CO2e statements.': 'Для контрактних маршрутів від порту до розподільчого центру (DC) доступна заправка гідроочищеною рослинною олією з квартальними звітами CO2e.',
        'Non-penetrating ballasted array linked to CT-monitored garage EV charging point.': 'Непроникний баластний масив, підключений до гаражної зарядної точки електромобілів із моніторингом через трансформатор струму (CT).',
        'Senior Vitality Plan': 'План життєвої активності літніх тварин',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Базове покриття плюс щорічний аналіз крові літніх тварин, аналіз сечі та вимірювання тиску.',
        'Senior Vitality': 'Життєва сила літніх тварин',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Структуровані протоколи вакцинації, скринінг на паразитів і профілактичні огляди літніх тварин відповідно до місцевих ризиків.',
        'Nurse Weight & Senior Clinics': 'Медсестринський прийом з контролю ваги та літніх тварин',
        'Senior Osteoarthritis': 'Остеоартроз у літніх тварин',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Фільтруйте програми реабілітації за клінічними цілями — від гострого післяопераційного відновлення до комфорту літніх тварин.',
        'Senior & Arthritis': 'Літні тварини та артрит',
        'Senior Joint Comfort Plan': 'План комфорту суглобів для літніх тварин',
        'Feline & Senior Mobility': 'Рухливість котів і літніх тварин',
        'AC Port & Seal Service': 'Обслуговування порту змінного струму (AC) та ущільнювачів',
    },
    'vi': {
        'Sandalwood soaps, badger brushes & bay rum.': 'Xà phòng gỗ đàn hương, cọ lông lửng & nước dưỡng sau cạo bay rum.',
        'Graduated nape work, crown balance, and hot lather neck shave finished with bay rum tonic.': 'Tỉa gáy chuyển tầng, cân bằng đỉnh đầu và cạo cổ bằng bọt ấm hoàn thiện với nước dưỡng bay rum.',
        'Request a Soho': 'Đặt lịch hẹn',
        'chair reservation': 'ghế tại Soho',
        'Signature': 'Đặc trưng',
        'lounge ceremonies': 'nghi lễ phòng chờ',
        '2 Floor Coaches': '2 huấn luyện viên sàn',
        'Commercial & Domestic Condensing Plant Diagnostics': 'Chẩn đoán hệ thống ngưng tụ thương mại & dân dụng',
        'Kaldor Hydronics (Sample) designs and commissions room-by-room underfloor heating loops, hydraulic separation buffers, and weather-compensated heat pump plant across Yorkshire and the North.': 'Kaldor Hydronics (Mẫu) thiết kế và vận hành các mạch sưởi sàn theo từng phòng, bình tách thủy lực và hệ thống bơm nhiệt bù thời tiết khắp Yorkshire và miền Bắc.',
        'Replacing high-temperature steel radiators with a 12-port stainless manifold and weather-compensated air-source plant achieved a seasonal COP of 4.1 across winter quarters.': 'Thay thế bộ tản nhiệt thép nhiệt độ cao bằng bộ chia inox 12 cổng và hệ thống bơm nhiệt nguồn không khí bù thời tiết đã đạt hiệu suất COP theo mùa 4,1 suốt các quý mùa đông.',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': 'Tiêm nhắc lại hàng năm phù hợp, phòng ngừa ký sinh trùng, xét nghiệm máu cho thú cưng lớn tuổi và hỗ trợ gắn vi mạch.',
        'Senior Pets (7+ yrs):': 'Thú cưng lớn tuổi (7+ năm):',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': 'Chương trình tập phục hồi bài bản sau TPLO, thoát vị đĩa đệm (IVDD) và thoái hóa khớp ở thú cưng lớn tuổi.',
        '412 Oakridge Blvd, Portland, OR': '412 Đại lộ Oakridge, Portland, OR',
        'Reserve &': 'Đặt chỗ &',
        'Senior': 'Chuyên viên cao cấp',
        'Exploratory / Plot Search': 'Thăm dò / Tìm kiếm lô đất',
        'Certified Box-Truss & Hoist Plots': 'Sơ đồ giàn khung & tời nâng được chứng nhận',
        'Rig Plot & Gear Spec': 'Sơ đồ giàn treo & thông số thiết bị',
        'Upper Hypertrophy & Press': 'Phì đại thân trên & bài đẩy (Press)',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'Bản demo tham khảo ENTIU 4.0 (ENTIU-GASTRO-003) — Nước dùng 18 giờ & sốt tare (Mẫu).',
        'Eighteen-Hour Stocks & Aged Tare': 'Nước dùng hầm mười tám giờ & sốt tare ủ lâu năm',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': 'Nồi hầm nước dùng của chúng tôi chạy suốt đêm ở 96 °C cho nước dùng chintan trong và sôi ở 102 °C cho tô paitan béo ngậy. Sốt shio tare muối biển và nước tương shoyu ủ gỗ tuyết tùng được pha theo đơn trong bát gốm ấm.',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': 'Sốt shio tare được ủ trong hũ sành tráng men suốt 14 ngày cùng sò điệp khô và muối biển phơi nắng trước khi phục vụ. Liên hệ quầy (Mẫu): +1 555-0188.',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': 'Mỗi phần mì được trụng theo đơn và vẩy ráo mạnh tay để tinh bột thừa không bao giờ làm loãng sốt tare.',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': 'Nồi nước dùng đóng nắp trước giờ chốt đơn 20 phút hoặc khi bán hết suất 40 tô lúc nửa đêm. Gọi quầy tiếp tân (Mẫu): +1 555-0188.',
        'Pork broth + tare': 'Nước dùng heo + sốt tare',
        'Showing all 3 illustrative pipework & plant installations.': 'Hiển thị tất cả 3 hệ thống đường ống và thiết bị sưởi minh họa.',
        '7.3 kWp + 7.4 kW EV · Bath': '7,3 kWp + 7,4 kW EV · Bath',
        'Submit a commercial': 'Gửi yêu cầu báo giá',
        'engineering RFP': 'kỹ thuật thương mại (RFP)',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': 'Y tá trưởng thú y điều phối hồi sức sau phẫu thuật, xét nghiệm phòng lab và phòng khám sức khỏe cho thú cưng lớn tuổi.',
        'Senior Vitality Plan': 'Gói sức sống cho thú cưng lớn tuổi',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': 'Bảo hiểm cơ bản cộng thêm xét nghiệm máu hàng năm cho thú cưng lớn tuổi, xét nghiệm nước tiểu và đo huyết áp.',
        'Senior Vitality': 'Sức sống thú cưng lớn tuổi',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': 'Phác đồ tiêm phòng bài bản, tầm soát ký sinh trùng và khám sức khỏe định kỳ cho thú cưng lớn tuổi phù hợp rủi ro ngoài trời.',
        'Senior Pet (7+ yrs)': 'Thú cưng lớn tuổi (trên 7 tuổi)',
        'Senior Companion (7+ Years)': 'Thú cưng đồng hành lớn tuổi (7+ năm)',
        'Nurse Weight & Senior Clinics': 'Phòng khám cân nặng & thú cưng lớn tuổi',
        'Senior Osteoarthritis': 'Viêm xương khớp ở thú cưng lớn tuổi',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': 'Lọc các chương trình phục hồi chức năng theo mục tiêu lâm sàng — từ hồi phục phẫu thuật cấp tính đến sự thoải mái cho thú cưng lớn tuổi.',
        'Senior & Arthritis': 'Thú cưng lớn tuổi & Viêm khớp',
        'Senior Joint Comfort Plan': 'Gói chăm sóc khớp cho thú cưng lớn tuổi',
        'Feline & Senior Mobility': 'Vận động cho mèo & thú cưng lớn tuổi',
    },
    'zh-cn': {
        'Request a Soho': '预约苏荷区',
        'chair reservation': '理发席位',
        'Tailored annual boosters, parasite protection, senior blood panels, and microchipping support.': '定制年度加强免疫、寄生虫防护、老年宠物血液检查以及微芯片植入支持。',
        'Senior Pets (7+ yrs):': '老年宠物（7岁以上）：',
        'Structured post-TPLO, IVDD, and senior osteoarthritis conditioning programs.': '针对 TPLO 术后、椎间盘疾病（IVDD）和老年宠物骨关节炎的结构化康复方案。',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': '六级环氧密封、车身手绘腰线（coach-line）遮蔽以及三层镀黄铜与钢制保险杠重新镀铬。',
        'Chair Request': '理发椅预约请求',
        'Plot Region / Postcode *': '地块区域 / 邮政编码 *',
        'Exploratory / Plot Search': '探索性 / 地块搜索',
        'Suspended pale ash treads with brushed steel rods': '带有拉丝钢杆的悬浮浅白蜡木踏步',
        'Rig Plot & Gear Spec': '吊装图与设备规格',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18 小时高汤与酱汁（Tare）— 黑花拉面吧（示例）',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 参考演示 (ENTIU-GASTRO-003) — 18 小时高汤与酱汁 Tare（示例）。',
        'Eighteen-Hour Stocks & Aged Tare': '十八小时高汤与陈酿酱汁（Tare）',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': '我们的高汤锅整夜在 96 °C 下慢熬清澈的清汤（chintan），并以 102 °C 滚煮乳化白汤（paitan）。海盐盐味酱汁（shio tare）与雪松陈酿酱油在温热的陶瓷碗中按单调配。',
        'Tare Salt & Dashi Aging Specs': '盐味酱汁（Tare）与高汤陈酿规格',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': '海盐盐味酱汁（Shio tare）在食用前与干贝及日晒海盐一起在釉面陶罐中陈酿 14 天。吧台咨询（示例）：+1 555-0188。',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': '每份面条按单现煮并用力甩干水分，确保多余淀粉绝不会冲淡酱汁（tare）。',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': '汤锅在最后打烊铃前 20 分钟或午夜限量 40 碗售罄时关闭。吧台咨询（示例）：+1 555-0188。',
        'Pork broth + tare': '猪骨高汤 + 调味酱汁（Tare）',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': '在历史悠久的马车房和花园工作室上采用兼顾遗产保护的选址，并配备铠装 SWA 次干线地沟。',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': '主治兽医护士长，负责协调手术恢复、实验室检查以及老年宠物健康门诊。',
        'Senior Vitality Plan': '老年宠物活力计划',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': '基础保障加年度老年宠物血液筛查、尿液分析和血压检查。',
        'Senior Vitality': '老年宠物活力',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': '针对本地户外风险定制的规范化疫苗接种方案、寄生虫筛查和老年宠物健康检查。',
        'Senior Pet (7+ yrs)': '老年宠物（7岁以上）',
        'Senior Companion (7+ Years)': '老年伴侣宠物（7岁以上）',
        'Nurse Weight & Senior Clinics': '护理体重与老年宠物门诊',
        'Senior Osteoarthritis': '老年宠物骨关节炎',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': '按临床目标筛选我们的康复方案——从急性术后恢复到老年宠物舒适照护。',
        'Senior & Arthritis': '老年宠物及关节炎',
        'Senior Joint Comfort Plan': '老年宠物关节舒适计划',
        'Feline & Senior Mobility': '猫咪和老年宠物行动护理',
    },
    'zh-tw': {
        'chair reservation': '理髮席位',
        '2 Floor Coaches': '2 名現場教練',
        'Six-stage epoxy sealing, coach-line masking, and triple-plated brass and steel bumper re-chroming.': '六級環氧密封、車身手繪腰線（coach-line）遮蔽以及三層鍍黃銅與鋼製保險桿重新鍍鉻。',
        'Chair Request': '理髮椅預約請求',
        'Senior': '資深',
        'Plot Region / Postcode *': '地塊區域 / 郵遞區號 *',
        'Exploratory / Plot Search': '探索性 / 地塊搜尋',
        'Suspended pale ash treads with brushed steel rods': '附拉絲鋼桿的懸浮淺白蠟木踏板',
        'Rig Plot & Gear Spec': '吊裝圖與設備規格',
        '18-Hour Broths & Tare — Kurohana Ramen Bar (Sample)': '18 小時高湯與醬汁（Tare）— 黑花拉麵吧（範例）',
        'ENTIU 4.0 Reference Demo (ENTIU-GASTRO-003) — 18-Hour Broths & Tare (Sample).': 'ENTIU 4.0 參考示範 (ENTIU-GASTRO-003) — 18 小時高湯與醬汁 Tare（範例）。',
        'Eighteen-Hour Stocks & Aged Tare': '十八小時高湯與陳釀醬汁（Tare）',
        'Our stock kettles run overnight at 96 °C for clear chintan broths and a rolling 102 °C boil for emulsified paitan bowls. Sea-salt shio tare and cedar-aged shoyu are blended to order in warmed ceramic bowls.': '我們的高湯鍋整夜以 96 °C 慢熬清澈的清湯（chintan），並以 102 °C 滾煮乳化白湯（paitan）。海鹽鹽味醬汁（shio tare）與雪松陳釀醬油在溫熱的陶瓷碗中現點調配。',
        'Tare Salt & Dashi Aging Specs': '鹽味醬汁（Tare）與高湯陳釀規格',
        'Shio tare rests in glazed stoneware crocks for 14 days with dried scallops and sun-cured sea salt before service. Counter inquiries (Sample): +1 555-0188.': '海鹽鹽味醬汁（Shio tare）在上桌前與乾貝及日曬海鹽一同於釉面陶罐中陳釀 14 天。吧檯洽詢（範例）：+1 555-0188。',
        'Each portion is dropped to order and vigorously shaken dry so excess starch never dilutes the tare.': '每份麵條依單現煮並用力甩乾水分，確保多餘澱粉絕不會稀釋醬汁（tare）。',
        'Kettles close 20 minutes before final bell or when the 40-bowl midnight allocation sells out. Call our counter desk (Sample): +1 555-0188.': '湯鍋在最後打烊鈴前 20 分鐘或午夜限量 40 碗售罄時關閉。吧檯洽詢（範例）：+1 555-0188。',
        'Pork broth + tare': '豬骨高湯 + 調味醬汁（Tare）',
        'Heritage-sensitive siting on coach houses and garden studios with armoured SWA sub-main trenching.': '在歷史悠久的馬車房與花園工作室上採用兼顧文化遺產保護的選址，並配備鎧裝 SWA 次幹線地溝。',
        'Head Veterinary Nurse coordinating theatre recovery, lab work, and senior wellness clinics.': '主治獸醫護理師長，負責協調手術恢復、實驗室檢查與高齡寵物健康門診。',
        'Senior Vitality Plan': '高齡寵物活力計畫',
        'Core coverage plus annual senior blood screen, urinalysis, and blood pressure check.': '基礎保障加年度高齡寵物血液篩檢、尿液分析與血壓檢查。',
        'Senior Vitality': '高齡寵物活力',
        'Structured vaccination protocols, parasite screening, and senior wellness checks tailored to local outdoor risks.': '針對當地戶外風險量身訂製的結構化疫苗接種方案、寄生蟲篩檢與高齡寵物健康檢查。',
        'Senior Companion (7+ Years)': '高齡伴侶寵物（7歲以上）',
        'Nurse Weight & Senior Clinics': '護理師體重管理與高齡寵物門診',
        'Senior Osteoarthritis': '高齡寵物骨關節炎',
        'Filter our rehabilitation programs by clinical goal—from acute surgical recovery to senior comfort.': '依臨床目標篩選復健計畫 — 從急性術後恢復到高齡寵物舒適照護。',
        'Senior & Arthritis': '高齡寵物及關節炎',
        'Senior Joint Comfort Plan': '高齡寵物關節舒適計畫',
        'Feline & Senior Mobility': '貓咪與高齡寵物行動照護',
    },
}

for _i12_lang, _i12_map in _ITER12_UI_TERM_OVERRIDES.items():
    UI_TERM_OVERRIDES.setdefault(_i12_lang, {}).update(_i12_map)

_ITER13_UI_TERM_OVERRIDES: Dict[str, Dict[str, str]] = {
    'ar': {
        'Chair Intake (Demo)': 'استمارة حجز الكرسي (تجريبي)',
        'Standing': 'باقات القص',
        'Cut Passes': 'الدورية',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'قصات سكين فيد بروكلين، الكروب المتدرج والعناية الدقيقة — Fade District Studio (نموذج)',
        'Zero-gap skin fades &': 'تدرجات سكين فيد دقيقة و',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'يقدم Fade District Studio (نموذج) تدرجات ماكينة الحلاقة عالية الدقة وقصات المقص الياباني وتحديد الشفرة الحاد تحت إضاءة نهارية معايرة في بروكلين.',
        'Mid Skin Fade': 'ميد سكين فيد (تدرج متوسط)',
        'Mid Skin Fade (45m)': 'ميد سكين فيد (45 دقيقة)',
        'High & Mid Skin Fades': 'سكين فيد عالي ومتوسط',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'قائمة الفيد — سكين فيد بدون فجوات، بيرست فيد وقصات المقص — Fade District Studio (نموذج)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'سكين فيد بدون فجوات، بيرست فيد وقصات المقص — بإبداع Fade District Studio (نموذج).',
        'Filtered Cut Archive — Fades, Crops & Lineups.': 'أرشيف القصات المصنّف — قصات فيد، كروب وتحديد الخطوط.',
        'Skin Fades': 'قصات سكين فيد',
        'Senior-only craft, rooted in Swiss typographic order.': 'حرفة على مستوى المصممين الكبار فقط، متجذرة في النظام الطباعي السويسري.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'أكاديمية أثيلغارد التنفيذية (نموذج) — القيادة المؤسسية وأتيليه الاستوديو',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'عرض مرجعي ENTIU 4.0 (ENTIU-ACADEMY-002) — أكاديمية أثيلغارد التنفيذية (نموذج). القيادة التوضيحية وأتيليه الاستوديو.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'القيادة التنفيذية · أتيليه صوتي وثقافي',
        'Spring Conservatory': 'البيت الزجاجي الربيعي',
        'Botanical Conservatory': 'البيت الزجاجي النباتي',
        'Botanical Conservatory · Sample Sanctuary': 'البيت الزجاجي النباتي · ملاذ نموذجي',
        'Signature Conservatory Rituals': 'طقوس البيت الزجاجي المميزة',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'تتضمن جميع الجلسات 15 دقيقة من خدمة الشاي الهادئة في البيت الزجاجي قبل وبعد جلستك (أسعار نموذجية).',
        'Full Conservatory Immersion': 'انغماس كامل في البيت الزجاجي',
        'Hold a quiet hour in the conservatory.': 'احجز ساعة هادئة في البيت الزجاجي.',
        'Full Conservatory Immersion (90 min)': 'انغماس كامل في البيت الزجاجي (90 دقيقة)',
        'Conservatory Grown Botanicals': 'نباتات مزروعة في البيت الزجاجي',
        '90 min — Full Conservatory Immersion (£165)': '90 دقيقة — انغماس كامل في البيت الزجاجي (£165)',
        'Half-Day Conservatory Retreats': 'خلوات نصف يوم في البيت الزجاجي',
        'Oversees hydrosol copper-still batches, scalp infusions, and seasonal conservatory tea blends.': 'يشرف على دفعات التقطير النحاسية، ومنقوعات فروة الرأس، ومزيج شاي البيت الزجاجي الموسمي.',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'ملاذ البيت الزجاجي وروحه — منتجع Verdant Botanical (نموذج)',
        'East Rose Terrace & Herbal Tea Conservatory': 'شرفة الورد الشرقية والبيت الزجاجي لشاي الأعشاب',
        'Step into the Conservatory': 'ادخل إلى البيت الزجاجي',
        'Henrik & Clara — Conservatory': 'هنريك وكلارا — البيت الزجاجي',
        'Conservatory Tapestry Room': 'قاعة المنسوجات في البيت الزجاجي',
        'Wedding Tasting Flight ($55)': 'مجموعة تذوق حفلات الزفاف ($55)',
        'Select wine pairing flight': 'اختر مجموعة تذوق النبيذ المرافقة',
        'Nordic & Loire Flight': 'مجموعة تذوق الشمال واللوار',
        'Zero-Proof Shrubs': 'مشروبات الشربات العشبية الخالية من الكحول',
        'Nordic & Loire Flight (£68 Sample):': 'مجموعة تذوق الشمال واللوار (عينة £68):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'يختار الساقي لدينا أكثر من 140 زجاجة من المنتجين إلى جانب مشروبات خلّ الفواكه والأعشاب (shrubs) والشاي المنقوع منزلياً بدون كحول.',
        'Zero-Proof Botanical Flight': 'تشكيلة تذوق نباتية خالية من الكحول',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'دخول مسائي حصري يشمل استقبال المقبلات في الصالة المخملية وتشكيلة تذوق خاصة من القبو.',
        'Roasted Sobacha Tea (Zero-Proof)': 'شاي سوباتشا المحمص (خالٍ من الكحول)',
        'Rosewater & Verjus Zero-Proof Spritz': 'سبريتز ماء الورد والفيرجوس الخالي من الكحول',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'مصفوفة سطح مائل جنوب-غرب بقدرة 6.4 kWp (توضيحية) · خلايا N-Type من الفئة الأولى',
    },
    'cs': {
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Mistři holiči — Senior holiči, rozpis křesel a řemeslné standardy — Barrow & Blade Barbers (ukázka)',
        'Standing': 'Pravidelné',
        'Cut Passes': 'střihové permanentky',
        'Mid Skin Fade': 'Střední Skin Fade',
        'High & Mid Skin Fades': 'Vysoký a střední Skin Fade',
        'Burst & Drop Fades': 'Burst & Drop Fade',
        'Full Fade + Beard Reset': 'Kompletní Fade + úprava vousů',
        'Fade Menu &': 'Nabídka Fade &',
        'Filtered Cut Archive — Fades, Crops & Lineups.': 'Filtrovaný archiv střihů — Fade, Crop & kontury.',
        'Skin Fades': 'Skin Fade střihy',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Členství — měsíční střihové permanentky, prioritní termíny a výhody týmu — Fade District Studio (ukázka)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Měsíční střihové permanentky, prioritní termíny a výhody týmu.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Řemeslo výhradně seniorních designérů, zakořeněné ve švýcarském typografickém řádu.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (ukázka) — Firemní vedení a studiový ateliér',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Referenční demo ENTIU 4.0 (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (ukázka). Ukázkový program vedení a studiového ateliéru.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Exekutivní leadership · Akustický a kulturní ateliér',
        'Spring Conservatory': 'Jarní zimní zahrada',
        'Botanical Conservatory': 'Botanická zimní zahrada',
        'Conservatory Grown Botanicals': 'Byliny pěstované v zimní zahradě',
        '90 min — Full Conservatory Immersion (£165)': '90 min — Úplné ponoření v zimní zahradě (165 £)',
        'Half-Day Conservatory Retreats': 'Půldenní pobyty v zimní zahradě',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'Útočiště a étos zimní zahrady — Verdant Botanical Spa (ukázka)',
        'East Rose Terrace & Herbal Tea Conservatory': 'Terasa East Rose a zimní zahrada s bylinným čajem',
        'Step into the Conservatory': 'Vstupte do zimní zahrady',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Zimní zahrada',
        'Wedding Tasting Flight ($55)': 'Svatební degustační sada ($55)',
        'Select wine pairing flight': 'Vybrat degustační sadu vín',
        'Nordic & Loire Flight': 'Degustační sada Seversko & Loira',
        'Nordic & Loire Flight (£68 Sample):': 'Degustační sada Seversko & Loira (ukázka 68 £):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Náš sommelier vybírá přes 140 lahví od vinařů spolu s domácími nealkoholickými ovocnými nápoji (shrubs) a čaji.',
        'Zero-Proof Botanical Flight': 'Nealkoholická botanická degustační sada',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Exkluzivní večerní vstup včetně aperitivu v sametovém salonku a degustační sady ze sklepa na míru.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Pražený čaj Sobacha (nealkoholický)',
    },
    'da': {
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Mesterbarberer — Seniorbarberer, stoloversigt & håndværksstandarder — Barrow & Blade Barbers (eksempel)',
        'Standing': 'Faste',
        'Cut Passes': 'klippekort',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Brooklyn Skin Fades, teksturerede crops & præcisionspleje — Fade District Studio (eksempel)',
        'Zero-gap skin fades &': 'Helt tætte skin fades og',
        'Mid Skin Fade': 'Mid Skin Fade',
        'Mid Skin Fade (45m)': 'Mid Skin Fade (45 min.)',
        'High & Mid Skin Fades': 'High & Mid Skin Fades',
        'Filtered Cut Archive — Fades, Crops & Lineups.': 'Filtreret klippearkiv — fades, crops & lineups.',
        'Skin Fades': 'Skin Fades',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Månedlige klippekort, prioriterede tider & barberfordele.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Håndværk udelukkende af senior-designere, forankret i schweizisk typografisk orden.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (eksempel) — Virksomhedsledelse & Studiepavillon',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0-referencedemo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (eksempel). Illustrativ ledelse & studiepavillon.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Direktionsledelse · Akustisk & Kulturel Studiepavillon',
        'Spring Conservatory': 'Forårsvinterhave',
        'Botanical Conservatory': 'Botanisk vinterhave',
        'Botanical Conservatory · Sample Sanctuary': 'Botanisk vinterhave · Eksempel-helligdom',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Dagslys-vielsesløfter i vinterhaven indrammet af levende oliventræer og akustiske strygetrioer.',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Vinterhaven',
        'Wedding Tasting Flight ($55)': 'Bryllups-smagesæt ($55)',
        'Select wine pairing flight': 'Vælg vinparrings-smagesæt',
        'Nordic & Loire Flight': 'Nordisk & Loire smagesæt',
        'Nordic & Loire Flight (£68 Sample):': 'Nordisk & Loire smagesæt (£68 eksempel):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Vores sommelier udvælger 140+ producentflasker samt husets alkoholfrie drikke (shrubs) og infuserede teer.',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Eksklusiv aftenadgang inklusive aperitif i fløjlsloungen og skræddersyet kældersmagesæt.',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': 'Stejlhældende sneafvisende paneler med automatisk 2-leders biodieselgenerator-backup.',
        'Hold a quiet hour in the conservatory.': 'Hold en rolig time i vinterhaven.',
        'Conservatory Grown Botanicals': 'Botaniske urter dyrket i vinterhaven',
        '90 min — Full Conservatory Immersion (£165)': '90 min — Fuld vinterhaveoplevelse (£165)',
        'Step into the Conservatory': 'Træd ind i vinterhaven',
    },
    'de': {
        'Chair Architecture': 'Stuhl-Architektur',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Meisterbarbiere – Senior-Barbiere, Stuhl-Dienstplan & Handwerksstandards – Barrow & Blade Barbers (Beispiel)',
        'Senior Barbers, Chair Roster & Craft Standards.': 'Senior-Barbiere, Stuhl-Dienstplan & Handwerksstandards.',
        'Standing': 'Dauer-',
        'Cut Passes': 'Haarschnitt-Pässe',
        'Zero-gap skin fades &': 'Übergangslose Skin-Fades und',
        'High & Mid Skin Fades': 'High & Mid Skin Fades',
        'Full Fade + Beard Reset': 'Kompletter Fade + Bart-Reset',
        'Filtered Cut Archive — Fades, Crops & Lineups.': 'Gefiltertes Schnittarchiv — Fades, Crops & Lineups.',
        'Skin Fades': 'Skin Fades',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Monatliche Schnitt-Pässe, Prioritätstermine und Barber-Vorteile.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Handwerk ausschließlich durch Senior-Designer, verwurzelt in der Schweizer typografischen Ordnung.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (Beispiel) – Unternehmensführung & Studio-Pavillon',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 Referenz-Demo (ENTIU-ACADEMY-002) – Aethelgard Executive Academy (Beispiel). Illustrativer Führungs- & Studio-Pavillon.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Führungskräfte · Akustik- & Kultur-Pavillon',
        'Spring Conservatory': 'Frühlings-Wintergarten',
        'Botanical Conservatory': 'Botanischer Wintergarten',
        'East Rose Terrace & Herbal Tea Conservatory': 'East Rose Terrace & Kräutertee-Wintergarten',
        'Henrik & Clara — Conservatory': 'Henrik & Clara – Wintergarten',
        'Wedding Tasting Flight ($55)': 'Hochzeits-Degustationsset ($55)',
        'Select wine pairing flight': 'Weinbegleitungs-Tasting auswählen',
        'Nordic & Loire Flight': 'Nordic & Loire Tasting-Set',
        'Nordic & Loire Flight (£68 Sample):': 'Nordic & Loire Tasting-Set (68 £ Beispiel):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Unser Sommelier kuratiert über 140 Winzerflaschen sowie hausgemachte alkoholfreie Trinkessig-Infusionen (Shrubs) und Tees.',
        'Zero-Proof Botanical Flight': 'Alkoholfreies Botanik-Tasting-Set',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Exklusiver Abendzugang inklusive Aperitif-Empfang in der Velvet Lounge und individuellem Keller-Tasting.',
    },
    'el': {
        'Hold Chair Request': 'Κράτηση Θέσης Καρέκλας',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Κορυφαίοι Κουρείς — Έμπειροι Κουρείς, Πρόγραμμα Καρεκλών & Πρότυπα Τέχνης — Barrow & Blade Barbers (Δείγμα)',
        'Whitmore & Sterling LLP (Sample) advises UK mid-market groups, regulated subsidiaries, and international holding companies on statutory audit, transfer pricing, and HMRC compliance from Bishopsgate.': 'Η Whitmore & Sterling LLP (Δείγμα) συμβουλεύει μεσαίου μεγέθους ομίλους του ΗΒ, εποπτευόμενες θυγατρικές και διεθνείς εταιρείες συμμετοχών για υποχρεωτικούς ελέγχους, ενδοομιλικές τιμολογήσεις και συμμόρφωση HMRC από το Bishopsgate.',
        'ENTIU 4.0 Reference Demo (ENTIU-HOTEL-003) — The Mercer Quarter Hotel (Sample). Illustrative urban boutique hotel.': 'Επίδειξη Αναφοράς ENTIU 4.0 (ENTIU-HOTEL-003) — The Mercer Quarter Hotel (Δείγμα). Ενδεικτικό αστικό μπουτίκ ξενοδοχείο.',
        'Standing': 'Μόνιμα',
        'Cut Passes': 'Πάσα Κουρέματος',
        'Zero-gap skin fades &': 'Κούρεμα μηδενικού σβησίματος (skin fade) &',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'Το Fade District Studio (Δείγμα) εκτελεί σβησίματα κουρευτικής μηχανής υψηλής ακρίβειας, κουρέματα crop με ιαπωνικό ψαλίδι και κοφτερές γραμμές ξυραφιού κάτω από βαθμονομημένο φωτισμό ημέρας στο Μπρούκλιν.',
        'Mid Skin Fade': 'Mid Skin Fade',
        'Mid Skin Fade (45m)': 'Mid Skin Fade (45λ)',
        'High & Mid Skin Fades': 'High & Mid Skin Fades',
        'Skin Fades': 'Skin Fades',
        'Senior-only craft, rooted in Swiss typographic order.': 'Τέχνη αποκλειστικά από ανώτερους σχεδιαστές, ριζωμένη στην ελβετική τυπογραφική τάξη.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (Δείγμα) — Εταιρική Ηγεσία & Στούντιο Ατελιέ',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Επίδειξη Αναφοράς ENTIU 4.0 (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Δείγμα). Ενδεικτικό στούντιο ηγεσίας & ατελιέ.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Ανώτατη Ηγεσία · Ακουστικό & Πολιτιστικό Ατελιέ',
        'Spring Conservatory': 'Ανοιξιάτικο Θερμοκήπιο',
        'Botanical Conservatory': 'Βοτανικό Θερμοκήπιο',
        'Botanical Conservatory · Sample Sanctuary': 'Βοτανικό Θερμοκήπιο · Δείγμα Καταφυγίου',
        'Signature Conservatory Rituals': 'Χαρακτηριστικές Τελετουργίες Θερμοκηπίου',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Όλες οι συνεδρίες περιλαμβάνουν 15 λεπτά ήρεμης εξυπηρέτησης τσαγιού στο θερμοκήπιο πριν και μετά τη θεραπεία σας (τιμές δείγματος).',
        'Full Conservatory Immersion': 'Πλήρης Εμπειρία Θερμοκηπίου',
        'Hold a quiet hour in the conservatory.': 'Κρατήστε μια ήσυχη ώρα στο θερμοκήπιο.',
        'Full Conservatory Immersion (90 min)': 'Πλήρης Εμπειρία Θερμοκηπίου (90 λεπτά)',
        'Conservatory Grown Botanicals': 'Βότανα Καλλιεργημένα στο Θερμοκήπιο',
        '90 min — Full Conservatory Immersion (£165)': '90 λεπτά — Πλήρης Εμπειρία Θερμοκηπίου (165 £)',
        'Half-Day Conservatory Retreats': 'Ημιήμερα Προγράμματα Χαλάρωσης στο Θερμοκήπιο',
        'Step into the Conservatory': 'Μπείτε στο Θερμοκήπιο',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Θερμοκήπιο',
        'Conservatory Tapestry Room': 'Αίθουσα Ταπισερί Θερμοκηπίου',
        'Conservatory & Gardens · Up to 140 Guests': 'Θερμοκήπιο & Κήποι · Έως 140 επισκέπτες',
        'Wedding Tasting Flight ($55)': 'Σετ Γευσιγνωσίας Γάμου ($55)',
        'Select wine pairing flight': 'Επιλέξτε σετ συνδυασμού κρασιών',
        'Nordic & Loire Flight': 'Σετ Γευσιγνωσίας Nordic & Loire',
        'Zero-Proof Shrubs': 'Μη αλκοολούχα ποτά (Shrubs)',
        'Nordic & Loire Flight (£68 Sample):': 'Σετ Γευσιγνωσίας Nordic & Loire (£68 Δείγμα):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Ο σομελιέ μας επιμελείται 140+ φιάλες παραγωγών μαζί με σπιτικά μη αλκοολούχα σιρόπια ξυδιού φρούτων (shrubs) και τσάγια.',
        'Zero-Proof Botanical Flight': 'Μη αλκοολούχο Βοτανικό Σετ Γευσιγνωσίας',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Αποκλειστική βραδινή πρόσβαση με απεριτίφ στο velvet lounge και εξατομικευμένο σετ γευσιγνωσίας κελαριού.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Καβουρδισμένο τσάι Sobacha (Μη αλκοολούχο)',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': 'Πάνελ μεγάλης κλίσης που απομακρύνουν το χιόνι με αυτόματη εφεδρική γεννήτρια βιοντίζελ 2 συρμάτων.',
    },
    'es': {
        'Core Chair': 'Sillón principal ·',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Maestros barberos — Barberos sénior, turno de sillones y estándares de oficio — Barrow & Blade Barbers (muestra)',
        'Senior Barbers, Chair Roster & Craft Standards.': 'Barberos sénior, turno de sillones y estándares de oficio.',
        'Standing': 'Bonos mensuales',
        'Cut Passes': 'de corte',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Degradados Skin Fade en Brooklyn, cortes texturizados y barbería de precisión — Fade District Studio (muestra)',
        'Zero-gap skin fades &': 'Degradados a cero (skin fade) y',
        'Mid Skin Fade': 'Skin Fade medio',
        'Mid Skin Fade (45m)': 'Skin Fade medio (45 min)',
        'High & Mid Skin Fades': 'Skin Fades altos y medios',
        'Burst & Drop Fades': 'Degradados Burst & Drop Fade',
        'Full Fade + Beard Reset': 'Degradado completo + arreglo de barba',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menú Fade — Skin Fades a cero, Burst Fades y cortes a tijera — Fade District Studio (muestra)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Skin Fades a cero, Burst Fades y cortes a tijera — realizados por Fade District Studio (muestra).',
        'Skin Fades': 'Skin Fades',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Membresía — Bonos mensuales de corte, turnos prioritarios y ventajas del equipo — Fade District Studio (muestra)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Bonos mensuales de corte, turnos prioritarios y ventajas del equipo.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Oficio exclusivamente de diseñadores sénior, arraigado en el orden tipográfico suizo.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (muestra) — Liderazgo corporativo y Pabellón de Estudio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demo de referencia ENTIU 4.0 (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (muestra). Programa ilustrativo de liderazgo y pabellón de estudio.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Liderazgo ejecutivo · Pabellón acústico y cultural',
        'Spring Conservatory': 'Invernadero de primavera',
        'Botanical Conservatory': 'Invernadero botánico',
        'Half-Day Conservatory Retreats': 'Retiros de medio día en el invernadero',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'Santuario y ethos del invernadero — Verdant Botanical Spa (muestra)',
        'Step into the Conservatory': 'Entra en el invernadero',
        'Henrik & Clara — Conservatory': 'Henrik y Clara — Invernadero',
        'Conservatory Tapestry Room': 'Sala de tapices del invernadero',
        'Conservatory & Gardens · Up to 140 Guests': 'Invernadero y jardines · Hasta 140 invitados',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Nuestro sumiller selecciona más de 140 botellas de productor junto con bebidas artesanales sin alcohol (shrubs) e infusiones de la casa.',
        'Zero-Proof Botanical Flight': 'Degustación botánica sin alcohol',
        'Roasted Sobacha Tea (Zero-Proof)': 'Té Sobacha tostado (sin alcohol)',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Conjunto ilustrativo en cubierta inclinada suroeste de 6,4 kWp · Celdas tipo N de nivel 1',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': 'Paneles de alta inclinación para evacuación de nieve con respaldo automático de generador biodiésel de 2 hilos.',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Acceso nocturno exclusivo con recepción de aperitivo en el salón Velvet y cata personalizada de bodega.',
    },
    'es-mx': {
        'Core Chair': 'Sillón principal ·',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Maestros barberos — Barberos sénior, turno de sillas y estándares de oficio — Barrow & Blade Barbers (muestra)',
        'Senior Barbers, Chair Roster & Craft Standards.': 'Barberos sénior, turno de sillas y estándares de oficio.',
        'Standing': 'Bonos mensuales',
        'Cut Passes': 'de corte',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Skin Fades de Brooklyn, cortes texturizados y barbería de precisión — Fade District Studio (muestra)',
        'Zero-gap skin fades &': 'Skin fades a cero y',
        'Mid Skin Fade': 'Skin Fade medio',
        'Mid Skin Fade (45m)': 'Skin Fade medio (45 min)',
        'High & Mid Skin Fades': 'Skin Fades altos y medios',
        'Burst & Drop Fades': 'Burst & Drop Fades',
        'Full Fade + Beard Reset': 'Fade completo + arreglo de barba',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menú Fade — Skin Fades a cero, Burst Fades y cortes con tijera — Fade District Studio (muestra)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Skin Fades a cero, Burst Fades y cortes con tijera — realizados por Fade District Studio (muestra).',
        'Skin Fades': 'Skin Fades',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Membresía — Bonos mensuales de corte, horarios prioritarios y ventajas del equipo — Fade District Studio (muestra)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Bonos mensuales de corte, horarios prioritarios y ventajas del equipo.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Oficio exclusivamente de diseñadores sénior, arraigado en el orden tipográfico suizo.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Academia Ejecutiva Aethelgard (muestra) — Liderazgo corporativo y Pabellón de Estudio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demo de referencia ENTIU 4.0 (ENTIU-ACADEMY-002) — Academia Ejecutiva Aethelgard (muestra). Programa ilustrativo de liderazgo y pabellón de estudio.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Liderazgo ejecutivo · Pabellón acústico y cultural',
        'Spring Conservatory': 'Invernadero de primavera',
        'Botanical Conservatory': 'Invernadero botánico',
        'Half-Day Conservatory Retreats': 'Retiros de medio día en el invernadero',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'Santuario y ethos del invernadero — Verdant Botanical Spa (muestra)',
        'Step into the Conservatory': 'Entra al invernadero',
        'Henrik & Clara — Conservatory': 'Henrik y Clara — Invernadero',
        'Conservatory Tapestry Room': 'Sala de tapices del invernadero',
        'Conservatory & Gardens · Up to 140 Guests': 'Invernadero y jardines · Hasta 140 invitados',
        'Wedding Tasting Flight ($55)': 'Selección de degustación para bodas ($55)',
        'Select wine pairing flight': 'Seleccionar degustación de maridaje de vinos',
        'Nordic & Loire Flight': 'Degustación Nórdica y del Loira',
        'Nordic & Loire Flight (£68 Sample):': 'Degustación Nórdica y del Loira (Muestra £68):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Nuestro sommelier selecciona más de 140 botellas de productor junto con bebidas artesanales sin alcohol (shrubs) y tés de la casa.',
        'Zero-Proof Botanical Flight': 'Degustación botánica sin alcohol',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Acceso nocturno exclusivo que incluye recepción con aperitivo en el salón Velvet y degustación personalizada de cava.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Té sobacha tostado (sin alcohol)',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': 'Paneles de alta inclinación para deslizamiento de nieve con respaldo automático de generador biodiésel de 2 hilos.',
    },
    'fi': {
        'Chair Tariff': 'Tuolihinnasto',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Mestariparturit — Vanhemmat parturit, tuolivuorot ja käsityöstandardit — Barrow & Blade Barbers (näyte)',
        'Standing': 'Jatkuvat',
        'Cut Passes': 'leikkauspassit',
        'Mid Skin Fade': 'Mid Skin Fade',
        'Mid Skin Fade (45m)': 'Mid Skin Fade (45 min)',
        'High & Mid Skin Fades': 'High & Mid Skin Fadet',
        'Skin Fades': 'Skin Fadet',
        'Senior-only craft, rooted in Swiss typographic order.': 'Vain kokeneiden senior-suunnittelijoiden käsityötä, juurtunut sveitsiläiseen typografiseen järjestykseen.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (näyte) — Yritysjohto & Studiopaviljonki',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 -referenssidemo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (näyte). Havainnollinen johto- ja studiopaviljonki.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Johtajuus · Akustinen & kulttuurinen paviljonki',
        'Spring Conservatory': 'Keväinen viherhuone',
        'Botanical Conservatory': 'Kasvitieteellinen viherhuone',
        'Botanical Conservatory · Sample Sanctuary': 'Kasvitieteellinen viherhuone · Näytekeidas',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Päivänvalossa kylpevän viherhuoneen vihkivalat elävien oliivipuiden ja akustisten jousitrioiden kehystäminä.',
        'East Rose Terrace & Herbal Tea Conservatory': 'East Rose Terrace & Yrttiteeviherhuone',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Viherhuone',
        'Wedding Tasting Flight ($55)': 'Häämaistelulajitelma ($55)',
        'Select wine pairing flight': 'Valitse viiniparituksen maistelulajitelma',
        'Nordic & Loire Flight': 'Pohjoismainen & Loire -maistelulajitelma',
        'Nordic & Loire Flight (£68 Sample):': 'Pohjoismainen & Loire -maistelulajitelma (68 £ näyte):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Sommelierimme valikoi yli 140 pientuottajapulloa sekä talon alkoholittomia etikkajuomia (shrubs) ja haudutettuja teelaatuja.',
        'Zero-Proof Botanical Flight': 'Alkoholiton kasvipohjainen maistelulajitelma',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Eksklusiivinen iltapääsy, joka sisältää aperitiivivastaanoton Velvet-loungessa ja räätälöidyn kellarimaistelun.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Paahdettu Sobacha-tee (alkoholiton)',
        'Signature Conservatory Rituals': 'Nimikkovalikoima talvipuutarharituaaleja',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Kaikkiin hoitoihin sisältyy 15 minuuttia rauhallista teetarjoilua talvipuutarhassa ennen hoitoa ja sen jälkeen (esimerkkihinnoittelu).',
        'Full Conservatory Immersion': 'Täysi talvipuutarhaelämys',
        'Hold a quiet hour in the conservatory.': 'Varaa rauhallinen tunti talvipuutarhassa.',
        'Full Conservatory Immersion (90 min)': 'Täysi talvipuutarhaelämys (90 min)',
        'Conservatory Grown Botanicals': 'Talvipuutarhassa kasvatetut yrtit',
        '90 min — Full Conservatory Immersion (£165)': '90 min — Täysi talvipuutarhaelämys (£165)',
        'Half-Day Conservatory Retreats': 'Puolen päivän talvipuutarharetriitit',
        'Step into the Conservatory': 'Astu talvipuutarhaan',
        'Conservatory Tapestry Room': 'Talvipuutarhan gobeliinisali',
    },
    'fr': {
        'Barrow & Blade · Book Chair': 'Barrow & Blade · Réserver un fauteuil',
        'Core Chair': 'Fauteuil ·',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': "Maîtres barbiers — Barbiers seniors, planning des fauteuils et standards d'artisanat — Barrow & Blade Barbers (exemple)",
        'Standing': 'Abonnements',
        'Cut Passes': 'de coupe mensuels',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Dégradés à blanc (Skin Fades) de Brooklyn, coupes texturées et soins de précision — Fade District Studio (exemple)',
        'Zero-gap skin fades &': 'Dégradés à blanc (skin fades) à zéro &',
        'Inspect Full Fade Menu →': 'Voir le menu complet des dégradés →',
        'Mid Skin Fade': 'Dégradé à blanc moyen (Mid Skin Fade)',
        'Mid Skin Fade (45m)': 'Dégradé à blanc moyen (45 min)',
        'All fades finished with matte clay or curl-defining tonic.': 'Tous les dégradés sont finalisés à l’argile mate ou au tonique définissant les boucles.',
        'High & Mid Skin Fades': 'Dégradés à blanc hauts & moyens',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menu Dégradés — Skin Fades à zéro, Burst Fades & coupes aux ciseaux — Fade District Studio (exemple)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Skin Fades à zéro, Burst Fades & coupes aux ciseaux — signés Fade District Studio (exemple).',
        'Skin Fades': 'Dégradés à blanc (Skin Fades)',
        'Senior-only craft, rooted in Swiss typographic order.': "Savoir-faire exclusivement assuré par des designers seniors, ancré dans l'ordre typographique suisse.",
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': "Académie exécutive Aethelgard (exemple) — Leadership d'entreprise et Pavillon d'atelier",
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': "Démo de référence ENTIU 4.0 (ENTIU-ACADEMY-002) — Académie exécutive Aethelgard (exemple). Leadership illustratif et pavillon d'atelier.",
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Leadership exécutif · Pavillon acoustique et culturel',
        'Spring Conservatory': 'Verrière de printemps',
        'Botanical Conservatory': 'Verrière botanique',
        'Botanical Conservatory · Sample Sanctuary': 'Verrière botanique · Sanctuaire exemple',
        'Signature Conservatory Rituals': 'Rituels signatures sous verrière',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Toutes les séances incluent 15 minutes de service de thé au calme sous la verrière avant et après votre soin (tarifs exemple).',
        'Full Conservatory Immersion': 'Immersion complète sous verrière',
        'Hold a quiet hour in the conservatory.': 'Réservez une heure au calme sous la verrière.',
        'Full Conservatory Immersion (90 min)': 'Immersion complète sous verrière (90 min)',
        'Conservatory Grown Botanicals': 'Plantes cultivées sous serre',
        '90 min — Full Conservatory Immersion (£165)': '90 min — Immersion complète sous verrière (165 £)',
        'Half-Day Conservatory Retreats': "Retraites d'une demi-journée sous verrière",
        'East Rose Terrace & Herbal Tea Conservatory': 'Terrasse East Rose et verrière à tisanes',
        'Step into the Conservatory': 'Entrez dans la verrière',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Verrière',
        'Conservatory Tapestry Room': 'Salon des tapisseries de la verrière',
        'Conservatory & Gardens · Up to 140 Guests': "Verrière et jardins · Jusqu'à 140 invités",
        'Wedding Tasting Flight ($55)': 'Sélection dégustation de mariage ($55)',
        'Select wine pairing flight': 'Sélectionner la formule d’accords mets et vins',
        'Nordic & Loire Flight': 'Dégustation Nordique & Loire',
        'Nordic & Loire Flight (£68 Sample):': 'Dégustation Nordique & Loire (exemple 68 £) :',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Notre sommelier sélectionne plus de 140 bouteilles de vignerons ainsi que des infusions et boissons sans alcool (shrubs) préparées maison.',
        'Zero-Proof Botanical Flight': 'Dégustation botanique sans alcool',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Accès exclusif en soirée incluant un apéritif au salon de velours et une dégustation de cave sur mesure.',
        'Rosewater & Verjus Zero-Proof Spritz': 'Spritz sans alcool à l’eau de rose et au verjus',
    },
    'fr-ca': {
        'Barrow & Blade · Book Chair': 'Barrow & Blade · Réserver un fauteuil',
        'Core Chair': 'Fauteuil ·',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': "Maîtres barbiers — Barbiers seniors, horaire des fauteuils et standards d'artisanat — Barrow & Blade Barbers (exemple)",
        'Senior Barbers, Chair Roster & Craft Standards.': "Barbiers seniors, horaire des fauteuils et standards d'artisanat.",
        'Standing': 'Abonnements',
        'Cut Passes': 'de coupe mensuels',
        'Mid Skin Fade': 'Dégradé à blanc moyen (Mid Skin Fade)',
        'Mid Skin Fade (45m)': 'Dégradé à blanc moyen (45 min)',
        'High & Mid Skin Fades': 'Dégradés à blanc hauts et moyens',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menu Dégradés — Skin Fades à zéro, Burst Fades et coupes aux ciseaux — Fade District Studio (exemple)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Skin Fades à zéro, Burst Fades et coupes aux ciseaux — réalisés par Fade District Studio (exemple).',
        'Skin Fades': 'Dégradés à blanc (Skin Fades)',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Adhésion — Abonnements de coupe mensuels, plages prioritaires et avantages de l’équipe — Fade District Studio (exemple)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Abonnements de coupe mensuels, plages prioritaires et avantages de l’équipe.',
        'Senior-only craft, rooted in Swiss typographic order.': "Savoir-faire exclusivement assuré par des designers seniors, ancré dans l'ordre typographique suisse.",
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': "Académie exécutive Aethelgard (exemple) — Leadership d'entreprise et Pavillon d'atelier",
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': "Démo de référence ENTIU 4.0 (ENTIU-ACADEMY-002) — Académie exécutive Aethelgard (exemple). Leadership illustratif et pavillon d'atelier.",
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Leadership exécutif · Pavillon acoustique et culturel',
        'Spring Conservatory': 'Verrière de printemps',
        'Botanical Conservatory': 'Verrière botanique',
        'Botanical Conservatory · Sample Sanctuary': 'Verrière botanique · Sanctuaire exemple',
        'Signature Conservatory Rituals': 'Rituels signatures sous verrière',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Toutes les séances comprennent 15 minutes de service de thé au calme sous la verrière avant et après votre soin (tarification exemple).',
        'Full Conservatory Immersion': 'Immersion complète sous verrière',
        'Hold a quiet hour in the conservatory.': 'Réservez une heure au calme dans la verrière.',
        'Full Conservatory Immersion (90 min)': 'Immersion complète sous verrière (90 min)',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': "Vœux sous verrière baignée de lumière, encadrés d'oliviers vivants et de trios à cordes acoustiques.",
        'Conservatory Grown Botanicals': 'Plantes cultivées en serre',
        '90 min — Full Conservatory Immersion (£165)': '90 min — Immersion complète sous verrière (165 £)',
        'Half-Day Conservatory Retreats': "Retraites d'une demi-journée sous verrière",
        'East Rose Terrace & Herbal Tea Conservatory': 'Terrasse East Rose et verrière de tisanes',
        'Step into the Conservatory': 'Entrez dans la verrière',
        'Henrik & Clara — Conservatory': 'Henrik et Clara — Verrière',
        'Conservatory Tapestry Room': 'Salle des tapisseries de la verrière',
        'Conservatory & Gardens · Up to 140 Guests': "Verrière et jardins · Jusqu'à 140 invités",
        'Wedding Tasting Flight ($55)': 'Sélection dégustation de mariage ($55)',
        'Nordic & Loire Flight': 'Dégustation Nord et Loire',
        'Nordic & Loire Flight (£68 Sample):': 'Dégustation Nord et Loire (exemple 68 £) :',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Notre sommelier sélectionne plus de 140 bouteilles de vignerons ainsi que des boissons sans alcool (shrubs) et des thés infusés maison.',
        'Zero-Proof Botanical Flight': 'Dégustation botanique sans alcool',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Accès exclusif en soirée comprenant un apéritif au salon de velours et une dégustation de cave personnalisée.',
        'Rosewater & Verjus Zero-Proof Spritz': 'Spritz sans alcool à l’eau de rose et au verjus',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Installation illustrative en pente sud-ouest de 6,4 kWc · Cellules de type N de niveau 1',
    },
    'he': {
        'Standing': 'מנויי תספורת',
        'Cut Passes': 'קבועים',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'סקין פייד ברוקלין, קרופ מדורג וטיפוח מדויק — Fade District Studio (דוגמה)',
        'Zero-gap skin fades &': 'סקין פייד אפס מדויק &',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'Fade District Studio (דוגמה) מבצע דירוגי מכונה מדויקים, תספורות קרופ במספריים יפניים וקווי תער חדים תחת תאורת יום מכוילת בברוקלין.',
        'Mid Skin Fade': 'מיד סקין פייד (Mid Skin Fade)',
        'Mid Skin Fade (45m)': 'מיד סקין פייד (45 דק׳)',
        'High & Mid Skin Fades': 'סקין פייד גבוה ובינוני',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'תפריט פייד — סקין פייד אפס, ברסט פייד וקרופ במספריים — Fade District Studio (דוגמה)',
        'Skin Fades': 'סקין פייד (Skin Fades)',
        'Senior-only craft, rooted in Swiss typographic order.': 'מלאכת מחשבת של מעצבים בכירים בלבד, המושרשת בסדר הטיפוגרפי השוויצרי.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'אקדמיית ניהול אתלגרד (דוגמה) — מנהיגות תאגידית וביתן סטודיו',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'הדגמת ייחוס ENTIU 4.0 (ENTIU-ACADEMY-002) — אקדמיית ניהול אתלגרד (דוגמה). מנהיגות להמחשה וביתן סטודיו.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'מנהיגות ניהולית · ביתן אקוסטי ותרבותי',
        'Spring Conservatory': 'חממת האביב',
        'Botanical Conservatory': 'חממה בוטנית',
        'Botanical Conservatory · Sample Sanctuary': 'חממה בוטנית · מקלט לדוגמה',
        'Signature Conservatory Rituals': 'טקסי חתימה בחממה',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'כל המפגשים כוללים 15 דקות של שירות תה שקט בחממה לפני ואחרי הטיפול (תמחור לדוגמה).',
        'Full Conservatory Immersion': 'חוויית חממה מלאה',
        'Hold a quiet hour in the conservatory.': 'שריינו שעה שקטה בחממה.',
        'Full Conservatory Immersion (90 min)': 'חוויית חממה מלאה (90 דקות)',
        'Conservatory Grown Botanicals': 'צמחים שגדלו בחממה',
        '90 min — Full Conservatory Immersion (£165)': '90 דקות — חוויית חממה מלאה (165 £)',
        'Half-Day Conservatory Retreats': 'ריטריטים של חצי יום בחממה',
        'Step into the Conservatory': 'היכנסו אל החממה',
        'Henrik & Clara — Conservatory': 'הנריק וקלרה — החממה',
        'Conservatory Tapestry Room': 'חדר השטיחים של החממה',
        'Friday welcome supper, Saturday marquee or hall reception, and Sunday conservatory brunch with full production crew.': "ארוחת ערב קבלת פנים בשישי, קבלת פנים בשבת באוהל או באולם, ובראנץ' בחממה ביום ראשון עם צוות הפקה מלא.",
        'Wedding Tasting Flight ($55)': 'סט טעימות לחתונה ($55)',
        'Select wine pairing flight': 'בחירת סט התאמת יינות',
        'Nordic & Loire Flight': 'סט טעימות נורדי ולואר',
        'Zero-Proof Shrubs': 'משקאות שראב (Shrubs) ללא אלכוהול',
        'Nordic & Loire Flight (£68 Sample):': 'סט טעימות נורדי ולואר (דוגמה 68 £):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'הסומלייה שלנו אוצר למעלה מ-140 בקבוקי יקב לצד משקאות שראב (shrubs) וחליטות תה ביתיות ללא אלכוהול.',
        'Zero-Proof Botanical Flight': 'סט טעימות בוטני ללא אלכוהול',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'כניסת ערב בלעדית הכוללת קבלת אפריטיף בטרקלין הקטיפה וסט טעימות מרתף מותאם אישית.',
        'Roasted Sobacha Tea (Zero-Proof)': 'תה סובאצ׳ה קלוי (ללא אלכוהול)',
    },
    'hi': {
        'Chairs 1 & 2 held daily for Soho walk-ins.': 'सोहो में वॉक-इन ग्राहकों के लिए चेयर 1 और 2 प्रतिदिन आरक्षित रहती हैं।',
        'Chair Tariff': 'चेयर दर सूची',
        'Chairs 1 & 2 Held Daily': 'चेयर 1 और 2 प्रतिदिन आरक्षित',
        'Standing': 'नियमित',
        'Cut Passes': 'कट पास',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'फेड डिस्ट्रिक्ट स्टूडियो (नमूना) ब्रुकलिन में कैलिब्रेटेड डेलाइट लाइटिंग के तहत उच्च-सटीकता वाले क्लिपर फेड, जापानी कैंची क्रॉप कट और शार्प रेज़र लाइनअप करता है।',
        'High & Mid Skin Fades': 'हाई और मिड स्किन फेड',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'फेड मेनू — ज़ीरो-गैप स्किन फेड, बर्स्ट फेड और कैंची क्रॉप कट — फेड डिस्ट्रिक्ट स्टूडियो (नमूना)',
        'Skin Fades': 'स्किन फेड',
        'Senior-only craft, rooted in Swiss typographic order.': 'स्विस टाइपोग्राफिक व्यवस्था में निहित, केवल अनुभवी सीनियर डिज़ाइनरों की शिल्प कौशल।',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'एथेलगार्ड एग्जीक्यूटिव अकादमी (नमूना) — कॉर्पोरेट नेतृत्व और स्टूडियो मंडप',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 संदर्भ डेमो (ENTIU-ACADEMY-002) — एथेलगार्ड एग्जीक्यूटिव अकादमी (नमूना)। वर्णनात्मक नेतृत्व और स्टूडियो मंडप।',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'कार्यकारी नेतृत्व · ध्वनिक और सांस्कृतिक स्टूडियो मंडप',
        'Spring Conservatory': 'वसंत ग्लासहाउस',
        'Botanical Conservatory': 'वनस्पति ग्लासहाउस',
        'Wedding Tasting Flight ($55)': 'वेडिंग टेस्टिंग फ्लाइट सेट ($55)',
        'Select wine pairing flight': 'वाइन पेयरिंग टेस्टिंग सेट चुनें',
        'Nordic & Loire Flight': 'नॉर्डिक और लॉयर टेस्टिंग सेट',
        'Zero-Proof Shrubs': 'अल्कोहल-रहित हर्बल श्रब्स (शरबत)',
        'Nordic & Loire Flight (£68 Sample):': 'नॉर्डिक और लॉयर टेस्टिंग सेट (£68 नमूना):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'हमारे सोमेलियर 140+ उत्पादक वाइन बोतलों के साथ घर पर बने अल्कोहल-रहित फ्रूट-सिरका पेय (श्रब्स) और चाय चुनते हैं।',
        'Zero-Proof Botanical Flight': 'अल्कोहल-रहित बॉटनिकल टेस्टिंग सेट',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'वेलवेट लाउंज एपरिटिफ़ रिसेप्शन और कस्टम सेलर टेस्टिंग सेट सहित विशेष शाम का प्रवेश।',
        'Rosewater & Verjus Zero-Proof Spritz': 'गुलाब जल और वेरजस अल्कोहल-रहित स्प्रिट्ज़',
    },
    'hu': {
        'Senior Barbers, Chair Roster & Craft Standards.': 'Vezető borbélyok, székbeosztás és kézműves szabványok.',
        'Standing': 'Állandó',
        'Cut Passes': 'hajvágási bérletek',
        'Standing order': 'Állandó rendelés',
        'Mid Skin Fade': 'Közepes Skin Fade',
        'Mid Skin Fade (45m)': 'Közepes Skin Fade (45 p)',
        'High & Mid Skin Fades': 'Magas és közepes Skin Fade',
        'Skin Fades': 'Skin Fade átmenetek',
        'Senior-only craft, rooted in Swiss typographic order.': 'Kizárólag szenior tervezők által művelt szakértelem, a svájci tipográfiai rendben gyökerezve.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Vezetői Akadémia (minta) — Vállalati vezetés és stúdiópavilon',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 referencia demó (ENTIU-ACADEMY-002) — Aethelgard Vezetői Akadémia (minta). Szemléltető vezetőképzés és stúdiópavilon.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Vezetői vezetés · Akusztikai és kulturális pavilon',
        'Spring Conservatory': 'Tavaszi télikert',
        'Botanical Conservatory': 'Botanikai télikert',
        'Conservatory Grown Botanicals': 'Télikertben termesztett növények',
        'Half-Day Conservatory Retreats': 'Félnapos télikerti elvonulások',
        'East Rose Terrace & Herbal Tea Conservatory': 'East Rose Terrace és gyógyteás télikert',
        'Step into the Conservatory': 'Lépjen be a télikertbe',
        'Henrik & Clara — Conservatory': 'Henrik & Clara – Télikert',
        'Conservatory Tapestry Room': 'Télikerti kárpitszoba',
        'Wedding Tasting Flight ($55)': 'Esküvői kóstolósor ($55)',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Sommelierünk több mint 140 termelői palackot válogat házilag érlelt alkoholmentes gyümölcsecetes italok (shrubok) és teák mellé.',
        'Zero-Proof Botanical Flight': 'Alkoholmentes botanikus kóstolósor',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Exkluzív esti belépés bársonyos lounge aperitif fogadással és egyedi pincekóstolóval.',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Brooklyn Skin Fade vágások, texturált cropok és precíziós hajápolás — Fade District Studio (minta)',
        'Zero-gap skin fades &': 'Nullás átmenetű skin fade-ek és',
    },
    'id': {
        'Core Chair': 'Kursi Utama',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Master Barbers — Tukang Cukur Senior, Daftar Kursi & Standar Kerajinan — Barrow & Blade Barbers (Contoh)',
        'Senior Barbers, Chair Roster & Craft Standards.': 'Tukang Cukur Senior, Daftar Kursi & Standar Kerajinan.',
        'Standing': 'Langganan',
        'Cut Passes': 'Paket Potong Rambut',
        'Standing order': 'Pesanan berkala',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Brooklyn Skin Fade, Textured Crop & Grooming Presisi — Fade District Studio (Contoh)',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'Fade District Studio (Contoh) mengerjakan gradasi clipper presisi tinggi, potongan crop gunting Jepang, dan garis pisau cukur tajam di bawah pencahayaan siang hari terkalibrasi di Brooklyn.',
        'Mid Skin Fade': 'Mid Skin Fade',
        'Mid Skin Fade (45m)': 'Mid Skin Fade (45 mnt)',
        'High & Mid Skin Fades': 'High & Mid Skin Fade',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menu Fade — Zero-Gap Skin Fade, Burst Fade & Gunting Crop — Fade District Studio (Contoh)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Zero-Gap Skin Fade, Burst Fade & Gunting Crop — dikerjakan oleh Fade District Studio (Contoh).',
        'Skin Fades': 'Skin Fade',
        'Senior-only craft, rooted in Swiss typographic order.': 'Keahlian khusus desainer senior, berakar pada tatanan tipografi Swiss.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Akademi Eksekutif Aethelgard (Contoh) — Kepemimpinan Korporat & Paviliun Studio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demo Referensi ENTIU 4.0 (ENTIU-ACADEMY-002) — Akademi Eksekutif Aethelgard (Contoh). Kepemimpinan ilustratif & paviliun studio.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Kepemimpinan Eksekutif · Paviliun Akustik & Budaya',
        'Spring Conservatory': 'Rumah Kaca Musim Semi',
        'Botanical Conservatory': 'Rumah Kaca Botani',
        'Botanical Conservatory · Sample Sanctuary': 'Rumah Kaca Botani · Tempat Perlindungan Contoh',
        'Signature Conservatory Rituals': 'Ritual Khas Rumah Kaca',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Semua sesi mencakup 15 menit layanan teh tenang di rumah kaca sebelum dan sesudah perawatan (Harga contoh).',
        'Full Conservatory Immersion': 'Imersi Rumah Kaca Penuh',
        'Hold a quiet hour in the conservatory.': 'Reservasi satu jam tenang di rumah kaca.',
        'Full Conservatory Immersion (90 min)': 'Imersi Rumah Kaca Penuh (90 mnt)',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Janji pernikahan di rumah kaca bermandikan cahaya matahari berlatar pohon zaitun hidup dan trio gesek akustik.',
        'Conservatory Grown Botanicals': 'Tanaman Herbal Rumah Kaca',
        '90 min — Full Conservatory Immersion (£165)': '90 menit — Imersi Rumah Kaca Penuh (£165)',
        'Half-Day Conservatory Retreats': 'Retret Setengah Hari di Rumah Kaca',
        'Oversees hydrosol copper-still batches, scalp infusions, and seasonal conservatory tea blends.': 'Mengawasi penyulingan hidrosol tembaga, infus kulit kepala, dan racikan teh rumah kaca musiman.',
        'East Rose Terrace & Herbal Tea Conservatory': 'Teras Mawar Timur & Rumah Kaca Teh Herbal',
        'Step into the Conservatory': 'Masuk ke Rumah Kaca',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Rumah Kaca',
        'Conservatory Tapestry Room': 'Ruang Permadani Rumah Kaca',
        'Friday welcome supper, Saturday marquee or hall reception, and Sunday conservatory brunch with full production crew.': 'Makan malam penyambutan hari Jumat, resepsi tenda atau aula hari Sabtu, dan brunch hari Minggu di rumah kaca dengan kru produksi penuh.',
        'Conservatory & Gardens · Up to 140 Guests': 'Rumah Kaca & Taman · Hingga 140 Tamu',
        'Wedding Tasting Flight ($55)': 'Paket Cicip Pernikahan ($55)',
        'Select wine pairing flight': 'Pilih paket padanan anggur',
        'Nordic & Loire Flight': 'Paket Cicip Nordik & Loire',
        'Nordic & Loire Flight (£68 Sample):': 'Paket Cicip Nordik & Loire (Contoh £68):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Sommelier kami mengkurasi 140+ botol produsen bersama minuman shrub non-alkohol dan teh seduh racikan rumah.',
        'Zero-Proof Botanical Flight': 'Paket Cicip Botani Bebas Alkohol',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Akses malam eksklusif termasuk resepsi aperitif di lounge beludru dan paket cicip gudang anggur pilihan.',
        'Rosewater & Verjus Zero-Proof Spritz': 'Air Mawar & Verjus Spritz Bebas Alkohol',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Array Atap Miring Barat-Daya 6,4 kWp Ilustratif · Sel N-Type Tier-1',
        'Sample South-West UK irradiation estimates (960 kWh/kWp baseline, 35° pitch, unshaded).': 'Contoh perkiraan iradiasi Inggris Barat-Daya (baseline 960 kWh/kWp, kemiringan 35°, tanpa bayangan).',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': 'Panel berkecondongan tinggi peluruh salju dengan cadangan generator biodiesel 2-kabel otomatis.',
        'Burst & Drop Fades': 'Burst & Drop Fade',
        '18 Conservatory Walk, Cotswolds & London': '18 Jalan Rumah Kaca, Cotswolds & London',
    },
    'it': {
        'Standing': 'Abbonamenti',
        'Cut Passes': 'taglio mensili',
        'Mid Skin Fade': 'Mid Skin Fade',
        'Mid Skin Fade (45m)': 'Mid Skin Fade (45 min)',
        'High & Mid Skin Fades': 'Skin Fade alto e medio',
        'Full Fade + Beard Reset': 'Fade completo + regolazione barba',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menu Fade — Zero-Gap Skin Fade, Burst Fade e tagli a forbice — Fade District Studio (esempio)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Zero-Gap Skin Fade, Burst Fade e tagli a forbice — realizzati da Fade District Studio (esempio).',
        'Skin Fades': 'Skin Fade',
        'Senior-only craft, rooted in Swiss typographic order.': "Mestiere esclusivamente di designer senior, radicato nell'ordine tipografico svizzero.",
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (esempio) — Leadership aziendale e Padiglione Studio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demo di riferimento ENTIU 4.0 (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (esempio). Leadership illustrativa e padiglione studio.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Leadership esecutiva · Padiglione acustico e culturale',
        'Spring Conservatory': 'Serra di Primavera',
        'Botanical Conservatory': 'Serra Botanica',
        'Botanical Conservatory · Sample Sanctuary': 'Serra Botanica · Santuario Esempio',
        'Signature Conservatory Rituals': 'Rituali Distintivi in Serra',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Tutte le sessioni includono 15 minuti di tranquillo servizio di tè in serra prima e dopo il trattamento (Prezzi esempio).',
        'Full Conservatory Immersion': 'Immersione Completa in Serra',
        'Hold a quiet hour in the conservatory.': "Prenota un'ora di tranquillità in serra.",
        'Full Conservatory Immersion (90 min)': 'Immersione Completa in Serra (90 min)',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Promesse in serra inondata di luce naturale, incorniciate da ulivi vivi e trii di archi acustici.',
        'Conservatory Grown Botanicals': 'Piante botaniche coltivate in serra',
        '90 min — Full Conservatory Immersion (£165)': '90 min — Immersione completa in serra (£ 165)',
        'Half-Day Conservatory Retreats': 'Ritiri di mezza giornata in serra',
        'Step into the Conservatory': 'Entra nella serra',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Serra',
        'Conservatory Tapestry Room': 'Sala degli Arazzi della Serra',
        'Conservatory & Gardens · Up to 140 Guests': 'Serra e giardini · Fino a 140 ospiti',
        'Wedding Tasting Flight ($55)': 'Degustazione Matrimoni ($55)',
        'Select wine pairing flight': 'Seleziona percorso di abbinamento vini',
        'Nordic & Loire Flight': 'Degustazione Nordica e Loira',
        'Zero-Proof Shrubs': 'Shrub analcolici',
        'Nordic & Loire Flight (£68 Sample):': 'Degustazione Nordica e Loira (esempio £ 68):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Il nostro sommelier seleziona oltre 140 bottiglie di produttori insieme a shrub analcolici e tè infusi della casa.',
        'Zero-Proof Botanical Flight': 'Degustazione botanica analcolica',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Accesso serale esclusivo con aperitivo nella Velvet Lounge e degustazione di cantina personalizzata.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Tè Sobacha tostato (analcolico)',
        'Rosewater & Verjus Zero-Proof Spritz': 'Spritz analcolico con acqua di rose e verjus',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Impianto illustrativo su falda inclinata sud-ovest da 6,4 kWp · Celle N-Type Tier-1',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': 'Pannelli ad alta inclinazione antineve con generatore di backup automatico a biodiesel a 2 fili.',
    },
    'ja': {
        'Chairs 1 & 2 held daily for Soho walk-ins.': 'チェア1・2は毎日ソーホーの飛び込み客向けに確保されています。',
        'Chair Tariff': '理髪チェア料金表',
        'Chairs 1 & 2 Held Daily': 'チェア1・2を毎日確保',
        'Request Chair Slot': 'チェア予約枠をリクエスト',
        'Chair Intake (Demo)': 'チェア予約受付（デモ）',
        'Standing': '月額定期',
        'Cut Passes': 'カットパス',
        'Zero-gap skin fades &': 'ゼロギャップ・スキンフェード &',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'Fade District Studio（サンプル）は、ブルックリンの校正済みデイライト照明のもとで、高精度のクリッパーフェード、日本式シザークロップ、シャープな剃刀ラインアップを提供します。',
        'Skin Fades': 'スキンフェード',
        'Senior-only craft, rooted in Swiss typographic order.': 'スイスのタイポグラフィ秩序に根ざした、シニアデザイナー専任のクラフト。',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'アゼルガルド エグゼクティブ アカデミー（サンプル）— 企業リーダーシップ＆スタジオパビリオン',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 リファレンスデモ（ENTIU-ACADEMY-002）— アゼルガルド エグゼクティブ アカデミー（サンプル）。例示的なリーダーシップ＆スタジオパビリオン。',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'エグゼクティブ・リーダーシップ · 音響＆文化スタジオ館',
        'Spring Conservatory': '春のガラス温室',
        'Botanical Conservatory': '植物ガラス温室',
        'Signature Conservatory Rituals': 'シグネチャー温室リチュアル',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': '生きたオリーブの木々とアコースティック弦楽トリオに囲まれた、自然光あふれるガラス温室での誓い。',
        '90 min — Full Conservatory Immersion (£165)': '90分 — フルガラス温室体験（£165）',
        'Half-Day Conservatory Retreats': '半日ガラス温室リトリート',
        'Step into the Conservatory': 'ガラス温室へ足を踏み入れる',
        'Henrik & Clara — Conservatory': 'ヘンリック & クララ — ガラス温室',
        'Zero-Proof Shrubs': 'ノンアルコール・シュラブ（果実酢ドリンク）',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'ソムリエが厳選した140種以上の生産者ワインに加え、自家製ノンアルコールの果実酢ドリンク（シュラブ）とお茶をご用意しています。',
    },
    'ko': {
        'Walk-In & Reserved Chairs': '워크인 및 예약 체어',
        'Chairs 1 & 2 held daily for Soho walk-ins.': '체어 1·2는 매일 소호 워크인 고객을 위해 확보되어 있습니다.',
        'Chair Tariff': '이발 체어 요금표',
        'Walk-In Chairs': '워크인 체어',
        'Chairs 1 & 2 Held Daily': '체어 1·2 매일 현장 확보',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': '마스터 이발사 — 시니어 이발사, 체어 배정표 및 기술 표준 — Barrow & Blade Barbers (샘플)',
        'Chair Intake (Demo)': '체어 예약 접수 (데모)',
        'Standing': '정기',
        'Cut Passes': '커트 패스',
        'Standing order': '정기 주문',
        'Senior-only craft, rooted in Swiss typographic order.': '스위스 타이포그래피 질서에 뿌리를 둔 시니어 디자이너 전담 크래프트.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': '에델가르드 임원 아카데미 (샘플) — 기업 리더십 & 스튜디오 아틀리에',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 레퍼런스 데모 (ENTIU-ACADEMY-002) — 에델가르드 임원 아카데미 (샘플). 예시 리더십 & 스튜디오 아틀리에.',
        'Executive Leadership · Acoustic & Cultural Conservatory': '임원 리더십 · 어쿠스틱 & 컬처럴 아틀리에',
        'Spring Conservatory': '봄 온실',
        'Botanical Conservatory': '식물 온실',
        'Botanical Conservatory · Sample Sanctuary': '식물 온실 · 샘플 생츄어리',
        'Signature Conservatory Rituals': '시그니처 온실 리추얼',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': '모든 세션에는 시술 전후 15분간의 조용한 온실 티 서비스가 포함됩니다 (샘플 가격).',
        'Full Conservatory Immersion': '풀 온실 이머전',
        'Hold a quiet hour in the conservatory.': '온실에서 조용한 한 시간을 예약하세요.',
        'Full Conservatory Immersion (90 min)': '풀 온실 이머전 (90분)',
        'Henrik & Clara — Conservatory': '헨리크 & 클라라 — 온실',
        'Wedding Tasting Flight ($55)': '웨딩 테이스팅 세트 ($55)',
        'Select wine pairing flight': '와인 페어링 테이스팅 선택',
        'Nordic & Loire Flight': '노르딕 & 루아르 테이스팅 세트',
        'Zero-Proof Shrubs': '논알코올 슈럽 (과실 식초 음료)',
        'Nordic & Loire Flight (£68 Sample):': '노르딕 & 루아르 테이스팅 세트 (£68 샘플):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': '소믈리에가 엄선한 140여 종의 생산자 와인과 함께 수제 논알코올 슈럽(과실 식초 음료) 및 티를 제공합니다.',
        'Zero-Proof Botanical Flight': '논알코올 보태니컬 테이스팅 세트',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': '벨벳 라운지 식전주 리셉션과 맞춤형 셀러 테이스팅이 포함된 저녁 단독 이용.',
        'Skin Fades': '스킨 페이드',
    },
    'nl': {
        'Chair Architecture': 'Stoelarchitectuur',
        'Standing': 'Doorlopende',
        'Cut Passes': 'knippassen',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Brooklyn Skin Fades, getextureerde crops & precisie-grooming — Fade District Studio (voorbeeld)',
        'High & Mid Skin Fades': 'High & Mid Skin Fades',
        'Full Fade + Beard Reset': 'Volledige Fade + baardreset',
        'Skin Fades': 'Skin Fades',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Lidmaatschap — Maandelijkse knippassen, prioriteitsslots & teamvoordelen — Fade District Studio (voorbeeld)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Maandelijkse knippassen, prioriteitsslots & teamvoordelen.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Vakmanschap uitsluitend door senior-ontwerpers, geworteld in de Zwitserse typografische orde.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (voorbeeld) — Bedrijfsleiderschap & Studio-paviljoen',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0-referentiedemo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (voorbeeld). Illustratief leiderschap & studio-paviljoen.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Executive Leiderschap · Akoestisch & Cultureel Paviljoen',
        'Spring Conservatory': 'Lenteserre',
        'Botanical Conservatory': 'Botanische serre',
        'Wedding Tasting Flight ($55)': 'Bruiloft-proeverij ($55)',
        'Select wine pairing flight': 'Selecteer wijnarrangement',
        'Nordic & Loire Flight': 'Nordic & Loire Proeverij',
        'Zero-Proof Shrubs': 'Alcoholvrije shrubs',
        'Nordic & Loire Flight (£68 Sample):': 'Nordic & Loire Proeverij (£68 voorbeeld):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Onze sommelier selecteert meer dan 140 wijnboer-flessen naast huisgemaakte alcoholvrije shrubs en geïnfuseerde theeën.',
        'Zero-Proof Botanical Flight': 'Alcoholvrije botanische proeverij',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Exclusieve avondtoegang inclusief aperitiefontvangst in de fluwelen lounge en een kelderproeverij op maat.',
    },
    'no': {
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Mesterbarberere – Seniorbarberere, stoloversikt og håndverksstandarder – Barrow & Blade Barbers (eksempel)',
        'Standing': 'Faste',
        'Cut Passes': 'klippekort',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Brooklyn Skin Fades, teksturerte crops & presisjonsgrooming — Fade District Studio (eksempel)',
        'Skin Fades': 'Skin Fades',
        'Senior-only craft, rooted in Swiss typographic order.': 'Håndverk utelukkende av senior-designere, forankret i sveitsisk typografisk orden.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (eksempel) — Bedriftsledelse & studiopaviljong',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0-referansedemo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (eksempel). Illustrativt lederskap og studiopaviljong.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Toppledelse · Akustisk og kulturell studiopaviljong',
        'Spring Conservatory': 'Vårvinterhage',
        'Botanical Conservatory': 'Botanisk vinterhage',
        'Botanical Conservatory · Sample Sanctuary': 'Botanisk vinterhage · Eksempel-helligdom',
        'Signature Conservatory Rituals': 'Signaturritualer i vinterhagen',
        'Wedding Tasting Flight ($55)': 'Bryllupssmaking ($55)',
        'Nordic & Loire Flight': 'Nordisk & Loire-smaking',
        'Nordic & Loire Flight (£68 Sample):': 'Nordisk & Loire-smaking (£68 eksempel):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Vår sommelier kuraterer 140+ produsentflasker sammen med husets alkoholfrie frukt-shrubber og teer.',
        'Zero-Proof Botanical Flight': 'Alkoholfri botanisk smaking',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Eksklusiv kveldstilgang inkludert aperitiffmottak i fløyelssalongen og skreddersydd kjellersmaking.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Ristet sobacha-te (alkoholfri)',
        'High & Mid Skin Fades': 'Høye og middels skin fades',
        'East Rose Terrace & Herbal Tea Conservatory': 'East Rose Terrace & Urtete-vinterhage',
        'Step into the Conservatory': 'Gå inn i vinterhagen',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Vinterhagen',
    },
    'pl': {
        'Chair Intake (Demo)': 'Zgłoszenie na fotel (przykład)',
        'Standing': 'Stałe',
        'Cut Passes': 'karnety na strzyżenie',
        'Zero-gap skin fades &': 'Cieniowanie zero-gap skin fade i',
        'High & Mid Skin Fades': 'High & Mid Skin Fade',
        'Full Fade + Beard Reset': 'Pełny Fade + stylizacja brody',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menu Fade — Zero-Gap Skin Fade, Burst Fade i strzyżenia nożyczkami — Fade District Studio (przykład)',
        'Fade District · Fade Menu': 'Fade District · Menu Fade',
        'Fade Menu &': 'Menu Fade i',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Zero-Gap Skin Fade, Burst Fade i strzyżenia nożyczkami — wykonane przez Fade District Studio (przykład).',
        'Lookbook — Filtered Cut Archive — Fades, Crops & Lineups — Fade District Studio (Sample)': 'Lookbook — Filtrowane archiwum strzyżeń — Fade, Crop i kontury — Fade District Studio (przykład)',
        'Fade District · Lookbook': 'Fade District · Lookbook',
        'Filtered Cut Archive — Fades, Crops & Lineups.': 'Filtrowane archiwum strzyżeń — Fade, Crop i kontury.',
        'Skin Fades': 'Skin Fade',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Członkostwo — Miesięczne karnety na strzyżenie, priorytetowe terminy i benefity zespołu — Fade District Studio (przykład)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Miesięczne karnety na strzyżenie, priorytetowe terminy i benefity zespołu.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Rzemiosło wyłącznie doświadczonych projektantów senior, zakorzenione w szwajcarskim porządku typograficznym.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Akademia Wykonawcza Aethelgard (przykład) — Przywództwo korporacyjne i Pawilon Studyjny',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demo referencyjne ENTIU 4.0 (ENTIU-ACADEMY-002) — Akademia Wykonawcza Aethelgard (przykład). Przykładowe przywództwo i pawilon studyjny.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Przywództwo wykonawcze · Pawilon akustyczny i kulturalny',
        'Spring Conservatory': 'Wiosenna Oranżeria',
        'Botanical Conservatory': 'Oranżeria Botaniczna',
        'Botanical Conservatory · Sample Sanctuary': 'Oranżeria Botaniczna · Przykładowe Sanktuarium',
        'Signature Conservatory Rituals': 'Autorskie Rytuały w Oranżerii',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Wszystkie sesje obejmują 15 minut spokojnego serwisu herbaty w oranżerii przed zabiegiem i po nim (przykładowe ceny).',
        'Full Conservatory Immersion': 'Pełna Imersja w Oranżerii',
        'Hold a quiet hour in the conservatory.': 'Zarezerwuj cichą godzinę w oranżerii.',
        'Full Conservatory Immersion (90 min)': 'Pełna Imersja w Oranżerii (90 min)',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Dzienne przysięgi w przeszklonej oranżerii w otoczeniu żywych drzew oliwnych i akustycznych triów smyczkowych.',
        'East Rose Terrace & Herbal Tea Conservatory': 'Wschodni taras różany i oranżeria herbat ziołowych',
        'Step into the Conservatory': 'Wejdź do Oranżerii',
        'Henrik & Clara — Conservatory': 'Henrik i Clara — Oranżeria',
        'Conservatory & Gardens · Up to 140 Guests': 'Oranżeria i ogrody · Do 140 gości',
        'Wedding Tasting Flight ($55)': 'Zestaw degustacyjny weselny ($55)',
        'Select wine pairing flight': 'Wybierz zestaw parowania win',
        'Nordic & Loire Flight': 'Zestaw Nordycki i Loara',
        'Nordic & Loire Flight (£68 Sample):': 'Zestaw Nordycki i Loara (przykład 68 £):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Nasz sommelier dobiera ponad 140 butelek od winiarzy wraz z domowymi bezalkoholowymi napojami owocowo-octowymi (shrub) i herbatami.',
        'Zero-Proof Botanical Flight': 'Bezalkoholowy zestaw degustacji botanicznych',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Ekskluzywny wstęp wieczorny z aperitifem w aksamitnym salonie oraz indywidualną degustacją piwnicy.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Prażona herbata Sobacha (bezalkoholowa)',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Przykładowa instalacja o mocy 6,4 kWp na połaci południowo-zachodniej · Ogniwa N-Type Tier-1',
    },
    'pt': {
        'Core Chair': 'Cadeira Principal ·',
        'Chair Intake (Demo)': 'Registo de Cadeira (Demo)',
        'Standing': 'Passes mensais',
        'Cut Passes': 'de corte',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Skin Fades de Brooklyn, cortes texturizados & barbearia de precisão — Fade District Studio (amostra)',
        'Mid Skin Fade': 'Mid Skin Fade',
        'Mid Skin Fade (45m)': 'Mid Skin Fade (45 min)',
        'High & Mid Skin Fades': 'Skin Fades altos e médios',
        'Full Fade + Beard Reset': 'Fade completo + acerto de barba',
        'Skin Fades': 'Skin Fades',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Adesão — Passes mensais de corte, vagas prioritárias e vantagens da equipa — Fade District Studio (amostra)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Passes mensais de corte, vagas prioritárias e vantagens da equipa.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Ofício exclusivamente de designers seniores, enraizado na ordem tipográfica suíça.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Academia Executiva Aethelgard (amostra) — Liderança Corporativa & Pavilhão de Estúdio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demonstração de Referência ENTIU 4.0 (ENTIU-ACADEMY-002) — Academia Executiva Aethelgard (amostra). Liderança ilustrativa & pavilhão de estúdio.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Liderança Executiva · Pavilhão Acústico & Cultural',
        'Spring Conservatory': 'Jardim de Inverno da Primavera',
        'Botanical Conservatory': 'Jardim de Inverno Botânico',
        'Botanical Conservatory · Sample Sanctuary': 'Jardim de Inverno Botânico · Santuário de Amostra',
        'Signature Conservatory Rituals': 'Rituais de Assinatura no Jardim de Inverno',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Todas as sessões incluem 15 minutos de serviço tranquilo de chá no jardim de inverno antes e depois do tratamento (preços de amostra).',
        'Full Conservatory Immersion': 'Imersão Completa no Jardim de Inverno',
        'Hold a quiet hour in the conservatory.': 'Reserve uma hora tranquila no jardim de inverno.',
        'Full Conservatory Immersion (90 min)': 'Imersão Completa no Jardim de Inverno (90 min)',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Votos no jardim de inverno iluminado por luz natural, emoldurados por oliveiras vivas e trios de cordas acústicos.',
        'Half-Day Conservatory Retreats': 'Retiros de meio dia no jardim de inverno',
        'East Rose Terrace & Herbal Tea Conservatory': 'Terraço East Rose e jardim de inverno de tisanas',
        'Step into the Conservatory': 'Entre no Jardim de Inverno',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Jardim de Inverno',
        'Conservatory Tapestry Room': 'Sala das Tapeçarias do Jardim de Inverno',
        'Conservatory & Gardens · Up to 140 Guests': 'Jardim de Inverno e jardins · Até 140 convidados',
        'Wedding Tasting Flight ($55)': 'Prova de Casamento (55 $)',
        'Select wine pairing flight': 'Selecionar prova de harmonização de vinhos',
        'Nordic & Loire Flight': 'Prova Nórdica & Loire',
        'Nordic & Loire Flight (£68 Sample):': 'Prova Nórdica & Loire (Amostra 68 £):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'O nosso sommelier seleciona mais de 140 garrafas de produtor juntamente com bebidas artesanais sem álcool (shrubs) e chás infusionados na casa.',
        'Zero-Proof Botanical Flight': 'Prova botânica sem álcool',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Acesso noturno exclusivo, incluindo receção de aperitivos no Velvet Lounge e prova personalizada na adega.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Chá Sobacha torrado (sem álcool)',
        'Rosewater & Verjus Zero-Proof Spritz': 'Spritz sem álcool de água de rosas e verjus',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Instalação ilustrativa em telhado inclinado a sudoeste de 6,4 kWp · Células tipo N Tier-1',
    },
    'pt-br': {
        'Core Chair': 'Cadeira Principal ·',
        'Chair Intake (Demo)': 'Cadastro de Cadeira (Demo)',
        'Standing': 'Passes mensais',
        'Cut Passes': 'de corte',
        'Mid Skin Fade': 'Mid Skin Fade',
        'Mid Skin Fade (45m)': 'Mid Skin Fade (45 min)',
        'High & Mid Skin Fades': 'Skin Fades alto e médio',
        'Skin Fades': 'Skin Fades',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Assinatura — Passes mensais de corte, horários prioritários e vantagens da equipe — Fade District Studio (amostra)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Passes mensais de corte, horários prioritários e vantagens da equipe.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Ofício exclusivamente de designers seniores, enraizado na ordem tipográfica suíça.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (amostra) — Liderança Corporativa & Pavilhão de Estúdio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demo de Referência ENTIU 4.0 (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (amostra). Liderança ilustrativa & pavilhão de estúdio.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Liderança Executiva · Pavilhão Acústico & Cultural',
        'Spring Conservatory': 'Estufa de Vidro da Primavera',
        'Botanical Conservatory': 'Estufa Botânica',
        'Botanical Conservatory · Sample Sanctuary': 'Estufa Botânica · Santuário de Amostra',
        'Signature Conservatory Rituals': 'Rituais Exclusivos na Estufa de Vidro',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Todas as sessões incluem 15 minutos de serviço tranquilo de chá na estufa de vidro antes e depois do tratamento (preços de amostra).',
        'Full Conservatory Immersion': 'Imersão Completa na Estufa de Vidro',
        'Hold a quiet hour in the conservatory.': 'Reserve uma hora tranquila na estufa de vidro.',
        'Full Conservatory Immersion (90 min)': 'Imersão Completa na Estufa de Vidro (90 min)',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Votos na estufa de vidro banhada por luz natural, emoldurados por oliveiras vivas e trios de cordas acústicos.',
        'Conservatory Grown Botanicals': 'Botânicos cultivados em estufa',
        '90 min — Full Conservatory Immersion (£165)': '90 min — Imersão completa na estufa de vidro (£ 165)',
        'Half-Day Conservatory Retreats': 'Retiros de meio dia na estufa de vidro',
        'Oversees hydrosol copper-still batches, scalp infusions, and seasonal conservatory tea blends.': 'Supervisiona lotes de hidrolato em alambique de cobre, infusões capilares e chás sazonais da estufa.',
        'East Rose Terrace & Herbal Tea Conservatory': 'Terraço East Rose e estufa de chás de ervas',
        'Step into the Conservatory': 'Entre na Estufa de Vidro',
        'Henrik & Clara — Conservatory': 'Henrik e Clara — Estufa de Vidro',
        'Conservatory Tapestry Room': 'Sala de Tapeçaria da Estufa de Vidro',
        'Friday welcome supper, Saturday marquee or hall reception, and Sunday conservatory brunch with full production crew.': 'Jantar de boas-vindas na sexta, recepção em tenda ou salão no sábado e brunch na estufa no domingo com equipe completa de produção.',
        'Conservatory & Gardens · Up to 140 Guests': 'Estufa de Vidro e jardins · Até 140 convidados',
        'Wedding Tasting Flight ($55)': 'Degustação para Casamento ($55)',
        'Select wine pairing flight': 'Selecionar degustação de harmonização de vinhos',
        'Nordic & Loire Flight': 'Degustação Nórdica e do Loire',
        'Nordic & Loire Flight (£68 Sample):': 'Degustação Nórdica e do Loire (Amostra £68):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Nosso sommelier seleciona mais de 140 garrafas de produtores junto com bebidas não alcoólicas artesanais (shrubs) e chás infusionados da casa.',
        'Zero-Proof Botanical Flight': 'Degustação botânica sem álcool',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Acesso noturno exclusivo, incluindo recepção de aperitivos no Velvet Lounge e degustação personalizada da adega.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Chá Sobacha torrado (sem álcool)',
        'Rosewater & Verjus Zero-Proof Spritz': 'Spritz sem álcool de água de rosas e verjus',
    },
    'ro': {
        'Standing': 'Abonamente lunare',
        'Cut Passes': 'de tuns',
        'Standing order': 'Comandă permanentă',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Meniu Fade — Zero-Gap Skin Fade, Burst Fade și tunsori din foarfecă — Fade District Studio (eșantion)',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Zero-Gap Skin Fade, Burst Fade și tunsori din foarfecă — realizate de Fade District Studio (eșantion).',
        'Skin Fades': 'Skin Fade',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Abonament — Abonamente lunare de tuns, programări prioritare și beneficii de echipă — Fade District Studio (eșantion)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Abonamente lunare de tuns, programări prioritare și beneficii de echipă.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Măiestrie exclusiv a designerilor seniori, înrădăcinată în ordinea tipografică elvețiană.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Academia Executivă Aethelgard (exemplu) — Leadership Corporativ și Pavilion de Studio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Demo de Referință ENTIU 4.0 (ENTIU-ACADEMY-002) — Academia Executivă Aethelgard (exemplu). Leadership ilustrativ și pavilion de studio.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Leadership Executiv · Pavilion Acustic și Cultural',
        'Spring Conservatory': 'Seră de Primăvară',
        'Botanical Conservatory': 'Seră Botanică',
        'Botanical Conservatory · Sample Sanctuary': 'Seră Botanică · Sanctuar Exemplu',
        'Signature Conservatory Rituals': 'Ritualuri Semnătură de Seră',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Toate sesiunile includ 15 minute de ceai liniștit în seră înainte și după tratament (Prețuri exemplu).',
        'Full Conservatory Immersion': 'Imersiune Completă în Seră',
        'Hold a quiet hour in the conservatory.': 'Rezervă o oră liniștită în seră.',
        'Full Conservatory Immersion (90 min)': 'Imersiune Completă în Seră (90 min)',
        'Conservatory Grown Botanicals': 'Plante cultivate în seră',
        'Half-Day Conservatory Retreats': 'Retrageri de jumătate de zi în seră',
        'East Rose Terrace & Herbal Tea Conservatory': 'East Rose Terrace și seră de ceaiuri din plante',
        'Step into the Conservatory': 'Pășește în Seră',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Seră',
        'Conservatory Tapestry Room': 'Sala de tapiserie din seră',
        'Conservatory & Gardens · Up to 140 Guests': 'Seră și grădini · Până la 140 de invitați',
        'Wedding Tasting Flight ($55)': 'Set de Degustare pentru Nuntă (55 $)',
        'Nordic & Loire Flight': 'Degustare Nordic & Loara',
        'Nordic & Loire Flight (£68 Sample):': 'Degustare Nordic & Loara (68 £ exemplu):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Somelierul nostru selectează peste 140 de sticle de producător alături de băuturi fără alcool din oțet de fructe (shrubs) și ceaiuri infuzate în casă.',
        'Zero-Proof Botanical Flight': 'Set botanic de degustare fără alcool',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Acces exclusiv de seară, incluzând recepție cu aperitiv în salonul de catifea și degustare personalizată din cramă.',
    },
    'ru': {
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Мастера-барберы — Старшие барберы, график кресел и стандарты мастерства — Barrow & Blade Barbers (образец)',
        'Senior Barbers, Chair Roster & Craft Standards.': 'Старшие барберы, график кресел и стандарты мастерства.',
        'Standing': 'Регулярные',
        'Cut Passes': 'абонементы на стрижку',
        'Standing order': 'Регулярный заказ',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Бруклинские скин-фейды, текстурированные кропы и точный уход — Fade District Studio (образец)',
        'Zero-gap skin fades &': 'Скин-фейды в ноль (Zero-Gap) и',
        'Mid Skin Fade': 'Средний скин-фейд (Mid Skin Fade)',
        'Mid Skin Fade (45m)': 'Средний скин-фейд (45 мин)',
        'High & Mid Skin Fades': 'Высокий и средний скин-фейды',
        'Full Fade + Beard Reset': 'Полный фейд + моделирование бороды',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Меню фейдов — Скин-фейды в ноль, бёрст-фейды и стрижка ножницами — Fade District Studio (образец)',
        'Fade Menu &': 'Меню фейдов и',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Скин-фейды в ноль, бёрст-фейды и стрижка ножницами — выполнено в Fade District Studio (образец).',
        'Filtered Cut Archive — Fades, Crops & Lineups.': 'Архив стрижек по фильтру — фейды, кропы и окантовки.',
        'Skin Fades': 'Скин-фейды',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Членство — Ежемесячные абонементы на стрижку, приоритетные слоты и бонусы команды — Fade District Studio (образец)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Ежемесячные абонементы на стрижку, приоритетные слоты и бонусы команды.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Мастерство исключительно старших дизайнеров, основанное на швейцарском типографском порядке.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Исполнительная академия Этельгард (образец) — Корпоративное лидерство и студийный павильон',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Эталонное демо ENTIU 4.0 (ENTIU-ACADEMY-002) — Исполнительная академия Этельгард (образец). Иллюстративное лидерство и студийный павильон.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Корпоративное лидерство · Акустический и культурный павильон',
        'Spring Conservatory': 'Весенняя оранжерея',
        'Botanical Conservatory': 'Ботаническая оранжерея',
        'Conservatory Grown Botanicals': 'Растения, выращенные в оранжерее',
        '90 min — Full Conservatory Immersion (£165)': '90 минут — Полное погружение в оранжерее (£165)',
        'Half-Day Conservatory Retreats': 'Полудневные ретриты в оранжерее',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'Оранжерея-убежище и философия — Verdant Botanical Spa (образец)',
        'Step into the Conservatory': 'Войдите в оранжерею',
        'Henrik & Clara — Conservatory': 'Хенрик и Клара — Оранжерея',
        'Conservatory Tapestry Room': 'Гобеленовый зал оранжереи',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Наш сомелье подбирает более 140 бутылок от виноделов, а также фирменные безалкогольные шрабы (напитки на фруктовом уксусе) и авторские чаи.',
        'Zero-Proof Botanical Flight': 'Безалкогольный ботанический дегустационный сет',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Эксклюзивный вечерний доступ, включая приём с аперитивом в бархатном лаундже и индивидуальный дегустационный сет из погреба.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Обжаренный чай собача (безалкогольный)',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Иллюстративный массив на скатной крыше на юго-запад 6,4 кВт·пик · Ячейки N-типа Tier-1',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': 'Крутонаклонные снегосбрасывающие панели с автоматическим 2-проводным резервным биодизельным генератором.',
    },
    'sk': {
        'Chair Tariff': 'Cenník kresla',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Majstri holiči — Senior holiči, rozpis kresiel a remeselné štandardy — Barrow & Blade Barbers (ukážka)',
        'Standing': 'Pravidelné',
        'Cut Passes': 'strihové permanentky',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Brooklynské Skin Fade strihy, textúrované cropy a precízna úprava — Fade District Studio (ukážka)',
        'Zero-gap skin fades &': 'Zero-gap skin fade strihy a',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'Fade District Studio (ukážka) vykonáva vysoko presné prechody strojčekom, japonské strihy nožnicami a ostré línie britvou pod kalibrovaným denným osvetlením v Brooklyne.',
        'Mid Skin Fade': 'Stredný Skin Fade',
        'Mid Skin Fade (45m)': 'Stredný Skin Fade (45 min)',
        'High & Mid Skin Fades': 'Vysoký a stredný Skin Fade',
        'Full Fade + Beard Reset': 'Kompletný Fade + úprava brady',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': 'Menu Fade — Zero-Gap Skin Fade, Burst Fade a strihy nožnicami — Fade District Studio (ukážka)',
        'Skin Fades': 'Skin Fade strihy',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Členstvo — Mesačné strihové permanentky, prioritné termíny a výhody tímu — Fade District Studio (ukážka)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Mesačné strihové permanentky, prioritné termíny a výhody tímu.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Remeslo výhradne seniorných dizajnérov, zakorenené vo švajčiarskom typografickom poriadku.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgardova výkonná akadémia (ukážka) — Firemné vedenie a štúdiový ateliér',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Referenčná ukážka ENTIU 4.0 (ENTIU-ACADEMY-002) — Aethelgardova výkonná akadémia (ukážka). Ilustratívne vedenie a štúdiový ateliér.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Výkonné vedenie · Akustický a kultúrny ateliér',
        'Spring Conservatory': 'Jarná zimná záhrada',
        'Botanical Conservatory': 'Botanická zimná záhrada',
        'Botanical Conservatory · Sample Sanctuary': 'Botanická zimná záhrada · Vzorová svätyňa',
        'Signature Conservatory Rituals': 'Charakteristické rituály v zimnej záhrade',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Všetky sedenia zahŕňajú 15 minút pokojného čajového servisu v zimnej záhrade pred ošetrením aj po ňom (ukážková cena).',
        'Full Conservatory Immersion': 'Úplné ponorenie v zimnej záhrade',
        'Hold a quiet hour in the conservatory.': 'Rezervujte si tichú hodinu v zimnej záhrade.',
        'Full Conservatory Immersion (90 min)': 'Úplné ponorenie v zimnej záhrade (90 min)',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Sľuby v presvetlenej zimnej záhrade obklopenej živými olivovníkmi a akustickými sláčikovými triami.',
        'Conservatory Grown Botanicals': 'Byliny pestované v zimnej záhrade',
        '90 min — Full Conservatory Immersion (£165)': '90 minút — Úplné ponorenie v zimnej záhrade (165 £)',
        'Half-Day Conservatory Retreats': 'Poldenné pobyty v zimnej záhrade',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'Útočisko a étos zimnej záhrady — Verdant Botanical Spa (ukážka)',
        'East Rose Terrace & Herbal Tea Conservatory': 'Terasa East Rose a zimná záhrada s bylinkovým čajom',
        'Step into the Conservatory': 'Vstúpte do zimnej záhrady',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Zimná záhrada',
        'Friday welcome supper, Saturday marquee or hall reception, and Sunday conservatory brunch with full production crew.': 'Piatková uvítacia večera, sobotná recepcia v stane alebo sále a nedeľný brunch v zimnej záhrade s kompletným produkčným tímom.',
        'Wedding Tasting Flight ($55)': 'Svadobná degustačná sada (55 $)',
        'Select wine pairing flight': 'Vybrať degustačnú sadu vín',
        'Nordic & Loire Flight': 'Degustačná sada Seversko & Loira',
        'Nordic & Loire Flight (£68 Sample):': 'Degustačná sada Seversko & Loira (ukážka 68 £):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Náš someliér vyberá viac ako 140 fliaš od vinárov spolu s domácimi nealkoholickými ovocnými nápojmi (shrubs) a čajmi.',
        'Zero-Proof Botanical Flight': 'Nealkoholická botanická degustačná sada',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Exkluzívny večerný vstup vrátane recepcie s aperitívom v zamatovom salóniku a vlastnej degustačnej sady z pivnice.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Pražený čaj Sobacha (nealkoholický)',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'Ilustratívne 6,4 kWp pole na šikmej juhozápadnej streche · články N-Type Tier-1',
    },
    'sv': {
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Mästarbarberare — Seniorbarberare, stolschema & hantverksstandarder — Barrow & Blade Barbers (exempel)',
        'Standing': 'Löpande',
        'Cut Passes': 'klippkort',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': 'Brooklyn Skin Fades, texturerade crops & precisionsgrooming — Fade District Studio (exempel)',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'Fade District Studio (exempel) utför högprecisionsklippning med maskin, japanska saxklipp (crops) och skarpa raklinjer under kalibrerad dagsljusbelysning i Brooklyn.',
        'Mid Skin Fade': 'Mid Skin Fade',
        'High & Mid Skin Fades': 'High & Mid Skin Fades',
        'Skin Fades': 'Skin Fades',
        'Senior-only craft, rooted in Swiss typographic order.': 'Hantverk uteslutande av seniordesigners, rotat i schweizisk typografisk ordning.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (exempel) — Företagsledning & studiopaviljong',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0-referensdemo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (exempel). Illustrativt ledarskap & studiopaviljong.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Exekutivt ledarskap · Akustisk & kulturell paviljong',
        'Spring Conservatory': 'Vårvinterträdgård',
        'Botanical Conservatory': 'Botanisk vinterträdgård',
        'Botanical Conservatory · Sample Sanctuary': 'Botanisk vinterträdgård · Exempel-fristad',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Dagsljusfyllda löften i vinterträdgården inramade av levande olivträd och akustiska stråktrior.',
        'East Rose Terrace & Herbal Tea Conservatory': 'East Rose Terrace & örttevinterträdgård',
        'Wedding Tasting Flight ($55)': 'Bröllopsprovsmakning (55 $)',
        'Select wine pairing flight': 'Välj vinparningsprovning',
        'Nordic & Loire Flight': 'Nordisk & Loire-provning',
        'Nordic & Loire Flight (£68 Sample):': 'Nordisk & Loire-provning (68 £ exempel):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Vår sommelier väljer ut 140+ producentflaskor tillsammans med husets alkoholfria fruktdrycker (shrubs) och teer.',
        'Zero-Proof Botanical Flight': 'Alkoholfri botanisk provning',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Exklusiv kvällstillgång inklusive aperitiffmottagning i sammetsloungen och skräddarsydd källarprovning.',
        'Hold a quiet hour in the conservatory.': 'Tillbringa en lugn timme i vinterträdgården.',
        'Step into the Conservatory': 'Kliv in i vinterträdgården',
        'Henrik & Clara — Conservatory': 'Henrik & Clara — Vinterträdgården',
    },
    'th': {
        'Chairs 1 & 2 held daily for Soho walk-ins.': 'เก้าอี้ 1 และ 2 สำรองไว้ทุกวันสำหรับลูกค้าวอล์กอินย่านโซโห',
        'Chairs 1 & 2 Held Daily': 'เก้าอี้ 1 และ 2 สำรองไว้ทุกวัน',
        'Standing': 'แพ็กเกจตัดผม',
        'Cut Passes': 'แบบรายเดือน',
        'Standing order': 'คำสั่งซื้อประจำ',
        'Fade District Studio (Sample) runs high-precision clipper blends, Japanese shear crops, and sharp razor lineups under calibrated daylight rigs in Brooklyn.': 'Fade District Studio (ตัวอย่าง) ให้บริการตัดผมไล่เฟดด้วยปัตตาเลี่ยนความแม่นยำสูง ซอยทรงครอปด้วยกรรไกรญี่ปุ่น และกันขอบคมกริบด้วยมีดโกนภายใต้แสงเดย์ไลท์มาตรฐานในบรู๊คลิน',
        'Mid Skin Fade': 'มิด สกิน เฟด (Mid Skin Fade)',
        'High & Mid Skin Fades': 'ไฮ & มิด สกิน เฟด',
        'Full Fade + Beard Reset': 'ฟูลเฟด + กันเคราครบชุด',
        'Skin Fades': 'สกินเฟด (Skin Fades)',
        'Senior-only craft, rooted in Swiss typographic order.': 'งานฝีมือโดยนักออกแบบอาวุโสเท่านั้น มีรากฐานมาจากระเบียบการจัดวางตัวอักษรแบบสวิส',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Executive Academy (ตัวอย่าง) — ภาวะผู้นำองค์กร & สตูดิโอพาวิลเลียน',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'เดโมอ้างอิง ENTIU 4.0 (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (ตัวอย่าง) ภาวะผู้นำองค์กรและสตูดิโอพาวิลเลียนตัวอย่าง',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'ภาวะผู้นำระดับผู้บริหาร · สตูดิโอพาวิลเลียนด้านเสียงและวัฒนธรรม',
        'Spring Conservatory': 'เรือนกระจกฤดูใบไม้ผลิ',
        'Botanical Conservatory': 'เรือนกระจกพฤกษศาสตร์',
        'Select wine pairing flight': 'เลือกชุดชิมจับคู่ไวน์',
        'Nordic & Loire Flight': 'ชุดชิมนอร์ดิกและลัวร์',
        'Zero-Proof Shrubs': 'ชรับส์ไร้แอลกอฮอล์ (เครื่องดื่มผลไม้หมัก)',
        'Nordic & Loire Flight (£68 Sample):': 'ชุดชิมนอร์ดิกและลัวร์ (ตัวอย่าง £68):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'ซอมเมอลิเยร์ของเราคัดสรรไวน์จากผู้ผลิตกว่า 140 ขวด ควบคู่กับเครื่องดื่มชรับส์ (Shrubs) ผลไม้หมักและชาสูตรไร้แอลกอฮอล์ของทางร้าน',
        'Zero-Proof Botanical Flight': 'ชุดชิมเครื่องดื่มพฤกษศาสตร์ไร้แอลกอฮอล์',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'สิทธิ์เข้าใช้บริการช่วงค่ำสุดพิเศษ พร้อมเครื่องดื่มต้อนรับที่เลานจ์กำมะหยี่และชุดชิมไวน์คัดสรรจากห้องใต้ดิน',
        'Roasted Sobacha Tea (Zero-Proof)': 'ชาโซบะคั่ว (ไร้แอลกอฮอล์)',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': 'แผงโซลาร์เซลล์บนหลังคาลาดเอียงทิศตะวันตกเฉียงใต้ขนาด 6.4 kWp (ตัวอย่าง) · เซลล์ชนิด N ระดับ Tier-1',
        'Sample South-West UK irradiation estimates (960 kWh/kWp baseline, 35° pitch, unshaded).': 'ตัวอย่างการประมาณค่าความเข้มแสงอาทิตย์ทางตะวันตกเฉียงใต้ของสหราชอาณาจักร (ค่าฐาน 960 kWh/kWp, ความลาดเอียง 35°, ไม่มีเงาบดบัง)',
        '6.0 kWp steep-pitch array with 25 kWh storage and automatic backup generator integration for winter resilience.': 'แผงโซลาร์เซลล์ความลาดชันสูง 6.0 kWp พร้อมแบตเตอรี่กักเก็บ 25 kWh และระบบเครื่องกำเนิดไฟฟ้าสำรองอัตโนมัติสำหรับความมั่นคงในฤดูหนาว',
        'Zero-gap skin fades &': 'สกินเฟดไร้รอยต่อและ',
    },
    'tr': {
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': 'Usta Berberler — Kıdemli Berberler, Koltuk Kadrosu ve Zanaat Standartları — Barrow & Blade Barbers (Örnek)',
        'Standing': 'Düzenli',
        'Cut Passes': 'Tıraş Paketleri',
        'Standing order': 'Düzenli sipariş',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': 'Zero-Gap Skin Fade, Burst Fade ve Makas Crop Kesimler — Fade District Studio (Örnek) tarafından hazırlanmıştır.',
        'Skin Fades': 'Skin Fade Kesimler',
        'Senior-only craft, rooted in Swiss typographic order.': 'Kökleri İsviçre tipografik düzenine dayanan, yalnızca kıdemli tasarımcılarla yürütülen zanaat.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Aethelgard Yönetici Akademisi (Örnek) — Kurumsal Liderlik ve Stüdyo Pavyonu',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 Referans Demosu (ENTIU-ACADEMY-002) — Aethelgard Yönetici Akademisi (Örnek). Açıklayıcı liderlik ve stüdyo pavyonu.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Yönetici Liderliği · Akustik ve Kültürel Stüdyo Pavyonu',
        'Spring Conservatory': 'İlkbahar Kış Bahçesi',
        'Botanical Conservatory': 'Botanik Kış Bahçesi',
        'Signature Conservatory Rituals': 'İmza Kış Bahçesi Ritüelleri',
        'Full Conservatory Immersion': 'Tam Kış Bahçesi Deneyimi',
        'Full Conservatory Immersion (90 min)': 'Tam Kış Bahçesi Deneyimi (90 dak)',
        '90 min — Full Conservatory Immersion (£165)': '90 dakika — Tam Kış Bahçesi Deneyimi (165 £)',
        'Half-Day Conservatory Retreats': 'Yarım Gün Kış Bahçesi Dinlenmeleri',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'Kış Bahçesi Sığınağı ve Felsefesi — Verdant Botanical Spa (Örnek)',
        'Conservatory Tapestry Room': 'Kış Bahçesi Goblen Odası',
        'Wedding Tasting Flight ($55)': 'Düğün Tadım Seti (55 $)',
        'Select wine pairing flight': 'Şarap eşleştirme tadım setini seçin',
        'Nordic & Loire Flight': 'İskandinav & Loire Tadım Seti',
        'Zero-Proof Shrubs': 'Alkolsüz Şuruplar (Shrubs)',
        'Nordic & Loire Flight (£68 Sample):': 'İskandinav & Loire Tadım Seti (£68 Örnek):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': "Sommelier'ımız, ev yapımı alkolsüz meyve sirkeli içecekler (shrub) ve çayların yanı sıra 140'tan fazla üretici şişesi seçkisi sunar.",
        'Zero-Proof Botanical Flight': 'Alkolsüz Botanik Tadım Seti',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Kadife lounge aperatif resepsiyonu ve özel mahzen tadım setini içeren ayrıcalıklı akşam erişimi.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Kavrulmuş Sobacha Çayı (Alkolsüz)',
        'Rosewater & Verjus Zero-Proof Spritz': 'Gül Suyu ve Koruk Sulu Alkolsüz Spritz',
        'Botanical Conservatory · Sample Sanctuary': 'Botanik Kış Bahçesi · Örnek Sığınak',
        'All sessions include 15 minutes of quiet conservatory tea service before and after your treatment (Sample pricing).': 'Tüm seanslara bakımınızdan önce ve sonra kış bahçesinde 15 dakikalık sakin çay servisi dahildir (Örnek fiyatlandırma).',
        'Hold a quiet hour in the conservatory.': 'Kış bahçesinde sakin bir saat geçirin.',
        'East Rose Terrace & Herbal Tea Conservatory': 'Doğu Gül Terası ve Bitki Çayı Kış Bahçesi',
    },
    'uk': {
        'Standing': 'Постійні',
        'Cut Passes': 'абонементи на стрижку',
        'Standing order': 'Регулярне замовлення',
        'High & Mid Skin Fades': 'Високі та середні скін-фейди',
        'Full Fade + Beard Reset': 'Повний фейд + оформлення бороди',
        'Skin Fades': 'Скін-фейди',
        'Senior-only craft, rooted in Swiss typographic order.': 'Майстерність виключно старших дизайнерів, укорінена у швейцарському типографічному порядку.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Виконавча академія Етельгард (зразок) — Корпоративне лідерство та студійний павільйон',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Еталонне демо ENTIU 4.0 (ENTIU-ACADEMY-002) — Виконавча академія Етельгард (зразок). Ілюстративне лідерство та студійний павільйон.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Корпоративне лідерство · Акустичний та культурний павільйон',
        'Spring Conservatory': 'Весняна оранжерея',
        'Botanical Conservatory': 'Ботанічна оранжерея',
        'Conservatory Grown Botanicals': 'Рослини, вирощені в оранжереї',
        '90 min — Full Conservatory Immersion (£165)': '90 хв — Повне занурення в оранжерею (£165)',
        'Half-Day Conservatory Retreats': 'Південний ретрит в оранжереї',
        'East Rose Terrace & Herbal Tea Conservatory': "Тераса East Rose та оранжерея трав'яного чаю",
        'Step into the Conservatory': 'Зайдіть до оранжереї',
        'Henrik & Clara — Conservatory': 'Хенрік і Клара — Оранжерея',
        'Conservatory Tapestry Room': 'Гобеленова зала оранжереї',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Наш сомельє добирає понад 140 пляшок від виноробів разом із домашніми безалкогольними шрабами (фруктовими оцтовими напоями) та чаями.',
        'Zero-Proof Botanical Flight': 'Безалкогольний ботанічний дегустаційний сет',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Ексклюзивний вечірній доступ, включаючи прийом з аперитивом в оксамитовому лаунжі та індивідуальний дегустаційний сет із льоху.',
    },
    'vi': {
        'Standing': 'Gói cắt tóc',
        'Cut Passes': 'định kỳ',
        'High & Mid Skin Fades': 'High & Mid Skin Fade',
        'Skin Fades': 'Skin Fade',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': 'Thành viên — Gói cắt tóc hàng tháng, Lịch hẹn ưu tiên & Đặc quyền đội ngũ — Fade District Studio (Mẫu)',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': 'Gói cắt tóc hàng tháng, Lịch hẹn ưu tiên & Đặc quyền đội ngũ.',
        'Senior-only craft, rooted in Swiss typographic order.': 'Tay nghề chỉ do các nhà thiết kế cấp cao thực hiện, bắt nguồn từ trật tự typographic Thụy Sĩ.',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': 'Học viện Điều hành Aethelgard (Mẫu) — Lãnh đạo Doanh nghiệp & Xưởng Studio',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'Bản giới thiệu Tham khảo ENTIU 4.0 (ENTIU-ACADEMY-002) — Học viện Điều hành Aethelgard (Mẫu). Lãnh đạo doanh nghiệp & xưởng studio minh họa.',
        'Executive Leadership · Acoustic & Cultural Conservatory': 'Lãnh đạo Điều hành · Xưởng Studio Âm thanh & Văn hóa',
        'Spring Conservatory': 'Nhà kính Mùa xuân',
        'Botanical Conservatory': 'Nhà kính Thảo mộc',
        'Botanical Conservatory · Sample Sanctuary': 'Nhà kính Thảo mộc · Khu bảo tồn Mẫu',
        'Daylit conservatory vows framed by living olive trees and acoustic string trios.': 'Lời thề dưới nhà kính chan hòa ánh sáng tự nhiên bên những cây ô liu xanh và tam tấu dây acoustic.',
        'Conservatory Grown Botanicals': 'Thảo mộc trồng trong nhà kính',
        '90 min — Full Conservatory Immersion (£165)': '90 phút — Trải nghiệm Nhà kính Toàn diện (£165)',
        'Half-Day Conservatory Retreats': 'Nghỉ dưỡng nửa ngày trong Nhà kính',
        'Conservatory Sanctuary & Ethos — Verdant Botanical Spa (Sample)': 'Không gian & Triết lý Nhà kính — Verdant Botanical Spa (Mẫu)',
        'Step into the Conservatory': 'Bước vào Nhà kính',
        'Conservatory Tapestry Room': 'Phòng thảm trang trí Nhà kính',
        'Friday welcome supper, Saturday marquee or hall reception, and Sunday conservatory brunch with full production crew.': 'Bữa tối chào mừng thứ Sáu, tiệc chiêu đãi tại rạp hoặc sảnh thứ Bảy và bữa trưa muộn Chủ nhật trong nhà kính cùng đầy đủ ê-kíp sản xuất.',
        'Conservatory & Gardens · Up to 140 Guests': 'Nhà kính & Khu vườn · Tối đa 140 khách',
        'Wedding Tasting Flight ($55)': 'Set Thử rượu Tiệc cưới ($55)',
        'Select wine pairing flight': 'Chọn set thưởng thức kết hợp rượu vang',
        'Nordic & Loire Flight': 'Set Thử rượu Bắc Âu & Loire',
        'Nordic & Loire Flight (£68 Sample):': 'Set Thử rượu Bắc Âu & Loire (Mẫu £68):',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': 'Chuyên gia thử rượu của chúng tôi tuyển chọn hơn 140 chai vang từ nhà vườn cùng các loại shrub không cồn (giấm trái cây) và trà ủ thủ công tại nhà hàng.',
        'Zero-Proof Botanical Flight': 'Set Thưởng thức Thảo mộc Không cồn',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': 'Quyền vào cửa buổi tối độc quyền bao gồm tiệc khai vị tại sảnh nhung và set thử rượu hầm riêng.',
        'Roasted Sobacha Tea (Zero-Proof)': 'Trà kiều mạch rang Sobacha (Không cồn)',
        'Zero-gap skin fades &': 'Skin fade sát da &',
    },
    'zh-cn': {
        'Book Chair — Reserve a Chair or Walk-In Waitlist Slot in Soho — Barrow & Blade Barbers (Sample)': '预订理发椅 — 在 Soho 预订理发椅或步入式候补席位 — Barrow & Blade Barbers（示例）',
        'Barrow & Blade · Book Chair': 'Barrow & Blade · 预订理发椅',
        'Book Chair &': '预订理发椅 &',
        'Core Chair': '核心理发席位',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': '理发大师 — 资深理发师、理发席位名册与工艺标准 — Barrow & Blade Barbers（示例）',
        'Senior Barbers, Chair Roster & Craft Standards.': '资深理发师、理发席位名册与工艺标准。',
        'Chair Time & Monthly Care': '理发席位时长与月度护理',
        'Select a treatment and cadence above to estimate monthly chair time.': '请在上方选择护理项目和频次，以估算每月的理发席位时长。',
        'Chair Intake (Demo)': '美发席位预约登记（演示）',
        'Complete all required fields below to simulate a chair reservation request.': '填写以下所有必填字段以模拟理发席位预订请求。',
        'Select a stylist tier, primary service, and optional bond or gloss enhancement to preview estimated chair time and sample pricing.': '选择造型师级别、主要服务以及可选的修护或亮泽护理，以预览预估席位时长与示例价格。',
        'Standing': '定期',
        'Cut Passes': '剪发通行卡',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': '布鲁克林零度渐变（Skin Fade）、纹理短碎发与精密修容 — Fade District Studio（示例）',
        'Zero-gap skin fades &': '零距离贴皮渐变（Skin Fade）与',
        'Mid Skin Fade': '中贴皮渐变（Mid Skin Fade）',
        'Mid Skin Fade (45m)': '中贴皮渐变（45 分钟）',
        'High & Mid Skin Fades': '高、中贴皮渐变（Skin Fades）',
        'Burst & Drop Fades': '爆裂渐变与垂落渐变（Burst & Drop Fades）',
        'Full Fade + Beard Reset': '全头渐变 + 胡须重塑',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': '渐变菜单 — 零距离贴皮渐变、爆裂渐变与剪刀短裁 — Fade District Studio（示例）',
        'Fade Menu &': '渐变菜单 &',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': '零距离贴皮渐变、爆裂渐变与剪刀短裁 — 由 Fade District Studio 匠心打造（示例）。',
        'Skin Fades': '贴皮渐变（Skin Fades）',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': '会员资格 — 月度剪发通行卡、优先时段与团队专属礼遇 — Fade District Studio（示例）',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': '月度剪发通行卡、优先时段与团队专属礼遇。',
        'Senior-only craft, rooted in Swiss typographic order.': '仅限资深设计师打造的工艺，植根于瑞士平面排版秩序。',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': '埃特尔加德行政学院（示例）— 企业领导力与工作室艺术馆',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 参考演示（ENTIU-ACADEMY-002）— 埃特尔加德行政学院（示例）。示例性企业领导力与工作室艺术馆。',
        'Executive Leadership · Acoustic & Cultural Conservatory': '高管领导力 · 声学与文化工作室艺术馆',
        'Spring Conservatory': '春日玻璃温室',
        'Botanical Conservatory': '植物玻璃温室',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': '我们的侍酒师精选了 140 余款酒农佳酿，搭配自制无酒精果醋风味饮（shrubs）与茶饮。',
        'Zero-Proof Botanical Flight': '无酒精草本植物风味品鉴组',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': '独家晚间礼遇，包含丝绒酒廊开胃酒招待会及定制酒窖品鉴组。',
        'Roasted Sobacha Tea (Zero-Proof)': '烘焙荞麦茶（无酒精）',
        'Rosewater & Verjus Zero-Proof Spritz': '玫瑰水与未熟葡萄汁无酒精气泡饮（Spritz）',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': '示例性 6.4 kWp 西南斜屋面光伏阵列 · Tier-1 N 型电池',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': '带自动 2 线生物柴油发电机备用的高倾角自滑雪光伏板。',
    },
    'zh-tw': {
        'Book Chair — Reserve a Chair or Walk-In Waitlist Slot in Soho — Barrow & Blade Barbers (Sample)': '預訂理髮椅 — 在 Soho 預訂理髮椅或現場候補席位 — Barrow & Blade Barbers（範例）',
        'Barrow & Blade · Book Chair': 'Barrow & Blade · 預訂理髮椅',
        'Book Chair &': '預訂理髮椅 &',
        'Core Chair': '核心理髮席位',
        'Master Barbers — Senior Barbers, Chair Roster & Craft Standards — Barrow & Blade Barbers (Sample)': '理髮大師 — 資深理髮師、理髮席位名冊與工藝標準 — Barrow & Blade Barbers（範例）',
        'Senior Barbers, Chair Roster & Craft Standards.': '資深理髮師、理髮席位名冊與工藝標準。',
        'Chair Time & Monthly Care': '理髮席位時長與月度護理',
        'Select a treatment and cadence above to estimate monthly chair time.': '請在上方選擇護理項目與頻次，以估算每月的理髮席位時長。',
        'Chair Intake (Demo)': '美髮席位預約登記（示範）',
        'Complete all required fields below to simulate a chair reservation request.': '填寫以下所有必填欄位以模擬理髮席位預訂請求。',
        'Select a stylist tier, primary service, and optional bond or gloss enhancement to preview estimated chair time and sample pricing.': '選擇造型師等級、主要服務以及可選的修護或亮澤護理，以預覽預估席位時長與範例價格。',
        'Standing': '定期',
        'Cut Passes': '剪髮方案',
        'Brooklyn Skin Fades, Textured Crops & Precision Grooming — Fade District Studio (Sample)': '布魯克林零度漸層（Skin Fade）、質感短碎剪與精準修容 — Fade District Studio（範例）',
        'Zero-gap skin fades &': '零距離貼皮漸層（Skin Fade）與',
        'Mid Skin Fade': '中貼皮漸層（Mid Skin Fade）',
        'Mid Skin Fade (45m)': '中貼皮漸層（45 分鐘）',
        'High & Mid Skin Fades': '高、中貼皮漸層（Skin Fades）',
        'Burst & Drop Fades': '爆裂漸層與垂落漸層（Burst & Drop Fades）',
        'Full Fade + Beard Reset': '全頭漸層 + 鬍鬚修整',
        'Fade Menu — Zero-Gap Skin Fades, Burst Fades & Scissor Crops — Fade District Studio (Sample)': '漸層選單 — 零距離貼皮漸層、爆裂漸層與剪刀短裁 — Fade District Studio（範例）',
        'Fade Menu &': '漸層選單 &',
        'Zero-Gap Skin Fades, Burst Fades & Scissor Crops — crafted by Fade District Studio (Sample).': '零距離貼皮漸層、爆裂漸層與剪刀短裁 — 由 Fade District Studio 匠心打造（範例）。',
        'Skin Fades': '貼皮漸層（Skin Fades）',
        'Membership — Monthly Cut Passes, Priority Slots & Crew Perks — Fade District Studio (Sample)': '會員資格 — 月度剪髮方案、優先時段與團隊禮遇 — Fade District Studio（範例）',
        'Monthly Cut Passes, Priority Slots & Crew Perks.': '月度剪髮方案、優先時段與團隊禮遇。',
        'Senior-only craft, rooted in Swiss typographic order.': '僅限資深設計師打造的工藝，植根於瑞士平面排版秩序。',
        'Aethelgard Executive Academy (Sample) — Corporate Leadership & Studio Conservatory': '埃瑟爾加德高階主管學院（範例）— 企業領導力與工作室藝術館',
        'ENTIU 4.0 Reference Demo (ENTIU-ACADEMY-002) — Aethelgard Executive Academy (Sample). Illustrative leadership & studio conservatory.': 'ENTIU 4.0 參考展示（ENTIU-ACADEMY-002）— 埃瑟爾加德高階主管學院（範例）。示範性領導力與工作室藝術館。',
        'Executive Leadership · Acoustic & Cultural Conservatory': '高階主管領導力 · 聲學與文化工作室藝術館',
        'Spring Conservatory': '春日玻璃溫室',
        'Botanical Conservatory': '植物玻璃溫室',
        'Wedding Tasting Flight ($55)': '婚禮品鑑組合 ($55)',
        'Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.': '我們的侍酒師精選了 140 多款酒農佳釀，搭配自製無酒精果醋飲品（shrubs）與茶飲。',
        'Zero-Proof Botanical Flight': '無酒精草本植物風味品鑑組',
        'Exclusive evening access including velvet lounge aperitif reception and custom cellar flight.': '獨家晚間禮遇，包含絲絨酒廊開胃酒招待會及定製酒窖品鑑組。',
        'Roasted Sobacha Tea (Zero-Proof)': '烘焙蕎麥茶（無酒精）',
        'Rosewater & Verjus Zero-Proof Spritz': '玫瑰水與未熟葡萄汁無酒精氣泡飲（Spritz）',
        'Illustrative 6.4 kWp South-West Pitch Array · Tier-1 N-Type Cells': '示範性 6.4 kWp 西南斜屋頂光電陣列 · Tier-1 N 型電池',
        'High-pitch snow-shedding panels with automatic 2-wire biodiesel generator backup.': '附自動 2 線生物柴油發電機備用的高傾角自滑雪光電板。',
    },
}

for _i13_lang, _i13_map in _ITER13_UI_TERM_OVERRIDES.items():
    UI_TERM_OVERRIDES.setdefault(_i13_lang, {}).update(_i13_map)

SAMPLE_WORDS: Dict[str, str] = {
    "ar": "نموذج", "cs": "ukázka", "da": "eksempel", "de": "Beispiel",
    "el": "Δείγμα", "es": "muestra", "es-mx": "muestra", "fi": "näyte",
    "fr": "exemple", "fr-ca": "exemple", "he": "דוגמה", "hi": "नमूना",
    "hu": "minta", "id": "Contoh", "it": "esempio", "ja": "サンプル",
    "ko": "샘플", "nl": "voorbeeld", "no": "eksempel", "pl": "przykład",
    "pt": "amostra", "pt-br": "amostra", "ro": "exemplu", "ru": "образец",
    "sk": "ukážka", "sv": "exempel", "th": "ตัวอย่าง", "tr": "Örnek",
    "uk": "зразок", "vi": "Mẫu", "zh-cn": "示例", "zh-tw": "範例",
}
SAMPLE_DISTRICT_MAP: Dict[str, str] = {
    "ar": "منطقة نموذجية", "cs": "Ukázková čtvrť", "da": "Eksempelkvarter", "de": "Musterviertel",
    "el": "Συνοικία Δείγματος", "es": "Distrito de muestra", "es-mx": "Distrito de muestra", "fi": "Esimerkkialue",
    "fr": "Quartier exemple", "fr-ca": "Quartier exemple", "he": "רובע לדוגמה", "hi": "सैंपल डिस्ट्रिक्ट",
    "hu": "Minta negyed", "id": "Distrik Contoh", "it": "Distretto Esempio", "ja": "サンプル地区",
    "ko": "샘플 구역", "nl": "Voorbeeldwijk", "no": "Eksempelstrøk", "pl": "Dzielnica Przykładowa",
    "pt": "Bairro de Amostra", "pt-br": "Bairro de Amostra", "ro": "Cartier Exemplu", "ru": "Образцовый район",
    "sk": "Vzorová štvrť", "sv": "Exempelkvarter", "th": "ย่านตัวอย่าง", "tr": "Örnek Bölge",
    "uk": "Зразковий район", "vi": "Khu Mẫu", "zh-cn": "样本区", "zh-tw": "範例區",
}
SAMPLE_QUARTER_MAP: Dict[str, str] = {
    "ar": "الحي النموذجي", "cs": "Ukázková čtvrť", "da": "Eksempelkvarter", "de": "Musterquartier",
    "el": "Συνοικία Δείγματος", "es": "Barrio de muestra", "es-mx": "Barrio de muestra", "fi": "Esimerkkikortteli",
    "fr": "Quartier exemple", "fr-ca": "Quartier exemple", "he": "רובע לדוגמה", "hi": "सैंपल क्वार्टर",
    "hu": "Minta negyed", "id": "Kawasan Contoh", "it": "Quartiere Esempio", "ja": "サンプル地区",
    "ko": "샘플 쿼터", "nl": "Voorbeeldkwartier", "no": "Eksempelkvartal", "pl": "Dzielnica Przykładowa",
    "pt": "Bairro de Amostra", "pt-br": "Bairro de Amostra", "ro": "Cartier Exemplu", "ru": "Образцовый квартал",
    "sk": "Vzorová štvrť", "sv": "Exempelkvarter", "th": "ย่านตัวอย่าง", "tr": "Örnek Semt",
    "uk": "Зразковий квартал", "vi": "Khu Mẫu", "zh-cn": "样品区", "zh-tw": "範例區",
}


def normalize_sample_tag(t: str, lang: str) -> str:
    if lang in ("en-gb", "en-us") or not t:
        return t
    if "sample" not in t.lower():
        return t
    prot: Dict[str, str] = {}
    def _p(m: re.Match) -> str:
        k = f"@@PSMP{len(prot)}@@"
        prot[k] = m.group(0)
        return k
    out = URL_RX.sub(_p, t)
    out = EMAIL_RX.sub(_p, out)
    out = ID_RX.sub(_p, out)
    sw = SAMPLE_WORDS.get(lang)
    if not sw:
        for k, v in prot.items():
            out = out.replace(k, v)
        return out
    is_cjk = lang in ("ja", "zh-cn", "zh-tw")
    paren_rep = f"（{sw}）" if is_cjk else f"({sw})"
    out = re.sub(r"[(（]\s*sample\s*[)）]", paren_rep, out, flags=re.I)
    out = re.sub(r"\bSample\s+(?:District|Distrikt)\b", SAMPLE_DISTRICT_MAP[lang], out, flags=re.I)
    out = re.sub(r"\bSample\s+Quarter\b", SAMPLE_QUARTER_MAP[lang], out, flags=re.I)
    out = re.sub(r"\bsample-(data|tekst|indhold)\b", lambda m: f"{sw.lower()}{m.group(1)}", out, flags=re.I)
    out = re.sub(r"\bSample\s+(?:Sanctuary|Helligdom)\b", lambda m: f"{sw} " + ("helligdom" if lang in ("da", "no") else "Sanctuary"), out, flags=re.I)
    out = re.sub(r"(?<![A-Za-z])sample(?![A-Za-z])", sw, out, flags=re.I)
    for k, v in prot.items():
        out = out.replace(k, v)
    return out


BAD_BARBER_CHAIR_RX = re.compile(
    r"(?:pr[eé]siden\w*|chairm\w*|ordförande|vorstand|vorsitz\w*|lehrstuhl\w*|leerstoel\w*|ketua|przewodnicz\w*|předsed\w*|predsed\w*|elnöki?\b|președint\w*|председател\w*|πρόεδρ\w*|προεδρ\w*|başkan\w*|(?<![\u0600-\u06ff])رئيس(?![\u0600-\u06ff])|יו\x22ר|अध्यक्ष|議長|主席|總統|의장|chủ\s*tịch|ประธาน"
    r"|関税|관세|\bTuolitiffi\b"
    r"|吸気|흡기|\bwlot\b|\bingest[ãa]o\b|كمية\s+الكرسي|摄入量|攝取量|chaise\s+de\s+lecture|书椅|書椅|主持[时時][间間]|à\s+brouettes|El\s+Arabası\s+ve\s+Bıçak|무덤\s+및\s+블레이드|Barbiers\s+aînés|Chair\s+Roster|대형\s+의자|개최)",
    re.I,
)
BAD_SKIN_FADE_RX = re.compile(
    r"(?:(?:pokožk\w*|skór\w*|δέρμα\w*|עור|\bcilt\w*|\bskin\b|\bhud\b|\bpiel\b|\bpeau\b|\bpele\b|\bpelle\b|\bhuid\b|кожа|кожи|шкіра|\bda\b|ผิว|त्वचा|\bple[ťt]\b)[^\n]{0,25}(?:vybled\w*|blakni\w*|zanika\w*|znikni\w*|verblass\w*|ξεθωριάζ\w*|desvanec\w*|haalistu\w*|halványul\w*|memudar|sbiadisc\w*|vervaag\w*|blekn\w*|fald\w*|desbot\w*|decolorar\w*|estompeaz\w*|тускне\w*|затухан\w*|зника\w*|soluy\w*|solma\w*|mờ\s*dần|จาง\w*|फीक\w*|تلاشي|يتلاشى|דוה\w*|דהיי\w*|褪色|色褪)"
    r"|menu\s+zanikania|zanikanie\s+skórki|dzielnic\w*\s+(?:zanikania|zniknięcia)|menu\s+zniknięcia"
    r"|skóra\s+blaknie|kůže\s+bledne|vyblednutí\s+kůže|vyblednutie\s+pokožky|تلاشي\s+الجلد|يتلاشى\s+الجلد|تدريج\s+الجلد|דהיית\s+עור|עור\s+דוהה"
    r"|úrody|plodiny|tanaman|afgrøder|grödor|محاصيل|καλλιέργειες|גידולי|फसलें"
    r"|okres\s+vyblednut|blekna\s+distrikt|større\s+hud"
    r"|fondus?\s+de\s+peau|desvanecimientos?\s+de\s+piel|sfumatur\w*\s+della\s+pelle|scolorimento\s+della\s+pelle|decolorare\s+a?\s*pielii|desbotamento\s+(?:da|m[ée]dio\s+da)\s+pele|фейд\w*\s+кожи|затухани\w*\s+кожи|dış\s+görünüm\s+solması|肌の色褪せ|スキンの退色|皮肤褪色|皮膚褪色|皮肤渐变|肌膚漸層|피부\s*페이드|bőrhalványítás|ihofade)",
    re.I,
)
BAD_STANDING_PASS_RX = re.compile(
    r"(?:\bv\s+stoji\b|עוֹמֵד|עומד|立っている|^\s*ยืน\s*$|ลำดับยืน|\bberdiri\b|\bstående\b(?!\s+ord(?:re|er)\b)|\bstehende\b|vystrihnúť\s+prihrávky|גזור\s+עוברים|ตัดผ่าน|zkrácené\s+vstupenky|znížené\s+vstupenky|kortingspassen|abonamente\s+reduse|posádku|tripulação|bemanningsvoordelen|экипажа|phi\s+hành\s+đoàn|船员)",
    re.I,
)
BAD_AGENCY_SENIOR_ELDERLY_RX = re.compile(
    r"(?:personas\s+mayores|adultos\s+mayores|пожилых\s+людей|людей\s+похилого\s+віку|літніх\s+людей|para\s+idosos|soli\s+anziani|per\s+anziani|für\s+senioren|aux\s+aînés|barbiers\s+aînés|aux\s+seniors|pro\s+seniory|pre\s+seniorov|dla\s+seniorów|voor\s+senioren|for\s+seniorer|för\s+seniorer|senioreille|időseknek|người\s+cao\s+tuổi|yaşlılara|لكبار\s+السن|למבוגרים|קשישים|สำหรับผู้สูงอายุ|वरिष्ठ\s+नागरिक)",
    re.I,
)
BAD_CONSERVATORY_MUSIC_RX = re.compile(
    r"(?:音楽院|nhạc\s*viện|ωδεί\w*|konservatori(?:um|et|er)?\b|konservatorio\w*\b|konservatuvar\w*\b|"
    r"konzervatóri\w*|konzervatoř\w*|konserwatorium\b|conservatori[ou]\b|conservatório\b|"
    r"conservatoire\b|conservator\b|консерватори\w*|консерваторі\w*|المعهد\s+الموسيقي|"
    r"קונסרבטוריון|콘서바토리|음악원|संगीतशाला|संगीत\s*विद्यालय|วิทยาลัยดนตรี)",
    re.I,
)
BAD_ZERO_PROOF_SHRUB_FLIGHT_RX = re.compile(
    r"(?:"
    r"พุ่มไม้|شجيرات|θάμν\w*|arbust\w*|sträucher|keř\w*|busk\w*|pensai\w*|שיח(?:ים)?|झाड़\w*|cserj\w*|semak|低木|관목|heester\w*|krzew\w*|кустарник\w*|чагарник\w*|çalı\w*|cây\s+bụi|灌木"
    r"|หลักฐาน|הוכחה|důkaz|dôkaz|bewijs|доказ|доказательств\w*|bằng\s+chứng|प्रूफ़|प्रमाण|证明|證明|à\s+l'épreuve\s+zéro|zéro\s+preuve|a\s+prova\s+zero|a\s+prueba\s+de\s+cero|à\s+prova\s+de\s+zero|tanpa\s+bukti|nol\s+bukti|مقاوم\w*\s+للصفر|nollavarma|nullsikker|nullsicherer|μηδενικής\s+προστασίας|sıfır\s+korumal\w*|o\s+zerowym\s+pochodzeniu|bezpieczna|с\s+нулевой\s+защитой|alkolcülük"
    r")",
    re.I,
)
BAD_GASTRO_FLIGHT_RX = re.compile(
    r"(?:טיס[הת]|\bvuelo\b|\bvol\b|vlucht|\bflug\b|kellerflug|paarungsflug|\blet\b|odlet|flyvning|flygning|flyging|lento\b|kellarilento|πτήση|उड़ान|repülés|penerbangan|\bvolo\b|비행|항공편|\blot\b|\bvoo\b|\bzbor\b|полет|полёт|політ|เที่ยวบิน|uçuş\w*|chuyến\s+bay|飞行|飛行|\bرحلة\b)",
    re.I,
)
BAD_SOLAR_PITCH_RX = re.compile(
    r"(?:الملعب|del\s+campo|tonehøjde|bernada|высокочастотн|участка\s+по\s+высоте|间距|間距|节距|節距|rozstup\w*|υψηλής\s+ταχύτητας|พิทช์|\bpitch\b|юго-западного\s+шага|\bpasso\b|\bpaso\b|\bà\s+pas\b|o\s+mocy[^\n]{0,20}o\s+mocy)",
    re.I,
)
CONS_GLASSHOUSE_INDICES = {157, 158, 168, 1156, 1162, 1188, 1199, 1203, 1212, 1807, 1821, 1869, 5519, 5532, 5543, 5561, 5627, 5631, 5647, 6764, 6799, 6811, 6845, 6846}
BARBER_FADE_INDICES = {973, 976, 983, 986, 993, 995, 1001, 1002, 1005, 1006, 1014, 1016, 1027, 1036, 5413, 5425, 5430, 5433, 5434, 5435, 5436, 5438, 5439, 5441, 5443}
STANDING_PASS_INDICES = {1023, 1024, 5284, 5447, 5450}
NON_VET_SENIOR_INDICES = {364, 1234, 4306, 4328, 4399, 5375, 5379, 5719, 5733}
GASTRO_FLIGHT_SHRUB_INDICES = {795, 2540, 2541, 2542, 2543, 8005, 8007, 8083, 8227, 8509}
SOLAR_PITCH_INDICES = {3518, 3548, 3686, 10293}

DATA_SUCCESS_MSGS: Tuple[str, ...] = (
    "Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.",
    "Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.",
    "Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.",
    "Executive nomination validated locally for Aethelgard Executive Academy (Sample).",
    "Placement diagnostic request validated locally for LinguaBridge Studio (Sample).",
    "Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.",
)

# UK -> US spelling conversions for en-us.json (TitleCase, lowercase, and ALLCAPS)
US_WORD_SUBS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bPROGRAMMES\b"), "PROGRAMS"),
    (re.compile(r"\bProgrammes\b"), "Programs"),
    (re.compile(r"\bprogrammes\b"), "programs"),
    (re.compile(r"\bPROGRAMME\b"), "PROGRAM"),
    (re.compile(r"\bProgramme\b"), "Program"),
    (re.compile(r"\bprogramme\b"), "program"),
    (re.compile(r"\bCATALOGUES\b"), "CATALOGS"),
    (re.compile(r"\bCatalogues\b"), "Catalogs"),
    (re.compile(r"\bcatalogues\b"), "catalogs"),
    (re.compile(r"\bCATALOGUE\b"), "CATALOG"),
    (re.compile(r"\bCatalogue\b"), "Catalog"),
    (re.compile(r"\bcatalogue\b"), "catalog"),
    (re.compile(r"\bENROLMENTS\b"), "ENROLLMENTS"),
    (re.compile(r"\bEnrolments\b"), "Enrollments"),
    (re.compile(r"\benrolments\b"), "enrollments"),
    (re.compile(r"\bENROLMENT\b"), "ENROLLMENT"),
    (re.compile(r"\bEnrolment\b"), "Enrollment"),
    (re.compile(r"\benrolment\b"), "enrollment"),
    (re.compile(r"\bENROL\b"), "ENROLL"),
    (re.compile(r"\bEnrol\b"), "Enroll"),
    (re.compile(r"\benrol\b"), "enroll"),
    (re.compile(r"\bCOLOURS\b"), "COLORS"),
    (re.compile(r"\bColours\b"), "Colors"),
    (re.compile(r"\bcolours\b"), "colors"),
    (re.compile(r"\bCOLOURED\b"), "COLORED"),
    (re.compile(r"\bColoured\b"), "Colored"),
    (re.compile(r"\bcoloured\b"), "colored"),
    (re.compile(r"\bCOLOUR\b"), "COLOR"),
    (re.compile(r"\bColour\b"), "Color"),
    (re.compile(r"\bcolour\b"), "color"),
    (re.compile(r"\bLABOUR\b"), "LABOR"),
    (re.compile(r"\bLabour\b"), "Labor"),
    (re.compile(r"\blabour\b"), "labor"),
    (re.compile(r"\bGREY\b"), "GRAY"),
    (re.compile(r"\bGrey\b"), "Gray"),
    (re.compile(r"\bgrey\b"), "gray"),
    (re.compile(r"\bCENTRES\b"), "CENTERS"),
    (re.compile(r"\bCentres\b"), "Centers"),
    (re.compile(r"\bcentres\b"), "centers"),
    (re.compile(r"\bCENTRE\b"), "CENTER"),
    (re.compile(r"\bCentre\b"), "Center"),
    (re.compile(r"\bcentre\b"), "center"),
    (re.compile(r"\bFIBRES\b"), "FIBERS"),
    (re.compile(r"\bFibres\b"), "Fibers"),
    (re.compile(r"\bfibres\b"), "fibers"),
    (re.compile(r"\bFIBRE\b"), "FIBER"),
    (re.compile(r"\bFibre\b"), "Fiber"),
    (re.compile(r"\bfibre\b"), "fiber"),
    (re.compile(r"\bTHEATRES\b"), "THEATERS"),
    (re.compile(r"\bTheatres\b"), "Theaters"),
    (re.compile(r"\btheatres\b"), "theaters"),
    (re.compile(r"\bTHEATRE\b"), "THEATER"),
    (re.compile(r"\bTheatre\b"), "Theater"),
    (re.compile(r"\btheatre\b"), "theater"),
    (re.compile(r"\bMETRES\b"), "METERS"),
    (re.compile(r"\bMetres\b"), "Meters"),
    (re.compile(r"\bmetres\b"), "meters"),
    (re.compile(r"\bMETRE\b"), "METER"),
    (re.compile(r"\bMetre\b"), "Meter"),
    (re.compile(r"\bmetre\b"), "meter"),
    (re.compile(r"\bLITRES\b"), "LITERS"),
    (re.compile(r"\bLitres\b"), "Liters"),
    (re.compile(r"\blitres\b"), "liters"),
    (re.compile(r"\bLITRE\b"), "LITER"),
    (re.compile(r"\bLitre\b"), "Liter"),
    (re.compile(r"\blitre\b"), "liter"),
    (re.compile(r"\bKILOMETRES\b"), "KILOMETERS"),
    (re.compile(r"\bKilometres\b"), "Kilometers"),
    (re.compile(r"\bkilometres\b"), "kilometers"),
    (re.compile(r"\bKILOMETRE\b"), "KILOMETER"),
    (re.compile(r"\bKilometre\b"), "Kilometer"),
    (re.compile(r"\bkilometre\b"), "kilometer"),
    (re.compile(r"\bHARBOURS\b"), "HARBORS"),
    (re.compile(r"\bHarbours\b"), "Harbors"),
    (re.compile(r"\bharbours\b"), "harbors"),
    (re.compile(r"\bHARBOUR\b"), "HARBOR"),
    (re.compile(r"\bHarbour\b"), "Harbor"),
    (re.compile(r"\bharbour\b"), "harbor"),
    (re.compile(r"\bFLAVOURS\b"), "FLAVORS"),
    (re.compile(r"\bFlavours\b"), "Flavors"),
    (re.compile(r"\bflavours\b"), "flavors"),
    (re.compile(r"\bFLAVOUR\b"), "FLAVOR"),
    (re.compile(r"\bFlavour\b"), "Flavor"),
    (re.compile(r"\bflavour\b"), "flavor"),
    (re.compile(r"\bNEIGHBOURHOOD\b"), "NEIGHBORHOOD"),
    (re.compile(r"\bNeighbourhood\b"), "Neighborhood"),
    (re.compile(r"\bneighbourhood\b"), "neighborhood"),
    (re.compile(r"\bTRAVELLING\b"), "TRAVELING"),
    (re.compile(r"\bTravelling\b"), "Traveling"),
    (re.compile(r"\btravelling\b"), "traveling"),
    (re.compile(r"\bMODELLING\b"), "MODELING"),
    (re.compile(r"\bModelling\b"), "Modeling"),
    (re.compile(r"\bmodelling\b"), "modeling"),
    (re.compile(r"\bINSTALMENT\b"), "INSTALLMENT"),
    (re.compile(r"\bInstalment\b"), "Installment"),
    (re.compile(r"\binstalment\b"), "installment"),
    (re.compile(r"\bENQUIRIES\b"), "INQUIRIES"),
    (re.compile(r"\bEnquiries\b"), "Inquiries"),
    (re.compile(r"\benquiries\b"), "inquiries"),
    (re.compile(r"\bENQUIRY\b"), "INQUIRY"),
    (re.compile(r"\bEnquiry\b"), "Inquiry"),
    (re.compile(r"\benquiry\b"), "inquiry"),
    (re.compile(r"\bALUMINIUM\b"), "ALUMINUM"),
    (re.compile(r"\bAluminium\b"), "Aluminum"),
    (re.compile(r"\baluminium\b"), "aluminum"),
    (re.compile(r"\bDEFENCE\b"), "DEFENSE"),
    (re.compile(r"\bDefence\b"), "Defense"),
    (re.compile(r"\bdefence\b"), "defense"),
    (re.compile(r"\bPERSONALISED\b"), "PERSONALIZED"),
    (re.compile(r"\bPersonalised\b"), "Personalized"),
    (re.compile(r"\bpersonalised\b"), "personalized"),
    (re.compile(r"\bCUSTOMISED\b"), "CUSTOMIZED"),
    (re.compile(r"\bCustomised\b"), "Customized"),
    (re.compile(r"\bcustomised\b"), "customized"),
    (re.compile(r"\bMINIMISE\b"), "MINIMIZE"),
    (re.compile(r"\bMinimise\b"), "Minimize"),
    (re.compile(r"\bminimise\b"), "minimize"),
    (re.compile(r"\bPRIORITISED\b"), "PRIORITIZED"),
    (re.compile(r"\bPrioritised\b"), "Prioritized"),
    (re.compile(r"\bprioritised\b"), "prioritized"),
    (re.compile(r"\bITEMISED\b"), "ITEMIZED"),
    (re.compile(r"\bItemised\b"), "Itemized"),
    (re.compile(r"\bitemised\b"), "itemized"),
    (re.compile(r"\bVAPOURS\b"), "VAPORS"),
    (re.compile(r"\bVapours\b"), "Vapors"),
    (re.compile(r"\bvapours\b"), "vapors"),
    (re.compile(r"\bVAPOUR\b"), "VAPOR"),
    (re.compile(r"\bVapour\b"), "Vapor"),
    (re.compile(r"\bvapour\b"), "vapor"),
    (re.compile(r"\bSPECIALISES\b"), "SPECIALIZES"),
    (re.compile(r"\bSpecialises\b"), "Specializes"),
    (re.compile(r"\bspecialises\b"), "specializes"),
    (re.compile(r"\bSPECIALISED\b"), "SPECIALIZED"),
    (re.compile(r"\bSpecialised\b"), "Specialized"),
    (re.compile(r"\bspecialised\b"), "specialized"),
    (re.compile(r"\bSPECIALISING\b"), "SPECIALIZING"),
    (re.compile(r"\bSpecialising\b"), "Specializing"),
    (re.compile(r"\bspecialising\b"), "specializing"),
    (re.compile(r"\bSPECIALISE\b"), "SPECIALIZE"),
    (re.compile(r"\bSpecialise\b"), "Specialize"),
    (re.compile(r"\bspecialise\b"), "specialize"),
    (re.compile(r"\bREORGANISATIONS\b"), "REORGANIZATIONS"),
    (re.compile(r"\bReorganisations\b"), "Reorganizations"),
    (re.compile(r"\breorganisations\b"), "reorganizations"),
    (re.compile(r"\bREORGANISATION\b"), "REORGANIZATION"),
    (re.compile(r"\bReorganisation\b"), "Reorganization"),
    (re.compile(r"\breorganisation\b"), "reorganization"),
    (re.compile(r"\bORGANISATIONS\b"), "ORGANIZATIONS"),
    (re.compile(r"\bOrganisations\b"), "Organizations"),
    (re.compile(r"\borganisations\b"), "organizations"),
    (re.compile(r"\bORGANISATION\b"), "ORGANIZATION"),
    (re.compile(r"\bOrganisation\b"), "Organization"),
    (re.compile(r"\borganisation\b"), "organization"),
    (re.compile(r"\bSTABILISATION\b"), "STABILIZATION"),
    (re.compile(r"\bStabilisation\b"), "Stabilization"),
    (re.compile(r"\bstabilisation\b"), "stabilization"),
    (re.compile(r"\bSTABILISED\b"), "STABILIZED"),
    (re.compile(r"\bStabilised\b"), "Stabilized"),
    (re.compile(r"\bstabilised\b"), "stabilized"),
    (re.compile(r"\bSTABILISING\b"), "STABILIZING"),
    (re.compile(r"\bStabilising\b"), "Stabilizing"),
    (re.compile(r"\bstabilising\b"), "stabilizing"),
    (re.compile(r"\bSTABILISES\b"), "STABILIZES"),
    (re.compile(r"\bStabilises\b"), "Stabilizes"),
    (re.compile(r"\bstabilises\b"), "stabilizes"),
    (re.compile(r"\bSTABILISE\b"), "STABILIZE"),
    (re.compile(r"\bStabilise\b"), "Stabilize"),
    (re.compile(r"\bstabilise\b"), "stabilize"),
    (re.compile(r"\bANODISING\b"), "ANODIZING"),
    (re.compile(r"\bAnodising\b"), "Anodizing"),
    (re.compile(r"\banodising\b"), "anodizing"),
    (re.compile(r"\bARMOURED\b"), "ARMORED"),
    (re.compile(r"\bArmoured\b"), "Armored"),
    (re.compile(r"\barmoured\b"), "armored"),
    (re.compile(r"\bAUTHORISATION\b"), "AUTHORIZATION"),
    (re.compile(r"\bAuthorisation\b"), "Authorization"),
    (re.compile(r"\bauthorisation\b"), "authorization"),
    (re.compile(r"\bCARAMELISED\b"), "CARAMELIZED"),
    (re.compile(r"\bCaramelised\b"), "Caramelized"),
    (re.compile(r"\bcaramelised\b"), "caramelized"),
    (re.compile(r"\bCATHETERISATION\b"), "CATHETERIZATION"),
    (re.compile(r"\bCatheterisation\b"), "Catheterization"),
    (re.compile(r"\bcatheterisation\b"), "catheterization"),
    (re.compile(r"\bDECARBONISATION\b"), "DECARBONIZATION"),
    (re.compile(r"\bDecarbonisation\b"), "Decarbonization"),
    (re.compile(r"\bdecarbonisation\b"), "decarbonization"),
    (re.compile(r"\bDIALLED\b"), "DIALED"),
    (re.compile(r"\bDialled\b"), "Dialed"),
    (re.compile(r"\bdialled\b"), "dialed"),
    (re.compile(r"\bFIBREGLASS\b"), "FIBERGLASS"),
    (re.compile(r"\bFibreglass\b"), "Fiberglass"),
    (re.compile(r"\bfibreglass\b"), "fiberglass"),
    (re.compile(r"\bGELATINISED\b"), "GELATINIZED"),
    (re.compile(r"\bGelatinised\b"), "Gelatinized"),
    (re.compile(r"\bgelatinised\b"), "gelatinized"),
    (re.compile(r"\bHAEMATOLOGY\b"), "HEMATOLOGY"),
    (re.compile(r"\bHaematology\b"), "Hematology"),
    (re.compile(r"\bhaematology\b"), "hematology"),
    (re.compile(r"\bANAESTHETIC\b"), "ANESTHETIC"),
    (re.compile(r"\bAnaesthetic\b"), "Anesthetic"),
    (re.compile(r"\banaesthetic\b"), "anesthetic"),
    (re.compile(r"\bANALOGUE\b"), "ANALOG"),
    (re.compile(r"\bAnalogue\b"), "Analog"),
    (re.compile(r"\banalogue\b"), "analog"),
    (re.compile(r"\bLEVELLED\b"), "LEVELED"),
    (re.compile(r"\bLevelled\b"), "Leveled"),
    (re.compile(r"\blevelled\b"), "leveled"),
    (re.compile(r"\bMARSHALLING\b"), "MARSHALING"),
    (re.compile(r"\bMarshalling\b"), "Marshaling"),
    (re.compile(r"\bmarshalling\b"), "marshaling"),
    (re.compile(r"\bMAXIMISING\b"), "MAXIMIZING"),
    (re.compile(r"\bMaximising\b"), "Maximizing"),
    (re.compile(r"\bmaximising\b"), "maximizing"),
    (re.compile(r"\bMINIMISES\b"), "MINIMIZES"),
    (re.compile(r"\bMinimises\b"), "Minimizes"),
    (re.compile(r"\bminimises\b"), "minimizes"),
    (re.compile(r"\bNEBULISATION\b"), "NEBULIZATION"),
    (re.compile(r"\bNebulisation\b"), "Nebulization"),
    (re.compile(r"\bnebulisation\b"), "nebulization"),
    (re.compile(r"\bOPTIMISERS\b"), "OPTIMIZERS"),
    (re.compile(r"\bOptimisers\b"), "Optimizers"),
    (re.compile(r"\boptimisers\b"), "optimizers"),
    (re.compile(r"\bORTHOPAEDIC\b"), "ORTHOPEDIC"),
    (re.compile(r"\bOrthopaedic\b"), "Orthopedic"),
    (re.compile(r"\borthopaedic\b"), "orthopedic"),
    (re.compile(r"\bPALLETISATION\b"), "PALLETIZATION"),
    (re.compile(r"\bPalletisation\b"), "Palletization"),
    (re.compile(r"\bpalletisation\b"), "palletization"),
    (re.compile(r"\bPALLETISING\b"), "PALLETIZING"),
    (re.compile(r"\bPalletising\b"), "Palletizing"),
    (re.compile(r"\bpalletising\b"), "palletizing"),
    (re.compile(r"\bPANELLED\b"), "PANELED"),
    (re.compile(r"\bPanelled\b"), "Paneled"),
    (re.compile(r"\bpanelled\b"), "paneled"),
    (re.compile(r"\bPERIODISED\b"), "PERIODIZED"),
    (re.compile(r"\bPeriodised\b"), "Periodized"),
    (re.compile(r"\bperiodised\b"), "periodized"),
    (re.compile(r"\bPRESSURISATION\b"), "PRESSURIZATION"),
    (re.compile(r"\bPressurisation\b"), "Pressurization"),
    (re.compile(r"\bpressurisation\b"), "pressurization"),
    (re.compile(r"\bPRIORITISATION\b"), "PRIORITIZATION"),
    (re.compile(r"\bPrioritisation\b"), "Prioritization"),
    (re.compile(r"\bprioritisation\b"), "prioritization"),
    (re.compile(r"\bSOCIALISATION\b"), "SOCIALIZATION"),
    (re.compile(r"\bSocialisation\b"), "Socialization"),
    (re.compile(r"\bsocialisation\b"), "socialization"),
    (re.compile(r"\bSTERILISATION\b"), "STERILIZATION"),
    (re.compile(r"\bSterilisation\b"), "Sterilization"),
    (re.compile(r"\bsterilisation\b"), "sterilization"),
    (re.compile(r"\bLABELLING\b"), "LABELING"),
    (re.compile(r"\bLabelling\b"), "Labeling"),
    (re.compile(r"\blabelling\b"), "labeling"),
    (re.compile(r"\bCANCELLED\b"), "CANCELED"),
    (re.compile(r"\bCancelled\b"), "Canceled"),
    (re.compile(r"\bcancelled\b"), "canceled"),
    (re.compile(r"\bSIGNALLING\b"), "SIGNALING"),
    (re.compile(r"\bSignalling\b"), "Signaling"),
    (re.compile(r"\bsignalling\b"), "signaling"),
    (re.compile(r"\bFUELLING\b"), "FUELING"),
    (re.compile(r"\bFuelling\b"), "Fueling"),
    (re.compile(r"\bfuelling\b"), "fueling"),
    (re.compile(r"\bCHANNELLING\b"), "CHANNELING"),
    (re.compile(r"\bChannelling\b"), "Channeling"),
    (re.compile(r"\bchannelling\b"), "channeling"),
    (re.compile(r"\bDIALLING\b"), "DIALING"),
    (re.compile(r"\bDialling\b"), "Dialing"),
    (re.compile(r"\bdialling\b"), "dialing"),
    (re.compile(r"\bMARVELLOUS\b"), "MARVELOUS"),
    (re.compile(r"\bMarvellous\b"), "Marvelous"),
    (re.compile(r"\bmarvellous\b"), "marvelous"),
    (re.compile(r"\bJEWELLERY\b"), "JEWELRY"),
    (re.compile(r"\bJewellery\b"), "Jewelry"),
    (re.compile(r"\bjewellery\b"), "jewelry"),
    (re.compile(r"\bWOOLLEN\b"), "WOOLEN"),
    (re.compile(r"\bWoollen\b"), "Woolen"),
    (re.compile(r"\bwoollen\b"), "woolen"),
    (re.compile(r"\bKERBSIDE\b"), "CURBSIDE"),
    (re.compile(r"\bKerbside\b"), "Curbside"),
    (re.compile(r"\bkerbside\b"), "curbside"),
    (re.compile(r"\bCARBURETTORS\b"), "CARBURETORS"),
    (re.compile(r"\bCarburettors\b"), "Carburetors"),
    (re.compile(r"\bcarburettors\b"), "carburetors"),
    (re.compile(r"\bCARBURETTOR\b"), "CARBURETOR"),
    (re.compile(r"\bCarburettor\b"), "Carburetor"),
    (re.compile(r"\bcarburettor\b"), "carburetor"),
)

ID_RX = re.compile(r"(?<![A-Za-z0-9-])ENTIU-[A-Z]+-\d{3}")
EMAIL_RX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
URL_RX = re.compile(r"https?://\S+")


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}.{threading.get_ident()}")
    try:
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def convert_uk_to_us(text: str) -> str:
    out = text
    for rx, rep in US_WORD_SUBS:
        out = rx.sub(rep, out)
    return out


_STRICT_SYM_RX = re.compile(r"[\+\-\.<>=≤≥~\d\s/,·•\(\)%£$€¥°]+(?:\s*(?:mV|kW|kWh|kVA|kWp|KB|MB|GB|ms|Hz|px|mm|cm|km|kg|g|ml|min|hrs|hr|yr|yrs|mo|CO₂|gzip|W/m²K|dB|bar|V|A))?")
_STRICT_URL_EMAIL_RX = re.compile(r"(ENTIU-[A-Z0-9-]+|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z]{2,}|https?://\S+)", re.I)
_STRICT_ASCII_ALPHA_RX = re.compile(r"[A-Za-z]{2,}")
_STRICT_PH_EM_RX = re.compile(r"[\+\d\s\-\.\(\)]+·\s*\S+@\S+")
_STRICT_ID_RX = re.compile(r"(?:ID:\s*)?ENTIU-[A-Z0-9-]+")
_STRICT_CODE_RX = re.compile(r"(?:[A-Z]{2,4}-)+\d{2,4}")
_STRICT_PATH_RX = re.compile(r"[./][A-Z0-9-]+")
_STRICT_DIM_RX = re.compile(r"\d+(?:\s*[×xX]\s*\d+)+\s*(?:cm|mm|px|m|km)?")
_STRICT_TECH_RX = re.compile(r"[\d\.\-]*\s*(?:FPS\s+)?(?:WebGL2?|WebGPU|WGSL|GLSL|sACN|DMX|LFP|ASHP|PVT|BESS|DCFC|UPS|HVAC|SLA|CRT|OLED|CMYK|AdobeRGB)(?:\s*[/+·]\s*(?:WebGL2?|WebGPU|WGSL|GLSL|sACN|DMX|LFP|ASHP|PVT|BESS|DCFC|UPS|HVAC|SLA|CRT|OLED|CMYK|AdobeRGB))*", re.I)
_STRICT_SLASH_CODE_RX = re.compile(r"(?:[A-Z0-9]{2,6}(?:\s*\([^)]+\))?\s*[/·+↔→]\s*)+[A-Z0-9]{2,6}(?:\s*\([^)]+\))?")
_STRICT_EM_ID_PAIR_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\s*·\s*ENTIU-[A-Z0-9-]+")
_STRICT_SHORT_CODE_RX = re.compile(r"[A-Z0-9·/\-\s\[\]]{2,16}")
_STRICT_SHORT_SYMS_RX = re.compile(r"[\d\-·/]")
_STRICT_LATIN_TEL_RX = re.compile(r"(?:Tel|Fax):\s*\+[\d\s\-·•\(\)]+", re.I)
_COGNATE_EXACT = {
    "Salon", "Macarons", "Patisserie", "Mandarin (A1–C1)", "Sommelier",
    "Izakaya", "Pescatarian", "Mosel", "Marques", "Croissant Feuilleté",
    "Macaron d'Amiens", "Entremets & Éclairs", "Kardemummabulle",
}


def is_strict_invariant(s: str, lang: str) -> bool:
    st = s.strip()
    if not st or len(st) < 2:
        return True
    if not _STRICT_ASCII_ALPHA_RX.search(st):
        return True
    if _STRICT_URL_EMAIL_RX.fullmatch(st):
        return True
    if _STRICT_SYM_RX.fullmatch(st):
        return True
    if _STRICT_PH_EM_RX.fullmatch(st):
        return True
    if _STRICT_ID_RX.fullmatch(st):
        return True
    if _STRICT_CODE_RX.fullmatch(st) or _STRICT_PATH_RX.fullmatch(st):
        return True
    if _STRICT_DIM_RX.fullmatch(st):
        return True
    if _STRICT_TECH_RX.fullmatch(st):
        return True
    if _STRICT_SLASH_CODE_RX.fullmatch(st):
        return True
    if lang not in NON_LATIN_LANGS:
        if st in PERSON_NAMES_EXACT or st in _COGNATE_EXACT:
            return True
        if _STRICT_LATIN_TEL_RX.fullmatch(st):
            return True
    if st in LATIN_INVARIANT_EXACT:
        if st == "Menu" and lang not in MENU_LOANWORD_LANGS:
            return False
        if lang in NON_LATIN_LANGS and st in {"Studio", "Atelier", "Atelier Gallery", "Viennoiserie"}:
            return False
        return True
    if st.upper() == "MENU" and lang not in MENU_LOANWORD_LANGS:
        return False
    if "@" in st and _STRICT_EM_ID_PAIR_RX.fullmatch(st):
        return True
    if len(st) <= 16 and _STRICT_SHORT_CODE_RX.fullmatch(st) and _STRICT_SHORT_SYMS_RX.search(st) and not any(
        w in st.lower() for w in ("menu", "brief", "name", "home", "book", "open", "work", "page", "bay", "lab", "dark", "news", "rate", "fees")
    ):
        if len(st.split()) <= 2:
            return True
    return False


_BOOK_NOUN_EXEMPT_RX = re.compile(
    r"\b(?:service book|logbook|accrual books|spec book|open-book|"
    r"archival book|build book|book-matched|bookbinders|cash-basis books|"
    r"book launch(?:es)?|studios,\s*books|vinyl\s*&\s*books|exhibitions\s*&\s*books)\b",
    re.I,
)


def pre_process_for_mt(text: str) -> Tuple[str, Dict[str, str]]:
    """Protect IDs/emails/URLs and disambiguate 'Est.', 'Bay', and imperative 'Book' before MT."""
    tokens: Dict[str, str] = {}
    counter = 0

    def _tok(val: str) -> str:
        nonlocal counter
        key = f"XQZ{counter}ZQX"
        counter += 1
        tokens[key] = val
        return key

    s = URL_RX.sub(lambda m: _tok(m.group(0)), text)
    s = EMAIL_RX.sub(lambda m: _tok(m.group(0)), s)
    s = ID_RX.sub(lambda m: _tok(m.group(0)), s)

    # Disambiguate "Est." (Established vs Estimated — never Eastern Standard Time!)
    s = re.sub(r"\bEst\.\s*(?=(?:\d{4}|Soho|Demo)\b)", "Established ", s)
    s = re.sub(r"\bEst\.\s+", "Estimated ", s)

    # Disambiguate "<24m" -> "< 24 months" and "12 Mo" -> "12 months" (never Molybdenum 'Mo')
    s = re.sub(r"<(\d+)m\b", r"< \1 months", s)
    s = re.sub(r"\b(\d+)\s+Mo\b", r"\1 months", s)

    # Disambiguate "/nt" -> "/night" (never metric ton 'τόνο'/'tonna'/'طن')
    s = re.sub(r"/nt\b", "/night", s)

    # Disambiguate automotive/workshop/warehouse/clinic/fitness "Bay" (never touching "bay rum")
    # Never map "bay" to "service station" alone when petrol/gas-station ambiguity exists, nor "stall" (kiosk/booth).
    if not re.search(r"\bbay\s+rum\b", s, re.I):
        s = re.sub(r"\bsix-bay\b", "six-workstation", s, flags=re.I)
        s = re.sub(r"\btwo-bay\b", "two-workstation", s, flags=re.I)
        s = re.sub(r"\bfixed-bay\b", "fixed-workstation", s, flags=re.I)
        s = re.sub(r"\bhigh-bay\b", "high-rack", s, flags=re.I)
        s = re.sub(r"\bforklift loading bay\b", "forklift loading dock", s, flags=re.I)
        s = re.sub(r"\bloading-bay\b", "loading-dock", s, flags=re.I)
        s = re.sub(r"\bloading bay\b", "loading dock", s, flags=re.I)
        s = re.sub(r"\bforklift bay\b", "forklift dock", s, flags=re.I)
        s = re.sub(r"\bunloading bays\b", "unloading docks", s, flags=re.I)
        s = re.sub(r"\bContainer Destuffing Bays\b", "container unloading docks", s, flags=re.I)
        s = re.sub(r"\bcontainer destuffing\b", "container unloading", s, flags=re.I)
        s = re.sub(r"\bDestuffing Bays\b", "unloading docks", s, flags=re.I)
        s = re.sub(r"\bfrom your bay\b", "from your loading dock", s, flags=re.I)
        s = re.sub(r"\bat bay\b", "at loading dock", s, flags=re.I)
        s = re.sub(r"\bbay photo\b", "loading-dock photo", s, flags=re.I)
        s = re.sub(r"\bdouble bay\b", "double storage space", s, flags=re.I)
        s = re.sub(r"\bDeep-Freeze Bay\b", "Deep-Freeze Zone", s, flags=re.I)
        s = re.sub(r"\bFulfillment Bay\b", "Fulfillment Rack", s, flags=re.I)
        s = re.sub(r"\bstorage bay\b", "storage space", s, flags=re.I)
        s = re.sub(r"\binspection bays\b", "inspection stations", s, flags=re.I)
        s = re.sub(r"\bparking bay\b", "parking space", s, flags=re.I)
        s = re.sub(r"\bambulance bay\b", "ambulance entrance", s, flags=re.I)
        s = re.sub(r"\bstretcher bay\b", "stretcher station", s, flags=re.I)
        s = re.sub(r"\bisolation bays\b", "isolation zones", s, flags=re.I)
        s = re.sub(r"\bisolation bay\b", "isolation zone", s, flags=re.I)
        s = re.sub(r"\boxygen bay\b", "oxygen station", s, flags=re.I)
        s = re.sub(r"\bOxygen & Shock Bay\b", "Oxygen and shock treatment station", s, flags=re.I)
        s = re.sub(r"\bstabilisation bays\b", "stabilisation zones", s, flags=re.I)
        s = re.sub(r"\bherbivore bay\b", "herbivore enclosure", s, flags=re.I)
        s = re.sub(r"\bservice bays\b", "workstations", s, flags=re.I)
        s = re.sub(r"\bservice bay\b", "workstation", s, flags=re.I)
        s = re.sub(r"\bdiagnostics bay\b", "diagnostics workstation", s, flags=re.I)
        s = re.sub(r"\bclimate-controlled bay\b", "climate-controlled booth", s, flags=re.I)
        s = re.sub(r"\bRapid-Charge Bays\b", "Rapid-Charge Stations", s, flags=re.I)
        s = re.sub(r"\bDedicated Bays\b", "Dedicated Workstations", s, flags=re.I)
        s = re.sub(r"\bSpecialist bays\b", "Specialist workstations", s, flags=re.I)
        s = re.sub(r"\bWeybridge bays\b", "Weybridge workstations", s, flags=re.I)
        s = re.sub(r"\bPlatform Bay\b", "Training Platform", s, flags=re.I)
        s = re.sub(r"\bBumper Bays\b", "Lifting Stations", s, flags=re.I)
        s = re.sub(r"\bMain Bay\b", "Main Training Zone", s, flags=re.I)
        s = re.sub(r"\bMat Bays\b", "Mat Zones", s, flags=re.I)
        s = re.sub(r"\bRowing Squad Bays\b", "Rowing Squad Stations", s, flags=re.I)
        s = re.sub(r"\bfloor bays\b", "floor training zones", s, flags=re.I)
        s = re.sub(r"\bConditioning Bays\b", "Conditioning stations", s, flags=re.I)
        s = re.sub(r"\bconditioning bay\b", "conditioning station", s, flags=re.I)
        s = re.sub(r"\btesting bay\b", "testing station", s, flags=re.I)
        s = re.sub(r"\bcarriage bay\b", "carriage station", s, flags=re.I)
        s = re.sub(r"\bgait capture bay\b", "gait capture station", s, flags=re.I)
        s = re.sub(r"\bergometer bay\b", "ergometer station", s, flags=re.I)
        s = re.sub(r"\btelemetry bay\b", "telemetry station", s, flags=re.I)
        s = re.sub(r"\bbag bay\b", "punching bag station", s, flags=re.I)
        s = re.sub(r"\bdesignated bays\b", "designated training stations", s, flags=re.I)
        s = re.sub(r"\bAll Bays\b", "All Training Stations", s, flags=re.I)
        s = re.sub(r"\bat every bay\b", "at every training station", s, flags=re.I)
        s = re.sub(r"\bper bay\b", "per training station", s, flags=re.I)
        s = re.sub(r"\bClass & Bay Access\b", "Class & Training Zone Access", s, flags=re.I)
        s = re.sub(r"\bRequest Bay Slot\b", "Request a workshop appointment", s)
        s = re.sub(r"\bBook Workshop Bay\b", "Reserve a workshop appointment", s)
        s = re.sub(r"\bBook Bay\b", "Reserve a workshop appointment", s)
        s = re.sub(r"\bReserve Bay\b", "Reserve a workshop spot", s)
        s = re.sub(r"\bReserve a Cleanroom Bay\b", "Reserve a cleanroom workstation", s)
        s = re.sub(r"\bReserve Cleanroom Bay\b", "Reserve a cleanroom workstation", s)
        s = re.sub(r"\bWorkshop Bay\b", "workshop service station", s)
        s = re.sub(r"\bCleanroom Bay\b", "cleanroom workshop area", s)
        s = re.sub(r"\bBay Duration\b", "Time spent in the workshop", s)
        s = re.sub(r"\bBay Allocation\b", "Workstation allocation", s)
        s = re.sub(r"\bBay Estimate\b", "Workshop Estimate", s, flags=re.I)
        s = re.sub(r"\bBay Time\b", "Appointment time in the workshop", s, flags=re.I)
        s = re.sub(r"\bBay Turnaround\b", "Workshop turnaround", s, flags=re.I)
        s = re.sub(r"\bBay Scheduling\b", "Workshop Scheduling", s, flags=re.I)
        s = re.sub(r"\bBay Pricing\b", "Workshop Pricing", s, flags=re.I)
        s = re.sub(r"\bBay Reservation\b", "Workshop reservation", s)
        s = re.sub(r"\bBAY RESERVATION\b", "WORKSHOP RESERVATION", s)
        s = re.sub(r"\bBay Reviews\b", "Workshop Progress Reviews", s, flags=re.I)
        s = re.sub(r"\bBay Standards\b", "Workshop Standards", s, flags=re.I)
        s = re.sub(r"\bBay Bundles\b", "Workshop Packages", s, flags=re.I)
        s = re.sub(r"\bBay (\d+)\b", r"Workshop station \1", s)
        s = re.sub(r"\bbay slot\b", "workshop appointment", s, flags=re.I)
        s = re.sub(r"\bBAYS\b", "WORKSTATIONS", s)
        s = re.sub(r"\bBAY\b", "WORKSTATION", s)
        s = re.sub(r"\bbays\b", "workstations", s, flags=re.I)
        s = re.sub(r"\bbay\b", "workstation", s, flags=re.I)

    # Disambiguate imperative-verb "Book" / "book" (protecting all 16 noun-book contexts)
    if re.search(r"\bbooks?\b", s, re.I) and not _BOOK_NOUN_EXEMPT_RX.search(s):
        s = re.sub(r"^01\s*·\s*BOOK$", "01 · RESERVE", s)
        s = re.sub(r"^Book\s*→$", "Reserve →", s)
        s = re.sub(r"\bBook\s+Ocean\s+Slot\b", "Reserve ocean freight space", s)
        s = re.sub(r"\bBook\s+Diagnostic\s+Slot\b", "Schedule a diagnostic appointment", s)
        s = re.sub(r"\bBook\s+Pallet\s+Collection\b", "Schedule a pallet pickup", s)
        s = re.sub(r"\bBook\s+Same-Day\s+Collection\b", "Schedule a same-day freight pickup", s)
        s = re.sub(r"\bBook\s+Collection\b", "Schedule a freight pickup", s)
        s = re.sub(
            r"\bBook\s+(a|an|your|trays)\b",
            lambda m: ("Reserve " if m.group(0)[0].isupper() else "reserve ") + m.group(1),
            s,
            flags=re.I,
        )
        s = re.sub(r"\bBook\s+(?=Fika\s+Catering\b)", "Reserve ", s)
        s = re.sub(
            r"\bBook\s+(?=(?:Chair|Stay|Table|Slot|Priority\s+Slot|Brooklyn\s+Slot|"
            r"Vehicle|GDP\s+Shipment|Selection|Intro|Trial\s+Pass|Evening\s+Seating)\b)",
            "Reserve a ",
            s,
        )
        s = re.sub(r"\bBook\s+(?=[A-Z])", "Schedule a ", s)
        s = re.sub(r"\bbook\s+(?=[a-z])", "reserve ", s)
    if re.search(r"\bslots?\b", s, re.I):
        s = re.sub(r"^Slots$", "Time slots", s)
        s = re.sub(r"\bPriority\s+Slots\b", "Priority Time Slots", s)
        s = re.sub(r"\bocean\s+slots\b", "ocean freight time slots", s, flags=re.I)
        s = re.sub(r"\bChair\s+Slot\b", "Chair Appointment", s)
        s = re.sub(r"\bby\s+slot\b", "by appointment", s, flags=re.I)
        s = re.sub(r"\bhybrid\s+slots\b", "hybrid time slots", s, flags=re.I)
        s = re.sub(r"\bRequest\s+Calm\s+Slot\b", "Request a quiet appointment", s)
        s = re.sub(r"\bLinear\s+Slot\s+Gullies\b", "Linear drainage channels", s)

    return s, tokens


@functools.lru_cache(maxsize=16384)
def _prep_string_cached(s: str) -> str:
    prep_raw, prep_tok = pre_process_for_mt(s)
    prep_s = prep_raw
    for k, v in prep_tok.items():
        prep_s = prep_s.replace(k, v)
    return prep_s


def post_process_translation(src: str, tgt: str, lang: str, tokens: Dict[str, str]) -> str:
    out = re.sub(r"\s+", " ", (tgt or "").replace("\u200b", "")).strip()

    # Exact curated overrides first
    if src == "Menu" and lang in MENU_OVERRIDES:
        return MENU_OVERRIDES[lang]
    if src == "MENU" and lang in MENU_OVERRIDES:
        ov = MENU_OVERRIDES[lang]
        return ov.upper() if lang not in {"ar", "he", "hi", "ja", "ko", "th", "zh-cn", "zh-tw"} else ov
    if lang in BAY_PHRASE_OVERRIDES and src in BAY_PHRASE_OVERRIDES[lang]:
        return BAY_PHRASE_OVERRIDES[lang][src]
    if lang in UI_TERM_OVERRIDES and src in UI_TERM_OVERRIDES[lang]:
        return UI_TERM_OVERRIDES[lang][src]

    # Restore protected tokens
    for key, orig_val in tokens.items():
        if key in out:
            out = out.replace(key, orig_val)
        else:
            # Case-insensitive / spaced token recovery
            rx = re.compile(re.escape(key).replace("Z", r"\s*Z"), re.I)
            out = rx.sub(orig_val, out)

    # Verify all ENTIU-* IDs & emails from source are preserved verbatim
    for m in ID_RX.finditer(src):
        eid = m.group(0)
        if eid not in out:
            # Fix lowercased or spaced variants like "entiu-auto-001" or "ENTIU - AUTO - 001"
            fuzzy = re.compile(r"\b" + r"\s*-\s*".join(re.escape(p) for p in eid.split("-")) + r"\b", re.I)
            if fuzzy.search(out):
                out = fuzzy.sub(eid, out)
            else:
                out = f"{out} ({eid})"

    for m in EMAIL_RX.finditer(src):
        em = m.group(0)
        if em not in out:
            local, dom = em.split("@", 1)
            fuzzy_em = re.compile(re.escape(local) + r"\s*@\s*" + re.escape(dom), re.I)
            if fuzzy_em.search(out):
                out = fuzzy_em.sub(em, out)
            else:
                out = f"{out} {em}"

    # Ensure trailing '*' parity (normalize Japanese/CJK ※/＊ -> *)
    if src.rstrip().endswith("*"):
        if out.rstrip().endswith(("※", "＊")):
            out = re.sub(r"\s*[※＊]\s*$", " *", out).strip()
        elif not out.rstrip().endswith("*"):
            out = out.rstrip() + " *"
    elif out.rstrip().endswith("*"):
        out = re.sub(r"\s*\*\s*$", "", out).strip()

    # Ensure RTL directional arrow mirroring for ar & he
    if lang in RTL_LANGS:
        if src.rstrip().endswith("→"):
            out = re.sub(r"\s*[→←]+\s*$", "", out).strip() + " ←"
        elif "→" in out:
            out = out.replace("→", "←")

    # Strip any accidental residual delimiter artifacts
    out = out.replace("[[§]]", "").replace("§§§", "").replace("[UNK]", "").strip()
    out = normalize_sample_tag(out, lang)
    return out or src


class FreeTranslatorClient:
    def __init__(self) -> None:
        self.sess = requests.Session()
        self.sess.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        })
        self._bing_auth: Optional[Tuple[str, str, str, str]] = None
        self._bing_uses = 0

    def _refresh_bing_auth(self) -> Tuple[str, str, str, str]:
        resp = self.sess.get("https://www.bing.com/translator", timeout=15)
        resp.raise_for_status()
        html = resp.text
        m_ig = re.search(r'IG:"([^"]+)"', html)
        m_iid = re.search(r'data-iid="([^"]+)"', html)
        m_abuse = re.search(r'params_AbusePreventionHelper\s*=\s*\[(\d+),"([^"]+)"', html)
        if not (m_ig and m_iid and m_abuse):
            raise RuntimeError("Could not parse Bing translator session tokens")
        self._bing_auth = (m_ig.group(1), m_iid.group(1), m_abuse.group(1), m_abuse.group(2))
        self._bing_uses = 0
        return self._bing_auth

    def translate_clients5(self, texts: Sequence[str], lang: str) -> Optional[List[str]]:
        tl = CLIENTS5_LANG_MAP[lang]
        for attempt in range(4):
            try:
                r = self.sess.post(
                    "https://clients5.google.com/translate_a/t",
                    params={"client": "dict-chrome-ex", "sl": "en", "tl": tl},
                    data=[("q", t) for t in texts],
                    timeout=25,
                )
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, list) and len(data) == len(texts):
                        out: List[str] = []
                        for item in data:
                            if isinstance(item, str):
                                out.append(item)
                            elif isinstance(item, list) and item:
                                out.append(str(item[0]))
                            else:
                                out.append("")
                        if all(x.strip() for x in out):
                            return out
                if r.status_code in (429, 500, 502, 503, 504):
                    time.sleep((1.5 ** attempt) + random.uniform(0.3, 0.9))
                    continue
                return None
            except Exception:
                time.sleep((1.5 ** attempt) + random.uniform(0.2, 0.7))
        return None

    def translate_bing(self, texts: Sequence[str], lang: str) -> Optional[List[str]]:
        to_code = BING_LANG_MAP[lang]
        sep = "\n[[§]]\n"
        payload = sep.join(texts)
        for attempt in range(3):
            try:
                if self._bing_auth is None or self._bing_uses >= 15:
                    self._refresh_bing_auth()
                ig, iid, key, token = self._bing_auth
                self._bing_uses += 1
                r = self.sess.post(
                    f"https://www.bing.com/ttranslatev3?isVertical=1&IG={ig}&IID={iid}.{self._bing_uses}",
                    data={"fromLang": "en", "to": to_code, "text": payload, "token": token, "key": key},
                    headers={"Referer": "https://www.bing.com/translator", "Origin": "https://www.bing.com"},
                    timeout=25,
                )
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, list) and data and "translations" in data[0]:
                        txt = data[0]["translations"][0]["text"]
                        parts = [p.strip() for p in re.split(r"\s*\[\[\s*§\s*\]\]\s*", txt)]
                        if len(parts) == len(texts) and all(parts):
                            return parts
                self._bing_auth = None
                time.sleep(1.0 + random.uniform(0.2, 0.6))
            except Exception:
                self._bing_auth = None
                time.sleep(1.0 + random.uniform(0.2, 0.6))
        return None

    def translate_mymemory_single(self, text: str, lang: str) -> Optional[str]:
        try:
            from deep_translator import MyMemoryTranslator

            mm_map = {
                "zh-cn": "zh-CN", "zh-tw": "zh-TW", "pt": "pt-PT", "pt-br": "pt-BR",
                "fr": "fr-FR", "fr-ca": "fr-CA", "es": "es-ES", "es-mx": "es-MX",
                "no": "nb-NO", "he": "he-IL", "ar": "ar-SA", "ja": "ja-JP",
                "ko": "ko-KR", "el": "el-GR", "vi": "vi-VN", "uk": "uk-UA",
            }
            tl = mm_map.get(lang, lang)
            res = MyMemoryTranslator(source="en-GB", target=tl).translate(text)
            if res and res.strip():
                return res.strip()
        except Exception:
            pass
        return None

    def translate_batch(self, texts: Sequence[str], lang: str) -> List[str]:
        if not texts:
            return []
        prepped = [pre_process_for_mt(t) for t in texts]
        mt_inputs = [p[0] for p in prepped]

        # For es-mx, try Bing first? Note Bing uses "es" without es-MX distinction,
        # whereas clients5 supports es-MX; keep clients5 primary and Bing fallback.
        translated: Optional[List[str]] = self.translate_clients5(mt_inputs, lang)
        if translated is None:
            # Try Bing in smaller chunks (<= 20)
            out_bing: List[str] = []
            ok_bing = True
            for off in range(0, len(mt_inputs), 20):
                chunk = mt_inputs[off : off + 20]
                res = self.translate_bing(chunk, lang)
                if res is None:
                    ok_bing = False
                    break
                out_bing.extend(res)
            if ok_bing:
                translated = out_bing

        if translated is None:
            # Recursive split / single-item fallback
            if len(texts) > 1:
                mid = len(texts) // 2
                return self.translate_batch(texts[:mid], lang) + self.translate_batch(texts[mid:], lang)
            single = self.translate_bing(mt_inputs, lang)
            if single:
                translated = single
            else:
                mm = self.translate_mymemory_single(mt_inputs[0], lang)
                translated = [mm if mm else mt_inputs[0]]

        return [
            post_process_translation(orig, raw_t, lang, tok)
            for orig, raw_t, (_, tok) in zip(texts, translated, prepped)
        ]


def load_existing_prefix(lang: str) -> List[str]:
    cand_paths = [TPL_LOC_DIR / f"{lang}.json"]
    if lang in LEGACY_SOURCE_FOR_CANONICAL:
        cand_paths.append(TPL_LOC_DIR / f"{LEGACY_SOURCE_FOR_CANONICAL[lang]}.json")
    for p in cand_paths:
        if p.is_file():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [str(x) for x in data]
    return []


def build_batches(indices: List[int], src: List[str], max_items: int = 55, max_chars: int = 2400) -> List[List[int]]:
    batches: List[List[int]] = []
    cur: List[int] = []
    cur_chars = 0
    for idx in indices:
        s_len = len(src[idx])
        if cur and (len(cur) >= max_items or cur_chars + s_len > max_chars):
            batches.append(cur)
            cur = []
            cur_chars = 0
        cur.append(idx)
        cur_chars += s_len
    if cur:
        batches.append(cur)
    return batches


def process_language(lang: str, src: List[str], force_repair: bool = True) -> dict:
    t0 = time.time()
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    ckpt_path = CKPT_DIR / f"ckpt_{lang}.json"
    out_path = TPL_LOC_DIR / f"{lang}.json"

    arr: List[str] = [""] * len(src)
    existing = load_existing_prefix(lang)
    for i in range(min(len(existing), len(src))):
        arr[i] = existing[i]

    # Resume from checkpoint if present and longer/more complete
    if ckpt_path.is_file():
        try:
            ck = json.loads(ckpt_path.read_text(encoding="utf-8"))
            if isinstance(ck, list) and len(ck) == len(src):
                for i, v in enumerate(ck):
                    if isinstance(v, str) and v.strip():
                        arr[i] = v
        except Exception:
            pass

    todo_indices: List[int] = []
    for i, s in enumerate(src):
        cur = arr[i].strip() if i < len(arr) else ""
        if not cur:
            todo_indices.append(i)
        elif i < 3925 and force_repair and cur == s and not is_strict_invariant(s, lang):
            todo_indices.append(i)
        elif i < 3925 and lang in RTL_LANGS and s.rstrip().endswith("→") and not cur.rstrip().endswith("←"):
            # Fix RTL arrow direction directly
            arr[i] = re.sub(r"\s*[→←]+\s*$", "", cur).strip() + " ←"
        elif i < 3925 and s == "Menu" and cur == "Menu" and lang not in MENU_LOANWORD_LANGS:
            arr[i] = MENU_OVERRIDES.get(lang, cur)
        elif i < 3925 and lang in BAY_PHRASE_OVERRIDES and s in BAY_PHRASE_OVERRIDES[lang]:
            arr[i] = BAY_PHRASE_OVERRIDES[lang][s]

    if todo_indices:
        client = FreeTranslatorClient()
        batches = build_batches(todo_indices, src)
        for b_idx, idxs in enumerate(batches, 1):
            batch_texts = [src[i] for i in idxs]
            res_texts = client.translate_batch(batch_texts, lang)
            for i, tr in zip(idxs, res_texts):
                arr[i] = tr
            if b_idx % 5 == 0 or b_idx == len(batches):
                atomic_write_text(ckpt_path, json.dumps(arr, ensure_ascii=False, separators=(",", ":")))
            time.sleep(random.uniform(0.10, 0.22))

    # Final normalization & invariant pass on all 10,688 entries
    for i, s in enumerate(src):
        if not arr[i] or not arr[i].strip():
            arr[i] = s
        else:
            # Ensure post-checks (ENTIU-*, email, RTL arrow, Menu, Bay)
            _, tok = pre_process_for_mt(s)
            arr[i] = post_process_translation(s, arr[i], lang, {})
            if s == "Menu" and lang in MENU_OVERRIDES:
                arr[i] = MENU_OVERRIDES[lang]
            elif s == "MENU" and lang in MENU_OVERRIDES:
                ov = MENU_OVERRIDES[lang]
                arr[i] = ov.upper() if lang not in NON_LATIN_LANGS else ov
            elif lang in BAY_PHRASE_OVERRIDES and s in BAY_PHRASE_OVERRIDES[lang]:
                arr[i] = BAY_PHRASE_OVERRIDES[lang][s]

    payload = json.dumps(arr, ensure_ascii=False, separators=(",", ":"))
    atomic_write_text(out_path, payload)

    # Sync legacy alias if applicable
    for alias, canon in ALIAS_EXPORTS.items():
        if canon == lang:
            atomic_write_text(TPL_LOC_DIR / f"{alias}.json", payload)

    dt = time.time() - t0
    same_non_inv = sum(1 for i in range(len(src)) if arr[i] == src[i] and not is_strict_invariant(src[i], lang))
    return {
        "lang": lang,
        "total": len(arr),
        "translated_now": len(todo_indices),
        "same_non_inv": same_non_inv,
        "seconds": round(dt, 1),
    }


def build_english_and_meta(src: List[str]) -> None:
    en_gb_payload = json.dumps(src, ensure_ascii=False, separators=(",", ":"))
    atomic_write_text(TPL_LOC_DIR / "en-gb.json", en_gb_payload)

    en_us = [convert_uk_to_us(s) for s in src]
    en_us_payload = json.dumps(en_us, ensure_ascii=False, separators=(",", ":"))
    atomic_write_text(TPL_LOC_DIR / "en-us.json", en_us_payload)

    # Ensure legacy aliases are synced if canonical files exist
    for alias, canon in ALIAS_EXPORTS.items():
        cpath = TPL_LOC_DIR / f"{canon}.json"
        if cpath.is_file():
            atomic_write_text(TPL_LOC_DIR / f"{alias}.json", cpath.read_text(encoding="utf-8"))

    tdirs = [p for p in (ROOT / "templates" / "v4").glob("ENTIU-*") if p.is_dir()]
    meta = {
        "version": "4.2.0",
        "templates": len(tdirs),
        "styles_count": 60,
        "index_cumulative": 3925,
        "total_strings": len(src),
        "packs": len(ALL_34_CANONICAL),
        "canonical_r5": True,
        "aliases": sorted(ALIAS_EXPORTS.keys()),
    }
    atomic_write_text(META_PATH, json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    diff_us = sum(1 for a, b in zip(src, en_us) if a != b)
    print(f"[EN] Wrote en-gb.json (10688), en-us.json ({diff_us} US-localized strings), synced aliases, updated meta.json.")


def translate_success_messages() -> None:
    """Translate the 6 form data-success-msg strings across all 32 languages and cache to CKPT_DIR."""
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = CKPT_DIR / "data_success_msgs_34.json"
    client = FreeTranslatorClient()
    res: Dict[str, Dict[str, str]] = {
        "en-gb": {m: m for m in DATA_SUCCESS_MSGS},
        "en-us": {m: convert_uk_to_us(m) for m in DATA_SUCCESS_MSGS},
    }
    for lang in CANONICAL_NON_EN:
        tr = client.translate_batch(list(DATA_SUCCESS_MSGS), lang)
        res[lang] = dict(zip(DATA_SUCCESS_MSGS, tr))
        time.sleep(0.15)
    atomic_write_text(out_file, json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(f"[SUCCESS_MSGS] Saved 34-language data-success-msg map -> {out_file}")


CJK_LANGS = {"ja", "zh-cn", "zh-tw"}
ALL_CJK_HANGUL_LANGS = {"ja", "ko", "zh-cn", "zh-tw"}
CJK_ONLY_RX = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
HANGUL_RX = re.compile(r"[\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]")
KANA_RX = re.compile(r"[\u3040-\u30ff]")
ARABIC_RX = re.compile(r"[\u0600-\u06ff]")
HEBREW_RX = re.compile(r"[\u0590-\u05ff]")
CYRILLIC_RX = re.compile(r"[\u0400-\u04ff]")
THAI_RX = re.compile(r"[\u0e00-\u0e7f]")
DEVA_RX = re.compile(r"[\u0900-\u097f]")
GREEK_RX = re.compile(r"[\u0370-\u03ff]")
GARBAGE_RX = re.compile(r"(QueryParams|-->|\}\}|\]\}|\[\[§\]\]|§§§|XQZ|ZQX|\[UNK\])")
ARROW_REASON_RX = re.compile(r"\([^)]*->[^)]*\)")
US_UK_LEAK_RX = re.compile(
    r"\b(?:"
    r"catalogues?|programmes?|enrolments?|enrol|"
    r"colours?|coloured|labour|grey|centres?|fibres?|fibreglass|theatres?|"
    r"metres?|litres?|kilometres?|harbours?|flavours?|neighbourhood|"
    r"travelling|modelling|instalment|enquir(?:y|ies)|aluminium|defence|"
    r"personalised|customised|minimis(?:e|es|ed|ing)|maximis(?:e|es|ed|ing)|"
    r"prioritis(?:ed|ation)|itemised|vapours?|"
    r"specialis(?:e|es|ed|ing)|reorganisations?|organisations?|"
    r"stabilis(?:e|es|ed|ing|ation)|anodising|armoured|authorisation|"
    r"caramelised|catheterisation|decarbonisation|dialled|gelatinised|"
    r"haematology|anaesthetic|analogue|levelled|marshalling|nebulisation|"
    r"optimisers?|orthopaedic|palletis(?:ation|ing)|panelled|periodised|"
    r"pressurisation|socialisation|sterilisation|"
    r"labelling|cancelled|signalling|fuelling|channelling|dialling|"
    r"marvellous|jewellery|woollen|kerbside|carburettors?"
    r")\b",
    re.I,
)
BAD_BOOK_NOUN_RX = re.compile(
    r"(?:"
    r"\b(?:libro|libros|libri|livro|livros|livre|livres|carte)\b"
    r"|\bboek(?!en\b|t\b|te\b|ten\b|ing|binder)[^\W\d_]+"
    r"|cărț\w*|buch(?!en\b|ung|t\b|te\b|ten\b|st\b)|bücher"
    r"|\b(?:bog|bøger|böcker)\w*"
    r"|\bbok(?!a\b|ar\b|as\b|at\b|ad\b|ade\b|ning)"
    r"|książ\w*|księgozb\w*"
    r"|officina del libro|oficina de livros?|atelier de carte|kni[žz]n[íáýéěo]\w*|kn[ií]h\w*|kníž\w*"
    r"|könyv\w*|bokverkstad\w*|bogværksted\w*|εργαστηρίου βιβλίου|\bβιβλί\w*"
    r"|книж\w*|книг\w*"
    r"|(?<!م)كتاب|(?<!م)كتب|الكتاب"
    r"|ספרים|(?:^|\s)[הלב]ספר\b|(?<![א-ת])ספר(?!ינט|\s+לנו)"
    r"|पुस्तक|किताब|ブック|本の|図書|本を|書籍|图书|圖書|书籍|書籍|书托盘|書托盤|도서|(?<![가-힣])책(?!(?:임|상|정))|\bbuku\b"
    r"|(?<!danh\s)(?<!ngân\s)(?<!chính\s)\bsách\b|หนังสือ"
    r")",
    re.I,
)
BAD_SLOT_LEAK_RX = re.compile(
    r"(?:"
    r"tragamonedas|machines?\s+à\s+sous|игров\w+\s+автомат\w*|老虎机|老虎機"
    r"|spielautomat\w*|\bautomaten\b|\bautomaty\b|spilleautomat\w*|nyerőgép\w*|caça-níqueis"
    r"|κουλοχέρ\w*|máy\s+đánh\s+bạc|peliautomaat\w*|hybridipelit|slotmaskin\w*"
    r"|spillemaskin\w*|păcănele|herní\s+automat\w*|hybridautomater|stolautomat\w*|čakací\s+automat\w*"
    r"|Ocean\s+Slot|Slot\s+Ocean|Calm\s+Slot|Slot\s+Gullies|Diagnose-Slot|Diagnostische\s+Slot"
    r"|สล็อต|ลำห้วย"
    r")",
    re.I,
)
BAD_GARBLED_LOANWORD_RX = re.compile(
    r"(?:"
    r"Re-paltising|showcaler|\bbackback\b|\briging\b"
    r"|\bCharbee\b|\bPerchment\b|\bCocoo\b|\bOcher\b|\bJuliananna\b|\bSadlery\b|\bHarth\b"
    r"|\bMERCER\s+ALEY\b|\bTicket-Both\b|\bReferer\s+Gantry\b|\bForest\s+Steam\s*&\s*Scarp\b|\bCedarwood\s+Scarp\b|\bSurdough\b"
    r"|\bSlids\b|\bZelatin\b|\bETFF\b|\bLOGGGED\b|\bTraition\b|Повний\s+UK\s*/\s*Euro\s+Palet|梅里idian|\bsaACN\b|Alinia\s+Smile"
    r"|\bBarberes\b|\bSuverain\b|\bNoary\b|\bANTITRONST\b|\bPikon\b|\bPre-Arival\b|\bDeating\b|\bCancery\b"
    r"|\bSQUAT\s*&\s*MINGE\b"
    r"|\bKNETIK\b|\bPULSWAVE\b|\bSeeds\s+A\b|\bdateroom\b|\bINTER\s+TEMPLE\b|\bContainered\b|\bSpelled\b|\bdétreme\b"
    r"|\bInstruction\s+Chambers\b|\bIllustrator\s+Studio\b|\bThermal\s+Print\s+Print\b"
    r"|Conservatory\s+Tea\s+Plants|Mark,\s+Model\s*&\s*Year"
    r"|Wall\s+Wall|[€$£]\s*/?\s*τόνο|\$/τόνο|€/τόνο|/tonna|/tontti|ковтан\w*|υπογλυκαιμ\w*|ipoallergen\w*"
    r"|Interior\s+Conservation|פלוש-mount|Band\s+Band|Focus\s+Focus|Junior\s+junior|PRAKSIS\s+PRAKSIS|IOT\s+IOT"
    r"|熟肉条|熟肉條|Solmar\s+Beach|Aurelia\s+Beach|milisayd[ıi]|İLETİŞİM\s+ŞERİDİ"
    r")",
    re.I,
)
_EXACT_VERBATIM_INVARIANTS = {
    "AdobeRGB + CMYK",
    "PL · DE · NL · UK",
    "PLA",
    "AKE (LD3)",
    "PMC (P6P)",
}
BAD_STALL_RX = re.compile(
    r"(?:"
    r"\b(?:banca|kraam|stánok|stánk|taraba|bódé|stall|bod|kiosk\w*|standı)\b"
    r"|workshopkraam|verkstadsstall|værkstedsbod|lagerbod|inspektionsstall|workshop-stand|stand d'atelier|stand di stoccaggio"
    r"|киоск|περίπτερο|كشك|דוכן|स्टॉल|摊位|攤位|出店|매점|gian hàng|แผงขาย"
    r")",
    re.I,
)
BAD_PREPROCESS_LEAK_RX = re.compile(
    r"\b(?:"
    r"Book\s+Service\s+Slot|Reserve\s+Service\s+Slot|"
    r"Book\s+Workshop(?:\s+Slot)?|Workshop\s+Slot(?:\s+(?:Time|Duration))?|"
    r"Workshop\s+Stall|Workshop\s+Turnaround(?:\s+Summary)?|"
    r"Workstation\s+\d+|Cleanroom\s+Work\s+Area|"
    r"Service\s+Station\s+\d+|Workshop\s+Reservation|"
    r"Conditioning\s+Stations|Destuffing\s+Docks|Oxygen\s*&\s*Shock\s+Station|"
    r"Reserve\s+a\s+workshop\s+appointment|Workshop\s+service\s+station|"
    r"Time\s+spent\s+in\s+the\s+workshop|Appointment\s+time\s+in\s+the\s+workshop|"
    r"Reserve\s+ocean\s+freight\s+space|Schedule\s+a\s+diagnostic\s+appointment|"
    r"Schedule\s+a\s+freight\s+pickup|Schedule\s+a\s+pallet\s+pickup|"
    r"Linear\s+drainage\s+channels|Request\s+a\s+quiet\s+appointment|"
    r"Priority\s+Time\s+Slots|ocean\s+freight\s+time\s+slots|Chair\s+Appointment|"
    r"Old\s+Track\s+Precinct"
    r")\b",
    re.I,
)
_NON_LATIN_EN_NUM_RX = re.compile(
    r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
    r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)\b"
)
TRUE_SPLICE_RX = re.compile(
    r"(?:[\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0621-\u064a\u0900-\u0963\u0966-\u097f][a-z]{2,}"
    r"|[a-z]{2,}[\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0621-\u064a\u0900-\u0963\u0966-\u097f])"
)
TRUE_SPLICE_1LET_RX = re.compile(
    r"(?:[\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0900-\u0963\u0966-\u097f][a-z\u00df-\u00f6\u00f8-\u00ff]"
    r"|[a-z\u00df-\u00f6\u00f8-\u00ff][\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0900-\u0963\u0966-\u097f])"
)
TRUE_SPLICE_TH_RX = re.compile(
    r"(?:[\u0e00-\u0e7f][A-Za-zÀ-ÿ]{2,}|[A-Za-zÀ-ÿ]{2,}[\u0e00-\u0e7f])"
)
BAD_DE_BAY_RX = re.compile(
    r"\b(?:Buche|Bucht\w*)\b|Sechs-Buchen|Zwei-Buchen|Buchtzuweisung|Bucht-Kostenvoranschlag|[A-Za-zÄÖÜäöüß]+bucht\b",
    re.I,
)
BAD_BAY_ALL_RX = re.compile(
    r"(?:\b(?:zatok[aąęiy]?|buche|bucht\w*|baie|baies|bahía|bahías|baía|baías|baia|baias|bugt\w*|bukt\w*|lahti|lahden|lahtia|lahtien|teluk|vịnh)\b"
    r"|κόλπο\w*|залив\w*|бухт\w*|خليج|מפרץ|खाड़ी|海湾|港湾|海灣|港灣|湾|灣|อ่าว"
    r"|(?<![가-힣])만(?![가-힣])|해만)",
    re.I,
)
BAD_BAY_GAS_RX = re.compile(
    r"Tankstell|station-service|stations-service|bensinstasjon|"
    r"estaci[oó]n(?:es)? de servicio|stazion[ei] di servizio|"
    r"[čc]erpac[ií]\w* stanic|huoltoasem|πρατήρι|주유소|ガソリンスタンド|"
    r"benzinestation|postos? de gasolina|stacj[aei] paliw|"
    r"автозаправ|бензозаправ|محطة وقود|תחנת דלק|पेट्रोल पंप|加油站|trạm xăng|ปั๊มน้ำมัน",
    re.I,
)
_ADJ_DUP_EXEMPT_PAIRS = {
    ("Garden Lawn", "Garden Pavilion Lawn"),
}
_EXPLICIT_SHIFT_REPAIR_INDICES: Dict[str, Set[int]] = {
    "fr-ca": {1647, 1654, 1662, 1667, 1672},
    "de": {3794, 3797, 3806},
    "pt-br": {3847},
    "th": {2492, 2502},
}
_PHYSICAL_SLOT_INDICES: Set[int] = {3473, 9342, 9923}
SHORT_UNIT_RX = re.compile(r"^(\d+(?:\.\d+)?)\s*(?:mm|cm|m|km|min|hr|hrs|ms|kW|kWh|kVA|kWp|V|A|Hz)$")
_CHK_DEC_NUM_RX = re.compile(r"(?<![A-Za-z0-9.])(\d+\.\d+)(?![A-Za-z0-9.])")
_CHK_DEC_SCALE_AFTER_RX = re.compile(r"^\s*(?:[MK]\b|million\b)", re.I)
_CHK_SQFT_RX = re.compile(r"\b(\d[\d,]*)\s*sq\s*ft\b", re.I)
_CHK_M2_RX = re.compile(r"(\d[\d.,\s\u00a0]*)\s*(?:m²|m2|㎡)(?![A-Za-z])", re.I)
_CHK_M2_RATE_STRIP_RX = re.compile(
    r"(?:[£$€]\s*[\d.,]+\s*/\s*(?:m²|m2)|[\d.,]+\s*(?:EUR|USD|GBP)\s*/\s*(?:m²|m2))",
    re.I,
)
BAD_GAS_SAFE_RX = re.compile(
    r"ガス金庫|Coffre-fort|Caja\s+fuerte|Cassaforte|газовый\s+сейф|Газовый\s+сейф|"
    r"Gaz\s+Kasas[ıi]|\bsejf(?:ie|u|em|y|ów)?\b|Bezpiecznik\s+gazowy|Bình\s+gas\s+an\s+toàn",
    re.I,
)
BAD_KO_ASH_RX = re.compile(r"재프레임|(?<![A-Za-z])Ash(?![A-Za-z])")

BAD_VET_THEATRE_RX = re.compile(
    r"(?:teatr\w*|theat(?:re|er)|théâtre|divadl\w*|teatteri\w*|tiyatro\w*|teater\w*)"
    r"|\bszínház\w*\b|sân\s*khấu|θέατρ\w*|театр\w*|المسرح|مسرح|תיאטרון|(?<!ऑपरेशन\s)थिएटर|(?<!ऑपरेशन\s)थियेटर|रंगमंच|剧院|剧场|劇院|劇場|シアター|극장|nhà\s*hát|โรงละคร",
    re.I,
)
BAD_TIMBER_ASH_RX = re.compile(
    r"\b(?:tuhka\w*|hamu|aske|aska|abu|tro|cinz(?:a|ento))\b"
    r"|ясеневого\s+кольору|στάχτ\w*|τέφρ\w*|رماد|אפר|राख",
    re.I,
)
BAD_TIMBER_ASH_CASE_RX = re.compile(r"(?<![A-Za-z])Ash(?![A-Za-z])")
BAD_RUNWAY_RX = re.compile(
    r"pas(?:a|em|y)?\s+startow\w*|\bwybieg\w*\b|landebahn\w*|piste\s+de\s+d[ée]collage|"
    r"pista\s+de\s+decolagem|\bpist(?:a|ă|e|as|ei)?\b|sfilat\w*|passerell\w*|"
    r"landingsbaan|startbahn|dr[áa]h[ay]|kifut[óo](?:p[áa]ly\w*|modell\w*)|landningsban\w*|rulleban\w*|"
    r"\bban(?:e|en|an|ans|emodel|efølsomhed)\b|\bbaanmodel\b|kiitotie\w*|διάδρομ\w*|διαδρόμ\w*|"
    r"подіум\w*|злітно-посадкової\w*|взлетно-посадочн\w*|взлета|المدرج|سيناريوهات\s+العرض|مسار\s+الإقلاع|"
    r"מסלול(?!\s+(?:מזומנים|פיננסי))|हवाई\s+पट्टी|(?<![现現资資]金)跑道|滑走路|활주로|landasan(?:\s+pacu)?|đường\s+băng|ทางวิ่ง",
    re.I,
)
BAD_SPACE_HEAT_RX = re.compile(
    r"Космическ\w*|kosmiczn\w*|espacial|spațială|Rymdvärme|Uzay\s+Isısı|الفضاء|अंतरिक्ष|우주열|อวกาศ",
    re.I,
)
BAD_CAT_B_RX = re.compile(
    r"(?<![A-Za-z\u0400-\u04ff])(?:gato|kissa|chat|kucing|katt|ked[iİ]|m[eè]o|kot)-[bB](?![A-Za-z\u0400-\u04ff])"
    r"|(?<![A-Za-z\u0400-\u04ff])(?:кіт|кішка|кот|кошка)-[bбBБ](?![A-Za-z\u0400-\u04ff])"
    r"|חֲתוּל-[bB]|חתול-[bB]",
    re.I,
)
BAD_COMMERCIAL_AD_RX = re.compile(
    r"re[ck]l[aá]m\w*|publici(?:t\w*|dad)|werb\w*|реклам\w*|โฆษณา|广告|廣告|広告|광고|إعلان|פרסומ|विज्ञापन|quảng\s*cáo|reclame\w*|pubblicit\w*|hirdet[eé]s|mainos|annonc\w*|annons\w*|anúncio|anuncio|iklan"
    r"|διαφημιστικ\w*|\bpub\b|コマーシャル|\bu[nm]\s+comercial\b",
    re.I,
)
BAD_WOOD_MAINS_RX = re.compile(
    r"Stromnetz|Red\s+el[ée]ctrica|сеть|мереж\w*|เมน|电源|電源|شبكة|רשת|विद्युत|hálózat|sähköverkko|strømnett|elnet|elnät|rete\s+elettrica|rede\s+el[ée]trica|réseau|leidingnet|elektrická\s+síť|elektrická\s+sieť|sieć"
    r"|أنابيب|\bsíť\b|lysnet\w*|δίκτυ\w*|verkkovirta|חשמל|मुख्य\s*धारा\w*|fővezeték\w*|listrik|alimentazione|薪ストーブ|주전원|elektriciteitsnet|rețeaua\s+de\s+alimentare|elektrick[ée]\s+rozvody|şebeke|nguồn\s+điện",
    re.I,
)
BAD_CO2_COFFEE_RX = re.compile(r"\b(?:kahve|coffee|kawa|kaffee|caf[eé])\b|кофе", re.I)
BAD_AP_ACCESS_RX = re.compile(
    r"punkt\w*\s+dost[eę]p\w*|точе?к\w*\s+доступа|точо?к\s+доступу|access\s+point|nút\s+truy\s+cập|נקודות\s+גישה|نقاط\s+الوصول",
    re.I,
)
BAD_AC_LITERAL_RX = re.compile(
    r"aire\s+acondicionado|ar[\s-]+condicionado|climatisation|klimaanlage|klimatyzacja|condizionamento"
    r"|تكييف\s+الهواء|مكيف|מיזוג\s+אוויר|\bklima\b|кондиционер|кондиціонер|เครื่องปรับอากาศ|แอร์|điều\s+hòa|エアコン|에어컨|空调|空調"
    r"|\bпарка\s+ВС\b|zeehonden|\bporto\b|\bmühür\b|σφράγισης|الختم|חותמות|пломби",
    re.I,
)
BAD_CT_MED_RX = re.compile(
    r"tomograf\w*|томограф\w*|الأشعة\s+المقطعية|תומוגרפ|टॉमोग्राफी|คอมพิวเตอร์โทโมกราฟี|断層撮影|단층촬영|层析|層析"
    r"|(?<![A-Za-zА-Яа-яІіЇїЄєҐґ])КТ(?![A-Za-zА-Яа-яІіЇїЄєҐґ])",
    re.I,
)
BAD_CAD_PLOT_RIG_RX = re.compile(
    r"spiknutí|مؤامرة|עלילת|\btomt(?:er)?\b|\bgrunde\b|tontit|οικόπεδ\w*|ділянк\w*|parcell?es?|parcelas|\btrama\b|חלקות|भूखंड\w*|\btelkek\b|kecurangan|談合|pozemky|แปลงเสื้อผ้า|буровой|бурової|свердловин|krund|grundstück|\bparcele\b|сюжет",
    re.I,
)
BAD_LAND_PLOT_STORY_RX = re.compile(
    r"spiknutí|مؤامرة|עלילת|\btrama\b|कथानक|сюжетн\w*|сценари\w*|сценарій|cốt\s+truyện|情节|情節|enredo|cenário|hľadanie\s+scenára|绘图|繪圖",
    re.I,
)
_CAD_RIG_PLOT_INDICES: Set[int] = {1926, 1928, 1939, 6871, 6874, 6912, 6913, 6974, 6998, 7046, 7107}
BAD_FLOOR_COACH_BUS_RX = re.compile(
    r"autokar\w*|autobus\w*|autocar\w*|gulvbuss\w*|etagenwagen|πούλμαν|otobüs\w*|carrozze|عربة|2階バス|รถโค้ช|xe\s*khách|客車|客车",
    re.I,
)
BAD_VET_SENIOR_HUMAN_RX = re.compile(
    r"personas\s+mayores|adultos\s+mayores|пожилых\s+людей|\bper\s+anziani\b|degli\s+anziani|ηλικιωμένους(?!\s+ζώ)|літніх\s+людей|людей\s+похилого\s+віку|老年人|노인|lansia|người\s+cao\s+tuổi|הגיל\s+המבוגר|קשישים|dos\s+idosos|de\s+idosos|pour\s+les\s+aînés|personnes\s+âgées|\büst\s+düzey\b|高齢者の健康診断",
    re.I,
)
_VET_SENIOR_INDICES: Set[int] = {3753, 3764, 3821, 10389, 10406, 10407, 10413, 10428, 10442, 10451, 10454, 10482, 10524, 10529, 10532, 10550}
BAD_TREAD_TIRE_RX = re.compile(r"ดอกยาง|ถูกระงับ|胎面|\bslidbaner\b|\bslitebaner\b|treptele\s+de\s+rulare", re.I)
BAD_PLANT_BOTANICAL_RX = re.compile(
    r"plantenkamer\w*|plantelokal\w*|צמחי(?:\s|$)|\bצמח\b|tanaman|ปลูกพืช|ห้องปลูก|\broślin\w*\b|\bplante\b|\brostlin\b|\brastlín\b|trồng\s+cây",
    re.I,
)
BAD_COACH_LINE_HOUSE_RX = re.compile(
    r"autokar\w*|buslini\w*|busslinj\w*|πούλμαν|\bautocar(?:ro)?\b|ônibus|otobüs\w*|autobus\w*|λεωφορεί\w*|rumah\s+pelatih|pelatih|客車|客车|liniei\s+de\s+antrenare",
    re.I,
)
_COACH_NON_BUS_INDICES: Set[int] = {4809, 10038}
BAD_KETTLE_TARE_RX = re.compile(
    r"czajniki|чайники|чайников|voorraadketels|stoc\b|bouilloires|teteras|bollitor[ei]|vízforraló\w*|kanvice|vattenkokar\w*|su\s+ısıtıcı\w*|주전자|กาต้มน้ำ|ấm\s+đun|βραστήρες|קומקומ\w*|केटल\w*|केतली|水壶|水壺|ケトル|vedenkeittimet|vannkokeren|chaleiras|fierburile|ketel\s+stok"
    r"|\btar[ao]\b|\btár[au]\b|\btarra\b|\bdara\b|\bdarayı\b|тару|тары|тарной|тарної|الفارغة|皮重|去皮|ข้าวกล่อง|용기|ἀπόβαρο|απόβαρο|від\s+тари|\bbì\b|bao\s*bì",
    re.I,
)
_KETTLE_TARE_INDICES: Set[int] = {2593, 8170, 8171, 8172, 8173, 8183, 8184, 8197, 8245, 8274}
BAD_BAY_RUM_LIT_RX = re.compile(
    r"روم\s+الخليج|خليج|מפרץ|bahía|baía|\bbaie\b|rumianek|zatoki|\bgolf\b|\bteluk\b|\bvịnh\b|صصابون",
    re.I,
)
_UK_POSTCODE_RX = re.compile(r"\b([A-Z]{1,2}\d[A-Z\d]?\s+\d[A-Z]{2})\b")
_CREDENTIAL_CASE_TOKENS: Tuple[str, ...] = ("BDS", "MOrth", "DDS", "RDH", "MRICS")
_NON_LATIN_EN_3WORD_RX = re.compile(r"(?<![A-Za-z])([a-z]{3,}(?:[\s\-/]+[a-z]{3,}){2,})(?![A-Za-z])")
_VET_THEATRE_INDICES: Set[int] = {3892, 3894, 3919, 10389, 10630, 10636, 10638}
_DR_TITLE_STRIP_RX = re.compile(
    r"\b(?:O|La|Il|Dr|Dra|Sra|Sr|Prof|Doktor|Dott(?:\.ssa)?|Sig\.ra|Tohtori|Tri|Dre|Frau|Ms|Mr|Mrs|paní|Pani|mevrouw|fru|Frøken|Bayan|Ibu)\b\.?"
)

BAD_APR_MONTH_RX = re.compile(
    r"(?:"
    r"\b(?:april|nisan|huhtikuu\w*|abr|abril|avril|aprile|kwiecie[ńn]|kwietnia|duben|dubna|április|apr[íi]l|απρ)\b"
    r"|أبريل|אפריל|अप्रैल|เมษายน|апрел|квіт"
    r")",
    re.I,
)
BAD_GDP_LIT_RX = re.compile(
    r"(?:"
    r"\b(?:PKB|EU-BIP|BIP|PIB|HDP|BNP|BKT|PDB|PIL|BBP|RGPD|BPF)\b"
    r"|ВВП|ΑΕΠ|GSY[İI]?H|תמ\"ג|الناتج\s+المحلي|ممارسات\s+التصنيع|GDP出荷額|국내총생산|国内生产总值|國內生產總值|जीडीपी|药物生产质量管理规范"
    r")",
    re.I,
)
_LEGIT_LATIN_ACRONYMS = {
    "CECR", "MCER", "QCER", "QECR", "DMV", "EKG", "KEUR", "TEUR", "ISD", "HMS",
    "IKT", "TIC", "TIK", "UCI", "USI", "UTI", "GLP", "GPL", "OCDE", "OCSE",
    "IRPF", "ISP", "IRC", "IRS", "SUA", "STIM", "WIG", "TME", "TMK", "COV", "VOS",
    "KLUB", "CLUBE", "KRYO", "DISK", "TAEG", "TAE", "TAP", "THM", "RRSO", "RPSN", "RPMN", "DAE", "JKP",
    "EUR", "USD", "GBP", "PLN", "CHF", "SEK", "NOK", "DKK", "CZK", "HUF", "RON", "TRY",
    "VAT", "IVA", "TVA", "BTW", "DPH", "MOMS", "ALV", "KDV", "PPN", "PDV", "MWST", "GST", "IGV", "TVH", "TPS", "MVA",
    "CAPA", "ISO", "EU", "UK", "USA", "B2B", "SAAS", "HVAC", "AVAC", "CVCA", "PPF", "EV", "PV", "HV", "RDC", "VBS", "CDS", "BCO", "WCAG", "API", "CSS", "HTML", "JSON", "ZIP", "PDF",
    "IDE", "FAP", "PSE", "CEI", "MSR", "MSSF", "UFRS", "RGPD", "SSE", "CNTT", "UGS",
    "ENTIU", "MRICS", "ETSF", "LFP", "ASHP", "BESS", "CDM", "RIBA", "LEED", "BREEAM",
    "DEL", "FPS", "ATM", "CAO", "USV", "PARTE", "DES",
    "ALLE", "ALLA", "MENY", "MENIU", "STUDIE", "ESP", "KAT",
}
_LATIN_ACR_RX = re.compile(r"(?<![A-Za-z\u00c0-\u024f])([A-Z]{3,6})(?![A-Za-z\u00c0-\u024f])")
_PROT_ACR_HINT_RX = re.compile(r"\b(?:APR|GDP|ETSF|MRICS|CDS|LFP|ASHP|BESS|RIBA|LEED|PPA|SLA|UFH)\b")
_PROT_ACR_MUT_HINT_RX = re.compile(r"\b(?:ABR|ETF|MRIC|HDP|BIP|PIB|PDB|BBP|BNP|BKT|PIL|LPP|APP|HNF)\b")
_DOUBLED_WORD_RX = re.compile(
    r"(?:^|[\s(\[«\"'])([^\W\d_]{2,})\s+\1(?=$|[\s.,;:!?)\]»\"'—–\-/:·(])",
    re.I | re.UNICODE,
)
_DOUBLED_WORD_EXEMPT_LANGS: Set[str] = {"tr", "vi"}
_DOUBLED_WORD_EXEMPT_WORDS: Dict[str, Set[str]] = {
    "de": {"die", "sie", "der", "das", "in", "an", "zu"},
    "fr": {"nous", "vous"},
    "fr-ca": {"nous", "vous"},
    "nl": {"in", "voor", "aan", "door", "op", "uit", "van", "te"},
    "cs": {"se", "si", "ze", "ke", "ku"},
    "sk": {"se", "si", "ze", "ke", "ku"},
    "pl": {"się"},
    "ar": {"إل", "تي"},
}


def _norm_digits(text: str) -> List[str]:
    cleaned = re.sub(r"(?<=\d)[.,\s\u00a0\u202f](?=\d)", "", text)
    return re.findall(r"\d+", cleaned)


def reconstruct_template_spans(src: List[str]) -> Dict[str, Tuple[int, int]]:
    """Map each of the 60 V4 templates to its contiguous [start, end) slice in source[60..3924]."""
    from extract_template_strings import VisibleTextExtractor, is_translatable, norm as ext_norm

    v4_dir = ROOT / "templates" / "v4"
    seen = set(src[:60])
    spans: Dict[str, Tuple[int, int]] = {}
    cursor = 60
    for tdir in sorted(p for p in v4_dir.glob("ENTIU-*") if p.is_dir()):
        idx_file = tdir / "index.html"
        added: List[int] = []
        if idx_file.is_file():
            ext = VisibleTextExtractor()
            ext.feed(idx_file.read_text(encoding="utf-8", errors="ignore"))
            for raw in ext.texts:
                ns = ext_norm(raw)
                if is_translatable(ns) and ns not in seen:
                    seen.add(ns)
                    added.append(cursor)
                    cursor += 1
        spans[tdir.name] = (added[0], added[-1] + 1) if added else (cursor, cursor)
    return spans


_CHK_ID_LINE_RX = re.compile(r"ID:\s*ENTIU-[A-Z0-9-]+")
_CHK_STD_SPECS = (
    (re.compile(r"\bRIBA\s+(\d+(?:–\d+)?)"), "RIBA"),
    (re.compile(r"\bISO\s+(\d+)"), "ISO"),
    (re.compile(r"\bCDM\s+(\d+)"), "CDM"),
    (re.compile(r"\bIEEE\s+(\d+)"), "IEEE"),
)
_CHK_TEL_KW_RX = re.compile(r"(?:Tel:|Phone:|DISPATCH:)", re.I)
_CHK_TEL_PH_RX = re.compile(r"\+\d[\d\s\-]{5,}")
_CHK_ADDR_RX = re.compile(r"^(\d+)\s+[A-Z]")
_CHK_TEL_HEAD_RX = re.compile(r"^(?:Tel|Tél)\s*[:.]", re.I)
_CHK_CCY_NUM_RX = re.compile(r"[£$€]\s*([\d,]+(?:\.\d+)?)")
_CHK_CCY_SCALE_RX = re.compile(r"[£$€]\s*[\d,.]+\s*[km]\b", re.I)
_CHK_BAY_WORD_RX = re.compile(r"\bbays?\b", re.I)
_CHK_BAY_RUM_RX = re.compile(r"\bbay\s+rum\b", re.I)
_CHK_LOW_WORD_RX = re.compile(r"\b[a-z]{3,}\b")
_CHK_NON_LATIN_ANY_RX = re.compile(r"[\u0370-\u06ff\u0900-\u097f\u0e00-\u0e7f\u1100-\u11ff\u3040-\u318f\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")
_CHK_DIGIT_ANY_RX = re.compile(r"\d")
_MUTATED_ASCII_EQUIV = {
    frozenset({"harbor", "harbour"}), frozenset({"harborside", "harbourside"}),
    frozenset({"center", "centre"}), frozenset({"vapor", "vapour"}),
    frozenset({"chili", "chilli"}), frozenset({"fiberglass", "fibreglass"}),
    frozenset({"program", "programme"}), frozenset({"programs", "programmes"}),
    frozenset({"catalog", "catalogue"}), frozenset({"color", "colour"}),
    frozenset({"labor", "labour"}), frozenset({"gray", "grey"}),
    frozenset({"email", "mail"}), frozenset({"email", "emailed"}),
    frozenset({"mult", "multi"}),
}
_VALID_ASCII_TECH_TOKENS = {
    "http", "https", "html", "json", "gltf", "webp", "woff", "rgba",
    "email", "online", "xero", "quickbooks",
}


def _levenshtein_bounded(a: str, b: str, max_dist: int = 2) -> int:
    if abs(len(a) - len(b)) > max_dist:
        return max_dist + 1
    dp = list(range(len(b) + 1))
    for ca in a:
        ndp = [dp[0] + 1]
        for j, cb in enumerate(b):
            ndp.append(min(dp[j + 1] + 1, ndp[-1] + 1, dp[j] + (ca != cb)))
        dp = ndp
    return dp[-1]


def find_mutated_ascii_tokens(s: str, t: str, canon: str) -> List[str]:
    """Flag unexpected Latin words (>=4 chars incl. Latin-1 diacritics) or mutated [A-Z]{2,6} acronyms across non-Latin & Latin packs."""
    sc = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", s)))
    tc = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", t)))
    hits: List[str] = []
    if canon not in NON_LATIN_LANGS:
        if sc.strip() == sc.strip().upper() and len(re.findall(r"\b[A-Za-z]{2,}\b", sc)) >= 2 and not _PROT_ACR_HINT_RX.search(sc):
            return []
        if tc.strip() == tc.strip().upper() and len(re.findall(r"\b[A-Za-z]{2,}\b", tc)) >= 2 and not _PROT_ACR_MUT_HINT_RX.search(tc):
            return []
        s3 = _LATIN_ACR_RX.findall(sc)
        t3 = _LATIN_ACR_RX.findall(tc)
        if s3 and t3:
            s3_set = set(s3)
            for tw in t3:
                if tw in s3_set or tw in _LEGIT_LATIN_ACRONYMS:
                    continue
                if any(_levenshtein_bounded(tw, sw, 1) == 1 for sw in s3):
                    hits.append(tw)
        return hits
    sws = re.findall(r"[A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u00ff]{4,}", sc)
    tws = re.findall(r"[A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u00ff]{4,}", tc)
    if sws and tws:
        slow = {w.lower() for w in sws}
        for tw in tws:
            tl = tw.lower()
            if tl in slow or tl in _VALID_ASCII_TECH_TOKENS:
                continue
            if any(tl + sf == sw.lower() or sw.lower() + sf == tl for sw in sws for sf in ("s", "es")):
                continue
            if any(frozenset({tl, sw.lower()}) in _MUTATED_ASCII_EQUIV for sw in sws):
                continue
            for sw in sws:
                d = _levenshtein_bounded(tl, sw.lower(), 2)
                if 1 <= d <= 2:
                    hits.append(tw)
                    break
    s3 = re.findall(r"(?<![A-Za-z])[A-Z]{2,6}(?![A-Za-z])", sc)
    t3 = re.findall(r"(?<![A-Za-z])[A-Z]{2,6}(?![A-Za-z])", tc)
    if s3 and t3:
        s3_set = set(s3)
        for tw in t3:
            if tw in s3_set:
                continue
            if any(_levenshtein_bounded(tw, sw, 1) == 1 for sw in s3):
                hits.append(tw)
    return hits


def check_entry_anomalies(i: int, s: str, t: str, canon: str) -> Set[str]:
    """Return set of anomaly codes for index i in pack canon."""
    flags: Set[str] = set()
    if not isinstance(t, str) or not t.strip():
        flags.add("empty")
        return flags
    if "\u200b" in t:
        flags.add("garb")
    if GARBAGE_RX.search(t):
        if any(tok in t for tok in ("[[§]]", "§§§", "XQZ", "ZQX", "[UNK]")):
            flags.add("bad_tok")
        else:
            flags.add("garb")
    if "->" in t or "<-" in t:
        if ARROW_REASON_RX.search(t) or ("->" in t and "->" not in s) or ("<-" in t and "<-" not in s):
            flags.add("garb")

    if canon == "en-us":
        if US_UK_LEAK_RX.search(t):
            flags.add("us_uk_leak")
        return flags
    if canon == "en-gb":
        return flags

    # Per-index invariant match: ENTIU-*, emails, URLs, <, >, %, trailing *
    if ("ENTIU-" in s or "ENTIU-" in t) and sorted(ID_RX.findall(s)) != sorted(ID_RX.findall(t)):
        flags.add("inv")
    elif ("@" in s or "@" in t) and sorted(EMAIL_RX.findall(s)) != sorted(EMAIL_RX.findall(t)):
        flags.add("inv")
    elif ("http" in s or "http" in t) and sorted(URL_RX.findall(s)) != sorted(URL_RX.findall(t)):
        flags.add("inv")
    elif s.count("<") != t.count("<") or s.count(">") != t.count(">") or s.rstrip().endswith("*") != t.rstrip().endswith("*"):
        flags.add("inv")
    elif s in _EXACT_VERBATIM_INVARIANTS and t != s:
        flags.add("inv")
    elif s == "GBP" and t == "EUR":
        flags.add("inv")
    pct_s = "%" in s
    pct_t = ("%" in t) or (canon == "ar" and "٪" in t) or (canon in CJK_LANGS and "％" in t)
    if pct_s != pct_t:
        flags.add("inv")

    # Technical standards, ID: ENTIU-*, Phone/DISPATCH, Email, Currency, Short Units & Street Addresses
    if "ID:" in s and _CHK_ID_LINE_RX.fullmatch(s.strip()):
        if len(t) > 35 or _norm_digits(t) != _norm_digits(s):
            flags.add("inv")
    if "RIBA" in s or "ISO" in s or "CDM" in s or "IEEE" in s:
        for std_rx, std_lbl in _CHK_STD_SPECS:
            for m_std in std_rx.finditer(s):
                if std_lbl not in t or any(d not in t for d in _CHK_DIGIT_ANY_RX.findall(m_std.group(1))):
                    flags.add("inv")
    if ":" in s and _CHK_TEL_KW_RX.search(s):
        m_ph = _CHK_TEL_PH_RX.search(s)
        if m_ph:
            ph_digits = re.sub(r"\D", "", m_ph.group(0))
            if ph_digits not in re.sub(r"\D", "", t):
                flags.add("inv")
    if s.startswith("Email:"):
        if len(t) > 1.8 * len(s) + 15 or _norm_digits(EMAIL_RX.sub("", s)) != _norm_digits(EMAIL_RX.sub("", t)):
            flags.add("shift")
    if s and s[0].isdigit():
        if "," in s or "·" in s:
            m_addr = _CHK_ADDR_RX.match(s.strip())
            if m_addr:
                if m_addr.group(1) not in _norm_digits(t) or len(t) > 2.2 * len(s) + 15:
                    flags.add("shift")
        m_unit = SHORT_UNIT_RX.match(s.strip())
        if m_unit:
            num_rx = re.escape(m_unit.group(1)).replace(r"\.", r"[.,]")
            if not re.search(r"(?<!\d)" + num_rx + r"(?!\d)", t):
                flags.add("shift")
    for m_dec in _CHK_DEC_NUM_RX.finditer(s):
        if _CHK_DEC_SCALE_AFTER_RX.match(s[m_dec.end():]):
            continue
        drx = re.escape(m_dec.group(1)).replace(r"\.", r"[.,\u066b]")
        if not re.search(r"(?<!\d)" + drx + r"(?!\d)", t):
            flags.add("shift")
    m_sq = _CHK_SQFT_RX.search(s)
    if m_sq:
        sqft_val = int(m_sq.group(1).replace(",", ""))
        exp_m2 = sqft_val * 0.092903
        t_clean_m2 = _CHK_M2_RATE_STRIP_RX.sub("", t)
        for mm in _CHK_M2_RX.finditer(t_clean_m2):
            raw_m2 = re.sub(r"[^\d]", "", mm.group(1))
            if raw_m2:
                val_m2 = int(raw_m2)
                if val_m2 > exp_m2 * 1.5 or val_m2 < exp_m2 * 0.5:
                    flags.add("shift")
                    break
    if "@" not in s and not _CHK_TEL_KW_RX.search(s):
        if "@" in t or _CHK_TEL_HEAD_RX.match(t.strip()):
            flags.add("shift")
    if ("£" in s or "$" in s or "€" in s) and not _CHK_CCY_SCALE_RX.search(s):
        m_ccy = _CHK_CCY_NUM_RX.search(s)
        if m_ccy:
            if not _CHK_DIGIT_ANY_RX.search(t):
                flags.add("shift")
            else:
                ccy_num = re.sub(r"[.,]", "", m_ccy.group(1))
                if ccy_num not in _norm_digits(t):
                    flags.add("shift")

    if canon in RTL_LANGS and s.rstrip().endswith("→") and not t.rstrip().endswith("←"):
        flags.add("rtl_ar")

    # Full Unicode script-family purity (exempting \u03bc 'μ' and \u0394 'Δ')
    if _CHK_NON_LATIN_ANY_RX.search(t):
        t_no_ud = t.replace("\u03bc", "").replace("\u0394", "")
        if canon != "ar" and ARABIC_RX.search(t):
            flags.add("script")
        if canon != "he" and HEBREW_RX.search(t):
            flags.add("script")
        if canon not in {"ru", "uk"} and CYRILLIC_RX.search(t):
            flags.add("script")
        if canon != "th" and THAI_RX.search(t):
            flags.add("script")
        if canon != "hi" and DEVA_RX.search(t):
            flags.add("script")
        if canon != "el" and GREEK_RX.search(t_no_ud):
            flags.add("script")
        if canon not in ALL_CJK_HANGUL_LANGS and (CJK_ONLY_RX.search(t) or KANA_RX.search(t) or HANGUL_RX.search(t)):
            flags.add("script")
        elif canon != "ko" and HANGUL_RX.search(t):
            flags.add("script")
        elif canon != "ja" and KANA_RX.search(t):
            flags.add("script")

    # Zero non-source ellipsis truncation
    if t.rstrip().endswith(("...", "…")) and not s.rstrip().endswith(("...", "…")):
        flags.add("shift")

    # Shifted-row / length-ratio anomalies
    max_ratio = 4.5 if canon in CJK_LANGS else 3.5
    if len(t) > 3.5 * len(s) + 35 or len(s) > max_ratio * len(t) + 35:
        flags.add("shift")
    if len(s) <= 22 and len(s.split()) <= 2 and len(t) > 70:
        flags.add("shift")
    if len(s) > 60 and len(t) <= 12 and len(s.split()) >= 9:
        flags.add("shift")
    if re.search(r"\b(?:Dr|Prof)\.\s+(?:/\s*(?:Ms|Mr|Mrs)\.\s+)?[A-Z]", s):
        if len(t.strip()) <= 9 and canon not in (CJK_LANGS | {"ko"}):
            flags.add("shift")
        elif canon in (CJK_LANGS | {"ko"}) and len(t.strip()) <= 5:
            flags.add("shift")
        elif canon not in NON_LATIN_LANGS:
            if not re.search(r"[A-Za-z\u00c0-\u024f]{2,}", _DR_TITLE_STRIP_RX.sub(" ", t)):
                flags.add("shift")
    if len(s.split()) >= 2 and len(s) >= 14 and canon not in NON_LATIN_LANGS:
        if len(t.strip()) <= 3 or re.fullmatch(r"[A-Z]{2,5}", t.strip()):
            flags.add("shift")

    # MT literalisms ("Est." as Eastern Standard Time, "Bay" ocean-gulf/cove or gas-station, "12 Mo" as Molybdenum)
    if "Est." in s and any(bad in t for bad in ("Avustralya", "Eastern Standard", "doğu standart", "Doğu Standart")):
        flags.add("mt_lit")
    if re.search(r"\b\d+\s+Mo\b", s) and ("钼" in t or "鉬" in t):
        flags.add("mt_lit")
    if re.search(r"\bMEP\b", s) and re.search(
        r"parl|ευρω|diputado|député|ep-lid|milletvekili|депутат|євродепут|poslanc|\bmdep\b|ep-képvisel|parlament|环境保护部|環境保護部|유럽의회|議員|nghị\s*sĩ|ส\.ส",
        t,
        re.I,
    ):
        flags.add("mt_lit")
    if re.search(r"\bASHP\b", s) and re.search(r"\b(?:ash|popel|popió[łl]|ceniza|frêne|kül|tro|ask)\b|τέφρα|ясень|เถ้า", t, re.I):
        flags.add("mt_lit")
    if re.search(r"\bLFP\b", s) and re.search(r"\b(?:LPP|pfp|pf|fp)\b|液化石油氣|液化石油气", t):
        flags.add("mt_lit")
    if re.search(r"\bBESS\b", s) and re.search(r"\b(?:TERBAIK|popř|bes|besser|daha iyi)\b|贝斯|貝斯|ベス|เบส", t):
        flags.add("mt_lit")
    if re.search(r"\bCDM\b", s) and re.search(r"\b(?:MDP|MDL)\b|آلية التنمية النظيفة|清洁发展机制|清潔發展機制", t):
        flags.add("mt_lit")
    if "AP/AR" in s and ("应收账款/应收账款" in t or "應收帳款/應收帳款" in t):
        flags.add("mt_lit")
    if re.search(r"\bAPR\b", s) and BAD_APR_MONTH_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bGDP\b", s):
        if not re.search(r"(?<![A-Za-z])GDP(?![A-Za-z])", t):
            flags.add("inv")
        if BAD_GDP_LIT_RX.search(t):
            flags.add("mt_lit")
    if re.search(r"\bPPA\b", s):
        if (canon == "el" and "ΟΛΠ" in t) or (canon in ("es", "es-mx") and re.search(r"\bAPP\b", t)):
            flags.add("mt_lit")
        if canon == "it" and "PPA" not in t:
            flags.add("inv")
    if re.search(r"\bLEED\b", s):
        if re.search(r"\b(?:Olovo|Timah)\b|Свинцева|Лид\s+Платин", t, re.I) or (re.search(r"\bLeed\b", t) and "LEED" not in t):
            flags.add("mt_lit")
    if re.search(r"\bSLA\b", s):
        if (canon == "th" and "สลา" in t) or re.search(r"(?<=[A-Za-z\u00c0-\u024f])SLA|SLA(?=[A-Za-z\u00c0-\u024f])|Sla\b|[Bb]okslutsla\b", t):
            flags.add("mt_lit")
    if re.search(r"\bUFH\b", s) and re.search(r"\bHNF\b|超高压|超高壓", t):
        flags.add("mt_lit")
    if re.search(r"\bEMI\b", s) and re.search(r"elektromagnet\w*|электромагнит\w*|electromagn[eé]t\w*|elettromagnet\w*|interferenc", t, re.I):
        flags.add("mt_lit")
    if re.search(r"\bNICEIC\b", s) and (not re.search(r"\bNICEIC\b", t) or re.search(r"\b(?:PĚKNÝ|PEKNÝ)\b", t, re.I)):
        flags.add("mt_lit")
    if re.search(r"\bload\s+bank\b", s, re.I) and canon == "th" and "ธนาคาร" in t:
        flags.add("mt_lit")
    if re.search(r"\bEPS\b", s) and re.search(r"\bodc\b|กำไรต่อหุ้น|earnings\s+per\s+share", t, re.I):
        flags.add("mt_lit")
    if re.search(r"\bSCOP\b", s) and (re.search(r"\b(?:RUANG\s+LINGKUP|SCOPE)\b|объем\s+продаж|объём\s+продаж", t, re.I) or (canon not in NON_LATIN_LANGS and not re.search(r"\bSCOP\b", t))):
        flags.add("mt_lit")
    if re.search(r"\bTOU\b", s) and (re.search(r"Kullanım\s+Koşulları|\bCDU\b|شروط\s+الاستخدام|\bТУ\b", t) or (canon == "el" and "ΤΟΥ" in t)):
        flags.add("mt_lit")
    if re.search(r"\bDNO\b", s):
        if "ДНО" in t:
            flags.add("mt_lit")
        if len(re.findall(r"\bDNO\b", s)) == 1 and len(re.findall(r"(?<![A-Za-z])DNO(?![A-Za-z])", t)) >= 2:
            flags.add("garb")
    if re.search(r"\bPOD\b", s) and re.search(r"תרמיל|\bcsúcs\b|ポッド|포드|\bpod\b", t):
        flags.add("mt_lit")
    if re.search(r"\bFinancing\s+LTV\b", s, re.I) and re.search(r"elinkaariarvo|生命周期价值|生命週期價值|lifetime\s+value", t, re.I):
        flags.add("mt_lit")
    if re.search(r"\bSpace\s+Heat\b", s, re.I) and BAD_SPACE_HEAT_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bCLA\b", s) and re.search(r"\b(?:PKB|CCT)\b", t):
        flags.add("mt_lit")
    if re.search(r"\bTTL\b", s) and canon not in ("ru", "ar", "hi") and "TTL" not in t:
        flags.add("inv")
    if re.search(r"\bFOH\b", s) and re.search(r"\bfa[çc]ade\b", t, re.I):
        flags.add("mt_lit")
    if re.search(r"\bDVS\b", s) and (re.search(r"különböző", t, re.I) or (canon not in NON_LATIN_LANGS and not re.search(r"\bDVS\b", t))):
        flags.add("mt_lit")
    if re.search(r"\bCAN-bus\b", s, re.I) and re.search(r"isochromatism\w*", t, re.I):
        flags.add("garb")
    if re.search(r"\bCAT-B\b", s) and (BAD_CAT_B_RX.search(t) or (canon not in ("pl", "sv") and re.search(r"\bkat-b\b", t, re.I))):
        flags.add("mt_lit")
    if s in ("Submit a commercial", "Commercial") and BAD_COMMERCIAL_AD_RX.search(t):
        flags.add("mt_lit")
    if s == "Wood-Fired Mains" and BAD_WOOD_MAINS_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bFAST\s+ultrasound\b", s) and "FAST" not in t:
        flags.add("mt_lit")
    if re.search(r"\btheatres?\b", s, re.I) and (i in _VET_THEATRE_INDICES or re.search(r"surgical|soft-tissue|veterinary|critical\s+care|icu|animal\s+hospital", s, re.I)):
        if BAD_VET_THEATRE_RX.search(t):
            flags.add("mt_lit")
    if re.search(r"\bash(?:-frame)?\b", s, re.I) and "ASHP" not in s:
        if BAD_TIMBER_ASH_RX.search(t) or BAD_TIMBER_ASH_CASE_RX.search(t) or (canon == "vi" and re.search(r"\bAsh\b", s) and "tần bì" not in t.lower() and "gỗ" not in t.lower()):
            flags.add("mt_lit")
    if re.search(r"\brunways?\b", s, re.I) and BAD_RUNWAY_RX.search(t):
        flags.add("mt_lit")
    if s == "Request a Soho" and re.search(r"ソーホーをリクエスト|소호를 요청|एक सोहो का अनुरोध|ขอโซโห|Yêu cầu một chỗ ngồi|Забронювати крісло в Сохо", t, re.I):
        flags.add("mt_lit")
    if s == "Signature" and re.search(r"^חֲתִימָה$|^हस्ताक्षर$|^Nghi lễ$", t.strip()):
        flags.add("mt_lit")
    if ("CO₂e" in s or "CO2e" in s) and BAD_CO2_COFFEE_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bAP\b", s) and BAD_AP_ACCESS_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bAC\b", s) and BAD_AC_LITERAL_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bAIA\b", s) and ("ΔΑΑ" in t or (canon not in NON_LATIN_LANGS and not re.search(r"(?<![A-Za-z])AIA(?![A-Za-z])", t))):
        flags.add("mt_lit")
    if re.search(r"\bCT-(?:monitored|clamp)\b", s) and BAD_CT_MED_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bPlots?\b", s, re.I):
        if i in _CAD_RIG_PLOT_INDICES and BAD_CAD_PLOT_RIG_RX.search(t):
            flags.add("mt_lit")
        elif i not in _CAD_RIG_PLOT_INDICES and BAD_LAND_PLOT_STORY_RX.search(t):
            flags.add("mt_lit")
    for _pm in _UK_POSTCODE_RX.finditer(s):
        if _pm.group(1) not in t:
            flags.add("inv")
    if re.search(r"\bDr\.\s+[A-Z]", s) and "Dottor." in t:
        flags.add("garb")
    for _ctok in _CREDENTIAL_CASE_TOKENS:
        if re.search(rf"(?<![A-Za-z]){_ctok}(?![A-Za-z])", s) and re.search(rf"(?<![A-Za-z]){_ctok.lower()}(?![A-Za-z])", t) and not re.search(rf"(?<![A-Za-z]){_ctok}(?![A-Za-z])", t):
            flags.add("garb")
    if "MOrth" in s and re.search(r"\bmorth\b", t, re.I) and "MOrth" not in t:
        flags.add("garb")
    if "Rodinal" in s and "Rodinal" not in t:
        flags.add("inv")
    if "Floor Coaches" in s and (BAD_FLOOR_COACH_BUS_RX.search(t) or (canon not in ("en-gb", "en-us") and "Floor Coaches" in t)):
        flags.add("mt_lit")
    if i in _VET_SENIOR_INDICES and BAD_VET_SENIOR_HUMAN_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\btreads\b", s, re.I) and BAD_TREAD_TIRE_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bplants?\b", s, re.I) and not re.search(r"plant-based|plant\s+actives|plant\s+oil|botanical\s+plant|plant-forward", s, re.I) and BAD_PLANT_BOTANICAL_RX.search(t):
        flags.add("mt_lit")
    if i in _COACH_NON_BUS_INDICES and BAD_COACH_LINE_HOUSE_RX.search(t):
        flags.add("mt_lit")
    if i in _KETTLE_TARE_INDICES and BAD_KETTLE_TARE_RX.search(t):
        flags.add("mt_lit")
    if re.search(r"\bbay\s+rum\b", s, re.I) and BAD_BAY_RUM_LIT_RX.search(t):
        flags.add("mt_lit")
    if s == "7.3 kWp + 7.4 kW EV · Bath" and re.search(r"\b(?:Vana|Bad|Μπάνιο|Baño|Kylpy|Bain|Fürdő|Mandi|Bagno|Wanna|Banho|Baie|Ванна|Kúpeľ|Badkar|Banyo|Bồn tắm)\b|حمام|אמבטיה|स्नान|バス|욕조|บาท", t, re.I):
        flags.add("mt_lit")
    if s == "Chair Request" and re.search(r"προεδρίας|Ketua|presidenza|presidente|Ordförande|主席", t, re.I):
        flags.add("mt_lit")
    if s == "Upper Hypertrophy & Press" and re.search(r"tisk|prasa|presa|sajtó|прес|صحف|עיתונות", t, re.I):
        flags.add("mt_lit")
    if canon not in ("en-gb", "en-us"):
        if re.search(r"\bchairs?\b", s, re.I) and not re.search(r"admissions|oral|germanic|curatorial|media\s+chair|board\s+chairs|co-chair|chairside", s, re.I):
            if BAD_BARBER_CHAIR_RX.search(t):
                flags.add("mt_lit")
        if i in BARBER_FADE_INDICES and BAD_SKIN_FADE_RX.search(t):
            flags.add("mt_lit")
        if i in STANDING_PASS_INDICES and BAD_STANDING_PASS_RX.search(t):
            flags.add("mt_lit")
        if i in NON_VET_SENIOR_INDICES and BAD_AGENCY_SENIOR_ELDERLY_RX.search(t):
            flags.add("mt_lit")
        if i in CONS_GLASSHOUSE_INDICES and BAD_CONSERVATORY_MUSIC_RX.search(t):
            flags.add("mt_lit")
        if i in GASTRO_FLIGHT_SHRUB_INDICES:
            if BAD_ZERO_PROOF_SHRUB_FLIGHT_RX.search(t) or ("flight" in s.lower() and BAD_GASTRO_FLIGHT_RX.search(t)):
                flags.add("mt_lit")
        if i in SOLAR_PITCH_INDICES and BAD_SOLAR_PITCH_RX.search(t):
            flags.add("mt_lit")
        t_clean_s = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", t)))
        if re.search(r"(?<![A-Za-z])sample(?![A-Za-z])", t_clean_s, re.I):
            flags.add("prose")

    # Preprocessed English leak check (exact match to pre_process_for_mt(s) OR known prep phrases OR >=2-word prep bigram overlap)
    prep_s = _prep_string_cached(s)
    if prep_s.lower() != s.lower() and not is_strict_invariant(s, canon):
        if t.strip().lower() == prep_s.strip().lower():
            flags.add("mt_lit")
            flags.add("same_non_inv")
        else:
            s_clean_p = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", s)))
            prep_clean = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", prep_s)))
            t_clean_p = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", t)))
            s_words_p = [w.lower() for w in re.findall(r"\b[A-Za-z]{4,}\b", s_clean_p)]
            prep_words = [w.lower() for w in re.findall(r"\b[A-Za-z]{4,}\b", prep_clean)]
            t_low_seq = [w.lower() for w in re.findall(r"\b[A-Za-z]{4,}\b", t_clean_p)]
            if len(prep_words) >= 2 and len(t_low_seq) >= 2:
                s_bigrams = {(s_words_p[j], s_words_p[j + 1]) for j in range(len(s_words_p) - 1)}
                prep_bigrams = {(prep_words[j], prep_words[j + 1]) for j in range(len(prep_words) - 1)} - s_bigrams - {("old", "track"), ("track", "precinct")}
                t_bigrams = {(t_low_seq[j], t_low_seq[j + 1]) for j in range(len(t_low_seq) - 1)}
                if prep_bigrams & t_bigrams:
                    flags.add("mt_lit")
    if BAD_PREPROCESS_LEAK_RX.search(t):
        flags.add("mt_lit")

    if "bay" in s.lower() and _CHK_BAY_WORD_RX.search(s) and not _CHK_BAY_RUM_RX.search(s):
        if t.strip().lower() in ("book service slot", "reserve service slot"):
            flags.add("mt_lit")
        if canon == "de":
            if BAD_DE_BAY_RX.search(t):
                flags.add("mt_lit")
        elif BAD_BAY_ALL_RX.search(t):
            flags.add("mt_lit")
        if BAD_BAY_GAS_RX.search(t):
            flags.add("mt_lit")
        if BAD_STALL_RX.search(t):
            flags.add("mt_lit")

    # Physical-book noun mistranslation on imperative-verb "Book" strings & Open-Book Thai exemption
    if re.search(r"\bbooks?\b", s, re.I) and not _BOOK_NOUN_EXEMPT_RX.search(s):
        if BAD_BOOK_NOUN_RX.search(t):
            flags.add("mt_lit")
        if canon == "nl" and re.search(r"\bboek\s+(?:workshop|slot|stall|verblijf|collectie|arts|ocean|diagnostische|.*sleuf)\b", t, re.I):
            flags.add("mt_lit")
    if canon == "th" and "Open-Book" in s and "เปิดจอง" in t:
        flags.add("mt_lit")

    # Brand & ENTIU preservation (QuickBooks, Xero, Rillet, QBO, NetSuite, Stripe, ENTIU)
    for _brand in ("QuickBooks", "Xero", "Rillet", "QBO", "NetSuite"):
        if _brand in s and _brand not in t:
            flags.add("inv")
    if re.search(r"\bStripe\b", s) and "Stripe" not in t:
        flags.add("inv")
    if re.search(r"\bENTIU\b", s) and not re.search(r"(?<![A-Za-z])ENTIU(?![A-Za-z])", t):
        flags.add("inv")
    if re.search(r"\bMRICS\b", s) and not re.search(r"(?<![A-Za-z])MRICS(?![A-Za-z])", t):
        flags.add("inv")
    if re.search(r"\bETSF\b", s) and not re.search(r"(?<![A-Za-z])ETSF(?![A-Za-z])", t):
        flags.add("inv")

    # Slot-machine / untranslated Slot / physical-hole leaks, /nt metric-ton & garbled loanwords
    if BAD_SLOT_LEAK_RX.search(t):
        flags.add("mt_lit")
    if s == "Slots" and re.fullmatch(r"(?:Slots?|slots?|فتحات|חריצים|Aukot|Yuvalar|Sloty|Sloturi)", t.strip()):
        flags.add("mt_lit")
    if "hybrid slots" in s.lower() and re.search(
        r"\b(?:hybrid[-\s]+slots?|hybride\s+slots?|slots?\s+h[íi]bridos|slots?\s+studio\s*&\s*hybrid|slots?\s+studio\s+e\s+ibridi|studio\s*&\s*hybrid\s+slots?)\b",
        t,
        re.I,
    ):
        flags.add("mt_lit")
    if "Priority Slots" in s and re.search(r"\b(?:Priority[-\s]+Slots?|Öncelikli\s+Slotlar\w*)\b", t, re.I):
        flags.add("mt_lit")
    if (
        re.search(r"\bslots?\b", s, re.I)
        and i not in _PHYSICAL_SLOT_INDICES
        and not re.search(r"linear\s+slot|archival\s+slot", s, re.I)
    ):
        if canon == "ar" and re.search(r"فتحة|فتحات", t):
            flags.add("mt_lit")
        elif canon == "tr" and re.search(r"\bYuva(?!(?:rl|ş))\w*\b", t, re.I):
            flags.add("mt_lit")
        elif canon == "he" and re.search(r"חריץ|חריצי\w*", t):
            flags.add("mt_lit")
        elif canon == "nl" and re.search(r"\bsleuf\b|\bsleuven\b", t, re.I):
            flags.add("mt_lit")
        elif canon == "de" and re.search(r"Steckplätze", t, re.I):
            flags.add("mt_lit")
        elif canon == "hu" and re.search(
            r"hűtőhordó-nyílás|hűtőnyílások|készenléti\s+nyílásait|Lab\s+Slotot|foglalatok",
            t,
            re.I,
        ):
            flags.add("mt_lit")
        elif canon in {"zh-cn", "zh-tw"} and "插槽" in t:
            flags.add("mt_lit")
    if re.search(r"/nt\b", s) and re.search(r"τόνο|tonna|tonni|tontti|طن", t, re.I):
        flags.add("mt_lit")
    if "Replace with your" in s and "Replace with your" in t:
        flags.add("prose")
    if re.search(
        r"\bBook\s+(?:Chair|Stay|Visit|Trial\s+Pass|Chassis\s+Assessment|Smile\s+Assessment)\b", s
    ) and re.search(
        r"\bBook\s+(?:Chair|Stay|Visit|Trial\s+Pass|Chassis\s+Assessment|Smile\s+Assessment)\b", t
    ):
        flags.add("prose")
    if canon in NON_LATIN_LANGS and (
        (re.search(r"or\s+Private\s+Session", s, re.I) and re.search(r"or\s+Private\s+Session", t, re.I))
        or ("Illustrative Cross-Border Reference Demo" in s and "Illustrative Cross-Border Reference Demo" in t)
    ):
        flags.add("prose")
    m_garb_lw = BAD_GARBLED_LOANWORD_RX.search(t)
    if m_garb_lw and m_garb_lw.group(0).lower() not in s.lower():
        flags.add("garb")
    if find_mutated_ascii_tokens(s, t, canon):
        flags.add("garb")
    if re.search(r"\bGas\s+Safe\b", s) and BAD_GAS_SAFE_RX.search(t):
        flags.add("mt_lit")
    if canon == "vi" and re.search(r"\bCắt\s+cắt\s+kéo\b", t, re.I):
        flags.add("garb")
    if canon == "ko" and re.search(r"\bash(?:-frame)?\b", s, re.I) and "ASHP" not in s and BAD_KO_ASH_RX.search(t):
        flags.add("mt_lit")
    if canon in NON_LATIN_LANGS and "NBS-Aligned Tender Schedules" in s and "Tender Schedules" in t:
        flags.add("prose")
    if canon not in _DOUBLED_WORD_EXEMPT_LANGS:
        ex_w = _DOUBLED_WORD_EXEMPT_WORDS.get(canon, set())
        for m_dw in _DOUBLED_WORD_RX.finditer(t):
            w_dw = m_dw.group(1).lower()
            if w_dw in ex_w:
                continue
            if re.search(r"\b" + re.escape(w_dw) + r"\s+" + re.escape(w_dw) + r"\b", s, re.I):
                continue
            flags.add("garb")

    # Non-Latin mid-word script splices & lowercase English number-word leaks
    t_sp = t.replace("ΔT", "").replace("μm", "").replace("μs", "").replace("pH", "")
    if canon == "ar" and TRUE_SPLICE_RX.search(t):
        flags.add("splice")
    elif canon in {"el", "he", "hi", "ru", "uk"} and (TRUE_SPLICE_RX.search(t) or TRUE_SPLICE_1LET_RX.search(t_sp)):
        flags.add("splice")
    elif canon == "th" and TRUE_SPLICE_TH_RX.search(t):
        flags.add("splice")
    if canon in NON_LATIN_LANGS and not is_strict_invariant(s, canon):
        s_nums = set(_NON_LATIN_EN_NUM_RX.findall(s))
        if s_nums and (s_nums & set(_NON_LATIN_EN_NUM_RX.findall(t))):
            flags.add("prose")

    # Prose leaks (exact or lowercased English prose, or >=6 consecutive lowercase English words preserved, ignoring emails/URLs/IDs)
    if not is_strict_invariant(s, canon):
        if canon in NON_LATIN_LANGS:
            t_clean_nl = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", t)))
            if _NON_LATIN_EN_3WORD_RX.search(t_clean_nl):
                flags.add("prose")
        s_clean = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", s)))
        low_words = _CHK_LOW_WORD_RX.findall(s_clean)
        if t.lower() == s.lower():
            flags.add("same_non_inv")
            if len(low_words) >= 3:
                flags.add("prose")
        elif len(low_words) >= 6:
            t_clean = URL_RX.sub("", EMAIL_RX.sub("", ID_RX.sub("", t)))
            t_words = set(_CHK_LOW_WORD_RX.findall(t_clean))
            overlap = sum(1 for w in low_words if w in t_words)
            if overlap >= 6 and overlap >= int(0.6 * len(low_words)):
                flags.add("prose")

    return flags


def _adj_norm_src(s: str) -> str:
    return re.sub(r"[\W_]+", "", s.replace("&", "and").lower())


def _adj_norm_tgt(s: str) -> str:
    return re.sub(r"[\W_]+", "", s.lower())


def find_adjacent_duplicate_indices(src: List[str], arr: Sequence[str], canon: str) -> Set[int]:
    """Detect normalized adjacent duplicate translations (arr[i] == arr[i+1]) for non-synonym distinct sources."""
    hits: Set[int] = set()
    if canon in ("en-gb", "en-us"):
        return hits
    for i in range(min(len(src), len(arr)) - 1):
        if (src[i], src[i + 1]) in _ADJ_DUP_EXEMPT_PAIRS:
            continue
        na = _adj_norm_tgt(str(arr[i]))
        nb = _adj_norm_tgt(str(arr[i + 1]))
        sa = _adj_norm_src(src[i])
        sb = _adj_norm_src(src[i + 1])
        if len(na) >= 2 and na == nb and sa != sb:
            hits.add(i)
        elif src[i] == "Request a Soho" and src[i + 1] == "chair reservation" and canon == "uk":
            a_l, b_l = str(arr[i]).lower(), str(arr[i + 1]).lower()
            if ("крісл" in a_l and "крісл" in b_l) or ("бронюва" in a_l and "бронюва" in b_l):
                hits.add(i)
        elif src[i] == "Submit a commercial" and src[i + 1] == "engineering RFP":
            comb = f"{arr[i]} {arr[i + 1]}"
            if canon == "tr" and not re.search(r"(?:gönder|ilet|sun)", comb, re.I):
                hits.add(i)
            elif canon == "ko" and "제출" not in comb:
                hits.add(i)
            elif canon == "ja" and "提出" not in comb:
                hits.add(i)
    return hits


def audit_all_packs(src: List[str]) -> int:
    failures: List[str] = []
    print(
        f"{'Lang':8s} {'Len':>6s} {'Empty':>5s} {'BadTk':>5s} {'Inv':>4s} {'RTL':>3s} "
        f"{'Garb':>4s} {'Scrp':>4s} {'Shft':>4s} {'Lit':>3s} {'SameNI':>6s} {'Prose':>5s}"
    )
    for lang in list(ALL_34_CANONICAL) + sorted(ALIAS_EXPORTS.keys()):
        p = TPL_LOC_DIR / f"{lang}.json"
        if not p.is_file():
            failures.append(f"{lang}: missing file")
            continue
        arr = json.loads(p.read_text(encoding="utf-8"))
        if len(arr) != len(src):
            failures.append(f"{lang}: len={len(arr)} != {len(src)}")
        canon = ALIAS_EXPORTS.get(lang, lang)
        counts = {
            "empty": 0, "bad_tok": 0, "inv": 0, "rtl_ar": 0, "garb": 0,
            "script": 0, "splice": 0, "shift": 0, "mt_lit": 0, "us_uk_leak": 0,
            "same_non_inv": 0, "prose": 0,
        }
        adj_dups = find_adjacent_duplicate_indices(src, arr, canon)
        for i, s in enumerate(src):
            t = str(arr[i]) if i < len(arr) else ""
            fl = check_entry_anomalies(i, s, t, canon)
            if i in adj_dups:
                fl.add("shift")
            for k in fl:
                counts[k] = counts.get(k, 0) + 1

        pct_non_inv = (counts["same_non_inv"] / len(src)) * 100.0
        lit_total = counts["mt_lit"] + counts["us_uk_leak"]
        scrp_total = counts["script"] + counts["splice"]
        print(
            f"{lang:8s} {len(arr):6d} {counts['empty']:5d} {counts['bad_tok']:5d} {counts['inv']:4d} "
            f"{counts['rtl_ar']:3d} {counts['garb']:4d} {scrp_total:4d} {counts['shift']:4d} "
            f"{lit_total:3d} {counts['same_non_inv']:6d} {counts['prose']:5d}"
        )
        if (
            len(arr) != len(src)
            or counts["empty"]
            or counts["bad_tok"]
            or counts["inv"]
            or counts["rtl_ar"]
            or counts["garb"]
            or scrp_total
            or counts["shift"]
            or lit_total
            or pct_non_inv >= 2.5
            or counts["prose"] > 0
        ):
            failures.append(f"{lang}: {counts}")

    for alias, canon in ALIAS_EXPORTS.items():
        ap = TPL_LOC_DIR / f"{alias}.json"
        cp = TPL_LOC_DIR / f"{canon}.json"
        if ap.is_file() and cp.is_file() and ap.read_bytes() != cp.read_bytes():
            failures.append(f"Alias parity mismatch: {alias}.json != {canon}.json")

    if failures:
        print("\nAUDIT FAILURES:")
        for f in failures:
            print(" -", f)
        return 1
    print("\n[AUDIT PASS] All 34 canonical + 4 alias packs passed strict 10,688/10,688 alignment, script, garbage & quality checks.")
    return 0


def repair_anomalies(lang: str, src: List[str], tpl_spans: Dict[str, Tuple[int, int]]) -> dict:
    """Detect and cleanly re-translate ALL shifted blocks, script/garbage leaks, literalisms & non-invariant English."""
    p = TPL_LOC_DIR / f"{lang}.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    while len(arr) < len(src):
        arr.append("")
    arr = [str(x).replace("\u200b", "") for x in arr[: len(src)]]

    todo_set: Set[int] = set()
    shifted_templates = 0

    # Apply exact verbatim invariants and curated overrides first so single-index fixes don't trigger full-template re-translation
    protected_indices: Set[int] = set()
    for i, s in enumerate(src):
        if is_strict_invariant(s, lang) or s in _EXACT_VERBATIM_INVARIANTS or (s == "GBP" and arr[i] == "EUR"):
            arr[i] = s
            protected_indices.add(i)
        elif s == "Menu" and lang in MENU_OVERRIDES:
            arr[i] = MENU_OVERRIDES[lang]
            protected_indices.add(i)
        elif s == "MENU" and lang in MENU_OVERRIDES:
            ov = MENU_OVERRIDES[lang]
            arr[i] = ov.upper() if lang not in NON_LATIN_LANGS else ov
            protected_indices.add(i)
        elif s in BAY_PHRASE_OVERRIDES.get(lang, {}):
            arr[i] = BAY_PHRASE_OVERRIDES[lang][s]
            protected_indices.add(i)
        elif s in UI_TERM_OVERRIDES.get(lang, {}):
            arr[i] = UI_TERM_OVERRIDES[lang][s]
            protected_indices.add(i)

    # 1. Detect genuine multi-entry template row-shifts (never nuke clean templates over valid digit localizations like 24/7 -> 24時間365日)
    for tid, (a, b) in tpl_spans.items():
        strong_shift = 0
        for i in range(a, b):
            if i in protected_indices:
                continue
            fl = check_entry_anomalies(i, src[i], arr[i], lang)
            if fl & {"inv", "shift", "empty", "bad_tok"}:
                strong_shift += 1
        if strong_shift >= 2:
            shifted_templates += 1
            for i in range(a, b):
                if i not in protected_indices:
                    todo_set.add(i)

    if lang not in ("en-gb", "en-us"):
        for _idx_s in range(len(arr)):
            _norm_s = normalize_sample_tag(arr[_idx_s], lang)
            if _norm_s != arr[_idx_s]:
                arr[_idx_s] = _norm_s

    # 2. Check all 0..10687 for any individual anomaly or adjacent duplicates (skipping protected_indices)
    adj_dups = find_adjacent_duplicate_indices(src, arr, lang)
    for i in adj_dups:
        if i not in protected_indices:
            todo_set.add(i)
        if (i + 1) not in protected_indices:
            todo_set.add(i + 1)
    for i in _EXPLICIT_SHIFT_REPAIR_INDICES.get(lang, set()):
        if i not in protected_indices:
            todo_set.add(i)
    for i, s in enumerate(src):
        if i in protected_indices:
            continue
        fl = check_entry_anomalies(i, s, arr[i], lang)
        if fl - {"rtl_ar", "same_non_inv"}:
            todo_set.add(i)
    todo_set -= protected_indices

    todo = sorted(todo_set)
    if todo:
        client = FreeTranslatorClient()
        batches = build_batches(todo, src, max_items=45, max_chars=2200)
        for idxs in batches:
            batch_src = [src[i] for i in idxs]
            res_texts = client.translate_batch(batch_src, lang)
            for i, tr in zip(idxs, res_texts):
                old_fl = check_entry_anomalies(i, src[i], arr[i], lang) - {"same_non_inv"}
                new_fl = check_entry_anomalies(i, src[i], tr, lang) - {"same_non_inv"}
                if not new_fl or len(new_fl) <= len(old_fl):
                    arr[i] = tr
            time.sleep(random.uniform(0.08, 0.18))

        # Second pass: for any remaining inv/mt_lit/same_non_inv/script/splice/shift/garb among repaired items, retry with Bing + MyMemory + lowercase
        retry = [
            i for i in todo
            if (check_entry_anomalies(i, src[i], arr[i], lang) & {"inv", "mt_lit", "same_non_inv", "prose", "shift", "garb", "script", "splice"})
        ]
        if retry:
            for off in range(0, len(retry), 20):
                idxs = retry[off : off + 20]
                batch_src = [src[i] for i in idxs]
                prepped = [pre_process_for_mt(t) for t in batch_src]
                mt_inputs = [x[0] for x in prepped]
                bing_res = client.translate_bing(mt_inputs, lang)
                if bing_res:
                    for pos, raw_t in enumerate(bing_res):
                        tr_post = post_process_translation(batch_src[pos], raw_t, lang, prepped[pos][1])
                        if not (check_entry_anomalies(idxs[pos], batch_src[pos], tr_post, lang) & {"inv", "mt_lit", "garb", "script", "splice", "shift"}):
                            arr[idxs[pos]] = tr_post
                # Lowercase retry if still identical to English/preprocessed or still anomalous
                still_bad = [
                    (idxs[pos], batch_src[pos], prepped[pos])
                    for pos in range(len(idxs))
                    if (check_entry_anomalies(idxs[pos], batch_src[pos], arr[idxs[pos]], lang) & {"inv", "mt_lit", "garb", "script", "splice", "shift"})
                    or (arr[idxs[pos]].lower() in (batch_src[pos].lower(), prepped[pos][0].lower()) and not is_strict_invariant(batch_src[pos], lang))
                ]
                if still_bad:
                    low_inputs = [p[2][0].lower() for p in still_bad]
                    low_res = client.translate_bing(low_inputs, lang) or client.translate_clients5(low_inputs, lang)
                    if low_res:
                        for (idx_s, orig_s, (_, tok_s)), low_tr in zip(still_bad, low_res):
                            tr_post = post_process_translation(orig_s, low_tr, lang, tok_s)
                            if tr_post and tr_post.lower() != orig_s.lower() and not (check_entry_anomalies(idx_s, orig_s, tr_post, lang) & {"inv", "mt_lit", "garb", "script", "splice", "shift"}):
                                if orig_s[0].isupper() and tr_post[0].islower():
                                    tr_post = tr_post[0].upper() + tr_post[1:]
                                arr[idx_s] = tr_post
                    # MyMemory single-item fallback for stubborn items
                    for idx_s, orig_s, (prep_s, tok_s) in still_bad:
                        if check_entry_anomalies(idx_s, orig_s, arr[idx_s], lang) & {"inv", "mt_lit", "garb", "script", "splice", "shift"}:
                            mm = client.translate_mymemory_single(prep_s, lang)
                            if mm:
                                tr_post = post_process_translation(orig_s, mm, lang, tok_s)
                                if not (check_entry_anomalies(idx_s, orig_s, tr_post, lang) & {"inv", "mt_lit", "garb", "script", "splice", "shift"}):
                                    arr[idx_s] = tr_post
                time.sleep(random.uniform(0.10, 0.22))

    # Final normalization across all 10,688 entries
    for i, s in enumerate(src):
        if not arr[i] or not arr[i].strip():
            arr[i] = s
        else:
            if arr[i] != s and arr[i].lower() == s.lower() and s != s.lower() and not (s.isupper() and arr[i].islower()):
                arr[i] = s
            arr[i] = post_process_translation(s, arr[i], lang, {})

    payload = json.dumps(arr, ensure_ascii=False, separators=(",", ":"))
    atomic_write_text(p, payload)
    for alias, canon in ALIAS_EXPORTS.items():
        if canon == lang:
            atomic_write_text(TPL_LOC_DIR / f"{alias}.json", payload)

    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    atomic_write_text(CKPT_DIR / f"ckpt_{lang}.json", payload)
    rem_err = sum(
        1 for i, s in enumerate(src)
        if check_entry_anomalies(i, s, arr[i], lang) - {"same_non_inv"}
    )
    return {"lang": lang, "shifted_tpls": shifted_templates, "repaired": len(todo), "remaining_err": rem_err}


def repair_with_bing_and_lowercase(lang: str, src: List[str]) -> dict:
    """Repair remaining non-invariant arr[i] == src[i] entries using Bing ttranslatev3 + lowercase TitleCase retry."""
    p = TPL_LOC_DIR / f"{lang}.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    todo = [
        i for i, s in enumerate(src)
        if arr[i] == s and not is_strict_invariant(s, lang)
    ]
    if not todo:
        return {"lang": lang, "checked": 0, "repaired": 0}

    client = FreeTranslatorClient()
    repaired = 0
    for off in range(0, len(todo), 20):
        idxs = todo[off : off + 20]
        batch_src = [src[i] for i in idxs]
        prepped = [pre_process_for_mt(t) for t in batch_src]
        mt_inputs = [x[0] for x in prepped]
        bing_res = client.translate_bing(mt_inputs, lang)
        if bing_res is None:
            bing_res = client.translate_clients5(mt_inputs, lang) or mt_inputs

        # Second pass: for any multi-word item still identical to English, try lowercase on clients5/Bing
        retry_pos = []
        retry_inputs = []
        for pos, (orig, raw_t) in enumerate(zip(batch_src, bing_res)):
            tr_post = post_process_translation(orig, raw_t, lang, prepped[pos][1])
            if tr_post == orig and len(re.findall(r"[A-Za-z]{3,}", orig)) >= 2:
                retry_pos.append(pos)
                retry_inputs.append(prepped[pos][0].lower())
            else:
                if tr_post != orig:
                    arr[idxs[pos]] = tr_post
                    repaired += 1

        if retry_inputs:
            low_res = client.translate_clients5(retry_inputs, lang) or client.translate_bing(retry_inputs, lang) or retry_inputs
            for pos, low_tr in zip(retry_pos, low_res):
                orig = batch_src[pos]
                tr_post = post_process_translation(orig, low_tr, lang, prepped[pos][1])
                if tr_post and tr_post.lower() != orig.lower():
                    # Capitalize first letter if source started uppercase
                    if orig[0].isupper() and tr_post[0].islower():
                        tr_post = tr_post[0].upper() + tr_post[1:]
                    arr[idxs[pos]] = tr_post
                    repaired += 1
        time.sleep(random.uniform(0.15, 0.30))

    payload = json.dumps(arr, ensure_ascii=False, separators=(",", ":"))
    atomic_write_text(p, payload)
    for alias, canon in ALIAS_EXPORTS.items():
        if canon == lang:
            atomic_write_text(TPL_LOC_DIR / f"{alias}.json", payload)
    return {"lang": lang, "checked": len(todo), "repaired": repaired}


def main() -> int:
    parser = argparse.ArgumentParser(description="Free resumable template translation & QA pipeline.")
    parser.add_argument("--langs", help="Comma-separated subset of canonical non-English languages")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent language workers (default: 4)")
    parser.add_argument("--build-en", action="store_true", help="Only build en-gb.json, en-us.json, aliases & meta.json")
    parser.add_argument("--success-msgs", action="store_true", help="Translate the 6 data-success-msg strings")
    parser.add_argument("--bing-repair", action="store_true", help="Repair remaining same-as-source items via Bing + lowercase retry")
    parser.add_argument("--repair-anomalies", action="store_true", help="Detect and repair all shifted template blocks, script/garbage leaks, literalisms & non-invariant English")
    parser.add_argument("--ckpt-dir", help="Optional checkpoint directory (default: system temp entiu_m3_ckpt)")
    parser.add_argument("--audit", action="store_true", help="Audit all 34 canonical + 4 alias packs")
    args = parser.parse_args()

    if args.ckpt_dir:
        global CKPT_DIR
        CKPT_DIR = Path(args.ckpt_dir)

    src = json.loads(SOURCE_PATH.read_text(encoding="utf-8"))
    if len(src) != 10688:
        print(f"ERROR: source.json length is {len(src)}, expected 10688", file=sys.stderr)
        return 1

    if args.audit:
        return audit_all_packs(src)

    if args.build_en:
        build_english_and_meta(src)
        return 0

    if args.success_msgs:
        translate_success_messages()
        return 0

    target_langs = (
        [x.strip().lower() for x in args.langs.split(",") if x.strip()]
        if args.langs
        else list(CANONICAL_NON_EN)
    )

    if args.repair_anomalies:
        build_english_and_meta(src)
        tpl_spans = reconstruct_template_spans(src)
        print(f"[REPAIR-ANOMALIES] Repairing {len(target_langs)} languages across {len(tpl_spans)} template spans with {args.workers} workers...")
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(repair_anomalies, lang, src, tpl_spans): lang for lang in target_langs}
            for fut in as_completed(futs):
                r = fut.result()
                print(
                    f"[REPAIRED] {r['lang']:6s} shifted_tpls={r['shifted_tpls']:2d} "
                    f"repaired={r['repaired']:4d} remaining_err={r['remaining_err']:2d}"
                )
        build_english_and_meta(src)
        return audit_all_packs(src)

    if args.bing_repair:
        print(f"[BING-REPAIR] Repairing {len(target_langs)} languages with {args.workers} workers...")
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(repair_with_bing_and_lowercase, lang, src): lang for lang in target_langs}
            for fut in as_completed(futs):
                r = fut.result()
                print(f"[REPAIR] {r['lang']:6s} checked={r['checked']:3d} repaired={r['repaired']:3d}")
        build_english_and_meta(src)
        return audit_all_packs(src)
    for l in target_langs:
        if l not in CANONICAL_NON_EN:
            print(f"ERROR: unsupported canonical non-en language {l!r}", file=sys.stderr)
            return 1

    build_english_and_meta(src)
    print(f"[START] Translating {len(target_langs)} languages with {args.workers} workers...")
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = {ex.submit(process_language, lang, src): lang for lang in target_langs}
        for fut in as_completed(futs):
            lang = futs[fut]
            try:
                res = fut.result()
                print(
                    f"[DONE] {res['lang']:6s} total={res['total']} translated={res['translated_now']:4d} "
                    f"same_non_inv={res['same_non_inv']:3d} time={res['seconds']}s"
                )
            except Exception as exc:
                print(f"[FAIL] {lang}: {exc}", file=sys.stderr)
                return 1

    build_english_and_meta(src)
    translate_success_messages()
    return audit_all_packs(src)


if __name__ == "__main__":
    raise SystemExit(main())
