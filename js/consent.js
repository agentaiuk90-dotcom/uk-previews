/* ENTIU Global 4.2 — Localized Cookie Consent Manager (34 Languages via EntiuLang, Blocks optional categories until explicit consent) */
(function (global) {
  "use strict";
  const KEY = "entiu_consent_v1";

  function tr(key, fallback) {
    if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady()) {
      const val = global.EntiuLang.t(key);
      if (val && val !== "[" + key + "]") return val;
    }
    return fallback;
  }

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch { return null; }
  }
  function save(prefs) {
    const rec = {
      necessary: true,
      functional: !!prefs.functional,
      analytics: !!prefs.analytics,
      marketing: !!prefs.marketing,
      locale: (global.EntiuLang && global.EntiuLang.getLocale) ? global.EntiuLang.getLocale() : "en-gb",
      updatedAt: new Date().toISOString(),
      version: "4.2.0"
    };
    try { localStorage.setItem(KEY, JSON.stringify(rec)); } catch {}
    global.dispatchEvent(new CustomEvent("entiu:consent", { detail: rec }));
    return rec;
  }

  function has(category) {
    if (category === "necessary") return true;
    const c = load();
    return !!(c && c[category]);
  }

  function resolveLegalPrefix() {
    if (global.EntiuGlobal && typeof global.EntiuGlobal.resolveRootPrefix === "function") {
      return global.EntiuGlobal.resolveRootPrefix();
    }
    if (global.EntiuLang && typeof global.EntiuLang.resolveRootPrefix === "function") {
      return global.EntiuLang.resolveRootPrefix();
    }
    const scripts = document.getElementsByTagName("script");
    for (let i = 0; i < scripts.length; i++) {
      const src = scripts[i].getAttribute("src") || "";
      const idx = src.indexOf("js/consent.js");
      if (idx !== -1) return src.slice(0, idx);
    }
    const p = (global.location && global.location.pathname) || "/";
    const segs = p.split("/").filter(Boolean);
    const depth = p.endsWith("/") ? segs.length : Math.max(0, segs.length - 1);
    return depth > 0 ? "../".repeat(depth) : "";
  }

  function renderBanner(forceOpen) {
    const existing = load();
    if (existing && !forceOpen) return;
    let el = document.getElementById("entiuConsentBar");
    if (!el) {
      el = document.createElement("div");
      el.id = "entiuConsentBar";
      el.setAttribute("role", "dialog");
      el.setAttribute("aria-label", tr("cookie_title", "Privacy & Cookie Preferences (ENTIU)"));
      el.style.cssText = "position:fixed;bottom:16px;left:16px;right:16px;max-width:560px;z-index:80;background:#111113;color:#f4f4f5;border:1px solid rgba(255,255,255,0.14);border-radius:18px;padding:18px 20px;box-shadow:0 24px 60px rgba(0,0,0,0.4);font-family:Inter,sans-serif;font-size:12px;";
      document.body.appendChild(el);
    }
    const c = existing || { functional: false, analytics: false, marketing: false };
    const pref = resolveLegalPrefix();
    el.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:8px;">
        <strong style="font-size:13px;color:#fff;">${tr("cookie_title", "Privacy & Cookie Preferences (ENTIU)")}</strong>
        <a href="${pref}legal/cookies.html" style="color:#34d399;text-decoration:underline;font-size:11px;white-space:nowrap;">${tr("legal_cookies", "Cookies")}</a>
      </div>
      <p style="margin:0 0 12px;color:#a1a1aa;line-height:1.5;">
        ${tr("cookie_desc", "We use strictly necessary storage for cart, authentication and language settings. Optional analytics and marketing scripts remain blocked unless you consent.")}
      </p>
      <div id="ecDetails" style="display:none;margin-bottom:12px;padding:10px;background:rgba(255,255,255,0.05);border-radius:12px;gap:8px;flex-direction:column;">
        <label style="display:flex;justify-content:space-between;"><span>${tr("cookie_necessary", "Strictly Necessary")}</span><input type="checkbox" checked disabled /></label>
        <label style="display:flex;justify-content:space-between;cursor:pointer;"><span>${tr("cookie_functional", "Functional")}</span><input id="ecFunc" type="checkbox" ${c.functional ? "checked" : ""} /></label>
        <label style="display:flex;justify-content:space-between;cursor:pointer;"><span>${tr("cookie_analytics", "Analytics")}</span><input id="ecAna" type="checkbox" ${c.analytics ? "checked" : ""} /></label>
        <label style="display:flex;justify-content:space-between;cursor:pointer;"><span>${tr("cookie_marketing", "Marketing")}</span><input id="ecMkt" type="checkbox" ${c.marketing ? "checked" : ""} /></label>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">
        <button id="ecAcceptAll" style="background:#fff;color:#111113;border:none;border-radius:999px;padding:8px 14px;font-weight:800;font-size:11px;cursor:pointer;">${tr("cookie_accept", "Accept All")}</button>
        <button id="ecRejectAll" style="background:transparent;color:#fff;border:1px solid rgba(255,255,255,0.28);border-radius:999px;padding:8px 14px;font-weight:700;font-size:11px;cursor:pointer;">${tr("cookie_reject", "Reject Optional")}</button>
        <button id="ecToggle" style="background:transparent;color:#a1a1aa;border:none;padding:8px 10px;font-weight:600;font-size:11px;cursor:pointer;text-decoration:underline;">${tr("cookie_prefs", "Preferences")}</button>
        <button id="ecSave" style="display:none;background:#34d399;color:#052e16;border:none;border-radius:999px;padding:8px 14px;font-weight:800;font-size:11px;cursor:pointer;">${tr("cookie_save", "Save Choices")}</button>
      </div>`;

    el.querySelector("#ecAcceptAll").onclick = () => { save({ functional: true, analytics: true, marketing: true }); el.remove(); };
    el.querySelector("#ecRejectAll").onclick = () => { save({ functional: false, analytics: false, marketing: false }); el.remove(); };
    el.querySelector("#ecToggle").onclick = () => {
      const d = el.querySelector("#ecDetails");
      const sv = el.querySelector("#ecSave");
      const open = d.style.display === "none";
      d.style.display = open ? "flex" : "none";
      sv.style.display = open ? "inline-block" : "none";
    };
    el.querySelector("#ecSave").onclick = () => {
      save({
        functional: el.querySelector("#ecFunc").checked,
        analytics: el.querySelector("#ecAna").checked,
        marketing: el.querySelector("#ecMkt").checked
      });
      el.remove();
    };
  }

  // Re-translate banner live if user switches language while banner is visible
  global.addEventListener("entiu:lang", function () {
    const el = document.getElementById("entiuConsentBar");
    if (el) renderBanner(true);
  });

  global.EntiuConsent = { get: load, has, open: () => renderBanner(true) };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => renderBanner(false));
  else renderBanner(false);
})(window);
