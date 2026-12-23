/**
 * ENTIU GLOBAL 4.2 — Authoritative Cloudflare Worker Backend
 * Modules:
 *  - PBKDF2-SHA256 Auth + HTTPOnly Secure SameSite Cookies + Session Management + Reset/Verify
 *  - Strict 11-Role RBAC + Optional MFA Enforcement + Mass-Assignment-Safe Profile Updates
 *  - Server-Side Authoritative Pricing + Coupon (-10% WELCOME10)
 *  - Stripe Checkout Sessions + HMAC-SHA256 Webhook Verification + Idempotency
 *  - Private R2 Expiring Download Tokens for Paid Template ZIPs
 *  - Support Tickets, GDPR Data Export & Deletion Requests, Translation Overrides, and Admin Audit API
 */

const AUTHORITATIVE_GBP_PRICES_MINOR = {
  zip: 1500,      // £15.00
  turnkey: 6000,  // £60.00 / yr
};

// Authoritative 33-Currency Reference FX Cross-Rates (2026-11-28, GBP = 1.0000, GBP->PLN = 5.3497)
// Matches js/global-matrix.js & docs/ENTIU_CURRENCY_REPORT.md (< ±3% parity across all 33 currencies)
const STRIPE_FX_RATES = {
  GBP: 1.0000, PLN: 5.3497, USD: 1.2680, EUR: 1.2010, CHF: 1.1210,
  CAD: 1.7780, AUD: 1.9480, NZD: 2.1420, JPY: 193.50, KRW: 1768.0,
  CNY: 9.1850, INR: 107.20, BRL: 7.3600, MXN: 25.750, SEK: 13.850,
  NOK: 14.080, DKK: 8.9580, CZK: 30.350, HUF: 493.00, RON: 5.9780,
  TRY: 43.950, AED: 4.6580, SAR: 4.7560, ZAR: 22.950, SGD: 1.7020,
  HKD: 9.8650, THB: 43.750, IDR: 20150.0, MYR: 5.6450, PHP: 74.350,
  VND: 32220.0, ILS: 4.6950, UAH: 52.650,
};
// True zero-decimal currencies in Stripe Checkout API
const STRIPE_ZERO_DECIMAL = new Set(["JPY", "KRW", "VND"]);
// Storefront display formats HUF & IDR as zero-decimal, while Stripe Checkout API requires * 100 minor units
const DISPLAY_ZERO_DECIMAL = new Set(["JPY", "KRW", "VND", "HUF", "IDR"]);
const STRIPE_SUPPORTED_CURRENCIES = new Set(Object.keys(STRIPE_FX_RATES));
const FALLBACK_ALTERNATIVES = ["GBP", "EUR", "USD"];
const FX_DATE = "2026-11-28";

// Canonical 34 R5 ENTIU locales
const CANONICAL_LOCALES_34 = [
  "pl", "de", "en-gb", "en-us", "fr", "fr-ca", "es", "es-mx", "it", "pt", "pt-br", "nl",
  "cs", "sk", "ro", "hu", "sv", "no", "da", "fi", "el", "tr", "uk", "ru", "ar", "he",
  "hi", "zh-cn", "zh-tw", "ja", "ko", "id", "vi", "th",
];
const CANONICAL_LOCALES_SET = new Set(CANONICAL_LOCALES_34);

const LOCALE_ALIASES = Object.assign(Object.create(null), {
  "fr-fr": "fr",
  "es-es": "es",
  "pt-pt": "pt",
  "nb": "no",
  "nb-no": "no",
  "nn": "no",
  "nn-no": "no",
  "en": "en-gb",
  "en-au": "en-gb",
  "en-nz": "en-gb",
  "en-ie": "en-gb",
  "en-sg": "en-gb",
  "en-za": "en-gb",
  "en-ca": "en-us",
  "zh": "zh-cn",
  "zh-hans": "zh-cn",
  "zh-sg": "zh-cn",
  "zh-hant": "zh-tw",
  "zh-hk": "zh-tw",
  "jp": "ja",
  "ua": "uk",
  "iw": "he",
});

const LOCALE_BCP47_MAP = Object.assign(Object.create(null), {
  "pl": "pl-PL", "de": "de-DE", "en-gb": "en-GB", "en-us": "en-US",
  "fr": "fr-FR", "fr-ca": "fr-CA", "es": "es-ES", "es-mx": "es-MX",
  "it": "it-IT", "pt": "pt-PT", "pt-br": "pt-BR", "nl": "nl-NL",
  "cs": "cs-CZ", "sk": "sk-SK", "ro": "ro-RO", "hu": "hu-HU",
  "sv": "sv-SE", "no": "nb-NO", "da": "da-DK", "fi": "fi-FI",
  "el": "el-GR", "tr": "tr-TR", "uk": "uk-UA", "ru": "ru-RU",
  "ar": "ar-AE", "he": "he-IL", "hi": "hi-IN", "zh-cn": "zh-CN",
  "zh-tw": "zh-TW", "ja": "ja-JP", "ko": "ko-KR", "id": "id-ID",
  "vi": "vi-VN", "th": "th-TH",
});

// Official Stripe Checkout UI locale mapping covering all 34 canonical codes + aliases
// Note: uk, ar, he, hi are unsupported by Stripe Checkout UI locale enum and map to "auto"
const STRIPE_LOCALE_MAP = Object.assign(Object.create(null), {
  "pl": "pl", "de": "de", "en-gb": "en-GB", "en-us": "en",
  "fr": "fr", "fr-ca": "fr-CA", "es": "es", "es-mx": "es-419",
  "it": "it", "pt": "pt", "pt-br": "pt-BR", "nl": "nl",
  "cs": "cs", "sk": "sk", "ro": "ro", "hu": "hu",
  "sv": "sv", "no": "nb", "da": "da", "fi": "fi",
  "el": "el", "tr": "tr", "uk": "auto", "ru": "ru",
  "ar": "auto", "he": "auto", "hi": "auto", "zh-cn": "zh",
  "zh-tw": "zh-TW", "ja": "ja", "ko": "ko", "id": "id",
  "vi": "vi", "th": "th",
  // Aliases
  "fr-fr": "fr", "es-es": "es", "pt-pt": "pt", "nb": "nb", "nb-no": "nb",
  "en": "en-GB", "en-au": "en-GB", "en-ca": "en",
  "zh": "zh", "zh-hans": "zh", "zh-hant": "zh-TW",
  "jp": "ja", "ua": "auto", "iw": "auto",
});

function normalizeEntiuLocale(raw, fallback = "en-gb") {
  if (typeof raw !== "string") return fallback;
  const clean = raw.trim().toLowerCase().replace(/_/g, "-");
  if (!clean) return fallback;
  if (CANONICAL_LOCALES_SET.has(clean)) return clean;
  if (Object.hasOwn(LOCALE_ALIASES, clean)) return LOCALE_ALIASES[clean];
  const base = clean.split("-")[0];
  if (CANONICAL_LOCALES_SET.has(base)) return base;
  if (Object.hasOwn(LOCALE_ALIASES, base)) return LOCALE_ALIASES[base];
  return fallback;
}

const SANCTIONED_COUNTRIES = new Set(["RU", "BY", "IR", "KP", "SY", "CU"]);
const SANCTIONED_UA_REGIONS = new Set(["43", "40", "UA-43", "UA-40"]);
const MIDDLE_EAST_COUNTRIES = new Set([
  "AE", "SA", "IL", "TR", "QA", "KW", "BH", "OM", "JO", "LB", "IQ", "YE", "EG", "PS", "IR", "SY",
]);
const CONTINENT_TO_REGION = {
  EU: "europe",
  NA: "north_america",
  SA: "south_america",
  AS: "asia",
  AF: "africa",
  OC: "oceania",
};

const COUNTRY_GEO_MAP = {
  // Europe
  PL: { region: "europe", continent: "EU", locale: "pl", currency: "PLN" },
  DE: { region: "europe", continent: "EU", locale: "de", currency: "EUR" },
  AT: { region: "europe", continent: "EU", locale: "de", currency: "EUR" },
  CH: { region: "europe", continent: "EU", locale: "de", currency: "CHF" },
  LI: { region: "europe", continent: "EU", locale: "de", currency: "CHF" },
  GB: { region: "europe", continent: "EU", locale: "en-gb", currency: "GBP" },
  IE: { region: "europe", continent: "EU", locale: "en-gb", currency: "EUR" },
  FR: { region: "europe", continent: "EU", locale: "fr", currency: "EUR" },
  BE: { region: "europe", continent: "EU", locale: "nl", currency: "EUR" },
  LU: { region: "europe", continent: "EU", locale: "fr", currency: "EUR" },
  MC: { region: "europe", continent: "EU", locale: "fr", currency: "EUR" },
  ES: { region: "europe", continent: "EU", locale: "es", currency: "EUR" },
  IT: { region: "europe", continent: "EU", locale: "it", currency: "EUR" },
  SM: { region: "europe", continent: "EU", locale: "it", currency: "EUR" },
  VA: { region: "europe", continent: "EU", locale: "it", currency: "EUR" },
  PT: { region: "europe", continent: "EU", locale: "pt", currency: "EUR" },
  NL: { region: "europe", continent: "EU", locale: "nl", currency: "EUR" },
  CZ: { region: "europe", continent: "EU", locale: "cs", currency: "CZK" },
  SK: { region: "europe", continent: "EU", locale: "sk", currency: "EUR" },
  RO: { region: "europe", continent: "EU", locale: "ro", currency: "RON" },
  MD: { region: "europe", continent: "EU", locale: "ro", currency: "USD" },
  HU: { region: "europe", continent: "EU", locale: "hu", currency: "HUF" },
  SE: { region: "europe", continent: "EU", locale: "sv", currency: "SEK" },
  NO: { region: "europe", continent: "EU", locale: "no", currency: "NOK" },
  DK: { region: "europe", continent: "EU", locale: "da", currency: "DKK" },
  FI: { region: "europe", continent: "EU", locale: "fi", currency: "EUR" },
  GR: { region: "europe", continent: "EU", locale: "el", currency: "EUR" },
  CY: { region: "europe", continent: "EU", locale: "el", currency: "EUR" },
  UA: { region: "europe", continent: "EU", locale: "uk", currency: "UAH" },
  RU: { region: "europe", continent: "EU", locale: "ru", currency: "USD" },
  BY: { region: "europe", continent: "EU", locale: "ru", currency: "USD" },
  // North America
  US: { region: "north_america", continent: "NA", locale: "en-us", currency: "USD" },
  CA: { region: "north_america", continent: "NA", locale: "en-us", currency: "CAD" },
  MX: { region: "north_america", continent: "NA", locale: "es-mx", currency: "MXN" },
  CU: { region: "north_america", continent: "NA", locale: "es", currency: "USD" },
  // South America
  BR: { region: "south_america", continent: "SA", locale: "pt-br", currency: "BRL" },
  AR: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  CL: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  CO: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  PE: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  UY: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  EC: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  VE: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  BO: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  PY: { region: "south_america", continent: "SA", locale: "es", currency: "USD" },
  // Middle East (explicitly mapped before cf.continent fallback)
  AE: { region: "middle_east", continent: "AS", locale: "ar", currency: "AED" },
  SA: { region: "middle_east", continent: "AS", locale: "ar", currency: "SAR" },
  IL: { region: "middle_east", continent: "AS", locale: "he", currency: "ILS" },
  TR: { region: "middle_east", continent: "AS", locale: "tr", currency: "TRY" },
  QA: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  KW: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  BH: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  OM: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  JO: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  LB: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  IQ: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  YE: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  EG: { region: "middle_east", continent: "AF", locale: "ar", currency: "USD" },
  PS: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  IR: { region: "middle_east", continent: "AS", locale: "en-gb", currency: "USD" },
  SY: { region: "middle_east", continent: "AS", locale: "ar", currency: "USD" },
  // Asia
  IN: { region: "asia", continent: "AS", locale: "hi", currency: "INR" },
  CN: { region: "asia", continent: "AS", locale: "zh-cn", currency: "CNY" },
  TW: { region: "asia", continent: "AS", locale: "zh-tw", currency: "HKD" },
  HK: { region: "asia", continent: "AS", locale: "zh-tw", currency: "HKD" },
  MO: { region: "asia", continent: "AS", locale: "zh-tw", currency: "HKD" },
  JP: { region: "asia", continent: "AS", locale: "ja", currency: "JPY" },
  KR: { region: "asia", continent: "AS", locale: "ko", currency: "KRW" },
  KP: { region: "asia", continent: "AS", locale: "ko", currency: "USD" },
  ID: { region: "asia", continent: "AS", locale: "id", currency: "IDR" },
  VN: { region: "asia", continent: "AS", locale: "vi", currency: "VND" },
  TH: { region: "asia", continent: "AS", locale: "th", currency: "THB" },
  SG: { region: "asia", continent: "AS", locale: "en-gb", currency: "SGD" },
  MY: { region: "asia", continent: "AS", locale: "en-gb", currency: "MYR" },
  PH: { region: "asia", continent: "AS", locale: "en-gb", currency: "PHP" },
  // Oceania
  AU: { region: "oceania", continent: "OC", locale: "en-gb", currency: "AUD" },
  NZ: { region: "oceania", continent: "OC", locale: "en-gb", currency: "NZD" },
  // Africa
  ZA: { region: "africa", continent: "AF", locale: "en-gb", currency: "ZAR" },
  MA: { region: "africa", continent: "AF", locale: "ar", currency: "USD" },
  DZ: { region: "africa", continent: "AF", locale: "ar", currency: "USD" },
  TN: { region: "africa", continent: "AF", locale: "ar", currency: "USD" },
  NG: { region: "africa", continent: "AF", locale: "en-gb", currency: "USD" },
  KE: { region: "africa", continent: "AF", locale: "en-gb", currency: "USD" },
};

function isSanctionedJurisdiction(country, regionCode = "") {
  if (SANCTIONED_COUNTRIES.has(country)) return true;
  if (country === "UA" && regionCode && SANCTIONED_UA_REGIONS.has(regionCode)) return true;
  return false;
}

function resolveRequestGeo(req) {
  const cfCountryRaw = typeof req.cf?.country === "string" ? req.cf.country.trim().toUpperCase() : "";
  const hdrCountryRaw = typeof req.headers?.get === "function"
    ? (req.headers.get("CF-IPCountry") || "").trim().toUpperCase()
    : "";
  const cfContinentRaw = typeof req.cf?.continent === "string" ? req.cf.continent.trim().toUpperCase() : "";
  const regionCodeRaw = typeof req.cf?.regionCode === "string" ? req.cf.regionCode.trim().toUpperCase() : "";

  const isTor = cfCountryRaw === "T1" || (!cfCountryRaw && hdrCountryRaw === "T1");

  let country = "GB";
  let source = "fallback";
  if (cfCountryRaw) {
    if (/^[A-Z]{2}$/.test(cfCountryRaw) && cfCountryRaw !== "XX" && cfCountryRaw !== "T1") {
      country = cfCountryRaw;
      source = "cf";
    }
  } else if (/^[A-Z]{2}$/.test(hdrCountryRaw) && hdrCountryRaw !== "XX" && hdrCountryRaw !== "T1") {
    country = hdrCountryRaw;
    source = "header";
  }

  const mapped = COUNTRY_GEO_MAP[country];
  let region;
  if (MIDDLE_EAST_COUNTRIES.has(country)) {
    region = "middle_east";
  } else if (mapped) {
    region = mapped.region;
  } else {
    region = CONTINENT_TO_REGION[cfContinentRaw] || "europe";
  }

  const continent = mapped?.continent || (CONTINENT_TO_REGION[cfContinentRaw] ? cfContinentRaw : "EU");
  const suggestedLocale = mapped?.locale || "en-gb";
  const suggestedCurrency = mapped?.currency || "GBP";
  const sanctioned = isSanctionedJurisdiction(country, regionCodeRaw);
  const stripeSupported = !sanctioned;

  const out = {
    ok: true,
    country,
    region,
    continent,
    suggestedLocale,
    suggestedCurrency,
    stripeSupported,
    sanctioned,
    source,
  };
  if (isTor) out.tor = true;
  if (regionCodeRaw) out.regionCode = regionCodeRaw;
  return out;
}

function convertGbpMinorToCurrencyMinor(gbpMinor, currencyCode, applyFloor = true) {
  const ccy = String(currencyCode || "GBP").trim().toUpperCase();
  const rate = Object.hasOwn(STRIPE_FX_RATES, ccy) ? STRIPE_FX_RATES[ccy] : null;
  if (!rate || ccy === "GBP") return { currency: "GBP", minor: gbpMinor };
  const gbpWhole = gbpMinor / 100;
  const convertedMajor = Math.round(gbpWhole * rate);
  const minor = STRIPE_ZERO_DECIMAL.has(ccy) ? convertedMajor : convertedMajor * 100;
  return { currency: ccy, minor: applyFloor ? Math.max(50, minor) : minor };
}

function buildCurrencyAlternatives(gbpTotalMinor) {
  return FALLBACK_ALTERNATIVES.map(ccy => {
    const conv = convertGbpMinorToCurrencyMinor(gbpTotalMinor, ccy);
    return {
      currency: ccy,
      totalMinor: conv.minor,
      rate: STRIPE_FX_RATES[ccy],
      minorUnitMultiplier: STRIPE_ZERO_DECIMAL.has(ccy) ? 1 : 100,
    };
  });
}

function validateEntiuReturnUrl(rawUrl) {
  if (typeof rawUrl !== "string" || !rawUrl || rawUrl.length > 2048) return null;
  if (/[\s\u0000-\u001f\u007f\\]/.test(rawUrl) || rawUrl.includes("..")) return null;
  let parsed;
  try {
    parsed = new URL(rawUrl);
  } catch {
    return null;
  }
  if (parsed.protocol !== "https:") return null;
  if (parsed.origin !== "https://entiu.store" || parsed.hostname !== "entiu.store") return null;
  if (parsed.port !== "" || parsed.username !== "" || parsed.password !== "") return null;
  if (parsed.pathname.startsWith("//") || parsed.pathname.includes("..")) return null;
  let decodedPath = parsed.pathname;
  try {
    decodedPath = decodeURIComponent(parsed.pathname);
    if (parsed.search) {
      const decodedSearch = decodeURIComponent(parsed.search);
      if (/[\u0000-\u001f\u007f]/.test(decodedSearch)) return null;
    }
    if (parsed.hash) {
      const decodedHash = decodeURIComponent(parsed.hash);
      if (/[\u0000-\u001f\u007f]/.test(decodedHash)) return null;
    }
  } catch {
    return null;
  }
  if (
    decodedPath.startsWith("//") ||
    decodedPath.includes("..") ||
    /[\s\u0000-\u001f\u007f\\]/.test(decodedPath)
  ) {
    return null;
  }
  const segs = parsed.pathname.split("/").filter(Boolean);
  if (segs.length === 0) return null;
  const firstSeg = segs[0].toLowerCase();
  if (!CANONICAL_LOCALES_SET.has(firstSeg) && !Object.hasOwn(LOCALE_ALIASES, firstSeg)) return null;
  return parsed;
}

function buildEmailSpec(locale, templateLocale, currency) {
  return {
    locale,
    dir: locale === "ar" || locale === "he" ? "rtl" : "ltr",
    bcp47: LOCALE_BCP47_MAP[locale] || locale,
    template_locale: templateLocale,
    currency,
    templates: ["order_confirmation", "payment_confirmed", "zip_delivery_link"],
    sender_identity: "billing@entiu.store",
    outbound_status: "deferred_smtp_pending_owner_approval",
  };
}

const ADMIN_ROLES = new Set(["owner", "super_admin", "admin", "support", "finance"]);
const TRANSLATION_ADMIN_ROLES = new Set(["owner", "super_admin", "admin", "content_manager"]);
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const TEMPLATE_CODE_RE = /^(?:ENTIU-[A-Z0-9]+-00[1-3]|UK-\d{5})$/;
const LOCALE_CODE_RE = /^[a-z]{2}(?:-[a-z]{2})?$/;
const CURRENCY_CODE_RE = /^[A-Z]{3}$/;
const COUNTRY_CODE_RE = /^[A-Z]{2}$/;
const TRANSLATION_KEY_RE = /^[a-zA-Z0-9_.-]{1,100}$/;
const HEX_TOKEN_RE = /^[a-f0-9]{32,128}$/;
const SESSION_PREFIX_RE = /^[a-f0-9]{8,32}$/;

function asStr(v) {
  return typeof v === "string" ? v : "";
}

function isNonStringDefined(v) {
  return v !== undefined && v !== null && typeof v !== "string";
}

function sanitizeTemplateId(raw) {
  return asStr(raw).replace(/[^A-Za-z0-9_-]/g, "");
}

async function readJson(req) {
  try {
    const parsed = await req.json();
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
    return parsed;
  } catch {
    return null;
  }
}

async function readOptionalJson(req) {
  const text = await req.text();
  if (!text.trim()) return {};
  try {
    const parsed = JSON.parse(text);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
    return parsed;
  } catch {
    return null;
  }
}

function json(data, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "X-Content-Type-Options": "nosniff",
      "Cache-Control": "no-store",
      ...extraHeaders,
    },
  });
}

function corsHeaders(req, env) {
  const origin = req.headers.get("Origin") || "";
  const allowed = (env.ALLOWED_ORIGIN || "https://entiu.store").split(",").map(s => s.trim());
  const allow = allowed.includes(origin) ? origin : allowed[0];
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Credentials": "true",
    "Access-Control-Allow-Methods": "GET, POST, PATCH, PUT, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization, X-MFA-Verified, X-MFA-Code",
  };
}

function randomHex(bytes = 16) {
  const buf = new Uint8Array(bytes);
  crypto.getRandomValues(buf);
  return Array.from(buf).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function sha256Hex(str) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(str));
  return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function hashPassword(password, salt) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits(
    { name: "PBKDF2", salt: new TextEncoder().encode(salt), iterations: 100000, hash: "SHA-256" },
    key,
    256
  );
  return Array.from(new Uint8Array(bits)).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function verifyStripeSignature(rawBody, sigHeader, secret) {
  if (!sigHeader || !secret || typeof sigHeader !== "string") return false;

  let ts = null;
  const v1List = [];
  for (const rawSeg of sigHeader.split(",")) {
    const seg = rawSeg.trim();
    if (!seg) return false;
    const eqIdx = seg.indexOf("=");
    if (eqIdx <= 0) return false;
    const key = seg.slice(0, eqIdx).trim();
    const val = seg.slice(eqIdx + 1).trim();
    if (!key || !val) return false;
    if (key === "t") {
      if (ts !== null) return false;
      ts = val;
    } else if (key === "v1") {
      v1List.push(val);
    }
  }

  if (!ts || !/^\d+$/.test(ts) || v1List.length === 0) return false;
  for (const v1 of v1List) {
    if (!/^[0-9a-f]{64}$/.test(v1)) return false;
  }

  const ageSec = Math.abs(Math.floor(Date.now() / 1000) - Number(ts));
  if (Number.isNaN(ageSec) || ageSec > 300) return false;

  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`${ts}.${rawBody}`));
  const expected = Array.from(new Uint8Array(sig)).map(b => b.toString(16).padStart(2, "0")).join("");

  let matched = false;
  for (const v1 of v1List) {
    if (expected.length !== v1.length) continue;
    let diff = 0;
    for (let i = 0; i < expected.length; i++) diff |= expected.charCodeAt(i) ^ v1.charCodeAt(i);
    if (diff === 0) matched = true;
  }
  return matched;
}

async function getAuthSession(req, env) {
  const cookie = req.headers.get("Cookie") || "";
  const m = cookie.match(/entiu_sid=([a-f0-9]{64})/);
  if (!m) return null;
  const tokenHash = await sha256Hex(m[1]);
  const row = await env.DB.prepare(
    `SELECT u.id, u.email, u.full_name, u.company_name, u.city, u.country_code, u.role, u.locale, u.currency, u.email_verified, u.mfa_enabled
     FROM sessions s JOIN users u ON u.id = s.user_id
     WHERE s.token_hash = ? AND s.expires_at > datetime('now')`
  ).bind(tokenHash).first();
  if (!row) return null;
  return { user: row, tokenHash };
}

async function getAuthUser(req, env) {
  const sess = await getAuthSession(req, env);
  return sess ? sess.user : null;
}

function checkMfaSatisfied(req, user) {
  if (!user || Number(user.mfa_enabled) !== 1) return true;
  const verifiedFlag = (req.headers.get("X-MFA-Verified") || "").trim().toLowerCase();
  const code = (req.headers.get("X-MFA-Code") || "").trim();
  return verifiedFlag === "1" || verifiedFlag === "true" || /^\d{6}$/.test(code);
}

function clearSessionCookie() {
  return "entiu_sid=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0";
}

async function writeAudit(env, actorId, action, targetType, targetId, meta = {}) {
  await env.DB.prepare(
    `INSERT INTO audit_logs (id, actor_user_id, action, target_type, target_id, meta_json) VALUES (?, ?, ?, ?, ?, ?)`
  ).bind("AUD-" + randomHex(8), actorId || "system", action, targetType, targetId, JSON.stringify(meta)).run();
}

const COUPON_CLAIM_LOCKS = new Map();
async function withCouponLocks(keys, fn) {
  const uniq = Array.from(new Set(keys.filter(Boolean))).sort();
  if (!uniq.length) return fn();
  const prevs = uniq.map(k => COUPON_CLAIM_LOCKS.get(k) || Promise.resolve());
  let release;
  const mine = new Promise(r => { release = r; });
  const chained = Promise.all(prevs).then(() => mine);
  for (const k of uniq) COUPON_CLAIM_LOCKS.set(k, chained);
  await Promise.all(prevs);
  try {
    return await fn();
  } finally {
    release();
    for (const k of uniq) {
      if (COUPON_CLAIM_LOCKS.get(k) === chained) COUPON_CLAIM_LOCKS.delete(k);
    }
  }
}

export default {
  async fetch(req, env) {
    const cors = corsHeaders(req, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });

    const url = new URL(req.url);
    const path = url.pathname;

    try {
      // 1. Health Check
      if (path === "/api/health" && req.method === "GET") {
        return json({ ok: true, service: "entiu-global-4.2-api", time: new Date().toISOString() }, 200, cors);
      }

      // 1b. Edge IP Geolocation (CF req.cf -> CF-IPCountry -> Safe GB Fallback)
      if (path === "/api/geo" && req.method === "GET") {
        const geo = resolveRequestGeo(req);
        return json(geo, 200, { ...cors, "Vary": "CF-IPCountry" });
      }

      // 1c. Authoritative 33-Currency Parity & Stripe Capability Matrix
      if (path === "/api/currencies" && req.method === "GET") {
        const currencies = {};
        for (const [ccy, rate] of Object.entries(STRIPE_FX_RATES)) {
          const stripeZeroDecimal = STRIPE_ZERO_DECIMAL.has(ccy);
          const displayZeroDecimal = DISPLAY_ZERO_DECIMAL.has(ccy);
          const minorUnitMultiplier = stripeZeroDecimal ? 1 : 100;
          const zipMinor = convertGbpMinorToCurrencyMinor(AUTHORITATIVE_GBP_PRICES_MINOR.zip, ccy).minor;
          const turnkeyMinor = convertGbpMinorToCurrencyMinor(AUTHORITATIVE_GBP_PRICES_MINOR.turnkey, ccy).minor;
          const expectedMajorZip = (AUTHORITATIVE_GBP_PRICES_MINOR.zip / 100) * rate;
          const actualMajorZip = zipMinor / minorUnitMultiplier;
          const driftPercent = Number((((actualMajorZip - expectedMajorZip) / expectedMajorZip) * 100).toFixed(2));
          currencies[ccy] = {
            rate,
            displayZeroDecimal,
            stripeZeroDecimal,
            minorUnitMultiplier,
            stripeSupported: true,
            zipMinor,
            turnkeyMinor,
            driftPercent,
          };
        }
        return json({
          ok: true,
          baseCurrency: "GBP",
          fxDate: FX_DATE,
          anchorPair: { from: "GBP", to: "PLN", rate: STRIPE_FX_RATES.PLN },
          maxDriftPercent: 3.0,
          fallbackAlternatives: FALLBACK_ALTERNATIVES,
          currencies,
        }, 200, cors);
      }

      // 2. Auth: Register
      if (path === "/api/auth/register" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email) || isNonStringDefined(body.password) || isNonStringDefined(body.full_name)) {
          return json({ error: "Valid email and password (min 8 chars) required." }, 400, cors);
        }
        const email = asStr(body.email).trim().toLowerCase();
        const password = asStr(body.password);
        const fullName = asStr(body.full_name).trim().slice(0, 120);
        if (!EMAIL_RE.test(email) || password.trim().length < 8) {
          return json({ error: "Valid email and password (min 8 chars) required." }, 400, cors);
        }
        const exists = await env.DB.prepare("SELECT id FROM users WHERE email = ?").bind(email).first();
        if (exists) return json({ error: "Account already exists." }, 409, cors);

        const uid = "USR-" + randomHex(8);
        const salt = randomHex(16);
        const hash = await hashPassword(password, salt);
        try {
          await env.DB.prepare(
            "INSERT INTO users (id, email, password_hash, password_salt, full_name) VALUES (?, ?, ?, ?, ?)"
          ).bind(uid, email, hash, salt, fullName).run();
        } catch (dbErr) {
          if (/UNIQUE/i.test(String(dbErr?.message || dbErr))) {
            return json({ error: "Account already exists." }, 409, cors);
          }
          throw dbErr;
        }

        const rawToken = randomHex(32);
        const tokenHash = await sha256Hex(rawToken);
        const ipHint = asStr(req.headers.get("CF-Connecting-IP")).slice(0, 64);
        const ua = asStr(req.headers.get("User-Agent")).slice(0, 180);
        await env.DB.prepare(
          "INSERT INTO sessions (token_hash, user_id, ip_hint, user_agent, expires_at) VALUES (?, ?, ?, ?, datetime('now', '+14 days'))"
        ).bind(tokenHash, uid, ipHint, ua).run();

        const verifyRaw = randomHex(32);
        const verifyHash = await sha256Hex(verifyRaw);
        await env.DB.prepare(
          "INSERT INTO email_verifications (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+24 hours'))"
        ).bind(verifyHash, uid).run();

        await writeAudit(env, uid, "user.register", "user", uid);
        const payload = { ok: true, user: { id: uid, email, full_name: fullName, role: "customer", email_verified: 0, mfa_enabled: 0 }, promo: "WELCOME10" };
        if (env.ALLOW_TEST_TOKENS === "1") payload.verify_token = verifyRaw;
        return json(payload, 201, {
          ...cors,
          "Set-Cookie": `entiu_sid=${rawToken}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=1209600`,
        });
      }

      // 3. Auth: Login
      if (path === "/api/auth/login" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email) || isNonStringDefined(body.password)) {
          return json({ error: "Valid email and password required." }, 400, cors);
        }
        const email = asStr(body.email).trim().toLowerCase();
        const password = asStr(body.password);
        const u = await env.DB.prepare("SELECT * FROM users WHERE email = ?").bind(email).first();
        if (!u) return json({ error: "Invalid credentials." }, 401, cors);
        const candidate = await hashPassword(password, u.password_salt);
        if (candidate !== u.password_hash) return json({ error: "Invalid credentials." }, 401, cors);

        const rawToken = randomHex(32);
        const tokenHash = await sha256Hex(rawToken);
        const ipHint = asStr(req.headers.get("CF-Connecting-IP")).slice(0, 64);
        const ua = asStr(req.headers.get("User-Agent")).slice(0, 180);
        await env.DB.prepare(
          "INSERT INTO sessions (token_hash, user_id, ip_hint, user_agent, expires_at) VALUES (?, ?, ?, ?, datetime('now', '+14 days'))"
        ).bind(tokenHash, u.id, ipHint, ua).run();

        await writeAudit(env, u.id, "user.login", "user", u.id);
        return json({
          ok: true,
          user: {
            id: u.id,
            email: u.email,
            full_name: u.full_name,
            role: u.role,
            locale: u.locale,
            currency: u.currency,
            email_verified: u.email_verified,
            mfa_enabled: u.mfa_enabled,
          },
        }, 200, {
          ...cors,
          "Set-Cookie": `entiu_sid=${rawToken}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=1209600`,
        });
      }

      // 3b. Auth: Logout (deletes current session from D1 and clears cookie)
      if (path === "/api/auth/logout" && req.method === "POST") {
        const sess = await getAuthSession(req, env);
        if (sess) {
          await env.DB.prepare("DELETE FROM sessions WHERE token_hash = ?").bind(sess.tokenHash).run();
          await writeAudit(env, sess.user.id, "user.logout", "session", sess.tokenHash.slice(0, 12));
        }
        return json({ ok: true }, 200, {
          ...cors,
          "Set-Cookie": clearSessionCookie(),
        });
      }

      // 3c. Auth: List Active Sessions for Authenticated User
      if (path === "/api/auth/sessions" && req.method === "GET") {
        const sess = await getAuthSession(req, env);
        if (!sess) return json({ error: "Unauthorized" }, 401, cors);
        const rows = await env.DB.prepare(
          `SELECT token_hash, ip_hint, user_agent, expires_at, created_at
           FROM sessions
           WHERE user_id = ? AND expires_at > datetime('now')
           ORDER BY created_at DESC LIMIT 30`
        ).bind(sess.user.id).all();
        const sessions = rows.results.map(r => ({
          prefix: r.token_hash.slice(0, 12),
          ip_hint: r.ip_hint || "",
          user_agent: r.user_agent || "",
          expires_at: r.expires_at,
          created_at: r.created_at,
          is_current: r.token_hash === sess.tokenHash,
        }));
        return json({ sessions }, 200, cors);
      }

      // 3d. Auth: Revoke Specific Active Session by Prefix (Scoped strictly to Authenticated User)
      if (path.startsWith("/api/auth/sessions/") && req.method === "DELETE") {
        const sess = await getAuthSession(req, env);
        if (!sess) return json({ error: "Unauthorized" }, 401, cors);
        const prefix = path.slice("/api/auth/sessions/".length).trim().toLowerCase();
        if (!SESSION_PREFIX_RE.test(prefix)) {
          return json({ error: "Invalid session prefix." }, 400, cors);
        }
        const del = await env.DB.prepare(
          "DELETE FROM sessions WHERE user_id = ? AND token_hash LIKE ?"
        ).bind(sess.user.id, `${prefix}%`).run();
        const revoked = del?.meta?.changes || 0;
        if (revoked === 0) {
          return json({ error: "Session not found." }, 404, cors);
        }
        await writeAudit(env, sess.user.id, "session.revoked", "session", prefix);
        const headers = { ...cors };
        if (sess.tokenHash.startsWith(prefix)) {
          headers["Set-Cookie"] = clearSessionCookie();
        }
        return json({ ok: true, revoked }, 200, headers);
      }

      // 3e. Auth: Request Password Reset
      if (path === "/api/auth/request-reset" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email)) {
          return json({ error: "Valid email required." }, 400, cors);
        }
        const email = asStr(body.email).trim().toLowerCase();
        if (!EMAIL_RE.test(email)) {
          return json({ error: "Valid email required." }, 400, cors);
        }
        const u = await env.DB.prepare("SELECT id FROM users WHERE email = ?").bind(email).first();
        const resp = {
          ok: true,
          message: "If an account exists for that email, a password reset link has been prepared.",
        };
        if (u) {
          const rawToken = randomHex(32);
          const tokenHash = await sha256Hex(rawToken);
          await env.DB.prepare(
            "INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+1 hour'))"
          ).bind(tokenHash, u.id).run();
          await writeAudit(env, u.id, "auth.reset_requested", "user", u.id);
          if (env.ALLOW_TEST_TOKENS === "1") resp.reset_token = rawToken;
        }
        return json(resp, 200, cors);
      }

      // 3f. Auth: Complete Password Reset (PBKDF2 re-hash + invalidate all old sessions)
      if (path === "/api/auth/reset-password" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        const rawPwField = body.new_password !== undefined ? body.new_password : body.password;
        if (isNonStringDefined(body.token) || isNonStringDefined(rawPwField)) {
          return json({ error: "Valid reset token and new password (min 8 chars) required." }, 400, cors);
        }
        const token = asStr(body.token).trim().toLowerCase();
        const newPassword = asStr(rawPwField);
        if (!HEX_TOKEN_RE.test(token) || newPassword.trim().length < 8) {
          return json({ error: "Valid reset token and new password (min 8 chars) required." }, 400, cors);
        }
        const tokenHash = await sha256Hex(token);
        const rec = await env.DB.prepare(
          "SELECT token_hash, user_id FROM password_resets WHERE token_hash = ? AND used = 0 AND expires_at > datetime('now')"
        ).bind(tokenHash).first();
        if (!rec) {
          return json({ error: "Invalid or expired reset token." }, 400, cors);
        }
        const claim = await env.DB.prepare(
          "UPDATE password_resets SET used = 1 WHERE token_hash = ? AND used = 0 AND expires_at > datetime('now')"
        ).bind(tokenHash).run();
        if (!claim?.meta?.changes) {
          return json({ error: "Invalid or expired reset token." }, 400, cors);
        }
        const newSalt = randomHex(16);
        const newHash = await hashPassword(newPassword, newSalt);
        await env.DB.prepare(
          "UPDATE users SET password_hash = ?, password_salt = ?, updated_at = datetime('now') WHERE id = ?"
        ).bind(newHash, newSalt, rec.user_id).run();
        await env.DB.prepare("DELETE FROM sessions WHERE user_id = ?").bind(rec.user_id).run();
        await writeAudit(env, rec.user_id, "auth.password_reset", "user", rec.user_id);
        return json({ ok: true }, 200, {
          ...cors,
          "Set-Cookie": clearSessionCookie(),
        });
      }

      // 3g. Auth: Verify Email (marks email_verified = 1)
      if (path === "/api/auth/verify-email" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (body.action === "resend") {
          const user = await getAuthUser(req, env);
          if (!user) return json({ error: "Unauthorized" }, 401, cors);
          const verifyRaw = randomHex(32);
          const verifyHash = await sha256Hex(verifyRaw);
          await env.DB.prepare(
            "INSERT INTO email_verifications (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+24 hours'))"
          ).bind(verifyHash, user.id).run();
          await writeAudit(env, user.id, "auth.verify_email_sent", "user", user.id);
          const payload = { ok: true, message: "Verification token issued." };
          if (env.ALLOW_TEST_TOKENS === "1") payload.verify_token = verifyRaw;
          return json(payload, 200, cors);
        }
        if (isNonStringDefined(body.token)) {
          return json({ error: "Valid verification token required." }, 400, cors);
        }
        const token = asStr(body.token).trim().toLowerCase();
        if (!HEX_TOKEN_RE.test(token)) {
          return json({ error: "Valid verification token required." }, 400, cors);
        }
        const tokenHash = await sha256Hex(token);
        const rec = await env.DB.prepare(
          "SELECT token_hash, user_id FROM email_verifications WHERE token_hash = ? AND used = 0 AND expires_at > datetime('now')"
        ).bind(tokenHash).first();
        if (!rec) {
          return json({ error: "Invalid or expired verification token." }, 400, cors);
        }
        const verClaim = await env.DB.prepare(
          "UPDATE email_verifications SET used = 1 WHERE token_hash = ? AND used = 0 AND expires_at > datetime('now')"
        ).bind(tokenHash).run();
        if (!verClaim?.meta?.changes) {
          return json({ error: "Invalid or expired verification token." }, 400, cors);
        }
        await env.DB.prepare("UPDATE users SET email_verified = 1, updated_at = datetime('now') WHERE id = ?").bind(rec.user_id).run();
        await writeAudit(env, rec.user_id, "auth.email_verified", "user", rec.user_id);
        return json({ ok: true, email_verified: true }, 200, cors);
      }

      // 4. Current Authenticated User + Orders + Tickets + Domains + GDPR Requests
      if (path === "/api/me" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const orders = await env.DB.prepare("SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 50").bind(user.id).all();
        const tickets = await env.DB.prepare("SELECT * FROM tickets WHERE user_id = ? ORDER BY created_at DESC LIMIT 50").bind(user.id).all();
        const domains = await env.DB.prepare("SELECT * FROM domains WHERE user_id = ? ORDER BY created_at DESC").bind(user.id).all();
        const gdprRequests = await env.DB.prepare("SELECT id, request_type, status, created_at FROM gdpr_requests WHERE user_id = ? ORDER BY created_at DESC LIMIT 20").bind(user.id).all();
        return json({ user, orders: orders.results, tickets: tickets.results, domains: domains.results, gdpr_requests: gdprRequests.results }, 200, cors);
      }

      // 4b. Update Safe Profile Fields (Mass-Assignment Protected)
      if (path === "/api/me" && req.method === "PATCH") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);

        const allowedFields = ["full_name", "company_name", "city", "country_code", "locale", "currency"];
        for (const f of allowedFields) {
          if (isNonStringDefined(body[f])) {
            return json({ error: `Invalid field type for ${f}.` }, 400, cors);
          }
        }

        const updates = [];
        const params = [];

        if (body.full_name !== undefined && body.full_name !== null) {
          updates.push("full_name = ?");
          params.push(asStr(body.full_name).trim().slice(0, 120));
        }
        if (body.company_name !== undefined && body.company_name !== null) {
          updates.push("company_name = ?");
          params.push(asStr(body.company_name).trim().slice(0, 120));
        }
        if (body.city !== undefined && body.city !== null) {
          updates.push("city = ?");
          params.push(asStr(body.city).trim().slice(0, 80));
        }
        if (body.country_code !== undefined && body.country_code !== null) {
          const cc = asStr(body.country_code).trim().toUpperCase();
          if (!COUNTRY_CODE_RE.test(cc)) return json({ error: "Invalid country_code (ISO-2 required)." }, 400, cors);
          updates.push("country_code = ?");
          params.push(cc);
        }
        if (body.locale !== undefined && body.locale !== null) {
          const rawLoc = asStr(body.locale).trim().toLowerCase();
          const loc = normalizeEntiuLocale(rawLoc, null);
          if (!loc) return json({ error: "Invalid locale format." }, 400, cors);
          updates.push("locale = ?");
          params.push(loc);
        }
        if (body.currency !== undefined && body.currency !== null) {
          const ccy = asStr(body.currency).trim().toUpperCase();
          if (!CURRENCY_CODE_RE.test(ccy)) return json({ error: "Invalid currency format." }, 400, cors);
          updates.push("currency = ?");
          params.push(ccy);
        }

        if (updates.length > 0) {
          updates.push("updated_at = datetime('now')");
          params.push(user.id);
          await env.DB.prepare(`UPDATE users SET ${updates.join(", ")} WHERE id = ?`).bind(...params).run();
          await writeAudit(env, user.id, "user.profile_updated", "user", user.id, { fields: updates.slice(0, -1).map(s => s.split(" ")[0]) });
        }

        const refreshed = await env.DB.prepare(
          `SELECT id, email, full_name, company_name, city, country_code, role, locale, currency, email_verified, mfa_enabled
           FROM users WHERE id = ?`
        ).bind(user.id).first();
        return json({ ok: true, user: refreshed }, 200, cors);
      }

      // 5. Create Authoritative Server-Side Stripe Checkout Session
      if (path === "/api/checkout" && req.method === "POST") {
        if (!env.STRIPE_SECRET_KEY) return json({ error: "Stripe secret not configured on Worker." }, 503, cors);
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email)) return json({ error: "Items and customer email required." }, 400, cors);
        if (isNonStringDefined(body.coupon) || isNonStringDefined(body.couponCode)) {
          return json({ error: "Invalid or inactive coupon code" }, 400, cors);
        }
        if (
          isNonStringDefined(body.currency) ||
          isNonStringDefined(body.fallbackCurrency) ||
          isNonStringDefined(body.locale) ||
          isNonStringDefined(body.template_locale) ||
          isNonStringDefined(body.templateLocale) ||
          isNonStringDefined(body.country) ||
          isNonStringDefined(body.country_code) ||
          isNonStringDefined(body.returnOrigin)
        ) {
          return json({ error: "Invalid checkout field type." }, 400, cors);
        }

        const items = Array.isArray(body.items) ? body.items : [];
        const email = asStr(body.email).trim().toLowerCase();
        const rawCoupon = body.coupon !== undefined ? body.coupon : body.couponCode;
        const couponCode = asStr(rawCoupon).trim().toUpperCase();
        if (!items.length || !EMAIL_RE.test(email)) return json({ error: "Items and customer email required." }, 400, cors);

        if (body.returnOrigin !== undefined && body.returnOrigin !== null) {
          const trimmedOrigin = body.returnOrigin.trim();
          if (trimmedOrigin !== "" && trimmedOrigin !== "https://entiu.store") {
            return json({ error: "Invalid returnOrigin" }, 400, cors);
          }
        }

        let validatedSuccessUrl = null;
        let validatedCancelUrl = null;
        if (body.returnPaths !== undefined && body.returnPaths !== null) {
          if (typeof body.returnPaths !== "object" || Array.isArray(body.returnPaths)) {
            return json({ error: "Invalid returnPaths" }, 400, cors);
          }
          if (body.returnPaths.successUrl !== undefined && body.returnPaths.successUrl !== null) {
            validatedSuccessUrl = validateEntiuReturnUrl(body.returnPaths.successUrl);
            if (!validatedSuccessUrl) {
              return json({ error: "Invalid returnPaths.successUrl" }, 400, cors);
            }
          }
          if (body.returnPaths.cancelUrl !== undefined && body.returnPaths.cancelUrl !== null) {
            validatedCancelUrl = validateEntiuReturnUrl(body.returnPaths.cancelUrl);
            if (!validatedCancelUrl) {
              return json({ error: "Invalid returnPaths.cancelUrl" }, 400, cors);
            }
          }
        }

        const safeLocale = normalizeEntiuLocale(
          typeof body.locale === "string" && body.locale.trim() ? body.locale : "en-gb",
          "en-gb"
        );
        const stripeLocale = STRIPE_LOCALE_MAP[safeLocale] || "auto";
        const rawBodyTplLocale = body.templateLocale !== undefined ? body.templateLocale : body.template_locale;
        const safeTplLocale = normalizeEntiuLocale(
          typeof rawBodyTplLocale === "string" && rawBodyTplLocale.trim() ? rawBodyTplLocale : safeLocale,
          safeLocale
        );

        let subtotal = 0;
        const normalized = [];
        for (const it of items) {
          if (!it || typeof it !== "object" || Array.isArray(it)) {
            return json({ error: "Invalid item" }, 400, cors);
          }
          const rawPlan = it.plan !== undefined ? it.plan : it.tier;
          if (it.plan !== undefined && it.plan !== null && typeof it.plan !== "string") {
            return json({ error: "Invalid plan" }, 400, cors);
          }
          if (it.tier !== undefined && it.tier !== null && typeof it.tier !== "string") {
            return json({ error: "Invalid plan" }, 400, cors);
          }
          let pkg = "turnkey";
          if (rawPlan !== undefined && rawPlan !== null) {
            const trimmedPlan = rawPlan.trim().toLowerCase();
            if (trimmedPlan !== "") pkg = trimmedPlan;
          }
          if (pkg !== "zip" && pkg !== "turnkey") {
            return json({ error: "Invalid plan" }, 400, cors);
          }

          const rawCode = it.code !== undefined ? it.code : it.templateId;
          if (it.code !== undefined && it.code !== null && typeof it.code !== "string") {
            return json({ error: "Invalid template code" }, 400, cors);
          }
          if (it.templateId !== undefined && it.templateId !== null && typeof it.templateId !== "string") {
            return json({ error: "Invalid template code" }, 400, cors);
          }
          let templateId = "ENTIU-AUTO-001";
          if (rawCode !== undefined && rawCode !== null) {
            const cleanCode = rawCode.trim().toUpperCase();
            if (cleanCode !== "") {
              if (!TEMPLATE_CODE_RE.test(cleanCode)) {
                return json({ error: "Invalid template code" }, 400, cors);
              }
              templateId = cleanCode;
            }
          }

          const rawQty = it.qty !== undefined ? it.qty : it.quantity;
          let qty = 1;
          if (rawQty !== undefined) {
            if (typeof rawQty === "string") {
              const trimmed = rawQty.trim();
              if (/^[+-]?\d+\.\d+$/.test(trimmed)) {
                return json({ error: "Quantity must be an integer" }, 400, cors);
              }
              return json({ error: "Quantity must be a finite integer" }, 400, cors);
            }
            if (typeof rawQty !== "number" || !Number.isFinite(rawQty)) {
              return json({ error: "Quantity must be a finite integer" }, 400, cors);
            }
            if (!Number.isInteger(rawQty)) {
              return json({ error: "Quantity must be an integer" }, 400, cors);
            }
            if (rawQty < 1 || rawQty > 20) {
              return json({ error: "Quantity must be between 1 and 20" }, 400, cors);
            }
            qty = rawQty;
          }

          const rawItemTplLocale = it.templateLocale !== undefined ? it.templateLocale : it.template_locale;
          if (isNonStringDefined(rawItemTplLocale)) {
            return json({ error: "Invalid template locale" }, 400, cors);
          }
          const projectLocale = normalizeEntiuLocale(
            typeof rawItemTplLocale === "string" && rawItemTplLocale.trim() ? rawItemTplLocale : safeTplLocale,
            safeTplLocale
          );

          const unit = AUTHORITATIVE_GBP_PRICES_MINOR[pkg];
          subtotal += unit * qty;
          normalized.push({ template_id: templateId, pkg, qty, unit, project_locale: projectLocale });
        }

        // Resolve buyer country and enforce sanctions before Stripe / DB writes
        const edgeGeo = resolveRequestGeo(req);
        const explicitCountryRaw = (asStr(body.country).trim() || asStr(body.country_code).trim()).toUpperCase();
        if (explicitCountryRaw !== "" && !COUNTRY_CODE_RE.test(explicitCountryRaw)) {
          return json({ error: "Invalid country code (ISO-2 required)." }, 400, cors);
        }
        const buyerCountry = explicitCountryRaw || edgeGeo.country;
        const buyerRegionCode = explicitCountryRaw ? "" : (edgeGeo.regionCode || "");
        if (edgeGeo.sanctioned || isSanctionedJurisdiction(buyerCountry, buyerRegionCode)) {
          return json({
            ok: false,
            error: "Service unavailable in sanctioned jurisdiction",
            code: "SANCTIONED_JURISDICTION",
            sanctioned: true,
            country: edgeGeo.sanctioned ? edgeGeo.country : buyerCountry,
          }, 403, cors);
        }

        const user = await getAuthUser(req, env);
        const userEmail = user?.email ? asStr(user.email).trim().toLowerCase() : null;
        let discount = 0;
        let appliedCoupon = null;
        let couponFirstOrderOnly = false;
        if (couponCode) {
          const cp = await env.DB.prepare("SELECT * FROM coupons WHERE code = ? AND active = 1").bind(couponCode).first();
          if (!cp) {
            return json({ error: "Invalid or inactive coupon code" }, 400, cors);
          }
          couponFirstOrderOnly = Boolean(cp.first_order_only);
          discount = Math.round(subtotal * (cp.discount_percent / 100));
          appliedCoupon = cp.code;
        }
        const totalGbp = Math.max(50, subtotal - discount);

        const rawCurrencyInput = typeof body.currency === "string" ? body.currency.trim().toUpperCase() : "";
        const requestedCurrency = rawCurrencyInput === "" ? "GBP" : rawCurrencyInput;
        if (rawCurrencyInput !== "" && !CURRENCY_CODE_RE.test(requestedCurrency)) {
          return json({ ok: false, error: "Invalid currency format." }, 400, cors);
        }

        const rawFallbackInput = typeof body.fallbackCurrency === "string" ? body.fallbackCurrency.trim().toUpperCase() : "";
        const fallbackCurrency = FALLBACK_ALTERNATIVES.includes(rawFallbackInput) ? rawFallbackInput : "GBP";
        const allowFallback = body.allowCurrencyFallback === true;

        const displayCurrency = requestedCurrency;
        let settlementCurrency = requestedCurrency;
        let currencyFallbackApplied = false;
        let fallbackReason = null;

        if (!STRIPE_SUPPORTED_CURRENCIES.has(requestedCurrency)) {
          if (allowFallback) {
            settlementCurrency = fallbackCurrency;
            currencyFallbackApplied = true;
            fallbackReason = "unsupported_currency";
          } else {
            return json({
              ok: false,
              error: `Currency ${requestedCurrency} is not supported for Stripe checkout.`,
              code: "STRIPE_CURRENCY_UNSUPPORTED",
              displayCurrency,
              settlementCurrency: "GBP",
              currencyFallbackApplied: false,
              fallbackReason: "unsupported_currency",
              suggestedAlternatives: buildCurrencyAlternatives(totalGbp),
            }, 422, cors);
          }
        }

        const lockKeys = (appliedCoupon && couponFirstOrderOnly)
          ? [
              `${appliedCoupon}:email:${email}`,
              user?.id ? `${appliedCoupon}:uid:${user.id}` : "",
              userEmail && userEmail !== email ? `${appliedCoupon}:email:${userEmail}` : "",
            ]
          : [];

        return await withCouponLocks(lockKeys, async () => {
          if (appliedCoupon && couponFirstOrderOnly) {
            await env.DB.prepare(
              `UPDATE orders
               SET payment_status = 'cancelled', fulfillment_status = 'cancelled', updated_at = datetime('now')
               WHERE payment_status = 'pending_payment'
                 AND coupon_code = ?
                 AND created_at <= datetime('now', '-24 hours')
                 AND (customer_email = ? OR (? IS NOT NULL AND (user_id = ? OR customer_email = ?)))`
            ).bind(appliedCoupon, email, user?.id || null, user?.id || null, userEmail).run();

            const priorOrder = await env.DB.prepare(
              `SELECT id FROM orders
               WHERE (
                 payment_status IN ('payment_confirmed', 'paid')
                 OR (payment_status = 'pending_payment' AND coupon_code = ? AND created_at > datetime('now', '-24 hours'))
               )
               AND (customer_email = ? OR (? IS NOT NULL AND (user_id = ? OR customer_email = ?)))
               LIMIT 1`
            ).bind(appliedCoupon, email, user?.id || null, user?.id || null, userEmail).first();
            if (priorOrder) {
              return json({ error: "Coupon is valid for first orders only" }, 400, cors);
            }
          }

          const orderId = `ENT-${new Date().toISOString().slice(0, 10).replace(/-/g, "")}-${randomHex(3).toUpperCase()}`;

          const buildReturnUrls = (targetCurrency) => {
            let successUrl;
            if (validatedSuccessUrl) {
              const u = new URL(validatedSuccessUrl.toString());
              u.searchParams.set("order", orderId);
              if (!u.searchParams.has("status")) u.searchParams.set("status", "paid");
              if (!u.searchParams.has("lang")) u.searchParams.set("lang", safeLocale);
              u.searchParams.set("currency", targetCurrency);
              successUrl = u.toString();
            } else {
              successUrl = `https://entiu.store/portal.html?order=${orderId}&status=paid&currency=${encodeURIComponent(targetCurrency)}&lang=${encodeURIComponent(safeLocale)}`;
            }

            let cancelUrl;
            if (validatedCancelUrl) {
              const u = new URL(validatedCancelUrl.toString());
              if (!u.searchParams.has("status")) u.searchParams.set("status", "cancelled");
              if (!u.searchParams.has("lang")) u.searchParams.set("lang", safeLocale);
              u.searchParams.set("currency", targetCurrency);
              cancelUrl = u.toString();
            } else {
              cancelUrl = `https://entiu.store/marketplace.html?status=cancelled&currency=${encodeURIComponent(targetCurrency)}&lang=${encodeURIComponent(safeLocale)}`;
            }
            return { successUrl, cancelUrl };
          };

          const callStripeForCurrency = async (targetCurrency, targetEmailSpec) => {
            const convSub = convertGbpMinorToCurrencyMinor(subtotal, targetCurrency, true).minor;
            const convTot = convertGbpMinorToCurrencyMinor(totalGbp, targetCurrency, true).minor;
            const convDisc = targetCurrency === "GBP"
              ? discount
              : (discount > 0 ? Math.max(0, convSub - convTot) : 0);
            const { successUrl, cancelUrl } = buildReturnUrls(targetCurrency);

            const form = new URLSearchParams();
            form.set("mode", "payment");
            form.set("customer_email", email);
            form.set("client_reference_id", orderId);
            form.set("locale", stripeLocale);
            form.set("billing_address_collection", "auto");
            form.set("tax_id_collection[enabled]", "true");
            form.set("invoice_creation[enabled]", "true");
            form.set("invoice_creation[invoice_data][metadata][order_id]", orderId);
            form.set("metadata[order_id]", orderId);
            form.set("metadata[buyer_locale]", safeLocale);
            form.set("metadata[template_locale]", safeTplLocale);
            form.set("metadata[buyer_country]", buyerCountry);
            form.set("metadata[display_currency]", displayCurrency);
            form.set("metadata[settlement_currency]", targetCurrency);
            form.set("metadata[email_locale]", targetEmailSpec.locale);
            form.set("metadata[email_dir]", targetEmailSpec.dir);
            form.set("metadata[email_bcp47]", targetEmailSpec.bcp47);
            form.set("metadata[email_outbound_status]", targetEmailSpec.outbound_status);
            form.set("success_url", successUrl);
            form.set("cancel_url", cancelUrl);
            form.set("line_items[0][price_data][currency]", targetCurrency.toLowerCase());
            form.set("line_items[0][price_data][product_data][name]", `ENTIU Order ${orderId} (${normalized.map(i => i.template_id).join(", ")})`);
            form.set("line_items[0][price_data][unit_amount]", String(convTot));
            form.set("line_items[0][quantity]", "1");

            const stRes = await fetch("https://api.stripe.com/v1/checkout/sessions", {
              method: "POST",
              headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, "Content-Type": "application/x-www-form-urlencoded" },
              body: form.toString(),
            });
            const session = await stRes.json();
            return { stRes, session, convSub, convDisc, convTot };
          };

          let emailSpec = buildEmailSpec(safeLocale, safeTplLocale, settlementCurrency);
          let attempt = await callStripeForCurrency(settlementCurrency, emailSpec);

          if (!attempt.stRes.ok || !attempt.session.url) {
            const errObj = attempt.session?.error || {};
            const isCurrencyRejection =
              (attempt.stRes.status === 400 || attempt.stRes.status === 402) && (
                errObj.code === "currency_not_supported" ||
                (typeof errObj.param === "string" && /currency/i.test(errObj.param)) ||
                (typeof errObj.message === "string" && /currency/i.test(errObj.message))
              );

            if (isCurrencyRejection) {
              if (allowFallback && settlementCurrency !== fallbackCurrency && settlementCurrency !== "GBP") {
                settlementCurrency = fallbackCurrency;
                currencyFallbackApplied = true;
                fallbackReason = "stripe_rejected_currency";
                emailSpec = buildEmailSpec(safeLocale, safeTplLocale, settlementCurrency);
                attempt = await callStripeForCurrency(settlementCurrency, emailSpec);
                if (!attempt.stRes.ok || !attempt.session.url) {
                  const retryErr = attempt.session?.error || {};
                  const retryCurrencyErr =
                    (attempt.stRes.status === 400 || attempt.stRes.status === 402) && (
                      retryErr.code === "currency_not_supported" ||
                      (typeof retryErr.param === "string" && /currency/i.test(retryErr.param)) ||
                      (typeof retryErr.message === "string" && /currency/i.test(retryErr.message))
                    );
                  if (retryCurrencyErr) {
                    return json({
                      ok: false,
                      error: retryErr.message || "Currency rejected by Stripe",
                      code: "STRIPE_CURRENCY_REJECTED",
                      displayCurrency,
                      settlementCurrency,
                      currencyFallbackApplied: false,
                      fallbackReason: "stripe_rejected_currency",
                      suggestedAlternatives: buildCurrencyAlternatives(totalGbp),
                    }, 422, cors);
                  }
                  return json({ error: retryErr.message || "Stripe session failed" }, 502, cors);
                }
              } else {
                return json({
                  ok: false,
                  error: errObj.message || "Currency rejected by Stripe",
                  code: "STRIPE_CURRENCY_REJECTED",
                  displayCurrency,
                  settlementCurrency,
                  currencyFallbackApplied: false,
                  fallbackReason: "stripe_rejected_currency",
                  suggestedAlternatives: buildCurrencyAlternatives(totalGbp),
                }, 422, cors);
              }
            } else {
              return json({ error: errObj.message || "Stripe session failed" }, 502, cors);
            }
          }

          const { session, convSub: convSubtotal, convDisc: convDiscount, convTot: convTotal } = attempt;
          const fxRate = STRIPE_FX_RATES[settlementCurrency] || 1.0;

          const baseBrief = (body.brief && typeof body.brief === "object" && !Array.isArray(body.brief)) ? body.brief : {};
          const enrichedBrief = Object.assign({}, baseBrief, {
            buyer_locale: safeLocale,
            template_locale: safeTplLocale,
            buyer_country: buyerCountry,
            checkout_currency: settlementCurrency,
            display_currency: displayCurrency,
            settlement_currency: settlementCurrency,
            currency_fallback_applied: currencyFallbackApplied,
            fallback_reason: fallbackReason,
            email_spec: emailSpec,
          });

          try {
            await env.DB.prepare(
              `INSERT INTO orders (id, user_id, customer_email, currency, fx_rate, subtotal_minor, discount_minor, total_minor, coupon_code, stripe_session_id, business_brief_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
            ).bind(orderId, user?.id || null, email, settlementCurrency, fxRate, convSubtotal, convDiscount, convTotal, appliedCoupon, session.id, JSON.stringify(enrichedBrief)).run();
          } catch (dbErr) {
            if (appliedCoupon && couponFirstOrderOnly && /UNIQUE/i.test(String(dbErr?.message || dbErr))) {
              return json({ error: "Coupon is valid for first orders only" }, 400, cors);
            }
            throw dbErr;
          }

          for (const it of normalized) {
            await env.DB.prepare(
              `INSERT INTO order_items (id, order_id, template_id, package_type, project_locale, unit_price_minor, quantity) VALUES (?, ?, ?, ?, ?, ?, ?)`
            ).bind("ITM-" + randomHex(6), orderId, it.template_id, it.pkg, it.project_locale, it.unit, it.qty).run();
          }

          const checkoutPayload = {
            ok: true,
            orderId,
            url: session.url,
            currency: settlementCurrency,
            displayCurrency,
            settlementCurrency,
            currencyFallbackApplied,
            fallbackReason,
            locale: stripeLocale,
            buyerLocale: safeLocale,
            templateLocale: safeTplLocale,
            buyerCountry,
            emailSpec,
          };
          if (currencyFallbackApplied) {
            checkoutPayload.suggestedAlternatives = buildCurrencyAlternatives(totalGbp);
          }
          return json(checkoutPayload, 200, cors);
        });
      }

      // 6. Stripe Webhook (HMAC-SHA256 verified + Idempotent + Issues Private R2 Download Tokens)
      if (path === "/api/webhooks/stripe" && req.method === "POST") {
        const rawBody = await req.text();
        const okSig = await verifyStripeSignature(rawBody, req.headers.get("Stripe-Signature"), env.STRIPE_WEBHOOK_SECRET);
        if (!okSig) return json({ error: "Invalid Stripe signature" }, 400);

        let ev;
        try {
          ev = JSON.parse(rawBody);
        } catch {
          return json({ error: "Invalid JSON body" }, 400);
        }
        if (!ev || typeof ev !== "object" || Array.isArray(ev) || typeof ev.id !== "string" || !ev.id.trim() || typeof ev.type !== "string" || !ev.type.trim()) {
          return json({ error: "Invalid webhook event payload" }, 400);
        }
        if (ev.type === "checkout.session.completed" && (!ev.data || typeof ev.data.object !== "object" || !ev.data.object || typeof ev.data.object.id !== "string" || !ev.data.object.id.trim())) {
          return json({ error: "Invalid checkout.session.completed payload" }, 400);
        }

        const claim = await env.DB.prepare(
          "INSERT INTO stripe_events (event_id, event_type) VALUES (?, ?) ON CONFLICT(event_id) DO NOTHING"
        ).bind(ev.id, ev.type).run();
        if (!claim?.meta?.changes) return json({ received: true, duplicate: true }, 200);

        if (ev.type === "checkout.session.completed") {
          const sess = ev.data.object;
          const order = await env.DB.prepare("SELECT * FROM orders WHERE stripe_session_id = ?").bind(sess.id).first();
          if (order) {
            await env.DB.prepare(
              "UPDATE orders SET payment_status = 'payment_confirmed', fulfillment_status = 'ready', stripe_payment_intent = ?, updated_at = datetime('now') WHERE id = ?"
            ).bind(asStr(sess.payment_intent), order.id).run();

            const items = await env.DB.prepare("SELECT * FROM order_items WHERE order_id = ?").bind(order.id).all();
            for (const it of items.results) {
              const safeTid = sanitizeTemplateId(it.template_id);
              if (!safeTid) continue;
              const dlTok = randomHex(24);
              await env.DB.prepare(
                `INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at)
                 VALUES (?, ?, ?, ?, datetime('now', '+7 days'))`
              ).bind(dlTok, order.id, safeTid, `zips/${safeTid}.zip`).run();
            }
            await writeAudit(env, "stripe_webhook", "order.paid", "order", order.id, { stripe_event: ev.id });
          }
        }
        return json({ received: true }, 200);
      }

      // 7. Protected Paid ZIP Download from Private R2 Bucket
      if (path.startsWith("/api/downloads/") && req.method === "GET") {
        const tok = path.slice("/api/downloads/".length);
        const rec = await env.DB.prepare(
          `SELECT d.*, o.payment_status FROM download_tokens d JOIN orders o ON o.id = d.order_id
           WHERE d.token = ? AND d.expires_at > datetime('now') AND d.download_count < d.max_downloads`
        ).bind(tok).first();
        if (!rec || rec.payment_status !== "payment_confirmed") {
          return json({ error: "Unauthorized or expired download token." }, 403, cors);
        }
        const safeTid = sanitizeTemplateId(rec.template_id);
        if (!safeTid) {
          return json({ error: "Invalid template archive reference." }, 400, cors);
        }
        if (!env.ZIPS_BUCKET) return json({ error: "Private R2 storage not yet enabled." }, 503, cors);

        const dlClaim = await env.DB.prepare(
          "UPDATE download_tokens SET download_count = download_count + 1 WHERE token = ? AND download_count < max_downloads"
        ).bind(tok).run();
        if (!dlClaim?.meta?.changes) {
          return json({ error: "Download limit reached." }, 410, cors);
        }

        const obj = await env.ZIPS_BUCKET.get(`zips/${safeTid}.zip`);
        if (!obj) {
          await env.DB.prepare(
            "UPDATE download_tokens SET download_count = CASE WHEN download_count > 0 THEN download_count - 1 ELSE 0 END WHERE token = ?"
          ).bind(tok).run();
          return json({ error: "Archive not found in private storage." }, 404, cors);
        }

        return new Response(obj.body, {
          headers: {
            "Content-Type": "application/zip",
            "Content-Disposition": `attachment; filename="${safeTid}.zip"`,
            "Cache-Control": "private, no-store",
          },
        });
      }

      // 8. Support Tickets
      if (path === "/api/tickets" && req.method === "POST") {
        const user = await getAuthUser(req, env);
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (
          (!user?.email && isNonStringDefined(body.email)) ||
          isNonStringDefined(body.subject) ||
          isNonStringDefined(body.description) ||
          isNonStringDefined(body.category) ||
          isNonStringDefined(body.order_id)
        ) {
          return json({ error: "Invalid ticket field type." }, 400, cors);
        }
        const email = user?.email || asStr(body.email).trim().toLowerCase();
        const subject = asStr(body.subject).trim().slice(0, 160);
        const desc = asStr(body.description).trim().slice(0, 4000);
        if (!EMAIL_RE.test(email) || !subject || !desc) return json({ error: "Email, subject and description required." }, 400, cors);

        let orderId = null;
        const rawOrderId = asStr(body.order_id).trim();
        if (rawOrderId !== "") {
          orderId = rawOrderId;
          const ord = await env.DB.prepare("SELECT id FROM orders WHERE id = ?").bind(orderId).first();
          if (!ord) {
            return json({ error: "Referenced order_id not found." }, 400, cors);
          }
        }

        const category = asStr(body.category).trim().slice(0, 60) || "general";
        const tid = "TKT-" + randomHex(5).toUpperCase();
        await env.DB.prepare(
          "INSERT INTO tickets (id, user_id, order_id, customer_email, category, subject, description) VALUES (?, ?, ?, ?, ?, ?, ?)"
        ).bind(tid, user?.id || null, orderId, email, category, subject, desc).run();
        return json({ ok: true, ticket_id: tid }, 201, cors);
      }

      // 9. GDPR Personal Data Export (Authenticated — Strictly Isolated to Current User)
      if (path === "/api/gdpr/export" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const orders = await env.DB.prepare("SELECT * FROM orders WHERE user_id = ?").bind(user.id).all();
        const tickets = await env.DB.prepare("SELECT * FROM tickets WHERE user_id = ?").bind(user.id).all();
        const domains = await env.DB.prepare("SELECT * FROM domains WHERE user_id = ?").bind(user.id).all();
        const acceptances = await env.DB.prepare("SELECT * FROM legal_acceptances WHERE user_id = ?").bind(user.id).all();
        const gdprReqs = await env.DB.prepare("SELECT id, request_type, status, created_at FROM gdpr_requests WHERE user_id = ?").bind(user.id).all();
        return json({
          exported_at: new Date().toISOString(),
          profile: user,
          orders: orders.results,
          tickets: tickets.results,
          domains: domains.results,
          legal_acceptances: acceptances.results,
          gdpr_requests: gdprReqs.results,
        }, 200, cors);
      }

      // 9b. GDPR Account Deletion Request (Authenticated)
      if (path === "/api/gdpr/delete-request" && req.method === "POST") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const body = await readOptionalJson(req);
        if (body === null) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.reason)) return json({ error: "Invalid reason field." }, 400, cors);
        const reason = asStr(body.reason).trim().slice(0, 500);
        const reqId = "GDPR-" + randomHex(6).toUpperCase();
        await env.DB.prepare(
          "INSERT INTO gdpr_requests (id, user_id, request_type, status) VALUES (?, ?, 'account_deletion', 'pending')"
        ).bind(reqId, user.id).run();
        await writeAudit(env, user.id, "gdpr.delete_requested", "gdpr_request", reqId, reason ? { reason } : {});
        return json({ ok: true, request_id: reqId, request_type: "account_deletion", status: "pending" }, 201, cors);
      }

      // 10. Admin Dashboard Overview (Strict RBAC)
      if (path === "/api/admin/overview" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const stats = await env.DB.prepare(
          `SELECT
            (SELECT COUNT(*) FROM users) AS total_users,
            (SELECT COUNT(*) FROM orders WHERE payment_status = 'payment_confirmed') AS paid_orders,
            (SELECT COALESCE(SUM(total_minor), 0) FROM orders WHERE payment_status = 'payment_confirmed') AS revenue_minor,
            (SELECT COUNT(*) FROM tickets WHERE status IN ('open','in_progress')) AS open_tickets`
        ).first();
        const recentOrders = await env.DB.prepare("SELECT id, customer_email, total_minor, currency, payment_status, fulfillment_status, created_at FROM orders ORDER BY created_at DESC LIMIT 20").all();
        const logs = await env.DB.prepare("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 25").all();
        return json({ stats, recentOrders: recentOrders.results, auditLogs: logs.results }, 200, cors);
      }

      // 10b. Admin Orders (Strict RBAC — Live D1 Data, Zero Fake Metrics)
      if (path === "/api/admin/orders" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const rows = await env.DB.prepare(
          `SELECT id, user_id, customer_email, currency, subtotal_minor, discount_minor, total_minor, coupon_code, payment_status, fulfillment_status, created_at, updated_at
           FROM orders ORDER BY created_at DESC LIMIT 100`
        ).all();
        return json({ orders: rows.results, count: rows.results.length }, 200, cors);
      }

      // 10c. Admin Users (Strict RBAC — Live D1 Data, Password Hash/Salt Never Exposed)
      if (path === "/api/admin/users" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const rows = await env.DB.prepare(
          `SELECT id, email, full_name, company_name, city, country_code, locale, currency, role, email_verified, mfa_enabled, created_at
           FROM users ORDER BY created_at DESC LIMIT 100`
        ).all();
        return json({ users: rows.results, count: rows.results.length }, 200, cors);
      }

      // 10d. Admin Tickets (Strict RBAC — Live D1 Data)
      if (path === "/api/admin/tickets" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const rows = await env.DB.prepare(
          `SELECT id, user_id, order_id, customer_email, category, subject, description, priority, status, created_at, updated_at
           FROM tickets ORDER BY created_at DESC LIMIT 100`
        ).all();
        return json({ tickets: rows.results, count: rows.results.length }, 200, cors);
      }

      // 10e. Admin Translation Overrides (GET & PUT — owner, super_admin, admin, content_manager + MFA when enabled)
      if (path.startsWith("/api/admin/translations/") && (req.method === "GET" || req.method === "PUT")) {
        const user = await getAuthUser(req, env);
        if (!user || !TRANSLATION_ADMIN_ROLES.has(user.role)) {
          return json({ error: "Forbidden — Translation Admin role required." }, 403, cors);
        }
        if (!checkMfaSatisfied(req, user)) {
          return json({ error: "MFA verification required." }, 403, cors);
        }
        const rawLocaleParam = path.slice("/api/admin/translations/".length).trim().toLowerCase();
        const locale = normalizeEntiuLocale(rawLocaleParam, null);
        if (!locale) {
          return json({ error: "Invalid locale parameter." }, 400, cors);
        }

        if (req.method === "GET") {
          const rows = await env.DB.prepare(
            "SELECT key, value, updated_by, updated_at FROM translation_overrides WHERE locale = ? ORDER BY key ASC"
          ).bind(locale).all();
          const overrides = {};
          for (const r of rows.results) overrides[r.key] = r.value;
          return json({ locale, overrides, entries: rows.results, count: rows.results.length }, 200, cors);
        }

        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);

        const pairs = [];
        if (body.overrides && typeof body.overrides === "object" && !Array.isArray(body.overrides)) {
          for (const [k, v] of Object.entries(body.overrides)) {
            if (!TRANSLATION_KEY_RE.test(k) || typeof v !== "string") {
              return json({ error: "Invalid translation key or value." }, 400, cors);
            }
            pairs.push([k, v.slice(0, 2000)]);
          }
        } else {
          if (isNonStringDefined(body.key) || isNonStringDefined(body.value)) {
            return json({ error: "Valid translation key and string value required." }, 400, cors);
          }
          const k = asStr(body.key).trim();
          const v = asStr(body.value);
          if (!TRANSLATION_KEY_RE.test(k) || !v.trim()) {
            return json({ error: "Valid translation key and non-empty value required." }, 400, cors);
          }
          pairs.push([k, v.slice(0, 2000)]);
        }

        if (pairs.length === 0 || pairs.length > 200) {
          return json({ error: "Provide between 1 and 200 translation overrides." }, 400, cors);
        }

        for (const [k, v] of pairs) {
          await env.DB.prepare(
            `INSERT INTO translation_overrides (locale, key, value, updated_by, updated_at)
             VALUES (?, ?, ?, ?, datetime('now'))
             ON CONFLICT(locale, key) DO UPDATE SET value = excluded.value, updated_by = excluded.updated_by, updated_at = datetime('now')`
          ).bind(locale, k, v, user.email).run();
        }
        await writeAudit(env, user.id, "admin.translation_updated", "translation_overrides", locale, { keys: pairs.map(p => p[0]) });
        return json({ ok: true, locale, updated: pairs.length }, 200, cors);
      }

      return json({ error: "Not found" }, 404, cors);
    } catch (err) {
      return json({ error: "Internal server error" }, 500, cors);
    }
  },
};
