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
  let _applyingI18n = false;
  let _i18nHooked = false;
  let _syncingPrefs = false;

  function loadPrefs() {
    try {
      const parsed = JSON.parse(localStorage.getItem(PREF_KEY) || "null");
      if (!parsed || typeof parsed !== "object") {
        return { country: "GB", locale: "en-gb", currency: "GBP" };
      }
      const locale = findLocale(parsed.locale).code;
      const rawCcy = String(parsed.currency || "GBP").trim().toUpperCase();
      const currency = CURRENCIES_33[rawCcy] ? rawCcy : "GBP";
      return Object.assign({ country: "GB" }, parsed, { locale, currency });
    } catch {
      return { country: "GB", locale: "en-gb", currency: "GBP" };
    }
  }

  function savePrefs(p) {
    const prev = loadPrefs();
    const patch = p && typeof p === "object" ? Object.assign({}, p) : {};
    if (patch.locale !== undefined) {
      patch.locale = findLocale(patch.locale).code;
    }
    if (patch.currency !== undefined) {
      const rawCcy = String(patch.currency || "").trim().toUpperCase();
      patch.currency = CURRENCIES_33[rawCcy] ? rawCcy : "GBP";
    }
    const next = Object.assign({}, prev, patch);
    next.locale = findLocale(next.locale).code;
    if (!CURRENCIES_33[next.currency]) next.currency = "GBP";
    try { localStorage.setItem(PREF_KEY, JSON.stringify(next)); } catch {}
    global.dispatchEvent(new CustomEvent("entiu:prefs", { detail: next }));
    return next;
  }

  // Exact integer-math pricing converter (avoids floating point drift)
  // Preserves 2-decimal precision for fractional GBP (e.g. 13.5 -> £13.50, 67.5 -> £67.50)
  function convertFromGbp(gbpAmount, ccyCode) {
    const rawCode = String(ccyCode || loadPrefs().currency || "GBP").trim().toUpperCase();
    const code = CURRENCIES_33[rawCode] ? rawCode : "GBP";
    const c = CURRENCIES_33[code];
    const rawNum = Number(gbpAmount);
    const numGbp = Number.isFinite(rawNum) ? rawNum : 0;
    const isFractionalBase = !c.zeroDec && c.rate === 1 && (numGbp % 1 !== 0);
    const raw = isFractionalBase ? Math.round(numGbp * 100) / 100 : Math.round(numGbp * c.rate);
    const formattedNum = isFractionalBase ? raw.toFixed(2) : raw.toLocaleString("en-US");
    const formatted = c.pos === "pre" ? `${c.sym}${formattedNum}` : `${formattedNum}${c.sym}`;
    return {
      baseGbp: numGbp,
      currency: code,
      rate: c.rate,
      amount: raw,
      zeroDecimal: c.zeroDec,
      formatted,
      fxDate: "2026-11-27"
    };
  }

  function findLocale(code) {
    const clean = String(code || "").trim().toLowerCase();
    return LOCALES_34.find(l => l.code === clean) || LOCALES_34.find(l => l.code === "en-gb") || LOCALES_34[0];
  }

  function resolveLocaleFromParam(langParam) {
    const raw = String(langParam || "").trim().toLowerCase();
    if (!raw) return null;
    const aliases = {
      "en": "en-gb",
      "en-au": "en-gb",
      "pt": "pt-br",
      "zh": "zh-cn",
      "no": "nb",
      "jp": "ja",
      "ua": "uk"
    };
    const target = aliases[raw] || raw;
    return LOCALES_34.find(l => l.code === target) || null;
  }

  function mapToI18nCode(localeCode) {
    const c = String(localeCode || "").trim().toLowerCase();
    if (c === "en-gb") return "en";
    if (c === "pt-br" || c === "pt-pt") return "pt";
    if (c === "zh-cn" || c === "zh-tw") return "zh";
    if (c === "es-mx") return "es";
    if (c === "fr-ca") return "fr";
    if (global.EntiuI18n && Array.isArray(global.EntiuI18n.REGIONS)) {
      if (global.EntiuI18n.REGIONS.some(r => r.code === c)) return c;
    }
    const base = c.split("-")[0];
    if (global.EntiuI18n && Array.isArray(global.EntiuI18n.REGIONS)) {
      if (global.EntiuI18n.REGIONS.some(r => r.code === base)) return base;
    }
    return "en";
  }

  function applyPrices(root) {
    const prefs = loadPrefs();
    const scope = root || document;
    if (!scope || !scope.querySelectorAll) return;
    scope.querySelectorAll("[data-price-gbp]").forEach(el => {
      const val = parseFloat(el.getAttribute("data-price-gbp"));
      if (!Number.isNaN(val)) {
        el.textContent = convertFromGbp(val, prefs.currency).formatted;
      }
    });
  }

  function syncMountedSelectors() {
    const prefs = loadPrefs();
    const locSel = document.getElementById("gmLocaleSelect");
    const ccySel = document.getElementById("gmCurrencySelect");
    if (locSel && locSel.value !== prefs.locale) locSel.value = prefs.locale;
    if (ccySel && ccySel.value !== prefs.currency) ccySel.value = prefs.currency;
  }

  function applyLocaleToDom(localeCode) {
    const loc = findLocale(localeCode);
    document.documentElement.lang = loc.code;
    document.documentElement.dir = loc.dir || "ltr";
    if (global.EntiuI18n && typeof global.EntiuI18n.set === "function") {
      _applyingI18n = true;
      try {
        global.EntiuI18n.set(mapToI18nCode(loc.code));
      } finally {
        _applyingI18n = false;
      }
      // Immediately re-enforce canonical 34-locale lang & dir (critical for 'he' RTL & extra locales)
      document.documentElement.lang = loc.code;
      document.documentElement.dir = loc.dir || "ltr";
    }
    syncMountedSelectors();
    applyPrices();
    try {
      if (global.EntiuCart && typeof global.EntiuCart.render === "function") {
        global.EntiuCart.render();
      }
    } catch (_) {}
  }

  function mount(target) {
    const slot = typeof target === "string"
      ? document.getElementById(target)
      : (target || document.getElementById("globalMatrixSlot"));
    if (!slot) return false;

    const prefs = loadPrefs();
    slot.innerHTML =
      `<div class="inline-flex items-center gap-1 min-w-0 max-w-full">` +
      `<select id="gmLocaleSelect" aria-label="Language / Locale" class="rounded-full border border-zinc-200 bg-zinc-50 px-2 py-1.5 text-[11px] font-semibold text-zinc-800 hover:border-zinc-400 focus:border-zinc-900 focus:outline-none cursor-pointer max-w-[90px] sm:max-w-[140px] truncate">` +
      LOCALES_34.map(l => `<option value="${l.code}" ${l.code === prefs.locale ? "selected" : ""}>${l.name}</option>`).join("") +
      `</select>` +
      `<select id="gmCurrencySelect" aria-label="Currency" class="rounded-full border border-zinc-200 bg-zinc-50 px-2 py-1.5 text-[11px] font-bold text-zinc-900 hover:border-zinc-400 focus:border-zinc-900 focus:outline-none cursor-pointer w-[62px] sm:w-[70px] shrink-0">` +
      Object.keys(CURRENCIES_33).map(c => `<option value="${c}" ${c === prefs.currency ? "selected" : ""}>${c}</option>`).join("") +
      `</select>` +
      `</div>`;

    const locSel = document.getElementById("gmLocaleSelect");
    const ccySel = document.getElementById("gmCurrencySelect");
    if (locSel) {
      locSel.addEventListener("change", function () {
        savePrefs({ locale: locSel.value });
        applyLocaleToDom(locSel.value);
      });
    }
    if (ccySel) {
      ccySel.addEventListener("change", function () {
        savePrefs({ currency: ccySel.value });
        applyPrices();
        try {
          if (global.EntiuCart && typeof global.EntiuCart.render === "function") {
            global.EntiuCart.render();
          }
        } catch (_) {}
      });
    }
    return true;
  }

  function hookI18n() {
    if (_i18nHooked || !global.EntiuI18n || typeof global.EntiuI18n.onChange !== "function") return;
    _i18nHooked = true;
    global.EntiuI18n.onChange(function () {
      if (_applyingI18n) return;
      const hasSlot = !!document.getElementById("globalMatrixSlot");
      const urlLang = new URLSearchParams(global.location.search).get("lang");
      if (hasSlot || urlLang) {
        const loc = findLocale(loadPrefs().locale);
        document.documentElement.lang = loc.code;
        document.documentElement.dir = loc.dir || "ltr";
      }
      applyPrices();
      try {
        if (global.EntiuCart && typeof global.EntiuCart.render === "function") {
          global.EntiuCart.render();
        }
      } catch (_) {}
    });
  }

  function boot() {
    hookI18n();
    const urlLang = new URLSearchParams(global.location.search).get("lang");
    const matched = resolveLocaleFromParam(urlLang);
    if (matched) {
      savePrefs({ locale: matched.code, currency: matched.defaultCcy });
    }
    const mounted = mount("globalMatrixSlot");
    const stored = loadPrefs();
    if (mounted || matched || (!urlLang && stored && stored.locale && stored.locale !== "en-gb")) {
      applyLocaleToDom(stored.locale);
    } else {
      applyPrices();
    }
  }

  global.addEventListener("entiu:prefs", function (ev) {
    if (_syncingPrefs) return;
    _syncingPrefs = true;
    try {
      const nextLocale = ev && ev.detail && ev.detail.locale;
      if (nextLocale) {
        applyLocaleToDom(nextLocale);
      } else {
        syncMountedSelectors();
        applyPrices();
        try {
          if (global.EntiuCart && typeof global.EntiuCart.render === "function") {
            global.EntiuCart.render();
          }
        } catch (_) {}
      }
    } finally {
      _syncingPrefs = false;
    }
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }

  global.EntiuGlobalMatrix = {
    LOCALES: LOCALES_34,
    CURRENCIES: CURRENCIES_33,
    getPrefs: loadPrefs,
    setPrefs: savePrefs,
    convertFromGbp,
    resolveLocaleFromParam,
    mapToI18nCode,
    applyPrices,
    applyLocaleToDom,
    mount
  };
})(window);
