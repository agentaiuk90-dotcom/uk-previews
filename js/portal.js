/* Entiu.store — Unified 34-Language Client Portal, Server Auth & Newsletter -10% First-Order Promo */
(function (global) {
  "use strict";

  const SESSION_KEY = "entiu_session_v1";
  const PROMO_KEY = "entiu_promo_v1";
  const ORDERS_KEY = "entiu_orders_v1";
  const SAVED_KEY = "entiu_saved_v1";
  const VALID_CODES = ["WELCOME10"];
  const IS_LOCALHOST = /^(localhost|127\.0\.0\.1)$/i.test((global.location && global.location.hostname) || "");
  let _authInFlight = false;
  let _portalEscBound = false;

  function hasExplicitApiBase() {
    if (global.__ENTIU_API_BASE__) return true;
    const egBase = global.EntiuGlobal && global.EntiuGlobal.API_BASE;
    return Boolean(egBase && egBase !== "https://entiu-global-api.agentaiuk90.workers.dev");
  }

  function hasRealApiSession() {
    try {
      if (localStorage.getItem("entiu_auth_active") === "1") return true;
      const raw = localStorage.getItem(SESSION_KEY);
      if (raw) {
        const u = JSON.parse(raw);
        if (u && typeof u === "object" && u.id && u.id !== "LOCAL-PREVIEW") return true;
      }
    } catch {}
    return false;
  }

  function shouldUseApi() {
    return !IS_LOCALHOST || hasExplicitApiBase() || hasRealApiSession();
  }

  function getApiBase() {
    return (global.EntiuGlobal && global.EntiuGlobal.API_BASE) || global.__ENTIU_API_BASE__ || "https://entiu-global-api.agentaiuk90.workers.dev";
  }

  function tr(key, vars, fallback) {
    if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady()) {
      const val = global.EntiuLang.t(key, vars);
      if (val && val !== "[" + key + "]") return val;
    }
    if (vars && typeof fallback === "string") {
      return fallback.replace(/\{([a-zA-Z0-9_]+)\}/g, (m, k) => (vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m));
    }
    return fallback;
  }

  function t() {
    return {
      btn_login: tr("auth_sign_in", null, "Sign In"),
      btn_portal: tr("nav_portal", null, "Client Portal"),
      badge_10: "-10%",
      modal_kicker: tr("portal_promo_active_t", null, "First-Order Promo Active (-10%)"),
      modal_title_auth: tr("auth_sign_in", null, "Sign In") + " / " + tr("auth_register", null, "Register"),
      modal_sub_auth: tr("auth_login_required", null, "Sign in to access your Client Portal, orders, downloads, and account settings."),
      tab_login: tr("auth_sign_in", null, "Sign In"),
      tab_register: tr("auth_register", null, "Register") + " (-10%)",
      f_name: tr("auth_full_name", null, "Full Name / Business"),
      f_email: tr("auth_email", null, "Email Address"),
      f_pass: tr("auth_password", null, "Password"),
      f_city: tr("portal_prof_city", null, "City"),
      cb_news: tr("portal_cb_newsletter", null, "Subscribe to newsletter & unlock instant -10% code (WELCOME10)"),
      btn_submit_login: tr("auth_sign_in", null, "Sign In"),
      btn_submit_reg: tr("auth_register", null, "Register") + " (-10%)",
      err_fill: tr("portal_err_auth", null, "Authentication failed. Check your credentials."),
      err_api: tr("portal_err_api", null, "Unable to reach live API."),
      ok_reg: tr("portal_reg_ok", null, "Account created! First-order code: WELCOME10."),
      welcome_hi: tr("portal_welcome_back", null, "Welcome back,"),
      logout: tr("auth_sign_out", null, "Sign Out"),
      promo_box_t: tr("portal_promo_active_t", null, "First-Order Promo Active (-10%)"),
      promo_box_s: tr("portal_promo_active_s", null, "Automatically applied in your cart on checkout."),
      promo_apply: tr("portal_promo_apply", null, "Apply to Cart"),
      promo_applied: tr("portal_promo_applied", null, "Active in Cart"),
      sec_orders: tr("portal_orders", null, "Orders & Downloads"),
      no_orders: tr("portal_no_orders", null, "No orders recorded on this account yet."),
      sec_saved: tr("btn_favorites", null, "Saved"),
      no_saved: tr("portal_no_websites", null, "No active websites provisioned on this account yet."),
      sec_profile: tr("portal_settings", null, "Settings & GDPR"),
      btn_save_prof: tr("portal_prof_save", null, "Save Profile & Preferences"),
      prof_saved: tr("portal_prof_saved", null, "Profile & preferences updated."),
      news_kicker: tr("news_kicker", null, "FIRST-ORDER OFFER · -10% OFF"),
      news_h2: tr("news_h2", null, "Get 10% off your first website order"),
      news_sub: tr("news_sub", null, "Join our newsletter for new template releases, SEO playbooks, and your instant -10% promo code (WELCOME10) applied automatically in your cart."),
      news_ph: tr("news_ph", null, "Enter your email address..."),
      news_btn: tr("news_btn", null, "Unlock -10% Code"),
      news_ok: tr("news_ok", null, "Code WELCOME10 unlocked and applied (-10% in cart)."),
      news_err: tr("news_err", null, "Please enter a valid email address."),
      cart_promo_lbl: tr("cart_promo_lbl", null, "Promo Code (-10% First Order)"),
      cart_promo_ph: tr("cart_promo_ph", null, "WELCOME10"),
      cart_promo_btn: tr("cart_promo_btn", null, "Apply"),
      cart_promo_ok: tr("cart_promo_ok", { code: "WELCOME10", pct: 10 }, "Code WELCOME10 (-10%) active"),
      cart_promo_bad: tr("cart_promo_bad", null, "Invalid code. Use WELCOME10 for -10% on your first order."),
      save_design: tr("btn_favorites", null, "Saved"),
      saved_design: tr("btn_favorites", null, "Saved")
    };
  }

  function escHtml(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function loadJSON(k, def) { try { return JSON.parse(localStorage.getItem(k) || "null") ?? def; } catch { return def; } }
  function loadJsonArray(k) { const v = loadJSON(k, []); return Array.isArray(v) ? v.filter(x => x && typeof x === "object" && !Array.isArray(x)) : []; }
  function saveJSON(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} }

  function getSession() {
    const v = loadJSON(SESSION_KEY, null);
    return v && typeof v === "object" && !Array.isArray(v) ? v : null;
  }

  function setSession(u) {
    if (!u) {
      try { localStorage.removeItem(SESSION_KEY); } catch {}
      renderHeaderBtn();
      return;
    }
    const safeUser = {
      id: u.id || "",
      email: u.email || "",
      name: u.full_name || u.name || "",
      full_name: u.full_name || u.name || "",
      city: u.city || "",
      country_code: u.country_code || "GB",
      locale: u.locale || "",
      currency: u.currency || "",
      role: u.role || "customer"
    };
    saveJSON(SESSION_KEY, safeUser);
    syncCartProfile(safeUser);
    renderHeaderBtn();
  }

  function getPromo() { const v = loadJSON(PROMO_KEY, null); return v && typeof v === "object" && !Array.isArray(v) ? v : null; }
  function getOrders() { return loadJsonArray(ORDERS_KEY); }
  function getSavedDesigns() { return loadJsonArray(SAVED_KEY); }

  function activatePromo(code, source) {
    const clean = String(code || "").trim().toUpperCase();
    if (!VALID_CODES.includes(clean)) return false;
    saveJSON(PROMO_KEY, { code: clean, percent: 10, source: source || "promo", at: Date.now() });
    if (global.EntiuCart && global.EntiuCart.render) global.EntiuCart.render();
    return true;
  }

  function getDiscountPercent() {
    const p = getPromo();
    if (!p || typeof p.code !== "string" || !p.code.trim()) return 0;
    const n = p.percent !== undefined ? Number(p.percent) : 0;
    if (!Number.isFinite(n) || n <= 0) return 0;
    return Math.min(90, Math.floor(n));
  }

  function getPromoCode() {
    const p = getPromo();
    return p && typeof p.code === "string" && p.code.trim() ? p.code.trim() : "";
  }

  function recordOrder(order) {
    const list = getOrders();
    list.unshift(Object.assign({ id: "ORD-" + String(Date.now()).slice(-6), date: new Date().toISOString().slice(0, 10) }, order));
    saveJSON(ORDERS_KEY, list.slice(0, 25));
  }

  function toggleSavedDesign(code, bizName) {
    let list = getSavedDesigns();
    const exists = list.some(x => x && x.code === code);
    if (exists) list = list.filter(x => x && x.code !== code);
    else list.unshift({ code, bizName: bizName || code, at: Date.now() });
    saveJSON(SAVED_KEY, list.slice(0, 30));
    return !exists;
  }

  function isSavedDesign(code) {
    return getSavedDesigns().some(x => x && x.code === code);
  }

  function syncCartProfile(u) {
    if (!u) return;
    const setIfEmpty = (id, val) => { const el = document.getElementById(id); if (el && !el.value && typeof val === "string" && val) el.value = val; };
    setIfEmpty("drawerBiz", u.full_name || u.name);
    setIfEmpty("drawerEmail", u.email);
    setIfEmpty("drawerCity", u.city);
  }

  function notifyOwner(subject, payload) {
    if (IS_LOCALHOST && !hasExplicitApiBase()) return;
    const email = (payload && (payload.Email || payload.email)) || "hello@entiu.store";
    const loc = (global.EntiuGlobal && global.EntiuGlobal.getState && global.EntiuGlobal.getState().locale) || "en-gb";
    fetch(getApiBase() + "/api/tickets", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({
        email: email,
        category: "newsletter",
        subject: subject,
        description: JSON.stringify(Object.assign({ Page: global.location.href, Locale: loc }, payload || {}))
      })
    }).catch(() => {});
  }

  function getPortalUrl() {
    const pref = (global.EntiuGlobal && global.EntiuGlobal.resolveRootPrefix) ? global.EntiuGlobal.resolveRootPrefix() : "";
    const raw = pref + "portal.html";
    if (global.EntiuGlobal && typeof global.EntiuGlobal.localizeInternalHref === "function") {
      return global.EntiuGlobal.localizeInternalHref(raw);
    }
    return raw;
  }

  function renderHeaderBtn() {
    const slot = document.getElementById("clientPortalSlot");
    if (!slot) return;
    const s = t();
    const u = getSession();
    if (u) {
      const displayName = (typeof u.full_name === "string" && u.full_name) || (typeof u.name === "string" && u.name) || s.btn_portal;
      const init = String(displayName || u.email || "U").charAt(0).toUpperCase();
      slot.innerHTML = `
        <button onclick="EntiuPortal.open()" class="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-bold text-emerald-950 hover:bg-emerald-100 transition cursor-pointer">
          <span class="flex h-5 w-5 items-center justify-center rounded-full bg-zinc-950 text-[10px] font-extrabold text-white">${escHtml(init)}</span>
          <span class="hidden sm:inline max-w-[110px] truncate">${escHtml(displayName)}</span>
        </button>`;
    } else {
      slot.innerHTML = `
        <button onclick="EntiuPortal.open('register')" class="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-white px-3 py-1.5 text-xs font-bold text-zinc-800 hover:border-zinc-900 hover:text-zinc-950 transition cursor-pointer">
          <svg class="h-3.5 w-3.5 text-zinc-500" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z"/></svg>
          <span class="hidden sm:inline">${escHtml(s.btn_login)}</span>
          <span class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[9px] font-extrabold text-zinc-950">${s.badge_10}</span>
        </button>`;
    }
  }

  function applyNewsletterStrings() {
    const s = t();
    const map = {
      newsKicker: s.news_kicker, newsH2: s.news_h2, newsSub: s.news_sub, newsBtn: s.news_btn
    };
    Object.keys(map).forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = map[id];
    });
    const inp = document.getElementById("newsEmailInput");
    if (inp) inp.placeholder = s.news_ph;
  }

  function submitNewsletter(e) {
    if (e) e.preventDefault();
    const s = t();
    const inp = document.getElementById("newsEmailInput");
    const st = document.getElementById("newsStatus");
    const email = (inp?.value || "").trim();
    if (!email || !email.includes("@")) {
      if (st) st.innerHTML = `<span class="text-rose-400 font-semibold">${escHtml(s.news_err)}</span>`;
      return;
    }
    activatePromo("WELCOME10", "newsletter");
    const activeLoc = (global.EntiuGlobal && global.EntiuGlobal.getState && global.EntiuGlobal.getState().locale) || "en-gb";
    notifyOwner(`NEWSLETTER -10% SUBSCRIBER — ${email}`, { Email: email, PromoCode: "WELCOME10", Language: activeLoc });
    if (inp) inp.value = "";
    if (st) st.innerHTML = `<span class="text-emerald-300 font-bold">${escHtml(s.news_ok)}</span>`;
  }

  function ensureModal() {
    if (!_portalEscBound) {
      _portalEscBound = true;
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          const wrap = document.getElementById("entiuPortalModal");
          if (wrap && !wrap.classList.contains("hidden")) close();
        }
      });
    }
    if (document.getElementById("entiuPortalModal")) return;
    const wrap = document.createElement("div");
    wrap.id = "entiuPortalModal";
    wrap.className = "fixed inset-0 z-[70] hidden items-center justify-center bg-black/55 p-4 backdrop-blur-xs";
    wrap.style.zIndex = "93";
    wrap.addEventListener("click", (e) => { if (e.target === wrap) close(); });
    document.body.appendChild(wrap);
  }

  let authTab = "register";
  let liveOrders = null;

  async function refreshFromApi() {
    try {
      const res = await fetch(getApiBase() + "/api/me", { method: "GET", credentials: "include" });
      if (!res.ok) {
        if (res.status === 401) setSession(null);
        return null;
      }
      const data = await res.json();
      if (data && data.user) {
        liveOrders = Array.isArray(data.orders) ? data.orders : [];
        setSession(data.user);
        if (global.EntiuGlobal && typeof global.EntiuGlobal.syncFromAccount === "function") {
          await global.EntiuGlobal.syncFromAccount(data.user);
        }
        return data;
      }
    } catch {}
    return null;
  }

  function formatOrderAmount(o) {
    if (o && o.total_minor !== undefined && o.total_minor !== null && global.EntiuGlobal && typeof global.EntiuGlobal.formatMinorAmount === "function") {
      return global.EntiuGlobal.formatMinorAmount(o.total_minor, o.currency || "GBP");
    }
    return (o && o.total) || "";
  }

  function renderModal() {
    ensureModal();
    const wrap = document.getElementById("entiuPortalModal");
    const s = t();
    const u = getSession();
    const dir = (global.EntiuGlobal && global.EntiuGlobal.getState && global.EntiuGlobal.getState().dir)
      || (global.EntiuLang && global.EntiuLang.getDir && global.EntiuLang.getDir())
      || document.documentElement.dir || "ltr";
    const pref = (global.EntiuGlobal && global.EntiuGlobal.resolveRootPrefix) ? global.EntiuGlobal.resolveRootPrefix() : "";

    if (!u) {
      wrap.innerHTML = `
        <div dir="${escHtml(dir)}" class="w-full max-w-md rounded-3xl border border-zinc-200 bg-white p-6 shadow-2xl">
          <div class="flex items-start justify-between gap-3">
            <div>
              <span class="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-emerald-800">${escHtml(s.modal_kicker)}</span>
              <h3 class="mt-2 font-display text-xl font-extrabold text-zinc-950">${escHtml(s.modal_title_auth)}</h3>
              <p class="mt-1 text-xs text-zinc-500">${escHtml(s.modal_sub_auth)}</p>
            </div>
            <button type="button" onclick="EntiuPortal.close()" class="rounded-full border border-zinc-200 px-2.5 py-1 text-xs text-zinc-500 hover:text-zinc-950 cursor-pointer">✕</button>
          </div>
          <div class="mt-4 grid grid-cols-2 rounded-xl bg-zinc-100 p-1 text-xs font-bold">
            <button type="button" onclick="EntiuPortal.setTab('login')" class="rounded-lg py-2 transition cursor-pointer ${authTab === 'login' ? 'bg-white text-zinc-950 shadow-2xs' : 'text-zinc-600'}">${escHtml(s.tab_login)}</button>
            <button type="button" onclick="EntiuPortal.setTab('register')" class="rounded-lg py-2 transition cursor-pointer ${authTab === 'register' ? 'bg-white text-zinc-950 shadow-2xs' : 'text-zinc-600'}">${escHtml(s.tab_register)}</button>
          </div>
          <form onsubmit="EntiuPortal.submitAuth(event)" class="mt-4 space-y-3">
            ${authTab === "register" ? `
              <div>
                <label for="epName" class="text-[11px] font-bold text-zinc-700">${escHtml(s.f_name)}</label>
                <input id="epName" type="text" required class="mt-1 w-full rounded-xl border border-zinc-200 px-3.5 py-2.5 text-xs text-zinc-950 focus:border-zinc-950 focus:outline-none" />
              </div>` : ""}
            <div>
              <label for="epEmail" class="text-[11px] font-bold text-zinc-700">${escHtml(s.f_email)}</label>
              <input id="epEmail" type="email" required class="mt-1 w-full rounded-xl border border-zinc-200 px-3.5 py-2.5 text-xs text-zinc-950 focus:border-zinc-950 focus:outline-none ltr-keep" />
            </div>
            <div>
              <label for="epPass" class="text-[11px] font-bold text-zinc-700">${escHtml(s.f_pass)}</label>
              <input id="epPass" type="password" required minlength="8" class="mt-1 w-full rounded-xl border border-zinc-200 px-3.5 py-2.5 text-xs text-zinc-950 focus:border-zinc-950 focus:outline-none" />
            </div>
            ${authTab === "register" ? `
              <label class="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50/70 p-2.5 text-[11px] font-semibold text-emerald-950 cursor-pointer">
                <input id="epNewsCb" type="checkbox" checked class="mt-0.5 accent-zinc-950" />
                <span>${escHtml(s.cb_news)}</span>
              </label>` : ""}
            <button id="epSubmitBtn" type="submit" class="w-full rounded-full bg-zinc-950 py-3 text-xs font-extrabold text-white hover:bg-zinc-800 transition cursor-pointer">
              ${escHtml(authTab === "register" ? s.btn_submit_reg : s.btn_submit_login)}
            </button>
            <div id="epAuthStatus" class="text-center text-xs min-h-[16px]"></div>
          </form>
          <div class="mt-4 border-t border-zinc-200 pt-3 text-center">
            <a href="${escHtml(getPortalUrl())}" class="text-xs font-bold text-emerald-700 hover:underline">${escHtml(s.btn_portal)} →</a>
          </div>
        </div>`;
    } else {
      const orders = Array.isArray(liveOrders) ? liveOrders : getOrders();
      const saved = getSavedDesigns();
      const promoOn = getDiscountPercent() > 0;
      const displayName = u.full_name || u.name || u.email;
      wrap.innerHTML = `
        <div dir="${escHtml(dir)}" class="w-full max-w-lg max-h-[88vh] overflow-y-auto rounded-3xl border border-zinc-200 bg-white p-6 shadow-2xl space-y-5">
          <div class="flex items-center justify-between border-b border-zinc-200 pb-4 gap-2">
            <div class="min-w-0">
              <div class="text-[11px] font-bold uppercase tracking-wider text-emerald-700">${escHtml(s.welcome_hi)} ${escHtml(displayName)}</div>
              <div class="font-display text-lg font-extrabold text-zinc-950">${escHtml(s.btn_portal)}</div>
              <div class="text-[11px] text-zinc-600 ltr-keep">${escHtml(u.email)}</div>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <a href="${escHtml(getPortalUrl())}" class="rounded-full bg-emerald-400 px-3 py-1 text-[11px] font-extrabold text-zinc-950 hover:bg-emerald-300">${escHtml(s.btn_portal)} ↗</a>
              <button type="button" onclick="EntiuPortal.logout()" class="rounded-full border border-zinc-200 px-3 py-1 text-[11px] font-bold text-zinc-600 hover:border-rose-300 hover:text-rose-600 cursor-pointer">${escHtml(s.logout)}</button>
              <button type="button" onclick="EntiuPortal.close()" class="rounded-full border border-zinc-200 px-2.5 py-1 text-xs text-zinc-600 hover:text-zinc-950 cursor-pointer">✕</button>
            </div>
          </div>

          <div class="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 flex items-center justify-between gap-3">
            <div>
              <div class="text-xs font-extrabold text-emerald-950">${escHtml(s.promo_box_t)}</div>
              <div class="text-[11px] text-emerald-800">${escHtml(s.promo_box_s)} <code class="rounded bg-white px-1.5 py-0.5 font-mono font-extrabold text-zinc-950 ltr-keep">WELCOME10</code></div>
            </div>
            <button type="button" onclick="EntiuPortal.activatePromo('WELCOME10','portal');EntiuPortal.renderModal();" class="shrink-0 rounded-full ${promoOn ? 'bg-emerald-700 text-white' : 'bg-zinc-950 text-white'} px-3.5 py-1.5 text-[11px] font-extrabold cursor-pointer">
              ${escHtml(promoOn ? s.promo_applied : s.promo_apply)}
            </button>
          </div>

          <div>
            <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600 mb-2">${escHtml(s.sec_orders)} (${orders.length})</div>
            ${orders.length ? `<div class="space-y-2">${orders.map(o => `
              <div class="rounded-xl border border-zinc-200 bg-zinc-50 p-3 flex items-center justify-between text-xs">
                <div>
                  <div class="font-bold text-zinc-950 ltr-keep">${escHtml(o.id)} · ${escHtml(o.date || o.created_at || "")}</div>
                  <div class="text-[11px] text-zinc-600">${escHtml(o.items || o.payment_status || "")}</div>
                </div>
                <span class="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-extrabold text-emerald-800 ltr-keep">${escHtml(formatOrderAmount(o))}</span>
              </div>`).join("")}</div>` : `<div class="rounded-xl border border-dashed border-zinc-200 p-3.5 text-xs text-zinc-600">${escHtml(s.no_orders)}</div>`}
          </div>

          <div>
            <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600 mb-2">${escHtml(s.sec_saved)} (${saved.length})</div>
            ${saved.length ? `<div class="grid grid-cols-2 gap-2">${saved.map(d => {
              const target = global.EntiuGlobal && global.EntiuGlobal.localizeInternalHref
                ? global.EntiuGlobal.localizeInternalHref(pref + "products/" + encodeURIComponent(d.code || "") + ".html")
                : (pref + "products/" + encodeURIComponent(d.code || "") + ".html");
              return `
              <a href="${escHtml(target)}" class="rounded-xl border border-zinc-200 bg-white p-2.5 text-xs hover:border-zinc-900 transition flex items-center justify-between">
                <span class="font-bold text-zinc-900 truncate ltr-keep">${escHtml(d.code)}</span>
                <span class="text-[10px] font-bold text-emerald-700">↗</span>
              </a>`;
            }).join("")}</div>` : `<div class="rounded-xl border border-dashed border-zinc-200 p-3.5 text-xs text-zinc-600">${escHtml(s.no_saved)}</div>`}
          </div>

          <form onsubmit="EntiuPortal.saveProfile(event)" class="rounded-2xl border border-zinc-200 bg-[#fafafa] p-4 space-y-2.5">
            <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600">${escHtml(s.sec_profile)}</div>
            <div class="grid grid-cols-2 gap-2">
              <input id="epProfName" type="text" value="${escHtml(u.full_name || u.name || "")}" placeholder="${escHtml(s.f_name)}" class="rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950" />
              <input id="epProfCity" type="text" value="${escHtml(u.city || "")}" placeholder="${escHtml(s.f_city)}" class="rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950" />
            </div>
            <div class="flex items-center justify-between gap-2">
              <button type="submit" class="rounded-full bg-zinc-950 px-4 py-1.5 text-[11px] font-extrabold text-white hover:bg-zinc-800 cursor-pointer">${escHtml(s.btn_save_prof)}</button>
              <span id="epProfStatus" class="text-[11px] font-bold text-emerald-700"></span>
            </div>
          </form>
        </div>`;
    }
  }

  async function submitAuth(e) {
    if (e) e.preventDefault();
    if (_authInFlight) return;
    const s = t();
    const email = (document.getElementById("epEmail")?.value || "").trim().toLowerCase();
    const pass = (document.getElementById("epPass")?.value || "").trim();
    const st = document.getElementById("epAuthStatus");
    if (!email || !email.includes("@") || pass.length < 8) {
      if (st) st.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(s.err_fill)}</span>`;
      return;
    }

    const name = (document.getElementById("epName")?.value || "").trim();
    const news = !!document.getElementById("epNewsCb")?.checked;
    const submitBtn = document.getElementById("epSubmitBtn");
    _authInFlight = true;
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.setAttribute("aria-busy", "true");
    }
    if (st) st.innerHTML = `<span class="text-zinc-600">${escHtml(authTab === "register" ? tr("portal_creating_acct", null, "Creating account...") : tr("portal_signing_in", null, "Signing in..."))}</span>`;

    try {
      const endpoint = authTab === "register" ? "/api/auth/register" : "/api/auth/login";
      const bodyPayload = authTab === "register"
        ? { full_name: name || email.split("@")[0], email, password: pass }
        : { email, password: pass };
      const res = await fetch(getApiBase() + endpoint, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyPayload)
      });
      const data = await res.json();
      if (!res.ok) {
        if (st) st.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(data.error || s.err_fill)}</span>`;
        return;
      }
      if (authTab === "register") {
        activatePromo("WELCOME10", "register");
        if (global.EntiuGlobal && typeof global.EntiuGlobal.getState === "function") {
          const gs = global.EntiuGlobal.getState();
          try {
            await fetch(getApiBase() + "/api/me", {
              method: "PATCH",
              credentials: "include",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ country_code: gs.country, locale: gs.locale, currency: gs.currency })
            });
          } catch {}
        }
        if (news) {
          notifyOwner(`NEW CLIENT ACCOUNT (-10%) — ${name || email}`, { Name: name, Email: email, Newsletter: "Yes", PromoCode: "WELCOME10" });
        }
      }
      await refreshFromApi();
      if (!getSession() && data.user) setSession(data.user);
      renderModal();
    } catch {
      if (IS_LOCALHOST && !hasExplicitApiBase()) {
        if (authTab === "register") activatePromo("WELCOME10", "register");
        setSession({ id: "LOCAL-PREVIEW", email, full_name: name || email, city: "", country_code: (global.EntiuGlobal?.getState().country || "GB"), role: "customer" });
        renderModal();
        return;
      }
      if (st) st.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(s.err_api)}</span>`;
    } finally {
      _authInFlight = false;
      const btnNow = document.getElementById("epSubmitBtn");
      if (btnNow) {
        btnNow.disabled = false;
        btnNow.removeAttribute("aria-busy");
      }
    }
  }

  async function saveProfile(e) {
    if (e) e.preventDefault();
    const u = getSession();
    if (!u) return;
    const name = (document.getElementById("epProfName")?.value || "").trim();
    const city = (document.getElementById("epProfCity")?.value || "").trim();
    const st = document.getElementById("epProfStatus");
    const gs = (global.EntiuGlobal && global.EntiuGlobal.getState) ? global.EntiuGlobal.getState() : null;

    if (shouldUseApi()) {
      try {
        const res = await fetch(getApiBase() + "/api/me", {
          method: "PATCH",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            full_name: name,
            city,
            country_code: (gs && gs.country) || u.country_code || "GB",
            locale: (gs && gs.locale) || "en-gb",
            currency: (gs && gs.currency) || "GBP"
          })
        });
        let data = null;
        try { data = await res.json(); } catch {}
        if (res.ok && data && data.user) {
          setSession(data.user);
          if (st) {
            st.className = "text-[11px] font-bold text-emerald-700";
            st.textContent = t().prof_saved;
          }
        } else {
          if (st) {
            st.className = "text-[11px] font-bold text-rose-600";
            st.textContent = (data && data.error) || t().err_api || "Could not save profile.";
          }
        }
      } catch {
        if (st) {
          st.className = "text-[11px] font-bold text-rose-600";
          st.textContent = t().err_api || "Could not save profile.";
        }
      }
    } else {
      setSession(Object.assign({}, u, { full_name: name, name, city }));
      if (st) {
        st.className = "text-[11px] font-bold text-emerald-700";
        st.textContent = t().prof_saved;
      }
    }
  }

  async function logout() {
    if (shouldUseApi()) {
      try { await fetch(getApiBase() + "/api/auth/logout", { method: "POST", credentials: "include" }); } catch {}
    }
    liveOrders = null;
    setSession(null);
    renderModal();
  }

  function open(tab) {
    if (tab) authTab = tab;
    renderModal();
    const wrap = document.getElementById("entiuPortalModal");
    wrap.classList.remove("hidden");
    wrap.classList.add("flex");
  }

  function close() {
    const wrap = document.getElementById("entiuPortalModal");
    if (!wrap) return;
    wrap.classList.add("hidden");
    wrap.classList.remove("flex");
  }

  function setTab(tab) { authTab = tab; renderModal(); }

  function boot() {
    renderHeaderBtn();
    applyNewsletterStrings();
    syncCartProfile(getSession());
    if (shouldUseApi() && hasRealApiSession()) {
      refreshFromApi();
    }
    const refresh = () => {
      renderHeaderBtn();
      applyNewsletterStrings();
      const m = document.getElementById("entiuPortalModal");
      if (m && !m.classList.contains("hidden")) renderModal();
    };
    global.addEventListener("entiu:lang", refresh);
    global.addEventListener("entiu:prefs", refresh);
  }

  global.EntiuPortal = {
    open, close, setTab, submitAuth, saveProfile, logout, submitNewsletter,
    activatePromo, getDiscountPercent, getPromoCode, getOrders, getSavedDesigns, recordOrder,
    toggleSavedDesign, isSavedDesign, getSession, refreshFromApi, t, renderModal
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})(window);
