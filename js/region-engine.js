/* ENTIU GLOBAL 4.2 — Central ENTIU GLOBAL REGION ENGINE
   Coordinates Country (ISO-2), 7 Sales Regions, 34 Canonical Locales, 33 Parity Currencies,
   4-Axis Independence, First-Entry Geo Banner, Header Flag Selector & 7-Region Modal,
   Intl Number/Date Formatting, Payment/Address/Tax Rules, Stripe Settlement Verification & D1 /api/me Sync */
(function (global) {
  "use strict";

  // Suppress standalone double-boot in lang-engine.js and global-matrix.js
  global.__ENTIU_GLOBAL_MANAGED__ = true;

  const VERSION = "4.2.0";
  const PREF_KEY = "entiu_global_prefs_v4";
  const AUTH_HINT_KEY = "entiu_auth_active";
  const API_BASE = global.__ENTIU_API_BASE__ || "https://entiu-global-api.agentaiuk90.workers.dev";

  const STRIPE_ZERO_DECIMAL = new Set(["JPY", "KRW", "VND"]);
  const SANCTIONED_COUNTRIES = new Set(["RU", "BY", "IR", "KP", "SY", "CU"]);
  const hasOwn = Object.prototype.hasOwnProperty;
  function hasKey(obj, key) {
    return Boolean(obj && typeof obj === "object" && hasOwn.call(obj, key));
  }

  // 7 Official R3 Sales Regions (localized labels via locales/*.json keys `region_<id>`)
  const REGIONS = [
    { id: "europe",        key: "region_europe",        fallback: "Europe" },
    { id: "north_america", key: "region_north_america", fallback: "North America" },
    { id: "south_america", key: "region_south_america", fallback: "South America" },
    { id: "asia",          key: "region_asia",          fallback: "Asia" },
    { id: "middle_east",   key: "region_middle_east",   fallback: "Middle East" },
    { id: "africa",        key: "region_africa",        fallback: "Africa" },
    { id: "oceania",       key: "region_oceania",       fallback: "Australia & Oceania" }
  ];

  // Verified Country Availability & Localization Catalog (derived strictly from ENTIU_COUNTRY_SEO_MATRIX & ENTIU_COUNTRY_AVAILABILITY)
  // status: "active" | "active_restricted_regions" | "display_only" | "unverified" | "blocked"
  const COUNTRIES = [
    // --- Region 1: Europe ---
    { iso2: "GB", flag: "🇬🇧", region: "europe", name: "United Kingdom", nativeName: "United Kingdom", status: "active", languages: ["en-gb"], defaultCcy: "GBP", localCcy: "GBP", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Revolut Pay", "Klarna", "Link"], taxHint: "UK VAT (20% above registration threshold)", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Postcode", postalExample: "SW1A 1AA", stateRequired: false, dialCode: "+44" } },
    { iso2: "PL", flag: "🇵🇱", region: "europe", name: "Poland", nativeName: "Polska", status: "active", languages: ["pl"], defaultCcy: "PLN", localCcy: "PLN", methods: ["Visa", "Mastercard", "BLIK", "Apple Pay", "Google Pay", "Revolut Pay", "Klarna", "Link"], taxHint: "EU VAT / OSS (23% PL)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Kod pocztowy", postalExample: "00-001", stateRequired: false, dialCode: "+48" } },
    { iso2: "DE", flag: "🇩🇪", region: "europe", name: "Germany", nativeName: "Deutschland", status: "active", languages: ["de"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay", "Link"], taxHint: "EU VAT / OSS (19% DE); Impressum required", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "PLZ", postalExample: "10115", stateRequired: false, dialCode: "+49" } },
    { iso2: "FR", flag: "🇫🇷", region: "europe", name: "France", nativeName: "France", status: "active", languages: ["fr"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay", "Link"], taxHint: "EU VAT / OSS (20% FR); Mentions légales", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Code postal", postalExample: "75001", stateRequired: false, dialCode: "+33" } },
    { iso2: "ES", flag: "🇪🇸", region: "europe", name: "Spain", nativeName: "España", status: "active", languages: ["es"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay", "Link"], taxHint: "EU VAT / OSS (21% ES); LSSI-CE", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Código postal", postalExample: "28001", stateRequired: false, dialCode: "+34" } },
    { iso2: "NL", flag: "🇳🇱", region: "europe", name: "Netherlands", nativeName: "Nederland", status: "active", languages: ["nl"], defaultCcy: "EUR", localCcy: "EUR", methods: ["iDEAL", "Wero", "Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay", "Link"], taxHint: "EU VAT / OSS (21% NL)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Postcode", postalExample: "1011 AB", stateRequired: false, dialCode: "+31" } },
    { iso2: "IT", flag: "🇮🇹", region: "europe", name: "Italy", nativeName: "Italia", status: "active", languages: ["it"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Satispay", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay", "Link"], taxHint: "EU VAT / OSS (22% IT)", addressFormat: { order: ["street", "postcode city province", "country"], postalLabel: "CAP", postalExample: "00184", stateRequired: false, dialCode: "+39" } },
    { iso2: "AT", flag: "🇦🇹", region: "europe", name: "Austria", nativeName: "Österreich", status: "active", languages: ["de"], defaultCcy: "EUR", localCcy: "EUR", methods: ["EPS", "Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (20% AT); ECG Impressum", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "PLZ", postalExample: "1010", stateRequired: false, dialCode: "+43" } },
    { iso2: "BE", flag: "🇧🇪", region: "europe", name: "Belgium", nativeName: "België / Belgique", status: "active", languages: ["nl", "fr", "de"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Bancontact", "Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (21% BE)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Postcode", postalExample: "1000", stateRequired: false, dialCode: "+32" } },
    { iso2: "PT", flag: "🇵🇹", region: "europe", name: "Portugal", nativeName: "Portugal", status: "active", languages: ["pt"], defaultCcy: "EUR", localCcy: "EUR", methods: ["MB WAY", "Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (23% PT)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Código postal", postalExample: "1100-148", stateRequired: false, dialCode: "+351" } },
    { iso2: "IE", flag: "🇮🇪", region: "europe", name: "Ireland", nativeName: "Éire / Ireland", status: "active", languages: ["en-gb"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay", "Link"], taxHint: "EU VAT / OSS (23% IE)", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Eircode", postalExample: "D02 X285", stateRequired: false, dialCode: "+353" } },
    { iso2: "CH", flag: "🇨🇭", region: "europe", name: "Switzerland", nativeName: "Schweiz / Suisse / Svizzera", status: "active", languages: ["de", "fr", "it"], defaultCcy: "CHF", localCcy: "CHF", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Link"], taxHint: "Swiss VAT (8.1% above CHF 100k)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "PLZ / NPA", postalExample: "8001", stateRequired: false, dialCode: "+41" } },
    { iso2: "SE", flag: "🇸🇪", region: "europe", name: "Sweden", nativeName: "Sverige", status: "active", languages: ["sv"], defaultCcy: "SEK", localCcy: "SEK", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (25% SE)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Postnummer", postalExample: "111 22", stateRequired: false, dialCode: "+46" } },
    { iso2: "NO", flag: "🇳🇴", region: "europe", name: "Norway", nativeName: "Norge", status: "active", languages: ["no"], defaultCcy: "NOK", localCcy: "NOK", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna"], taxHint: "VOEC VAT (25% above NOK 50k)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Postnummer", postalExample: "0150", stateRequired: false, dialCode: "+47" } },
    { iso2: "DK", flag: "🇩🇰", region: "europe", name: "Denmark", nativeName: "Danmark", status: "active", languages: ["da"], defaultCcy: "DKK", localCcy: "DKK", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (25% DK)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Postnummer", postalExample: "1050", stateRequired: false, dialCode: "+45" } },
    { iso2: "FI", flag: "🇫🇮", region: "europe", name: "Finland", nativeName: "Suomi", status: "active", languages: ["fi", "sv"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (25.5% FI)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Postinumero", postalExample: "00100", stateRequired: false, dialCode: "+358" } },
    { iso2: "CZ", flag: "🇨🇿", region: "europe", name: "Czechia", nativeName: "Česko", status: "active", languages: ["cs"], defaultCcy: "CZK", localCcy: "CZK", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (21% CZ)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "PSČ", postalExample: "110 00", stateRequired: false, dialCode: "+420" } },
    { iso2: "SK", flag: "🇸🇰", region: "europe", name: "Slovakia", nativeName: "Slovensko", status: "active", languages: ["sk"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Revolut Pay"], taxHint: "EU VAT / OSS (23% SK)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "PSČ", postalExample: "811 01", stateRequired: false, dialCode: "+421" } },
    { iso2: "RO", flag: "🇷🇴", region: "europe", name: "Romania", nativeName: "România", status: "active", languages: ["ro"], defaultCcy: "RON", localCcy: "RON", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (19% RO)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Cod poștal", postalExample: "010011", stateRequired: false, dialCode: "+40" } },
    { iso2: "HU", flag: "🇭🇺", region: "europe", name: "Hungary", nativeName: "Magyarország", status: "active", languages: ["hu"], defaultCcy: "HUF", localCcy: "HUF", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Revolut Pay"], taxHint: "EU VAT / OSS (27% HU)", addressFormat: { order: ["postcode city", "street", "country"], postalLabel: "Irányítószám", postalExample: "1051", stateRequired: false, dialCode: "+36" } },
    { iso2: "GR", flag: "🇬🇷", region: "europe", name: "Greece", nativeName: "Ελλάδα", status: "active", languages: ["el"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Revolut Pay"], taxHint: "EU VAT / OSS (24% GR)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Τ.Κ.", postalExample: "105 57", stateRequired: false, dialCode: "+30" } },
    { iso2: "UA", flag: "🇺🇦", region: "europe", name: "Ukraine", nativeName: "Україна", status: "active_restricted_regions", languages: ["uk"], defaultCcy: "UAH", localCcy: "UAH", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "UA VAT (20% > UAH 1M); Crimea/Donetsk/Luhansk excluded", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Індекс", postalExample: "01001", stateRequired: false, dialCode: "+380" } },
    { iso2: "TR", flag: "🇹🇷", region: "europe", name: "Turkey", nativeName: "Türkiye", status: "active", languages: ["tr"], defaultCcy: "TRY", localCcy: "TRY", methods: ["Visa", "Mastercard"], taxHint: "Digital Service VAT (20% TR)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Posta Kodu", postalExample: "34000", stateRequired: false, dialCode: "+90" } },
    { iso2: "LU", flag: "🇱🇺", region: "europe", name: "Luxembourg", nativeName: "Luxembourg", status: "unverified", languages: ["fr", "de"], defaultCcy: "EUR", localCcy: "EUR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "EU VAT / OSS (17% LU)", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Code postal", postalExample: "L-1111", stateRequired: false, dialCode: "+352" } },
    { iso2: "RU", flag: "🇷🇺", region: "europe", name: "Russia", nativeName: "Россия", status: "blocked", sanctioned: true, languages: [], defaultCcy: "USD", localCcy: "RUB", methods: [], taxHint: "Sanctioned / Checkout prohibited", addressFormat: { order: ["postcode", "city", "street", "country"], postalLabel: "Индекс", postalExample: "101000", stateRequired: false, dialCode: "+7" } },
    { iso2: "BY", flag: "🇧🇾", region: "europe", name: "Belarus", nativeName: "Беларусь", status: "blocked", sanctioned: true, languages: [], defaultCcy: "EUR", localCcy: "BYN", methods: [], taxHint: "Sanctioned / Checkout prohibited", addressFormat: { order: ["postcode", "city", "street", "country"], postalLabel: "Индекс", postalExample: "220000", stateRequired: false, dialCode: "+375" } },

    // --- Region 2: North America ---
    { iso2: "US", flag: "🇺🇸", region: "north_america", name: "United States", nativeName: "United States", status: "active", languages: ["en-us"], defaultCcy: "USD", localCcy: "USD", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Link"], taxHint: "US State sales tax nexus", addressFormat: { order: ["street", "city", "state postcode", "country"], postalLabel: "ZIP Code", postalExample: "10001", stateRequired: true, dialCode: "+1" } },
    { iso2: "CA", flag: "🇨🇦", region: "north_america", name: "Canada", nativeName: "Canada", status: "active", languages: ["en-us", "fr-ca"], defaultCcy: "CAD", localCcy: "CAD", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Link"], taxHint: "Federal GST/HST + PST/QST; Quebec Bill 96", addressFormat: { order: ["street", "city", "province postcode", "country"], postalLabel: "Postal Code", postalExample: "M5V 2T6", stateRequired: true, dialCode: "+1" } },
    { iso2: "MX", flag: "🇲🇽", region: "north_america", name: "Mexico", nativeName: "México", status: "active", languages: ["es-mx"], defaultCcy: "MXN", localCcy: "MXN", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Link"], taxHint: "Mexican IVA (16%)", addressFormat: { order: ["street", "postcode city", "state", "country"], postalLabel: "Código Postal", postalExample: "06600", stateRequired: true, dialCode: "+52" } },
    { iso2: "CR", flag: "🇨🇷", region: "north_america", name: "Costa Rica", nativeName: "Costa Rica", status: "unverified", languages: ["es"], defaultCcy: "USD", localCcy: "CRC", methods: ["Visa", "Mastercard"], taxHint: "Digital VAT pending verification", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Código Postal", postalExample: "10101", stateRequired: false, dialCode: "+506" } },
    { iso2: "CU", flag: "🇨🇺", region: "north_america", name: "Cuba", nativeName: "Cuba", status: "blocked", sanctioned: true, languages: [], defaultCcy: "USD", localCcy: "CUP", methods: [], taxHint: "Sanctioned / Checkout prohibited", addressFormat: { order: ["street", "city", "country"], postalLabel: "Código Postal", postalExample: "10100", stateRequired: false, dialCode: "+53" } },

    // --- Region 3: South America ---
    { iso2: "BR", flag: "🇧🇷", region: "south_america", name: "Brazil", nativeName: "Brasil", status: "display_only", languages: ["pt-br"], defaultCcy: "BRL", localCcy: "BRL", methods: ["Visa", "Mastercard", "Pix (eligibility-gated)"], taxHint: "LGPD; cross-border IOF/digital tax", addressFormat: { order: ["street", "city - state", "postcode", "country"], postalLabel: "CEP", postalExample: "01310-100", stateRequired: true, dialCode: "+55" } },
    { iso2: "AR", flag: "🇦🇷", region: "south_america", name: "Argentina", nativeName: "Argentina", status: "unverified", languages: ["es"], defaultCcy: "USD", localCcy: "ARS", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "CPA", postalExample: "C1002", stateRequired: false, dialCode: "+54" } },
    { iso2: "CL", flag: "🇨🇱", region: "south_america", name: "Chile", nativeName: "Chile", status: "unverified", languages: ["es"], defaultCcy: "USD", localCcy: "CLP", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Código Postal", postalExample: "8320000", stateRequired: false, dialCode: "+56" } },
    { iso2: "CO", flag: "🇨🇴", region: "south_america", name: "Colombia", nativeName: "Colombia", status: "unverified", languages: ["es"], defaultCcy: "USD", localCcy: "COP", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Código Postal", postalExample: "110111", stateRequired: false, dialCode: "+57" } },
    { iso2: "PE", flag: "🇵🇪", region: "south_america", name: "Peru", nativeName: "Perú", status: "unverified", languages: ["es"], defaultCcy: "USD", localCcy: "PEN", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Código Postal", postalExample: "15001", stateRequired: false, dialCode: "+51" } },

    // --- Region 4: Asia ---
    { iso2: "SG", flag: "🇸🇬", region: "asia", name: "Singapore", nativeName: "Singapore", status: "active", languages: ["en-gb", "zh-cn"], defaultCcy: "SGD", localCcy: "SGD", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Link"], taxHint: "Singapore OVR GST (9%)", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "Postal Code", postalExample: "018989", stateRequired: false, dialCode: "+65" } },
    { iso2: "HK", flag: "🇭🇰", region: "asia", name: "Hong Kong", nativeName: "香港", status: "active", languages: ["zh-tw", "en-gb"], defaultCcy: "HKD", localCcy: "HKD", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "No general VAT/GST", addressFormat: { order: ["street", "city", "country"], postalLabel: "District", postalExample: "Central", stateRequired: false, dialCode: "+852" } },
    { iso2: "TW", flag: "🇹🇼", region: "asia", name: "Taiwan", nativeName: "台灣", status: "active", languages: ["zh-tw"], defaultCcy: "HKD", localCcy: "TWD", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "Cross-border VAT (5% > TWD 480k); settled in HKD/USD", addressFormat: { order: ["postcode city", "street", "country"], postalLabel: "郵遞區號", postalExample: "100", stateRequired: false, dialCode: "+886" } },
    { iso2: "ID", flag: "🇮🇩", region: "asia", name: "Indonesia", nativeName: "Indonesia", status: "active", languages: ["id"], defaultCcy: "IDR", localCcy: "IDR", methods: ["Visa", "Mastercard"], taxHint: "PMSE Digital VAT (11%)", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "Kode Pos", postalExample: "10110", stateRequired: false, dialCode: "+62" } },
    { iso2: "MY", flag: "🇲🇾", region: "asia", name: "Malaysia", nativeName: "Malaysia", status: "active", languages: ["en-gb", "zh-cn"], defaultCcy: "MYR", localCcy: "MYR", methods: ["Visa", "Mastercard"], taxHint: "Digital Service Tax (8%)", addressFormat: { order: ["street", "postcode city", "state", "country"], postalLabel: "Poskod", postalExample: "50088", stateRequired: true, dialCode: "+60" } },
    { iso2: "VN", flag: "🇻🇳", region: "asia", name: "Vietnam", nativeName: "Việt Nam", status: "active", languages: ["vi"], defaultCcy: "VND", localCcy: "VND", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "Foreign Contractor Digital VAT (10%)", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "Mã bưu chính", postalExample: "700000", stateRequired: false, dialCode: "+84" } },
    { iso2: "TH", flag: "🇹🇭", region: "asia", name: "Thailand", nativeName: "ประเทศไทย", status: "active", languages: ["th"], defaultCcy: "THB", localCcy: "THB", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "Digital Service VAT (7%)", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "รหัสไปรษณีย์", postalExample: "10110", stateRequired: false, dialCode: "+66" } },
    { iso2: "PH", flag: "🇵🇭", region: "asia", name: "Philippines", nativeName: "Pilipinas", status: "active", languages: ["en-gb"], defaultCcy: "PHP", localCcy: "PHP", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "Digital Services VAT (12%)", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "ZIP Code", postalExample: "1000", stateRequired: false, dialCode: "+63" } },
    { iso2: "JP", flag: "🇯🇵", region: "asia", name: "Japan", nativeName: "日本", status: "display_only", languages: ["ja"], defaultCcy: "JPY", localCcy: "JPY", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "JCT (10% > JPY 10M); Tokushoho disclosure", addressFormat: { order: ["postcode", "prefecture city street", "country"], postalLabel: "郵便番号", postalExample: "100-0001", stateRequired: true, dialCode: "+81" } },
    { iso2: "KR", flag: "🇰🇷", region: "asia", name: "South Korea", nativeName: "대한민국", status: "display_only", languages: ["ko"], defaultCcy: "KRW", localCcy: "KRW", methods: ["Visa", "Mastercard"], taxHint: "Korean Digital VAT (10%)", addressFormat: { order: ["postcode", "city street", "country"], postalLabel: "우편번호", postalExample: "06234", stateRequired: false, dialCode: "+82" } },
    { iso2: "IN", flag: "🇮🇳", region: "asia", name: "India", nativeName: "भारत", status: "display_only", languages: ["hi", "en-gb"], defaultCcy: "INR", localCcy: "INR", methods: ["Visa", "Mastercard (RBI e-mandate on recurring)"], taxHint: "OIDAR GST (18%)", addressFormat: { order: ["street", "city postcode", "state", "country"], postalLabel: "PIN Code", postalExample: "110001", stateRequired: true, dialCode: "+91" } },
    { iso2: "CN", flag: "🇨🇳", region: "asia", name: "China (Mainland)", nativeName: "中国", status: "display_only", languages: ["zh-cn"], defaultCcy: "CNY", localCcy: "CNY", methods: ["Visa", "Mastercard (Alipay/WeChat Pay not enabled)"], taxHint: "Display / Discovery; ICP required for CN hosting", addressFormat: { order: ["postcode", "province city street", "country"], postalLabel: "邮编", postalExample: "100000", stateRequired: true, dialCode: "+86" } },
    { iso2: "PK", flag: "🇵🇰", region: "asia", name: "Pakistan", nativeName: "پاکستان", status: "unverified", languages: ["en-gb"], defaultCcy: "USD", localCcy: "PKR", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "Postal Code", postalExample: "44000", stateRequired: false, dialCode: "+92" } },
    { iso2: "KP", flag: "🇰🇵", region: "asia", name: "North Korea", nativeName: "조선민주주의인민공화국", status: "blocked", sanctioned: true, languages: [], defaultCcy: "USD", localCcy: "KPW", methods: [], taxHint: "Sanctioned / Checkout prohibited", addressFormat: { order: ["street", "city", "country"], postalLabel: "Postal", postalExample: "", stateRequired: false, dialCode: "+850" } },

    // --- Region 5: Middle East ---
    { iso2: "AE", flag: "🇦🇪", region: "middle_east", name: "United Arab Emirates", nativeName: "الإمارات العربية المتحدة", status: "active", languages: ["ar", "en-gb"], defaultCcy: "AED", localCcy: "AED", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Link"], taxHint: "UAE VAT (5%)", addressFormat: { order: ["street", "city", "country"], postalLabel: "Emirate / PO Box", postalExample: "Dubai", stateRequired: false, dialCode: "+971" } },
    { iso2: "SA", flag: "🇸🇦", region: "middle_east", name: "Saudi Arabia", nativeName: "المملكة العربية السعودية", status: "active", languages: ["ar"], defaultCcy: "SAR", localCcy: "SAR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "KSA VAT (15%)", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "الرمز البريدي", postalExample: "11564", stateRequired: false, dialCode: "+966" } },
    { iso2: "IL", flag: "🇮🇱", region: "middle_east", name: "Israel", nativeName: "ישראל", status: "active", languages: ["he"], defaultCcy: "ILS", localCcy: "ILS", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "Local digital VAT review", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "מיקוד", postalExample: "6100000", stateRequired: false, dialCode: "+972" } },
    { iso2: "QA", flag: "🇶🇦", region: "middle_east", name: "Qatar", nativeName: "قطر", status: "unverified", languages: ["ar", "en-gb"], defaultCcy: "USD", localCcy: "QAR", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city", "country"], postalLabel: "PO Box", postalExample: "Doha", stateRequired: false, dialCode: "+974" } },
    { iso2: "KW", flag: "🇰🇼", region: "middle_east", name: "Kuwait", nativeName: "الكويت", status: "unverified", languages: ["ar", "en-gb"], defaultCcy: "USD", localCcy: "KWD", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city", "country"], postalLabel: "Postal Code", postalExample: "13001", stateRequired: false, dialCode: "+965" } },
    { iso2: "IR", flag: "🇮🇷", region: "middle_east", name: "Iran", nativeName: "ایران", status: "blocked", sanctioned: true, languages: [], defaultCcy: "USD", localCcy: "IRR", methods: [], taxHint: "Sanctioned / Checkout prohibited", addressFormat: { order: ["street", "city", "country"], postalLabel: "Postal", postalExample: "", stateRequired: false, dialCode: "+98" } },
    { iso2: "SY", flag: "🇸🇾", region: "middle_east", name: "Syria", nativeName: "سوريا", status: "blocked", sanctioned: true, languages: [], defaultCcy: "USD", localCcy: "SYP", methods: [], taxHint: "Sanctioned / Checkout prohibited", addressFormat: { order: ["street", "city", "country"], postalLabel: "Postal", postalExample: "", stateRequired: false, dialCode: "+963" } },

    // --- Region 6: Africa ---
    { iso2: "ZA", flag: "🇿🇦", region: "africa", name: "South Africa", nativeName: "South Africa", status: "active", languages: ["en-gb"], defaultCcy: "ZAR", localCcy: "ZAR", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay"], taxHint: "SA Digital VAT (15%)", addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Postal Code", postalExample: "8001", stateRequired: false, dialCode: "+27" } },
    { iso2: "NG", flag: "🇳🇬", region: "africa", name: "Nigeria", nativeName: "Nigeria", status: "unverified", languages: ["en-gb"], defaultCcy: "USD", localCcy: "NGN", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "Postal Code", postalExample: "100001", stateRequired: false, dialCode: "+234" } },
    { iso2: "EG", flag: "🇪🇬", region: "africa", name: "Egypt", nativeName: "مصر", status: "unverified", languages: ["ar"], defaultCcy: "USD", localCcy: "EGP", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "الرمز البريدي", postalExample: "11511", stateRequired: false, dialCode: "+20" } },
    { iso2: "MA", flag: "🇲🇦", region: "africa", name: "Morocco", nativeName: "المغرب", status: "unverified", languages: ["ar", "fr"], defaultCcy: "EUR", localCcy: "MAD", methods: ["Visa", "Mastercard"], taxHint: "International EUR/USD settlement", addressFormat: { order: ["street", "postcode city", "country"], postalLabel: "Code postal", postalExample: "10000", stateRequired: false, dialCode: "+212" } },
    { iso2: "KE", flag: "🇰🇪", region: "africa", name: "Kenya", nativeName: "Kenya", status: "unverified", languages: ["en-gb"], defaultCcy: "USD", localCcy: "KES", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "Postal Code", postalExample: "00100", stateRequired: false, dialCode: "+254" } },

    // --- Region 7: Australia & Oceania ---
    { iso2: "AU", flag: "🇦🇺", region: "oceania", name: "Australia", nativeName: "Australia", status: "active", languages: ["en-gb"], defaultCcy: "AUD", localCcy: "AUD", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Link"], taxHint: "Australian GST (10% > AUD 75k)", addressFormat: { order: ["street", "city state postcode", "country"], postalLabel: "Postcode", postalExample: "2000", stateRequired: true, dialCode: "+61" } },
    { iso2: "NZ", flag: "🇳🇿", region: "oceania", name: "New Zealand", nativeName: "New Zealand", status: "active", languages: ["en-gb"], defaultCcy: "NZD", localCcy: "NZD", methods: ["Visa", "Mastercard", "Apple Pay", "Google Pay", "Klarna", "Link"], taxHint: "NZ GST (15% > NZD 60k)", addressFormat: { order: ["street", "city postcode", "country"], postalLabel: "Postcode", postalExample: "6011", stateRequired: false, dialCode: "+64" } },
    { iso2: "FJ", flag: "🇫🇯", region: "oceania", name: "Fiji", nativeName: "Fiji", status: "unverified", languages: ["en-gb"], defaultCcy: "USD", localCcy: "FJD", methods: ["Visa", "Mastercard"], taxHint: "International USD settlement", addressFormat: { order: ["street", "city", "country"], postalLabel: "Postal", postalExample: "Suva", stateRequired: false, dialCode: "+679" } }
  ];

  const COUNTRY_MAP = Object.create(null);
  COUNTRIES.forEach(c => { COUNTRY_MAP[c.iso2] = c; });

  const LOCALE_TO_COUNTRY = {
    "pl": "PL", "de": "DE", "en-gb": "GB", "en-us": "US", "fr": "FR", "fr-ca": "CA",
    "es": "ES", "es-mx": "MX", "it": "IT", "pt": "PT", "pt-br": "BR", "nl": "NL",
    "cs": "CZ", "sk": "SK", "ro": "RO", "hu": "HU", "sv": "SE", "no": "NO",
    "da": "DK", "fi": "FI", "el": "GR", "tr": "TR", "uk": "UA", "ru": "US",
    "ar": "AE", "he": "IL", "hi": "IN", "zh-cn": "CN", "zh-tw": "TW",
    "ja": "JP", "ko": "KR", "id": "ID", "vi": "VN", "th": "TH"
  };

  const ROUTE_SLUGS = {
    "en-gb": { catalogue: "catalogue", products: "products", portal: "portal", blog: "blog", about: "about", help: "help" },
    "en-us": { catalogue: "catalogue", products: "products", portal: "portal", blog: "blog", about: "about", help: "help" },
    "pl":    { catalogue: "katalog", products: "produkty", portal: "konto", blog: "blog", about: "o-nas", help: "pomoc" },
    "de":    { catalogue: "katalog", products: "produkte", portal: "kundenportal", blog: "blog", about: "ueber-uns", help: "hilfe" },
    "fr":    { catalogue: "catalogue", products: "produits", portal: "portail", blog: "blog", about: "a-propos", help: "aide" },
    "fr-ca": { catalogue: "catalogue", products: "produits", portal: "portail", blog: "blog", about: "a-propos", help: "aide" },
    "es":    { catalogue: "catalogo", products: "productos", portal: "portal", blog: "blog", about: "nosotros", help: "ayuda" },
    "es-mx": { catalogue: "catalogo", products: "productos", portal: "portal", blog: "blog", about: "nosotros", help: "ayuda" },
    "it":    { catalogue: "catalogo", products: "prodotti", portal: "portale", blog: "blog", about: "chi-siamo", help: "assistenza" },
    "pt":    { catalogue: "catalogo", products: "produtos", portal: "portal", blog: "blog", about: "sobre", help: "ajuda" },
    "pt-br": { catalogue: "catalogo", products: "produtos", portal: "portal", blog: "blog", about: "sobre", help: "ajuda" },
    "nl":    { catalogue: "catalogus", products: "producten", portal: "portaal", blog: "blog", about: "over-ons", help: "hulp" },
    "cs":    { catalogue: "katalog", products: "produkty", portal: "portal", blog: "blog", about: "o-nas", help: "napoveda" },
    "sk":    { catalogue: "katalog", products: "produkty", portal: "portal", blog: "blog", about: "o-nas", help: "pomoc" },
    "ro":    { catalogue: "catalog", products: "produse", portal: "portal", blog: "blog", about: "despre-noi", help: "ajutor" },
    "hu":    { catalogue: "katalogus", products: "termekek", portal: "ugyfelkapu", blog: "blog", about: "rolunk", help: "sugo" },
    "sv":    { catalogue: "katalog", products: "produkter", portal: "portal", blog: "blog", about: "om-oss", help: "hjalp" },
    "no":    { catalogue: "katalog", products: "produkter", portal: "portal", blog: "blog", about: "om-oss", help: "hjelp" },
    "da":    { catalogue: "katalog", products: "produkter", portal: "portal", blog: "blog", about: "om-os", help: "hjaelp" },
    "fi":    { catalogue: "luettelo", products: "tuotteet", portal: "portaali", blog: "blogi", about: "meista", help: "ohje" },
    "el":    { catalogue: "katalogos", products: "proionta", portal: "pyli", blog: "blog", about: "schetika", help: "voitheia" },
    "tr":    { catalogue: "katalog", products: "urunler", portal: "portal", blog: "blog", about: "hakkimizda", help: "yardim" },
    "uk":    { catalogue: "kataloh", products: "produkty", portal: "portal", blog: "blog", about: "pro-nas", help: "dopomoha" },
    "ru":    { catalogue: "katalog", products: "produkty", portal: "portal", blog: "blog", about: "o-nas", help: "pomoshch" },
    "ar":    { catalogue: "katalog", products: "muntajat", portal: "bawaba", blog: "mudawwana", about: "man-nahnu", help: "musaada" },
    "he":    { catalogue: "katalog", products: "mutzarim", portal: "portal", blog: "blog", about: "odot", help: "ezra" },
    "hi":    { catalogue: "katalog", products: "utpad", portal: "portal", blog: "blog", about: "hamare-bare-mein", help: "sahayata" },
    "zh-cn": { catalogue: "mulu", products: "chanpin", portal: "menhu", blog: "boke", about: "guanyu", help: "bangzhu" },
    "zh-tw": { catalogue: "mulu", products: "chanpin", portal: "menhu", blog: "buluoge", about: "guanyu", help: "bangzhu" },
    "ja":    { catalogue: "katarogu", products: "seihin", portal: "potaru", blog: "burogu", about: "kaisha", help: "herupu" },
    "ko":    { catalogue: "katalrogeu", products: "jepum", portal: "poteol", blog: "beullogeu", about: "sogae", help: "doum" },
    "id":    { catalogue: "katalog", products: "produk", portal: "portal", blog: "blog", about: "tentang", help: "bantuan" },
    "vi":    { catalogue: "danh-muc", products: "san-pham", portal: "cong-khach-hang", blog: "blog", about: "gioi-thieu", help: "tro-giup" },
    "th":    { catalogue: "katalok", products: "sinkha", portal: "photan", blog: "blok", about: "kiao-kap-rao", help: "chuai-luea" }
  };

  let state = {
    version: 4,
    country: "GB",
    region: "europe",
    locale: "en-gb",
    currency: "GBP",
    templateLocale: "en-gb",
    explicitCountry: false,
    explicitLocale: false,
    explicitCurrency: false,
    explicitTemplateLocale: false,
    bannerDismissed: false,
    bannerDismissedAt: null,
    geoDetected: null,
    updatedAt: 0
  };

  let pendingOverwrite = null;
  let activeModalTab = "country";
  let activeRegionFilter = "all";
  let modalSearchQuery = "";
  let _syncQueue = Promise.resolve();
  let _lastFocusedEl = null;
  let _inGetState = false;

  function setAuthHint(active) {
    try {
      if (active) {
        localStorage.setItem(AUTH_HINT_KEY, "1");
      } else {
        localStorage.removeItem(AUTH_HINT_KEY);
      }
    } catch {}
  }

  function hasActiveAccountSession() {
    try {
      if (localStorage.getItem(AUTH_HINT_KEY) === "1") return true;
      const rawSess = localStorage.getItem("entiu_session_v1");
      if (rawSess) {
        const parsed = JSON.parse(rawSess);
        if (parsed && typeof parsed === "object" && parsed.id && parsed.id !== "LOCAL-PREVIEW") {
          return true;
        }
      }
    } catch {}
    return false;
  }

  function installAuthFetchObserver() {
    if (typeof global.fetch !== "function" || global.fetch.__entiuWrapped) return;
    const origFetch = global.fetch;
    let apiOrigin = "";
    try {
      apiOrigin = new URL(API_BASE, (global.location && global.location.href) || "https://entiu.store").origin;
    } catch {}

    async function wrappedFetch(input, init) {
      let rawUrl = "";
      if (typeof input === "string") {
        rawUrl = input;
      } else if (input && typeof input.url === "string") {
        rawUrl = input.url;
      } else if (input != null) {
        rawUrl = String(input);
      }

      let parsedUrl = null;
      try {
        parsedUrl = new URL(rawUrl, (global.location && global.location.href) || API_BASE);
      } catch {}

      const rawMethod = (init && init.method) || (input && typeof input === "object" && input.method) || "GET";
      const method = String(rawMethod).toUpperCase();

      const res = await origFetch.apply(global, arguments);

      if (parsedUrl && apiOrigin && parsedUrl.origin === apiOrigin) {
        const path = parsedUrl.pathname;
        if (
          ((method === "POST" && (path === "/api/auth/register" || path === "/api/auth/login")) ||
           (method === "GET" && path === "/api/me")) &&
          res && res.ok === true
        ) {
          setAuthHint(true);
        } else if (path === "/api/auth/logout" || (path === "/api/me" && res && res.status === 401)) {
          setAuthHint(false);
        }
      }
      return res;
    }

    wrappedFetch.__entiuWrapped = true;
    global.fetch = wrappedFetch;
  }

  installAuthFetchObserver();

  function escHtml(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function tr(key, vars, fallback) {
    if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady()) {
      const val = global.EntiuLang.t(key, vars);
      if (val && val !== "[" + key + "]") return val;
    }
    if (vars && typeof fallback === "string") {
      return fallback.replace(/\{([a-zA-Z0-9_]+)\}/g, (m, k) => (hasKey(vars, k) && vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m));
    }
    return fallback;
  }

  function resolveRootPrefix() {
    if (global.EntiuLang && typeof global.EntiuLang.resolveRootPrefix === "function") {
      return global.EntiuLang.resolveRootPrefix();
    }
    const scripts = document.getElementsByTagName("script");
    for (let i = 0; i < scripts.length; i++) {
      const src = scripts[i].getAttribute("src") || "";
      const idx = src.indexOf("js/region-engine.js");
      if (idx !== -1) return src.slice(0, idx);
    }
    const p = (global.location && global.location.pathname) || "/";
    const segs = p.split("/").filter(Boolean);
    const depth = p.endsWith("/") ? segs.length : Math.max(0, segs.length - 1);
    return depth > 0 ? "../".repeat(depth) : "";
  }

  function normalizeLocale(code) {
    if (global.EntiuLang && typeof global.EntiuLang.normalizeLocale === "function") {
      return global.EntiuLang.normalizeLocale(code);
    }
    if (global.EntiuGlobalMatrix && typeof global.EntiuGlobalMatrix.findLocale === "function") {
      return global.EntiuGlobalMatrix.findLocale(code).code;
    }
    return "en-gb";
  }

  function getLocaleMeta(code) {
    const norm = normalizeLocale(code);
    const GM = global.EntiuGlobalMatrix;
    const list = (GM && GM.LOCALES) || [];
    const found = list.find(l => l.code === norm);
    if (found) return found;
    const meta = (global.EntiuLang && global.EntiuLang.LOCALE_META && hasKey(global.EntiuLang.LOCALE_META, norm) && global.EntiuLang.LOCALE_META[norm]) || { bcp47: "en-GB", dir: "ltr" };
    return { code: norm, bcp47: meta.bcp47, name: norm.toUpperCase(), dir: meta.dir, defaultCcy: "GBP", path: "/" + norm + "/" };
  }

  function getCountryMeta(iso2) {
    const code = String(iso2 || "").trim().toUpperCase();
    if (COUNTRY_MAP[code]) return COUNTRY_MAP[code];
    const sanctioned = SANCTIONED_COUNTRIES.has(code);
    return {
      iso2: /^[A-Z]{2}$/.test(code) ? code : "GB",
      flag: "🌐",
      region: "europe",
      name: /^[A-Z]{2}$/.test(code) ? code : "Global",
      nativeName: /^[A-Z]{2}$/.test(code) ? code : "Global",
      status: sanctioned ? "blocked" : "unverified",
      sanctioned,
      languages: ["en-gb"],
      defaultCcy: "USD",
      localCcy: "USD",
      methods: sanctioned ? [] : ["Visa", "Mastercard"],
      taxHint: sanctioned ? "Sanctioned / Checkout prohibited" : "Availability pending verification; Stripe Checkout confirms eligibility.",
      addressFormat: { order: ["street", "city", "postcode", "country"], postalLabel: "Postal Code", postalExample: "", stateRequired: false, dialCode: "" }
    };
  }

  function detectPathLocale() {
    try {
      const m = (global.location.pathname || "").match(/^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)/i);
      if (!m) return null;
      const seg = m[1].toLowerCase();
      const L = global.EntiuLang;
      if (L && L.LOCALE_META && (hasKey(L.LOCALE_META, seg) || (L.ALIASES && hasKey(L.ALIASES, seg)))) {
        return getLocaleMeta(seg);
      }
      if (global.EntiuGlobalMatrix && typeof global.EntiuGlobalMatrix.resolveLocaleFromParam === "function") {
        return global.EntiuGlobalMatrix.resolveLocaleFromParam(seg);
      }
    } catch {}
    return null;
  }

  function detectNavigatorLocale() {
    try {
      const navList = navigator.languages || (navigator.language ? [navigator.language] : []);
      const L = global.EntiuLang;
      for (let i = 0; i < navList.length; i++) {
        const raw = String(navList[i] || "").trim().toLowerCase().replace(/_/g, "-");
        if (!raw) continue;
        if (L && L.LOCALE_META) {
          if (hasKey(L.LOCALE_META, raw)) return raw;
          if (L.ALIASES && hasKey(L.ALIASES, raw)) return L.ALIASES[raw];
          const base = raw.split("-")[0];
          if (hasKey(L.LOCALE_META, base)) return base;
          if (L.ALIASES && hasKey(L.ALIASES, base)) return L.ALIASES[base];
        }
      }
    } catch {}
    return null;
  }

  function loadStoredPrefs() {
    try {
      const raw = JSON.parse(localStorage.getItem(PREF_KEY) || "null");
      return raw && typeof raw === "object" ? raw : null;
    } catch {
      return null;
    }
  }

  function saveState(patch, options) {
    const prev = state;
    const next = Object.assign({}, prev, patch || {}, { version: 4, updatedAt: Date.now() });
    const GM = global.EntiuGlobalMatrix;
    const ccyMap = (GM && GM.CURRENCIES) || {};
    next.locale = normalizeLocale(next.locale);
    next.templateLocale = normalizeLocale(next.templateLocale || next.locale);
    const rawCcy = String(next.currency || "GBP").trim().toUpperCase();
    next.currency = hasKey(ccyMap, rawCcy) ? rawCcy : "GBP";
    const cm = getCountryMeta(next.country);
    next.country = cm.iso2;
    next.region = cm.region;
    state = next;
    try {
      localStorage.setItem(PREF_KEY, JSON.stringify(state));
    } catch {}
    if (!options || !options.silent) {
      global.dispatchEvent(new CustomEvent("entiu:prefs", { detail: getState() }));
    }
    return state;
  }

  function getState() {
    const locMeta = getLocaleMeta(state.locale);
    const countryMeta = getCountryMeta(state.country);
    const regionMeta = REGIONS.find(r => r.id === countryMeta.region) || REGIONS[0];
    const GM = global.EntiuGlobalMatrix;
    const ccyMeta = (GM && GM.CURRENCIES && hasKey(GM.CURRENCIES, state.currency) && GM.CURRENCIES[state.currency]) || { sym: "£", pos: "pre", rate: 1, zeroDec: false, stripeSettlement: true };
    if (_inGetState) {
      return Object.assign({}, state, {
        bcp47: locMeta.bcp47,
        dir: locMeta.dir || "ltr",
        countryMeta,
        regionMeta,
        currencyMeta: ccyMeta,
        sanctioned: Boolean(countryMeta.sanctioned || SANCTIONED_COUNTRIES.has(countryMeta.iso2))
      });
    }
    _inGetState = true;
    try {
      const stripeInfo = getStripeCurrencyInfo(state.currency, state.country);
      return Object.assign({}, state, {
        bcp47: locMeta.bcp47,
        dir: locMeta.dir || "ltr",
        countryMeta,
        regionMeta,
        currencyMeta: ccyMeta,
        stripeInfo,
        sanctioned: Boolean(countryMeta.sanctioned || SANCTIONED_COUNTRIES.has(countryMeta.iso2))
      });
    } finally {
      _inGetState = false;
    }
  }

  function formatPrice(gbpAmount, currency, locale) {
    const GM = global.EntiuGlobalMatrix;
    const ccy = currency ? String(currency).toUpperCase() : state.currency;
    const loc = locale ? normalizeLocale(locale) : state.locale;
    if (GM && typeof GM.convertFromGbp === "function") {
      return GM.convertFromGbp(gbpAmount, ccy, loc).formatted;
    }
    return "£" + Number(gbpAmount || 0);
  }

  function formatMinorAmount(minorAmount, currency, locale) {
    const rawCcy = String(currency || state.currency || "GBP").trim().toUpperCase();
    const GM = global.EntiuGlobalMatrix;
    const ccyObj = GM && GM.CURRENCIES && hasKey(GM.CURRENCIES, rawCcy) ? GM.CURRENCIES[rawCcy] : null;
    const locObj = getLocaleMeta(locale || state.locale);
    const isStripeZero = STRIPE_ZERO_DECIMAL.has(rawCcy);
    const major = isStripeZero ? Number(minorAmount || 0) : Number(minorAmount || 0) / 100;
    const isDisplayZero = ccyObj ? Boolean(ccyObj.zeroDec) : isStripeZero;
    const decimals = isDisplayZero && (major % 1 === 0) ? 0 : 2;
    let numTxt;
    try {
      numTxt = new Intl.NumberFormat(locObj.bcp47 || "en-GB", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
      }).format(major);
    } catch {
      numTxt = major.toFixed(decimals);
    }
    if (ccyObj) {
      return ccyObj.pos === "pre" ? `${ccyObj.sym}${numTxt}` : `${numTxt}${ccyObj.sym}`;
    }
    return `${numTxt} ${rawCcy}`;
  }

  function formatDate(dateVal, locale, country, opts) {
    const locObj = getLocaleMeta(locale || state.locale);
    try {
      return new Intl.DateTimeFormat(locObj.bcp47 || "en-GB", opts || { year: "numeric", month: "short", day: "numeric" }).format(new Date(dateVal));
    } catch {
      return String(dateVal);
    }
  }

  function getAddressFormat(country) {
    return getCountryMeta(country || state.country).addressFormat;
  }

  function getPaymentMethods(country, currency) {
    const cm = getCountryMeta(country || state.country);
    if (cm.sanctioned) return [];
    const ccy = String(currency || state.currency || cm.defaultCcy).toUpperCase();
    if (cm.iso2 === "PL" && ccy !== "PLN") {
      return cm.methods.filter(m => m !== "BLIK");
    }
    return cm.methods.slice();
  }

  function getTaxHint(country) {
    return getCountryMeta(country || state.country).taxHint;
  }

  function getStripeCurrencyInfo(currency, country) {
    const GM = global.EntiuGlobalMatrix;
    const currencies = (GM && GM.CURRENCIES) || {};
    const ccy = String(currency || state.currency || "GBP").trim().toUpperCase();
    const cm = getCountryMeta(country || state.country);
    const sanctioned = Boolean(cm.sanctioned || SANCTIONED_COUNTRIES.has(cm.iso2));
    const entry = hasKey(currencies, ccy) ? currencies[ccy] : null;
    const stripeSupported = Boolean(entry && entry.stripeSettlement);
    let driftOk = true;
    if (entry && entry.rate > 0) {
      const expected = 15 * entry.rate;
      const rounded = Math.round(expected);
      driftOk = Math.abs(rounded - expected) / expected <= 0.03;
    }

    const needsLocalFallback = Boolean(cm.localCcy && !hasKey(currencies, cm.localCcy));
    if (sanctioned) {
      return {
        supported: false,
        sanctioned: true,
        displayCurrency: ccy,
        settlementCurrency: "GBP",
        currencyFallbackApplied: true,
        fallbackReason: "sanctions_blocked",
        driftOk,
        notice: tr("reg_sanctions_blocked", { country: cm.name }, `Checkout and domain services are prohibited in ${cm.name} under international sanctions (OFAC/EU/UK).`)
      };
    }

    if (!stripeSupported) {
      const fallbackCcy = cm.defaultCcy && hasKey(currencies, cm.defaultCcy) ? cm.defaultCcy : "USD";
      return {
        supported: false,
        sanctioned: false,
        displayCurrency: ccy,
        settlementCurrency: fallbackCcy,
        currencyFallbackApplied: true,
        fallbackReason: "unsupported_currency",
        driftOk,
        notice: tr("ccy_stripe_fallback_desc", {
          displayCurrency: ccy,
          settlementCurrency: fallbackCcy,
          reason: "Stripe settlement currency"
        }, `Prices are displayed in ${ccy}, while Stripe settles this payment in ${fallbackCcy}.`)
      };
    }

    if (needsLocalFallback && cm.defaultCcy === ccy) {
      return {
        supported: true,
        sanctioned: false,
        displayCurrency: cm.localCcy,
        settlementCurrency: ccy,
        currencyFallbackApplied: true,
        fallbackReason: "local_currency_settled_in_" + ccy,
        driftOk,
        notice: tr("ccy_stripe_fallback_desc", {
          displayCurrency: cm.localCcy,
          settlementCurrency: ccy,
          reason: "Stripe settlement eligibility"
        }, `Local currency ${cm.localCcy} settles via Stripe in ${ccy}.`)
      };
    }

    return {
      supported: true,
      sanctioned: false,
      displayCurrency: ccy,
      settlementCurrency: ccy,
      currencyFallbackApplied: false,
      fallbackReason: null,
      driftOk,
      notice: tr("ccy_stripe_supported", { currency: ccy }, `Stripe Checkout supports ${ccy}.`)
    };
  }

  const ROOT_ONLY_PATH_RE = /^\/(?:legal|templates|assets|css|js|locales|api)\//i;

  function stripLocalePrefix(pathname) {
    const p = String(pathname || "/");
    const m = p.match(/^\/([a-z]{2}(?:-[a-z]{2})?)(\/.*|$)/i);
    if (!m) return p;
    const seg = m[1].toLowerCase();
    const L = global.EntiuLang;
    const isKnown = Boolean(
      hasKey(ROUTE_SLUGS, seg) ||
      (L && L.LOCALE_META && hasKey(L.LOCALE_META, seg)) ||
      (L && L.ALIASES && hasKey(L.ALIASES, seg))
    );
    if (!isKnown) return p;
    return m[2] || "/";
  }

  function getRouteSlugs(code) {
    const norm = normalizeLocale(code);
    return hasKey(ROUTE_SLUGS, norm) ? ROUTE_SLUGS[norm] : ROUTE_SLUGS["en-gb"];
  }

  function detectCurrentRouteInfo() {
    const attr = (document.documentElement.getAttribute("data-entiu-route") || "").trim().toLowerCase();
    const p = (global.location && global.location.pathname) || "/";
    const prodMatch = p.match(/\/(ENTIU-[A-Za-z0-9_-]+\.html)$/i);
    if (attr === "product" || prodMatch) {
      return { route: "product", file: prodMatch ? prodMatch[1] : "" };
    }
    const pathLoc = detectPathLocale();
    if (pathLoc) {
      const slugs = getRouteSlugs(pathLoc.code);
      const rest = stripLocalePrefix(p).replace(/^\/+|\/+$/g, "");
      if (attr === "portal" || rest === slugs.portal || rest === slugs.portal + "/index.html") return { route: "portal", file: "" };
      if (attr === "catalogue" || rest === slugs.catalogue || rest === slugs.catalogue + "/index.html") return { route: "catalogue", file: "" };
      if (attr === "about" || rest === slugs.about || rest === slugs.about + "/index.html") return { route: "about", file: "" };
      if (attr === "help" || rest === slugs.help || rest === slugs.help + "/index.html") return { route: "help", file: "" };
      if (attr === "blog" || rest === slugs.blog || rest === slugs.blog + "/index.html") return { route: "blog", file: "" };
      if (attr === "blog-post" || rest.startsWith(slugs.blog + "/")) {
        const postFile = rest.slice(slugs.blog.length + 1);
        return { route: "blog-post", file: postFile && postFile.endsWith(".html") ? postFile : "" };
      }
      return { route: attr || "home", file: "" };
    }
    if (/\/portal\.html$/i.test(p)) return { route: "portal", file: "" };
    if (/\/(?:marketplace|catalogue)\.html$/i.test(p)) return { route: "catalogue", file: "" };
    if (/\/about\.html$/i.test(p)) return { route: "about", file: "" };
    if (/\/help\.html$/i.test(p)) return { route: "help", file: "" };
    const blogPostM = p.match(/\/blog\/([^/]+\.html)$/i);
    if (blogPostM && blogPostM[1].toLowerCase() !== "index.html") return { route: "blog-post", file: blogPostM[1] };
    if (/\/blog\/(?:index\.html)?$/i.test(p)) return { route: "blog", file: "" };
    return { route: attr || "home", file: "" };
  }

  function buildLocalizedRoutePath(targetLocale, route, file) {
    const norm = normalizeLocale(targetLocale);
    const slugs = getRouteSlugs(norm);
    const base = "/" + norm + "/";
    if (route === "catalogue") return base + slugs.catalogue + "/";
    if (route === "product" && file) return base + slugs.products + "/" + file;
    if (route === "portal") return base + slugs.portal + "/";
    if (route === "about") return base + slugs.about + "/";
    if (route === "help") return base + slugs.help + "/";
    if (route === "blog") return base + slugs.blog + "/";
    if (route === "blog-post" && file) return base + slugs.blog + "/" + file;
    return base;
  }

  function getLocalizedPageUrl(targetLocale) {
    const norm = normalizeLocale(targetLocale);
    let preservedSearch = "";
    try {
      const sp = new URLSearchParams(global.location.search || "");
      sp.delete("lang");
      const qs = sp.toString();
      if (qs) preservedSearch = "?" + qs;
    } catch {}
    const hash = (global.location && global.location.hash) || "";

    const links = document.querySelectorAll('link[rel="alternate"][hreflang]');
    for (let i = 0; i < links.length; i++) {
      const hl = (links[i].getAttribute("hreflang") || "").trim().toLowerCase();
      if (!hl || hl === "x-default") continue;
      if (normalizeLocale(hl) === norm) {
        const href = links[i].getAttribute("href");
        if (href) {
          try {
            const u = new URL(href, global.location.href);
            return u.pathname + (preservedSearch || u.search) + (u.hash || hash);
          } catch {}
        }
      }
    }
    const routeInfo = detectCurrentRouteInfo();
    if (detectPathLocale() || document.documentElement.getAttribute("data-entiu-route")) {
      return buildLocalizedRoutePath(norm, routeInfo.route, routeInfo.file) + preservedSearch + hash;
    }
    try {
      const u = new URL(global.location.href);
      u.searchParams.set("lang", norm);
      return u.pathname + u.search + u.hash;
    } catch {
      return "?lang=" + encodeURIComponent(norm);
    }
  }

  function localizeInternalHref(rawHref, targetLocale) {
    if (!rawHref || rawHref.startsWith("#") || rawHref.startsWith("mailto:") || rawHref.startsWith("http")) return rawHref;
    const pathLoc = detectPathLocale();
    const norm = normalizeLocale(targetLocale || (pathLoc && pathLoc.code) || state.locale);
    if (pathLoc) {
      try {
        const u = new URL(rawHref, global.location.href);
        u.searchParams.delete("lang");
        const qs = u.searchParams.toString();
        const searchStr = qs ? "?" + qs : "";
        const hashStr = u.hash || "";
        const rawNoQuery = rawHref.split(/[?#]/)[0];
        const relRootMatch = !rawNoQuery.startsWith("/") && rawNoQuery.match(/^(?:\.\.?\/)*((?:legal|templates|assets|css|js|locales|api)\/.*)$/i);
        if (relRootMatch) {
          return resolveRootPrefix() + relRootMatch[1] + searchStr + hashStr;
        }
        const p = u.pathname;
        const stripped = stripLocalePrefix(p);
        if (ROOT_ONLY_PATH_RE.test(stripped)) {
          return resolveRootPrefix() + stripped.replace(/^\//, "") + searchStr + hashStr;
        }
        const slugs = getRouteSlugs(norm);
        if (stripped === "/" || stripped === "/index.html") {
          return "/" + norm + "/" + searchStr + hashStr;
        }
        if (/\/(?:marketplace|catalogue)\.html$/i.test(stripped)) {
          return "/" + norm + "/" + slugs.catalogue + "/" + searchStr + hashStr;
        }
        if (/\/portal\.html$/i.test(stripped)) {
          return "/" + norm + "/" + slugs.portal + "/" + searchStr + hashStr;
        }
        if (/\/about\.html$/i.test(stripped)) {
          return "/" + norm + "/" + slugs.about + "/" + searchStr + hashStr;
        }
        if (/\/help\.html$/i.test(stripped)) {
          return "/" + norm + "/" + slugs.help + "/" + searchStr + hashStr;
        }
        const prodM = stripped.match(/\/products\/(ENTIU-[^/]+\.html)$/i);
        if (prodM) {
          return "/" + norm + "/" + slugs.products + "/" + prodM[1] + searchStr + hashStr;
        }
        if (/\/blog\/(?:index\.html)?$/i.test(stripped)) {
          return "/" + norm + "/" + slugs.blog + "/" + searchStr + hashStr;
        }
        const blogM = stripped.match(/\/blog\/([^/]+\.html)$/i);
        if (blogM) {
          return "/" + norm + "/" + slugs.blog + "/" + blogM[1] + searchStr + hashStr;
        }
        return u.pathname + searchStr + hashStr;
      } catch {
        return rawHref;
      }
    }
    try {
      const u = new URL(rawHref, global.location.href);
      u.searchParams.set("lang", norm);
      return u.pathname + u.search + u.hash;
    } catch {
      return rawHref;
    }
  }

  function getCheckoutReturnUrls(targetLocale) {
    const norm = normalizeLocale(targetLocale || state.locale);
    const ccy = state.currency || "GBP";
    const origin = "https://entiu.store";
    return {
      successUrl: `${origin}/${encodeURIComponent(norm)}/?checkout=success&currency=${encodeURIComponent(ccy)}`,
      cancelUrl: `${origin}/${encodeURIComponent(norm)}/?checkout=cancelled&currency=${encodeURIComponent(ccy)}`
    };
  }

  function pushPrefsToAccount() {
    if (!hasActiveAccountSession()) return Promise.resolve(false);
    const payload = {
      country_code: state.country,
      locale: state.locale,
      currency: state.currency
    };
    const run = async () => {
      if (!hasActiveAccountSession()) return false;
      try {
        const res = await fetch(API_BASE + "/api/me", {
          method: "PATCH",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        if (res.status === 401) {
          setAuthHint(false);
          return false;
        }
        return Boolean(res.ok);
      } catch {
        return false;
      }
    };
    const next = _syncQueue.then(run, run);
    _syncQueue = next.catch(() => false);
    return next;
  }

  async function syncFromAccount(user) {
    if (!user || typeof user !== "object") return getState();
    const patch = {};
    const pathLoc = detectPathLocale();
    if (!pathLoc && !state.explicitLocale && typeof user.locale === "string" && user.locale.trim()) {
      patch.locale = normalizeLocale(user.locale);
    }
    if (!state.explicitCurrency && typeof user.currency === "string" && user.currency.trim()) {
      const ccy = user.currency.trim().toUpperCase();
      if (global.EntiuGlobalMatrix && hasKey(global.EntiuGlobalMatrix.CURRENCIES, ccy)) {
        patch.currency = ccy;
      }
    }
    if (!state.explicitCountry && typeof user.country_code === "string" && /^[A-Za-z]{2}$/.test(user.country_code.trim())) {
      patch.country = user.country_code.trim().toUpperCase();
    }
    if (Object.keys(patch).length) {
      saveState(patch);
      if (patch.locale && global.EntiuLang && typeof global.EntiuLang.setLocale === "function") {
        await global.EntiuLang.setLocale(state.locale);
      }
      applyStateToDom();
    }
    return getState();
  }

  function applyStateToDom() {
    const locMeta = getLocaleMeta(state.locale);
    document.documentElement.lang = locMeta.bcp47 || locMeta.code;
    document.documentElement.setAttribute("data-locale", locMeta.code);
    document.documentElement.dir = locMeta.dir || "ltr";
    if (global.EntiuGlobalMatrix && typeof global.EntiuGlobalMatrix.applyPrices === "function") {
      global.EntiuGlobalMatrix.applyPrices();
    }
    if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady()) {
      global.EntiuLang.applyDom(document);
    }
    syncHeaderSelector();
    syncModalControls();
    const modalEl = document.getElementById("entiuRegionModal");
    if (modalEl && modalEl.classList.contains("open")) {
      renderModalBody();
    }
    try {
      if (global.EntiuCart && typeof global.EntiuCart.render === "function") {
        global.EntiuCart.render();
      }
    } catch {}
  }

  function syncExistingUrlParam(paramName, newValue) {
    try {
      const u = new URL(global.location.href);
      if (u.searchParams.has(paramName)) {
        u.searchParams.set(paramName, String(newValue));
        global.history.replaceState(null, "", u.pathname + u.search + u.hash);
      }
    } catch {}
  }

  // --- 4-Axis Independence Controllers ---
  async function setCurrency(code) {
    const GM = global.EntiuGlobalMatrix;
    const raw = String(code || "").trim().toUpperCase();
    if (!GM || !GM.CURRENCIES || !hasKey(GM.CURRENCIES, raw)) return getState();
    saveState({ currency: raw, explicitCurrency: true });
    syncExistingUrlParam("currency", raw);
    applyStateToDom();
    await pushPrefsToAccount();
    return getState();
  }

  async function setLocale(code, options) {
    const opts = options || {};
    const norm = normalizeLocale(code);
    const nextExplicit = opts.explicit !== undefined ? Boolean(opts.explicit) : true;
    const prevTpl = state.templateLocale;
    const patch = { locale: norm, explicitLocale: nextExplicit };
    if (!state.explicitTemplateLocale) {
      patch.templateLocale = norm;
    }
    saveState(patch);
    if (!state.explicitTemplateLocale && state.templateLocale !== prevTpl) {
      global.dispatchEvent(new CustomEvent("entiu:template-locale", { detail: { templateLocale: state.templateLocale } }));
    }

    const onStaticTree = Boolean(detectPathLocale());
    if (opts.navigate !== false) {
      if (onStaticTree || opts.forceNavigate) {
        const target = getLocalizedPageUrl(norm);
        if (target && !target.startsWith("?")) {
          try {
            const probe = await fetch(target, { method: "HEAD" });
            if (probe.ok) {
              await pushPrefsToAccount();
              global.location.href = target;
              return getState();
            }
          } catch {}
        }
      } else {
        syncExistingUrlParam("lang", norm);
      }
    } else if (!onStaticTree) {
      syncExistingUrlParam("lang", norm);
    }

    if (global.EntiuLang && typeof global.EntiuLang.setLocale === "function") {
      await global.EntiuLang.setLocale(norm);
    }
    applyStateToDom();
    await pushPrefsToAccount();
    return getState();
  }

  async function setCountry(iso2, options) {
    const opts = options || {};
    const cm = getCountryMeta(iso2);
    const patch = { country: cm.iso2, region: cm.region, explicitCountry: true };
    const suggestedLang = (cm.languages && cm.languages[0]) ? cm.languages[0] : state.locale;
    const suggestedCcy = cm.defaultCcy || state.currency;

    const isProtectedLocale = Boolean(state.explicitLocale || detectPathLocale());
    const hasManualOther = (isProtectedLocale && suggestedLang !== state.locale) || (state.explicitCurrency && suggestedCcy !== state.currency);

    if (opts.confirmOverwrite && hasManualOther && opts.applySuggestions !== true && opts.applySuggestions !== false) {
      pendingOverwrite = {
        country: cm.iso2,
        countryName: cm.nativeName || cm.name,
        suggestedLocale: suggestedLang,
        suggestedCurrency: suggestedCcy
      };
      saveState(patch);
      syncExistingUrlParam("country", cm.iso2);
      applyStateToDom();
      renderModalBody();
      await pushPrefsToAccount();
      return getState();
    }

    pendingOverwrite = null;
    let localeChanged = false;
    if (opts.applySuggestions !== false) {
      if (opts.applySuggestions === true || (!isProtectedLocale && cm.languages && cm.languages.length)) {
        if (suggestedLang !== state.locale) {
          patch.locale = suggestedLang;
          localeChanged = true;
        }
      }
      if (opts.applySuggestions === true || !state.explicitCurrency) {
        patch.currency = suggestedCcy;
      }
    }

    saveState(patch);
    syncExistingUrlParam("country", cm.iso2);
    if (patch.currency !== undefined) {
      syncExistingUrlParam("currency", state.currency);
    }
    if (localeChanged && opts.applySuggestions !== false) {
      if (detectPathLocale() && (opts.applySuggestions === true || !isProtectedLocale)) {
        await setLocale(suggestedLang, {
          navigate: true,
          explicit: Boolean(opts.applySuggestions === true || state.explicitLocale)
        });
      } else {
        syncExistingUrlParam("lang", state.locale);
        if (global.EntiuLang && typeof global.EntiuLang.setLocale === "function") {
          await global.EntiuLang.setLocale(state.locale);
        }
      }
    }
    applyStateToDom();
    renderModalBody();
    await pushPrefsToAccount();
    return getState();
  }

  function setTemplateLocale(tplCode) {
    const norm = normalizeLocale(tplCode);
    saveState({ templateLocale: norm, explicitTemplateLocale: true });
    syncExistingUrlParam("tpl_lang", norm);
    global.dispatchEvent(new CustomEvent("entiu:template-locale", { detail: { templateLocale: norm } }));
    applyStateToDom();
    return getState();
  }

  // --- Scoped CSS Injection ---
  function injectStyles() {
    if (document.getElementById("entiu-region-styles")) return;
    const st = document.createElement("style");
    st.id = "entiu-region-styles";
    st.textContent = `
      .er-flag-btn { display:inline-flex; align-items:center; gap:6px; padding:5px 10px; border-radius:9999px; border:1px solid #e4e4e7; background:#fafafa; color:#18181b; font-size:12px; font-weight:700; cursor:pointer; max-width:100%; min-width:0; white-space:nowrap; transition:border-color .15s, background .15s; line-height:1.2; }
      .er-flag-btn:hover { border-color:#18181b; background:#ffffff; }
      .er-flag { font-size:15px; line-height:1; flex-shrink:0; }
      .er-flag-iso { font-size:10px; font-weight:800; letter-spacing:.03em; color:#52525b; flex-shrink:0; }
      .er-flag-label { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:118px; }
      .er-flag-sep { color:#d4d4d8; flex-shrink:0; }
      .er-flag-ccy { font-weight:800; color:#090b10; flex-shrink:0; direction:ltr; unicode-bidi:isolate; }
      .er-flag-caret { font-size:10px; color:#71717a; flex-shrink:0; }
      @media (max-width:479px) {
        .er-flag-label { display:none; }
        .er-flag-btn { padding:5px 8px; gap:4px; font-size:11px; }
      }

      .er-geo-banner { position:fixed; top:66px; left:50%; transform:translateX(-50%); z-index:88; box-sizing:border-box; width:calc(100% - 24px); max-width:720px; max-height:calc(100vh - 82px); overflow-y:auto; background:#090b10; color:#ffffff; border:1px solid rgba(52,211,153,0.42); border-radius:18px; padding:14px 16px; box-shadow:0 22px 54px rgba(0,0,0,0.38); font-family:'Inter',system-ui,sans-serif; font-size:12px; }
      .er-geo-row { display:flex; flex-direction:column; align-items:stretch; gap:10px; }
      .er-geo-text { width:100%; min-width:0; overflow-wrap:anywhere; }
      .er-geo-kicker { font-size:10px; font-weight:800; letter-spacing:.08em; text-transform:uppercase; color:#34d399; }
      .er-geo-title { font-size:13px; font-weight:800; color:#ffffff; margin-top:2px; }
      .er-geo-desc { font-size:11px; color:#d4d4d8; margin-top:2px; line-height:1.45; }
      .er-geo-actions { display:flex; flex-wrap:wrap; align-items:center; gap:8px; width:100%; }
      .er-geo-btn-primary { background:#34d399; color:#090b10; border:none; border-radius:9999px; padding:7px 14px; font-size:11px; font-weight:800; cursor:pointer; max-width:100%; text-align:center; line-height:1.25; }
      .er-geo-btn-primary:hover { background:#6ee7b7; }
      .er-geo-btn-ghost { background:rgba(255,255,255,0.08); color:#ffffff; border:1px solid rgba(255,255,255,0.2); border-radius:9999px; padding:7px 12px; font-size:11px; font-weight:700; cursor:pointer; max-width:100%; text-align:center; line-height:1.25; }
      .er-geo-btn-ghost:hover { background:rgba(255,255,255,0.16); }
      .er-geo-close { background:transparent; color:#a1a1aa; border:none; font-size:14px; cursor:pointer; padding:4px 8px; margin-inline-start:auto; flex-shrink:0; }

      .er-modal-backdrop { position:fixed; inset:0; z-index:92; background:rgba(9,11,16,0.62); backdrop-filter:blur(4px); display:none; align-items:center; justify-content:center; padding:12px; }
      .er-modal-backdrop.open { display:flex; }
      .er-modal { width:100%; max-width:940px; max-height:90vh; display:flex; flex-direction:column; background:#ffffff; color:#111113; border-radius:22px; border:1px solid #e4e4e7; box-shadow:0 30px 80px rgba(0,0,0,0.32); overflow:hidden; font-family:'Inter',system-ui,sans-serif; }
      .er-modal-head { display:flex; align-items:flex-start; justify-content:space-between; gap:12px; padding:18px 20px; border-bottom:1px solid #e4e4e7; background:#fafafa; }
      .er-modal-title { font-size:18px; font-weight:800; color:#090b10; margin:0; }
      .er-modal-sub { font-size:12px; color:#52525b; margin:4px 0 0; line-height:1.45; }
      .er-modal-close { border-radius:9999px; border:1px solid #d4d4d8; background:#fff; color:#3f3f46; padding:6px 11px; font-size:12px; font-weight:700; cursor:pointer; flex-shrink:0; }
      .er-modal-close:hover { border-color:#090b10; color:#090b10; }
      .er-modal-body { overflow-y:auto; padding:16px 20px 20px; display:flex; flex-direction:column; gap:14px; }
      .er-modal-body > * { flex-shrink:0; }
      .er-axes { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; background:#f4f4f5; border:1px solid #e4e4e7; border-radius:16px; padding:12px; margin-bottom:14px; }
      @media (max-width:767px) { .er-axes { grid-template-columns:repeat(2,minmax(0,1fr)); } }
      @media (max-width:479px) { .er-axes { grid-template-columns:1fr; } }
      .er-axis-label { display:block; font-size:10px; font-weight:800; text-transform:uppercase; letter-spacing:.05em; color:#52525b; margin-bottom:4px; }
      .er-select { width:100%; border-radius:10px; border:1px solid #d4d4d8; background:#ffffff; color:#090b10; padding:7px 10px; font-size:12px; font-weight:600; }
      .er-country-pill { display:flex; align-items:center; gap:6px; border-radius:10px; border:1px solid #d4d4d8; background:#ffffff; padding:6px 10px; font-size:12px; font-weight:700; color:#090b10; min-height:34px; }
      .er-notice { border-radius:12px; padding:10px 12px; font-size:11px; line-height:1.45; margin-bottom:12px; }
      .er-notice-warn { background:#fffbeb; border:1px solid #fcd34d; color:#78350f; }
      .er-notice-danger { background:#fff1f2; border:1px solid #fecdd3; color:#881337; }
      .er-notice-info { background:#ecfdf5; border:1px solid #a7f3d0; color:#064e3b; }
      .er-search-row { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:10px; }
      .er-search { flex:1; min-width:200px; border-radius:9999px; border:1px solid #d4d4d8; padding:8px 14px; font-size:12px; color:#090b10; }
      .er-tabs { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:14px; }
      .er-tab { border-radius:9999px; border:1px solid #e4e4e7; background:#fff; color:#3f3f46; padding:5px 11px; font-size:11px; font-weight:700; cursor:pointer; }
      .er-tab.active { background:#090b10; color:#fff; border-color:#090b10; }
      .er-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; }
      @media (max-width:767px) { .er-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
      @media (max-width:519px) { .er-grid { grid-template-columns:1fr; } }
      .er-card { border:1px solid #e4e4e7; border-radius:14px; padding:11px 12px; background:#fff; text-align:left; cursor:pointer; transition:border-color .15s, box-shadow .15s; display:flex; flex-direction:column; gap:6px; min-width:0; }
      .er-card:hover { border-color:#090b10; box-shadow:0 6px 18px rgba(0,0,0,0.06); }
      .er-card.selected { border-color:#10b981; background:#f0fdf4; }
      .er-card.blocked { background:#fff1f2; border-color:#fecdd3; cursor:not-allowed; opacity:0.86; }
      .er-card.blocked:hover { border-color:#fecdd3; box-shadow:none; }
      .er-card-top { display:flex; align-items:center; justify-content:space-between; gap:8px; }
      .er-card-name { font-size:12px; font-weight:800; color:#090b10; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
      .er-badge { display:inline-block; border-radius:9999px; padding:2px 7px; font-size:10px; font-weight:800; }
      .er-badge-active { background:#d1fae5; color:#065f46; }
      .er-badge-display_only { background:#fef3c7; color:#92400e; }
      .er-badge-unverified { background:#f4f4f5; color:#3f3f46; }
      .er-badge-blocked { background:#ffe4e6; color:#9f1239; }
      .er-chips { display:flex; flex-wrap:wrap; gap:4px; align-items:center; }
      .er-chip { border:1px solid #d4d4d8; background:#fafafa; color:#18181b; border-radius:6px; padding:2px 6px; font-size:10px; font-weight:700; cursor:pointer; }
      .er-chip:hover { border-color:#090b10; background:#090b10; color:#fff; }
      .er-meta-box { margin-top:14px; border:1px solid #e4e4e7; border-radius:14px; padding:12px; background:#fafafa; font-size:11px; color:#3f3f46; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; }
      @media (max-width:639px) { .er-meta-box { grid-template-columns:1fr; } }
      html[dir="rtl"] .er-card, html[dir="rtl"] .er-modal-head, html[dir="rtl"] .er-modal-body, html[dir="rtl"] .er-geo-banner { direction:rtl; text-align:right; }
      html[dir="rtl"] .er-flag-iso, html[dir="rtl"] .er-flag-ccy { direction:ltr; unicode-bidi:isolate; }
    `;
    document.head.appendChild(st);
  }

  // --- Header Flag Button (#entiuFlagBtn inside #globalMatrixSlot) ---
  function getFlagBtnContent() {
    const cm = getCountryMeta(state.country);
    const locMeta = getLocaleMeta(state.locale);
    const shortLang = String(locMeta.name || state.locale).split("(")[0].trim();
    return `<span class="er-flag" aria-hidden="true">${cm.flag}</span>` +
      `<span class="er-flag-iso">${escHtml(cm.iso2)}</span>` +
      `<span class="er-flag-label">${escHtml(shortLang)}</span>` +
      `<span class="er-flag-sep" aria-hidden="true">|</span>` +
      `<span class="er-flag-ccy ltr-keep">${escHtml(state.currency)}</span>` +
      `<span class="er-flag-caret" aria-hidden="true">▾</span>`;
  }

  function mountHeaderSelector(target) {
    injectStyles();
    const slot = typeof target === "string"
      ? document.getElementById(target)
      : (target || document.getElementById("globalMatrixSlot"));
    if (!slot) return false;
    slot.innerHTML = `<button id="entiuFlagBtn" type="button" class="er-flag-btn" aria-haspopup="dialog" aria-expanded="false" aria-controls="entiuRegionModal" aria-label="${escHtml(tr("reg_btn_aria", null, "Select country, language, and currency"))}">${getFlagBtnContent()}</button>`;
    const btn = document.getElementById("entiuFlagBtn");
    if (btn) {
      btn.addEventListener("click", () => openModal("country"));
    }
    return true;
  }

  function syncHeaderSelector() {
    const btn = document.getElementById("entiuFlagBtn");
    if (btn) {
      btn.innerHTML = getFlagBtnContent();
      btn.setAttribute("aria-label", tr("reg_btn_aria", null, "Select country, language, and currency"));
    }
  }

  // --- 7-Region Searchable Modal ---
  function ensureModal() {
    injectStyles();
    let bd = document.getElementById("entiuRegionModal");
    if (bd) return bd;
    bd = document.createElement("div");
    bd.id = "entiuRegionModal";
    bd.className = "er-modal-backdrop";
    bd.setAttribute("role", "dialog");
    bd.setAttribute("aria-modal", "true");
    bd.setAttribute("aria-labelledby", "erModalTitle");
    bd.addEventListener("click", (e) => { if (e.target === bd) closeModal(); });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && bd.classList.contains("open")) closeModal();
    });
    document.body.appendChild(bd);
    return bd;
  }

  function getStatusLabel(status) {
    if (status === "active" || status === "active_restricted_regions") return tr("reg_status_active", null, "Verified Market");
    if (status === "display_only") return tr("reg_status_display_only", null, "Display Currency / International Cards");
    if (status === "blocked") return tr("reg_status_blocked", null, "Sanctioned / Unavailable");
    return tr("reg_status_unverified", null, "Availability Pending Verification");
  }

  function syncModalControls() {
    const locSel = document.getElementById("erLocaleSelect");
    const ccySel = document.getElementById("erCurrencySelect");
    const tplSel = document.getElementById("erTemplateLocaleSelect");
    if (locSel && locSel.value !== state.locale) locSel.value = state.locale;
    if (ccySel && ccySel.value !== state.currency) ccySel.value = state.currency;
    if (tplSel && tplSel.value !== state.templateLocale) tplSel.value = state.templateLocale;
  }

  function renderModalBody() {
    const bd = ensureModal();
    const cm = getCountryMeta(state.country);
    const GM = global.EntiuGlobalMatrix;
    const locales = (GM && GM.LOCALES) || [];
    const currencies = Object.keys((GM && GM.CURRENCIES) || { GBP: 1 });
    const stripeInfo = getStripeCurrencyInfo(state.currency, state.country);

    const q = modalSearchQuery.trim().toLowerCase();
    const filteredCountries = COUNTRIES.filter(c => {
      if (activeRegionFilter !== "all" && c.region !== activeRegionFilter) return false;
      if (!q) return true;
      const hay = `${c.iso2} ${c.name} ${c.nativeName} ${c.defaultCcy} ${c.localCcy} ${c.languages.join(" ")}`.toLowerCase();
      return hay.includes(q);
    });

    const overwriteHtml = pendingOverwrite ? `
      <div class="er-notice er-notice-warn" id="erOverwritePrompt">
        <div style="font-weight:800;margin-bottom:6px;">${escHtml(tr("reg_overwrite_warn", {
          locale: state.locale.toUpperCase(),
          currency: state.currency,
          suggestedLocale: pendingOverwrite.suggestedLocale.toUpperCase(),
          suggestedCurrency: pendingOverwrite.suggestedCurrency,
          country: pendingOverwrite.countryName
        }, `You have manually chosen ${state.locale} / ${state.currency}. Switch to ${pendingOverwrite.suggestedLocale} / ${pendingOverwrite.suggestedCurrency} for ${pendingOverwrite.countryName}?`))}</div>
        <div style="display:flex;flex-wrap:wrap;gap:8px;">
          <button type="button" id="erOverwriteApply" style="background:#090b10;color:#fff;border:none;border-radius:9999px;padding:5px 12px;font-size:11px;font-weight:700;cursor:pointer;">${escHtml(tr("reg_overwrite_confirm", { country: pendingOverwrite.countryName }, `Update to ${pendingOverwrite.countryName} defaults`))}</button>
          <button type="button" id="erOverwriteKeep" style="background:#fff;color:#18181b;border:1px solid #d4d4d8;border-radius:9999px;padding:5px 12px;font-size:11px;font-weight:700;cursor:pointer;">${escHtml(tr("reg_overwrite_cancel", null, "Keep my selection"))}</button>
        </div>
      </div>` : "";

    let countryNoticeHtml = "";
    if (cm.sanctioned) {
      countryNoticeHtml = `<div class="er-notice er-notice-danger">${escHtml(tr("reg_sanctions_blocked", { country: cm.name }, stripeInfo.notice))}</div>`;
    } else if (cm.iso2 === "UA") {
      countryNoticeHtml = `<div class="er-notice er-notice-warn">${escHtml(tr("reg_ua_restricted_note", null, "Service unavailable in sanctioned regions (Crimea, Donetsk, Luhansk)."))}</div>`;
    } else if (cm.status === "display_only") {
      countryNoticeHtml = `<div class="er-notice er-notice-warn">${escHtml(tr("reg_display_only_notice", { currency: state.currency }, `Prices shown in ${state.currency}. Checkout availability and local methods depend on Stripe settlement eligibility.`))}</div>`;
    } else if (cm.status === "unverified") {
      countryNoticeHtml = `<div class="er-notice er-notice-warn">${escHtml(tr("reg_unverified_notice", { country: cm.name }, `Availability for ${cm.name} has not been pre-verified; international card eligibility is confirmed at Stripe Checkout.`))}</div>`;
    } else if (stripeInfo.currencyFallbackApplied) {
      countryNoticeHtml = `<div class="er-notice er-notice-warn"><strong>${escHtml(tr("ccy_stripe_fallback_title", null, "Settlement Currency Notice"))}:</strong> ${escHtml(stripeInfo.notice)}</div>`;
    }

    const regionPillsHtml = `<button type="button" class="er-tab ${activeRegionFilter === "all" ? "active" : ""}" data-region="all">${escHtml(tr("reg_all_regions", null, "All 7 Regions"))} (${COUNTRIES.length})</button>` +
      REGIONS.map(r => {
        const cnt = COUNTRIES.filter(c => c.region === r.id).length;
        return `<button type="button" class="er-tab ${activeRegionFilter === r.id ? "active" : ""}" data-region="${r.id}">${escHtml(tr(r.key, null, r.fallback))} (${cnt})</button>`;
      }).join("");

    const cardsHtml = filteredCountries.length
      ? filteredCountries.map(c => {
          const isSel = c.iso2 === cm.iso2;
          const isBlocked = c.status === "blocked" || Boolean(c.sanctioned);
          const badgeCls = isBlocked ? "er-badge-blocked" : (c.status === "display_only" ? "er-badge-display_only" : (c.status === "unverified" ? "er-badge-unverified" : "er-badge-active"));
          const langChips = c.languages.map(lc => `<span class="er-chip" data-country-lang="${c.iso2}:${lc}">${escHtml(lc.toUpperCase())}</span>`).join("");
          return `
            <div class="er-card ${isSel ? "selected" : ""} ${isBlocked ? "blocked" : ""}" data-country="${c.iso2}" data-available="${isBlocked ? "false" : "true"}" ${isBlocked ? 'aria-disabled="true"' : ""} role="button" tabindex="0">
              <div class="er-card-top">
                <span class="er-card-name">${c.flag} ${escHtml(c.nativeName)}${c.nativeName !== c.name ? ` (${escHtml(c.name)})` : ""}</span>
                <span class="ltr-keep" style="font-size:10px;font-weight:800;color:#71717a;">${escHtml(c.iso2)} · ${escHtml(c.defaultCcy)}</span>
              </div>
              <div class="er-chips">
                <span class="er-badge ${badgeCls}">${escHtml(getStatusLabel(c.status))}</span>
                ${langChips}
              </div>
            </div>`;
        }).join("")
      : `<div style="grid-column:1/-1;padding:24px;text-align:center;font-size:12px;color:#52525b;">${escHtml(tr("reg_no_results", null, "No countries match your search."))}</div>`;

    const methods = getPaymentMethods(cm.iso2, state.currency);
    const addrFmt = getAddressFormat(cm.iso2);

    bd.innerHTML = `
      <div class="er-modal" dir="${escHtml(getLocaleMeta(state.locale).dir || "ltr")}">
        <div class="er-modal-head">
          <div>
            <h2 id="erModalTitle" class="er-modal-title">${escHtml(tr("reg_modal_title", null, "Region, Language & Currency"))}</h2>
            <p class="er-modal-sub">${escHtml(tr("reg_modal_sub", null, "Choose your country, store language, display currency, and purchased website language independently."))}</p>
          </div>
          <button type="button" id="erModalCloseBtn" class="er-modal-close" aria-label="${escHtml(tr("reg_modal_close", null, "Close"))}">✕</button>
        </div>
        <div class="er-modal-body">
          <div class="er-axes">
            <div>
              <span class="er-axis-label">${escHtml(tr("reg_axis_country", null, "Country"))}</span>
              <div class="er-country-pill">${cm.flag} <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escHtml(cm.nativeName)}</span> <span class="ltr-keep" style="color:#71717a;font-size:10px;">(${escHtml(cm.iso2)})</span></div>
            </div>
            <div>
              <label for="erLocaleSelect" class="er-axis-label">${escHtml(tr("reg_axis_lang", null, "Store Language"))}</label>
              <select id="erLocaleSelect" class="er-select">
                ${locales.map(l => `<option value="${escHtml(l.code)}" ${l.code === state.locale ? "selected" : ""}>${escHtml(l.name)}</option>`).join("")}
              </select>
            </div>
            <div>
              <label for="erCurrencySelect" class="er-axis-label">${escHtml(tr("reg_axis_ccy", null, "Display Currency"))}</label>
              <select id="erCurrencySelect" class="er-select">
                ${currencies.map(c => `<option value="${escHtml(c)}" ${c === state.currency ? "selected" : ""}>${escHtml(c)}</option>`).join("")}
              </select>
            </div>
            <div>
              <label for="erTemplateLocaleSelect" class="er-axis-label">${escHtml(tr("reg_axis_tpl_lang", null, "Purchased Website Language"))}</label>
              <select id="erTemplateLocaleSelect" class="er-select" title="${escHtml(tr("reg_axis_tpl_hint", null, "Language of your Live Demo and delivered ZIP/Turnkey site."))}">
                ${locales.map(l => `<option value="${escHtml(l.code)}" ${l.code === state.templateLocale ? "selected" : ""}>${escHtml(l.name)}</option>`).join("")}
              </select>
            </div>
          </div>

          ${overwriteHtml}
          ${countryNoticeHtml}

          <div class="er-search-row">
            <input id="erCountrySearch" type="search" class="er-search" value="${escHtml(modalSearchQuery)}" placeholder="${escHtml(tr("reg_search_ph", null, "Search country, code, or language..."))}" />
          </div>

          <div class="er-tabs" id="erRegionTabs">${regionPillsHtml}</div>

          <div class="er-grid" id="erCountryGrid">${cardsHtml}</div>

          <div class="er-meta-box">
            <div><strong>${escHtml(tr("reg_payment_methods", null, "Payment methods"))}:</strong><br/>${methods.length ? escHtml(methods.join(", ")) : escHtml(tr("reg_status_blocked", null, "Sanctioned / Unavailable"))}</div>
            <div><strong>${escHtml(tr("reg_tax_hint", null, "Tax / VAT note"))}:</strong><br/>${escHtml(cm.taxHint)}</div>
            <div><strong>${escHtml(tr("reg_address_format", null, "Address format"))}:</strong><br/><span class="ltr-keep">${escHtml(addrFmt.order.join(", "))}${addrFmt.postalExample ? ` (${escHtml(addrFmt.postalExample)})` : ""}</span></div>
          </div>
        </div>
      </div>`;

    document.getElementById("erModalCloseBtn")?.addEventListener("click", closeModal);
    document.getElementById("erLocaleSelect")?.addEventListener("change", (e) => {
      setLocale(e.target.value, { navigate: true });
    });
    document.getElementById("erCurrencySelect")?.addEventListener("change", (e) => {
      setCurrency(e.target.value);
    });
    document.getElementById("erTemplateLocaleSelect")?.addEventListener("change", (e) => {
      setTemplateLocale(e.target.value);
    });

    const searchInp = document.getElementById("erCountrySearch");
    if (searchInp) {
      searchInp.addEventListener("input", (e) => {
        modalSearchQuery = e.target.value;
        const pos = e.target.selectionStart;
        renderModalBody();
        const nextInp = document.getElementById("erCountrySearch");
        if (nextInp) {
          nextInp.focus();
          try { nextInp.setSelectionRange(pos, pos); } catch {}
        }
      });
    }

    document.getElementById("erOverwriteApply")?.addEventListener("click", () => {
      if (pendingOverwrite) {
        setCountry(pendingOverwrite.country, { applySuggestions: true });
      }
    });
    document.getElementById("erOverwriteKeep")?.addEventListener("click", () => {
      pendingOverwrite = null;
      renderModalBody();
    });

    bd.querySelectorAll("[data-region]").forEach(btn => {
      btn.addEventListener("click", () => {
        activeRegionFilter = btn.getAttribute("data-region") || "all";
        renderModalBody();
      });
    });

    bd.querySelectorAll("[data-country]").forEach(card => {
      const handler = (ev) => {
        if (card.getAttribute("aria-disabled") === "true" || card.getAttribute("data-available") === "false") {
          return;
        }
        const chip = ev.target && ev.target.closest ? ev.target.closest("[data-country-lang]") : null;
        if (chip) {
          ev.stopPropagation();
          pendingOverwrite = null;
          const parts = chip.getAttribute("data-country-lang").split(":");
          const cCode = parts[0];
          const lCode = parts[1];
          const targetCountry = getCountryMeta(cCode);
          const patch = { country: targetCountry.iso2, region: targetCountry.region, explicitCountry: true };
          if (!state.explicitCurrency) patch.currency = targetCountry.defaultCcy;
          saveState(patch);
          Promise.resolve(setLocale(lCode, { navigate: true })).then(() => {
            if (document.getElementById("entiuRegionModal")?.classList.contains("open")) {
              renderModalBody();
            }
          });
          return;
        }
        const iso = card.getAttribute("data-country");
        setCountry(iso, { confirmOverwrite: true });
      };
      card.addEventListener("click", handler);
      card.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          handler(ev);
        }
      });
    });
  }

  function openModal(tab) {
    if (tab) activeModalTab = tab;
    _lastFocusedEl = document.activeElement;
    renderModalBody();
    const bd = ensureModal();
    bd.classList.add("open");
    const flagBtn = document.getElementById("entiuFlagBtn");
    if (flagBtn) flagBtn.setAttribute("aria-expanded", "true");
    document.getElementById("erCountrySearch")?.focus();
  }

  function closeModal() {
    pendingOverwrite = null;
    const bd = document.getElementById("entiuRegionModal");
    if (bd) bd.classList.remove("open");
    const flagBtn = document.getElementById("entiuFlagBtn");
    if (flagBtn) flagBtn.setAttribute("aria-expanded", "false");
    if (_lastFocusedEl && typeof _lastFocusedEl.focus === "function") {
      try { _lastFocusedEl.focus(); } catch {}
    }
  }

  // --- First-Entry Non-Invasive Geo Banner on `/` ---
  let _geoBannerResizeObserver = null;
  let _geoBannerListenersBound = false;

  function isRootLandingPage() {
    const p = (global.location && global.location.pathname) || "/";
    return /^\/(?:index\.html)?$/i.test(p);
  }

  function positionGeoBanner() {
    const el = document.getElementById("entiuGeoBanner");
    if (!el || !el.isConnected) return;
    const hdr = document.querySelector("header");
    let topPx = 66;
    if (hdr) {
      const rect = hdr.getBoundingClientRect();
      if (rect && rect.height > 0 && rect.bottom > 0) {
        topPx = Math.max(66, Math.ceil(rect.bottom + 8));
      }
    }
    el.style.top = topPx + "px";
    el.style.maxHeight = "calc(100vh - " + (topPx + 16) + "px)";
    el.style.overflowY = "auto";
  }

  function unbindGeoBannerPositioning() {
    if (_geoBannerListenersBound) {
      global.removeEventListener("resize", positionGeoBanner);
      global.removeEventListener("scroll", positionGeoBanner);
      global.removeEventListener("entiu:lang", positionGeoBanner);
      global.removeEventListener("entiu:prefs", positionGeoBanner);
      _geoBannerListenersBound = false;
    }
    if (_geoBannerResizeObserver) {
      try { _geoBannerResizeObserver.disconnect(); } catch {}
      _geoBannerResizeObserver = null;
    }
  }

  function bindGeoBannerPositioning() {
    if (!_geoBannerListenersBound) {
      global.addEventListener("resize", positionGeoBanner, { passive: true });
      global.addEventListener("scroll", positionGeoBanner, { passive: true });
      global.addEventListener("entiu:lang", positionGeoBanner);
      global.addEventListener("entiu:prefs", positionGeoBanner);
      _geoBannerListenersBound = true;
    }
    const hdr = document.querySelector("header");
    if (hdr && typeof global.ResizeObserver === "function" && !_geoBannerResizeObserver) {
      _geoBannerResizeObserver = new global.ResizeObserver(() => positionGeoBanner());
      _geoBannerResizeObserver.observe(hdr);
    }
  }

  function dismissGeoBanner() {
    const el = document.getElementById("entiuGeoBanner");
    if (el) el.remove();
    unbindGeoBannerPositioning();
    saveState({ bannerDismissed: true, bannerDismissedAt: Date.now() }, { silent: true });
  }

  function renderGeoBanner(geo) {
    if (!geo || !isRootLandingPage()) return;
    if (state.bannerDismissed || state.explicitLocale || state.explicitCountry) return;
    const cm = getCountryMeta(geo.country);
    const browserLang = detectNavigatorLocale() || "en-gb";
    const suggestedLoc = normalizeLocale(geo.suggestedLocale || (cm.languages && cm.languages[0]) || browserLang);
    const suggestedCcy = (geo.suggestedCurrency && global.EntiuGlobalMatrix && hasKey(global.EntiuGlobalMatrix.CURRENCIES, geo.suggestedCurrency))
      ? geo.suggestedCurrency
      : cm.defaultCcy;

    injectStyles();
    let el = document.getElementById("entiuGeoBanner");
    if (!el) {
      el = document.createElement("aside");
      el.id = "entiuGeoBanner";
      el.className = "er-geo-banner";
      el.setAttribute("role", "region");
      el.setAttribute("aria-label", tr("geo_banner_kicker", null, "Suggested Regional Experience"));
      document.body.appendChild(el);
    }

    const locMeta = getLocaleMeta(suggestedLoc);
    const browserLocMeta = getLocaleMeta(browserLang);
    const isSanctioned = Boolean(geo.sanctioned || cm.sanctioned || SANCTIONED_COUNTRIES.has(cm.iso2));
    const isVpnMismatch = !isSanctioned && browserLang && browserLang !== suggestedLoc;

    if (isSanctioned) {
      el.innerHTML = `
        <div class="er-geo-row">
          <div class="er-geo-text">
            <div class="er-geo-kicker">${escHtml(tr("geo_banner_kicker", null, "Regional Notice"))}</div>
            <div class="er-geo-title">${cm.flag} ${escHtml(tr("geo_banner_sanctioned", { country: cm.nativeName }, `Detected location (${cm.name}) is subject to sanctions restrictions; checkout is disabled for that jurisdiction.`))}</div>
          </div>
          <div class="er-geo-actions">
            <button type="button" class="er-geo-btn-ghost" id="erGeoChooseBtn">${escHtml(tr("geo_banner_change", null, "Choose Country / Language"))}</button>
            <button type="button" class="er-geo-close" id="erGeoDismissBtn" aria-label="${escHtml(tr("geo_banner_dismiss", null, "Dismiss"))}">✕</button>
          </div>
        </div>`;
    } else {
      const vpnBtnHtml = isVpnMismatch
        ? `<button type="button" class="er-geo-btn-primary" id="erGeoBrowserLangBtn">${escHtml(tr("geo_banner_go", { language: browserLocMeta.name, currency: suggestedCcy }, `Go to ${browserLocMeta.name} (${suggestedCcy})`))}</button>`
        : "";
      const primaryCls = isVpnMismatch ? "er-geo-btn-ghost" : "er-geo-btn-primary";
      el.innerHTML = `
        <div class="er-geo-row">
          <div class="er-geo-text">
            <div class="er-geo-kicker">${escHtml(tr("geo_banner_kicker", null, "Suggested Regional Experience"))}</div>
            <div class="er-geo-title">${cm.flag} ${escHtml(tr("geo_banner_title", { country: cm.nativeName }, `Welcome! Looks like you are visiting from ${cm.nativeName}.`))}</div>
            <div class="er-geo-desc">${escHtml(tr("geo_banner_desc", { language: locMeta.name, currency: suggestedCcy }, `Suggested settings: ${locMeta.name} · ${suggestedCcy}. Switch to the local storefront or choose another region.`))}</div>
          </div>
          <div class="er-geo-actions">
            ${vpnBtnHtml}
            <button type="button" class="${primaryCls}" id="erGeoGoBtn">${escHtml(tr("geo_banner_go", { language: locMeta.name, currency: suggestedCcy }, `Go to ${locMeta.name} (${suggestedCcy})`))}</button>
            <button type="button" class="er-geo-btn-ghost" id="erGeoChooseBtn">${escHtml(tr("geo_banner_change", null, "Choose Country / Language"))}</button>
            <button type="button" class="er-geo-btn-ghost" id="erGeoStayBtn">${escHtml(tr("geo_banner_stay", null, "Stay here"))}</button>
            <button type="button" class="er-geo-close" id="erGeoDismissBtn" aria-label="${escHtml(tr("geo_banner_dismiss", null, "Dismiss"))}">✕</button>
          </div>
        </div>`;
    }

    document.getElementById("erGeoGoBtn")?.addEventListener("click", async () => {
      dismissGeoBanner();
      saveState({
        country: cm.iso2,
        region: cm.region,
        currency: state.explicitCurrency ? state.currency : suggestedCcy,
        explicitCountry: true
      });
      await setLocale(suggestedLoc, { navigate: true, forceNavigate: true });
    });

    document.getElementById("erGeoBrowserLangBtn")?.addEventListener("click", async () => {
      dismissGeoBanner();
      saveState({
        country: cm.iso2,
        region: cm.region,
        currency: state.explicitCurrency ? state.currency : suggestedCcy,
        explicitCountry: true
      });
      await setLocale(browserLang, { navigate: true, forceNavigate: true });
    });

    document.getElementById("erGeoChooseBtn")?.addEventListener("click", () => {
      dismissGeoBanner();
      openModal("country");
    });

    document.getElementById("erGeoStayBtn")?.addEventListener("click", dismissGeoBanner);
    document.getElementById("erGeoDismissBtn")?.addEventListener("click", dismissGeoBanner);

    bindGeoBannerPositioning();
    positionGeoBanner();
    if (typeof global.requestAnimationFrame === "function") {
      global.requestAnimationFrame(() => positionGeoBanner());
    }
    if (document.fonts && document.fonts.ready && typeof document.fonts.ready.then === "function") {
      document.fonts.ready.then(() => positionGeoBanner()).catch(() => {});
    }
  }

  async function detectAndShowGeoBanner() {
    if (!isRootLandingPage()) return;
    if (state.bannerDismissed || state.explicitLocale || state.explicitCountry) return;
    try {
      const sp = new URLSearchParams(global.location.search);
      if (sp.has("lang") || sp.has("currency")) return;
    } catch {}

    let geo = null;
    try {
      const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
      const timer = ctrl ? setTimeout(() => ctrl.abort(), 2500) : null;
      const res = await fetch(API_BASE + "/api/geo", {
        method: "GET",
        signal: ctrl ? ctrl.signal : undefined
      });
      if (timer) clearTimeout(timer);
      if (res.ok) geo = await res.json();
    } catch {}

    if (!geo || !geo.country) {
      const navLoc = detectNavigatorLocale();
      const fallbackIso = (navLoc && hasKey(LOCALE_TO_COUNTRY, navLoc) ? LOCALE_TO_COUNTRY[navLoc] : null) || "GB";
      const cm = getCountryMeta(fallbackIso);
      geo = {
        ok: true,
        country: cm.iso2,
        region: cm.region,
        suggestedLocale: navLoc || (cm.languages && cm.languages[0]) || "en-gb",
        suggestedCurrency: cm.defaultCcy,
        sanctioned: Boolean(cm.sanctioned),
        source: "navigator"
      };
    }
    const latestStored = loadStoredPrefs();
    if (latestStored) {
      state = Object.assign({}, state, latestStored);
    }
    saveState({ geoDetected: geo }, { silent: true });
    if (state.bannerDismissed || state.explicitLocale || state.explicitCountry) return;
    renderGeoBanner(geo);
  }

  // --- Boot Sequence (Single Source of Truth) ---
  async function boot() {
    const stored = loadStoredPrefs() || {};
    const pathLoc = detectPathLocale();
    let urlLang = null;
    let urlCcy = null;
    let urlTplLang = null;
    let urlCountry = null;
    try {
      const sp = new URLSearchParams(global.location.search);
      urlLang = sp.get("lang");
      urlCcy = sp.get("currency");
      urlTplLang = sp.get("tpl_lang");
      urlCountry = sp.get("country");
    } catch {}

    const navLoc = detectNavigatorLocale();
    const resolvedLocale = pathLoc
      ? pathLoc.code
      : (urlLang ? normalizeLocale(urlLang)
        : (stored.locale ? normalizeLocale(stored.locale)
          : (navLoc || "en-gb")));

    const GM = global.EntiuGlobalMatrix;
    const ccyMap = (GM && GM.CURRENCIES) || {};
    const upperUrlCcy = urlCcy ? urlCcy.toUpperCase() : "";
    const hasUrlCountry = Boolean(urlCountry && /^[A-Za-z]{2}$/.test(urlCountry));
    const explicitLocale = Boolean(stored.explicitLocale || urlLang);
    const explicitCurrency = Boolean(stored.explicitCurrency || (upperUrlCcy && hasKey(ccyMap, upperUrlCcy)));
    const explicitCountry = Boolean(stored.explicitCountry || hasUrlCountry);

    const switchedHereByUser = Boolean(
      pathLoc && stored.explicitLocale && stored.locale && normalizeLocale(stored.locale) === pathLoc.code
    );

    let resolvedCountry = hasUrlCountry
      ? urlCountry.toUpperCase()
      : (stored.explicitCountry && stored.country ? stored.country
        : (switchedHereByUser && stored.country ? stored.country
          : (pathLoc ? ((hasKey(LOCALE_TO_COUNTRY, pathLoc.code) && LOCALE_TO_COUNTRY[pathLoc.code]) || "GB")
            : (stored.country || (hasKey(LOCALE_TO_COUNTRY, resolvedLocale) && LOCALE_TO_COUNTRY[resolvedLocale]) || "GB"))));
    const cm = getCountryMeta(resolvedCountry);

    let resolvedCurrency = "GBP";
    if (upperUrlCcy && hasKey(ccyMap, upperUrlCcy)) {
      resolvedCurrency = upperUrlCcy;
    } else if (stored.explicitCurrency && stored.currency && hasKey(ccyMap, stored.currency)) {
      resolvedCurrency = stored.currency;
    } else if (hasUrlCountry && cm.defaultCcy && hasKey(ccyMap, cm.defaultCcy)) {
      resolvedCurrency = cm.defaultCcy;
    } else if (switchedHereByUser && stored.currency && hasKey(ccyMap, stored.currency)) {
      resolvedCurrency = stored.currency;
    } else if (stored.explicitCountry && stored.country && String(stored.country).toUpperCase() === cm.iso2 && stored.currency && hasKey(ccyMap, stored.currency)) {
      resolvedCurrency = stored.currency;
    } else if (explicitCountry && cm.defaultCcy && hasKey(ccyMap, cm.defaultCcy)) {
      resolvedCurrency = cm.defaultCcy;
    } else if (pathLoc && hasKey(ccyMap, pathLoc.defaultCcy)) {
      resolvedCurrency = pathLoc.defaultCcy;
    } else if (stored.currency && hasKey(ccyMap, stored.currency)) {
      resolvedCurrency = stored.currency;
    } else {
      resolvedCurrency = cm.defaultCcy || getLocaleMeta(resolvedLocale).defaultCcy || "GBP";
    }

    const resolvedTplLocale = urlTplLang
      ? normalizeLocale(urlTplLang)
      : (stored.explicitTemplateLocale && stored.templateLocale ? normalizeLocale(stored.templateLocale) : resolvedLocale);

    saveState({
      country: cm.iso2,
      region: cm.region,
      locale: resolvedLocale,
      currency: resolvedCurrency,
      templateLocale: resolvedTplLocale,
      explicitCountry,
      explicitLocale,
      explicitCurrency,
      explicitTemplateLocale: Boolean(stored.explicitTemplateLocale || urlTplLang),
      bannerDismissed: Boolean(stored.bannerDismissed),
      bannerDismissedAt: stored.bannerDismissedAt || null,
      geoDetected: stored.geoDetected || null
    }, { silent: true });

    mountHeaderSelector("globalMatrixSlot");

    if (global.EntiuLang && typeof global.EntiuLang.setLocale === "function") {
      try {
        await global.EntiuLang.setLocale(state.locale);
      } catch (err) {
        console.error("[EntiuGlobal] Failed to load locale dictionary:", state.locale, err);
      }
    }
    applyStateToDom();
    global.dispatchEvent(new CustomEvent("entiu:prefs", { detail: getState() }));
    if (urlTplLang || state.explicitTemplateLocale) {
      global.dispatchEvent(new CustomEvent("entiu:template-locale", { detail: { templateLocale: state.templateLocale, state: getState() } }));
    }

    detectAndShowGeoBanner();
  }

  global.EntiuGlobal = {
    VERSION,
    API_BASE,
    REGIONS,
    COUNTRIES,
    SANCTIONED_COUNTRIES,
    ROUTE_SLUGS,
    getRouteSlugs,
    getState,
    getCountryMeta,
    getLocaleMeta,
    normalizeLocale,
    resolveRootPrefix,
    setCountry,
    setLocale,
    setCurrency,
    setTemplateLocale,
    formatPrice,
    formatMinorAmount,
    formatDate,
    getAddressFormat,
    getPaymentMethods,
    getTaxHint,
    getStripeCurrencyInfo,
    getLocalizedPageUrl,
    getCheckoutReturnUrls,
    localizeInternalHref,
    syncFromAccount,
    pushPrefsToAccount,
    mountHeaderSelector,
    syncHeaderSelector,
    openModal,
    closeModal,
    dismissGeoBanner,
    boot
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})(window);
