/* ENTIU GLOBAL 4.2 — Central ENTIU GLOBAL LANGUAGE ENGINE (34 Locales, Lazy JSON, Plural, Interpolation, RTL, Zero Silent Fallback) */
(function (global) {
  "use strict";

  const VERSION = "4.2.0";
  const CACHE_PREFIX = "entiu_dict_v42_";
  const OVERRIDE_PREFIX = "entiu_dict_override_v42_";
  const hasOwn = Object.prototype.hasOwnProperty;
  function hasKey(obj, key) {
    return Boolean(obj && typeof obj === "object" && hasOwn.call(obj, key));
  }
  const memCache = Object.create(null);
  const listeners = [];
  let activeLocale = "en-gb";
  let activeDict = null;
  let loadSeq = 0;
  let _inPriceVars = false;

  global.__ENTIU_MISSING_KEYS__ = [];

  const LOCALE_META = {
    "pl":    { bcp47: "pl-PL", dir: "ltr", fontUrl: "" },
    "de":    { bcp47: "de-DE", dir: "ltr", fontUrl: "" },
    "en-gb": { bcp47: "en-GB", dir: "ltr", fontUrl: "" },
    "en-us": { bcp47: "en-US", dir: "ltr", fontUrl: "" },
    "fr":    { bcp47: "fr-FR", dir: "ltr", fontUrl: "" },
    "fr-ca": { bcp47: "fr-CA", dir: "ltr", fontUrl: "" },
    "es":    { bcp47: "es-ES", dir: "ltr", fontUrl: "" },
    "es-mx": { bcp47: "es-MX", dir: "ltr", fontUrl: "" },
    "it":    { bcp47: "it-IT", dir: "ltr", fontUrl: "" },
    "pt":    { bcp47: "pt-PT", dir: "ltr", fontUrl: "" },
    "pt-br": { bcp47: "pt-BR", dir: "ltr", fontUrl: "" },
    "nl":    { bcp47: "nl-NL", dir: "ltr", fontUrl: "" },
    "cs":    { bcp47: "cs-CZ", dir: "ltr", fontUrl: "" },
    "sk":    { bcp47: "sk-SK", dir: "ltr", fontUrl: "" },
    "ro":    { bcp47: "ro-RO", dir: "ltr", fontUrl: "" },
    "hu":    { bcp47: "hu-HU", dir: "ltr", fontUrl: "" },
    "sv":    { bcp47: "sv-SE", dir: "ltr", fontUrl: "" },
    "no":    { bcp47: "nb-NO", dir: "ltr", fontUrl: "" },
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
    "fr-fr": "fr", "es-es": "es", "pt-pt": "pt",
    "nb": "no", "nb-no": "no", "nn": "no", "nn-no": "no",
    "en": "en-gb", "en-au": "en-gb", "en-nz": "en-gb", "en-ie": "en-gb", "en-sg": "en-gb", "en-za": "en-gb",
    "en-ca": "en-us",
    "zh": "zh-cn", "zh-hans": "zh-cn", "zh-sg": "zh-cn",
    "zh-hant": "zh-tw", "zh-hk": "zh-tw",
    "jp": "ja", "ua": "uk", "iw": "he", "gr": "el", "kr": "ko"
  };

  function normalizeLocale(code) {
    const clean = String(code || "").trim().toLowerCase().replace(/_/g, "-");
    if (hasKey(LOCALE_META, clean)) return clean;
    if (hasKey(ALIASES, clean)) return ALIASES[clean];
    const base = clean.split("-")[0];
    if (hasKey(LOCALE_META, base)) return base;
    if (hasKey(ALIASES, base)) return ALIASES[base];
    return "en-gb";
  }

  function resolveRootPrefix() {
    const scripts = document.getElementsByTagName("script");
    for (let i = 0; i < scripts.length; i++) {
      const src = scripts[i].getAttribute("src") || "";
      for (const marker of ["js/region-engine.js", "js/lang-engine.js", "js/global-matrix.js"]) {
        const idx = src.indexOf(marker);
        if (idx !== -1) {
          return src.slice(0, idx);
        }
      }
    }
    const p = (global.location && global.location.pathname) || "/";
    const segs = p.split("/").filter(Boolean);
    const dirDepth = p.endsWith("/") ? segs.length : Math.max(0, segs.length - 1);
    return dirDepth > 0 ? "../".repeat(dirDepth) : "";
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
    if (hasKey(memCache, code)) {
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
      return (hasKey(vars, k) && vars[k] !== undefined && vars[k] !== null) ? String(vars[k]) : m;
    });
  }

  function getPriceVars() {
    const EG = global.EntiuGlobal;
    const GM = global.EntiuGlobalMatrix;
    const ccy = (EG && EG.getState ? EG.getState().currency : null) || (GM && GM.getPrefs ? GM.getPrefs().currency : "GBP");
    const zip = (EG && EG.formatPrice)
      ? EG.formatPrice(15, ccy, activeLocale)
      : (GM && GM.convertFromGbp ? GM.convertFromGbp(15, ccy, activeLocale).formatted : "£15");
    const turnkey = (EG && EG.formatPrice)
      ? EG.formatPrice(60, ccy, activeLocale)
      : (GM && GM.convertFromGbp ? GM.convertFromGbp(60, ccy, activeLocale).formatted : "£60");
    return { zip, turnkey, currency: ccy, count: 60 };
  }

  function t(key, vars) {
    const dict = activeDict;
    if (!dict || !hasKey(dict, key) || typeof dict[key] !== "string" || !dict[key].trim()) {
      if (dict && !global.__ENTIU_MISSING_KEYS__.includes(activeLocale + ":" + key)) {
        global.__ENTIU_MISSING_KEYS__.push(activeLocale + ":" + key);
      }
      return "[" + key + "]";
    }
    const raw = dict[key];
    if (_inPriceVars || raw.indexOf("{") === -1 || !/\{(zip|turnkey|currency|count)\}/.test(raw)) {
      return vars ? interpolate(raw, vars) : raw;
    }
    _inPriceVars = true;
    try {
      const merged = Object.assign(getPriceVars(), vars || {});
      return interpolate(raw, merged);
    } finally {
      _inPriceVars = false;
    }
  }

  function formatDate(dateVal, opts) {
    const meta = hasKey(LOCALE_META, activeLocale) ? LOCALE_META[activeLocale] : LOCALE_META["en-gb"];
    try {
      return new Intl.DateTimeFormat(meta.bcp47, opts || { year: "numeric", month: "short", day: "numeric" }).format(new Date(dateVal));
    } catch {
      return String(dateVal);
    }
  }

  function formatNumber(num, opts) {
    const meta = hasKey(LOCALE_META, activeLocale) ? LOCALE_META[activeLocale] : LOCALE_META["en-gb"];
    try {
      return new Intl.NumberFormat(meta.bcp47, opts).format(Number(num));
    } catch {
      return String(num);
    }
  }

  function pluralRule(count) {
    const meta = hasKey(LOCALE_META, activeLocale) ? LOCALE_META[activeLocale] : LOCALE_META["en-gb"];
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
      if (priceGbp) {
        if (global.EntiuGlobal && global.EntiuGlobal.formatPrice) {
          vars.price = global.EntiuGlobal.formatPrice(parseFloat(priceGbp), null, activeLocale);
        } else if (global.EntiuGlobalMatrix) {
          vars.price = global.EntiuGlobalMatrix.convertFromGbp(parseFloat(priceGbp), null, activeLocale).formatted;
        }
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
    const pathLocMatch = ((global.location && global.location.pathname) || "").match(/^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)/i);
    const pathSeg = pathLocMatch ? pathLocMatch[1].toLowerCase() : "";
    const onStaticHub = Boolean(pathSeg && (hasKey(LOCALE_META, pathSeg) || hasKey(ALIASES, pathSeg)));
    scope.querySelectorAll("a[data-preserve-lang]").forEach(function (a) {
      if (a.closest("#entiuRegionModal, #entiuGeoBanner")) return;
      const rawHref = a.getAttribute("data-orig-href") || a.getAttribute("href");
      if (!rawHref || rawHref.startsWith("#") || rawHref.startsWith("mailto:") || rawHref.startsWith("http")) return;
      if (!a.getAttribute("data-orig-href")) a.setAttribute("data-orig-href", rawHref);
      if (global.EntiuGlobal && typeof global.EntiuGlobal.localizeInternalHref === "function") {
        const nextHref = global.EntiuGlobal.localizeInternalHref(rawHref, activeLocale);
        if (nextHref) {
          a.setAttribute("href", nextHref);
          return;
        }
      }
      if (onStaticHub) return;
      try {
        const u = new URL(rawHref, global.location.href);
        u.searchParams.set("lang", activeLocale);
        a.setAttribute("href", u.pathname + u.search + u.hash);
      } catch {}
    });
  }

  async function setLocale(code, options) {
    const seq = ++loadSeq;
    const norm = normalizeLocale(code);
    const meta = hasKey(LOCALE_META, norm) ? LOCALE_META[norm] : LOCALE_META["en-gb"];
    const dict = await fetchDictionary(norm);
    if (seq !== loadSeq) return dict;

    activeLocale = norm;
    activeDict = dict;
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
    // Priority 1: Explicit URL regional path /<locale>/
    try {
      const m = (global.location.pathname || "").match(/^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)/i);
      const seg = m ? m[1].toLowerCase() : "";
      if (seg && (hasKey(LOCALE_META, seg) || hasKey(ALIASES, seg))) {
        return normalizeLocale(seg);
      }
    } catch {}
    // Priority 2: Explicit URL ?lang= parameter
    try {
      const urlLang = new URLSearchParams(global.location.search).get("lang");
      if (urlLang) return normalizeLocale(urlLang);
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
        const cand = String(navList[i] || "").toLowerCase().replace(/_/g, "-");
        if (hasKey(LOCALE_META, cand)) return cand;
        if (hasKey(ALIASES, cand)) return ALIASES[cand];
        const base = cand.split("-")[0];
        if (hasKey(LOCALE_META, base)) return base;
        if (hasKey(ALIASES, base)) return ALIASES[base];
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
    ALIASES,
    resolveRootPrefix,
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
    getDir: () => (hasKey(LOCALE_META, activeLocale) ? LOCALE_META[activeLocale].dir : "ltr"),
    getDict: () => activeDict,
    isReady: () => Boolean(activeDict)
  };

  // Re-apply interpolated price strings whenever currency changes independently
  global.addEventListener("entiu:prefs", function () {
    if (activeDict) applyDom(document);
  });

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
    const initial = detectInitialLocale();
    setLocale(initial).catch(function (err) {
      console.error("[EntiuLang] Failed to initialize locale:", initial, err);
    });
  }

  if (!hasRegionEngineScript()) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", boot);
    } else {
      boot();
    }
  }
})(window);
