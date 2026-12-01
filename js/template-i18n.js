/**
 * ENTIU GLOBAL 4.2 — Live 34-Language Template Runtime Translator (60 Templates / 360 Pages)
 *
 * Works seamlessly inside:
 *  - All 360 template HTML pages (templates/v4/ENTIU-.../index.html & subpages)
 *  - Product page live iframes (postMessage instant switching without reload)
 *  - Standalone full-screen Live Demo tabs (?tpl_lang=pl, ?lang=de, or saved preference)
 *  - Product & Marketplace cards (translating [data-tpl-str] style subtitles)
 */
(function (global) {
  "use strict";

  const RTL_LOCALES = new Set(["ar", "he"]);
  const FONT_URLS = {
    ar: "https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;600;700;800&display=swap",
    he: "https://fonts.googleapis.com/css2?family=Noto+Sans+Hebrew:wght@400;600;700;800&display=swap",
    hi: "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&display=swap",
    ja: "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;600;700;800&display=swap",
    ko: "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap",
    "zh-cn": "https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700;800&display=swap",
    "zh-tw": "https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;600;700;800&display=swap",
    th: "https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;600;700;800&display=swap",
  };
  const BCP47 = {
    "en-us": "en-US", "en-gb": "en-GB", pl: "pl-PL", de: "de-DE",
    "fr-fr": "fr-FR", "es-es": "es-ES", "es-mx": "es-MX", it: "it-IT",
    "pt-pt": "pt-PT", "pt-br": "pt-BR", nl: "nl-NL", "fr-ca": "fr-CA",
    cs: "cs-CZ", sk: "sk-SK", ro: "ro-RO", hu: "hu-HU",
    sv: "sv-SE", nb: "nb-NO", da: "da-DK", fi: "fi-FI",
    el: "el-GR", tr: "tr-TR", uk: "uk-UA", ru: "ru-RU",
    ar: "ar-AE", he: "he-IL", hi: "hi-IN", "zh-cn": "zh-CN",
    "zh-tw": "zh-TW", ja: "ja-JP", ko: "ko-KR", id: "id-ID",
    vi: "vi-VN", th: "th-TH",
  };
  const ALIASES = {
    en: "en-gb", fr: "fr-fr", es: "es-es", pt: "pt-pt",
    zh: "zh-cn", no: "nb", ua: "uk", gr: "el", jp: "ja", kr: "ko",
  };

  let sourceListPromise = null;
  const packCache = Object.create(null);
  const mapCache = Object.create(null);
  let activeLang = "en-gb";
  let applySeq = 0;
  const origTextMap = new WeakMap();
  const origAttrMap = new WeakMap();
  let origDocTitle = null;

  function norm(s) {
    return String(s || "").replace(/\s+/g, " ").trim();
  }

  function normLocale(raw) {
    if (!raw) return "en-gb";
    const c = String(raw).trim().toLowerCase().replace(/_/g, "-");
    if (BCP47[c]) return c;
    if (ALIASES[c]) return ALIASES[c];
    const base = c.split("-")[0];
    if (BCP47[base]) return base;
    if (ALIASES[base]) return ALIASES[base];
    return "en-gb";
  }

  function computeBasePrefix() {
    // Works from /templates/v4/ENTIU-*/index.html (../../../), /products/X.html (../), or root (./)
    const scripts = document.getElementsByTagName("script");
    for (let i = scripts.length - 1; i >= 0; i--) {
      const src = scripts[i].getAttribute("src") || "";
      const idx = src.indexOf("js/template-i18n.js");
      if (idx !== -1) return src.slice(0, idx);
    }
    const p = window.location.pathname || "";
    if (p.includes("/templates/v4/")) return "../../../";
    if (p.includes("/products/")) return "../";
    return "./";
  }

  const BASE = computeBasePrefix();

  function loadSourceList() {
    if (!sourceListPromise) {
      const cacheKey = "entiu_tpl_src_v43_preview1";
      try {
        const cached = sessionStorage.getItem(cacheKey);
        const saved = cached && JSON.parse(cached);
        if (Array.isArray(saved) && saved.length) {
          sourceListPromise = Promise.resolve(saved);
          return sourceListPromise;
        }
      } catch (_) {}
      sourceListPromise = fetch(BASE + "locales/templates/source.json?v=4.3-preview1")
        .then(r => (r.ok ? r.json() : []))
        .then(arr => {
          if (!Array.isArray(arr) || !arr.length) throw new Error("Empty template source");
          try { sessionStorage.setItem(cacheKey, JSON.stringify(arr)); } catch (_) {}
          return arr;
        })
        .catch(() => {
          sourceListPromise = null;
          return [];
        });
    }
    return sourceListPromise;
  }

  function loadLocaleMap(lang) {
    const lc = normLocale(lang);
    if (lc === "en-gb" || lc === "en-us") return Promise.resolve(null);
    if (mapCache[lc]) return Promise.resolve(mapCache[lc]);
    if (packCache[lc]) return packCache[lc];

    const cacheKey = "entiu_tpl_pack_v43_admissions1_" + lc;
    packCache[lc] = Promise.all([
      loadSourceList(),
      (function () {
        try {
          const cached = sessionStorage.getItem(cacheKey);
          const saved = cached && JSON.parse(cached);
          if (Array.isArray(saved) && saved.length) return Promise.resolve(saved);
        } catch (_) {}
        return fetch(BASE + "locales/templates/" + lc + ".json?v=4.3-admissions1")
          .then(r => (r.ok ? r.json() : null))
          .then(arr => {
            if (Array.isArray(arr)) {
              try { sessionStorage.setItem(cacheKey, JSON.stringify(arr)); } catch (_) {}
            }
            return arr;
          })
          .catch(() => null);
      })(),
    ]).then(([src, tgt]) => {
      if (!src.length || !Array.isArray(tgt) || !tgt.length) {
        delete packCache[lc];
        return null;
      }
      const m = new Map();
      const len = Math.min(src.length, tgt.length);
      // Report incomplete translations explicitly; never present partial packs as fully translated.
      document.documentElement.dataset.tplTranslationCoverage = String(len) + "/" + String(src.length);
      document.documentElement.dataset.tplTranslationStatus = len === src.length ? "complete-pack" : "partial-pack";
      for (let i = 0; i < len; i++) {
        const k = src[i];
        const v = tgt[i];
        if (typeof k === "string" && typeof v === "string" && v.trim()) {
          m.set(k, v);
        }
      }
      mapCache[lc] = m;
      return m;
    });
    return packCache[lc];
  }

  function applyDirectionAndFont(lang) {
    const lc = normLocale(lang);
    const isRtl = RTL_LOCALES.has(lc);
    document.documentElement.lang = BCP47[lc] || lc;
    document.documentElement.dir = isRtl ? "rtl" : "ltr";

    // Script font injection
    const fontUrl = FONT_URLS[lc];
    if (fontUrl && !document.querySelector('link[data-entiu-tpl-font="' + lc + '"]')) {
      const link = document.createElement("link");
      link.rel = "stylesheet";
      link.href = fontUrl;
      link.setAttribute("data-entiu-tpl-font", lc);
      document.head.appendChild(link);
    }

    // RTL helper stylesheet inside template
    let rtlStyle = document.getElementById("entiu-tpl-rtl-style");
    if (isRtl) {
      if (!rtlStyle) {
        rtlStyle = document.createElement("style");
        rtlStyle.id = "entiu-tpl-rtl-style";
        rtlStyle.textContent = [
          'html[dir="rtl"] body { direction: rtl; text-align: right; font-family: "Noto Sans Arabic","Noto Sans Hebrew",system-ui,sans-serif; }',
          'html[dir="rtl"] input[type="email"], html[dir="rtl"] input[type="tel"], html[dir="rtl"] input[type="url"] { direction: ltr; text-align: left; }',
        ].join("\n");
        document.head.appendChild(rtlStyle);
      }
    } else if (rtlStyle) {
      rtlStyle.remove();
    }
  }

  function rewriteInternalLinks(lang) {
    const lc = normLocale(lang);
    document.querySelectorAll("a[href]").forEach(a => {
      const href = a.getAttribute("href") || "";
      if (!href || href.startsWith("#") || href.startsWith("mailto:") || href.startsWith("tel:") || /^https?:\/\//i.test(href)) return;
      if (!/\.html($|\?|#)/i.test(href)) return;
      try {
        const u = new URL(href, window.location.href);
        if (u.origin !== window.location.origin) return;
        u.searchParams.set("tpl_lang", lc);
        a.setAttribute("href", u.pathname + u.search + u.hash);
      } catch (_) {}
    });
  }

  function translateDOM(dict) {
    if (origDocTitle === null) origDocTitle = document.title;
    if (!dict) {
      document.title = origDocTitle;
    } else {
      const nt = dict.get(norm(origDocTitle));
      document.title = nt || origDocTitle;
    }

    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const p = node.parentElement;
        if (!p) return NodeFilter.FILTER_REJECT;
        const tag = p.tagName;
        if (tag === "SCRIPT" || tag === "STYLE" || tag === "NOSCRIPT" || tag === "SVG") {
          return NodeFilter.FILTER_REJECT;
        }
        return node.nodeValue && node.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
      },
    });

    const nodes = [];
    let cur;
    while ((cur = walker.nextNode())) nodes.push(cur);

    for (let i = 0; i < nodes.length; i++) {
      const node = nodes[i];
      if (!origTextMap.has(node)) origTextMap.set(node, node.nodeValue);
      const orig = origTextMap.get(node);
      if (!dict) {
        node.nodeValue = orig;
        continue;
      }
      const key = norm(orig);
      const tr = dict.get(key);
      if (tr) {
        const lead = (orig.match(/^\s*/) || [""])[0];
        const trail = (orig.match(/\s*$/) || [""])[0];
        node.nodeValue = lead + tr + trail;
      } else {
        node.nodeValue = orig;
      }
    }

    // Attributes: placeholder, aria-label, title
    const elems = document.querySelectorAll("[placeholder], [aria-label], [title]");
    for (let i = 0; i < elems.length; i++) {
      const el = elems[i];
      let saved = origAttrMap.get(el);
      if (!saved) {
        saved = {};
        ["placeholder", "aria-label", "title"].forEach(attr => {
          if (el.hasAttribute(attr)) saved[attr] = el.getAttribute(attr);
        });
        origAttrMap.set(el, saved);
      }
      Object.keys(saved).forEach(attr => {
        const origVal = saved[attr];
        if (!dict) {
          el.setAttribute(attr, origVal);
        } else {
          const tr = dict.get(norm(origVal));
          el.setAttribute(attr, tr || origVal);
        }
      });
    }
  }

  async function applyTemplateLanguage(lang) {
    const lc = normLocale(lang);
    const seq = ++applySeq;
    activeLang = lc;
    const isTemplatePage = (window.location.pathname || "").includes("/templates/v4/");
    if (isTemplatePage) {
      applyDirectionAndFont(lc);
      rewriteInternalLinks(lc);
      const dict = await loadLocaleMap(lc);
      if(seq !== applySeq) return;
      translateDOM(dict);
      try {
        if (window.parent && window.parent !== window) {
          window.parent.postMessage({ type: "entiu:tpl_applied", lang: lc, count: dict ? dict.size : 0 }, window.location.origin);
        }
      } catch (_) {}
    } else {
      // On storefront pages (products/*.html, marketplace.html), only translate [data-tpl-str] nodes
      const dict = await loadLocaleMap(lc);
      if(seq !== applySeq) return;
      document.querySelectorAll("[data-tpl-str]").forEach(el => {
        const orig = el.getAttribute("data-tpl-str") || "";
        if (!orig) return;
        el.textContent = (dict && dict.get(norm(orig))) || orig;
      });
    }
  }

  function detectInitialLang() {
    const sp = new URLSearchParams(window.location.search);
    const q = sp.get("tpl_lang") || sp.get("lang");
    if (q) return normLocale(q);
    try {
      if(window.parent!==window && window.parent.location.origin===window.location.origin){const parentLocale=window.parent.EntiuGlobalMatrix?.getPrefs?.().locale || window.parent.EntiuLang?.getLocale?.();if(parentLocale)return normLocale(parentLocale);}
    } catch (_) {}
    try {
      const raw = localStorage.getItem("entiu_global_prefs_v4");
      if (raw) {
        const prefs = JSON.parse(raw);
        if (prefs.locale) return normLocale(prefs.locale);
        if (prefs.templateLocale) return normLocale(prefs.templateLocale);
      }
    } catch (_) {}
    try {
      const saved = localStorage.getItem("entiu_lang_v42");
      if (saved) return normLocale(saved);
    } catch (_) {}
    return "en-gb";
  }

  window.addEventListener("message", ev => {
    if (!ev || ev.origin !== window.location.origin || ev.source !== window.parent || !ev.data || ev.data.type !== "entiu:tpl_lang") return;
    if (ev.data.lang) applyTemplateLanguage(ev.data.lang);
  });

  window.addEventListener("entiu:lang", ev => {
    const isTemplatePage = (window.location.pathname || "").includes("/templates/v4/");
    if (!isTemplatePage && ev && ev.detail && ev.detail.locale) {
      applyTemplateLanguage(ev.detail.locale);
    }
  });

  function boot() {
    const initLang = detectInitialLang();
    const isTemplatePage = (window.location.pathname || "").includes("/templates/v4/");
    if (isTemplatePage) {
      if (initLang !== "en-gb" && initLang !== "en-us") {
        applyTemplateLanguage(initLang);
      } else {
        rewriteInternalLinks(initLang);
      }
    } else {
      const storeLang = (global.EntiuLang && typeof global.EntiuLang.getLocale === "function" && global.EntiuLang.getLocale()) || initLang;
      applyTemplateLanguage(storeLang);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }

  global.EntiuTplI18n = {
    apply: applyTemplateLanguage,
    loadLocaleMap,
    getActiveLang: () => activeLang,
  };
})(window);
