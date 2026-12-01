/* ENTIU GLOBAL 4.2 — Central ENTIU GLOBAL LANGUAGE ENGINE (34 Locales, Lazy JSON, Plural, Interpolation, RTL, Zero Silent Fallback) */
(function (global) {
  "use strict";

  const VERSION = "4.2.0";
  const CACHE_PREFIX = "entiu_dict_v42_";
  const OVERRIDE_PREFIX = "entiu_dict_override_v42_";
  const memCache = Object.create(null);
  const listeners = [];
  let activeLocale = "en-gb";
  let activeDict = null;
  let loadSeq = 0;

  global.__ENTIU_MISSING_KEYS__ = [];

  const LOCALE_META = {
    "en-us": { bcp47: "en-US", dir: "ltr", fontUrl: "" },
    "en-gb": { bcp47: "en-GB", dir: "ltr", fontUrl: "" },
    "pl":    { bcp47: "pl-PL", dir: "ltr", fontUrl: "" },
    "de":    { bcp47: "de-DE", dir: "ltr", fontUrl: "" },
    "fr-fr": { bcp47: "fr-FR", dir: "ltr", fontUrl: "" },
    "es-es": { bcp47: "es-ES", dir: "ltr", fontUrl: "" },
    "es-mx": { bcp47: "es-MX", dir: "ltr", fontUrl: "" },
    "it":    { bcp47: "it-IT", dir: "ltr", fontUrl: "" },
    "pt-pt": { bcp47: "pt-PT", dir: "ltr", fontUrl: "" },
    "pt-br": { bcp47: "pt-BR", dir: "ltr", fontUrl: "" },
    "nl":    { bcp47: "nl-NL", dir: "ltr", fontUrl: "" },
    "fr-ca": { bcp47: "fr-CA", dir: "ltr", fontUrl: "" },
    "cs":    { bcp47: "cs-CZ", dir: "ltr", fontUrl: "" },
    "sk":    { bcp47: "sk-SK", dir: "ltr", fontUrl: "" },
    "ro":    { bcp47: "ro-RO", dir: "ltr", fontUrl: "" },
    "hu":    { bcp47: "hu-HU", dir: "ltr", fontUrl: "" },
    "sv":    { bcp47: "sv-SE", dir: "ltr", fontUrl: "" },
    "nb":    { bcp47: "nb-NO", dir: "ltr", fontUrl: "" },
    "da":    { bcp47: "da-DK", dir: "ltr", fontUrl: "" },
    "fi":    { bcp47: "fi-FI", dir: "ltr", fontUrl: "" },
    "el":    { bcp47: "el-GR", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap" },
    "tr":    { bcp47: "tr-TR", dir: "ltr", fontUrl: "" },
    "uk":    { bcp47: "uk-UA", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap" },
    "ru":    { bcp47: "ru-RU", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap" },
    "ar":    { bcp47: "ar-AE", dir: "rtl", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;600;700;800&display=swap" },
    "he":    { bcp47: "he-IL", dir: "rtl", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Hebrew:wght@400;600;700;800&display=swap" },
    "hi":    { bcp47: "hi-IN", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&display=swap" },
    "zh-cn": { bcp47: "zh-CN", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700;800&display=swap" },
    "zh-tw": { bcp47: "zh-TW", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;600;700;800&display=swap" },
    "ja":    { bcp47: "ja-JP", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;600;700;800&display=swap" },
    "ko":    { bcp47: "ko-KR", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap" },
    "id":    { bcp47: "id-ID", dir: "ltr", fontUrl: "" },
    "vi":    { bcp47: "vi-VN", dir: "ltr", fontUrl: "" },
    "th":    { bcp47: "th-TH", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;600;700;800&display=swap" }
  };

  const ALIASES = {
    "en": "en-gb", "en-au": "en-gb", "en-ca": "en-us",
    "fr": "fr-fr", "es": "es-es", "pt": "pt-pt",
    "zh": "zh-cn", "zh-hans": "zh-cn", "zh-hant": "zh-tw",
    "no": "nb", "jp": "ja", "ua": "uk", "iw": "he"
  };

  function normalizeLocale(code) {
    const clean = String(code || "").trim().toLowerCase().replace(/_/g, "-");
    if (LOCALE_META[clean]) return clean;
    if (ALIASES[clean]) return ALIASES[clean];
    const base = clean.split("-")[0];
    if (LOCALE_META[base]) return base;
    if (ALIASES[base]) return ALIASES[base];
    return "en-gb";
  }

  function resolveRootPrefix() {
    const scripts = document.getElementsByTagName("script");
    for (let i = 0; i < scripts.length; i++) {
      const src = scripts[i].getAttribute("src") || "";
      const idx = src.indexOf("js/lang-engine.js");
      if (idx !== -1) {
        return src.slice(0, idx);
      }
    }
    const p = (global.location && global.location.pathname) || "/";
    if (/^\/(products|blog|legal|guides|uk-trades|en-us|en-gb|pl|de|fr-fr|fr-ca|fr|es-es|es-mx|es|it|pt-pt|pt-br|nl|cs|sk|ro|hu|sv|nb|da|fi|el|tr|uk|ru|ar|he|hi|zh-cn|zh-tw|ja|ko|id|vi|th)\//.test(p)) {
      return "../";
    }
    return "";
  }

  function ensureScriptFont(meta) {
    if (!meta || !meta.fontUrl) return;
    const id = "entiu-script-font";
    let link = document.getElementById(id);
    if (!link) {
      link = document.createElement("link");
      link.id = id;
      link.rel = "stylesheet";
      document.head.appendChild(link);
    }
    if (link.href !== meta.fontUrl) link.href = meta.fontUrl;
  }

  function ensureRtlStylesheet(isRtl) {
    const id = "entiu-rtl-css";
    let link = document.getElementById(id);
    if (isRtl) {
      if (!link) {
        link = document.createElement("link");
        link.id = id;
        link.rel = "stylesheet";
        link.href = resolveRootPrefix() + "css/rtl.css?v=" + VERSION;
        document.head.appendChild(link);
      }
    } else if (link) {
      link.remove();
    }
  }

  function getLocalOverrides(locale) {
    try {
      const raw = localStorage.getItem(OVERRIDE_PREFIX + locale);
      const parsed = raw ? JSON.parse(raw) : null;
      return parsed && typeof parsed === "object" ? parsed : null;
    } catch {
      return null;
    }
  }

  async function fetchDictionary(locale) {
    const code = normalizeLocale(locale);
    if (memCache[code]) {
      const ov = getLocalOverrides(code);
      return ov ? Object.assign({}, memCache[code], ov) : memCache[code];
    }
    try {
      const cached = sessionStorage.getItem(CACHE_PREFIX + code);
      if (cached) {
        const parsed = JSON.parse(cached);
        if (parsed && parsed._meta && parsed._meta.version === VERSION) {
          memCache[code] = parsed;
          const ov = getLocalOverrides(code);
          return ov ? Object.assign({}, parsed, ov) : parsed;
        }
      }
    } catch {}

    const url = resolveRootPrefix() + "locales/" + code + ".json?v=" + VERSION;
    const res = await fetch(url, { cache: "default" });
    if (!res.ok) throw new Error("Failed to load locale dictionary: " + code + " (HTTP " + res.status + ")");
    const data = await res.json();
    memCache[code] = data;
    try { sessionStorage.setItem(CACHE_PREFIX + code, JSON.stringify(data)); } catch {}
    const ov = getLocalOverrides(code);
    return ov ? Object.assign({}, data, ov) : data;
  }

  function interpolate(str, vars) {
    if (!vars || typeof str !== "string") return str;
    return str.replace(/\{([a-zA-Z0-9_]+)\}/g, function (m, k) {
      return vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m;
    });
  }

  function getPriceVars() {
    const GM = global.EntiuGlobalMatrix;
    const ccy = GM && GM.getPrefs ? GM.getPrefs().currency : "GBP";
    const zip = GM && GM.convertFromGbp ? GM.convertFromGbp(15, ccy).formatted : "£15";
    const turnkey = GM && GM.convertFromGbp ? GM.convertFromGbp(60, ccy).formatted : "£60";
    return { zip, turnkey, currency: ccy, count: 60 };
  }

  function t(key, vars) {
    const dict = activeDict;
    if (!dict || typeof dict[key] !== "string" || !dict[key].trim()) {
      if (dict && !global.__ENTIU_MISSING_KEYS__.includes(activeLocale + ":" + key)) {
        global.__ENTIU_MISSING_KEYS__.push(activeLocale + ":" + key);
      }
      return "[" + key + "]";
    }
    const merged = Object.assign(getPriceVars(), vars || {});
    return interpolate(dict[key], merged);
  }

  function formatDate(dateVal, opts) {
    const meta = LOCALE_META[activeLocale] || LOCALE_META["en-gb"];
    try {
      return new Intl.DateTimeFormat(meta.bcp47, opts || { year: "numeric", month: "short", day: "numeric" }).format(new Date(dateVal));
    } catch {
      return String(dateVal);
    }
  }

  function formatNumber(num, opts) {
    const meta = LOCALE_META[activeLocale] || LOCALE_META["en-gb"];
    try {
      return new Intl.NumberFormat(meta.bcp47, opts).format(Number(num));
    } catch {
      return String(num);
    }
  }

  function pluralRule(count) {
    const meta = LOCALE_META[activeLocale] || LOCALE_META["en-gb"];
    try {
      return new Intl.PluralRules(meta.bcp47).select(Number(count));
    } catch {
      return Number(count) === 1 ? "one" : "other";
    }
  }

  function applyDom(root) {
    if (!activeDict) return;
    const scope = root || document;
    if (!scope || !scope.querySelectorAll) return;

    scope.querySelectorAll("[data-t]").forEach(function (el) {
      const key = el.getAttribute("data-t");
      if (!key) return;
      let vars = {};
      const rawVars = el.getAttribute("data-t-vars");
      if (rawVars) {
        try { vars = JSON.parse(rawVars); } catch {}
      }
      const priceGbp = el.getAttribute("data-t-price-gbp");
      if (priceGbp && global.EntiuGlobalMatrix) {
        vars.price = global.EntiuGlobalMatrix.convertFromGbp(parseFloat(priceGbp)).formatted;
      }
      const val = t(key, vars);
      if (val && val !== "[" + key + "]") {
        el.textContent = val;
      }
    });

    scope.querySelectorAll("[data-t-placeholder]").forEach(function (el) {
      const key = el.getAttribute("data-t-placeholder");
      const val = t(key);
      if (val && val !== "[" + key + "]") el.setAttribute("placeholder", val);
    });

    scope.querySelectorAll("[data-t-aria]").forEach(function (el) {
      const key = el.getAttribute("data-t-aria");
      const val = t(key);
      if (val && val !== "[" + key + "]") el.setAttribute("aria-label", val);
    });

    scope.querySelectorAll("[data-t-title]").forEach(function (el) {
      const key = el.getAttribute("data-t-title");
      const val = t(key);
      if (val && val !== "[" + key + "]") el.setAttribute("title", val);
    });

    // Propagate active locale cleanly across internal links without overriding explicit regional hubs
    scope.querySelectorAll("a[data-preserve-lang]").forEach(function (a) {
      const href = a.getAttribute("href");
      if (!href || href.startsWith("#") || href.startsWith("mailto:") || href.startsWith("http")) return;
      try {
        const u = global.EntiuGlobalMatrix?.regionalUrl ? global.EntiuGlobalMatrix.regionalUrl(href,activeLocale) : new URL(href,document.baseURI || global.location.href);
        if(!global.EntiuGlobalMatrix?.regionalUrl)u.searchParams.set("lang",activeLocale);
        a.setAttribute("href", u.pathname + u.search + u.hash);
      } catch {}
    });
  }

  async function setLocale(code, options) {
    const seq = ++loadSeq;
    const norm = normalizeLocale(code);
    const meta = LOCALE_META[norm] || LOCALE_META["en-gb"];
    const dict = await fetchDictionary(norm);
    if (seq !== loadSeq) return dict;

    activeLocale = norm;
    activeDict = dict;
    document.documentElement.removeAttribute("data-locale-error");
    document.documentElement.lang = meta.bcp47;
    document.documentElement.setAttribute("data-locale", norm);
    document.documentElement.dir = meta.dir;
    ensureScriptFont(meta);
    ensureRtlStylesheet(meta.dir === "rtl");

    applyDom(document);

    // Notify listeners & dynamic UI components (Cart, Consent, Portal, Marketplace)
    const detail = { locale: norm, bcp47: meta.bcp47, dir: meta.dir, dict };
    listeners.forEach(fn => { try { fn(detail); } catch (_) {} });
    global.dispatchEvent(new CustomEvent("entiu:lang", { detail }));
    return dict;
  }

  function detectInitialLocale() {
    // Priority 1: Explicit regional path; legacy query is only a fallback.
    try {
      const m = (global.location.pathname || "").match(/^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)/i);
      if (m && (LOCALE_META[m[1].toLowerCase()] || ALIASES[m[1].toLowerCase()])) {
        return normalizeLocale(m[1]);
      }
    } catch {}
    // Priority 2: Explicit URL ?lang= parameter
    try {
      const urlLang = new URLSearchParams(global.location.search).get("lang");
      if (urlLang) {
        const key = String(urlLang).toLowerCase().replace(/_/g, "-");
        if (LOCALE_META[key] || ALIASES[key]) return normalizeLocale(key);
      }
    } catch {}
    // Priority 3: User saved preference in localStorage
    try {
      const raw = JSON.parse(localStorage.getItem("entiu_global_prefs_v4") || "null");
      if (raw && raw.locale) return normalizeLocale(raw.locale);
    } catch {}
    // Priority 4: Browser navigator.languages
    try {
      const navList = navigator.languages || (navigator.language ? [navigator.language] : []);
      for (let i = 0; i < navList.length; i++) {
        const cand = String(navList[i] || "").toLowerCase();
        if (LOCALE_META[cand]) return cand;
        if (ALIASES[cand]) return ALIASES[cand];
        const base = cand.split("-")[0];
        if (LOCALE_META[base]) return base;
        if (ALIASES[base]) return ALIASES[base];
      }
    } catch {}
    // Priority 5: Default
    return "en-gb";
  }

  function onChange(fn) {
    if (typeof fn === "function") listeners.push(fn);
  }

  function setLocalOverride(locale, key, value) {
    const code = normalizeLocale(locale);
    const cur = getLocalOverrides(code) || {};
    cur[key] = value;
    try { localStorage.setItem(OVERRIDE_PREFIX + code, JSON.stringify(cur)); } catch {}
    if (code === activeLocale && activeDict) {
      activeDict[key] = value;
      applyDom(document);
    }
  }

  global.EntiuLang = {
    VERSION,
    LOCALE_META,
    normalizeLocale,
    detectInitialLocale,
    setLocale,
    fetchDictionary,
    applyDom,
    t,
    formatDate,
    formatNumber,
    pluralRule,
    onChange,
    setLocalOverride,
    getLocale: () => activeLocale,
    getDir: () => (LOCALE_META[activeLocale] ? LOCALE_META[activeLocale].dir : "ltr"),
    getDict: () => activeDict,
    isReady: () => Boolean(activeDict)
  };

  // Re-apply interpolated price strings whenever currency changes independently
  global.addEventListener("entiu:prefs", function () {
    if (activeDict) applyDom(document);
  });

  function boot() {
    const initial = detectInitialLocale();
    setLocale(initial).catch(function (err) {
      console.error("[EntiuLang] Failed to initialize locale:", initial, err);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})(window);
