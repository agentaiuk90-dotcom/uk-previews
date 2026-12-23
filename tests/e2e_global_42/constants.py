"""
Authoritative constants, matrices, and domain rules for ENTIU GLOBAL 4.2 E2E tests.

Derived strictly from ORIGINAL_REQUEST.md, PROJECT.md Interface Contracts,
and js/global-matrix.js reference FX parity rates.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# 1. Canonical 34 R5 Locale Prefixes & Aliases
# ---------------------------------------------------------------------------

CANONICAL_34_PREFIXES: Tuple[str, ...] = (
    "pl", "de", "en-gb", "en-us", "fr", "fr-ca", "es", "es-mx",
    "it", "pt", "pt-br", "nl", "cs", "sk", "ro", "hu",
    "sv", "no", "da", "fi", "el", "tr", "uk", "ru",
    "ar", "he", "hi", "zh-cn", "zh-tw", "ja", "ko", "id",
    "vi", "th",
)

RTL_LOCALES = frozenset({"ar", "he"})

CANONICAL_34_LOCALES: Dict[str, Dict[str, str]] = {
    "pl":    {"code": "pl",    "bcp47": "pl-PL", "dir": "ltr", "default_currency": "PLN", "native_name": "Polski",                  "stripe_locale": "pl"},
    "de":    {"code": "de",    "bcp47": "de-DE", "dir": "ltr", "default_currency": "EUR", "native_name": "Deutsch",                 "stripe_locale": "de"},
    "en-gb": {"code": "en-gb", "bcp47": "en-GB", "dir": "ltr", "default_currency": "GBP", "native_name": "English (United Kingdom)","stripe_locale": "en-GB"},
    "en-us": {"code": "en-us", "bcp47": "en-US", "dir": "ltr", "default_currency": "USD", "native_name": "English (United States)", "stripe_locale": "en"},
    "fr":    {"code": "fr",    "bcp47": "fr-FR", "dir": "ltr", "default_currency": "EUR", "native_name": "Français",                "stripe_locale": "fr"},
    "fr-ca": {"code": "fr-ca", "bcp47": "fr-CA", "dir": "ltr", "default_currency": "CAD", "native_name": "Français (Canada)",       "stripe_locale": "fr-CA"},
    "es":    {"code": "es",    "bcp47": "es-ES", "dir": "ltr", "default_currency": "EUR", "native_name": "Español",                 "stripe_locale": "es"},
    "es-mx": {"code": "es-mx", "bcp47": "es-MX", "dir": "ltr", "default_currency": "MXN", "native_name": "Español (México)",        "stripe_locale": "es-419"},
    "it":    {"code": "it",    "bcp47": "it-IT", "dir": "ltr", "default_currency": "EUR", "native_name": "Italiano",                "stripe_locale": "it"},
    "pt":    {"code": "pt",    "bcp47": "pt-PT", "dir": "ltr", "default_currency": "EUR", "native_name": "Português",               "stripe_locale": "pt"},
    "pt-br": {"code": "pt-br", "bcp47": "pt-BR", "dir": "ltr", "default_currency": "BRL", "native_name": "Português (Brasil)",      "stripe_locale": "pt-BR"},
    "nl":    {"code": "nl",    "bcp47": "nl-NL", "dir": "ltr", "default_currency": "EUR", "native_name": "Nederlands",              "stripe_locale": "nl"},
    "cs":    {"code": "cs",    "bcp47": "cs-CZ", "dir": "ltr", "default_currency": "CZK", "native_name": "Čeština",                 "stripe_locale": "cs"},
    "sk":    {"code": "sk",    "bcp47": "sk-SK", "dir": "ltr", "default_currency": "EUR", "native_name": "Slovenčina",              "stripe_locale": "sk"},
    "ro":    {"code": "ro",    "bcp47": "ro-RO", "dir": "ltr", "default_currency": "RON", "native_name": "Română",                  "stripe_locale": "ro"},
    "hu":    {"code": "hu",    "bcp47": "hu-HU", "dir": "ltr", "default_currency": "HUF", "native_name": "Magyar",                  "stripe_locale": "hu"},
    "sv":    {"code": "sv",    "bcp47": "sv-SE", "dir": "ltr", "default_currency": "SEK", "native_name": "Svenska",                 "stripe_locale": "sv"},
    "no":    {"code": "no",    "bcp47": "nb-NO", "dir": "ltr", "default_currency": "NOK", "native_name": "Norsk",                   "stripe_locale": "nb"},
    "da":    {"code": "da",    "bcp47": "da-DK", "dir": "ltr", "default_currency": "DKK", "native_name": "Dansk",                   "stripe_locale": "da"},
    "fi":    {"code": "fi",    "bcp47": "fi-FI", "dir": "ltr", "default_currency": "EUR", "native_name": "Suomi",                   "stripe_locale": "fi"},
    "el":    {"code": "el",    "bcp47": "el-GR", "dir": "ltr", "default_currency": "EUR", "native_name": "Ελληνικά",                "stripe_locale": "el"},
    "tr":    {"code": "tr",    "bcp47": "tr-TR", "dir": "ltr", "default_currency": "TRY", "native_name": "Türkçe",                  "stripe_locale": "tr"},
    "uk":    {"code": "uk",    "bcp47": "uk-UA", "dir": "ltr", "default_currency": "UAH", "native_name": "Українська",              "stripe_locale": "auto"},
    "ru":    {"code": "ru",    "bcp47": "ru-RU", "dir": "ltr", "default_currency": "USD", "native_name": "Русский",                 "stripe_locale": "ru"},
    "ar":    {"code": "ar",    "bcp47": "ar-AE", "dir": "rtl", "default_currency": "AED", "native_name": "العربية",                 "stripe_locale": "auto"},
    "he":    {"code": "he",    "bcp47": "he-IL", "dir": "rtl", "default_currency": "ILS", "native_name": "עברית",                   "stripe_locale": "auto"},
    "hi":    {"code": "hi",    "bcp47": "hi-IN", "dir": "ltr", "default_currency": "INR", "native_name": "हिन्दी",                  "stripe_locale": "auto"},
    "zh-cn": {"code": "zh-cn", "bcp47": "zh-CN", "dir": "ltr", "default_currency": "CNY", "native_name": "中文简体",                "stripe_locale": "zh"},
    "zh-tw": {"code": "zh-tw", "bcp47": "zh-TW", "dir": "ltr", "default_currency": "HKD", "native_name": "中文繁體",                "stripe_locale": "zh-TW"},
    "ja":    {"code": "ja",    "bcp47": "ja-JP", "dir": "ltr", "default_currency": "JPY", "native_name": "日本語",                  "stripe_locale": "ja"},
    "ko":    {"code": "ko",    "bcp47": "ko-KR", "dir": "ltr", "default_currency": "KRW", "native_name": "한국어",                  "stripe_locale": "ko"},
    "id":    {"code": "id",    "bcp47": "id-ID", "dir": "ltr", "default_currency": "IDR", "native_name": "Bahasa Indonesia",        "stripe_locale": "id"},
    "vi":    {"code": "vi",    "bcp47": "vi-VN", "dir": "ltr", "default_currency": "VND", "native_name": "Tiếng Việt",              "stripe_locale": "vi"},
    "th":    {"code": "th",    "bcp47": "th-TH", "dir": "ltr", "default_currency": "THB", "native_name": "ไทย",                     "stripe_locale": "th"},
}

LOCALE_ALIASES: Dict[str, str] = {
    "fr-fr": "fr",
    "es-es": "es",
    "pt-pt": "pt",
    "nb": "no",
    "en": "en-gb",
    "zh": "zh-cn",
    "jp": "ja",
    "ua": "uk",
    "iw": "he",
}

NON_ENGLISH_32_LOCALES: Tuple[str, ...] = tuple(
    c for c in CANONICAL_34_PREFIXES if c not in ("en-gb", "en-us")
)

EXPECTED_TEMPLATE_COUNT = 60
EXPECTED_TEMPLATE_PAGES_COUNT = 360
EXPECTED_TEMPLATE_SOURCE_STRINGS = 10688
EXPECTED_TEMPLATE_INDEX_SPLIT = 3925  # 0..3924 index+catalogue; 3925..10687 subpages


def normalize_canonical_locale(raw: str | None) -> str:
    """Normalize a locale or legacy alias to one of the 34 canonical R5 codes."""
    clean = str(raw or "").strip().lower().replace("_", "-")
    if clean in CANONICAL_34_LOCALES:
        return clean
    if clean in LOCALE_ALIASES:
        return LOCALE_ALIASES[clean]
    base = clean.split("-")[0] if clean else ""
    if base in CANONICAL_34_LOCALES:
        return base
    if base in LOCALE_ALIASES:
        return LOCALE_ALIASES[base]
    return "en-gb"


# ---------------------------------------------------------------------------
# 2. 33-Currency Reference Matrix (GBP=1.0, PLN=5.3497)
# ---------------------------------------------------------------------------

BASE_PRICES_GBP: Dict[str, int] = {"zip": 15, "turnkey": 60}
BASE_PRICES_PENCE: Dict[str, int] = {"zip": 1500, "turnkey": 6000}
MAX_FX_DRIFT_PCT = 3.0

DISPLAY_ZERO_DEC_CURRENCIES = frozenset({"JPY", "KRW", "HUF", "IDR", "VND"})
STRIPE_ZERO_DEC_CURRENCIES = frozenset({"JPY", "KRW", "VND"})
NON_STRIPE_SETTLED_CURRENCIES = frozenset({"ARS"})


def js_round(x: float) -> int:
    """Match JavaScript Math.round(x) for non-negative values (half toward +Inf)."""
    return int(math.floor(x + 0.5))


CURRENCIES_33: Dict[str, Dict[str, object]] = {
    "GBP": {"sym": "£",    "pos": "pre",  "rate": 1.0000,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "PLN": {"sym": " zł",  "pos": "post", "rate": 5.3497,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "USD": {"sym": "$",    "pos": "pre",  "rate": 1.2680,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "EUR": {"sym": "€",    "pos": "pre",  "rate": 1.2010,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "CHF": {"sym": "CHF ", "pos": "pre",  "rate": 1.1210,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "CAD": {"sym": "C$",   "pos": "pre",  "rate": 1.7780,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "AUD": {"sym": "A$",   "pos": "pre",  "rate": 1.9480,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "NZD": {"sym": "NZ$",  "pos": "pre",  "rate": 2.1420,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "JPY": {"sym": "¥",    "pos": "pre",  "rate": 193.50,  "display_zero_dec": True,  "stripe_zero_dec": True,  "stripe_supported_hint": True},
    "KRW": {"sym": "₩",    "pos": "pre",  "rate": 1768.0,  "display_zero_dec": True,  "stripe_zero_dec": True,  "stripe_supported_hint": True},
    "CNY": {"sym": "¥",    "pos": "pre",  "rate": 9.1850,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "INR": {"sym": "₹",    "pos": "pre",  "rate": 107.20,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "BRL": {"sym": "R$ ",  "pos": "pre",  "rate": 7.3600,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "MXN": {"sym": "MX$",  "pos": "pre",  "rate": 25.750,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "SEK": {"sym": " kr",  "pos": "post", "rate": 13.850,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "NOK": {"sym": " kr",  "pos": "post", "rate": 14.080,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "DKK": {"sym": " kr",  "pos": "post", "rate": 8.9580,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "CZK": {"sym": " Kč",  "pos": "post", "rate": 30.350,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "HUF": {"sym": " Ft",  "pos": "post", "rate": 493.00,  "display_zero_dec": True,  "stripe_zero_dec": False, "stripe_supported_hint": True},
    "RON": {"sym": " lei", "pos": "post", "rate": 5.9780,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "TRY": {"sym": " ₺",   "pos": "post", "rate": 43.950,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "AED": {"sym": " AED", "pos": "post", "rate": 4.6580,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "SAR": {"sym": " SAR", "pos": "post", "rate": 4.7560,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "ZAR": {"sym": "R ",   "pos": "pre",  "rate": 22.950,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "SGD": {"sym": "S$",   "pos": "pre",  "rate": 1.7020,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "HKD": {"sym": "HK$",  "pos": "pre",  "rate": 9.8650,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "THB": {"sym": "฿",    "pos": "pre",  "rate": 43.750,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "IDR": {"sym": "Rp ",  "pos": "pre",  "rate": 20150.0, "display_zero_dec": True,  "stripe_zero_dec": False, "stripe_supported_hint": True},
    "MYR": {"sym": "RM ",  "pos": "pre",  "rate": 5.6450,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "PHP": {"sym": "₱",    "pos": "pre",  "rate": 74.350,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "VND": {"sym": " ₫",   "pos": "post", "rate": 32220.0, "display_zero_dec": True,  "stripe_zero_dec": True,  "stripe_supported_hint": True},
    "ILS": {"sym": "₪",    "pos": "pre",  "rate": 4.6950,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
    "UAH": {"sym": " ₴",   "pos": "post", "rate": 52.650,  "display_zero_dec": False, "stripe_zero_dec": False, "stripe_supported_hint": True},
}


def compute_expected_stripe_minor(gbp_major: float, currency_code: str) -> int:
    """Expected Stripe unit_amount in minor units matching Worker convertGbpMinorToCurrencyMinor."""
    ccy = currency_code.upper()
    entry = CURRENCIES_33[ccy]
    converted_major = js_round(gbp_major * float(entry["rate"]))
    if bool(entry["stripe_zero_dec"]):
        return max(50, converted_major)
    return max(50, converted_major * 100)


# ---------------------------------------------------------------------------
# 3. 7 Regions, Sanctions & Country Defaults
# ---------------------------------------------------------------------------

REGIONS_7: Tuple[str, ...] = (
    "Europa",
    "Ameryka Północna",
    "Ameryka Południowa",
    "Azja",
    "Bliski Wschód",
    "Afryka",
    "Australia i Oceania",
)

SANCTIONED_COUNTRIES = frozenset({"RU", "BY", "IR", "KP", "SY", "CU"})

COUNTRY_DEFAULTS: Dict[str, Dict[str, object]] = {
    # Europa
    "PL": {"region": "Europa", "continent": "EU", "default_locale": "pl",    "default_currency": "PLN", "languages": ("pl", "en-gb")},
    "DE": {"region": "Europa", "continent": "EU", "default_locale": "de",    "default_currency": "EUR", "languages": ("de", "en-gb")},
    "GB": {"region": "Europa", "continent": "EU", "default_locale": "en-gb", "default_currency": "GBP", "languages": ("en-gb",)},
    "IE": {"region": "Europa", "continent": "EU", "default_locale": "en-gb", "default_currency": "EUR", "languages": ("en-gb",)},
    "FR": {"region": "Europa", "continent": "EU", "default_locale": "fr",    "default_currency": "EUR", "languages": ("fr", "en-gb")},
    "ES": {"region": "Europa", "continent": "EU", "default_locale": "es",    "default_currency": "EUR", "languages": ("es", "en-gb")},
    "IT": {"region": "Europa", "continent": "EU", "default_locale": "it",    "default_currency": "EUR", "languages": ("it", "en-gb")},
    "PT": {"region": "Europa", "continent": "EU", "default_locale": "pt",    "default_currency": "EUR", "languages": ("pt", "en-gb")},
    "NL": {"region": "Europa", "continent": "EU", "default_locale": "nl",    "default_currency": "EUR", "languages": ("nl", "en-gb")},
    "CH": {"region": "Europa", "continent": "EU", "default_locale": "de",    "default_currency": "CHF", "languages": ("de", "fr", "it")},
    "BE": {"region": "Europa", "continent": "EU", "default_locale": "nl",    "default_currency": "EUR", "languages": ("nl", "fr", "de")},
    "AT": {"region": "Europa", "continent": "EU", "default_locale": "de",    "default_currency": "EUR", "languages": ("de",)},
    "CZ": {"region": "Europa", "continent": "EU", "default_locale": "cs",    "default_currency": "CZK", "languages": ("cs", "en-gb")},
    "SK": {"region": "Europa", "continent": "EU", "default_locale": "sk",    "default_currency": "EUR", "languages": ("sk", "en-gb")},
    "RO": {"region": "Europa", "continent": "EU", "default_locale": "ro",    "default_currency": "RON", "languages": ("ro", "en-gb")},
    "HU": {"region": "Europa", "continent": "EU", "default_locale": "hu",    "default_currency": "HUF", "languages": ("hu", "en-gb")},
    "SE": {"region": "Europa", "continent": "EU", "default_locale": "sv",    "default_currency": "SEK", "languages": ("sv", "en-gb")},
    "NO": {"region": "Europa", "continent": "EU", "default_locale": "no",    "default_currency": "NOK", "languages": ("no", "en-gb")},
    "DK": {"region": "Europa", "continent": "EU", "default_locale": "da",    "default_currency": "DKK", "languages": ("da", "en-gb")},
    "FI": {"region": "Europa", "continent": "EU", "default_locale": "fi",    "default_currency": "EUR", "languages": ("fi", "sv")},
    "GR": {"region": "Europa", "continent": "EU", "default_locale": "el",    "default_currency": "EUR", "languages": ("el", "en-gb")},
    "TR": {"region": "Europa", "continent": "EU", "default_locale": "tr",    "default_currency": "TRY", "languages": ("tr", "en-gb")},
    "UA": {"region": "Europa", "continent": "EU", "default_locale": "uk",    "default_currency": "UAH", "languages": ("uk", "en-gb")},
    "RU": {"region": "Europa", "continent": "EU", "default_locale": "ru",    "default_currency": "USD", "languages": ("ru",)},
    "BY": {"region": "Europa", "continent": "EU", "default_locale": "ru",    "default_currency": "USD", "languages": ("ru",)},

    # Ameryka Północna
    "US": {"region": "Ameryka Północna", "continent": "NA", "default_locale": "en-us", "default_currency": "USD", "languages": ("en-us", "es-mx")},
    "CA": {"region": "Ameryka Północna", "continent": "NA", "default_locale": "en-us", "default_currency": "CAD", "languages": ("en-us", "fr-ca")},
    "MX": {"region": "Ameryka Północna", "continent": "NA", "default_locale": "es-mx", "default_currency": "MXN", "languages": ("es-mx", "en-us")},
    "CU": {"region": "Ameryka Północna", "continent": "NA", "default_locale": "es",    "default_currency": "USD", "languages": ("es",)},

    # Ameryka Południowa
    "BR": {"region": "Ameryka Południowa", "continent": "SA", "default_locale": "pt-br", "default_currency": "BRL", "languages": ("pt-br", "en-us")},
    "AR": {"region": "Ameryka Południowa", "continent": "SA", "default_locale": "es",    "default_currency": "USD", "languages": ("es",)},
    "CL": {"region": "Ameryka Południowa", "continent": "SA", "default_locale": "es",    "default_currency": "USD", "languages": ("es",)},
    "CO": {"region": "Ameryka Południowa", "continent": "SA", "default_locale": "es",    "default_currency": "USD", "languages": ("es",)},

    # Azja
    "IN": {"region": "Azja", "continent": "AS", "default_locale": "hi",    "default_currency": "INR", "languages": ("hi", "en-gb")},
    "CN": {"region": "Azja", "continent": "AS", "default_locale": "zh-cn", "default_currency": "CNY", "languages": ("zh-cn",)},
    "TW": {"region": "Azja", "continent": "AS", "default_locale": "zh-tw", "default_currency": "HKD", "languages": ("zh-tw",)},
    "JP": {"region": "Azja", "continent": "AS", "default_locale": "ja",    "default_currency": "JPY", "languages": ("ja", "en-us")},
    "KR": {"region": "Azja", "continent": "AS", "default_locale": "ko",    "default_currency": "KRW", "languages": ("ko", "en-us")},
    "ID": {"region": "Azja", "continent": "AS", "default_locale": "id",    "default_currency": "IDR", "languages": ("id", "en-gb")},
    "VN": {"region": "Azja", "continent": "AS", "default_locale": "vi",    "default_currency": "VND", "languages": ("vi", "en-us")},
    "TH": {"region": "Azja", "continent": "AS", "default_locale": "th",    "default_currency": "THB", "languages": ("th", "en-gb")},
    "SG": {"region": "Azja", "continent": "AS", "default_locale": "en-gb", "default_currency": "SGD", "languages": ("en-gb", "zh-cn")},
    "HK": {"region": "Azja", "continent": "AS", "default_locale": "zh-tw", "default_currency": "HKD", "languages": ("zh-tw", "en-gb")},
    "MY": {"region": "Azja", "continent": "AS", "default_locale": "en-gb", "default_currency": "MYR", "languages": ("en-gb", "id")},
    "PH": {"region": "Azja", "continent": "AS", "default_locale": "en-gb", "default_currency": "PHP", "languages": ("en-gb",)},
    "KP": {"region": "Azja", "continent": "AS", "default_locale": "ko",    "default_currency": "USD", "languages": ("ko",)},

    # Bliski Wschód
    "SA": {"region": "Bliski Wschód", "continent": "AS", "default_locale": "ar", "default_currency": "SAR", "languages": ("ar", "en-gb")},
    "AE": {"region": "Bliski Wschód", "continent": "AS", "default_locale": "ar", "default_currency": "AED", "languages": ("ar", "en-gb")},
    "IL": {"region": "Bliski Wschód", "continent": "AS", "default_locale": "he", "default_currency": "ILS", "languages": ("he", "en-us")},
    "IR": {"region": "Bliski Wschód", "continent": "AS", "default_locale": "ar", "default_currency": "USD", "languages": ("ar",)},
    "SY": {"region": "Bliski Wschód", "continent": "AS", "default_locale": "ar", "default_currency": "USD", "languages": ("ar",)},

    # Afryka
    "ZA": {"region": "Afryka", "continent": "AF", "default_locale": "en-gb", "default_currency": "ZAR", "languages": ("en-gb",)},
    "EG": {"region": "Afryka", "continent": "AF", "default_locale": "ar",    "default_currency": "USD", "languages": ("ar", "en-gb")},
    "NG": {"region": "Afryka", "continent": "AF", "default_locale": "en-gb", "default_currency": "USD", "languages": ("en-gb",)},
    "KE": {"region": "Afryka", "continent": "AF", "default_locale": "en-gb", "default_currency": "USD", "languages": ("en-gb",)},

    # Australia i Oceania
    "AU": {"region": "Australia i Oceania", "continent": "OC", "default_locale": "en-gb", "default_currency": "AUD", "languages": ("en-gb",)},
    "NZ": {"region": "Australia i Oceania", "continent": "OC", "default_locale": "en-gb", "default_currency": "NZD", "languages": ("en-gb",)},
}

# ---------------------------------------------------------------------------
# 4. Integrity & Prohibited Terms
# ---------------------------------------------------------------------------

PROHIBITED_TERMS: Tuple[str, ...] = (
    "LocalWeb",
    "11,520",
    "11520",
    "AggregateRating",
    "agentaiuk90@gmail.com",
)

# ---------------------------------------------------------------------------
# 5. Sekcja 21 Scenarios (S01..S22) & Sekcja 22 Areas (A01..A10)
# ---------------------------------------------------------------------------

SEKCJA_21_SCENARIOS: Dict[str, str] = {
    "S01": "Pierwsze wejście z Polski (PL -> Polski / PLN)",
    "S02": "Pierwsze wejście z Niemiec (DE -> Deutsch / EUR)",
    "S03": "Pierwsze wejście z Hiszpanii (ES -> Español / EUR)",
    "S04": "Pierwsze wejście z Wielkiej Brytanii (GB -> English UK / GBP)",
    "S05": "Pierwsze wejście ze Stanów Zjednoczonych (US -> English US / USD)",
    "S06": "Polak w Niemczech wybierający język PL i walutę EUR",
    "S07": "Niezależna kombinacja DE + PLN",
    "S08": "Niezależna kombinacja PL + USD",
    "S09": "Niezależna kombinacja ES + GBP",
    "S10": "Zmiana języka z produktem w koszyku (zachowanie koszyka i waluty)",
    "S11": "Zmiana waluty podczas zakupów (przeliczenie cen bez zmiany języka/URL)",
    "S12": "Logowanie po zmianie języka (synchronizacja konta globalnego)",
    "S13": "Powrót ze Stripe (zachowanie wybranego języka, kraju i waluty)",
    "S14": "Zamknięcie i ponowne otwarcie sklepu (trwałość preferencji)",
    "S15": "Bezpośredni URL innego języka (np. /de/ bez wymuszonego przekierowania IP)",
    "S16": "Użytkownik za VPN (hierarchia jawnego wyboru nad geo IP)",
    "S17": "Widok mobilny (telefon 375px — flaga widoczna poza hamburgerem, 0px overflow)",
    "S18": "Widok tablet (768px — responsywność selektora i układu)",
    "S19": "Widok komputerowy (desktop 1440px — selektor flagowy i modal 7 regionów)",
    "S20": "Googlebot na wszystkich regionalnych URL (hreflang, canonical, sitemap, brak cloakingu)",
    "S21": "Zakup projektu w innym języku niż język sklepu (templateLocale != storeLocale)",
    "S22": "Wiadomość / metadane transakcyjne w wybranym języku (buyer_locale & project_locale)",
}

SEKCJA_22_AREAS: Dict[str, str] = {
    "A01": "Wybór kraju",
    "A02": "Wybór języka",
    "A03": "Wybór waluty",
    "A04": "Automatyczne rozpoznawanie regionu",
    "A05": "Regionalne adresy URL",
    "A06": "Zapamiętywanie preferencji",
    "A07": "Responsywność selektora",
    "A08": "Międzynarodowe SEO",
    "A09": "Każda wersja językowa",
    "A10": "Lokalizacja procesu zakupowego",
}
