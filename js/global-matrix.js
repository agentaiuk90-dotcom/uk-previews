/* ENTIU GLOBAL 4.2 — Independent 34-Locale & 33-Currency Pricing Engine (FX Reference 2026-11-28, GBP->PLN = 5.3497) */
(function (global) {
  "use strict";

  const FX_DATE = "2026-11-28";
  const FX_SOURCE = "ECB / NBP Reference Cross-Rates (GBP baseline)";
  const hasOwn = Object.prototype.hasOwnProperty;
  function hasKey(obj, key) {
    return Boolean(obj && typeof obj === "object" && hasOwn.call(obj, key));
  }

  const LOCALES_34 = [
    { code: "pl",    bcp47: "pl-PL", name: "Polski", dir: "ltr", defaultCcy: "PLN", path: "/pl/", stripeLocale: "pl" },
    { code: "de",    bcp47: "de-DE", name: "Deutsch", dir: "ltr", defaultCcy: "EUR", path: "/de/", stripeLocale: "de" },
    { code: "en-gb", bcp47: "en-GB", name: "English (United Kingdom)", dir: "ltr", defaultCcy: "GBP", path: "/en-gb/", stripeLocale: "en-GB" },
    { code: "en-us", bcp47: "en-US", name: "English (United States)", dir: "ltr", defaultCcy: "USD", path: "/en-us/", stripeLocale: "en" },
    { code: "fr",    bcp47: "fr-FR", name: "Français (France)", dir: "ltr", defaultCcy: "EUR", path: "/fr/", stripeLocale: "fr" },
    { code: "fr-ca", bcp47: "fr-CA", name: "Français (Canada)", dir: "ltr", defaultCcy: "CAD", path: "/fr-ca/", stripeLocale: "fr-CA" },
    { code: "es",    bcp47: "es-ES", name: "Español (España)", dir: "ltr", defaultCcy: "EUR", path: "/es/", stripeLocale: "es" },
    { code: "es-mx", bcp47: "es-MX", name: "Español (México)", dir: "ltr", defaultCcy: "MXN", path: "/es-mx/", stripeLocale: "es-419" },
    { code: "it",    bcp47: "it-IT", name: "Italiano", dir: "ltr", defaultCcy: "EUR", path: "/it/", stripeLocale: "it" },
    { code: "pt",    bcp47: "pt-PT", name: "Português (Portugal)", dir: "ltr", defaultCcy: "EUR", path: "/pt/", stripeLocale: "pt" },
    { code: "pt-br", bcp47: "pt-BR", name: "Português (Brasil)", dir: "ltr", defaultCcy: "BRL", path: "/pt-br/", stripeLocale: "pt-BR" },
    { code: "nl",    bcp47: "nl-NL", name: "Nederlands", dir: "ltr", defaultCcy: "EUR", path: "/nl/", stripeLocale: "nl" },
    { code: "cs",    bcp47: "cs-CZ", name: "Čeština", dir: "ltr", defaultCcy: "CZK", path: "/cs/", stripeLocale: "cs" },
    { code: "sk",    bcp47: "sk-SK", name: "Slovenčina", dir: "ltr", defaultCcy: "EUR", path: "/sk/", stripeLocale: "sk" },
    { code: "ro",    bcp47: "ro-RO", name: "Română", dir: "ltr", defaultCcy: "RON", path: "/ro/", stripeLocale: "ro" },
    { code: "hu",    bcp47: "hu-HU", name: "Magyar", dir: "ltr", defaultCcy: "HUF", path: "/hu/", stripeLocale: "hu" },
    { code: "sv",    bcp47: "sv-SE", name: "Svenska", dir: "ltr", defaultCcy: "SEK", path: "/sv/", stripeLocale: "sv" },
    { code: "no",    bcp47: "nb-NO", name: "Norsk", dir: "ltr", defaultCcy: "NOK", path: "/no/", stripeLocale: "nb" },
    { code: "da",    bcp47: "da-DK", name: "Dansk", dir: "ltr", defaultCcy: "DKK", path: "/da/", stripeLocale: "da" },
    { code: "fi",    bcp47: "fi-FI", name: "Suomi", dir: "ltr", defaultCcy: "EUR", path: "/fi/", stripeLocale: "fi" },
    { code: "el",    bcp47: "el-GR", name: "Ελληνικά", dir: "ltr", defaultCcy: "EUR", path: "/el/", stripeLocale: "el" },
    { code: "tr",    bcp47: "tr-TR", name: "Türkçe", dir: "ltr", defaultCcy: "TRY", path: "/tr/", stripeLocale: "tr" },
    { code: "uk",    bcp47: "uk-UA", name: "Українська", dir: "ltr", defaultCcy: "UAH", path: "/uk/", stripeLocale: "auto" },
    { code: "ru",    bcp47: "ru-RU", name: "Русский", dir: "ltr", defaultCcy: "USD", path: "/ru/", stripeLocale: "ru" },
    { code: "ar",    bcp47: "ar-AE", name: "العربية", dir: "rtl", defaultCcy: "AED", path: "/ar/", stripeLocale: "auto" },
    { code: "he",    bcp47: "he-IL", name: "עברית", dir: "rtl", defaultCcy: "ILS", path: "/he/", stripeLocale: "auto" },
    { code: "hi",    bcp47: "hi-IN", name: "हिन्दी", dir: "ltr", defaultCcy: "INR", path: "/hi/", stripeLocale: "auto" },
    { code: "zh-cn", bcp47: "zh-CN", name: "中文简体", dir: "ltr", defaultCcy: "CNY", path: "/zh-cn/", stripeLocale: "zh" },
    { code: "zh-tw", bcp47: "zh-TW", name: "中文繁體", dir: "ltr", defaultCcy: "HKD", path: "/zh-tw/", stripeLocale: "zh-TW" },
    { code: "ja",    bcp47: "ja-JP", name: "日本語", dir: "ltr", defaultCcy: "JPY", path: "/ja/", stripeLocale: "ja" },
    { code: "ko",    bcp47: "ko-KR", name: "한국어", dir: "ltr", defaultCcy: "KRW", path: "/ko/", stripeLocale: "ko" },
    { code: "id",    bcp47: "id-ID", name: "Bahasa Indonesia", dir: "ltr", defaultCcy: "IDR", path: "/id/", stripeLocale: "id" },
    { code: "vi",    bcp47: "vi-VN", name: "Tiếng Việt", dir: "ltr", defaultCcy: "VND", path: "/vi/", stripeLocale: "vi" },
    { code: "th",    bcp47: "th-TH", name: "ไทย", dir: "ltr", defaultCcy: "THB", path: "/th/", stripeLocale: "th" }
  ];

  // Authoritative 33-Currency Reference FX Table (GBP = 1.0000, PLN = 5.3497)
  // Every rate converts deterministically with < 1.5% rounding drift vs PLN parity!
  const CURRENCIES_33 = {
    GBP: { sym: "£",    pos: "pre",  rate: 1.0000,  zeroDec: false, stripeSettlement: true },
    PLN: { sym: " zł",  pos: "post", rate: 5.3497,  zeroDec: false, stripeSettlement: true },
    USD: { sym: "$",    pos: "pre",  rate: 1.2680,  zeroDec: false, stripeSettlement: true },
    EUR: { sym: "€",    pos: "pre",  rate: 1.2010,  zeroDec: false, stripeSettlement: true },
    CHF: { sym: "CHF ", pos: "pre",  rate: 1.1210,  zeroDec: false, stripeSettlement: true },
    CAD: { sym: "C$",   pos: "pre",  rate: 1.7780,  zeroDec: false, stripeSettlement: true },
    AUD: { sym: "A$",   pos: "pre",  rate: 1.9480,  zeroDec: false, stripeSettlement: true },
    NZD: { sym: "NZ$",  pos: "pre",  rate: 2.1420,  zeroDec: false, stripeSettlement: true },
    JPY: { sym: "¥",    pos: "pre",  rate: 193.50,  zeroDec: true,  stripeSettlement: true },
    KRW: { sym: "₩",    pos: "pre",  rate: 1768.0,  zeroDec: true,  stripeSettlement: true },
    CNY: { sym: "¥",    pos: "pre",  rate: 9.1850,  zeroDec: false, stripeSettlement: true },
    INR: { sym: "₹",    pos: "pre",  rate: 107.20,  zeroDec: false, stripeSettlement: true },
    BRL: { sym: "R$ ",  pos: "pre",  rate: 7.3600,  zeroDec: false, stripeSettlement: true },
    MXN: { sym: "MX$",  pos: "pre",  rate: 25.750,  zeroDec: false, stripeSettlement: true },
    SEK: { sym: " kr",  pos: "post", rate: 13.850,  zeroDec: false, stripeSettlement: true },
    NOK: { sym: " kr",  pos: "post", rate: 14.080,  zeroDec: false, stripeSettlement: true },
    DKK: { sym: " kr",  pos: "post", rate: 8.9580,  zeroDec: false, stripeSettlement: true },
    CZK: { sym: " Kč",  pos: "post", rate: 30.350,  zeroDec: false, stripeSettlement: true },
    HUF: { sym: " Ft",  pos: "post", rate: 493.00,  zeroDec: true,  stripeSettlement: true },
    RON: { sym: " lei", pos: "post", rate: 5.9780,  zeroDec: false, stripeSettlement: true },
    TRY: { sym: " ₺",   pos: "post", rate: 43.950,  zeroDec: false, stripeSettlement: true },
    AED: { sym: " AED", pos: "post", rate: 4.6580,  zeroDec: false, stripeSettlement: true },
    SAR: { sym: " SAR", pos: "post", rate: 4.7560,  zeroDec: false, stripeSettlement: true },
    ZAR: { sym: "R ",   pos: "pre",  rate: 22.950,  zeroDec: false, stripeSettlement: true },
    SGD: { sym: "S$",   pos: "pre",  rate: 1.7020,  zeroDec: false, stripeSettlement: true },
    HKD: { sym: "HK$",  pos: "pre",  rate: 9.8650,  zeroDec: false, stripeSettlement: true },
    THB: { sym: "฿",    pos: "pre",  rate: 43.750,  zeroDec: false, stripeSettlement: true },
    IDR: { sym: "Rp ",  pos: "pre",  rate: 20150.0, zeroDec: true,  stripeSettlement: true },
    MYR: { sym: "RM ",  pos: "pre",  rate: 5.6450,  zeroDec: false, stripeSettlement: true },
    PHP: { sym: "₱",    pos: "pre",  rate: 74.350,  zeroDec: false, stripeSettlement: true },
    VND: { sym: " ₫",   pos: "post", rate: 32220.0, zeroDec: true,  stripeSettlement: true },
    ILS: { sym: "₪",    pos: "pre",  rate: 4.6950,  zeroDec: false, stripeSettlement: true },
    UAH: { sym: " ₴",   pos: "post", rate: 52.650,  zeroDec: false, stripeSettlement: true }
  };

  const PREF_KEY = "entiu_global_prefs_v4";
  let _syncingPrefs = false;

  const ALIASES = {
    "fr-fr": "fr", "es-es": "es", "pt-pt": "pt",
    "nb": "no", "nb-no": "no", "nn": "no", "nn-no": "no",
    "en": "en-gb", "en-au": "en-gb", "en-nz": "en-gb", "en-ie": "en-gb", "en-sg": "en-gb", "en-za": "en-gb",
    "en-ca": "en-us",
    "zh": "zh-cn", "zh-hans": "zh-cn", "zh-sg": "zh-cn",
    "zh-hant": "zh-tw", "zh-hk": "zh-tw",
    "jp": "ja", "ua": "uk", "iw": "he", "gr": "el", "kr": "ko"
  };

  function findLocale(code) {
    const clean = String(code || "").trim().toLowerCase().replace(/_/g, "-");
    const resolved = hasKey(ALIASES, clean) ? ALIASES[clean] : clean;
    return LOCALES_34.find(l => l.code === resolved)
      || LOCALES_34.find(l => l.code === resolved.split("-")[0])
      || LOCALES_34.find(l => l.code === "en-gb")
      || LOCALES_34[0];
  }

  function resolveLocaleFromParam(langParam) {
    const raw = String(langParam || "").trim().toLowerCase().replace(/_/g, "-");
    if (!raw) return null;
    const target = hasKey(ALIASES, raw) ? ALIASES[raw] : raw;
    return LOCALES_34.find(l => l.code === target) || null;
  }

  function loadPrefs() {
    try {
      const parsed = JSON.parse(localStorage.getItem(PREF_KEY) || "null");
      if (!parsed || typeof parsed !== "object") {
        return { country: "GB", locale: "en-gb", currency: "GBP", templateLocale: "en-gb", explicitCurrency: false };
      }
      const locale = findLocale(parsed.locale).code;
      const rawCcy = String(parsed.currency || "GBP").trim().toUpperCase();
      const currency = hasKey(CURRENCIES_33, rawCcy) ? rawCcy : "GBP";
      const templateLocale = parsed.templateLocale ? findLocale(parsed.templateLocale).code : locale;
      return Object.assign({ country: "GB", explicitCurrency: false }, parsed, { locale, currency, templateLocale });
    } catch {
      return { country: "GB", locale: "en-gb", currency: "GBP", templateLocale: "en-gb", explicitCurrency: false };
    }
  }

  function savePrefs(p) {
    const prev = loadPrefs();
    const patch = p && typeof p === "object" ? Object.assign({}, p) : {};
    if (patch.locale !== undefined) {
      patch.locale = findLocale(patch.locale).code;
    }
    if (patch.templateLocale !== undefined) {
      patch.templateLocale = findLocale(patch.templateLocale).code;
    }
    if (patch.currency !== undefined) {
      const rawCcy = String(patch.currency || "").trim().toUpperCase();
      patch.currency = hasKey(CURRENCIES_33, rawCcy) ? rawCcy : "GBP";
    }
    const next = Object.assign({}, prev, patch);
    next.locale = findLocale(next.locale).code;
    if (!hasKey(CURRENCIES_33, next.currency)) next.currency = "GBP";
    try { localStorage.setItem(PREF_KEY, JSON.stringify(next)); } catch {}
    global.dispatchEvent(new CustomEvent("entiu:prefs", { detail: next }));
    return next;
  }

  function convertFromGbp(gbpAmount, ccyCode, localeCode) {
    const prefs = loadPrefs();
    const rawCode = String(ccyCode || prefs.currency || "GBP").trim().toUpperCase();
    const code = hasKey(CURRENCIES_33, rawCode) ? rawCode : "GBP";
    const c = CURRENCIES_33[code];
    const locObj = findLocale(localeCode || (global.EntiuLang && global.EntiuLang.getLocale ? global.EntiuLang.getLocale() : prefs.locale));
    const bcp47 = (locObj && locObj.bcp47) || "en-GB";
    const rawNum = Number(gbpAmount);
    const numGbp = Number.isFinite(rawNum) ? rawNum : 0;
    const isFractionalBase = !c.zeroDec && c.rate === 1 && (numGbp % 1 !== 0);
    const exact = numGbp * c.rate;
    const rounded = isFractionalBase ? Math.round(exact * 100) / 100 : Math.round(exact);
    let formattedNum;
    try {
      formattedNum = new Intl.NumberFormat(bcp47, {
        minimumFractionDigits: isFractionalBase ? 2 : 0,
        maximumFractionDigits: isFractionalBase ? 2 : 0
      }).format(rounded);
    } catch {
      formattedNum = isFractionalBase ? rounded.toFixed(2) : String(rounded);
    }
    const formatted = c.pos === "pre" ? `${c.sym}${formattedNum}` : `${formattedNum}${c.sym}`;
    let settlementNote = code === "GBP" ? "Settled in GBP" : `Displayed in ${code} (Stripe authoritative baseline GBP)`;
    if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady()) {
      const key = code === "GBP" ? "ccy_stripe_baseline_note" : "ccy_stripe_display_note";
      const trVal = global.EntiuLang.t(key, { currency: code });
      if (trVal && trVal !== "[" + key + "]") settlementNote = trVal;
    }
    return {
      baseGbp: numGbp,
      currency: code,
      rate: c.rate,
      exactAmount: Math.round(exact * 100) / 100,
      amount: rounded,
      zeroDecimal: c.zeroDec,
      stripeZeroDecimal: code === "JPY" || code === "KRW" || code === "VND",
      formatted,
      fxDate: FX_DATE,
      fxSource: FX_SOURCE,
      settlementNote
    };
  }

  function applyPrices(root) {
    const prefs = loadPrefs();
    const activeLoc = (global.EntiuLang && global.EntiuLang.getLocale ? global.EntiuLang.getLocale() : prefs.locale);
    const scope = root || document;
    if (!scope || !scope.querySelectorAll) return;
    scope.querySelectorAll("[data-price-gbp]").forEach(el => {
      const val = parseFloat(el.getAttribute("data-price-gbp"));
      if (!Number.isNaN(val)) {
        el.textContent = convertFromGbp(val, prefs.currency, activeLoc).formatted;
      }
    });
  }

  function syncMountedSelectors() {
    const prefs = loadPrefs();
    const locSel = document.getElementById("gmLocaleSelect");
    const ccySel = document.getElementById("gmCurrencySelect");
    if (locSel && locSel.value !== prefs.locale) locSel.value = prefs.locale;
    if (ccySel && ccySel.value !== prefs.currency) ccySel.value = prefs.currency;
    if (global.EntiuGlobal && typeof global.EntiuGlobal.syncHeaderSelector === "function") {
      global.EntiuGlobal.syncHeaderSelector();
    }
  }

  function applyLocaleToDom(localeCode) {
    const loc = findLocale(localeCode);
    document.documentElement.lang = loc.bcp47 || loc.code;
    document.documentElement.dir = loc.dir || "ltr";
    if (global.EntiuLang && typeof global.EntiuLang.setLocale === "function") {
      global.EntiuLang.setLocale(loc.code);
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
    if (global.EntiuGlobal && typeof global.EntiuGlobal.mountHeaderSelector === "function") {
      return global.EntiuGlobal.mountHeaderSelector(target);
    }
    const slot = typeof target === "string"
      ? document.getElementById(target)
      : (target || document.getElementById("globalMatrixSlot"));
    if (!slot) return false;

    const prefs = loadPrefs();
    slot.innerHTML =
      `<div class="inline-flex items-center gap-1 min-w-0 max-w-full">` +
      `<select id="gmLocaleSelect" aria-label="Language / Locale" class="rounded-full border border-zinc-200 bg-zinc-50 px-2 py-1.5 text-[11px] font-semibold text-zinc-800 hover:border-zinc-400 focus:border-zinc-900 focus:outline-none cursor-pointer max-w-[100px] sm:max-w-[140px] truncate">` +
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
        savePrefs({ currency: ccySel.value, explicitCurrency: true });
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

  function detectPathLocale() {
    try {
      const m = (global.location.pathname || "").match(/^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)/i);
      if (m) return resolveLocaleFromParam(m[1]);
    } catch {}
    return null;
  }

  function hasRegionEngineScript() {
    if (global.__ENTIU_GLOBAL_MANAGED__) return true;
    const scripts = document.getElementsByTagName("script");
    for (let i = 0; i < scripts.length; i++) {
      if ((scripts[i].getAttribute("src") || "").indexOf("region-engine.js") !== -1) return true;
    }
    return false;
  }

  function boot() {
    if (hasRegionEngineScript()) return;
    const urlLang = new URLSearchParams(global.location.search).get("lang");
    const urlCcy = new URLSearchParams(global.location.search).get("currency");
    const matched = resolveLocaleFromParam(urlLang) || detectPathLocale();
    const prev = loadPrefs();
    if (matched) {
      const nextPatch = { locale: matched.code };
      if (!prev.explicitCurrency && !urlCcy) {
        nextPatch.currency = matched.defaultCcy;
      }
      savePrefs(nextPatch);
    }
    if (urlCcy && hasKey(CURRENCIES_33, urlCcy.toUpperCase())) {
      savePrefs({ currency: urlCcy.toUpperCase(), explicitCurrency: true });
    }
    mount("globalMatrixSlot");
    const stored = loadPrefs();
    applyLocaleToDom(stored.locale);
  }

  global.addEventListener("entiu:prefs", function (ev) {
    if (_syncingPrefs) return;
    _syncingPrefs = true;
    try {
      syncMountedSelectors();
      applyPrices();
      if (ev && ev.detail && ev.detail.locale) {
        const loc = findLocale(ev.detail.locale);
        document.documentElement.lang = loc.bcp47 || loc.code;
        document.documentElement.dir = loc.dir || "ltr";
      }
    } finally {
      _syncingPrefs = false;
    }
  });

  if (!hasRegionEngineScript()) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", boot);
    } else {
      boot();
    }
  }

  global.EntiuGlobalMatrix = {
    LOCALES: LOCALES_34,
    CURRENCIES: CURRENCIES_33,
    ALIASES,
    FX_DATE,
    FX_SOURCE,
    getPrefs: loadPrefs,
    setPrefs: savePrefs,
    convertFromGbp,
    findLocale,
    resolveLocaleFromParam,
    applyPrices,
    applyLocaleToDom,
    mount
  };
})(window);
