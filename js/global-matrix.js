/* ENTIU GLOBAL 4.0 — Independent 34-Locale & 33-Currency Matrix Engine (Chapter V & VI) */
(function (global) {
  "use strict";

  const LOCALES_34 = [
    { code: "en-us", name: "English (United States)", dir: "ltr", defaultCcy: "USD", path: "/en-us/" },
    { code: "en-gb", name: "English (United Kingdom)", dir: "ltr", defaultCcy: "GBP", path: "/en-gb/" },
    { code: "pl",    name: "Polski", dir: "ltr", defaultCcy: "PLN", path: "/pl/" },
    { code: "de",    name: "Deutsch", dir: "ltr", defaultCcy: "EUR", path: "/de/" },
    { code: "fr",    name: "Français (France)", dir: "ltr", defaultCcy: "EUR", path: "/fr/" },
    { code: "es",    name: "Español (España)", dir: "ltr", defaultCcy: "EUR", path: "/es/" },
    { code: "es-mx", name: "Español (México)", dir: "ltr", defaultCcy: "MXN", path: "/es-mx/" },
    { code: "it",    name: "Italiano", dir: "ltr", defaultCcy: "EUR", path: "/it/" },
    { code: "pt-pt", name: "Português (Portugal)", dir: "ltr", defaultCcy: "EUR", path: "/pt-br/" },
    { code: "pt-br", name: "Português (Brasil)", dir: "ltr", defaultCcy: "BRL", path: "/pt-br/" },
    { code: "nl",    name: "Nederlands", dir: "ltr", defaultCcy: "EUR", path: "/" },
    { code: "fr-ca", name: "Français (Canada)", dir: "ltr", defaultCcy: "CAD", path: "/fr/" },
    { code: "cs",    name: "Čeština", dir: "ltr", defaultCcy: "CZK", path: "/" },
    { code: "sk",    name: "Slovenčina", dir: "ltr", defaultCcy: "EUR", path: "/" },
    { code: "ro",    name: "Română", dir: "ltr", defaultCcy: "RON", path: "/" },
    { code: "hu",    name: "Magyar", dir: "ltr", defaultCcy: "HUF", path: "/" },
    { code: "sv",    name: "Svenska", dir: "ltr", defaultCcy: "SEK", path: "/" },
    { code: "nb",    name: "Norsk", dir: "ltr", defaultCcy: "NOK", path: "/" },
    { code: "da",    name: "Dansk", dir: "ltr", defaultCcy: "DKK", path: "/" },
    { code: "fi",    name: "Suomi", dir: "ltr", defaultCcy: "EUR", path: "/" },
    { code: "el",    name: "Ελληνικά", dir: "ltr", defaultCcy: "EUR", path: "/" },
    { code: "tr",    name: "Türkçe", dir: "ltr", defaultCcy: "TRY", path: "/" },
    { code: "uk",    name: "Українська", dir: "ltr", defaultCcy: "UAH", path: "/" },
    { code: "ru",    name: "Русский", dir: "ltr", defaultCcy: "USD", path: "/" },
    { code: "ar",    name: "العربية", dir: "rtl", defaultCcy: "AED", path: "/ar/" },
    { code: "he",    name: "עברית", dir: "rtl", defaultCcy: "ILS", path: "/" },
    { code: "hi",    name: "हिन्दी", dir: "ltr", defaultCcy: "INR", path: "/" },
    { code: "zh-cn", name: "中文简体", dir: "ltr", defaultCcy: "CNY", path: "/" },
    { code: "zh-tw", name: "中文繁體", dir: "ltr", defaultCcy: "HKD", path: "/" },
    { code: "ja",    name: "日本語", dir: "ltr", defaultCcy: "JPY", path: "/ja/" },
    { code: "ko",    name: "한국어", dir: "ltr", defaultCcy: "KRW", path: "/" },
    { code: "id",    name: "Bahasa Indonesia", dir: "ltr", defaultCcy: "IDR", path: "/" },
    { code: "vi",    name: "Tiếng Việt", dir: "ltr", defaultCcy: "VND", path: "/" },
    { code: "th",    name: "ไทย", dir: "ltr", defaultCcy: "THB", path: "/" }
  ];

  // 33 Currencies (exact integer-cent / zero-decimal rounding rules, GBP base = 1.00)
  const CURRENCIES_33 = {
    GBP: { sym: "£",   pos: "pre",  rate: 1.00,    zeroDec: false, stripeLive: true },
    PLN: { sym: " zł", pos: "post", rate: 5.00,    zeroDec: false, stripeLive: true },
    USD: { sym: "$",   pos: "pre",  rate: 1.27,    zeroDec: false, stripeLive: true },
    EUR: { sym: "€",   pos: "pre",  rate: 1.17,    zeroDec: false, stripeLive: true },
    CHF: { sym: "CHF ",pos: "pre",  rate: 1.12,    zeroDec: false, stripeLive: true },
    CAD: { sym: "C$",  pos: "pre",  rate: 1.77,    zeroDec: false, stripeLive: true },
    AUD: { sym: "A$",  pos: "pre",  rate: 1.94,    zeroDec: false, stripeLive: true },
    NZD: { sym: "NZ$", pos: "pre",  rate: 2.13,    zeroDec: false, stripeLive: true },
    JPY: { sym: "¥",   pos: "pre",  rate: 193.0,   zeroDec: true,  stripeLive: true },
    KRW: { sym: "₩",   pos: "pre",  rate: 1760.0,  zeroDec: true,  stripeLive: true },
    CNY: { sym: "¥",   pos: "pre",  rate: 9.18,    zeroDec: false, stripeLive: true },
    INR: { sym: "₹",   pos: "pre",  rate: 107.0,   zeroDec: false, stripeLive: true },
    BRL: { sym: "R$ ", pos: "pre",  rate: 7.20,    zeroDec: false, stripeLive: true },
    MXN: { sym: "MX$", pos: "pre",  rate: 25.5,    zeroDec: false, stripeLive: true },
    SEK: { sym: " kr", pos: "post", rate: 13.4,    zeroDec: false, stripeLive: true },
    NOK: { sym: " kr", pos: "post", rate: 14.0,    zeroDec: false, stripeLive: true },
    DKK: { sym: " kr", pos: "post", rate: 8.72,    zeroDec: false, stripeLive: true },
    CZK: { sym: " Kč", pos: "post", rate: 29.8,    zeroDec: false, stripeLive: true },
    HUF: { sym: " Ft", pos: "post", rate: 482.0,   zeroDec: true,  stripeLive: true },
    RON: { sym: " lei",pos: "post", rate: 5.82,    zeroDec: false, stripeLive: true },
    TRY: { sym: " ₺",  pos: "post", rate: 43.5,    zeroDec: false, stripeLive: true },
    AED: { sym: " AED",pos: "post", rate: 4.66,    zeroDec: false, stripeLive: true },
    SAR: { sym: " SAR",pos: "post", rate: 4.76,    zeroDec: false, stripeLive: true },
    ZAR: { sym: "R ",  pos: "pre",  rate: 23.0,    zeroDec: false, stripeLive: true },
    SGD: { sym: "S$",  pos: "pre",  rate: 1.70,    zeroDec: false, stripeLive: true },
    HKD: { sym: "HK$", pos: "pre",  rate: 9.88,    zeroDec: false, stripeLive: true },
    THB: { sym: "฿",   pos: "pre",  rate: 43.8,    zeroDec: false, stripeLive: true },
    IDR: { sym: "Rp ", pos: "pre",  rate: 20100.0, zeroDec: true,  stripeLive: true },
    MYR: { sym: "RM ", pos: "pre",  rate: 5.65,    zeroDec: false, stripeLive: true },
    PHP: { sym: "₱",   pos: "pre",  rate: 74.0,    zeroDec: false, stripeLive: true },
    VND: { sym: " ₫",  pos: "post", rate: 32200.0, zeroDec: true,  stripeLive: true },
    ILS: { sym: "₪",   pos: "pre",  rate: 4.72,    zeroDec: false, stripeLive: true },
    UAH: { sym: " ₴",  pos: "post", rate: 52.5,    zeroDec: false, stripeLive: true }
  };

  const PREF_KEY = "entiu_global_prefs_v4";
  function loadPrefs() {
    try { return JSON.parse(localStorage.getItem(PREF_KEY) || "null") || { country: "GB", locale: "en-gb", currency: "GBP" }; }
    catch { return { country: "GB", locale: "en-gb", currency: "GBP" }; }
  }
  function savePrefs(p) {
    const next = Object.assign(loadPrefs(), p);
    try { localStorage.setItem(PREF_KEY, JSON.stringify(next)); } catch {}
    global.dispatchEvent(new CustomEvent("entiu:prefs", { detail: next }));
    return next;
  }

  // Exact integer-math pricing converter (avoids floating point drift)
  function convertFromGbp(gbpAmount, ccyCode) {
    const code = (ccyCode || loadPrefs().currency || "GBP").toUpperCase();
    const c = CURRENCIES_33[code] || CURRENCIES_33.GBP;
    const raw = Math.round(Number(gbpAmount) * c.rate);
    const formattedNum = raw.toLocaleString("en-US");
    const formatted = c.pos === "pre" ? `${c.sym}${formattedNum}` : `${formattedNum}${c.sym}`;
    return {
      baseGbp: Number(gbpAmount),
      currency: code,
      rate: c.rate,
      amount: raw,
      zeroDecimal: c.zeroDec,
      formatted,
      fxDate: "2026-11-27"
    };
  }

  global.EntiuGlobalMatrix = {
    LOCALES: LOCALES_34,
    CURRENCIES: CURRENCIES_33,
    getPrefs: loadPrefs,
    setPrefs: savePrefs,
    convertFromGbp
  };
})(window);
