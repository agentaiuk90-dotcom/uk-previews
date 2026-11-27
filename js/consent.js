/* ENTIU Global 4.0 — Real Cookie Consent Manager (Blocks optional categories until explicit consent) */
(function (global) {
  "use strict";
  const KEY = "entiu_consent_v1";

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch { return null; }
  }
  function save(prefs) {
    const rec = {
      necessary: true,
      functional: !!prefs.functional,
      analytics: !!prefs.analytics,
      marketing: !!prefs.marketing,
      updatedAt: new Date().toISOString(),
      version: "1.0"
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

  function renderBanner(forceOpen) {
    const existing = load();
    if (existing && !forceOpen) return;
    let el = document.getElementById("entiuConsentBar");
    if (!el) {
      el = document.createElement("div");
      el.id = "entiuConsentBar";
      el.setAttribute("role", "dialog");
      el.setAttribute("aria-label", "Cookie preferences");
      el.style.cssText = "position:fixed;bottom:16px;left:16px;right:16px;max-width:560px;z-index:95;background:#111113;color:#f4f4f5;border:1px solid rgba(255,255,255,0.14);border-radius:18px;padding:18px 20px;box-shadow:0 24px 60px rgba(0,0,0,0.4);font-family:Inter,sans-serif;font-size:12px;";
      document.body.appendChild(el);
    }
    const c = existing || { functional: false, analytics: false, marketing: false };
    el.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <strong style="font-size:13px;color:#fff;">Privacy &amp; Cookie Preferences (ENTIU)</strong>
        <a href="/legal/cookies.html" style="color:#34d399;text-decoration:underline;font-size:11px;">Cookie Policy</a>
      </div>
      <p style="margin:0 0 12px;color:#a1a1aa;line-height:1.5;">
        We use strictly necessary storage for cart and language settings. Optional analytics and marketing scripts remain blocked unless you consent.
      </p>
      <div id="ecDetails" style="display:none;margin-bottom:12px;padding:10px;background:rgba(255,255,255,0.05);border-radius:12px;gap:8px;flex-direction:column;">
        <label style="display:flex;justify-content:space-between;"><span>Strictly Necessary</span><input type="checkbox" checked disabled /></label>
        <label style="display:flex;justify-content:space-between;cursor:pointer;"><span>Functional</span><input id="ecFunc" type="checkbox" ${c.functional ? "checked" : ""} /></label>
        <label style="display:flex;justify-content:space-between;cursor:pointer;"><span>Analytics</span><input id="ecAna" type="checkbox" ${c.analytics ? "checked" : ""} /></label>
        <label style="display:flex;justify-content:space-between;cursor:pointer;"><span>Marketing</span><input id="ecMkt" type="checkbox" ${c.marketing ? "checked" : ""} /></label>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">
        <button id="ecAcceptAll" style="background:#fff;color:#111113;border:none;border-radius:999px;padding:8px 14px;font-weight:800;font-size:11px;cursor:pointer;">Accept All</button>
        <button id="ecRejectAll" style="background:transparent;color:#fff;border:1px solid rgba(255,255,255,0.28);border-radius:999px;padding:8px 14px;font-weight:700;font-size:11px;cursor:pointer;">Reject Optional</button>
        <button id="ecToggle" style="background:transparent;color:#a1a1aa;border:none;padding:8px 10px;font-weight:600;font-size:11px;cursor:pointer;text-decoration:underline;">Preferences</button>
        <button id="ecSave" style="display:none;background:#34d399;color:#052e16;border:none;border-radius:999px;padding:8px 14px;font-weight:800;font-size:11px;cursor:pointer;">Save Choices</button>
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

  global.EntiuConsent = { get: load, has, open: () => renderBanner(true) };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => renderBanner(false));
  else renderBanner(false);
})(window);
