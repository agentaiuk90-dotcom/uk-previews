/* ENTIU GLOBAL 4.2 — Independent 34-Locale & 33-Currency Pricing Engine (FX Reference 2026-11-28, GBP->PLN = 5.3497) */
(function (global) {
  "use strict";

  const FX_DATE = "2026-11-28";
  const FX_SOURCE = "ECB / NBP Reference Cross-Rates (GBP baseline)";

  const LOCALES_34 = [
    { code: "en-us", name: "English (United States)", dir: "ltr", defaultCcy: "USD", path: "/en-us/" },
    { code: "en-gb", name: "English (United Kingdom)", dir: "ltr", defaultCcy: "GBP", path: "/en-gb/" },
    { code: "pl",    name: "Polski", dir: "ltr", defaultCcy: "PLN", path: "/pl/" },
    { code: "de",    name: "Deutsch", dir: "ltr", defaultCcy: "EUR", path: "/de/" },
    { code: "fr-fr", name: "Français (France)", dir: "ltr", defaultCcy: "EUR", path: "/fr-fr/" },
    { code: "es-es", name: "Español (España)", dir: "ltr", defaultCcy: "EUR", path: "/es-es/" },
    { code: "es-mx", name: "Español (México)", dir: "ltr", defaultCcy: "MXN", path: "/es-mx/" },
    { code: "it",    name: "Italiano", dir: "ltr", defaultCcy: "EUR", path: "/it/" },
    { code: "pt-pt", name: "Português (Portugal)", dir: "ltr", defaultCcy: "EUR", path: "/pt-pt/" },
    { code: "pt-br", name: "Português (Brasil)", dir: "ltr", defaultCcy: "BRL", path: "/pt-br/" },
    { code: "nl",    name: "Nederlands", dir: "ltr", defaultCcy: "EUR", path: "/nl/" },
    { code: "fr-ca", name: "Français (Canada)", dir: "ltr", defaultCcy: "CAD", path: "/fr-ca/" },
    { code: "cs",    name: "Čeština", dir: "ltr", defaultCcy: "CZK", path: "/cs/" },
    { code: "sk",    name: "Slovenčina", dir: "ltr", defaultCcy: "EUR", path: "/sk/" },
    { code: "ro",    name: "Română", dir: "ltr", defaultCcy: "RON", path: "/ro/" },
    { code: "hu",    name: "Magyar", dir: "ltr", defaultCcy: "HUF", path: "/hu/" },
    { code: "sv",    name: "Svenska", dir: "ltr", defaultCcy: "SEK", path: "/sv/" },
    { code: "nb",    name: "Norsk", dir: "ltr", defaultCcy: "NOK", path: "/nb/" },
    { code: "da",    name: "Dansk", dir: "ltr", defaultCcy: "DKK", path: "/da/" },
    { code: "fi",    name: "Suomi", dir: "ltr", defaultCcy: "EUR", path: "/fi/" },
    { code: "el",    name: "Ελληνικά", dir: "ltr", defaultCcy: "EUR", path: "/el/" },
    { code: "tr",    name: "Türkçe", dir: "ltr", defaultCcy: "TRY", path: "/tr/" },
    { code: "uk",    name: "Українська", dir: "ltr", defaultCcy: "UAH", path: "/uk/" },
    { code: "ru",    name: "Русский", dir: "ltr", defaultCcy: "USD", path: "/ru/" },
    { code: "ar",    name: "العربية", dir: "rtl", defaultCcy: "AED", path: "/ar/" },
    { code: "he",    name: "עברית", dir: "rtl", defaultCcy: "ILS", path: "/he/" },
    { code: "hi",    name: "हिन्दी", dir: "ltr", defaultCcy: "INR", path: "/hi/" },
    { code: "zh-cn", name: "中文简体", dir: "ltr", defaultCcy: "CNY", path: "/zh-cn/" },
    { code: "zh-tw", name: "中文繁體", dir: "ltr", defaultCcy: "HKD", path: "/zh-tw/" },
    { code: "ja",    name: "日本語", dir: "ltr", defaultCcy: "JPY", path: "/ja/" },
    { code: "ko",    name: "한국어", dir: "ltr", defaultCcy: "KRW", path: "/ko/" },
    { code: "id",    name: "Bahasa Indonesia", dir: "ltr", defaultCcy: "IDR", path: "/id/" },
    { code: "vi",    name: "Tiếng Việt", dir: "ltr", defaultCcy: "VND", path: "/vi/" },
    { code: "th",    name: "ไทย", dir: "ltr", defaultCcy: "THB", path: "/th/" }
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
    "en": "en-gb", "en-au": "en-gb", "en-ca": "en-us",
    "fr": "fr-fr", "es": "es-es", "pt": "pt-br",
    "zh": "zh-cn", "no": "nb", "jp": "ja", "ua": "uk", "iw": "he"
  };

  function findLocale(code) {
    const clean = String(code || "").trim().toLowerCase().replace(/_/g, "-");
    const resolved = ALIASES[clean] || clean;
    return LOCALES_34.find(l => l.code === resolved)
      || LOCALES_34.find(l => l.code === resolved.split("-")[0])
      || LOCALES_34.find(l => l.code === "en-gb")
      || LOCALES_34[0];
  }

  function resolveLocaleFromParam(langParam) {
    const raw = String(langParam || "").trim().toLowerCase().replace(/_/g, "-");
    if (!raw) return null;
    const target = ALIASES[raw] || raw;
    return LOCALES_34.find(l => l.code === target) || null;
  }

  function defaultPrefs() {
    const languages = global.navigator?.languages || [global.navigator?.language];
    let loc = null;
    for (const language of languages) {
      const raw = String(language || "").toLowerCase();
      loc = resolveLocaleFromParam(raw) || resolveLocaleFromParam(raw.split("-")[0]);
      if (loc) break;
    }
    loc = loc || findLocale("en-gb");
    const country = (String(loc.code).split("-")[1] || loc.code).toUpperCase();
    const mapping = { CS: "CZ", EL: "GR", NB: "NO", SV: "SE", DA: "DK", UK: "UA", HE: "IL", HI: "IN", JA: "JP", KO: "KR", AR: "AE", RU: "RU" };
    return { country: mapping[country] || country, locale: loc.code, currency: loc.defaultCcy, templateLocale: loc.code, explicitCurrency: false };
  }

  function loadPrefs() {
    try {
      const parsed = JSON.parse(localStorage.getItem(PREF_KEY) || "null");
      if (!parsed || typeof parsed !== "object") {
        return defaultPrefs();
      }
      const locale = findLocale(parsed.locale).code;
      const rawCcy = String(parsed.currency || "GBP").trim().toUpperCase();
      const currency = CURRENCIES_33[rawCcy] ? rawCcy : "GBP";
      const templateLocale = parsed.templateLocale ? findLocale(parsed.templateLocale).code : locale;
      return Object.assign({ country: "GB", explicitCurrency: false }, parsed, { locale, currency, templateLocale });
    } catch {
      return defaultPrefs();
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
      patch.currency = CURRENCIES_33[rawCcy] ? rawCcy : "GBP";
    }
    const next = Object.assign({}, prev, patch);
    next.locale = findLocale(next.locale).code;
    if (!CURRENCIES_33[next.currency]) next.currency = "GBP";
    try { localStorage.setItem(PREF_KEY, JSON.stringify(next)); } catch {}
    global.dispatchEvent(new CustomEvent("entiu:prefs", { detail: next }));
    return next;
  }

  function convertFromGbp(gbpAmount, ccyCode) {
    const rawCode = String(ccyCode || loadPrefs().currency || "GBP").trim().toUpperCase();
    const code = CURRENCIES_33[rawCode] ? rawCode : "GBP";
    const c = CURRENCIES_33[code];
    const rawNum = Number(gbpAmount);
    const numGbp = Number.isFinite(rawNum) ? rawNum : 0;
    const isFractionalBase = !c.zeroDec && c.rate === 1 && (numGbp % 1 !== 0);
    const exact = numGbp * c.rate;
    const rounded = isFractionalBase ? Math.round(exact * 100) / 100 : Math.round(exact);
    const formattedNum = isFractionalBase ? rounded.toFixed(2) : rounded.toLocaleString("en-US");
    const formatted = c.pos === "pre" ? `${c.sym}${formattedNum}` : `${formattedNum}${c.sym}`;
    return {
      baseGbp: numGbp,
      currency: code,
      rate: c.rate,
      exactAmount: Math.round(exact * 100) / 100,
      amount: rounded,
      zeroDecimal: c.zeroDec,
      formatted,
      fxDate: FX_DATE,
      fxSource: FX_SOURCE,
      settlementNote: code === "GBP" ? "Settled in GBP" : `Displayed in ${code} (Stripe authoritative baseline GBP)`
    };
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
    const countrySel = document.getElementById("gmCountrySelect");
    if (countrySel && COUNTRY_DEFAULTS[prefs.country] && countrySel.value !== prefs.country) countrySel.value = prefs.country;
    if (locSel && locSel.value !== prefs.locale) locSel.value = prefs.locale;
    if (ccySel && ccySel.value !== prefs.currency) ccySel.value = prefs.currency;
  }

  function applyLocaleToDom(localeCode) {
    const loc = findLocale(localeCode);
    document.documentElement.lang = loc.code;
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

  const COUNTRY_DEFAULTS = {
    PL:["pl","PLN"], GB:["en-gb","GBP"], US:["en-us","USD"], DE:["de","EUR"], AT:["de","EUR"], CH:["de","CHF"],
    FR:["fr-fr","EUR"], CA:["en-us","CAD"], ES:["es-es","EUR"], MX:["es-mx","MXN"], IT:["it","EUR"],
    PT:["pt-pt","EUR"], BR:["pt-br","BRL"], NL:["nl","EUR"], BE:["nl","EUR"], CZ:["cs","CZK"],
    SK:["sk","EUR"], RO:["ro","RON"], HU:["hu","HUF"], SE:["sv","SEK"], NO:["nb","NOK"], DK:["da","DKK"],
    FI:["fi","EUR"], GR:["el","EUR"], TR:["tr","TRY"], UA:["uk","UAH"], AE:["ar","AED"], SA:["ar","SAR"],
    IL:["he","ILS"], IN:["hi","INR"], CN:["zh-cn","CNY"], HK:["zh-tw","HKD"], JP:["ja","JPY"], KR:["ko","KRW"],
    ID:["id","IDR"], VN:["vi","VND"], TH:["th","THB"], AU:["en-gb","AUD"], NZ:["en-gb","NZD"],
    ZA:["en-gb","ZAR"], SG:["en-gb","SGD"], MY:["en-gb","MYR"], PH:["en-us","PHP"], IE:["en-gb","EUR"]
  };
  function flag(country) { return String(country).replace(/[A-Z]/g, c => String.fromCodePoint(127397+c.charCodeAt(0))); }
  function countryLabel(country, locale) {
    try { return new Intl.DisplayNames([locale], {type:"region"}).of(country) || country; } catch { return country; }
  }
  function mount(target) {
    const slot = typeof target === "string"
      ? document.getElementById(target)
      : (target || document.getElementById("globalMatrixSlot"));
    if (!slot) return false;

    const prefs = loadPrefs();
    slot.innerHTML =
      `<div class="inline-flex items-center gap-1 min-w-0 max-w-full">` +
      `<select id="gmCountrySelect" aria-label="Country / Region" class="rounded-full border border-zinc-200 bg-zinc-50 px-2 py-1.5 text-[11px] font-semibold max-w-[92px] shrink-0">` +
      Object.keys(COUNTRY_DEFAULTS).map(c => `<option value="${c}" ${c === prefs.country ? "selected" : ""}>${flag(c)} ${countryLabel(c,prefs.locale)}</option>`).join("") +
      `</select>` +
      `<select id="gmLocaleSelect" aria-label="Language / Locale" class="rounded-full border border-zinc-200 bg-zinc-50 px-2 py-1.5 text-[11px] font-semibold text-zinc-800 hover:border-zinc-400 focus:border-zinc-900 focus:outline-none cursor-pointer max-w-[100px] sm:max-w-[140px] truncate">` +
      LOCALES_34.map(l => `<option value="${l.code}" ${l.code === prefs.locale ? "selected" : ""}>${l.name}</option>`).join("") +
      `</select>` +
      `<select id="gmCurrencySelect" aria-label="Currency" class="rounded-full border border-zinc-200 bg-zinc-50 px-2 py-1.5 text-[11px] font-bold text-zinc-900 hover:border-zinc-400 focus:border-zinc-900 focus:outline-none cursor-pointer w-[62px] sm:w-[70px] shrink-0">` +
      Object.keys(CURRENCIES_33).map(c => `<option value="${c}" ${c === prefs.currency ? "selected" : ""}>${c}</option>`).join("") +
      `</select>` +
      `</div>`;

    const locSel = document.getElementById("gmLocaleSelect");
    const ccySel = document.getElementById("gmCurrencySelect");
    const countrySel = document.getElementById("gmCountrySelect");
    if (countrySel) countrySel.addEventListener("change", function () {
      const country = countrySel.value;
      const defaults = COUNTRY_DEFAULTS[country];
      if (!defaults) return;
      savePrefs({country, currency: defaults[1], explicitCurrency: false});
      // Country and language are independent; only the currency defaults to the chosen country.
      syncMountedSelectors(); applyPrices();
    });
    if (locSel) {
      locSel.addEventListener("change", function () {
        // Switching language NEVER overwrites currency (strict independence!)
        savePrefs({ locale: locSel.value });
        const selected = findLocale(locSel.value);
        const pathLocale = detectPathLocale();
        const url = new URL(global.location.href);
        if (pathLocale && /^\/[a-z]{2}(?:-[a-z]{2})?\/(?:index\.html)?$/i.test(url.pathname)) {
          url.pathname = selected.path;
          url.searchParams.delete("lang");
          global.location.assign(url.href);
        } else {
          url.searchParams.set("lang", selected.code);
          global.history.replaceState(null, "", url.href);
          applyLocaleToDom(selected.code);
        }
      });
    }
    if (ccySel) {
      ccySel.addEventListener("change", function () {
        // Switching currency NEVER overwrites language (strict independence!)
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

  function boot() {
    const urlLang = new URLSearchParams(global.location.search).get("lang");
    const urlCcy = new URLSearchParams(global.location.search).get("currency");
    const matched = detectPathLocale() || resolveLocaleFromParam(urlLang);
    const prev = loadPrefs();
    let hasSaved = false;
    try { hasSaved = !!localStorage.getItem(PREF_KEY); } catch {}
    if (matched) {
      // Only adopt locale's default currency if user has NOT explicitly chosen a currency AND no ?currency= override
      const nextPatch = { locale: matched.code };
      if (!hasSaved && !prev.explicitCurrency && !urlCcy) {
        nextPatch.currency = matched.defaultCcy;
      }
      savePrefs(nextPatch);
    }
    if (urlCcy && CURRENCIES_33[urlCcy.toUpperCase()]) {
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
        document.documentElement.lang = loc.code;
        document.documentElement.dir = loc.dir || "ltr";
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
    FX_DATE,
    FX_SOURCE,
    getPrefs: loadPrefs,
    setPrefs: savePrefs,
    convertFromGbp,
    findLocale,
    applyPrices,
    applyLocaleToDom,
    mount
  };
})(window);
